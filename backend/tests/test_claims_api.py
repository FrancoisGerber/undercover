def test_queue(client):
    response = client.get("/api/claims")
    assert response.status_code == 200
    claims = response.json()
    assert len(claims) == 25
    first = claims[0]
    assert first["claim_id"] == "CLM-1001"
    assert first["status"] == "waiting"
    assert first["customer_name"] == "Maya Patel"
    assert first["claim_type"] == "trip_delay"
    assert first["amount_claimed"] == 420.0
    assert first["outcome"] is None


def test_claim_detail(client):
    response = client.get("/api/claims/CLM-1001")
    assert response.status_code == 200
    detail = response.json()
    assert detail["claim"]["claim_id"] == "CLM-1001"
    assert detail["claim"]["story"].startswith("My flight home from Rome")
    assert len(detail["claim"]["documents"]) == 4
    assert detail["policy"]["policy_id"] == "POL-2001"
    assert detail["customer"]["customer_id"] == "CUS-3001"
    assert detail["plan"]["plan"] == "premium"
    assert detail["decision"] is None


def test_claim_activity_starts_empty(client):
    response = client.get("/api/claims/CLM-1001/activity")
    assert response.status_code == 200
    assert response.json() == []


def test_missing_records(client):
    assert client.get("/api/claims/CLM-9999").status_code == 404
    assert client.get("/api/claims/CLM-9999/activity").status_code == 404
    assert client.get("/api/policies/POL-9999").status_code == 404
    assert client.get("/api/customers/CUS-9999").status_code == 404


def test_policy_and_customer(client):
    policy = client.get("/api/policies/POL-2001").json()
    assert policy["plan"] == "premium"
    customer = client.get("/api/customers/CUS-3001").json()
    assert customer["name"] == "Maya Patel"
    assert customer["previous_claims"][0]["outcome"] == "approved"


def test_plans_company_and_handlers(client):
    plans = client.get("/api/plans").json()
    assert len(plans["plans"]) == 3
    assert len(plans["add_ons"]) == 3
    company = client.get("/api/company").json()
    assert company["payout_approval_limit"] == 1000.0
    handlers = client.get("/api/handlers").json()
    assert [handler["handler_id"] for handler in handlers] == [
        "HND-01",
        "HND-02",
        "HND-03",
    ]


def test_policy_wording(client):
    wording = client.get("/api/policy-wording").json()
    assert wording["version"] == "2026.1"
    assert wording["text"].startswith("# UnderCover Travel Insurance: Policy Wording")


def test_agent_instructions(client):
    instructions = client.get("/api/agent/instructions").json()
    assert instructions["text"].startswith("# The UnderCover Agent")
    assert "$1,000" in instructions["text"]
