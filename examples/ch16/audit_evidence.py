"""Score saved retrieval outputs independently of the answer renderer.

The source-support check covers this corpus's single monetary proposition.
Task alignment uses gold IDs only in scoring, never during retrieval.
"""

import argparse
from datetime import date
import json
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from d_shared.retrieval import permitted

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "d_shared/data"


def fraction(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "rate": numerator / denominator if denominator else None}


def score_answer(row, question, documents):
    answer = row["answer"]
    evidence_id = answer.get("evidence")
    answered = answer.get("answer") is not None or answer.get("limit_yuan") is not None
    abstained = not answered and evidence_id is None and answer.get("status") == "insufficient_evidence"
    document = documents.get(evidence_id)
    checks = {
        "source_exists": document is not None,
        "quote_matches": bool(document and answer.get("quote") == document["text"]),
        "scope_valid": bool(document and permitted(
            document, question["department"], question["as_of"])),
        "amount_matches": bool(document and answer.get("limit_yuan") == document["limit_yuan"]
                               and f"{document['limit_yuan']}元" in document["text"]),
        "sentence_matches": bool(document and answer.get("answer") ==
                                 f"{document['topic']}当前上限为{document['limit_yuan']}元。"),
    }
    citation_supported = answered and all(checks.values())
    task_aligned = (
        answered
        and evidence_id in question["relevant"]
        and answer.get("limit_yuan") == question["expected_limit_yuan"]
    )
    return {
        "question_id": row["question_id"], "strategy": row["strategy"],
        "slice": question["kind"], "answerable": bool(question["relevant"]),
        "answered": answered, "abstained": abstained, "evidence_id": evidence_id,
        "checks": checks, "citation_supported": citation_supported,
        "task_aligned": task_aligned,
        "evidence_supported": citation_supported and task_aligned,
        "answer_correct": (citation_supported and task_aligned)
        if question["relevant"] else abstained,
    }


def summarize(rows):
    answered = [r for r in rows if r["answered"]]
    positive = [r for r in rows if r["answerable"]]
    negative = [r for r in rows if not r["answerable"]]
    return {
        "questions": len(rows),
        "answer_coverage": fraction(len(answered), len(rows)),
        "citation_support": fraction(sum(r["citation_supported"] for r in answered), len(answered)),
        "evidence_support": fraction(sum(r["evidence_supported"] for r in answered), len(answered)),
        "answer_accuracy": fraction(sum(r["answer_correct"] for r in rows), len(rows)),
        "false_rejection": fraction(sum(r["abstained"] for r in positive), len(positive)),
        "no_answer_recognition": fraction(sum(r["abstained"] for r in negative), len(negative)),
        "unsupported_answers": [r["question_id"] for r in answered if not r["evidence_supported"]],
    }


def audit(report):
    documents = {d["chunk_id"]: d for d in map(json.loads, (DATA / "policies.jsonl").read_text().splitlines())}
    questions = {q["question_id"]: q for q in map(json.loads, (DATA / "rag_eval_set.jsonl").read_text().splitlines())}
    rows = [score_answer(r, questions[r["question_id"]], documents) for r in report["rows"]]
    if not rows:
        raise ValueError("retrieval report contains no scored rows")
    expected = set(questions)
    summaries = {}
    for strategy in sorted({r["strategy"] for r in rows}):
        subset = [r for r in rows if r["strategy"] == strategy]
        if len(subset) != len(expected) or {r["question_id"] for r in subset} != expected:
            raise ValueError(f"incomplete or duplicate question rows: {strategy}")
        summaries[strategy] = summarize(subset)
        summaries[strategy]["slices"] = {
            kind: summarize([r for r in subset if r["slice"] == kind])
            for kind in sorted({r["slice"] for r in subset})
        }
    lexical_times = [r["lexical_ms"] for r in report["rows"] if r["strategy"] == "bm25"]
    combined_times = [r["dense_and_fusion_ms"] for r in report["rows"]
                      if r["strategy"] == "bm25" and r.get("dense_and_fusion_ms") is not None]
    def timing(values):
        return {"count": len(values), "median_ms": statistics.median(values),
                "max_ms": max(values), "total_ms": sum(values)} if values else None
    return {
        "experiment_id": "Exp-16-01", "scored_on": date.today().isoformat(),
        "kind": "independent_rescoring_of_saved_closed_domain_outputs",
        "support_unit": "one monetary sentence per answered question",
        "source_check": "exact quote, amount and sentence; current permitted source",
        "task_alignment": "selected evidence ID belongs to the gold relevant set",
        "summary": summaries,
        "resources": {
            "queries": len(questions), "generation_calls": 0,
            "query_embeddings": len(questions) if report.get("encoder") else 0,
            "passage_embeddings": sum(
                permitted(document, "B", "2026-11-09") for document in documents.values()
            ) if report.get("encoder") else 0,
            "lexical_stage": timing(lexical_times),
            "dense_fusion_shared_stage": timing(combined_times),
            "timing_scope": "saved warm query stages; not isolated strategy timings",
            "cold_start_seconds": None, "energy_kwh": None, "money_cost": None,
            "unmeasured_costs": ["model download/loading", "index storage", "energy", "operator time"],
        },
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=HERE / "results/retrieval_dense.json")
    parser.add_argument("--output", type=Path, default=HERE / "results/evidence_metrics.json")
    args = parser.parse_args()
    report = audit(json.loads(args.report.read_text()))
    report["input_report"] = args.report.name
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for strategy, metrics in report["summary"].items():
        support = metrics["evidence_support"]
        print(f"{strategy}: evidence support {support['numerator']}/{support['denominator']}")
    print(f"Wrote {len(report['rows'])} scored rows to {args.output}")


if __name__ == "__main__":
    main()
