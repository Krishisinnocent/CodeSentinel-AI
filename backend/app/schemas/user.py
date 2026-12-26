from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class UserBase(BaseModel):
    email: str = Field(..., max_length=255, description="User email address", examples=["developer@example.com"])


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Plain text user password", examples=["securepassword123"])


class UserResponse(UserBase):
    id: int = Field(..., description="User unique ID", examples=[1])
    created_at: datetime = Field(..., description="Timestamp when user was registered")

    model_config = ConfigDict(from_attributes=True)
