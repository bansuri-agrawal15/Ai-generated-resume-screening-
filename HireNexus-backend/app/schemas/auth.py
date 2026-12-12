
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class RecruiterRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    company: str = Field(default="", max_length=150)
    role: str = Field(default="", max_length=100)


class RecruiterLogin(BaseModel):
    email: EmailStr
    password: str


class RecruiterResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    company: str = ""
    role: str = ""

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RecruiterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    company: str | None = Field(default=None, max_length=150)
    role: str | None = Field(default=None, max_length=100)
