import asyncio
import logging
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.supabase_jwt import verify_supabase_access_token
from app.config import settings
from app.schemas.auth_schema import SessionResponse, TokenIntrospectionResponse
from app.schemas.user import UserRead
from app.services.user_service import UserService

logger = logging.getLogger(__name__)

try:
    from gotrue.errors import AuthApiError
except ImportError:
    class AuthApiError(Exception):
        pass

def _ensure_supabase_config() -> None:
    # Check for both URL and at least one key
    if not settings.SUPABASE_URL or not (
        getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", None) or 
        getattr(settings, "SUPABASE_ANON_KEY", None)
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase is not properly configured in settings",
        )

def _duplicate_email_message(msg: str) -> bool:
    m = (msg or "").lower()
    return any(
        s in m
        for s in (
            "already registered",
            "user already registered",
            "already been registered",
            "email address is already",
            "duplicate",
        )
    )

def _role_from_supabase_user(su: Any) -> str:
    meta = getattr(su, "app_metadata", None) or {}
    if isinstance(meta, dict):
        r = meta.get("role") or meta.get("user_role")
        if isinstance(r, str) and r:
            return r
    umeta = getattr(su, "user_metadata", None) or {}
    if isinstance(umeta, dict):
        r = umeta.get("role")
        if isinstance(r, str) and r:
            return r
    return "user"

class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._users = UserService(session)

    def verify_access_token(self, token: str | None) -> dict | None:
        if not token:
            return None
        return verify_supabase_access_token(token)

    def introspect_access_token(self, token: str | None) -> TokenIntrospectionResponse:
        claims = self.verify_access_token(token)
        if not claims:
            return TokenIntrospectionResponse(valid=False, subject=None, claims=None)
        sub = claims.get("sub")
        sub_str = str(sub) if sub is not None else None
        return TokenIntrospectionResponse(valid=True, subject=sub_str, claims=claims)

    async def _run_auth(self, fn: Any) -> Any:
        _ensure_supabase_config()

        def call():
            from supabase import create_client
            url = settings.SUPABASE_URL
            
            # Priority 1: Service Role Key (Best for Backend Auth)
            key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", None)
            # Priority 2: Anon Key (Fallback)
            if not key:
                key = getattr(settings, "SUPABASE_ANON_KEY", None)
            
            client = create_client(url, key)
            return fn(client)

        try:
            return await asyncio.to_thread(call)
        except AuthApiError as exc:
            msg = getattr(exc, "message", None) or str(exc)
            if _duplicate_email_message(msg):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists",
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=msg or "Authentication failed",
            ) from exc
        except Exception as exc:
            msg = str(exc)
            if _duplicate_email_message(msg):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists",
                ) from exc
            raise

    async def register(
        self,
        email: str,
        password: str,
    ) -> tuple[bool, str | None, str | None, int | None, UserRead]:
        email_l = email.lower()

        def signup(client):
            return client.auth.sign_up({"email": email_l, "password": password})

        res = await self._run_auth(signup)
        session = getattr(res, "session", None)
        user = getattr(res, "user", None)
        
        if user is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sign up failed")

        uid = UUID(str(user.id))
        role = _role_from_supabase_user(user)
        
        try:
            db_user = await self._users.upsert_from_supabase(
                supabase_user_id=uid,
                email=str(user.email or email_l),
                role_hint=role,
            )
            # Commit changes to local DB
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists in local DB",
            ) from exc

        user_read = UserRead.model_validate(db_user)

        if not session:
            # If email confirmation is ON, session will be None
            return False, None, None, None, user_read

        return True, session.access_token, session.refresh_token, getattr(session, "expires_in", None), user_read

    async def login(self, email: str, password: str) -> tuple[str, str, int | None, UserRead]:
        email_l = email.lower()

        def signin(client):
            return client.auth.sign_in_with_password({"email": email_l, "password": password})

        res = await self._run_auth(signin)
        session = getattr(res, "session", None)
        user = getattr(res, "user", None)
        
        if session is None or user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        uid = UUID(str(user.id))
        role = _role_from_supabase_user(user)
        
        try:
            db_user = await self._users.upsert_from_supabase(
                supabase_user_id=uid,
                email=str(user.email or email_l),
                role_hint=role,
            )
            await self._session.commit()
        except Exception as exc:
            await self._session.rollback()
            logger.exception("profile sync failed after login")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Could not sync user profile",
            ) from exc

        return session.access_token, session.refresh_token, getattr(session, "expires_in", None), UserRead.model_validate(db_user)

    # ... refresh and restore_session methods remain same