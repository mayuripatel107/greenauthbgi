from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.session import clear_auth_cookies, read_access_token, read_refresh_token, set_auth_cookies
from app.config import settings
from app.dependencies import CurrentUser, get_db
from app.schemas.auth_schema import (
    RefreshRequest,
    RegisterResponse,
    SessionResponse,
    TokenIntrospectionRequest,
    TokenIntrospectionResponse,
    TokenPair,
    UserLogin,
    UserRegister,
)
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter(tags=["authentication"])


def _svc(db: AsyncSession) -> AuthService:
    return AuthService(db)


def _access_cookie_max_age(expires_in: int | None) -> int:
    base = expires_in if expires_in is not None else settings.ACCESS_COOKIE_MAX_AGE
    return int(min(max(base, 60), 60 * 60 * 24 * 7))


def _access_token_from_request(request: Request, body: TokenIntrospectionRequest | None) -> str | None:
    if body and body.access_token:
        t = body.access_token.strip()
        if t:
            return t
    auth = request.headers.get("authorization")
    if auth and auth.lower().startswith("bearer "):
        t = auth[7:].strip()
        if t:
            return t
    return read_access_token(request)


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    response: Response,
    body: UserRegister,
    db: AsyncSession = Depends(get_db),
) -> RegisterResponse:
    active, access, refresh, expires_in, user = await _svc(db).register(body.email, body.password)
    if not active:
        return RegisterResponse(
            session_active=False,
            email_confirmation_required=True,
            message="Confirm your email to activate the session.",
            user=user,
        )
    assert access and refresh
    set_auth_cookies(
        response,
        access_token=access,
        refresh_token=refresh,
        access_max_age=_access_cookie_max_age(expires_in),
        refresh_max_age=settings.REFRESH_COOKIE_MAX_AGE,
    )
    return RegisterResponse(
        session_active=True,
        email_confirmation_required=False,
        access_token=access,
        expires_in=expires_in,
        user=user,
    )


@router.post("/login", response_model=SessionResponse)
async def login(
    response: Response,
    body: UserLogin,
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    access, refresh, expires_in, user = await _svc(db).login(body.email, body.password)
    set_auth_cookies(
        response,
        access_token=access,
        refresh_token=refresh,
        access_max_age=_access_cookie_max_age(expires_in),
        refresh_max_age=settings.REFRESH_COOKIE_MAX_AGE,
    )
    return SessionResponse(access_token=access, expires_in=expires_in, user=user)


@router.post("/refresh", response_model=SessionResponse)
async def refresh(
    request: Request,
    response: Response,
    body: RefreshRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    refresh_token = (body.refresh_token if body and body.refresh_token else None) or read_refresh_token(request)
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")
    access, new_refresh, expires_in, user = await _svc(db).refresh(refresh_token)
    set_auth_cookies(
        response,
        access_token=access,
        refresh_token=new_refresh,
        access_max_age=_access_cookie_max_age(expires_in),
        refresh_max_age=settings.REFRESH_COOKIE_MAX_AGE,
    )
    return SessionResponse(access_token=access, expires_in=expires_in, user=user)


@router.get("/session", response_model=SessionResponse)
async def restore_session(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> SessionResponse:
    refresh_token = read_refresh_token(request)
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No session")
    access, new_refresh, expires_in, user = await _svc(db).refresh(refresh_token)
    set_auth_cookies(
        response,
        access_token=access,
        refresh_token=new_refresh,
        access_max_age=_access_cookie_max_age(expires_in),
        refresh_max_age=settings.REFRESH_COOKIE_MAX_AGE,
    )
    return SessionResponse(access_token=access, expires_in=expires_in, user=user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    clear_auth_cookies(response)


@router.post("/token", response_model=TokenPair, include_in_schema=False)
async def login_token_response(
    response: Response,
    body: UserLogin,
    db: AsyncSession = Depends(get_db),
) -> TokenPair:
    access, refresh, expires_in, _user = await _svc(db).login(body.email, body.password)
    clear_auth_cookies(response)
    return TokenPair(access_token=access, refresh_token=refresh, expires_in=expires_in)


@router.post("/session/validate", response_model=TokenIntrospectionResponse)
async def validate_session(
    request: Request,
    body: TokenIntrospectionRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> TokenIntrospectionResponse:
    token = _access_token_from_request(request, body)
    return _svc(db).introspect_access_token(token)


@router.get("/me", response_model=UserRead)
async def auth_me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
