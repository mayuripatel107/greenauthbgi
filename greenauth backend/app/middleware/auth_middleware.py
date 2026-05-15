"""FastAPI/Starlette JWT middleware: Supabase access tokens, private-route enforcement."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.auth.session import read_access_token
from app.auth.supabase_jwt import verify_supabase_access_token
from app.config import settings

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


def _normalize_path(path: str) -> str:
    p = path.rstrip("/")
    return p if p else "/"


def _api_base() -> str:
    return settings.API_V1_PREFIX.rstrip("/")


def _public_route_set() -> set[tuple[str, str]]:
    base = _api_base()
    return {
        ("GET", f"{base}/health"),
        ("GET", f"{base}/ready"),
        ("POST", f"{base}/auth/register"),
        ("POST", f"{base}/auth/login"),
        ("POST", f"{base}/auth/refresh"),
        ("GET", f"{base}/auth/session"),
        ("POST", f"{base}/auth/token"),
        ("POST", f"{base}/auth/logout"),
        ("POST", f"{base}/auth/session/validate"),
    }


def _is_public_route(method: str, path: str) -> bool:
    normalized = _normalize_path(path)
    if normalized in ("/docs", "/redoc", "/openapi.json", "/favicon.ico"):
        return True
    return (method.upper(), normalized) in _public_route_set()


def _is_under_api_prefix(path: str) -> bool:
    api = _api_base()
    normalized = _normalize_path(path)
    return normalized == api or normalized.startswith(f"{api}/")


def _requires_jwt_for_request(method: str, path: str) -> bool:
    if not settings.JWT_AUTH_MIDDLEWARE_ENABLED:
        return False
    if not _is_under_api_prefix(path):
        return False
    return not _is_public_route(method, path)


def _extract_access_token(request: Request) -> str | None:
    auth = request.headers.get("authorization")
    if auth and auth.lower().startswith("bearer "):
        token = auth[7:].strip()
        if token:
            return token
    return read_access_token(request)


def _claims_indicate_authenticated_user(payload: dict) -> bool:
    if not settings.JWT_AUTH_REQUIRE_SUB:
        return True
    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub.strip():
        return False
    return True


def _json_error(status: int, detail: str, extra_headers: dict | None = None) -> JSONResponse:
    h = {**_SECURITY_HEADERS, **(extra_headers or {})}
    return JSONResponse(status_code=status, content={"detail": detail}, headers=h)


def _unauthorized() -> JSONResponse:
    return _json_error(401, "Not authenticated", {"WWW-Authenticate": "Bearer"})


def _misconfigured() -> JSONResponse:
    return _json_error(503, "JWT verification is not configured (set SUPABASE_JWT_SECRET)")


def _apply_auth_cache_headers(response: Response, path: str) -> None:
    auth_prefix = f"{_api_base()}/auth"
    normalized = _normalize_path(path)
    if normalized == auth_prefix or normalized.startswith(f"{auth_prefix}/"):
        response.headers.setdefault("Cache-Control", "no-store, no-cache, must-revalidate, private")
        response.headers.setdefault("Pragma", "no-cache")
        response.headers.setdefault("Vary", "Origin, Cookie, Authorization")


class JWTAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.scope["type"] != "http":
            return await call_next(request)

        method = request.method.upper()
        path = request.url.path

        if method == "OPTIONS":
            return await call_next(request)

        requires_jwt = _requires_jwt_for_request(method, path)

        request.state.supabase_jwt = None
        request.state.jwt_subject = None

        token = _extract_access_token(request)
        payload = verify_supabase_access_token(token) if token else None

        if payload and _claims_indicate_authenticated_user(payload):
            request.state.supabase_jwt = payload
            request.state.jwt_subject = payload.get("sub")

        if not requires_jwt:
            response = await call_next(request)
            _apply_auth_cache_headers(response, path)
            return response

        if not settings.SUPABASE_JWT_SECRET:
            return _misconfigured()

        if not token or not payload or not _claims_indicate_authenticated_user(payload):
            return _unauthorized()

        response = await call_next(request)
        _apply_auth_cache_headers(response, path)
        return response


AuthContextMiddleware = JWTAuthMiddleware

__all__ = ["JWTAuthMiddleware", "AuthContextMiddleware"]
