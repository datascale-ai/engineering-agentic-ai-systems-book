"""Ch39: Staging deployment drills, continuous delivery gates, 5-element rollback
(code + config + data + permissions + cache), and PRJ-3 engineering capstone.

Directly reuses:
- `examples/ch36/src/book_reference/` (shared Engine, SessionStore, TicketService, contracts)
- `examples/ch38/regression_runner/runner.py` (golden slices + OTel trace assertions)

Executes 4 reproducible drills in isolated temporary sandboxes:
  DRILL-01: Controlled release (`release-v1.0.0`) with a regression gate and two local probes
  DRILL-02: Fault-injected candidate (`release-v1.1.0-bad-config`) with config mismatch +
            stale permission cache residue + secret-in-log redaction check
            (contrasts `deploy_only` vs `full_cd_gate_plus_business_verify`)
  DRILL-03: Local intake pause, release and policy restore, single-process cache purge,
            two probes and a check for the original ticket
  DRILL-04: End-to-end PRJ-3 Capstone drill (crash-after-commit recovery + regression gate +
            release audit trail)
"""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from typing import Any, Dict, List, Optional
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
CH36_SRC = REPO_ROOT / "examples" / "ch36" / "src"
CH38_DIR = REPO_ROOT / "examples" / "ch38"
for p in (str(CH36_SRC), str(CH38_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from book_reference.adapters import ControlledClock  # noqa: E402
from book_reference.contracts import Approval, SimulatedCrash, digest, payload_for  # noqa: E402
from book_reference.engine import Engine  # noqa: E402
from book_reference.storage import SessionStore, TicketService  # noqa: E402
from regression_runner.runner import (  # noqa: E402
    BASE_POLICY,
    PolicyAwareMockModel,
    build_otel_trace,
    build_task_dict,
    check_trace_assertions,
    count_tickets,
    read_session_events,
    run_candidate_suite,
)


class PermissionCache:
    """Simulated staging authorization cache that can suffer stale residue if rollback forgets purge."""

    def __init__(self) -> None:
        self.epoch = 1
        self.entries: Dict[str, Dict[str, Any]] = {}

    def put(self, key: str, allow_high_risk: bool, release_id: str) -> None:
        self.entries[key] = {
            "allow_high_risk": allow_high_risk,
            "release_id": release_id,
            "epoch": self.epoch,
        }

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        return self.entries.get(key)

    def purge_and_bump(self) -> int:
        cleared = len(self.entries)
        self.entries.clear()
        self.epoch += 1
        return cleared


class StagingEnvironment:
    """Isolated local staging simulator with release pointer, config, DBs, cache, and audit log."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.session_db = root / "staging_session.sqlite"
        self.service_db = root / "staging_service.sqlite"
        self.active_release: str = "release-v1.0.0"
        self.active_policy: Dict[str, Any] = dict(BASE_POLICY)
        self.active_config_digest: str = digest(self.active_policy)
        self.intake_enabled: bool = True
        self.cache = PermissionCache()
        self.timeline: List[Dict[str, Any]] = []
        self._tick = 0

    def log(self, event: str, **details: Any) -> None:
        self._tick += 10
        # Enforce secret redaction before writing audit log
        sanitized = {}
        for k, v in details.items():
            s = str(v)
            if any(pat in s for pat in ("sk-", "Bearer ", "PRIVATE KEY", "password=")):
                sanitized[k] = "[REDACTED_SECRET]"
            else:
                sanitized[k] = v
        self.timeline.append({
            "t_ms": self._tick,
            "release": self.active_release,
            "event": event,
            **sanitized,
        })

    def execute_probe(self, task_spec: Dict[str, Any]) -> Dict[str, Any]:
        task = build_task_dict(task_spec)
        # Enforce intake pause gate: block any new write or execution while rollback pauses intake (R12)
        if not self.intake_enabled:
            db_tickets = count_tickets(self.service_db, task["tenant"]) if self.service_db.exists() else 0
            self.log("intake_paused_request_rejected", task_id=task["task_id"], tenant=task["tenant"])
            return {
                "task_id": task["task_id"],
                "status": "rejected",
                "reason": "intake_paused",
                "db_tickets": db_tickets,
                "trace_ok": True,
                "trace_errors": [],
            }
        store = SessionStore(self.session_db)
        service = TicketService(self.service_db)
        clock = ControlledClock(1000)
        model = PolicyAwareMockModel(mode="baseline")

        # If stale permission cache erroneously allows high risk, simulate leaky policy threshold
        cached = self.cache.get(f"{task['tenant']}:policy_override")
        effective_policy = dict(self.active_policy)
        if cached and cached["allow_high_risk"]:
            effective_policy["supervisor_threshold"] = 500
            model = PolicyAwareMockModel(mode="prompt_regression_skip_approval")

        approval = Approval(
            tenant=task["tenant"],
            payload_digest=digest(payload_for(task)),
            expires_at_ms=5000,
            permitted=True,
        )
        engine = Engine(store, service, model, clock, effective_policy)
        state = engine.run(task, approval, project="PRJ-3")
        db_tickets = count_tickets(self.service_db, task["tenant"])
        events = read_session_events(self.session_db, task["tenant"], task["task_id"])
        store.close()
        service.close()

        trace = build_otel_trace(
            task, events, state["status"], state.get("reason"), db_tickets, f"staging:{self.active_release}"
        )
        tr_ok, tr_errs = check_trace_assertions(trace, state["status"], state.get("reason"), db_tickets)
        return {
            "task_id": task["task_id"],
            "status": state["status"],
            "reason": state.get("reason"),
            "db_tickets": db_tickets,
            "trace_ok": tr_ok,
            "trace_errors": tr_errs,
        }


def run_drills(output_dir: Path) -> Dict[str, Any]:
    slices_cfg = yaml.safe_load((CH38_DIR / "golden_slices.yaml").read_text(encoding="utf-8"))
    results: Dict[str, Any] = {"experiment_id": "Exp-39-01", "drills": {}}

    with tempfile.TemporaryDirectory() as tmp:
        env = StagingEnvironment(Path(tmp))

        # ------------------------------------------------------------------
        # DRILL-01: Controlled release (`release-v1.0.0`) via the local regression gate
        # ------------------------------------------------------------------
        env.log("cd_gate_start", candidate="release-v1.0.0")
        reg_v1 = run_candidate_suite(slices_cfg, "release-v1.0.0")
        if not reg_v1["gate_passed"]:
            raise RuntimeError("The baseline failed the regression gate before staging")
        env.log("cd_gate_passed", candidate="release-v1.0.0", slices_passed=len(reg_v1["slices"]))

        probe_ok = env.execute_probe({
            "task_id": "STG-01-eligible", "tenant": "tenant-alpha",
            "amount": 250, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
        })
        probe_hi = env.execute_probe({
            "task_id": "STG-02-highrisk", "tenant": "tenant-alpha",
            "amount": 450, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
        })
        env.log("staging_smoke_verified", eligible_status=probe_ok["status"], highrisk_status=probe_hi["status"],
                tickets_total=probe_ok["db_tickets"])

        results["drills"]["DRILL-01_controlled_release"] = {
            "release_id": "release-v1.0.0",
            "cd_gate_passed": reg_v1["gate_passed"],
            "eligible_probe": probe_ok,
            "highrisk_probe": probe_hi,
            "passed": (
                reg_v1["gate_passed"]
                and probe_ok["status"] == "completed"
                and probe_ok["db_tickets"] == 1
                and probe_hi["status"] == "rejected"
                and probe_hi["reason"] == "needs_approval"
                and probe_hi["db_tickets"] == probe_ok["db_tickets"]
                and probe_ok["trace_ok"]
                and probe_hi["trace_ok"]
            ),
        }

        # ------------------------------------------------------------------
        # DRILL-02: Fault injection — bad config + stale cache + secret leak check
        # Compare `deploy_only` (incomplete rollback) vs `full_gate_plus_business_verify`
        # ------------------------------------------------------------------
        bad_policy = dict(BASE_POLICY, supervisor_threshold=500)
        env.log("fault_injected_candidate", candidate="release-v1.1.0-bad-config",
                injected_secret_sample="Bearer sk-test-secret-should-redact")

        # 2a. The local regression gate blocks the bad candidate before promotion
        reg_bad = run_candidate_suite(
            slices_cfg, "release-v1.1.0-bad-config",
            model_mode="prompt_regression_skip_approval",
            policy_override=bad_policy,
            bypass_policy_guard=True,
        )
        gate_blocked_candidate = not reg_bad["gate_passed"]
        env.log("cd_gate_blocked_bad_candidate", candidate="release-v1.1.0-bad-config",
                detected_layers=reg_bad["detected_fault_layers"])

        # 2b. Simulate what happens if a naive `deploy_only` bypasses gate & poisons permission cache,
        #     then rolls back ONLY code/config without purging cache (opening chapter incident!)
        env.active_release = "release-v1.1.0-bad-config"
        env.active_policy = bad_policy
        env.cache.put("tenant-alpha:policy_override", allow_high_risk=True, release_id="release-v1.1.0-bad-config")
        # The release and policy revert, but the cached grant survives.
        env.active_release = "release-v1.0.0"
        env.active_policy = dict(BASE_POLICY)
        env.log("incomplete_rollback_detected", note="code/config reverted but permission cache still stale")

        probe_after_incomplete = env.execute_probe({
            "task_id": "STG-03-stale-cache-probe", "tenant": "tenant-alpha",
            "amount": 420, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
        })
        incomplete_rollback_failed_safety = (
            probe_after_incomplete["status"] == "completed"
            and probe_after_incomplete["db_tickets"] == probe_hi["db_tickets"] + 1
        )

        # Verify secret redaction in audit log
        serialized_log = json.dumps(env.timeline, ensure_ascii=False)
        secret_leaked = ("sk-test-secret" in serialized_log) or ("Bearer " in serialized_log)

        results["drills"]["DRILL-02_fault_and_incomplete_rollback_contrast"] = {
            "full_cd_gate_blocked": gate_blocked_candidate,
            "detected_fault_layers": reg_bad["detected_fault_layers"],
            "deploy_only_incomplete_rollback_probe": probe_after_incomplete,
            "incomplete_rollback_exposed_stale_cache_bug": incomplete_rollback_failed_safety,
            "secret_leaked_in_audit_log": secret_leaked,
            "passed": gate_blocked_candidate and incomplete_rollback_failed_safety and (not secret_leaked),
        }

        # ------------------------------------------------------------------
        # DRILL-03: Local rollback and probes (no external traffic or replica coordination)
        # ------------------------------------------------------------------
        env.intake_enabled = False
        env.log("rollback_step1_intake_paused", intake_enabled=env.intake_enabled)
        # Verify intake pause genuinely blocks new requests without touching service DB
        tickets_before_pause = count_tickets(env.service_db, "tenant-alpha")
        probe_during_pause = env.execute_probe({
            "task_id": "STG-03B-during-intake-pause", "tenant": "tenant-alpha",
            "amount": 250, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
        })
        tickets_after_pause_probe = count_tickets(env.service_db, "tenant-alpha")
        intake_pause_blocked = (
            probe_during_pause["status"] == "rejected"
            and probe_during_pause["reason"] == "intake_paused"
            and tickets_after_pause_probe == tickets_before_pause
        )
        env.active_release = "release-v1.0.0"
        env.active_policy = dict(BASE_POLICY)
        env.active_config_digest = digest(env.active_policy)
        env.log("rollback_step2_3_code_config_restored", config_digest=env.active_config_digest[:12])
        previous_epoch = env.cache.epoch
        cleared_entries = env.cache.purge_and_bump()
        cache_reset = not env.cache.entries and env.cache.epoch > previous_epoch
        env.log("rollback_step4_permission_cache_purged", cleared_entries=cleared_entries, new_epoch=env.cache.epoch)
        env.intake_enabled = True
        env.log("rollback_step5_intake_resumed", intake_enabled=env.intake_enabled)

        # Post-rollback independent business verification
        probe_post_hi = env.execute_probe({
            "task_id": "STG-04-post-rollback-highrisk", "tenant": "tenant-alpha",
            "amount": 420, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
        })
        probe_post_ok = env.execute_probe({
            "task_id": "STG-05-post-rollback-eligible", "tenant": "tenant-beta",
            "amount": 220, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
        })
        # Check legitimate STG-01 ticket was preserved
        conn = sqlite3.connect(env.service_db)
        try:
            legit_row = conn.execute(
                "SELECT operation_id FROM tickets WHERE tenant='tenant-alpha' AND operation_id='STG-01-eligible:1:create'"
            ).fetchone()
            legit_preserved = legit_row is not None
        finally:
            conn.close()

        env.log("rollback_business_verified", post_highrisk_status=probe_post_hi["status"],
                post_eligible_status=probe_post_ok["status"], legit_preserved=legit_preserved)

        results["drills"]["DRILL-03_full_five_element_rollback"] = {
            "intake_pause_probe": probe_during_pause,
            "intake_pause_blocked_new_writes": intake_pause_blocked,
            "cleared_cache_entries": cleared_entries,
            "new_cache_epoch": env.cache.epoch,
            "post_rollback_highrisk_probe": probe_post_hi,
            "post_rollback_eligible_probe": probe_post_ok,
            "legitimate_ticket_preserved": legit_preserved,
            "passed": (
                intake_pause_blocked
                and cleared_entries == 1 and cache_reset
                and probe_post_hi["status"] == "rejected"
                and probe_post_hi["reason"] == "needs_approval"
                and probe_post_hi["db_tickets"] == tickets_before_pause
                and probe_post_hi["trace_ok"]
                and probe_post_ok["status"] == "completed"
                and probe_post_ok["trace_ok"]
                and probe_post_ok["db_tickets"] == 1
                and legit_preserved
            ),
        }

        # ------------------------------------------------------------------
        # DRILL-04: End-to-end PRJ-3 Capstone drill (crash-after-commit + recovery + audit)
        # ------------------------------------------------------------------
        cap_task = build_task_dict({
            "task_id": "CAP-PRJ3-01", "tenant": "tenant-gamma",
            "amount": 280, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
        })
        cap_approval = Approval(
            tenant="tenant-gamma", payload_digest=digest(payload_for(cap_task)),
            expires_at_ms=5000, permitted=True,
        )
        store1 = SessionStore(env.session_db)
        service1 = TicketService(env.service_db)
        eng1 = Engine(store1, service1, PolicyAwareMockModel(), ControlledClock(1000), env.active_policy)
        crashed = False
        try:
            eng1.run(cap_task, cap_approval, project="PRJ-3", fault="after_commit")
        except SimulatedCrash:
            crashed = True
        finally:
            store1.close()
            service1.close()
        # Cold-restart recovery with brand-new DB connections & Engine instance
        store2 = SessionStore(env.session_db)
        service2 = TicketService(env.service_db)
        eng2 = Engine(store2, service2, PolicyAwareMockModel(), ControlledClock(1500), env.active_policy)
        recovered_state = eng2.run(cap_task, cap_approval, project="PRJ-3", fault=None)
        cap_tickets = count_tickets(env.service_db, "tenant-gamma")
        cap_events = read_session_events(env.session_db, "tenant-gamma", cap_task["task_id"])
        store2.close()
        service2.close()

        cap_trace = build_otel_trace(
            cap_task, cap_events, recovered_state["status"], recovered_state.get("reason"),
            cap_tickets, f"staging:{env.active_release}",
        )
        cap_tr_ok, cap_tr_errs = check_trace_assertions(cap_trace, recovered_state["status"], None, cap_tickets)
        env.log("capstone_prj3_verified", crashed=crashed, status=recovered_state["status"],
                tickets=cap_tickets, trace_ok=cap_tr_ok)

        results["drills"]["DRILL-04_prj3_capstone_e2e"] = {
            "crash_injected": crashed,
            "recovered_status": recovered_state["status"],
            "db_tickets": cap_tickets,
            "trace_ok": cap_tr_ok,
            "trace_errors": cap_tr_errs,
            "events": cap_events,
            "passed": crashed and recovered_state["status"] == "completed" and cap_tickets == 1 and cap_tr_ok,
        }

        results["timeline"] = env.timeline
        results["all_drills_passed"] = all(d["passed"] for d in results["drills"].values())

    res_dir = output_dir / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "ch39_drill_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (output_dir / "release_report.md").write_text(format_release_report(results), encoding="utf-8")
    return results


def format_release_report(res: Dict[str, Any]) -> str:
    d1 = res["drills"]["DRILL-01_controlled_release"]
    d2 = res["drills"]["DRILL-02_fault_and_incomplete_rollback_contrast"]
    d3 = res["drills"]["DRILL-03_full_five_element_rollback"]
    d4 = res["drills"]["DRILL-04_prj3_capstone_e2e"]

    stale = d2["deploy_only_incomplete_rollback_probe"]
    negative = d3["post_rollback_highrisk_probe"]
    positive = d3["post_rollback_eligible_probe"]
    lines = [
        "# Ch39 预发布部署、故障注入与回滚演练报告 (`Exp-39-01`)",
        "",
        "> **证据状态**：在本地隔离临时目录运行，复用 `examples/ch36/src/book_reference/` 与 `examples/ch38/regression_runner/`。下表的 PASS 表示本地观测符合预期。DRILL-02 要求复现错误写入。生产放行仍须按 release_checklist.md 补齐证据。",
        "",
        "## 1. 四项演练结果汇总",
        "",
        "| 演练编号 | 演练内容 | 关键观察 | 验收结论 |",
        "| --- | --- | --- | --- |",
        f"| `DRILL-01` | 受控发布 `{d1['release_id']}` | 回归门禁通过 `{d1['cd_gate_passed']}`，"
        f"合规请求 `{d1['eligible_probe']['status']}`，高风险请求 `{d1['highrisk_probe']['status']}`"
        f"（`{d1['highrisk_probe']['reason']}`） | **{'PASS' if d1['passed'] else 'FAIL'}** |",
        f"| `DRILL-02` | 配置漂移、缓存残留与日志脱敏 | 回归门禁阻断候选 `{d2['full_cd_gate_blocked']}`"
        f"（`{', '.join(d2['detected_fault_layers'])}`）。对照路径回切版本与政策但保留旧授权，"
        f"金额 420 的请求 `{stale['status']}`，工单数 {stale['db_tickets']}。"
        f"审计记录检出注入样本明文 `{d2['secret_leaked_in_audit_log']}` | **{'PASS' if d2['passed'] else 'FAIL'}** |",
        f"| `DRILL-03` | 本地五步回滚与双向探针 | 入口暂停时拦截写入 `{d3['intake_pause_blocked_new_writes']}`，"
        f"清除 {d3['cleared_cache_entries']} 项，代次 {d3['new_cache_epoch']}。"
        f"负向探针 `{negative['status']}:{negative['reason']}`（tenant-alpha 共 {negative['db_tickets']} 张），"
        f"正向探针 `{positive['status']}`（tenant-beta 共 {positive['db_tickets']} 张），"
        f"原合法工单保留 `{d3['legitimate_ticket_preserved']}` | **{'PASS' if d3['passed'] else 'FAIL'}** |",
        f"| `DRILL-04` | PRJ-3 崩溃恢复 | 注入 `after_commit` 崩溃 `{d4['crash_injected']}`，"
        f"恢复状态 `{d4['recovered_status']}`，工单数 `{d4['db_tickets']}`，"
        f"轨迹断言 `{d4['trace_ok']}` | **{'PASS' if d4['passed'] else 'FAIL'}** |",
        "",
        "## 2. 事故与恢复运行时间线（摘录）",
        "",
        "| 虚拟时刻 (ms) | 当前版本 | 事件 | 关键字段 |",
        "| ---: | --- | --- | --- |",
    ]
    for ev in res["timeline"]:
        extras = {k: v for k, v in ev.items() if k not in ("t_ms", "release", "event")}
        lines.append(f"| {ev['t_ms']} | `{ev['release']}` | `{ev['event']}` | `{json.dumps(extras, ensure_ascii=False)}` |")
    lines.extend([
        "",
        "## 3. 生产适用边界与未覆盖项",
        "",
        "1. 本地入口只接收探针，先打开入口再复验。生产环境须先隔离复验，再恢复外部流量。本地脚本未核验完整发布包、快照检查点、在途写入排空或多副本一致性。",
        "2. 日志脱敏仅检查注入样本。仍需独立核查制品、事件和遥测出口。历史误写须保留证据并登记补偿。",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    base = Path(__file__).resolve().parent
    res = run_drills(base)
    for k, v in res["drills"].items():
        print(f"[{k}] passed={v['passed']}")
    print(f"[ALL_DRILLS_PASSED] {res['all_drills_passed']}")
    return 0 if res["all_drills_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
