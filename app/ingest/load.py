import json
from datetime import datetime
from typing import Any, Protocol
from sqlalchemy import text

class DBConnection(Protocol):
    def execute(self, statement: Any, parameters: Any = None, *args: Any, **kwargs: Any) -> Any: ...
    def commit(self) -> None: ...


def _to_date(value):
    return value.date() if isinstance(value, datetime) else value


def save_papers(db: DBConnection, papers: list[dict]) -> int:
    count = 0
    for paper in papers:
        authors = json.dumps(paper["authors"]) if isinstance(paper["authors"], list) else str(paper["authors"])
        db.execute(
            text(
                """
                INSERT INTO papers (
                    arxiv_id, title, abstract, published_at, updated_at,
                    pdf_url, authors, primary_category
                )
                VALUES (
                    :arxiv_id, :title, :abstract, :published_at, :updated_at,
                    :pdf_url, :authors, :primary_category
                )
                ON CONFLICT (arxiv_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    abstract = EXCLUDED.abstract,
                    published_at = EXCLUDED.published_at,
                    updated_at = EXCLUDED.updated_at,
                    pdf_url = EXCLUDED.pdf_url,
                    authors = EXCLUDED.authors,
                    primary_category = EXCLUDED.primary_category
                """
            ),
            {
                **paper,
                "published_at": _to_date(paper["published_at"]),
                "authors": authors,
            },
        )
        count += 1

    db.commit()
    return count


def start_run(db: DBConnection, category: str) -> int:
    run_id = db.execute(
        text("INSERT INTO ingest_runs (category) VALUES (:c) RETURNING id"),
        {"c": category},
    ).scalar_one()
    db.commit()
    return run_id


def finish_run(
    db: DBConnection,
    run_id: int,
    status: str,
    fetched: int = 0,
    inserted: int = 0,
    updated: int = 0,
    rejects: list[dict] | None = None,
    error: str | None = None,
) -> None:
    rejects = rejects or []
    for reject in rejects:
        db.execute(
            text(
                "INSERT INTO rejected_records (run_id, arxiv_id, reason) "
                "VALUES (:run_id, :arxiv_id, :reason)"
            ),
            {"run_id": run_id, **reject},
        )
    db.execute(
        text(
            """
            UPDATE ingest_runs SET status = :status, finished_at = CURRENT_TIMESTAMP, fetched = :fetched,
                   inserted = :inserted, updated = :updated, rejected = :rejected, error = :error
            WHERE id = :id
            """
        ),
        {
            "id": run_id,
            "status": status,
            "fetched": fetched,
            "inserted": inserted,
            "updated": updated,
            "rejected": len(rejects),
            "error": error,
        },
    )
    db.commit()


def count_existing(db: DBConnection, ids: list[str]) -> int:
    return db.execute(text("SELECT count(*) FROM papers WHERE arxiv_id = ANY(:ids)"), {"ids": ids}).scalar_one()
