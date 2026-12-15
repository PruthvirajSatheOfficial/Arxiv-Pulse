import math

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services import llm


def cosine(a: list[float], b: list[float]) -> float:
    if not a or len(a) != len(b):
        return 0.0
    norm = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


def index_unembedded_papers(db: Session, limit: int = 500) -> dict:
    model = llm.embedding_model()
    rows = db.execute(text("""
        SELECT p.arxiv_id, p.title, p.abstract FROM papers p
        LEFT JOIN paper_embeddings e ON e.arxiv_id = p.arxiv_id AND e.model = :model
        WHERE e.arxiv_id IS NULL ORDER BY p.published_at DESC LIMIT :limit
    """), {"model": model, "limit": limit}).mappings().all()
    if rows:
        vectors = llm.embed([f"{r['title']}. {r['abstract']}" for r in rows])
        db.execute(text("""
            INSERT INTO paper_embeddings (arxiv_id, model, embedding)
            VALUES (:arxiv_id, :model, :embedding) ON CONFLICT DO NOTHING
        """), [{"arxiv_id": r["arxiv_id"], "model": model, "embedding": v} for r, v in zip(rows, vectors)])
        db.commit()
    return {"model": model, "indexed": len(rows)}


def search_papers(db: Session, query: str, limit: int = 10, category: str | None = None) -> list[dict]:
    # Cosine similarity runs in Python over the newest 5000 papers; use pgvector beyond that.
    rows = db.execute(text("""
        SELECT p.arxiv_id, p.title, p.abstract, p.published_at, p.pdf_url, p.authors,
               p.primary_category, e.embedding,
               ts_rank(p.search_vector, plainto_tsquery('english', :query), 32) AS fts
        FROM papers p
        LEFT JOIN paper_embeddings e ON e.arxiv_id = p.arxiv_id AND e.model = :model
        WHERE CAST(:category AS TEXT) IS NULL OR p.primary_category = :category
        ORDER BY p.published_at DESC LIMIT 5000
    """), {"query": query, "category": category, "model": llm.embedding_model()}).mappings().all()
    if not rows:
        return []
    query_vec = llm.embed([query])[0]
    results = []
    for row in rows:
        item = dict(row)
        semantic = cosine(query_vec, item.pop("embedding") or [])
        fts = float(item.pop("fts") or 0)
        item["score"] = round(0.6 * semantic + 0.4 * fts, 4)
        if fts > 0 or semantic > 0:
            results.append(item)
    return sorted(results, key=lambda r: r["score"], reverse=True)[:limit]


def answer_rag(db: Session, question: str, top_k: int = 5, category: str | None = None) -> dict:
    index_unembedded_papers(db)
    papers = search_papers(db, question, top_k, category)
    if not papers:
        return {"question": question, "answer": "No matching papers found.", "citations": []}
    context = "\n\n".join(f"[{p['arxiv_id']}] {p['title']}\n{p['abstract']}" for p in papers)
    answer = llm.generate(question, context) or "\n".join(
        f"[{p['arxiv_id']}] {p['title']}: {p['abstract'][:250]}..." for p in papers)
    keys = ("arxiv_id", "title", "pdf_url", "score")
    return {"question": question, "answer": answer, "citations": [{k: p[k] for k in keys} for p in papers]}