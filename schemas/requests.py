from typing import Optional

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    domain: Optional[str] = Field(
        default=None,
        description="Target domain/category (e.g. 'ml', 'dl', 'nlp', 'cv', 'statistics', 'genai', 'ainews')",
    )
    topic: Optional[str] = Field(
        default=None,
        description="Override topic. If not provided, agents will query history/sourcing APIs to auto-select.",
    )
    dry_run: bool = Field(
        default=False,
        description="Dry run mode. Skip actual LLM completions and file storage uploads.",
    )
    date: Optional[str] = Field(
        default=None,
        description="Target date in YYYY-MM-DD format (defaults to current date in IST).",
    )


class UserRegisterRequest(BaseModel):
    email: str = Field(..., description="User's email address")
    password: str = Field(..., min_length=6, description="Raw password (min 6 chars)")
    full_name: Optional[str] = Field(default=None, description="Full display name")
    role: Optional[str] = Field(
        default="editor", description="User role: 'admin', 'editor', 'reader'"
    )


class UserLoginRequest(BaseModel):
    email: str = Field(..., description="Registered email address")
    password: str = Field(..., description="Raw password")
