import os
from pathlib import Path
import pytest

os.environ.update(DATABASE_URL="postgresql+psycopg://u:p@localhost/unused",
                  EMBEDDING_PROVIDER="hash", API_KEY="test-key")


@pytest.fixture
def feed() -> str:
    return (Path(__file__).parent / "fixtures" / "arxiv_results.xml").read_text(encoding="utf-8")