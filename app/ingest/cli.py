from app.db.database import SessionLocal
from app.ingest.arxiv_client import fetch_page
from app.ingest.load import save_papers
from app.ingest.parser import parse_feed

xml_text = fetch_page(category="cs.AI", start=0, max_results=100)
papers, rejects = parse_feed(xml_text)

db = SessionLocal()
try:
    saved = save_papers(db, papers)  
finally:
    db.close()
