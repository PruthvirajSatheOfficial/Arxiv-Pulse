from typing import Any
from fastapi.testclient import TestClient
from app.core.config import get_settings
from app.db.database import get_db
from app.ingest.load import save_papers
from app.ingest.parser import parse_feed
from app.main import app
from app.services import llm
from app.services.search import cosine


class FakeDB:
    calls = 0
    committed = False

    def execute(self, statement: Any, parameters: Any = None, *args: Any, **kwargs: Any) -> Any:
        self.calls += 1

    def commit(self) -> None:
        self.committed = True


def test_save_papers(feed):
    db, (papers, _) = FakeDB(), parse_feed(feed)
    assert save_papers(db, papers) == len(papers) == db.calls
    assert db.committed


def test_hash_embedding_similarity():
    a, b = llm.embed(["graph neural networks", "graph neural networks"])
    assert round(cosine(a, b), 5) == 1


def test_protected_routes_need_key():
    settings = get_settings()
    previous_key = settings.api_key
    settings.api_key = "test-secret-key"
    app.dependency_overrides[get_db] = lambda: None
    try:
        client = TestClient(app)
        assert client.post("/api/v1/papers/rag", json={"question": "x"}).status_code == 401
        assert client.get("/health").status_code == 200
    finally:
        settings.api_key = previous_key
        app.dependency_overrides.clear()
