from typing import Any

from jose import JWTError, jwt

from app.config import settings


def verify_supabase_access_token(token: str) -> dict[str, Any] | None:
    if not settings.SUPABASE_JWT_SECRET or not token:
        return None
    try:
        return jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience=settings.JWT_AUDIENCE,
            options={"verify_aud": True},
        )
    except JWTError:
        return None


def role_from_jwt_payload(payload: dict[str, Any]) -> str:
    app_meta = payload.get("app_metadata") or {}
    if isinstance(app_meta, dict):
        r = app_meta.get("role") or app_meta.get("user_role")
        if isinstance(r, str) and r:
            return r
    user_meta = payload.get("user_metadata") or {}
    if isinstance(user_meta, dict):
        r = user_meta.get("role")
        if isinstance(r, str) and r:
            return r
    return "user"
