from typing import Any, Dict, List, Optional, TypedDict


class ArticleState(TypedDict, total=False):
    # Core Metadata
    user_id: Optional[int]
    domain: str
    topic: str
    subtopics: str
    date: str
    schedule: Dict[str, Any]
    dry_run: bool

    # News Context
    recent_blogs: List[str]
    news_data: str

    # Generation State
    title: str
    description: str
    tags: List[str]  # Made List[str] to align with standard tags like 'ml', 'ai'
    slug: str
    content: str
    read_time: str

    # Validation Loop
    validator_feedback: str
    revision_count: int
    revision_needed: bool

    # Final Output
    md_path: str
