import httpx

arxiv_base_url = "https://export.arxiv.org/api/query"
headers = {"User-Agent": "arxivpulse/0.1 (pruthvirajsathe96@gmail.com)"} 
def _get(url: str, params: dict, headers: dict, timeout: int = 30) -> str:
    response = httpx.get(url, params=params, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.text

def fetch_page(category: str, start: int, max_results: int) -> str:
    params = {
        "search_query": f"cat:{category}",
        "start": start,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    return _get(arxiv_base_url, params=params, headers=headers)
