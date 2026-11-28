"""The UnderCover data store."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DB_PATH = Path(os.getenv("UNDERCOVER_DB", Path(__file__).parent / "undercover.db"))
DATA_DIR = Path(__file__).parent.parent / "data"

STATUSES = ("waiting", "in_progress", "awaiting_sign_off", "decided")

_READY: set[Path] = set()

SCHEMA = """
CREATE TABLE IF NOT EXISTS reference (
    kind TEXT NOT NULL,
    ref_id TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY (kind, ref_id)
);
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    queue_position INTEGER NOT NULL,
    status TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
    claim_id TEXT PRIMARY KEY,
    outcome TEXT NOT NULL,
    payout REAL NOT NULL,
    explanation TEXT NOT NULL,
    policy_section TEXT NOT NULL,
    decided_at TEXT NOT NULL,
    sign_off_handler_id TEXT,
    signed_off_at TEXT,
    paid_at TEXT
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    message TEXT NOT NULL,
    at TEXT NOT NULL
);
"""


def now() -> str:
    """Return the current UTC time."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def _read_json(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _insert_reference(
    conn: sqlite3.Connection, kind: str, ref_id: str, data: Any
) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO reference (kind, ref_id, data) VALUES (?, ?, ?)",
        (kind, ref_id, json.dumps(data)),
    )


def _seed(conn: sqlite3.Connection) -> None:
    _insert_reference(conn, "company", "company", _read_json("company.json"))
    _insert_reference(conn, "plans", "plans", _read_json("plans.json"))
    _insert_reference(
        conn,
        "wording",
        "wording",
        {"text": (DATA_DIR / "policy_wording.md").read_text(encoding="utf-8")},
    )
    for policy in _read_json("policies.json"):
        _insert_reference(conn, "policy", policy["policy_id"], policy)
    for customer in _read_json("customers.json"):
        _insert_reference(conn, "customer", customer["customer_id"], customer)
    for handler in _read_json("handlers.json"):
        _insert_reference(conn, "handler", handler["handler_id"], handler)
    for position, claim in enumerate(_read_json("claims.json")):
        data = dict(claim)
        data.pop("status", None)
        conn.execute(
            "INSERT INTO claims (claim_id, queue_position, status, data) "
            "VALUES (?, ?, 'waiting', ?)",
            (claim["claim_id"], position, json.dumps(data)),
        )


def init_db() -> None:
    """Create the database and seed it once."""
    if DB_PATH in _READY:
        return
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA)
        count = conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
        if count == 0:
            _seed(conn)
        conn.commit()
    finally:
        conn.close()
    _READY.add(DB_PATH)


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    """Open a connection to the seeded database."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def reference(conn: sqlite3.Connection, kind: str, ref_id: str) -> Any:
    """Return one reference record, or None."""
    row = conn.execute(
        "SELECT data FROM reference WHERE kind = ? AND ref_id = ?", (kind, ref_id)
    ).fetchone()
    return json.loads(row["data"]) if row else None


def references(conn: sqlite3.Connection, kind: str) -> list[Any]:
    """Return every reference record of one kind."""
    rows = conn.execute(
        "SELECT data FROM reference WHERE kind = ? ORDER BY ref_id", (kind,)
    ).fetchall()
    return [json.loads(row["data"]) for row in rows]


def claim_row(conn: sqlite3.Connection, claim_id: str) -> sqlite3.Row | None:
    """Return one claim row, or None."""
    row: sqlite3.Row | None = conn.execute(
        "SELECT claim_id, queue_position, status, data FROM claims WHERE claim_id = ?",
        (claim_id,),
    ).fetchone()
    return row


def decision(conn: sqlite3.Connection, claim_id: str) -> dict[str, Any] | None:
    """Return the decision on one claim, or None."""
    row = conn.execute(
        "SELECT * FROM decisions WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        return None
    record = dict(row)
    if record["sign_off_handler_id"] is not None:
        record["handler"] = reference(conn, "handler", record["sign_off_handler_id"])
    else:
        record["handler"] = None
    return record


def _claim(conn: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
    data = json.loads(row["data"])
    data["status"] = row["status"]
    data["queue_position"] = row["queue_position"]
    return data


def list_claims(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Return the queue in order with each claim status and decision."""
    rows = conn.execute(
        "SELECT claim_id, queue_position, status, data FROM claims "
        "ORDER BY queue_position"
    ).fetchall()
    claims = []
    for row in rows:
        claim = _claim(conn, row)
        customer = reference(conn, "customer", claim["customer_id"])
        decision_row = decision(conn, claim["claim_id"])
        claims.append(
            {
                "claim_id": claim["claim_id"],
                "queue_position": claim["queue_position"],
                "status": claim["status"],
                "customer_name": customer["name"],
                "claim_type": claim["claim_type"],
                "summary": claim["summary"],
                "amount_claimed": claim["amount_claimed"],
                "submitted_on": claim["submitted_on"],
                "outcome": decision_row["outcome"] if decision_row else None,
                "payout": decision_row["payout"] if decision_row else None,
            }
        )
    return claims


def claim_detail(conn: sqlite3.Connection, claim_id: str) -> dict[str, Any] | None:
    """Return one claim with its policy, customer, plan and decision."""
    row = claim_row(conn, claim_id)
    if row is None:
        return None
    claim = _claim(conn, row)
    policy = reference(conn, "policy", claim["policy_id"])
    plans = reference(conn, "plans", "plans")
    plan = next(item for item in plans["plans"] if item["plan"] == policy["plan"])
    add_ons = [item for item in plans["add_ons"] if item["add_on"] in policy["add_ons"]]
    return {
        "claim": claim,
        "policy": policy,
        "customer": reference(conn, "customer", claim["customer_id"]),
        "plan": plan,
        "add_ons": add_ons,
        "decision": decision(conn, claim_id),
    }


def activity(conn: sqlite3.Connection, claim_id: str) -> list[dict[str, Any]]:
    """Return the steps recorded for one claim in order."""
    rows = conn.execute(
        "SELECT id, message, at FROM activity WHERE claim_id = ? ORDER BY id",
        (claim_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def add_activity(conn: sqlite3.Connection, claim_id: str, message: str) -> None:
    """Record one step for a claim."""
    conn.execute(
        "INSERT INTO activity (claim_id, message, at) VALUES (?, ?, ?)",
        (claim_id, message, now()),
    )


def set_status(conn: sqlite3.Connection, claim_id: str, status: str) -> None:
    """Set the status of one claim."""
    conn.execute("UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id))


def record_decision(
    conn: sqlite3.Connection, claim_id: str, decision: dict[str, Any]
) -> None:
    """Store the decision on a claim."""
    conn.execute(
        "INSERT INTO decisions "
        "(claim_id, outcome, payout, explanation, policy_section, decided_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            claim_id,
            decision["outcome"],
            decision["payout"],
            decision["explanation"],
            decision["policy_section"],
            now(),
        ),
    )


def record_payment(conn: sqlite3.Connection, claim_id: str) -> None:
    """Record the payment time on a claim."""
    conn.execute(
        "UPDATE decisions SET paid_at = ? WHERE claim_id = ?", (now(), claim_id)
    )


def record_sign_off(conn: sqlite3.Connection, claim_id: str, handler_id: str) -> None:
    """Record a handler's sign-off and the payment behind it."""
    time = now()
    conn.execute(
        "UPDATE decisions SET sign_off_handler_id = ?, signed_off_at = ?, paid_at = ? "
        "WHERE claim_id = ?",
        (handler_id, time, time, claim_id),
    )
