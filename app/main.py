from fastapi import FastAPI
from app.core.config import get_settings
from app.routers import papers

settings = get_settings()
app = FastAPI(title=settings.app_name)
app.include_router(papers.router, prefix="/api/v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
