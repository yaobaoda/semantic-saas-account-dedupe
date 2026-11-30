import json
import os
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.semantic_dedupe import Account, build_clients, decide_review, embed_account


def main() -> None:
    client, vectors = build_clients()
    account = Account("tenant-acme", "acct-new", "Acme billing platform", "Automates invoice collection for finance teams", "active")
    collection = os.environ["INFRAI_VECTOR_COLLECTION"]
    embedding = embed_account(account, client)
    result = vectors.query(collection, embedding, top_k=5)
    candidates = result.get("data", {}).get("matches", [])
    candidate = next((item for item in candidates if item.get("id") != account.account_id), {"score": 0.0})
    print(json.dumps({"account_id": account.account_id, "decision": decide_review(account, candidate), "candidate": candidate}, indent=2))


if __name__ == "__main__":
    main()
