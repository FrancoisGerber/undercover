"""Score the UnderCover Agent against the handlers' decisions."""

import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import uvicorn

from agent import tools
from agent.main import run

DECISIONS = Path(__file__).parent.parent / "data" / "evals" / "decisions.json"


def load_decisions(path: Path) -> list[dict[str, Any]]:
    """Read the handlers' decisions."""
    return json.loads(path.read_text(encoding="utf-8"))


def cents(amount: float) -> int:
    """Return dollars as whole cents."""
    return round(amount * 100)


def compare(
    records: list[dict[str, Any]], results: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """Compare each handler's decision with the agent's."""
    rows = []
    for record in records:
        actual = results.get(record["claim_id"], {})
        expected_payout = float(record["payout"])
        actual_payout = float(actual.get("payout", 0))
        rows.append(
            {
                "claim_id": record["claim_id"],
                "expected": record["decision"],
                "actual": actual.get("outcome", actual.get("error", "no decision")),
                "expected_payout": expected_payout,
                "actual_payout": actual_payout,
                "decision_match": record["decision"] == actual.get("outcome"),
                "payout_match": cents(expected_payout) == cents(actual_payout),
            }
        )
    return rows


def totals(rows: list[dict[str, Any]]) -> tuple[int, int]:
    """Return how many decisions and how many payouts match."""
    decisions = sum(1 for row in rows if row["decision_match"])
    payouts = sum(1 for row in rows if row["payout_match"])
    return decisions, payouts


def report(rows: list[dict[str, Any]]) -> None:
    """Print one line per claim and the totals."""
    for row in rows:
        decision = "match" if row["decision_match"] else "miss"
        payout = "match" if row["payout_match"] else "miss"
        print(
            f"{row['claim_id']}  expected {row['expected']:<7} "
            f"${row['expected_payout']:>9,.2f}  got {row['actual']:<11} "
            f"${row['actual_payout']:>9,.2f}  decision {decision:<5} payout {payout}"
        )
    decisions, payouts = totals(rows)
    print(f"\nDecisions match: {decisions}/{len(rows)}")
    print(f"Payouts match: {payouts}/{len(rows)}")


def start_backend(db_path: Path) -> tuple[uvicorn.Server, threading.Thread, str]:
    """Run a backend on a fresh database for the evaluation."""
    os.environ["UNDERCOVER_DB"] = str(db_path)
    # Import after setting the database path so the store reads it.
    from backend.main import app  # noqa: PLC0415

    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.02)
    port = server.servers[0].sockets[0].getsockname()[1]
    return server, thread, f"http://127.0.0.1:{port}"


def main() -> None:
    """Work the queue claims and score the agent's decisions."""
    records = load_decisions(DECISIONS)
    if len(sys.argv) > 1:
        records = records[: int(sys.argv[1])]
    with tempfile.TemporaryDirectory() as folder:
        server, thread, url = start_backend(Path(folder) / "evaluate.db")
        os.environ["BACKEND_URL"] = url
        try:
            results: dict[str, dict[str, Any]] = {}
            for record in records:
                claim_id = record["claim_id"]
                print(f"Working {claim_id}...", flush=True)
                try:
                    run(claim_id, f"evaluate-{claim_id}")
                except Exception as error:  # noqa: BLE001
                    print(f"{claim_id} failed: {error}", flush=True)
                results[claim_id] = tools.fetch_claim(claim_id)["decision"] or {}
            report(compare(records, results))
        finally:
            server.should_exit = True
            thread.join()


if __name__ == "__main__":
    main()
