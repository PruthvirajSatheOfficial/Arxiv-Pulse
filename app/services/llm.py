import hashlib
import math
import re
import httpx
from app.core.config import get_settings

GEMINI = "https://generativelanguage.googleapis.com/v1beta/models"
OPENAI = "https://api.openai.com/v1"
PROMPT = ("Answer only from the arXiv excerpts. Cite paper IDs in square brackets. "
          "If the excerpts do not support an answer, say so.")


def provider() -> str:
    s = get_settings()
    keys = {"gemini": s.gemini_api_key, "openai": s.openai_api_key}
    return s.embedding_provider if keys.get(s.embedding_provider) else "hash"


def embedding_model() -> str:
    s = get_settings()
    return {"gemini": s.gemini_embedding_model, "openai": s.openai_embedding_model,
            "hash": f"hash-{s.embedding_dim}"}[provider()]


def _post(url: str, headers: dict, body: dict) -> dict:
    response = httpx.post(url, headers=headers, json=body, timeout=60)
    response.raise_for_status()
    return response.json()


def _hash_embedding(value: str) -> list[float]:
    vec = [0.0] * get_settings().embedding_dim
    for token in re.findall(r"[a-z0-9]+", value.lower()):
        digest = hashlib.blake2b(token.encode(), digest_size=16).digest()
        vec[int.from_bytes(digest[:8], "little") % len(vec)] += 1 if digest[8] % 2 else -1
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


def embed(texts: list[str]) -> list[list[float]]:
    s, name, model = get_settings(), provider(), embedding_model()
    if name == "hash":
        return [_hash_embedding(t) for t in texts]
    vectors = []
    for i in range(0, len(texts), 100):
        batch = texts[i:i + 100]
        if name == "gemini":
            data = _post(f"{GEMINI}/{model}:batchEmbedContents", {"x-goog-api-key": s.gemini_api_key},
                         {"requests": [{"model": f"models/{model}", "content": {"parts": [{"text": t}]}}
                                       for t in batch]})
            vectors += [e["values"] for e in data["embeddings"]]
        else:
            data = _post(f"{OPENAI}/embeddings", {"Authorization": f"Bearer {s.openai_api_key}"},
                         {"model": model, "input": batch})
            vectors += [d["embedding"] for d in data["data"]]
    return vectors


def generate(question: str, context: str) -> str | None:
    """Return an LLM answer, or None when no provider is configured."""
    s, name = get_settings(), provider()
    user = f"Question: {question}\n\nExcerpts:\n{context}"
    if name == "gemini":
        data = _post(f"{GEMINI}/{s.gemini_chat_model}:generateContent", {"x-goog-api-key": s.gemini_api_key},
                     {"systemInstruction": {"parts": [{"text": PROMPT}]},
                      "contents": [{"role": "user", "parts": [{"text": user}]}]})
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    if name == "openai":
        data = _post(f"{OPENAI}/chat/completions", {"Authorization": f"Bearer {s.openai_api_key}"},
                     {"model": s.openai_chat_model, "messages": [
                         {"role": "system", "content": PROMPT}, {"role": "user", "content": user}]})
        return data["choices"][0]["message"]["content"]
    return None