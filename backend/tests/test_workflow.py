CLAIM = "CLM-1001"


def start(client, claim_id: str = CLAIM):
    return client.post(f"/api/claims/{claim_id}/start")


def decide(
    client,
    outcome: str,
    payout: float,
    claim_id: str = CLAIM,
    explanation: str = "The delay was covered and the receipts are complete.",
):
    return client.post(
        f"/api/claims/{claim_id}/decision",
        json={
            "outcome": outcome,
            "payout": payout,
            "explanation": explanation,
            "policy_section": "Section 3: Trip Delay",
        },
    )


def pay(client, amount: float, claim_id: str = CLAIM):
    return client.post(f"/api/claims/{claim_id}/payment", json={"amount": amount})


def sign_off(client, handler_id: str = "HND-01", claim_id: str = CLAIM):
    return client.post(
        f"/api/claims/{claim_id}/sign-off", json={"handler_id": handler_id}
    )


def test_start_moves_only_a_waiting_claim(client):
    response = start(client)
    assert response.status_code == 200
    assert response.json()["claim"]["status"] == "in_progress"
    steps = client.get(f"/api/claims/{CLAIM}/activity").json()
    assert steps[0]["message"] == "Started the claim"
    assert start(client).status_code == 409
    assert start(client, "CLM-9999").status_code == 404


def test_activity_records_steps_in_order(client):
    start(client)
    response = client.post(
        f"/api/claims/{CLAIM}/activity", json={"message": "Reading the policy"}
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Reading the policy"
    assert "at" in response.json()
    steps = client.get(f"/api/claims/{CLAIM}/activity").json()
    assert [step["message"] for step in steps] == [
        "Started the claim",
        "Reading the policy",
    ]
    assert (
        client.post(f"/api/claims/{CLAIM}/activity", json={"message": ""}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/claims/CLM-9999/activity", json={"message": "Reading"}
        ).status_code
        == 404
    )


def test_approve_under_the_limit_then_pay(client):
    start(client)
    response = decide(client, "approve", 420.0)
    assert response.status_code == 200
    detail = response.json()
    assert detail["claim"]["status"] == "in_progress"
    assert detail["decision"]["outcome"] == "approve"
    assert detail["decision"]["payout"] == 420.0
    assert detail["decision"]["handler"] is None
    assert detail["decision"]["paid_at"] is None

    response = pay(client, 420.0)
    assert response.status_code == 200
    detail = response.json()
    assert detail["claim"]["status"] == "decided"
    assert detail["decision"]["paid_at"] is not None
    queue = client.get("/api/claims").json()
    assert queue[0]["outcome"] == "approve"
    assert queue[0]["payout"] == 420.0


def test_approve_at_exactly_the_limit_is_not_blocked(client):
    start(client)
    assert decide(client, "approve", 1000.0).json()["claim"]["status"] == "in_progress"
    assert pay(client, 1000.0).status_code == 200


def test_approve_over_the_limit_waits_for_sign_off(client):
    start(client)
    detail = decide(client, "approve", 1250.0).json()
    assert detail["claim"]["status"] == "awaiting_sign_off"

    response = pay(client, 1250.0)
    assert response.status_code == 403
    assert response.json()["detail"] == "payment blocked until a handler signs off"
    assert pay(client, 1.0).status_code == 403
    assert (
        client.get(f"/api/claims/{CLAIM}").json()["claim"]["status"]
        == "awaiting_sign_off"
    )

    assert sign_off(client, "HND-99").status_code == 404
    response = sign_off(client, "HND-01")
    assert response.status_code == 200
    detail = response.json()
    assert detail["claim"]["status"] == "decided"
    assert detail["decision"]["handler"]["name"] == "Dana Whitfield"
    assert detail["decision"]["signed_off_at"] is not None
    assert detail["decision"]["paid_at"] is not None
    assert sign_off(client).status_code == 409
    assert pay(client, 1250.0).status_code == 409


def test_decline_and_refer_end_the_claim(client):
    start(client)
    response = decide(client, "decline", 0.0)
    assert response.status_code == 200
    assert response.json()["claim"]["status"] == "decided"
    assert pay(client, 0.0).status_code == 409
    assert sign_off(client).status_code == 409

    start(client, "CLM-1002")
    response = decide(client, "refer", 0.0, "CLM-1002")
    assert response.status_code == 200
    assert response.json()["claim"]["status"] == "decided"
    assert response.json()["decision"]["outcome"] == "refer"


def test_decision_validation(client):
    start(client)
    assert decide(client, "approve", 0.0).status_code == 422
    assert decide(client, "decline", 100.0).status_code == 422
    assert decide(client, "refer", 10.0).status_code == 422
    assert decide(client, "approve", 100.0, explanation="").status_code == 422
    assert (
        client.post(
            f"/api/claims/{CLAIM}/decision",
            json={
                "outcome": "approve",
                "payout": 100.0,
                "explanation": "Covered.",
                "policy_section": "",
            },
        ).status_code
        == 422
    )
    assert decide(client, "settle", 100.0).status_code == 422


def test_decision_needs_an_in_progress_claim_and_happens_once(client):
    assert decide(client, "approve", 100.0).status_code == 409
    start(client)
    assert decide(client, "approve", 100.0).status_code == 200
    assert decide(client, "approve", 100.0).status_code == 409
    assert decide(client, "decline", 0.0, "CLM-9999").status_code == 404


def test_payment_rules(client):
    assert pay(client, 100.0).status_code == 409
    assert pay(client, 100.0, "CLM-9999").status_code == 404
    start(client)
    assert pay(client, 100.0).status_code == 409
    decide(client, "approve", 420.0)
    assert pay(client, 400.0).status_code == 400
    assert pay(client, 400.0).json()["detail"] == "Amount does not match the payout"
    assert pay(client, 420.0).status_code == 200
    assert pay(client, 420.0).status_code == 409
