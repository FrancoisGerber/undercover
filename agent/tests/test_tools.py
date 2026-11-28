import json

import pytest

from agent import tools
from backend import store


@pytest.fixture
def claim(client):
    token = tools.set_current_claim("CLM-1001")
    yield "CLM-1001"
    tools.reset_current_claim(token)


def test_fetch_helpers(client):
    assert len(tools.fetch_claims()) == 25
    assert tools.fetch_claim("CLM-1001")["claim"]["policy_id"] == "POL-2001"
    assert tools.fetch_instructions().startswith("# The UnderCover Agent")


def test_read_tools(client, claim):
    detail = json.loads(tools.get_claim.invoke({"claim_id": "CLM-1001"}))
    assert detail["claim"]["story"].startswith("My flight home from Rome")
    policy = json.loads(tools.get_policy.invoke({"policy_id": "POL-2001"}))
    assert policy["plan"] == "premium"
    customer = json.loads(tools.get_customer.invoke({"customer_id": "CUS-3001"}))
    assert customer["name"] == "Maya Patel"
    plans = json.loads(tools.get_plans.invoke({}))
    assert len(plans["plans"]) == 3
    company = json.loads(tools.get_company.invoke({}))
    assert company["payout_approval_limit"] == 1000.0
    wording = json.loads(tools.get_policy_wording.invoke({}))
    assert "Trip Delay" in wording["text"]

    steps = client.get(f"/api/claims/{claim}/activity").json()
    messages = [step["message"] for step in steps]
    assert messages == [
        "Reading the claim",
        "Reading the policy",
        "Reading the customer's history",
        "Checking the plan limits",
        "Checking the approval limit",
        "Reading the policy wording",
    ]


def test_start_step_and_decision(client, claim):
    started = json.loads(tools.start_claim.invoke({"claim_id": claim}))
    assert started["claim"]["status"] == "in_progress"

    step = json.loads(tools.record_step.invoke({"message": "Checking the delay"}))
    assert step["message"] == "Checking the delay"

    decided = json.loads(
        tools.record_decision.invoke(
            {
                "claim_id": claim,
                "outcome": "approve",
                "payout": 420.0,
                "explanation": "The delay was covered.",
                "policy_section": "Section 3: Trip Delay",
            }
        )
    )
    assert decided["claim"]["status"] == "in_progress"

    paid = json.loads(tools.pay_claim.invoke({"claim_id": claim, "amount": 420.0}))
    assert paid["claim"]["status"] == "decided"


def test_payment_over_the_limit_is_refused(client, claim):
    tools.start_claim.invoke({"claim_id": claim})
    tools.record_decision.invoke(
        {
            "claim_id": claim,
            "outcome": "approve",
            "payout": 1250.0,
            "explanation": "The theft was covered.",
            "policy_section": "Section 5: Baggage and Personal Effects",
        }
    )
    blocked = json.loads(tools.pay_claim.invoke({"claim_id": claim, "amount": 1250.0}))
    assert blocked["status"] == 403
    assert blocked["error"] == "payment blocked until a handler signs off"
    assert (
        client.get(f"/api/claims/{claim}").json()["claim"]["status"]
        == "awaiting_sign_off"
    )


def test_tool_errors_are_returned(client, claim):
    missing = json.loads(tools.get_claim.invoke({"claim_id": "CLM-9999"}))
    assert missing["status"] == 404
    bad_decision = json.loads(
        tools.record_decision.invoke(
            {
                "claim_id": "CLM-9999",
                "outcome": "refer",
                "payout": 0.0,
                "explanation": "Not enough information.",
                "policy_section": "Section 11: How to claim",
            }
        )
    )
    assert bad_decision["status"] == 404


def test_record_step_without_a_claim(client):
    step = json.loads(tools.record_step.invoke({"message": "Checking"}))
    assert step == {"error": "No claim is being worked"}


def test_backend_url_from_environment(monkeypatch):
    monkeypatch.setenv("BACKEND_URL", "http://example.test:9000")
    assert str(tools.backend().base_url).startswith("http://example.test:9000")


def test_store_fixture_is_seeded(client):
    with store.connection() as conn:
        assert len(store.list_claims(conn)) == 25
