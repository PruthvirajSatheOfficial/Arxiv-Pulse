import secrets
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.database import get_db
from app.services.search import answer_rag, index_unembedded_papers, search_papers

router = APIRouter(prefix="/papers", tags=["papers"])


def require_key(key: str | None = Depends(APIKeyHeader(name="X-API-Key", auto_error=False))):
    expected = get_settings().api_key
    if not expected or not key or not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class RagRequest(BaseModel):
    question: str
    top_k: int = 5
    category: str | None = None


@router.get("/search")
def search(
    q: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return {"query": q, "results": search_papers(db, query=q, limit=limit, category=category)}


@router.post("/index-embeddings", dependencies=[Depends(require_key)])
def index_embeddings(limit: int = Query(500, ge=1, le=5000), db: Session = Depends(get_db)):
    return index_unembedded_papers(db, limit=limit)


@router.post("/rag", dependencies=[Depends(require_key)])
def rag_query(payload: RagRequest, db: Session = Depends(get_db)):
    return answer_rag(
        db,
        question=payload.question,
        top_k=payload.top_k,
        category=payload.category,
    )
