from app.ingest.parser import clean_arxiv_id, parse_feed


def test_clean_id_strips_url_and_version():
    assert clean_arxiv_id("http://arxiv.org/abs/2401.00001v3") == "2401.00001"


def test_fixture_parses(feed):
    papers, _ = parse_feed(feed)
    assert papers
    assert all(p["title"] and p["authors"] and p["pdf_url"] for p in papers)


def test_bad_entry_is_rejected():
    xml = '<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>x/abs/1v1</id></entry></feed>'
    papers, rejects = parse_feed(xml)
    assert not papers and rejects[0]["arxiv_id"] == "1"