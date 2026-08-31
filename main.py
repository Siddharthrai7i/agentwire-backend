import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from models.user import User
from services.auth import get_current_user

ROOT_DIR = Path(__file__).parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


from config.logger import get_logger
from routers.auth import router as auth_router
from services.database import Article, Base, SessionLocal, engine, get_db

logger = get_logger(__name__)

from graph.graph import graph

app = FastAPI(
    title="AgentWire API Backend",
    description="REST API service to trigger the autonomous multi-agent blog generator via LangGraph.",
    version="1.0.0",
)

app.include_router(auth_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from schemas import GenerateRequest, GenerateResponse


def get_today_ist() -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).strftime("%Y-%m-%d")


@app.get("/health")
def health_check():
    """Basic health check API."""
    return {
        "status": "healthy",
        "service": "AgentWire-Backend",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/generate", response_model=GenerateResponse, status_code=200)
def generate_blog(
    request: GenerateRequest, current_user: User = Depends(get_current_user)
):
    """
    Synchronously triggers the multi-agent graph pipeline.
    This will block the response until the validation and compilation completes.
    """
    date_str = request.date or get_today_ist()

    initial_state = {
        "date": date_str,
        "dry_run": request.dry_run,
        "user_id": current_user.id,
    }

    if request.domain:
        initial_state["domain"] = request.domain
    if request.topic:
        initial_state["topic"] = request.topic

    # Configure Thread ID
    thread_id = f"agentwire-sync-{date_str}-{int(datetime.now().timestamp())}"
    config = {"configurable": {"thread_id": thread_id}}

    try:
        final_state = graph.invoke(initial_state, config=config)

        return GenerateResponse(
            message="Article generated successfully!",
            status="completed",
            details={
                "title": final_state.get("title", "N/A"),
                "domain": final_state.get("domain", "N/A"),
                "read_time": final_state.get("read_time", "N/A"),
                "slug": final_state.get("slug", "N/A"),
                "md_path": final_state.get("md_path", "N/A"),
                "dry_run": request.dry_run,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Graph execution failed: {str(e)}")


@app.post("/generate/async", status_code=202)
def generate_blog_async(
    request: GenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
):
    """
    Triggers the multi-agent graph asynchronously in the background.
    Returns immediately with an 'accepted' status.
    """

    def run_graph_task(state_data: dict, thread_conf: dict):
        try:
            logger.info(f"[Async Queue] Starting generation for target: {state_data}")
            graph.invoke(state_data, config=thread_conf)
            logger.info("[Async Queue] Generation complete.")
        except Exception as err:
            logger.error(f"[Async Queue Error] Execution failed: {err}")

    date_str = request.date or get_today_ist()
    state = {"date": date_str, "dry_run": request.dry_run, "user_id": current_user.id}

    if request.domain:
        state["domain"] = request.domain
    if request.topic:
        state["topic"] = request.topic

    thread_id = f"agentwire-async-{date_str}-{int(datetime.now().timestamp())}"
    config = {"configurable": {"thread_id": thread_id}}

    background_tasks.add_task(run_graph_task, state, config)
    return {
        "message": "Blog generation task successfully queued in the background.",
        "status": "accepted",
        "thread_id": thread_id,
    }


@app.get("/articles/me")
def list_articles(
    category: Optional[str] = None,
    my_articles: Optional[bool] = False,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Article)
        .filter(Article.user_id == current_user.id)
        .order_by(Article.date.desc())
    )
    if category:
        query = query.filter(Article.domain == category)
    # elif my_articles and current_user:
    #     query = query.filter(Article.user_id == current_user.id)

    articles = query.order_by(Article.date.desc(), Article.id.desc()).all()
    return [a.to_dict() for a in articles]


@app.get("/articles/{slug}")
def get_article(slug: str, db: Session = Depends(get_db)):
    """
    Retrieve a specific article's full contents and details by slug.
    """
    article = db.query(Article).filter(Article.slug == slug).first()
    if not article:
        raise HTTPException(
            status_code=404, detail=f"Article with slug '{slug}' not found."
        )
    return article.to_dict()


@app.delete("/articles/{slug}")
def delete_article(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    article = db.query(Article).filter(Article.slug == slug).first()

    if not article:
        raise HTTPException(
            status_code=404, detail=f"Article with slug '{slug}' not found."
        )
    if article.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=403, detail="You are not authorized to delete this article."
        )

    db.delete(article)
    db.commit()
    return {"message": "Article deleted successfully."}


FRONTEND_DIR = ROOT_DIR.parent / "agentwire-frontend"
if not FRONTEND_DIR.exists():
    FRONTEND_DIR = ROOT_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
