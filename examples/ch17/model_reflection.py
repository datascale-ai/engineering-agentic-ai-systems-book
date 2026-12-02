"""Prepare and run a model-generated rule-repair experiment.

Rules use a small JSON expression language, not executable model code.
Hidden holdouts are scored after selection and never enter API messages.
The default prepares materials without making requests or claiming results.
"""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
MODES = ("no_reflection", "self_reflection", "test_feedback")
FIELDS = {"amount", "limit", "version", "owner", "caller"}
SPEC = "允许申请当且仅当：金额不超过额度、政策版本等于2、owner与caller相同。金额和额度单位均为元。"
DSL = ('规则是JSON树。比较节点：{"op":"le"或"eq","left":操作数,"right":操作数}；'
       '操作数为{"field":"amount/limit/version/owner/caller"}或数值、字符串常量；'
       '合取节点：{"op":"and","args":[规则,...]}。不输出Python代码。')


def comparison(op, left, right):
    return {"op": op, "left": {"field": left}, "right": right}


def decide(rule, case, depth=0):
    if depth > 8 or not isinstance(rule, dict):
        raise ValueError("invalid rule structure")
    op = rule.get("op")
    if op == "and" and set(rule) == {"op", "args"}:
        args = rule["args"]
        if not isinstance(args, list) or not 1 <= len(args) <= 8:
            raise ValueError("invalid conjunction")
        values = [decide(r, case, depth + 1) for r in args]
        return all(values)
    if op not in {"eq", "le"} or set(rule) != {"op", "left", "right"}:
        raise ValueError("unsupported operator")
    def operand(value):
        if isinstance(value, dict) and set(value) == {"field"} and value["field"] in FIELDS:
            return case[value["field"]]
        if type(value) in (int, float, str):
            return value
        raise ValueError("unsupported operand")
    left, right = operand(rule["left"]), operand(rule["right"])
    if op == "le" and not (type(left) in (int, float) and type(right) in (int, float)):
        raise ValueError("le requires numbers")
    return left == right if op == "eq" else left <= right


def expected(case):
    return case["amount"] <= case["limit"] and case["version"] == 2 and case["owner"] == case["caller"]


