from urllib.parse import urlparse

from fastapi import Response
from starlette.requests import Request

from app.config import settings


def _same_site_literal() -> str:
    s = settings.COOKIE_SAMESITE.lower()
    if s not in ("lax", "strict", "none"):
        return "lax"
    return s


def _cookie_common() -> dict:
    path = settings.cookie_path_resolved()
    common: dict = {
        "path": path,
        "httponly": True,
        "secure": settings.COOKIE_SECURE,
        "samesite": _same_site_literal(),
    }
    if settings.COOKIE_DOMAIN:
        common["domain"] = settings.COOKIE_DOMAIN
    return common


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    access_max_age: int,
    refresh_max_age: int,
) -> None:
    common = _cookie_common()
    response.set_cookie(
        key=settings.ACCESS_TOKEN_COOKIE_NAME,
        value=access_token,
        max_age=access_max_age,
        **common,
    )
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        max_age=refresh_max_age,
        **common,
    )


def clear_auth_cookies(response: Response) -> None:
    path = settings.cookie_path_resolved()
    kwargs: dict = {"path": path}
    if settings.COOKIE_DOMAIN:
        kwargs["domain"] = settings.COOKIE_DOMAIN
    response.delete_cookie(settings.ACCESS_TOKEN_COOKIE_NAME, **kwargs)
    response.delete_cookie(settings.REFRESH_TOKEN_COOKIE_NAME, **kwargs)


def read_refresh_token(request: Request) -> str | None:
    v = request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    return v.strip() if v else None


def read_access_token(request: Request) -> str | None:
    v = request.cookies.get(settings.ACCESS_TOKEN_COOKIE_NAME)
    return v.strip() if v else None


def safe_redirect_url(raw: str | None) -> str | None:
    if not raw:
        return None
    allow = settings.redirect_allowlist()
    if not allow:
        return None
    try:
        p = urlparse(raw)
    except Exception:
        return None
    if p.scheme not in ("http", "https"):
        return None
    origin = f"{p.scheme}://{p.netloc}".rstrip("/")
    if origin in {a.rstrip("/") for a in allow}:
        return raw
    return None
