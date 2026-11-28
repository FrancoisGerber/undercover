import json

from agent import evaluate


def test_compare_and_totals(tmp_path):
    path = tmp_path / "decisions.json"
    path.write_text(
        json.dumps(
            [
                {"claim_id": "CLM-1", "decision": "approve", "payout": 420.0},
                {"claim_id": "CLM-2", "decision": "decline", "payout": 0.0},
                {"claim_id": "CLM-3", "decision": "approve", "payout": 1150.0},
            ]
        )
    )
    records = evaluate.load_decisions(path)
    results = {
        "CLM-1": {"outcome": "approve", "payout": 420.0},
        "CLM-2": {"outcome": "approve", "payout": 100.0},
        "CLM-3": {"outcome": "approve", "payout": 1150.0},
    }
    rows = evaluate.compare(records, results)
    assert [row["decision_match"] for row in rows] == [True, False, True]
    assert [row["payout_match"] for row in rows] == [True, False, True]
    assert evaluate.totals(rows) == (2, 2)


def test_missing_result_is_a_miss():
    records = [{"claim_id": "CLM-1", "decision": "decline", "payout": 0.0}]
    rows = evaluate.compare(records, {})
    assert rows[0]["actual"] == "no decision"
    assert rows[0]["decision_match"] is False
    assert rows[0]["payout_match"] is True
    assert evaluate.totals(rows) == (0, 1)
