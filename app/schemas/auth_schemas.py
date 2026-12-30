from typing import Optional

from pydantic import BaseModel, EmailStr, field_validator

from app.models.enums import UserRole


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole
    phone_number: Optional[str] = None

    @field_validator("role")
    @classmethod
    def block_admin_signup(cls, role: UserRole) -> UserRole:
        if role == UserRole.ADMIN:
            raise ValueError("Admin accounts cannot be self-registered")
        return role


class TokenOut(BaseModel):
    access_token: str
    token_type: str
