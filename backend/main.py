"""The UnderCover backend."""

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

from backend import store

app = FastAPI(title="UnderCover")

INSTRUCTIONS = Path(__file__).parent / "instructions.md"


def not_found(what: str) -> HTTPException:
    """Return a 404 for a missing record."""
    return HTTPException(status_code=404, detail=f"{what} not found")


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims() -> list[dict[str, Any]]:
    """List the claims queue in order."""
    with store.connection() as conn:
        return store.list_claims(conn)


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> dict[str, Any]:
    """Return one claim with its policy, customer and decision."""
    with store.connection() as conn:
        detail = store.claim_detail(conn, claim_id)
    if detail is None:
        raise not_found("Claim")
    return detail


@app.get("/api/claims/{claim_id}/activity", operation_id="get_claim_activity")
def get_claim_activity(claim_id: str) -> list[dict[str, Any]]:
    """Return the steps the agent has taken on one claim."""
    with store.connection() as conn:
        if store.claim_row(conn, claim_id) is None:
            raise not_found("Claim")
        return store.activity(conn, claim_id)


@app.get("/api/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str) -> dict[str, Any]:
    """Return one policy."""
    with store.connection() as conn:
        policy = store.reference(conn, "policy", policy_id)
    if policy is None:
        raise not_found("Policy")
    return policy


@app.get("/api/customers/{customer_id}", operation_id="get_customer")
def get_customer(customer_id: str) -> dict[str, Any]:
    """Return one customer and their claim history."""
    with store.connection() as conn:
        customer = store.reference(conn, "customer", customer_id)
    if customer is None:
        raise not_found("Customer")
    return customer


@app.get("/api/plans", operation_id="get_plans")
def get_plans() -> dict[str, Any]:
    """Return the plans and add-ons."""
    with store.connection() as conn:
        return store.reference(conn, "plans", "plans")


@app.get("/api/company", operation_id="get_company")
def get_company() -> dict[str, Any]:
    """Return the company settings."""
    with store.connection() as conn:
        return store.reference(conn, "company", "company")


@app.get("/api/handlers", operation_id="get_handlers")
def get_handlers() -> list[dict[str, Any]]:
    """Return the claims handlers."""
    with store.connection() as conn:
        return store.references(conn, "handler")


@app.get("/api/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> dict[str, str]:
    """Return the policy wording."""
    with store.connection() as conn:
        wording = store.reference(conn, "wording", "wording")
        company = store.reference(conn, "company", "company")
    return {"version": company["policy_wording_version"], "text": wording["text"]}


@app.get("/api/agent/instructions", operation_id="get_agent_instructions")
def get_agent_instructions() -> dict[str, str]:
    """Return the agent's instructions."""
    return {"text": INSTRUCTIONS.read_text(encoding="utf-8")}
