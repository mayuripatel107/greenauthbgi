from typing import Any

from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserRead


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in: int | None = None


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class SessionResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int | None = None
    user: UserRead


class RegisterResponse(BaseModel):
    session_active: bool
    email_confirmation_required: bool = False
    message: str | None = None
    access_token: str | None = None
    token_type: str = "bearer"
    expires_in: int | None = None
    user: UserRead


class TokenIntrospectionRequest(BaseModel):
    access_token: str | None = Field(
        default=None,
        description="Optional; defaults to Authorization bearer or access cookie",
    )


class TokenIntrospectionResponse(BaseModel):
    valid: bool
    subject: str | None = None
    claims: dict[str, Any] | None = None
