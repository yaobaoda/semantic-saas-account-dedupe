from src.semantic_dedupe import Account, decide_review


def test_semantic_match_requires_two_active_accounts_in_the_same_tenant() -> None:
    account = Account("tenant-acme", "acct-new", "Acme billing", "Invoice automation", "active")
    active_candidate = {"id": "acct-old", "score": 0.93, "metadata": {"tenant_id": "tenant-acme", "lifecycle": "active"}}
    suspended_candidate = {"id": "acct-old", "score": 0.93, "metadata": {"tenant_id": "tenant-acme", "lifecycle": "suspended"}}

    assert decide_review(account, active_candidate) == "merge_review"
    assert decide_review(account, suspended_candidate) == "keep_separate"
