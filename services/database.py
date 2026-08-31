import json
from typing import Any, Dict, List, Optional

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from config.logger import get_logger
from config.settings import app_settings
from models import Article, Base, User

logger = get_logger(__name__)


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


DATABASE_URL = app_settings.DATABASE_URL
try:
    if DATABASE_URL.startswith("sqlite"):
        engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
    else:
        engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        pass
except Exception as e:
    logger.warning(
        f"[DB] Primary database connection failed ({e}). Falling back to local SQLite 'agentwire.db'."
    )
    DATABASE_URL = "sqlite:///./agentwire.db"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class DatabaseService:
    """
    A unified data service wrapping database interactions for LangGraph agents.
    Replaces R2StorageService.
    """

    def __init__(self):
        self.db = SessionLocal()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.db.close()

    def close(self):
        self.db.close()

    def get_all_domains_last_updated(self) -> Dict[str, str]:
        """
        Scans all domains (from config tags) and returns the latest update dates from the DB.
        """
        try:
            latest_dates = {}
            for domain_slug in app_settings.tags.model_dump().keys():
                if domain_slug == "ainews":
                    continue

                # Query the max date for the current domain
                result = (
                    self.db.query(func.max(Article.date))
                    .filter(Article.domain == domain_slug)
                    .scalar()
                )
                latest_dates[domain_slug] = result if result else "Never"
            return latest_dates
        except Exception as e:
            self.db.rollback()
            logger.error(f"[DB ERROR] get_all_domains_last_updated failed: {e}")
            return {}

    def get_recent_history(self, domain: str, limit: int = 3) -> List[Dict[str, Any]]:
        """
        Fetches the N most recent articles for a specific domain to give prompting context.
        """
        try:
            articles = (
                self.db.query(Article)
                .filter(Article.domain == domain)
                .order_by(Article.date.desc(), Article.id.desc())
                .limit(limit)
                .all()
            )
            return [
                {"title": a.title, "topic": a.topic, "subtopics": a.subtopics}
                for a in articles
            ]
        except Exception as e:
            self.db.rollback()
            logger.error(f"[DB ERROR] get_recent_history failed: {e}")
            return []

    def save_article(
        self,
        domain: str,
        topic: str,
        subtopics: str,
        title: str,
        description: str,
        content: str,
        date: str,
        tags: List[str],
        read_time: str,
        slug: str,
        user_id: Optional[int] = None,
    ) -> bool:
        """
        Saves an article to the PostgreSQL database.
        Performs an upsert: updates the article if the slug already exists, otherwise inserts a new record.
        """
        try:
            # Check if an article with this slug already exists
            existing_article = (
                self.db.query(Article).filter(Article.slug == slug).first()
            )

            if existing_article:
                # Update existing article
                existing_article.domain = domain
                existing_article.topic = topic
                existing_article.subtopics = subtopics
                existing_article.title = title
                existing_article.description = description
                existing_article.content = content
                existing_article.date = date
                existing_article.tags = tags
                existing_article.read_time = read_time
                if user_id is not None:
                    existing_article.user_id = user_id
                logger.info(f"[DB] Updating existing article with slug: {slug}")
            else:
                # Insert new article
                new_article = Article(
                    domain=domain,
                    topic=topic,
                    subtopics=subtopics,
                    title=title,
                    description=description,
                    content=content,
                    date=date,
                    tags=tags,
                    read_time=read_time,
                    slug=slug,
                    user_id=user_id,
                )
                self.db.add(new_article)
                logger.info(f"[DB] Saving new article to database: {slug}")

            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"[ERROR] Failed to save article to DB: {e}")
            return False
