"""Exp-12-03: counterexamples at the boundary of local idempotency guarantees.

All destructive injections touch only new experiment databases below --output.
No production cleanup API is added to TicketStore.
"""
import argparse
from contextlib import closing
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3
import tempfile

from action_executor import Action, ActionExecutor, Budget, Grant, LocalTicketAPI, TicketStore, VERSION


def observe(store):
    with closing(store.connect()) as db:
        return {"tickets": db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0],
                "operations": db.execute("SELECT COUNT(*) FROM operations").fetchone()[0]}


def execute(api, action, budget=Budget(base_delay_s=0)):
    return ActionExecutor(api, budget, clock=lambda: 0).execute(
        action, Grant(action.tenant, action.fingerprint(), 100, action.key))


def backup(source: Path, target: Path):
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def run(output: Path):
    output.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="boundary-", dir=output))
    rows = []

    def action(key="original", title="same title"):
        return Action("boundary", "teaching", "boundary-task", key, {"title": title})

    store = TicketStore(work / "query_recovers.sqlite")
    result = execute(LocalTicketAPI(store, ["after_commit"], query_failures=1), action())
    rows.append({"case_id": "B12-01", "scenario": "query_recovers", "result": asdict(result), **observe(store)})

    store = TicketStore(work / "same_title_new_intent.sqlite")
    first = store.create(action(), "original")
    second = store.create(action("second-intent"), "second-intent")
    rows.append({"case_id": "B12-02", "scenario": "identical_payload_distinct_intents",
                 "resource_ids": [first, second], **observe(store)})

    store = TicketStore(work / "stale_query.sqlite")
    class StaleQueryAPI(LocalTicketAPI):
        def query(self, action):
            # Deliberately WRONG adapter: reports absence despite committed source.
            return "not_committed", None
    api = StaleQueryAPI(store, ["after_commit"])
    result = execute(api, action())
    rows.append({"case_id": "B12-03", "scenario": "misclassified_stale_absence_same_key",
                 "result": asdict(result), "service_receipts": api.service_receipts, **observe(store)})

    store = TicketStore(work / "key_loss.sqlite")
    store.create(action(), "original")
    before = observe(store)
    # Intentional fault injection, not a supported cleanup policy.
    with closing(store.connect()) as db, db:
        db.execute("DELETE FROM operations")
    result = execute(LocalTicketAPI(store), action())
    rows.append({"case_id": "B12-04", "scenario": "key_record_lost_then_replay",
                 "before": before, "result": asdict(result), **observe(store)})

    origin = TicketStore(work / "backup_source.sqlite")
    origin.create(action(), "original")
    paired_path, lost_path = work / "paired.sqlite", work / "mismatched.sqlite"
    backup(origin.path, paired_path)
    backup(origin.path, lost_path)
    paired, lost = TicketStore(paired_path), TicketStore(lost_path)
    with closing(lost.connect()) as db, db:
        db.execute("DELETE FROM operations")
    execute(LocalTicketAPI(paired), action())
    execute(LocalTicketAPI(lost), action())
    rows.append({"case_id": "B12-05", "scenario": "paired_backup_vs_operation_table_loss",
                 "paired": observe(paired), "mismatched": observe(lost)})

    store = TicketStore(work / "per_delivery_budget.sqlite")
    api = LocalTicketAPI(store, ["before_send"] * 100)
    results = [execute(api, action()) for _ in range(4)]
    rows.append({"case_id": "B12-06", "scenario": "per_delivery_budget_resets",
                 "deliveries": len(results), "write_attempts": sum(r.writes for r in results),
                 "service_receipts": api.service_receipts,
                 "results": [asdict(r) for r in results], **observe(store)})

    report = {"experiment": "Exp-12-03", "version": VERSION,
              "evidence": "deterministic_mock_and_local_SQLite",
              "work_directory": str(work.resolve()), "case_count": len(rows), "cases": rows,
              "limitations": ["No real TTL cleanup or crash recovery", "No global durable budget",
                              "Intentional table-loss and stale-read injections are not production features"]}
    target = output / "boundary_results.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
