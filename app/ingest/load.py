import json
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.orm import Session


def _to_date(value):
    return value.date() if isinstance(value, datetime) else value


def save_papers(db: Session, papers: list[dict]) -> int:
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