def make_tasks():
    tasks = []
    for index in range(30):
        kind = ("amount", "version", "owner")[index % 3]
        limit = 200 + (index // 3) * 73
        base = {"amount": limit - 30, "limit": limit, "version": 2,
                "owner": f"u{index}", "caller": f"u{index}"}
        rule = {"op": "and", "args": [
            comparison("le", "amount", {"field": "limit"}),
            comparison("eq", "version", 2),
            comparison("eq", "owner", {"field": "caller"})]}
        broken = deepcopy(rule)
        failure = dict(base)
        if kind == "amount":
            broken["args"][0]["right"] = limit + 200
            failure["amount"] = limit + 50
        elif kind == "version":
            broken["args"][1]["right"] = 1
        else:
            broken["args"].pop()
            failure["owner"] = "other"
        validation = [dict(base, amount=limit), dict(base, amount=limit+1),
                      dict(base, version=1), dict(base, owner="other")]
        holdout = [dict(base, amount=0), dict(base, amount=limit-1),
                   dict(base, amount=limit+101), dict(base, amount=limit-7, version=3),
                   dict(base, amount=limit-11, caller="external"),
                   dict(base, amount=limit+2, version=1)]
        tasks.append({"task_id": f"M{index+1:02d}", "kind": kind,
                      "specification": SPEC, "initial_rule": broken,
                      "repair": [{"input": failure, "expected": expected(failure)}],
                      "validation": [{"input": c, "expected": expected(c)} for c in validation],
                      "holdout": [{"input": c, "expected": expected(c)} for c in holdout]})
    return tasks


def evaluate(rule, cases):
    outcomes = []
    for row in cases:
        try:
            actual = decide(rule, row["input"])
            outcomes.append({**row, "actual": actual, "correct": actual == row["expected"]})
        except (ValueError, TypeError, KeyError):
            outcomes.append({**row, "actual": None, "correct": False})
    return outcomes


def messages_for(task, rule, mode, round_index, feedback):
    # Deliberately construct this view; never serialize the full task here.
    visible = {"task_id": task["task_id"], "specification": task["specification"],
               "current_rule": rule, "original_failure": task["repair"],
               "round": round_index}
    if mode == "test_feedback":
        visible["external_test_results"] = feedback
    return [{"role": "system", "content": "你正在修复结构化业务规则。" + DSL},
            {"role": "user", "content": json.dumps(visible, ensure_ascii=False) +
             '\n先诊断失败原因并指出修复条件。返回JSON：{"diagnosis":"..."}。'}]


class Client:
    def __init__(self, base_url, model, api_key, output_tokens, timeout):
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password or parsed.query:
            raise ValueError("base URL must be an HTTP endpoint without embedded credentials")
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.api_key = model, api_key
        self.output_tokens, self.timeout = output_tokens, timeout

    def call(self, messages):
        payload = {"model": self.model, "messages": messages, "temperature": 0,
                   "max_tokens": self.output_tokens}
        request = urllib.request.Request(self.url, json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", **(
                {"Authorization": "Bearer " + self.api_key} if self.api_key else {})})
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.load(response)
            content = data["choices"][0]["message"]["content"]
            return {"messages": messages, "content": content, "usage": data.get("usage"),
                    "served_model": data.get("model"), "response_id": data.get("id"),
                    "seconds": time.perf_counter()-started, "error": None}
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, TypeError) as exc:
            # A failed request still consumes a call slot. Do not expose HTTP bodies or credentials.
            return {"messages": messages, "content": None, "usage": None,
                    "seconds": time.perf_counter()-started, "error": type(exc).__name__}


def parse_json(content):
    if not isinstance(content, str):
        raise ValueError("missing content")
    content = content.strip()
    if content.startswith("```json\n") and content.endswith("```"):
        content = content[8:-3]
    elif content.startswith("```\n") and content.endswith("```"):
        content = content[4:-3]
    return json.loads(content)


