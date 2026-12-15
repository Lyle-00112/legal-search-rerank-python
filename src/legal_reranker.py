from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class MatterRecord:
    matter_id: str
    workflow: str
    text: str


@dataclass(frozen=True)
class RankedMatter:
    matter_id: str
    workflow: str
    score: float


class Ranker(Protocol):
    def rank(self, query: str, matters: list[MatterRecord], top_k: int) -> list[RankedMatter]:
        raise NotImplementedError


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiRanker:
    def __init__(self, api_key: str | None = None, client: httpx.Client | None = None):
        import httpx

        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.client = client or httpx.Client(base_url="https://api.infrai.cc", timeout=30.0)

    def rank(self, query: str, matters: list[MatterRecord], top_k: int) -> list[RankedMatter]:
        candidates = [matter.text for matter in matters]
        request_key = str(uuid.uuid5(uuid.NAMESPACE_URL, query + "|" + "|".join(candidates)))
        payload = {"query": query, "candidates": candidates, "top_k": top_k, "model": "auto", "vendor": "cohere"}
        for attempt in range(4):
            response = self.client.request(
                method="POST",
                url="/v1/ai/rerank",
                headers={"Authorization": f"Bearer {self.api_key}", "Idempotency-Key": request_key},
                json=payload,
            )
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "request rejected"), error, response.status_code)
            data = envelope["data"]
            results = data.get("results", data)
            return [
                RankedMatter(matter_id=matters[item["index"]].matter_id, workflow=matters[item["index"]].workflow, score=float(item.get("relevance_score", item.get("score", 0))))
                for item in results[:top_k]
            ]
        raise InfraiError("request rejected", {"message": "ranking request did not complete"}, 429)


def embed_query(query: str, api_key: str | None = None) -> list[float]:
    from openai import OpenAI

    client = OpenAI(api_key=api_key or os.environ["INFRAI_API_KEY"], base_url="https://api.infrai.cc/v1")
    response = client.embeddings.create(input=query, model="text-embedding-3-small")
    return list(response.data[0].embedding)


def choose_workflow(query: str, matters: list[MatterRecord]) -> str:
    """Deterministic local policy used by the focused test and offline example."""
    terms = set(query.lower().split())
    ranked = sorted(
        matters,
        key=lambda matter: (len(terms & set(matter.text.lower().split())), matter.matter_id),
        reverse=True,
    )
    return ranked[0].workflow
