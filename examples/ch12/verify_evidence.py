"""Read-only business evidence check for Exp-12-01/02; no executor imports."""
import argparse
import json
from pathlib import Path
import sqlite3
from contextlib import closing


def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)


def verify(report_path):
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    expected_blind = {"Ch12-local-001": 2, "Ch12-local-002": 2, "Ch12-local-003": 1,
                      "Ch12-local-004": 2, "Ch12-local-005": 3}
    observed_keys = set()
    for row in report["cases"]:
        key = (row["case_id"], row["group"])
        if key in observed_keys:
            raise ValueError("duplicate report row")
        observed_keys.add(key)
        expected = 1 if row["group"] == "idempotent_query" else expected_blind[row["case_id"]]
        with closing(readonly(row["database"])) as db:
            actual = db.execute("SELECT COUNT(*) FROM tickets WHERE tenant=? AND task_id=?",
                                ("teaching", row["case_id"])).fetchone()[0]
        if actual != expected or actual != row["effects"]:
            raise ValueError(f"effect count mismatch: {key}")
        if key == ("Ch12-local-004", "idempotent_query"):
            if row["results"][0]["status"] != "unknown":
                raise ValueError("unavailable query must stay unknown")
        if any(x["writes"] > 3 or x["queries"] > 2 for x in row["results"]):
            raise ValueError("per-delivery budget exceeded")
    expected_keys = {(key, group) for key in expected_blind for group in ("blind", "idempotent_query")}
    if observed_keys != expected_keys:
        raise ValueError("missing or unexpected input/group pair")
    if (len(report["saga"]) != 2
            or {row["injected_compensation_failure"] for row in report["saga"]} != {False, True}):
        raise ValueError("missing Saga branch")
    for row in report["saga"]:
        failed = row["injected_compensation_failure"]
        with closing(readonly(row["database"])) as db:
            state = db.execute("SELECT state FROM reservations WHERE id=?", ("Case-12-02",)).fetchone()[0]
            units = db.execute("SELECT COALESCE(SUM(units),0) FROM reservations WHERE state='reserved'").fetchone()[0]
            log = db.execute("SELECT state FROM saga_log WHERE id=?", ("Case-12-02",)).fetchone()[0]
        if (state, units, log) != (("reserved", 10, "manual_review") if failed else ("released", 0, "compensated")):
            raise ValueError("Saga evidence mismatch")
    result = {"effect_pairs_checked": len(observed_keys), "saga_branches_checked": 2,
              "unknown_preserved": True, "database_access": "read_only"}
    print(json.dumps(result, ensure_ascii=False))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    verify(parser.parse_args().report)
