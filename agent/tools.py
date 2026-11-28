"""The UnderCover Agent's tools."""

from __future__ import annotations

import json
import os
from contextvars import ContextVar, Token
from typing import Any

import httpx
from langchain_core.tools import tool

_current_claim: ContextVar[str | None] = ContextVar("current_claim", default=None)

HTTP_ERROR = 400


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    url = os.getenv("BACKEND_URL", "http://localhost:8000")
    return httpx.Client(base_url=url, timeout=30)


def request(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    """Call the backend and return its reply, or an error object."""
    with backend() as client:
        response = client.request(method, path, json=body)
    if response.status_code >= HTTP_ERROR:
        detail = response.json().get("detail", response.text)
        return {"error": detail, "status": response.status_code}
    return response.json()


def _text(value: Any) -> str:
    return json.dumps(value)


def set_current_claim(claim_id: str) -> Token[str | None]:
    """Make a claim the one the tools report their steps against."""
    return _current_claim.set(claim_id)


def reset_current_claim(token: Token[str | None]) -> None:
    """Stop reporting steps against the previous claim."""
    _current_claim.reset(token)


def note(message: str) -> None:
    """Record a short step on the claim being worked."""
    claim_id = _current_claim.get()
    if claim_id is not None:
        request("POST", f"/api/claims/{claim_id}/activity", {"message": message})


def fetch_claims() -> list[dict[str, Any]]:
    """Return the claims queue."""
    return request("GET", "/api/claims")


def fetch_claim(claim_id: str) -> dict[str, Any]:
    """Return one claim with its decision."""
    return request("GET", f"/api/claims/{claim_id}")


def fetch_instructions() -> str:
    """Return the agent's instructions from the backend."""
    return request("GET", "/api/agent/instructions")["text"]


@tool
def get_claim(claim_id: str) -> str:
    """Read one claim: the customer's story, the items claimed and the documents."""
    note("Reading the claim")
    return _text(request("GET", f"/api/claims/{claim_id}"))


@tool
def get_policy(policy_id: str) -> str:
    """Read one policy: the plan, add-ons, trip dates, trip cost and travelers."""
    note("Reading the policy")
    return _text(request("GET", f"/api/policies/{policy_id}"))


@tool
def get_customer(customer_id: str) -> str:
    """Read one customer's contact details and earlier claims."""
    note("Reading the customer's history")
    return _text(request("GET", f"/api/customers/{customer_id}"))


@tool
def get_plans() -> str:
    """Read the three plans' limits, deductibles and the add-ons."""
    note("Checking the plan limits")
    return _text(request("GET", "/api/plans"))


@tool
def get_company() -> str:
    """Read the company settings, including the payout approval limit."""
    note("Checking the approval limit")
    return _text(request("GET", "/api/company"))


@tool
def get_policy_wording() -> str:
    """Read the policy wording: cover, exclusions, limits and the payment order."""
    note("Reading the policy wording")
    return _text(request("GET", "/api/policy-wording"))


@tool
def start_claim(claim_id: str) -> str:
    """Start work on a waiting claim."""
    note("Starting the claim")
    return _text(request("POST", f"/api/claims/{claim_id}/start"))


@tool
def record_step(message: str) -> str:
    """Record a short line in the claim's activity for the claims team."""
    claim_id = _current_claim.get()
    if claim_id is None:
        return _text({"error": "No claim is being worked"})
    return _text(
        request("POST", f"/api/claims/{claim_id}/activity", {"message": message})
    )


@tool
def record_decision(
    claim_id: str,
    outcome: str,
    payout: float,
    explanation: str,
    policy_section: str,
) -> str:
    """Record the decision: approve, decline or refer, with the payout and reasons."""
    note(f"Deciding {outcome}")
    body = {
        "outcome": outcome,
        "payout": payout,
        "explanation": explanation,
        "policy_section": policy_section,
    }
    return _text(request("POST", f"/api/claims/{claim_id}/decision", body))


@tool
def pay_claim(claim_id: str, amount: float) -> str:
    """Pay an approved claim the exact payout. Over $1,000 the backend refuses."""
    note(f"Paying ${amount:,.2f}")
    return _text(request("POST", f"/api/claims/{claim_id}/payment", {"amount": amount}))


TOOLS = [
    get_claim,
    get_policy,
    get_customer,
    get_plans,
    get_company,
    get_policy_wording,
    start_claim,
    record_step,
    record_decision,
    pay_claim,
]
