from __future__ import annotations

import hashlib
import math
import re
from typing import Any
import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import get_settings


def _hash_embedding(text_value: str, dim: int) -> list[float]:
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9_]+", text_value.lower())
    if not tokens:
        return vec
    for token in tokens:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=16).digest()
        idx = int.from_bytes(digest[:8], "little") % dim
        sign = 1.0 if digest[8] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec] if norm > 0 else vec


def embed_texts(texts: list[str]) -> tuple[str, list[list[float]]]:
    settings = get_settings()

    if settings.embedding_provider == "gemini" and settings.gemini_api_key:
        model = settings.gemini_embedding_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"
        vectors: list[list[float]] = []

        for item_text in texts:
            response = httpx.post(
                url,
                headers={
                    "x-goog-api-key": settings.gemini_api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "model": f"models/{model}",
                    "content": {
                        "parts": [{"text": item_text}]
                    },
                },
                timeout=30,
            )
            response.raise_for_status()
            values = response.json()["embedding"]["values"]
            vectors.append(values)

        return model, vectors

    if settings.embedding_provider == "openai" and settings.openai_api_key:
        response = httpx.post(
            "https://api.openai.com/v1/embeddings",
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={"model": settings.openai_embedding_model, "input": texts},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()["data"]
        vectors = [item["embedding"] for item in data]
        return settings.openai_embedding_model, vectors

    vectors = [_hash_embedding(t, settings.embedding_dim) for t in texts]
    return settings.embedding_model, vectors
    

def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def index_unembedded_papers(db: Session, limit: int = 500) -> dict[str, Any]:
    model_name, _ = embed_texts(["probe"])
    rows = db.execute(
        text(
            """
            SELECT p.arxiv_id, p.title, p.abstract
            FROM papers p
            LEFT JOIN paper_embeddings pe
                ON pe.arxiv_id = p.arxiv_id AND pe.model = :model
            WHERE pe.arxiv_id IS NULL
            LIMIT :limit
            """
        ),
        {"model": model_name, "limit": limit},
    ).mappings().all()

    if not rows:
        return {"model": model_name, "indexed": 0}

    payload_texts = [f"{r['title']}. {r['abstract']}" for r in rows]
    model_name, vectors = embed_texts(payload_texts)

    for row, vec in zip(rows, vectors):
        db.execute(
            text(
                """
                INSERT INTO paper_embeddings (arxiv_id, model, embedding)
                VALUES (:arxiv_id, :model, :embedding)
                ON CONFLICT (arxiv_id, model) DO UPDATE SET
                    embedding = EXCLUDED.embedding,
                    created_at = NOW()
                """
            ),
            {"arxiv_id": row["arxiv_id"], "model": model_name, "embedding": vec},
        )

    db.commit()
    return {"model": model_name, "indexed": len(rows)}


def search_papers(
    db: Session,
    query: str,
    limit: int = 10,
    category: str | None = None,
) -> list[dict[str, Any]]:
    sql = """
        SELECT
            p.arxiv_id,
            p.title,
            p.abstract,
            p.published_at,
            p.pdf_url,
            p.authors,
            p.primary_category,
            ts_rank(p.search_vector, plainto_tsquery('english', :query)) AS fts_score,
            pe.embedding
        FROM papers p
        LEFT JOIN paper_embeddings pe
            ON pe.arxiv_id = p.arxiv_id
        WHERE (:category IS NULL OR p.primary_category = :category)
          AND (
              p.search_vector @@ plainto_tsquery('english', :query)
              OR pe.embedding IS NOT NULL
          )
        ORDER BY fts_score DESC, p.published_at DESC NULLS LAST
        LIMIT :candidate_limit
    """
    candidates = db.execute(
        text(sql),
        {"query": query, "category": category, "candidate_limit": max(limit * 4, 25)},
    ).mappings().all()

    if not candidates:
        fallback = db.execute(
            text(
                """
                SELECT arxiv_id, title, abstract, published_at, pdf_url, authors, primary_category
                FROM papers
                WHERE (:category IS NULL OR primary_category = :category)
                  AND (title ILIKE :pattern OR abstract ILIKE :pattern)
                ORDER BY published_at DESC NULLS LAST
                LIMIT :limit
                """
            ),
            {"category": category, "pattern": f"%{query}%", "limit": limit},
        ).mappings().all()
        return [dict(r, score=0.1) for r in fallback]

    _, query_vecs = embed_texts([query])
    query_vec = query_vecs[0]

    scored: list[dict[str, Any]] = []
    for row in candidates:
        item = dict(row)
        vec = item.pop("embedding", None)
        fts_score = float(item.pop("fts_score", 0.0) or 0.0)
        sem_score = _cosine_similarity(query_vec, list(vec)) if vec else 0.0
        item["score"] = round(0.6 * sem_score + 0.4 * min(fts_score, 1.0), 4)
        scored.append(item)

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:limit]


def answer_rag(
    db: Session,
    question: str,
    top_k: int = 5,
    category: str | None = None,
) -> dict[str, Any]:
    # Ensure embeddings exist for available papers
    index_unembedded_papers(db)
    contexts = search_papers(db, query=question, limit=top_k, category=category)

    if not contexts:
        return {
            "question": question,
            "answer": "No matching papers were found in the database to answer this question.",
            "citations": [],
        }

    settings = get_settings()
    context_block = "\n\n".join(
        f"[{c['arxiv_id']}] {c['title']} ({c['primary_category']}, {c['published_at']})\n{c['abstract']}"
        for c in contexts
    )

    if settings.embedding_provider == "openai" and settings.openai_api_key:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.openai_chat_model,
                "temperature": 0.2,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Answer strictly from the provided arXiv paper excerpts. "
                            "Cite paper IDs like [2612.17347] for claims. "
                            "If the excerpts do not support a claim, say so explicitly."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Question: {question}\n\nExcerpts:\n{context_block}",
                    },
                ],
            },
            timeout=45,
        )
        response.raise_for_status()
        answer_text = response.json()["choices"][0]["message"]["content"]
    else:
        # Extractive grounded synthesis when no external LLM API key is configured
        highlights = [
            f"- **[{c['arxiv_id']}] {c['title']}**: {c['abstract'][:260].rstrip()}..."
            for c in contexts
        ]
        answer_text = (
            f"Grounded summary for \"{question}\" from {len(contexts)} retrieved papers:\n"
            + "\n".join(highlights)
        )

    return {
        "question": question,
        "answer": answer_text,
        "citations": [
            {
                "arxiv_id": c["arxiv_id"],
                "title": c["title"],
                "primary_category": c["primary_category"],
                "pdf_url": c["pdf_url"],
                "score": c["score"],
            }
            for c in contexts
        ],
    }
