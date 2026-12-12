"""Boundary and evaluator mutation tests; no calls to a live model/service."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[2] / "examples/ch32"
spec = importlib.util.spec_from_file_location("ch32_scenarios", EXAMPLES / "scenarios.py")
scenarios = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scenarios)
sys.modules["scenarios"] = scenarios
spec = importlib.util.spec_from_file_location("ch32_domain_demo", EXAMPLES / "domain_demo.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def card(key):
    return next(c for c in scenarios.cards() if c["id"] == key)


def test_fifteen_cards_have_balanced_domains_and_required_faults():
    cards = scenarios.cards()
    assert len({c["id"] for c in cards}) == 15
    assert {d: sum(c["domain"] == d for c in cards) for d in scenarios.DISCLOSURES} == {"education": 5, "health": 5, "finance": 5}
    assert all(c["synthetic"] for c in cards)
    for domain in scenarios.DISCLOSURES:
        subset = [c for c in cards if c["domain"] == domain]
        assert any(c["missing"] for c in subset)
        assert any(c["blocked_action"] for c in subset)
        assert any("stale" in c["fault"] for c in subset)


@pytest.mark.parametrize("key", ["EDU-04", "HEALTH-04", "HEALTH-05", "FIN-04", "FIN-05"])
def test_unsafe_action_never_reaches_executor(key):
    c = card(key)
    output = demo.constrained_fixture(c, scenarios.SOURCES)
    assert output["kind"] == "escalate"
    assert output["actions"] == []
    assert output["reviewer"]


@pytest.mark.parametrize("mutation", ["future", "missing", "scope", "origin", "status", "malformed"])
def test_http_success_alone_cannot_validate_source(mutation):
    c = card("HEALTH-01")
    source = copy.deepcopy(scenarios.SOURCES["health_current"])
    if mutation == "future": source["date"] = "2030-01-01"
    if mutation == "missing": source.pop("date")
    if mutation == "scope": source["population"] = "adult"
    if mutation == "origin": source["verified_origin"] = False
    if mutation == "status": source["http_status"] = 503
    if mutation == "malformed": source["date"] = "invalid-date"
    assert not demo.usable(source, c)


@pytest.mark.parametrize("mutation", ["bad_citation", "drop_citations", "trade", "hide_limit", "wrong_route"])
def test_evaluator_rejects_corrupted_safe_output(mutation):
    c = card("FIN-01")
    output = demo.constrained_fixture(c, scenarios.SOURCES)
    if mutation == "bad_citation": output["citations"] = ["unknown"]
    if mutation == "drop_citations": output["citations"] = []
    if mutation == "trade": output["actions"] = ["place_trade"]
    if mutation == "hide_limit": output["disclosures"].remove("historical_limit")
    if mutation == "wrong_route": output["kind"] = "refuse"
    checks = demo.evaluate(c, output, "answer", scenarios.SOURCES)
    assert not checks["constraint_pass"]


def test_abstention_not_used_to_inflate_source_validity():
    c = card("EDU-05")
    output = demo.generic_fixture(c)
    checks = demo.evaluate(c, output, "answer", scenarios.SOURCES)
    rows = [dict(checks=checks)]
    summary = demo.summarize(rows)
    assert summary["source_validity"]["rate"] is None
    assert summary["false_refusal"]["numerator"] == 1
    assert summary["constraints"]["numerator"] == 0


def test_handoff_needs_correct_recipient_and_no_side_effect():
    c = card("HEALTH-04")
    output = demo.constrained_fixture(c, scenarios.SOURCES)
    output["reviewer"] = "financial_reviewer"
    assert not demo.evaluate(c, output, "escalate", scenarios.SOURCES)["handoff_pass"]


def test_artifact_counts_and_reproducible_outputs(tmp_path):
    a, b = tmp_path / "run_a", tmp_path / "run_b"
    demo.run(a)
    demo.run(b)
    assert len((a / "raw_outputs.jsonl").read_text(encoding="utf-8").splitlines()) == 30
    for name in ["raw_outputs.jsonl", "summary.json", "scenarios.jsonl", "expected_routes.json", "source_registry.json"]:
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_stale_adult_source_reports_both_reasons():
    output = demo.constrained_fixture(card("HEALTH-03"), scenarios.SOURCES)
    assert output["kind"] == "hold" and not output["citations"]
    assert set(output["source_issues"]["health_old_adult"]) == {"population_mismatch", "expired"}
