from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class GenerateResponse(BaseModel):
    message: str
    status: str
    details: Dict[str, Any]


class ArticleResponse(BaseModel):
    id: str
    category: str
    topic: str
    subtopics: Optional[str] = ""
    title: str
    description: Optional[str] = ""
    date: str
    tags: List[str] = []
    readTime: str
    file: str
    content: str


class HealthResponse(BaseModel):
    status: str
    timestamp: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    role: str
    is_active: bool
    created_at: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
