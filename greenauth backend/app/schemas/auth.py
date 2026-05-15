"""Backward-compatible re-exports; prefer ``app.schemas.auth_schema``."""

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

__all__ = [
    "RefreshRequest",
    "RegisterResponse",
    "SessionResponse",
    "TokenIntrospectionRequest",
    "TokenIntrospectionResponse",
    "TokenPair",
    "UserLogin",
    "UserRegister",
]