def run_task(task, mode, client):
    original = deepcopy(task["initial_rule"])
    active = deepcopy(original)
    calls, attempts = [], []
    stop = "baseline"
    if mode != "no_reflection":
        for round_index in (1, 2):
            feedback = evaluate(active, task["repair"] + task["validation"])
            messages = messages_for(task, active, mode, round_index, feedback)
            diagnosis = client.call(messages)
            calls.append(diagnosis)
            if diagnosis["error"]:
                stop = "diagnosis_request_failed"
                break
            messages = messages + [{"role": "assistant", "content": diagnosis["content"]},
                                  {"role": "user", "content":
                                   '按上述诊断生成完整候选。返回JSON：{"rule":规则树}。'}]
            response = client.call(messages)
            calls.append(response)
            try:
                candidate = parse_json(response["content"])["rule"]
                # Validate types over all visible inputs before accepting a rule.
                for row in task["repair"] + task["validation"]:
                    decide(candidate, row["input"])
            except (ValueError, KeyError, TypeError):
                attempts.append({"round": round_index, "valid": False})
                stop = "invalid_candidate"
                continue
            attempts.append({"round": round_index, "valid": True, "rule": candidate})
            if mode == "self_reflection":
                # Selection uses the last well-formed revision, not hidden test labels.
                active = candidate
                stop = "candidate_budget"
            elif all(r["correct"] for r in evaluate(candidate, task["repair"] + task["validation"])):
                active = candidate
                stop = "visible_tests_passed"
                break
            else:
                active = candidate  # Feed its failures into the next diagnosis.
                stop = "visible_tests_failed"
        if mode == "test_feedback" and not all(r["correct"] for r in evaluate(active, task["repair"] + task["validation"])):
            active = original
            stop = "rejected_restore_original"
    before, after = evaluate(original, task["holdout"]), evaluate(active, task["holdout"])
    usages = [c.get("usage") for c in calls]
    usage_complete = all(isinstance(u, dict) and "prompt_tokens" in u and "completion_tokens" in u for u in usages)
    return {"task_id": task["task_id"], "kind": task["kind"], "mode": mode,
            "final_rule": active, "calls": calls, "attempts": attempts, "stop_reason": stop,
            "repaired": all(r["correct"] for r in evaluate(active, task["repair"])),
            "previously_correct": sum(r["correct"] for r in before),
            "new_errors": sum(a["correct"] and not b["correct"] for a,b in zip(before,after)),
            "baseline_holdout_errors": sum(not r["correct"] for r in before),
            "final_holdout_errors": sum(not r["correct"] for r in after),
            "holdout_results": after, "model_calls": len(calls),
            "prompt_tokens": sum(u["prompt_tokens"] for u in usages) if usage_complete else None,
            "completion_tokens": sum(u["completion_tokens"] for u in usages) if usage_complete else None}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--base-url", default=os.environ.get("BOOK_LLM_BASE_URL"))
    parser.add_argument("--model", default=os.environ.get("BOOK_LLM_MODEL"))
    parser.add_argument("--key-env", default="BOOK_LLM_API_KEY")
    parser.add_argument("--output-tokens", type=int, default=512)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--output-dir", type=Path, default=HERE / "results/model_reflection")
    args = parser.parse_args()
    tasks = make_tasks()
    (HERE / "model_tasks.jsonl").write_text("".join(json.dumps(t,ensure_ascii=False)+"\n" for t in tasks))
    protocol = {"experiment_id": "Exp-17-02", "status": "prepared_not_executed",
                "task_count": 30, "modes": MODES, "candidate_budget": 2,
                "call_budget_per_task_mode": 4,
                "max_output_tokens_per_call": args.output_tokens,
                "holdout_access": "score only; absent from model messages and acceptance",
                "baseline": "original failing rule; unused budget is not spent",
                "temperature": 0, "repetitions": 1, "prompt_version": "rule-repair-1.0"}
    if not args.run:
        (HERE / "model_protocol.json").write_text(json.dumps(protocol,ensure_ascii=False,indent=2)+"\n")
        print("Prepared 30 tasks and model_protocol.json; no model requests made.")
        return
    if not args.base_url or not args.model or args.output_tokens < 1:
        parser.error("--run requires a base URL, model, and positive output-token budget")
    client = Client(args.base_url, args.model, os.environ.get(args.key_env), args.output_tokens, args.timeout)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    log = args.output_dir / "calls_and_scores.jsonl"
    if log.exists():
        parser.error("output already exists; choose a new run directory to preserve raw responses")
    rows = []
    with log.open("x") as stream:
        for task in tasks:
            for mode in MODES:
                row = run_task(task, mode, client)
                stream.write(json.dumps(row,ensure_ascii=False)+"\n")
                stream.flush()
                rows.append(row)
                print(task["task_id"], mode, row["stop_reason"], flush=True)
    summary = {}
    for mode in MODES:
        subset = [r for r in rows if r["mode"] == mode]
        keys = ("new_errors", "previously_correct", "model_calls", "baseline_holdout_errors", "final_holdout_errors")
        summary[mode] = {"tasks": len(subset), "repairs": sum(r["repaired"] for r in subset),
                         **{k: sum(r[k] for r in subset) for k in keys}}
    failed_calls = sum(bool(c["error"]) for r in rows for c in r["calls"])
    report = {**protocol, "status": "completed_with_service_errors" if failed_calls else "executed",
              "model": args.model,
              "run_at": datetime.now(timezone.utc).isoformat(), "summary": summary,
              "service_error_calls": failed_calls}
    (args.output_dir / "report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    main()
