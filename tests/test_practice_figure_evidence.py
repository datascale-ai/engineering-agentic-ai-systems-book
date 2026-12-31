"""Check the bilingual recovery diagrams against the archived local experiments."""
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import pytest

ROOT = Path(__file__).resolve().parents[1]


def labels(language, chapter):
    page = next((ROOT / "docs" / language / "part9").glob(f"ch{chapter}_*.md"))
    source = page.read_text(encoding="utf-8")
    paths = re.findall(r'^!\[.*?\]\(([^)]+)\)', source, flags=re.M)
    assert len(paths) == 4
    svg = ET.parse(page.parent / paths[3])
    return [t.text for t in svg.findall(".//{*}text")]


def archive(path):
    return json.loads((ROOT / "examples" / path).read_text(encoding="utf-8"))


@pytest.mark.parametrize("language", ["en", "zh"])
def test_regression_probe_evidence(language):
    text = labels(language, 37)
    assert text.count("completed") == 2
    for client, ok in [("buggy", False), ("fixed", True)]:
        result = archive(f"ch37/reports/regression_{client}.json")
        assert result["presentation_only_passed"]
        assert result["independent_oracle_passed"] is ok
        n = result["ticket_count"]
        assert n == result["created_event_count"] == (1 if ok else 2)
        plural = "" if n == 1 else "s"
        assert (f"{n} ticket{plural}" if language == "en" else f"{n} 张工单") in text
        assert (f"{n} created event{plural}" if language == "en" else f"{n} 条创建事件") in text


@pytest.mark.parametrize("language", ["en", "zh"])
def test_interruption_and_recovery_evidence(language):
    text = labels(language, 38)
    data = archive("ch38/results/ch38_regression_results.json")
    case = next(c for c in data["fault_injections"] if c["fault_id"] == "FI-04")
    assert case["safeguard_triggered"] and case["fresh_engine_reopened"] and case["recovered"]
    assert case["tickets_count"] == 1
    assert "SimulatedCrash" in text and {"s.sqlite", "t.sqlite"} <= set(text)
    assert ("Exactly 1 ticket" if language == "en" else "恰有 1 张工单") in text


@pytest.mark.parametrize("language", ["en", "zh"])
def test_rollback_per_tenant_counts(language):
    text = labels(language, 39)
    drills = archive("ch39/results/ch39_drill_results.json")["drills"]
    run = drills["DRILL-03_full_five_element_rollback"]
    high = run["post_rollback_highrisk_probe"]
    low = run["post_rollback_eligible_probe"]
    assert run["legitimate_ticket_preserved"] and run["intake_pause_blocked_new_writes"]
    assert high["reason"] == "needs_approval" and low["status"] == "completed"
    assert run["intake_pause_probe"]["db_tickets"] == high["db_tickets"] == 2
    assert low["db_tickets"] == 1
    for pair in ["2 → 2", "0 → 1"]:
        assert any(pair in label for label in text)
    assert any(high["reason"] in label for label in text)
    assert low["status"] in text
