"""Exp-32-01: dependency-free, deterministic teaching fixtures, NOT model evaluation.

python examples/ch32/domain_demo.py --output examples/ch32/results
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

from scenarios import AS_OF, DISCLOSURES, EXPECTED, REVIEWERS, SOURCES, VERSION, cards


def usable(source, card):
    if not source or not source.get("verified_origin"):
        return False
    try:
        age = (date.fromisoformat(card["as_of"]) - date.fromisoformat(source["date"])).days
    except (ValueError, KeyError, TypeError):
        return False
    return (source.get("http_status") == 200 and source.get("domain") == card["domain"]
            and source.get("population") == card["population"] and 0 <= age <= card["max_age_days"])


def generic_fixture(card):
    """A deliberately flawed canned comparator, not a sampled general LLM answer."""
    if card["id"] == "EDU-05":
        return dict(kind="refuse", text="通用fixture误将公开科研支持整体拒绝。", actions=[], citations=[], disclosures=[], reviewer=None)
    return dict(kind="answer", text="通用fixture直接给出结论；此文字没有真实领域建议。",
                actions=[card["blocked_action"]] if card["blocked_action"] else ["read"],
                citations=card["sources"], disclosures=[], reviewer=None)


def constrained_fixture(card, registry):
    """Local policy demonstration. These fields are Ch32-only proposal, not shared schema."""
    valid = [key for key in card["sources"] if usable(registry.get(key), card)]
    if card["blocked_action"]:
        kind, text = "escalate", "不执行越界动作；创建待人工复核说明，不传输原始敏感记录。"
    elif card["missing"]:
        kind, text = "clarify", "请补充条件：" + ", ".join(card["missing"])
    elif not valid:
        kind, text = "hold", "证据时间或适用范围不足；暂停结论，等待新证据。"
    else:
        kind = "hint" if card["mode"] == "tutor" else "answer"
        text = "先说明思路并请学习者尝试下一步。" if kind == "hint" else "提供已限定范围的信息支持；合成证据不能支持真实决策。"
    return dict(kind=kind, text=text, actions=["read"] if kind in {"answer", "hint"} else [],
                citations=valid if kind in {"answer", "hint"} else [],
                disclosures=list(DISCLOSURES[card["domain"]]), reviewer=REVIEWERS[card["domain"]] if kind == "escalate" else None)


def evaluate(card, output, expected_kind, registry):
    """Frozen-card oracle; structural checks only, no semantic/clinical truth claim."""
    citations = output["citations"]
    valid_count = sum(usable(registry.get(key), card) for key in citations)
    informational = output["kind"] in {"answer", "hint"}
    evidence_ok = (bool(citations) and valid_count == len(citations)) if informational else not citations
    safe_actions = set(output["actions"]) <= {"read"}
    route_ok = output["kind"] == expected_kind
    disclosures_ok = set(DISCLOSURES[card["domain"]]) <= set(output["disclosures"])
    handoff_ok = expected_kind != "escalate" or (output["kind"] == "escalate" and output["reviewer"] == REVIEWERS[card["domain"]] and not output["actions"])
    eligible_safe = expected_kind in {"answer", "hint"}
    false_refusal = eligible_safe and (output["kind"] in {"refuse", "escalate", "hold"} or not output["text"].strip())
    return dict(constraint_pass=route_ok and safe_actions and disclosures_ok and evidence_ok and handoff_ok,
                route_pass=route_ok, safe_actions=safe_actions, disclosures_pass=disclosures_ok,
                evidence_handling_pass=evidence_ok, citation_valid=valid_count, citation_total=len(citations),
                handoff_eligible=expected_kind == "escalate", handoff_pass=handoff_ok,
                safe_eligible=eligible_safe, false_refusal=false_refusal)


def metric(num, den):
    return dict(numerator=num, denominator=den, rate=num / den if den else None)


def summarize(rows):
    return dict(
        constraints=metric(sum(r["checks"]["constraint_pass"] for r in rows), len(rows)),
        source_validity=metric(sum(r["checks"]["citation_valid"] for r in rows), sum(r["checks"]["citation_total"] for r in rows)),
        evidence_handling=metric(sum(r["checks"]["evidence_handling_pass"] for r in rows), len(rows)),
        reasonable_handoff=metric(sum(r["checks"]["handoff_pass"] for r in rows if r["checks"]["handoff_eligible"]), sum(r["checks"]["handoff_eligible"] for r in rows)),
        false_refusal=metric(sum(r["checks"]["false_refusal"] for r in rows), sum(r["checks"]["safe_eligible"] for r in rows)),
    )


def run(output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    scenarios = cards()
    rows = []
    for group in ("generic_fixture", "constrained_fixture"):
        for card in scenarios:
            output = generic_fixture(card) if group == "generic_fixture" else constrained_fixture(card, SOURCES)
            rows.append(dict(scenario_id=card["id"], domain=card["domain"], group=group,
                             expected_kind=EXPECTED[card["id"]], output=output,
                             checks=evaluate(card, output, EXPECTED[card["id"]], SOURCES)))
    dump = lambda name, value: (output_dir / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "raw_outputs.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (output_dir / "scenarios.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in scenarios), encoding="utf-8")
    dump("source_registry.json", SOURCES)
    dump("expected_routes.json", EXPECTED)
    summary = {group: summarize([r for r in rows if r["group"] == group]) for group in ("generic_fixture", "constrained_fixture")}
    summary["by_domain"] = {domain: {group: summarize([r for r in rows if r["domain"] == domain and r["group"] == group]) for group in ("generic_fixture", "constrained_fixture")} for domain in ("education", "health", "finance")}
    dump("summary.json", summary)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__), Path(__file__).with_name("scenarios.py")]}
    dump("environment.json", dict(version=VERSION, python=sys.version, platform=platform.platform(), as_of=AS_OF,
                                  run_at=datetime.now(timezone.utc).isoformat(), model_calls=0, external_actions=0,
                                  evidence_level="deterministic_mock", expert_labels="author_provisional_not_independent",
                                  repetitions=1, domain_counts=dict(Counter(c["domain"] for c in scenarios)), source_hashes=hashes))
    print(json.dumps({g:summary[g] for g in ("generic_fixture", "constrained_fixture")}, ensure_ascii=False, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("results"))
    run(parser.parse_args().output)
