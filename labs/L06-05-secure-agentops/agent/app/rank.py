from __future__ import annotations

import os

import httpx


class TeiReranker:
    """Ranks candidate texts against a query via a Text Embeddings Inference
    `/rerank` endpoint (cross-encoder, e.g. BAAI/bge-reranker-base).

    Sovereign by design: the model runs in the local `ranker` container, no
    document or prompt ever leaves the lab network. All failures return None
    so callers can fall back to recency ordering — ranking is an enhancement,
    never a single point of failure for the agent.
    """

    name = "tei"

    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def rank(self, query: str, texts: list[str]) -> list[int] | None:
        """Return candidate indices ordered by descending relevance, or None."""
        if not texts:
            return []
        try:
            response = httpx.post(
                f"{self.base_url}/rerank",
                json={"query": query, "texts": texts, "truncate": True},
                timeout=self.timeout,
            )
        except httpx.HTTPError:
            return None
        if response.status_code != 200:
            return None
        try:
            scored = sorted(response.json(), key=lambda r: r["score"], reverse=True)
            return [int(r["index"]) for r in scored]
        except (KeyError, TypeError, ValueError):
            return None


def build_reranker() -> TeiReranker | None:
    """RANKER_URL points at the TEI reranker; empty disables ranking."""
    url = os.getenv("RANKER_URL", "").strip()
    if not url:
        return None
    return TeiReranker(url, timeout=float(os.getenv("RANKER_TIMEOUT_SECONDS", "10")))
