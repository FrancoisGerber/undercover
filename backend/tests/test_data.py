import json
from pathlib import Path

import pytest

from backend import store


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "undercover.db")
    monkeypatch.setattr(store, "_READY", set())
    return store.DB_PATH


def test_seeds_the_queue_in_order(fresh_db):
    with store.connection() as conn:
        claims = store.list_claims(conn)
    assert len(claims) == 25
    assert claims[0]["claim_id"] == "CLM-1001"
    assert claims[0]["status"] == "waiting"
    assert claims[0]["customer_name"] == "Maya Patel"
    assert claims[-1]["claim_id"] == "CLM-1025"


def test_seeding_twice_does_not_duplicate(fresh_db):
    store.init_db()
    store.init_db()
    with store.connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    assert count == 25


def test_claim_detail_holds_everything(fresh_db):
    with store.connection() as conn:
        detail = store.claim_detail(conn, "CLM-1001")
        assert detail is not None
        assert detail["claim"]["story"].startswith("My flight home from Rome")
        assert len(detail["claim"]["items"]) == 3
        assert len(detail["claim"]["documents"]) == 4
        assert detail["policy"]["plan"] == "premium"
        assert detail["customer"]["previous_claims"][0]["claim_id"] == "CLM-0412"
        assert detail["plan"]["trip_delay_max"] == 800.0
        assert detail["add_ons"] == []
        assert detail["decision"] is None
        assert store.claim_detail(conn, "CLM-9999") is None


def test_policy_with_add_ons(fresh_db):
    with store.connection() as conn:
        claims = store.list_claims(conn)
        for claim in claims:
            detail = store.claim_detail(conn, claim["claim_id"])
            assert detail is not None
            policy = detail["policy"]
            if policy["add_ons"]:
                assert detail["add_ons"]
                break
        else:
            pytest.fail("No policy with add-ons in the seed data")


def test_no_evals_file_is_read(fresh_db, monkeypatch):
    original = Path.read_text
    read: list[str] = []

    def guarded(self, *args, **kwargs):
        read.append(str(self))
        if "evals" in self.parts:
            raise AssertionError(f"Read the answer key: {self}")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guarded)
    with store.connection() as conn:
        assert len(store.list_claims(conn)) == 25
    assert all("evals" not in path for path in read)


def test_reference_and_missing(fresh_db):
    with store.connection() as conn:
        assert store.reference(conn, "handler", "HND-01")["name"] == "Dana Whitfield"
        assert store.reference(conn, "handler", "HND-99") is None
        assert len(store.references(conn, "handler")) == 3
        assert (
            json.loads(json.dumps(store.reference(conn, "company", "company")))[
                "payout_approval_limit"
            ]
            == 1000.0
        )
