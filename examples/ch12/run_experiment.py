"""Run from repository root; all artifacts stay under the explicit output directory."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import platform
from contextlib import closing
import sqlite3
import sys
import tempfile

from action_executor import (Action, ActionExecutor, Budget, Grant, LocalTicketAPI,
                             TicketStore, VERSION, blind_retry, export_snapshot,
                             run_fixed_job, saga_reservation)


def run(output: Path):
    output.mkdir(parents=True, exist_ok=True)
    cases_file = Path(__file__).with_name("idempotency_cases.jsonl")
    cases = [json.loads(s) for s in cases_file.read_text(encoding="utf-8").splitlines() if s]
    rows = []
    # Each run gets a fresh private directory; reruns never overwrite earlier DBs.
    work = Path(tempfile.mkdtemp(prefix="run-", dir=output))
    for case in cases:
        for group in ("blind", "idempotent_query"):
            path = work / (case["case_id"] + "-" + group + ".sqlite")
            store = TicketStore(path)
            api = LocalTicketAPI(store, case["faults"], case["query_failures"])
            action = Action(case["case_id"], "teaching", case["case_id"], case["case_id"], {"title": "policy review"})
            budget = Budget(base_delay_s=0)
            executor = ActionExecutor(api, budget, clock=lambda: 0)
            grant = Grant(action.tenant, action.fingerprint(), 100, action.key)
            results = []
            for _ in range(case["deliveries"]):
                results.append(asdict(blind_retry(api, action) if group == "blind" else executor.execute(action, grant)))
            # Independent business-table observation, not executor self-report.
            with closing(store.connect()) as db:
                effects = db.execute("SELECT COUNT(*) FROM tickets WHERE tenant=? AND task_id=?",
                                     (action.tenant, action.task_id)).fetchone()[0]
            row = {"case_id": case["case_id"], "slice": case["slice"], "group": group,
                   "deliveries": case["deliveries"], "effects": effects,
                   "unique_effect": effects == 1, "extra_effects": max(0, effects - 1),
                   "writes": sum(r["writes"] for r in results), "queries": sum(r["queries"] for r in results),
                   "service_receipts": api.service_receipts,
                   "duplicate_service_requests": max(0, api.service_receipts - 1),
                   "unknown_results": sum(r["status"] == "unknown" for r in results),
                   "results": results, "database": str(path.resolve())}
            rows.append(row)
    saga = []
    for fail in (False, True):
        path = work / ("saga-fail.sqlite" if fail else "saga-ok.sqlite")
        result = saga_reservation(path, "Case-12-02", fail)
        with closing(sqlite3.connect(path)) as db:
            observation = db.execute("SELECT state,units FROM reservations").fetchall()
            log = db.execute("SELECT state,reason FROM saga_log").fetchall()
        saga.append({"injected_compensation_failure": fail, **result,
                     "observed_reservations": observation, "observed_log": log,
                     "database": str(path.resolve())})
    export_store = TicketStore(work / "adapter.sqlite")
    a = Action("adapter", "teaching", "adapter", "adapter", {"title": "original data"})
    export_store.create(a, a.key)
    snapshot = export_snapshot(export_store, work)
    adapter = {"snapshot": str(snapshot.resolve()), "job_output": run_fixed_job(work)}
    summary = {}
    for group in ("blind", "idempotent_query"):
        subset = [r for r in rows if r["group"] == group]
        summary[group] = {"case_denominator": len(subset),
                          "unique_effect_cases": sum(r["unique_effect"] for r in subset),
                          "extra_effects": sum(r["extra_effects"] for r in subset),
                          "deliveries": sum(r["deliveries"] for r in subset),
                          "writes": sum(r["writes"] for r in subset),
                          "service_receipts": sum(r["service_receipts"] for r in subset),
                          "duplicate_service_requests": sum(r["duplicate_service_requests"] for r in subset),
                          "queries": sum(r["queries"] for r in subset),
                          "unknown_results": sum(r["unknown_results"] for r in subset)}
    report = {"experiment": "Exp-12-01/02", "evidence": "deterministic_mock_and_local_adapter",
              "version": VERSION, "python": sys.version, "platform": platform.platform(),
              "sqlite": sqlite3.sqlite_version, "input_sha256": hashlib.sha256(cases_file.read_bytes()).hexdigest(),
              "budget_per_delivery": asdict(Budget(base_delay_s=0)), "summary": summary,
              "cases": rows, "saga": saga, "adapters": adapter,
              "limitations": ["No HTTP socket, external endpoint or model", "No process/power crash injection",
                              "No distributed Saga coordinator", "Fixed trusted child code; cwd is not OS isolation"]}
    target = output / "results.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"summary": summary, "saga": saga, "adapters": adapter,
                      "report": str(target.resolve())}, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
