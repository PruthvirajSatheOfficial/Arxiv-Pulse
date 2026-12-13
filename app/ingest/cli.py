import argparse
import logging
import time
from app.core.config import get_settings
from app.db.database import SessionLocal
from app.ingest.arxiv_client import fetch_page
from app.ingest.load import count_existing, finish_run, save_papers, start_run
from app.ingest.parser import parse_feed
from app.services.search import index_unembedded_papers

log = logging.getLogger("ingest")


def ingest(category: str, max_results: int) -> None:
    with SessionLocal() as db:
        run_id = start_run(db, category)
        try:
            papers, rejects = parse_feed(fetch_page(category, 0, max_results))
            existing = count_existing(db, [p["arxiv_id"] for p in papers])
            saved = save_papers(db, papers)
            finish_run(db, run_id, "completed", len(papers) + len(rejects),
                       saved - existing, existing, rejects)
            log.info("%s: saved %d, rejected %d", category, saved, len(rejects))
        except Exception as error:
            db.rollback()
            finish_run(db, run_id, "failed", error=str(error))
            raise
        log.info("indexed %d", index_unembedded_papers(db, max_results)["indexed"])


def main() -> None:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Ingest arXiv papers")
    parser.add_argument("--category", action="append", help="repeatable, e.g. cs.LG")
    parser.add_argument("--max-results", type=int, default=settings.default_max_results)
    parser.add_argument("--every-hours", type=float, help="keep running on this interval")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    while True:
        for i, category in enumerate(args.category or [settings.default_category]):
            if i:
                time.sleep(3)  # arXiv asks clients to space out requests
            try:
                ingest(category, args.max_results)
            except Exception:
                log.exception("ingest failed for %s", category)
                if not args.every_hours:
                    raise SystemExit(1)
        if not args.every_hours:
            break
        time.sleep(args.every_hours * 3600)


if __name__ == "__main__":
    main()