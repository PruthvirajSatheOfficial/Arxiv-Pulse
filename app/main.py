import logging
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from app.routers import papers

app = FastAPI(title=get_settings().app_name)
app.include_router(papers.router, prefix="/api/v1")


@app.exception_handler(httpx.HTTPError)
def provider_error(request: Request, error: httpx.HTTPError):
    logging.getLogger(__name__).error("AI provider failed: %s", error)
    return JSONResponse(status_code=502, content={"detail": "AI provider request failed"})


@app.get("/health")
def health():
    return {"status": "ok"}