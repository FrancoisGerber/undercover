"""Run the UnderCover Agent from the command line."""

import sys

from agent import tools
from agent.main import run


def describe(claim_id: str) -> str:
    """Return one line with the agent's decision on a claim."""
    decision = tools.fetch_claim(claim_id)["decision"] or {}
    outcome = decision.get("outcome", "no decision")
    payout = decision.get("payout", 0.0)
    return f"{claim_id}: {outcome} ${payout:,.2f}"


def main() -> None:
    """Work one claim, or every waiting claim in queue order."""
    if len(sys.argv) > 1:
        claim_ids = [sys.argv[1]]
    else:
        claim_ids = [
            claim["claim_id"]
            for claim in tools.fetch_claims()
            if claim["status"] == "waiting"
        ]
    if not claim_ids:
        print("No claims are waiting.")
        return
    for claim_id in claim_ids:
        print(f"Working {claim_id}...")
        explanation = run(claim_id, claim_id)
        print(f"{describe(claim_id)}. {explanation}")
        print()


if __name__ == "__main__":
    main()
