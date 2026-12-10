import re
import xml.etree.ElementTree as ET
from datetime import datetime

ns = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}


def clean_arxiv_id(raw: str) -> str:
    raw = raw.split('/abs/', 1)[-1]
    return re.sub(r'v\d+$', '', raw)


def clean_text(text: str) -> str:
    return ' '.join(text.split())


def get_text(entry, tag):
    text = entry.findtext(tag, namespaces=ns)
    if text is None or not text.strip():
        raise ValueError(f'missing {tag}')
    return text


def parse_feed(xml_text: str):
    entries = ET.fromstring(xml_text).findall('atom:entry', ns)
    papers = []
    rejects = []
    for entry in entries:
        arxiv_id = None
        try:
            arxiv_id = clean_arxiv_id(get_text(entry, 'atom:id').strip())
            title = clean_text(get_text(entry, 'atom:title'))
            abstract = clean_text(get_text(entry, 'atom:summary'))
            published_at = datetime.fromisoformat(get_text(entry, 'atom:published').strip())
            updated_at = datetime.fromisoformat(get_text(entry, 'atom:updated').strip())

            pdf_url = None
            for link in entry.findall('atom:link', ns):
                if link.attrib.get('type') == 'application/pdf':
                    pdf_url = link.attrib.get('href')
                    break
            if pdf_url is None:
                raise ValueError('no pdf link')

            pc = entry.find('arxiv:primary_category', ns)
            if pc is None or not pc.get('term'):
                raise ValueError('missing primary category')
            primary_category = pc.get('term')

            authors = [clean_text(get_text(author, 'atom:name')) for author in entry.findall('atom:author', ns)]
            if not authors:
                raise ValueError('no authors')

            papers.append({
                "arxiv_id": arxiv_id,
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "primary_category": primary_category,
                "pdf_url": pdf_url,
                "published_at": published_at,
                "updated_at": updated_at,
            })
        except ValueError as exc:
            rejects.append({"arxiv_id": arxiv_id, "reason": str(exc)})
    return papers, rejects