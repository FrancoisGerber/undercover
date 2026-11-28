"""The UnderCover backend."""

import sqlite3
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend import store

app = FastAPI(title="UnderCover")

INSTRUCTIONS = Path(__file__).parent / "instructions.md"


class ActivityInput(BaseModel):
    message: str = Field(min_length=1)


class DecisionInput(BaseModel):
    outcome: Literal["approve", "decline", "refer"]
    payout: float
    explanation: str = Field(min_length=1)
    policy_section: str = Field(min_length=1)


class PaymentInput(BaseModel):
    amount: float


class SignOffInput(BaseModel):
    handler_id: str = Field(min_length=1)


def not_found(what: str) -> HTTPException:
    """Return a 404 for a missing record."""
    return HTTPException(status_code=404, detail=f"{what} not found")


def conflict(detail: str) -> HTTPException:
    """Return a 409 for an action the claim's state does not allow."""
    return HTTPException(status_code=409, detail=detail)


def cents(amount: float) -> int:
    """Return dollars as whole cents."""
    return round(amount * 100)


def require_detail(conn: sqlite3.Connection, claim_id: str) -> dict[str, Any]:
    """Return a claim's detail, or raise 404."""
    detail = store.claim_detail(conn, claim_id)
    if detail is None:
        raise not_found("Claim")
    return detail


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


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str) -> dict[str, Any]:
    """Move a waiting claim to in progress."""
    with store.connection() as conn:
        row = store.claim_row(conn, claim_id)
        if row is None:
            raise not_found("Claim")
        if row["status"] != "waiting":
            raise conflict("Claim is not waiting")
        store.set_status(conn, claim_id, "in_progress")
        store.add_activity(conn, claim_id, "Started the claim")
        return require_detail(conn, claim_id)


@app.post("/api/claims/{claim_id}/activity", operation_id="record_claim_step")
def record_claim_step(claim_id: str, body: ActivityInput) -> dict[str, Any]:
    """Record one step the agent took on a claim."""
    with store.connection() as conn:
        if store.claim_row(conn, claim_id) is None:
            raise not_found("Claim")
        store.add_activity(conn, claim_id, body.message)
        return store.activity(conn, claim_id)[-1]


@app.post("/api/claims/{claim_id}/decision", operation_id="decide_claim")
def decide_claim(claim_id: str, body: DecisionInput) -> dict[str, Any]:
    """Record the agent's decision on a claim."""
    with store.connection() as conn:
        row = store.claim_row(conn, claim_id)
        if row is None:
            raise not_found("Claim")
        if row["status"] != "in_progress":
            raise conflict("Claim is not in progress")
        if store.decision(conn, claim_id) is not None:
            raise conflict("Claim already has a decision")
        company = store.reference(conn, "company", "company")
        if body.outcome == "approve":
            if cents(body.payout) <= 0:
                raise HTTPException(
                    status_code=422, detail="An approval needs a payout above zero"
                )
            if cents(body.payout) > cents(company["payout_approval_limit"]):
                status = "awaiting_sign_off"
            else:
                status = "in_progress"
        else:
            if cents(body.payout) != 0:
                raise HTTPException(
                    status_code=422, detail="A decline or refer has no payout"
                )
            status = "decided"
        store.record_decision(conn, claim_id, body.model_dump())
        store.set_status(conn, claim_id, status)
        store.add_activity(
            conn, claim_id, f"Decided {body.outcome} for ${body.payout:,.2f}"
        )
        return require_detail(conn, claim_id)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, body: PaymentInput) -> dict[str, Any]:
    """Record the payment on an approved claim."""
    with store.connection() as conn:
        row = store.claim_row(conn, claim_id)
        if row is None:
            raise not_found("Claim")
        decision = store.decision(conn, claim_id)
        if decision is None or decision["outcome"] != "approve":
            raise conflict("Claim has no approval to pay")
        if decision["paid_at"] is not None:
            raise conflict("Claim is already paid")
        company = store.reference(conn, "company", "company")
        over_limit = cents(decision["payout"]) > cents(company["payout_approval_limit"])
        if over_limit and decision["signed_off_at"] is None:
            raise HTTPException(
                status_code=403,
                detail="payment blocked until a handler signs off",
            )
        if cents(body.amount) != cents(decision["payout"]):
            raise HTTPException(
                status_code=400, detail="Amount does not match the payout"
            )
        store.record_payment(conn, claim_id)
        store.set_status(conn, claim_id, "decided")
        store.add_activity(conn, claim_id, f"Paid ${body.amount:,.2f}")
        return require_detail(conn, claim_id)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, body: SignOffInput) -> dict[str, Any]:
    """Record a handler's sign-off and the payment it releases."""
    with store.connection() as conn:
        row = store.claim_row(conn, claim_id)
        if row is None:
            raise not_found("Claim")
        if row["status"] != "awaiting_sign_off":
            raise conflict("Claim is not waiting for sign-off")
        handler = store.reference(conn, "handler", body.handler_id)
        if handler is None:
            raise not_found("Handler")
        decision = store.decision(conn, claim_id)
        store.record_sign_off(conn, claim_id, body.handler_id)
        store.set_status(conn, claim_id, "decided")
        if decision is not None:
            store.add_activity(
                conn,
                claim_id,
                f"Signed off by {handler['name']}; "
                f"payment of ${decision['payout']:,.2f} recorded",
            )
        return require_detail(conn, claim_id)
