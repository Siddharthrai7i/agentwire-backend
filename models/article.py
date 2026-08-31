from datetime import datetime
from typing import Any, Dict

from sqlalchemy import (JSON, Column, DateTime, ForeignKey, Integer, String,
                        Text)
from sqlalchemy.orm import relationship

from models.base import Base


class Article(Base):
    """SQLAlchemy model for the articles table."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    domain = Column(String(50), nullable=False, index=True)
    topic = Column(String(255), nullable=False)
    subtopics = Column(Text, default="")
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    content = Column(Text, nullable=False)  # Stores the full raw markdown text
    date = Column(String(20), nullable=False)  # Format: YYYY-MM-DD
    tags = Column(JSON, default=list)  # List of string tags
    read_time = Column(String(20), nullable=False)
    slug = Column(String(255), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    user = relationship("User", back_populates="articles")

    def to_dict(self) -> Dict[str, Any]:
        """Convert the article model to a dictionary representation matching the original JSON structure."""
        return {
            "author": {
                "id": self.user.id if self.user else None,
                "name": self.user.full_name if self.user else "System / Anonymous",
                "email": self.user.email if self.user else None,
            },
            "id": self.slug,
            "category": self.domain,
            "topic": self.topic,
            "subtopics": self.subtopics,
            "title": self.title,
            "description": self.description,
            "date": self.date,
            "tags": self.tags,
            "readTime": self.read_time,
            "file": f"db://articles/{self.slug}",
            "content": self.content,
        }
