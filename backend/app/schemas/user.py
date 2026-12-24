from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)


class TokenResponse(BaseModel):
    token: str
    token_type: str = "bearer"
    expires_in: int


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=150)
    date_of_birth: date | None = None
    phone_number: str | None = Field(default=None, max_length=20)
    education_level: str | None = Field(default=None, max_length=100)
    profile_image: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    email: EmailStr
    account_status: str
    email_verified: bool
    created_at: datetime
    profile: UserProfileUpdate | None = None
