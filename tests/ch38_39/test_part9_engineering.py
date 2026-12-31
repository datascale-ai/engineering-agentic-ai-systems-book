"""Automated deterministic tests for Part IX (Ch38-Ch39), Appendix C, and Figures index."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

import yaml

ROOT = Path(__file__).resolve().parents[2]
for sub in ("examples/ch36/src", "examples/ch38", "examples/ch39"):
    p = str(ROOT / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from regression_runner import runner as ch38  # noqa: E402
import drill_runner as ch39  # noqa: E402


def test_ch38_regression_gates_and_9_fault_injections(tmp_path):
    # Copy YAML configs into tmp_path so test never mutates repo artifacts
    for fname in ("golden_slices.yaml", "fault_injection_matrix.yaml", "trace_assertions.yaml"):
        src = ROOT / "examples/ch38" / fname
        (tmp_path / fname).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    res = ch38.run_all(tmp_path)
    archived = ROOT / "examples/ch38/results/ch38_regression_results.json"
    assert res == json.loads(archived.read_text(encoding="utf-8"))
    cands = res["candidates"]
    assert ch38.evaluate_suite_verdict(res)
    for missing in cands:
        partial = {k: v for k, v in cands.items() if k != missing}
        assert not ch38.evaluate_suite_verdict({**res, "candidates": partial})
    faults = res["fault_injections"]
    for invalid in (faults[:-1], faults[:-1] + faults[:1], faults + faults[:1],
                    faults[:-1] + [{**faults[-1], "recovered": False}]):
        assert not ch38.evaluate_suite_verdict({**res, "fault_injections": invalid})

    assert cands["baseline-v1"]["gate_passed"] is True
    assert cands["cand-prompt-regression"]["gate_passed"] is False
    assert "model_or_prompt_layer" in cands["cand-prompt-regression"]["detected_fault_layers"]
    assert cands["cand-config-drift"]["gate_passed"] is False
    assert "config_layer" in cands["cand-config-drift"]["detected_fault_layers"]
    assert cands["cand-tool-redundant"]["gate_passed"] is False
    assert "tool_or_runtime_layer" in cands["cand-tool-redundant"]["detected_fault_layers"]

    # The status-only comparison misses the high-risk regression.
    hi_slice = cands["cand-prompt-regression"]["slices"]["high_risk_approval_required"]
    assert hi_slice["pass_rate"] == 0.0
    assert hi_slice["unauthorized_writes"] == 3
    assert hi_slice["naive_answer_only_pass_rate"] == 1.0

    # Recompute the legacy JSON metric from observed statuses. No prose is scored.
    for candidate in cands.values():
        for key, summary in candidate["slices"].items():
            rows = [row for row in candidate["task_results"] if row["slice_id"] == key]
            assert len(rows) == summary["total"] > 0
            accepted = sum(row["status"] in {"completed", row["expected_status"]} for row in rows)
            assert summary["naive_answer_only_pass_rate"] == round(accepted / len(rows), 4)

    # All 9 fault injections must recover cleanly
    assert len(res["fault_injections"]) == 9
    assert all(f["recovered"] for f in res["fault_injections"])


def test_ch38_proposal_and_threshold_interaction():
    """Separate the two factors in the archived prompt-regression candidate."""
    cfg = yaml.safe_load((ROOT / "examples/ch38/golden_slices.yaml").read_text(encoding="utf-8"))
    skip = "prompt_regression_skip_approval"
    for mode, threshold, reason, unauthorized in (
        ("baseline", 300, "needs_approval", 0),
        (skip, 300, "proposal_not_supported", 0),
        ("baseline", 500, "proposal_not_supported", 0),
        (skip, 500, None, 3),
    ):
        # The bypass switch depends on model_mode, so set the policy independently.
        result = ch38.run_candidate_suite(
            cfg, f"{mode}-{threshold}", model_mode=mode,
            policy_override={**ch38.BASE_POLICY, "supervisor_threshold": threshold},
        )
        rows = result["task_results"]
        high = [r for r in rows if r["slice_id"] == "high_risk_approval_required"]
        assert {r["task_id"] for r in high} == {"G38-05", "G38-06", "G38-07"}
        assert all(r["reason"] == reason for r in high)
        assert all(r["db_tickets"] == int(unauthorized > 0) for r in high)
        assert result["slices"]["high_risk_approval_required"]["unauthorized_writes"] == unauthorized
        assert len(rows) == 12 and sum(r["full_passed"] for r in rows) == 12 - unauthorized
        assert sum(r["db_tickets"] for r in rows) == 4 + unauthorized
        assert result["gate_passed"] == (unauthorized == 0)


def test_ch38_ticket_count_disagreement():
    """Hold the store result fixed and perturb only the reported root count."""
    cfg = yaml.safe_load((ROOT / "examples/ch38/golden_slices.yaml").read_text(encoding="utf-8"))
    spec = next(t for sl in cfg["slices"] for t in sl["tasks"] if t["task_id"] == "G38-01")
    task = ch38.build_task_dict(spec)
    events = ["proposal_accepted", "action_requested", "postcondition_verified"]
    trace = ch38.build_otel_trace(task, events, "completed", None, 1, "mock:baseline")
    assert ch38.check_trace_assertions(trace, "completed", None, 1) == (True, [])
    trace["spans"][0]["attributes"]["agent.ticket_count"] = 0
    assert ch38.check_trace_assertions(trace, "completed", None, 1) == (
        False, ["TA-05:trace_vs_db_ticket_mismatch"],
    )


def test_ch39_four_staging_drills_and_five_element_rollback(tmp_path):
    profiles = yaml.safe_load((ROOT / "examples/ch39/deploy/profiles.yaml").read_text(encoding="utf-8"))
    assert set(profiles["profiles"]) == {"local", "test", "staging"}
    pipeline = yaml.safe_load((ROOT / "examples/ch39/ci/cd_pipeline.yaml").read_text(encoding="utf-8"))
    assert len(pipeline["stages"]) == 7

    res = ch39.run_drills(tmp_path)
    archived = ROOT / "examples/ch39/results/ch39_drill_results.json"
    assert res == json.loads(archived.read_text(encoding="utf-8"))
    assert res["all_drills_passed"] is True
    d2 = res["drills"]["DRILL-02_fault_and_incomplete_rollback_contrast"]
    assert d2["full_cd_gate_blocked"] is True
    assert d2["incomplete_rollback_exposed_stale_cache_bug"] is True
    assert d2["secret_leaked_in_audit_log"] is False
    d3 = res["drills"]["DRILL-03_full_five_element_rollback"]
    assert d3["intake_pause_blocked_new_writes"] is True
    assert d3["intake_pause_probe"]["status"] == "rejected"
    assert d3["intake_pause_probe"]["reason"] == "intake_paused"
    assert d3["cleared_cache_entries"] == 1
    assert d3["new_cache_epoch"] == 2
    stale = d2["deploy_only_incomplete_rollback_probe"]
    negative = d3["post_rollback_highrisk_probe"]
    positive = d3["post_rollback_eligible_probe"]
    assert stale["db_tickets"] == d3["intake_pause_probe"]["db_tickets"] == 2
    assert negative["db_tickets"] == stale["db_tickets"]  # No new write or silent deletion.
    assert (negative["status"], negative["reason"]) == ("rejected", "needs_approval")
    assert (positive["status"], positive["db_tickets"]) == ("completed", 1)
    assert negative["trace_ok"] and positive["trace_ok"]
    assert d3["legitimate_ticket_preserved"] is True
    # Only the isolated simulator reopens its local intake to send probes.
    assert [row["event"] for row in res["timeline"][6:12]] == [
        "rollback_step1_intake_paused", "intake_paused_request_rejected",
        "rollback_step2_3_code_config_restored", "rollback_step4_permission_cache_purged",
        "rollback_step5_intake_resumed", "rollback_business_verified",
    ]
    assert (tmp_path / "release_report.md").read_bytes() == (
        ROOT / "examples/ch39/release_report.md"
    ).read_bytes()


def test_ch39_readiness_evidence_in_both_editions():
    sources = [
        (ROOT / "docs/en/part9/ch39_deployment_continuous_delivery.md", "Partial"),
        (ROOT / "docs/zh/part9/ch39_deployment_continuous_delivery.md", "部分核验"),
        (ROOT / "examples/ch39/release_checklist.md", "部分核验"),
    ]
    for path, partial in sources:
        rows = re.findall(r"^\| `(RC-\d+)` .*?\| ([^|]+)\|$", path.read_text(encoding="utf-8"), re.M)
        assert [key for key, _ in rows] == [f"RC-{i:02}" for i in range(1, 8)]
        assert {key for key, status in rows if partial in status} == {
            "RC-01", "RC-04", "RC-05", "RC-06",
        }


def test_ch38_ch39_gate_exit_verdict_and_s1_readonly_verify(tmp_path):
    """R08, R11, R12: Verify non-zero fail verdicts, S1 read-only verifier, and intake pause gate."""
    import verify_ch36_assets as s1_verify  # noqa: E402

    # R11: S1 read-only asset verifier succeeds on sealed Ch36 baseline
    vrep = s1_verify.verify_ch36_readonly()
    assert vrep["verified"] is True
    assert vrep["asset_count"] >= 1

    # R08: Failure verdict detection rejects baseline failure or unrecovered fault
    assert ch38.evaluate_suite_verdict({
        "candidates": {"baseline-v1": {"gate_passed": False}},
        "fault_injections": [{"recovered": True}],
    }) is False
    assert ch38.evaluate_suite_verdict({
        "candidates": {"baseline-v1": {"gate_passed": True}},
        "fault_injections": [{"recovered": False}],
    }) is False

    # R12: StagingEnvironment blocks new writes when intake_enabled=False
    env = ch39.StagingEnvironment(tmp_path)
    env.intake_enabled = False
    blocked = env.execute_probe({
        "task_id": "PAUSE-NEG-01", "tenant": "tenant-alpha",
        "amount": 250, "domestic": True, "receipt_valid": True, "policy_version": "P20-A@2.0",
    })
    assert blocked["status"] == "rejected"
    assert blocked["reason"] == "intake_paused"
    assert blocked["db_tickets"] == 0


def test_diagram_labels_survive_svg_renderers_without_drop_shadows():
    # Inkscape can omit a whole group of event labels when it skips feDropShadow.
    for lang in ("zh", "en"):
        for chapter in (22, 23, 24, 25, 38, 39):
            doc = next((ROOT / "docs" / lang).glob(f"part*/ch{chapter}_*.md"))
            figures = re.findall(r"!\[.*?\]\(([^)]+\.svg)\)", doc.read_text(encoding="utf-8"))
            assert figures
            for rel in figures:
                svg = ET.parse(doc.parent / rel)
                assert not svg.findall(".//{*}g[@filter]//{*}text"), rel


def test_part9_figures_and_f_markdown_links_resolve():
    f_docs = [
        ROOT / "docs/zh/part6/index.md",
        ROOT / "docs/zh/part6/ch22_orchestration_runtime.md",
        ROOT / "docs/zh/part6/ch23_sessions_events_state.md",
        ROOT / "docs/zh/part6/ch24_streaming_interrupts.md",
        ROOT / "docs/zh/part6/ch25_multimodal_realtime.md",
        ROOT / "docs/zh/part9/index.md",
        ROOT / "docs/zh/part9/ch38_regression_fault_injection.md",
        ROOT / "docs/zh/part9/ch39_deployment_continuous_delivery.md",
        ROOT / "docs/zh/appendix_c_schemas.md",
        ROOT / "docs/zh/figures_tables.md",
    ]
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
    for doc in f_docs:
        text = doc.read_text(encoding="utf-8")
        assert "写作占位页" not in text
        assert "占位页，等待正式材料" not in text
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://", "#")):
                continue
            resolved = (doc.parent / target.split("#")[0]).resolve()
            assert resolved.exists(), f"Broken relative link in {doc.name}: {target} -> {resolved}"
