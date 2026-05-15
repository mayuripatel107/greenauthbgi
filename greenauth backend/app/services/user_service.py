from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.supabase_jwt import role_from_jwt_payload
from app.models.user import User


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: str | UUID) -> User | None:
        uid = UUID(str(user_id))
        result = await self._session.execute(select(User).where(User.id == uid))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(User).where(User.email == email.lower()))
        return result.scalar_one_or_none()

    async def upsert_from_supabase(
        self,
        *,
        supabase_user_id: UUID,
        email: str,
        jwt_payload: dict | None = None,
        role_hint: str | None = None,
    ) -> User:
        role = role_hint or "user"
        if jwt_payload is not None:
            role = role_from_jwt_payload(jwt_payload)

        existing = await self.get_by_id(supabase_user_id)
        if existing:
            existing.email = email.lower()
            existing.role = role
            await self._session.flush()
            await self._session.refresh(existing)
            return existing

        user = User(
            id=supabase_user_id,
            email=email.lower(),
            hashed_password=None,
            role=role,
        )
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user

    async def ensure_from_jwt(self, payload: dict) -> User | None:
        sub = payload.get("sub")
        if not sub:
            return None
        uid = UUID(str(sub))
        email = payload.get("email")
        if not email:
            existing = await self.get_by_id(uid)
            return existing
        return await self.upsert_from_supabase(
            supabase_user_id=uid,
            email=str(email),
            jwt_payload=payload,
        )
