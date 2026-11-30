from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from openai import OpenAI


@dataclass(frozen=True)
class Account:
    tenant_id: str
    account_id: str
    name: str
    description: str
    lifecycle: str

    def embedding_text(self) -> str:
        return f"{self.name}. {self.description}"


class InfraiError(RuntimeError):
    pass


class InfraiVectors:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _request(self, path: str, payload: dict[str, Any], attempts: int = 3) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(attempts):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                status = error.code
                retry_after = error.headers.get("Retry-After")
                envelope = json.loads(error.read().decode("utf-8"))
            else:
                retry_after = None
            if status == 429 and attempt + 1 < attempts:
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error") or {"message": "Infrai request rejected"}
                raise InfraiError(str(detail))
            if status >= 400:
                raise InfraiError(f"HTTP status {status}")
            return envelope
        raise InfraiError("request retries exhausted")

    def create_collection(self, collection: str, dimension: int) -> dict[str, Any]:
        return self._request("/v1/vector/collection/create", {
            "collection": collection,
            "dimension": dimension,
            "metric": "cosine",
            "metadata": {"purpose": "saas-account-deduplication"},
        })

    def upsert(self, collection: str, account: Account, embedding: list[float]) -> dict[str, Any]:
        return self._request("/v1/vector/upsert", {
            "collection": collection,
            "vectors": [{"id": account.account_id, "values": embedding, "metadata": {"tenant_id": account.tenant_id, "lifecycle": account.lifecycle}}],
        })

    def query(self, collection: str, embedding: list[float], top_k: int = 5) -> dict[str, Any]:
        return self._request("/v1/vector/query", {
            "collection": collection,
            "embedding": embedding,
            "top_k": top_k,
            "filter": {},
            "include_metadata": True,
        })


def embed_account(account: Account, client: OpenAI) -> list[float]:
    response = client.embeddings.create(model="text-embedding-3-small", input=account.embedding_text())
    return list(response.data[0].embedding)


def decide_review(account: Account, candidate: dict[str, Any], threshold: float = 0.88) -> str:
    metadata = candidate.get("metadata", {})
    same_tenant = metadata.get("tenant_id") == account.tenant_id
    active_pair = account.lifecycle == "active" and metadata.get("lifecycle") == "active"
    score = float(candidate.get("score", 0.0))
    return "merge_review" if same_tenant and active_pair and score >= threshold else "keep_separate"


def build_clients() -> tuple[OpenAI, InfraiVectors]:
    api_key = os.environ["INFRAI_API_KEY"]
    return OpenAI(api_key=api_key, base_url="https://api.infrai.cc/v1"), InfraiVectors(api_key)
