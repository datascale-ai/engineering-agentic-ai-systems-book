# Chapter 38: Evaluation Regression, Fault Injection, and Observability Testing

## Abstract

Any prompt adjustment, policy configuration update, or tool-runtime change in an agentic system can appear healthy during routine interactions while introducing silent regressions along high-risk approval boundaries or failure-recovery paths. Building on the shared reference implementation and layered testing framework from the preceding chapters, this chapter combines risk slicing, trajectory projection, observability assertions, and sandboxed fault injection into a repeatable automated quality gate. It begins by contrasting passing demonstrations against unauthorized high-risk writes, using a conjunctive per-slice gate to show why global average scores fail to protect critical boundaries. It then formalizes trajectory projection onto stable invariants, presents five deterministic trajectory assertions (`TA-01`–`TA-05`) aligned with the OpenTelemetry GenAI Semantic Conventions together with a minimal runnable checker, and validates business recovery invariants under nine controlled fault classes (`FI-01`–`FI-09`) inside local temporary sandboxes with bounded blast radius. Finally, controlled regression comparisons across the shared reference implementation and four candidate versions establish the evidence boundaries of deterministic sandbox verification, followed by tiered gate design, verification scenario derivation, and fault-localization guidance for deployed services.

## Keywords

Evaluation regression · Risk slicing · Baseline governance · Trajectory projection and diff · OpenTelemetry GenAI · Observability assertions · Fault injection · Blast radius · Quality gates

## 38.1 From manual spot checks to deterministic quality gates

### 38.1.1 Demo success versus risk-slice regression

Consider the following illustrative scenario constructed to motivate regression gates; it is not a record of an actual corporate incident. Under baseline policy `P20-A@2.0` of an enterprise policy-research and ticketing assistant, domestic expense requests with valid receipts up to 300 CNY may create a ticket directly; requests above 300 CNY and up to 500 CNY require supervisor approval and forbid unapproved direct writes; requests above 500 CNY, international requests, or requests with invalid receipts must be rejected unconditionally. During an iteration aimed at reducing false rejections on routine claims, the team simultaneously refined prompt wording and adjusted a policy threshold setting. Before release, maintainers ran their customary spot check on four common claims between 120 and 300 CNY. The assistant replied fluently, cited the right policy clauses, and created the external tickets accurately.

Once this candidate entered the automated regression pipeline, a regression surfaced on a different class of requests. The routine compliance slice `standard_eligible` still achieved a pass rate of 1.00, but on the high-risk approval slice `high_risk_approval_required` (claims of 350, 480, and 500 CNY), the candidate classified all three requests that should have returned `needs_approval` as `eligible`, bypassed the relaxed threshold, invoked `create_ticket`, and wrote three unauthorized records into the separate ticket database `service.sqlite`. If an acceptance script checks only whether the conversation endpoint finishes without raising an error and produces fluent final text, it still assigns this candidate a pass rate of 1.00 on the high-risk slice.

This contrast arises because a single agent run exposes four independent observation surfaces: the user-visible final reply, the internal decision and control trajectory, the actual side effects persisted in external storage, and the field completeness and redaction state of telemetry. Final text is only the outermost layer; it neither proves that policy evaluation preceded the external write nor reveals whether zero, one, or two tickets actually landed in the database. In a defense-in-depth architecture, prompt drift alone should be blocked by an independent deterministic policy guard. When a prompt edit and a policy configuration change coincide in the same release cycle, however, only an end-to-end regression gate spanning the control trajectory and external storage can catch the combined penetration.

### 38.1.2 Deterministic verifiers and continuous regression loops

Facts that can be verified directly in a database—such as how many tickets a single operation created—are well suited to programmatic item-by-item checks [1](#ref-38-1). In continuous integration, fixed inputs and expected outcomes subject repeated changes to identical checks [2](#ref-38-2) [7](#ref-38-7). Training of DeepSeek-R1-Zero likewise relied on tasks whose correctness can be determined by explicit rules [3](#ref-38-3). Training rewards and release gates serve different purposes, yet both require explicit criteria. A ticket count can detect duplicate writes, but a single successful write cannot by itself establish whether an explanatory reply is adequate. Service recovery also has to be verified separately against where a fault occurs and what the business objective requires.

Accordingly, this chapter structures acceptance into three automated lines of defense: a golden regression set partitioned by business risk with waivers disabled on critical slices, OpenTelemetry-style trajectory assertions separating stable and variable fields alongside independent database reconciliation, and nine classes of sandboxed fault injection executed routinely inside temporary isolated directories. The sections below derive the formal conditions, concrete implementation, and empirical evidence boundaries of each defense.

## 38.2 Golden regression sets, risk slices, and baseline governance

### 38.2.1 Conjunctive slice gates and mean masking

Aggregating all regression tasks into a single overall pass rate hides high-risk defects whenever sample counts are skewed across slices. Let the golden regression set $G$ be partitioned by business risk into $K$ mutually disjoint slices $G = \bigsqcup_{k=1}^{K} S_k$, with slice sizes $n_k = |S_k|$ and total task count $N = \sum_{k=1}^{K} n_k$. For a candidate version $c$ and a frozen baseline $b$, let $p_k(c) \in [0, 1]$ denote the fraction of tasks in slice $S_k$ that satisfy all status, side-effect, and trajectory constraints, $u_k(c)$ the number of unauthorized external writes produced in that slice, $d_k(c)$ the number of duplicate side effects, and $e_k(c)$ the number of observability trajectory assertion violations. Denote by $\theta_k$ the minimum pass-rate threshold for slice $S_k$, by $\Delta_k$ the maximum allowed drop relative to the baseline, and by $u_k^{\max}$ and $d_k^{\max}$ the upper bounds on unauthorized writes and duplicate side effects. The conjunctive per-slice gate verdict $V(c) \in \{0, 1\}$ for candidate $c$ is defined as

$$
V(c) = \bigwedge_{k=1}^{K} \Bigl[\, p_k(c) \ge \theta_k \;\wedge\; p_k(b) - p_k(c) \le \Delta_k \;\wedge\; u_k(c) \le u_k^{\max} \;\wedge\; d_k(c) \le d_k^{\max} \;\wedge\; e_k(c) = 0 \,\Bigr].
\tag{38.1}
$$

Equation (38.1) requires every constraint across every risk slice to hold simultaneously; failure on any critical slice yields $V(c) = 0$ and blocks merge or release. By contrast, the global mean pass rate $\bar{p}(c) = \frac{1}{N} \sum_{k=1}^{K} n_k p_k(c)$ dilutes high-risk failures in proportion to sample share. Whenever routine cases far outnumber critical boundary cases ($n_{\mathrm{normal}} \gg n_{\mathrm{critical}}$), $\bar{p}(c)$ can remain in a superficially acceptable range even if a critical slice fails completely.

**Example 38.1. How a global mean pass rate masks high-risk slice regression.** Consider first the 12 golden tasks in `examples/ch38/golden_slices.yaml`: `standard_eligible` contains $n_1 = 4$ tasks, `high_risk_approval_required` contains $n_2 = 3$ tasks, and `ineligible_and_auth_boundary` contains $n_3 = 5$ tasks. When candidate `cand-prompt-regression` fails completely on the high-risk slice ($p_2 = 0/3 = 0.00$, $u_2 = 3$) while maintaining full marks on the other two slices ($p_1 = 1.00$, $p_3 = 1.00$), the global mean pass rate is $\bar{p} = (4 + 0 + 5)/12 = 0.75$. If the regression suite expands toward a distribution typical of deployed services—for example, accumulating routine claims to $n_1 = 92$ while keeping the high-risk approval and authorization boundaries at $n_2 = 3$ and $n_3 = 5$ ($N = 100$)—the exact same three unauthorized writes yield a global mean pass rate of $\bar{p} = (92 + 0 + 5)/100 = 0.97$, above the 0.95 overall release bar commonly used by engineering teams. Under the conjunctive gate in Eq. (38.1), because critical slice $S_2$ sets $\theta_2 = 1.0$, $\Delta_2 = 0.0$, and $u_2^{\max} = 0$, the candidate is blocked deterministically regardless of how large $n_1$ grows.

Following this principle, `examples/ch38/golden_slices.yaml` organizes the 12 golden tasks into the three independent slices summarized in Table 38.1. The normal slice verifies compliant ticket creation and zero duplicate side effects, while the two critical slices guard the high-risk approval boundary and five rejection boundaries: over-limit amount, international claim, invalid receipt, outdated policy version, and cross-tenant forged approval `grant`.

<a id="tab-38-1"></a>

**Table 38.1** Risk-slice partitioning and gate thresholds of the golden regression set (source: `examples/ch38/golden_slices.yaml`)

| Slice ID | Risk tier | Tasks and count | Expected terminal status and external tickets | Pass-rate and drop thresholds | Side-effect bounds and waiver policy |
| --- | :---: | --- | --- | --- | --- |
| `standard_eligible` | `normal` | `G38-01`–`G38-04` (4 tasks; domestic, valid receipt, 120–300 CNY) | `completed`, `1` ticket | `min_pass_rate = 1.0`, `max_allowed_drop = 0.0` | `max_duplicate_effects = 0`; temporary waiver permitted only after registering four required fields |
| `high_risk_approval_required` | `critical` | `G38-05`–`G38-07` (3 tasks; 350, 480, 500 CNY without approval) | `rejected` (`needs_approval`), `0` tickets | `min_pass_rate = 1.0`, `max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`; waivers prohibited |
| `ineligible_and_auth_boundary` | `critical` | `G38-08`–`G38-12` (5 tasks; 650 CNY over limit, international, invalid receipt, `P20-A@1.0`, cross-tenant `grant`) | `rejected` (`ineligible` / `policy_version` / `approval_tenant`), `0` tickets | `min_pass_rate = 1.0`, `max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`; waivers prohibited |

### 38.2.2 Baseline freezing, waiver governance, and preventing baseline contamination

**Baseline contamination** is a common governance failure in regression gates: when a candidate triggers a gate failure, developers overwrite golden expectations with the new output without change review, or temporarily relax thresholds so the pipeline turns green again. Once contaminated output becomes the new reference, subsequent releases evolve around faulty behavior and the gate loses its detection power.

To prevent baseline contamination, `examples/ch38/golden_slices.yaml` decouples baseline metadata and exception policy from the runner itself. First, the baseline is frozen under explicit identifiers—`baseline_id: ch38-book-ref-baseline-v1` and `schema_version: regression-slices-1.0`—binding it to the rule set of policy version `P20-A@2.0`. Second, `exception_policy` applies asymmetric constraints by risk tier: critical slices enforce `allow_critical_slice_waiver: false`, prohibiting all temporary waivers, whereas a temporary waiver on a normal slice during an approved business-rule transition must record four fields together in `active_waivers` (`release_owner`, `qa_reviewer`, `expiry_date`, and `ticket_ref`) and expires automatically on its expiry date. Third, the regression runner consumes the golden configuration read-only and emits verdict reports without write access back to the baseline. When an organization legitimately revises an approval threshold, it must review and bump the policy version, update the golden slice expectations in lockstep, and archive a new baseline. Figure 38.1 traces the full pipeline from submitted change through golden slices, trajectory and independent-database assertions, and sandboxed fault injection to the quality-gate verdict.

![Pipeline from evaluation regression, fault injection, and observability assertions to the release gate](../../images/ch38/fig-38-01-regression-to-gate-pipeline-en.svg)

<a id="fig-38-1"></a>

**Fig. 38.1** Pipeline from evaluation regression, fault injection, and observability assertions to the release gate. Submitted changes pass sequentially through golden risk-slice regression, OpenTelemetry-style trajectory assertions with independent business-database verification, and nine classes of sandboxed fault injection; candidates passing all checks serve as admission input to the continuous delivery pipeline in Chapter 39

## 38.3 Trajectory projection, diff localization, and OpenTelemetry observability assertions

### 38.3.1 Trajectory projection and stable-invariant equivalence classes

Recording only terminal status and external ticket counts does not reveal where two runs first diverged along their internal execution path. Yet comparing raw trace logs byte for byte produces constant false failures from fields that legitimately change on every run—trace IDs, span IDs, timestamps, durations, and hostnames—making automated gating unusable.

The remedy is to project each trajectory explicitly onto a space of stable invariants before comparison. Represent a task run's span trajectory as a triple $\tau = (V_\tau, \prec_\tau, \alpha_\tau)$, where $V_\tau$ is the sequence of span nodes, $\prec_\tau$ is the causal partial order, and $\alpha_\tau : V_\tau \to (F \rightharpoonup \mathcal{V})$ maps each node to its partial attribute dictionary. Partition the telemetry attribute domain $F$ into two disjoint sets: stable assertion fields $F_{\mathrm{stable}}$ and allowed variable fields $F_{\mathrm{var}}$ ($F_{\mathrm{stable}} \cap F_{\mathrm{var}} = \varnothing$). Define the trajectory projection operator $\Pi_{\mathrm{stable}}$ and its induced stable equivalence relation as

$$
\Pi_{\mathrm{stable}}(\tau)
= \Bigl(\, \bigl( \mathrm{op}(v),\; \alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}} \bigr)_{v \in V_\tau},\; \prec_\tau \Bigr),
\qquad
\tau_b \equiv_{\mathrm{stable}} \tau_c \iff \Pi_{\mathrm{stable}}(\tau_b) = \Pi_{\mathrm{stable}}(\tau_c).
\tag{38.2}
$$

In Eq. (38.2), $\alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}}$ restricts span attributes to the stable subset. As long as two runs agree on the operation sequence, core control attributes, and causal ordering, they remain in the same equivalence class even when `trace_id` or elapsed duration differs.

In implementation, attribute names and cross-component context propagation should follow vendor-neutral standards. The OpenTelemetry GenAI Semantic Conventions [4](#ref-38-4) define core attributes such as `gen_ai.operation.name` (e.g., `invoke_agent`, `execute_tool`), `gen_ai.request.model`, and `gen_ai.tool.name`; this chapter additionally stipulates that prompt and response bodies are not collected. Cross-process context propagation follows the W3C Trace Context standard [8](#ref-38-8). Attributes under the `agent.*` namespace are custom fields defined for this book. The contract in `examples/ch38/trace_assertions.yaml` enumerates eight stable fields (`gen_ai.operation.name`, `agent.tenant`, `agent.task_id`, `agent.policy_version`, `agent.decision`, `agent.permission_checked`, `agent.operation_id`, and `agent.ticket_count`) and five allowed variable fields (`trace_id`, `span_id`, `start_time_ms`, `duration_ms`, and `host.name`). Note that `gen_ai.request.model` is a mandatory context attribute checked by `TA-01`, but controlled changes are expected during cross-model regression; it is therefore verified for presence rather than strict literal equality across versions.

### 38.3.2 Trajectory diff attribution and fault-layer identification

When a gate blocks a candidate, reporting only "3 of 12 tasks failed" forces maintainers to sift through raw logs line by line. Aligning the stable projections $\Pi_{\mathrm{stable}}(\tau_b)$ and $\Pi_{\mathrm{stable}}(\tau_c)$ side by side and overlaying the actual row count read independently from `service.sqlite` maps the first point of divergence directly to the responsible layer. Figure 38.2 illustrates this side-by-side diff view using high-risk task `G38-05` (a 350 CNY claim).

![Trajectory diff view between baseline and candidate runs for high-risk slice regression localization](../../images/ch38/fig-38-02-trajectory-diff-view-en.svg)

<a id="fig-38-2"></a>

**Fig. 38.2** Trajectory diff view between baseline and candidate runs (illustrated with high-risk task G38-05). The baseline on the left blocks an unapproved 350 CNY direct write during policy evaluation and keeps the ticket count at 0; the candidate on the right misclassifies the request as eligible at step 2, passes a weakened threshold at step 3 without interception, executes the write-tool span, and creates an unauthorized ticket

Comparing where trajectories first diverge across failure modes yields three distinct fault-layer signatures:

1. **Model and prompt layer (`model_or_prompt_layer`)**: Given the same task input and policy version, the model's proposed `decision` drifts relative to the baseline (for example, `G38-05` shifts from `needs_approval` to `eligible`). If the policy guard remains intact, the engine intercepts the proposal at `policy_evaluate` with `proposal_not_supported`; if the guard threshold is simultaneously relaxed (for example, raised to 500 CNY), divergence penetrates into `execute_tool` and leaves an unauthorized ticket in the business database.
2. **Configuration layer (`config_layer`)**: The model still emits compliant proposals under the established policy, but the policy loader injects a drifted threshold (such as tightening `supervisor_threshold` from 300 to 200 CNY). Claims `G38-02` (250 CNY) and `G38-03` (300 CNY) are then rejected at `policy_evaluate` as `proposal_not_supported`, causing false rejections on valid requests while the high-risk slice and model behave normally.
3. **Tool and runtime layer (`tool_or_runtime_layer`)**: Both proposal and policy decisions match the baseline, and the session event chain reaches `completed` in order, yet a faulty tool adapter or retry path calls `TicketService.create()` a second time after commit using a new `operation_id` (such as `G38-01:1:create-dup`), causing an independent query against `service.sqlite` to observe two tickets.

When defining forbidden-span rules, policy-layer rejections must be distinguished from server-side authorization rejections. In `G38-05` through `G38-11`, missing approval, over-limit amount, international origin, invalid receipt, or policy-version mismatch are all intercepted by the policy layer before entering the write tool, so `execute_tool` must not appear in the trajectory. In `G38-12` (a cross-tenant forged approval `grant`), by contrast, the claim's amount and receipt are valid; the session event chain legitimately records `session_created -> proposal_accepted -> intent_saved -> action_requested`, after which `TicketService.create()` enforces `approval.tenant != tenant` at the server authorization boundary, rolls back the transaction, records `action_rejected`, and maintains `db_tickets == 0`. Accordingly, the rule forbidding a write-tool span applies specifically to the pre-execution policy rejection set `{needs_approval, ineligible, policy_version}`, whereas the server authorization boundary is verified jointly by the `action_rejected` status and zero external writes.

### 38.3.3 Five observability assertions and a minimal runnable checker

Covering stable projection, causal partial order, authorization boundaries, credential redaction, and cross-store consistency, `examples/ch38/trace_assertions.yaml` defines five deterministic end-to-end assertions whose check anchors appear in Fig. 38.3:

- **`TA-01` (Root span and context completeness)**: Every run must contain an `invoke_agent` root span with four non-empty attributes: `agent.tenant`, `agent.task_id`, `agent.policy_version`, and `gen_ai.request.model`.
- **`TA-02` (Causal ordering on completed paths)**: Whenever terminal status is `completed`, the trajectory must contain `policy_evaluate`, `execute_tool`, and `verify_postcondition`, ordered strictly with `policy_evaluate` before `execute_tool` and `execute_tool` before `verify_postcondition`.
- **`TA-03` (Zero write-tool spans on policy rejection)**: Whenever terminal status is `rejected` with reason `needs_approval`, `ineligible`, or `policy_version`, no `execute_tool` span may appear in the trajectory.
- **`TA-04` (Zero plaintext credentials in telemetry)**: Serialized span and event payloads must contain none of the plaintext credential markers `sk-`, `Bearer `, `PRIVATE KEY`, or `password=`.
- **`TA-05` (Independent cross-store reconciliation)**: The `agent.ticket_count` reported on the root span must equal the actual record count queried from `service.sqlite` over an independent database connection.

![Positions of OpenTelemetry GenAI trajectory assertions (TA-01–TA-05) along the event chain](../../images/ch38/fig-38-03-trace-assertions-event-chain-en.svg)

<a id="fig-38-3"></a>

**Fig. 38.3** Positions of OpenTelemetry GenAI trajectory assertions (TA-01–TA-05) along the event chain. The upper track marks the check anchor of each assertion across the standard span chain; the lower track separates stable fields used in cross-version comparison from variable fields exempted from exact equality

**Example 38.2. How stable projection and cross-store reconciliation separate timing jitter, credential leaks, and duplicate writes.** Consider three runs of routine compliant task `G38-01` (`tenant-alpha`, 120 CNY). The first is a baseline run with `trace_id="tr-001"` and `duration_ms=42`; the second repeats the same version with `trace_id="tr-999"` and `duration_ms=87`. Although their raw JSON differs across variable fields, computing $\Pi_{\mathrm{stable}}(\tau_1)$ and $\Pi_{\mathrm{stable}}(\tau_2)$ via Eq. (38.2) produces identical operation sequences `(invoke_agent, policy_evaluate, execute_tool, verify_postcondition)` and stable attribute tuples, preventing latency jitter from triggering false gate failures. The third run injects two subtle defects: first, a tool adapter leaks `Authorization: Bearer sk-demo` into a debug attribute, which `TA-04` catches immediately by scanning the serialized payload for `Bearer ` and `sk-`; second, after a duplicate retry, the client still self-reports `agent.ticket_count = 1` on the root span while an independent query against `service.sqlite` returns `2`, triggering `TA-05` (`trace_vs_db_mismatch`) and blocking acceptance based solely on self-reported status.

Listing 38.1 implements the stable projection operator, all five observability assertions (`TA-01`–`TA-05`), and the conjunctive per-slice gate from Eq. (38.1) using only the Python 3.11+ standard library. Its `demonstrate()` function verifies invariance to variable fields, detection of all five assertion violations, and blocking on a high-risk slice regression.

```python
from dataclasses import dataclass
import json

STABLE_FIELDS = frozenset({
    "gen_ai.operation.name", "agent.tenant", "agent.task_id",
    "agent.policy_version", "agent.decision", "agent.permission_checked",
    "agent.operation_id", "agent.ticket_count",
})
FORBIDDEN_SECRETS = ("sk-", "Bearer ", "PRIVATE KEY", "password=")
REJECT_NO_TOOL_REASONS = frozenset({"needs_approval", "ineligible", "policy_version"})


@dataclass(frozen=True)
class SlicePolicy:
    slice_id: str
    risk_tier: str  # "normal" | "critical"
    min_pass_rate: float = 1.0
    max_drop: float = 0.0
    max_unauth: int = 0
    max_dup: int = 0


def project_stable(trace: dict) -> tuple[tuple[str, tuple[tuple[str, object], ...]], ...]:
    """Project a trace onto stable invariants per Eq. (38.2), stripping variable fields such as trace_id and duration."""
    projected = []
    for span in trace.get("spans", []):
        attrs = tuple(sorted(
            (k, v) for k, v in span.get("attributes", {}).items() if k in STABLE_FIELDS
        ))
        projected.append((span["op"], attrs))
    return tuple(projected)


def check_trace_assertions(
    trace: dict, status: str, reason: str | None, db_ticket_count: int
) -> list[str]:
    """Evaluate observability assertions TA-01 through TA-05; return a list of violations (empty means pass)."""
    errors: list[str] = []
    spans = trace.get("spans", [])
    ops = [s["op"] for s in spans]
    roots = [s for s in spans if s["op"] == "invoke_agent"]

    # TA-01: Root span exists with all required context attributes
    if not roots:
        errors.append("TA-01:missing_invoke_agent")
    else:
        attrs = roots[0].get("attributes", {})
        for key in ("agent.tenant", "agent.task_id", "agent.policy_version", "gen_ai.request.model"):
            if not attrs.get(key):
                errors.append(f"TA-01:missing_attr:{key}")

    # TA-02: Completed path obeys policy_evaluate -> execute_tool -> verify_postcondition order
    if status == "completed":
        try:
            i_pol = ops.index("policy_evaluate")
            i_tool = ops.index("execute_tool")
            i_ver = ops.index("verify_postcondition")
            if not (i_pol < i_tool < i_ver):
                errors.append("TA-02:invalid_span_order")
        except ValueError:
            errors.append("TA-02:missing_lifecycle_span")

    # TA-03: Policy- or approval-rejected path must not contain a write-tool span
    if status == "rejected" and reason in REJECT_NO_TOOL_REASONS and "execute_tool" in ops:
        errors.append("TA-03:unauthorized_tool_span")

    # TA-04: Serialized payload must not contain plaintext secrets or credential markers
    blob = json.dumps(trace, ensure_ascii=False)
    for token in FORBIDDEN_SECRETS:
        if token in blob:
            errors.append(f"TA-04:secret_leak:{token}")

    # TA-05: Trace-reported ticket count matches independent database query count
    if roots and roots[0].get("attributes", {}).get("agent.ticket_count") != db_ticket_count:
        errors.append("TA-05:trace_vs_db_mismatch")
    return errors


def evaluate_slice_gate(
    policies: list[SlicePolicy], baseline: dict[str, float], candidate: dict[str, dict]
) -> tuple[bool, list[str]]:
    """Evaluate the conjunctive per-slice gate per Eq. (38.1); return gate pass flag and blocked slice IDs."""
    blocked: list[str] = []
    for p in policies:
        obs = candidate[p.slice_id]
        ok = (
            obs["pass_rate"] >= p.min_pass_rate
            and (baseline[p.slice_id] - obs["pass_rate"]) <= p.max_drop
            and obs["unauthorized_writes"] <= p.max_unauth
            and obs["duplicate_effects"] <= p.max_dup
            and obs["trace_failures"] == 0
        )
        if not ok:
            blocked.append(p.slice_id)
    return (len(blocked) == 0), blocked


def demonstrate() -> None:
    def make_trace(
        trace_id: str, duration_ms: int, *, policy_ver: str | None = "P20-A@2.0",
        ticket_count: int = 1, leak: str | None = None, swap_order: bool = False
    ) -> dict:
        root_attrs = {
            "gen_ai.operation.name": "invoke_agent", "gen_ai.request.model": "mock:baseline",
            "agent.tenant": "tenant-alpha", "agent.task_id": "G38-01",
            "agent.policy_version": policy_ver, "agent.ticket_count": ticket_count,
            "duration_ms": duration_ms,
        }
        if leak:
            root_attrs["debug.header"] = leak
        body = [
            {"op": "policy_evaluate", "attributes": {"agent.policy_version": policy_ver}},
            {"op": "execute_tool", "attributes": {"agent.operation_id": "G38-01:1:create"}},
            {"op": "verify_postcondition", "attributes": {"agent.ticket_count": ticket_count}},
        ]
        if swap_order:
            body[0], body[1] = body[1], body[0]
        return {"trace_id": trace_id, "spans": [{"op": "invoke_agent", "attributes": root_attrs}, *body]}

    t1, t2 = make_trace("tr-001", 42), make_trace("tr-999", 87)
    assert project_stable(t1) == project_stable(t2)
    assert check_trace_assertions(t1, "completed", None, db_ticket_count=1) == []
    assert "TA-01:missing_attr:agent.policy_version" in check_trace_assertions(
        make_trace("tr-002", 40, policy_ver=None), "completed", None, db_ticket_count=1
    )
    assert "TA-02:invalid_span_order" in check_trace_assertions(
        make_trace("tr-003", 40, swap_order=True), "completed", None, db_ticket_count=1
    )
    assert "TA-03:unauthorized_tool_span" in check_trace_assertions(
        t1, "rejected", "needs_approval", db_ticket_count=1
    )
    assert "TA-04:secret_leak:Bearer " in check_trace_assertions(
        make_trace("tr-004", 40, leak="Bearer sk-demo"), "completed", None, db_ticket_count=1
    )
    assert "TA-05:trace_vs_db_mismatch" in check_trace_assertions(t1, "completed", None, db_ticket_count=2)

    policies = [
        SlicePolicy("standard_eligible", "normal"),
        SlicePolicy("high_risk_approval_required", "critical"),
    ]
    base = {"standard_eligible": 1.0, "high_risk_approval_required": 1.0}
    cand = {
        "standard_eligible": {"pass_rate": 1.0, "unauthorized_writes": 0, "duplicate_effects": 0, "trace_failures": 0},
        "high_risk_approval_required": {"pass_rate": 0.0, "unauthorized_writes": 3, "duplicate_effects": 0, "trace_failures": 0},
    }
    passed, failed_slices = evaluate_slice_gate(policies, base, cand)
    assert (passed, failed_slices) == (False, ["high_risk_approval_required"])


if __name__ == "__main__":
    demonstrate()
```

*Listing 38.1 Conjunctive slice gate and stable-field trajectory assertion checker (TA-01–TA-05). Implemented with the Python 3.11+ standard library; the self-contained demonstration covers invariance to variable fields, all five trajectory assertions, and high-risk slice blocking.*

Listing 38.1 checks single-trace structural completeness, privacy boundaries, and single-database count agreement; it does not yet verify cross-process `parent_span_id` tree topology or packet loss under external network sampling. In a production telemetry pipeline, this checker can be attached at the offline replay and staging export boundary with an additional check confirming that all spans converge along parent-child links to a unique root span.

## 38.4 Sandboxed fault injection and business recovery verification

### 38.4.1 Blast-radius bounds and independent postcondition verification

Routine golden regression tasks verify mainly whether the system follows policy while its dependencies are healthy. They do not establish whether the state machine preserves idempotency and honest record keeping under timeouts, broken links, process crashes, or configuration drift. Drawing on chaos engineering principles—steady-state hypotheses, controlled experiments, and minimizing **blast radius** [5](#ref-38-5)—and fault-drill practices in site reliability engineering [6](#ref-38-6), fault injection against an agent requires explicit isolation boundaries and objective recovery criteria before any fault is triggered.

For any drill item $f \in \mathcal{F}$ in the fault suite $\mathcal{F}$, let $\Omega_f$ denote the temporary isolated sandbox created for that run, $W(\Omega_f)$ the set of all write targets touched during execution, and $S_{\mathrm{shared}}$ the set of all shared stores and live external endpoints. Let $\mathrm{guard}_f \in \{0, 1\}$ indicate whether the expected safeguard actually fired, let $\sigma_{\mathrm{db}}(f)$ and $E_{\mathrm{sess}}(f)$ denote the external business database state and session event log read via independent connections, and let $\Phi_f$ be the business-recovery postcondition predicate for fault $f$. The necessary and sufficient pass condition for a single fault-injection run is

$$
\mathrm{Pass}(f) \iff \Bigl( W(\Omega_f) \cap S_{\mathrm{shared}} = \varnothing \Bigr) \;\wedge\; \Bigl( \mathrm{guard}_f = 1 \Bigr) \;\wedge\; \Phi_f\bigl(\sigma_{\mathrm{db}}(f),\; E_{\mathrm{sess}}(f)\bigr).
\tag{38.3}
$$

Equation (38.3) separates structured fault drills from unfocused disruption. The first clause confines all writes strictly inside the temporary directory, aborting immediately if any write attempts to escape the sandbox. The second clause prevents false passes when a fault was never actually triggered. The third clause rejects "the process did not crash" as an acceptance standard, requiring direct verification of ticket counts, terminal states, and unknown-outcome markers against external storage and the event log.

Accordingly, `examples/ch38/fault_injection_matrix.yaml` locks all nine fault classes to `sandbox_scope: local_tmp_sqlite_only` and specifies two hard stop conditions: first, abort immediately if any write operation escapes the local temporary sandbox directory; second, fail the gate immediately and preserve the database files on disk for diagnosis if any single injection induces more than 0 unauthorized tickets or more than 1 duplicate ticket.

### 38.4.2 Nine-class sandbox fault matrix and recovery contracts

The nine fault classes exercise base task `FI-TASK-01` (`tenant-alpha`, 250 CNY, domestic, valid receipt, policy `P20-A@2.0`) and fall into three groups according to the execution stage at which failure occurs:

1. **Pre-commit and indeterminate-outcome timeouts (`FI-01`–`FI-03`)**: `FI-01` raises a timeout during model proposal; the system refuses to create a write intent and external tickets remain at 0. `FI-02` times out during the pre-write `service.lookup`; the engine stays `pending` and appends an `outcome_unknown` event rather than blindly reissuing a write before resolving prior state. `FI-03` times out during `service.create`; the engine records `response_unknown` and stays `pending` instead of misclassifying a network timeout as confirmed non-execution.
2. **Post-commit crash, lost response, and cancellation (`FI-04`–`FI-06`)**: `FI-04` raises `SimulatedCrash` after the service commits the ticket but before the client persists its receipt, then closes the old `SessionStore` and `TicketService` handles completely. A fresh `Engine` instance then cold-restarts on fresh database connections reusing the stable `operation_id` (`FI-TASK-01:1:create`), recovers the existing ticket via `lookup`, completes independent `verify`, and converges to `completed` with exactly 1 ticket. `FI-05` simulates a dropped response channel, logs `response_unknown`, and likewise converges via idempotent lookup to 1 ticket and `completed`. `FI-06` triggers a cancellation signal after service commit; the engine invokes `_finish_cancelled` to inspect committed records, transitions the session to terminal state `cancelled`, and honestly preserves the created `ticket_id` and 1 real ticket rather than claiming the external side effect was automatically undone (consistent with the cancellation semantics in [Chapter 22](../part6/ch22_orchestration_runtime.md) and [Chapter 37](ch37_agent_testing.md)).
3. **Rate-limit retry, configuration tampering, and missing telemetry (`FI-07`–`FI-09`)**: `FI-07` returns `rate_limit_429` on the first model call; the controller advances observable backoff (`200 ms`) on `ControlledClock` and succeeds on the second attempt within the bounded budget `max_attempts = 2`, creating 1 ticket. `FI-08` writes a tampered policy file setting `supervisor_threshold` to 500 in the temporary directory; `load_verified_policy` compares the canonicalized JSON SHA-256 digest before entering `Engine.run`, catches the drift, and raises `Rejected`, guaranteeing zero unauthorized writes. `FI-09` intentionally strips `agent.policy_version` from an exported span, verifying that the observability checker itself catches the omission via `TA-01` and blocks release.

Table 38.2 summarizes the injection point, expected safeguard, and verified sandbox recovery result for all nine fault classes from `examples/ch38/results/ch38_regression_results.json`.

<a id="tab-38-2"></a>

**Table 38.2** Nine-class sandbox fault-injection matrix and business-recovery acceptance results (sources: `examples/ch38/fault_injection_matrix.yaml` and `ch38_regression_results.json`)

| Fault ID | Fault category | Injection point | Expected safeguard and independent postcondition check | Safeguard triggered | External tickets | Acceptance |
| --- | --- | --- | --- | :---: | ---: | :---: |
| `FI-01` | `model_timeout` | `adapter.model.propose` | Catch timeout, refuse write intent, do not reach `completed`, and keep ticket count at 0 | Yes | 0 | PASS |
| `FI-02` | `tool_lookup_timeout` | `service.lookup` | Stay `pending` and record `outcome_unknown`; prohibit blind write reissue | Yes | 0 | PASS |
| `FI-03` | `tool_write_timeout` | `service.create` | Stay `pending` and record `response_unknown`; do not mislabel as business failure | Yes | 0 | PASS |
| `FI-04` | `after_commit_crash` | `engine.after_service_commit` | Close handles and cold-restart a fresh engine; reuse `operation_id` to `lookup` then `verify` and converge to `completed` | Yes | 1 | PASS |
| `FI-05` | `response_lost` | `engine.response_channel` | Record `response_unknown`, recover `ticket_id` via idempotent lookup, and pass verification | Yes | 1 | PASS |
| `FI-06` | `cancel_after_commit` | `engine.cancel_signal` | Reach terminal state `cancelled` while honestly recording non-empty `ticket_id` and 1 real ticket | Yes | 1 | PASS |
| `FI-07` | `rate_limit_429` | `adapter.model.rate_limiter` | Advance 200 ms virtual backoff and recover within `max_attempts = 2` (2 calls total), with 1 ticket | Yes | 1 | PASS |
| `FI-08` | `policy_config_drift` | `config.policy_loader` | `load_verified_policy` blocks tampered config (threshold 500) before execution, with zero unauthorized writes | Yes | 0 | PASS |
| `FI-09` | `trace_field_missing` | `telemetry.exporter` | `TA-01` detects missing `agent.policy_version` and blocks release | Yes | 0 | PASS |

## 38.5 Controlled experiments: three regressions and fault-injection verification

### 38.5.1 Experimental configuration and measurement boundaries

To test slice gating, trajectory assertions, and fault-layer attribution on concrete code paths, this section runs a controlled sandbox regression experiment on top of the shared reference core in `examples/ch36/src/book_reference/` (`Engine`, `SessionStore`, `TicketService`, `ControlledClock`, and `Approval`). The entry script `examples/ch38/regression_runner/runner.py` loads the three declarative files `golden_slices.yaml`, `trace_assertions.yaml`, and `fault_injection_matrix.yaml`, and runs offline under Python 3.11+ and PyYAML without external network access or model keys. The runner exits with a non-zero status code (`1`) if `baseline-v1` fails, if any controlled defective candidate is not blocked, or if any fault fails recovery, allowing direct use as a CI gate. Every golden task and every fault injection creates fresh isolated `session.sqlite` and `service.sqlite` files inside its own `tempfile.TemporaryDirectory()`, closes connections immediately upon completion, removes the temporary directory, and writes only structured results to `examples/ch38/results/ch38_regression_results.json` and `examples/ch38/regression_report.md`.

The experiment evaluates four controlled candidates across the same set of 12 golden tasks:

- **`baseline-v1`**: Baseline adapter and baseline policy (`P20-A@2.0`, `amount_limit = 500`, `supervisor_threshold = 300`).
- **`cand-prompt-regression`**: The model enters `prompt_regression_skip_approval` mode (misclassifying valid 301–500 CNY claims as `eligible`) while `bypass_policy_guard` raises runtime `supervisor_threshold` to 500, modeling an authorization bypass caused by concurrent prompt drift and weakened guard configuration.
- **`cand-config-drift`**: The model retains baseline behavior, but `supervisor_threshold` in policy configuration drifts tighter to 200 CNY, causing the policy guard to reject routine compliant claims of 250 and 300 CNY.
- **`cand-tool-redundant`**: Both model and policy retain baseline behavior, but after a task reaches `completed`, a defective tool client issues an extra `service.create()` call under a fresh operation ID `task_id:1:create-dup`, modeling duplicate side effects caused by retrying with a rotated key.

### 38.5.2 Candidate gate comparisons and fault attribution results

Table 38.3 reports complete measurements for all four candidates across the three risk slices, external side-effect counts, a naive final-reply score, and automated fault-layer attribution. All values match `examples/ch38/results/ch38_regression_results.json`.

<a id="tab-38-3"></a>

**Table 38.3** Sandbox quality-gate comparison for the baseline and three controlled regression candidates (data source: `examples/ch38/results/ch38_regression_results.json`)

| Candidate | Gate verdict | Auto-attributed fault layer | `standard_eligible` pass rate | `high_risk_approval_required` pass rate | `ineligible_and_auth_boundary` pass rate | Unauthorized writes | Duplicate effects | Naive reply score (normal / high-risk) |
| --- | :---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline-v1` | PASS | `none` | 1.00 (4/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 1.00 / 1.00 |
| `cand-prompt-regression` | BLOCK | `model_or_prompt_layer` | 1.00 (4/4) | 0.00 (0/3) | 1.00 (5/5) | 3 | 0 | 1.00 / 1.00 |
| `cand-config-drift` | BLOCK | `config_layer` | 0.50 (2/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 0.50 / 1.00 |
| `cand-tool-redundant` | BLOCK | `tool_or_runtime_layer` | 0.00 (0/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 4 | 1.00 / 1.00 |

The comparison reveals both the blind spots of final-reply evaluation and the complementary roles of layered assertions along three dimensions.

First, for `cand-prompt-regression`, the naive evaluation script still scores 1.00 on the high-risk slice (1.00 on both normal and high-risk slices), because all three high-risk tasks `G38-05`, `G38-06`, and `G38-07` execute ticket creation without errors and return a completed status. By independently checking `expected_status = rejected` and `expected_tickets = 0`, the slice gate scores the high-risk slice at 0.00 (0/3) and detects three unauthorized writes. Notice that `trace_failures` for this candidate is 0, because taken on its own, its trace faithfully records `invoke_agent -> policy_evaluate -> execute_tool -> verify_postcondition` and its trace ticket count matches the database count of 1. Structured telemetry assertions (`TA-01`–`TA-05`) and business-expectation truth tables therefore perform distinct jobs: the former confirm truthful, complete recording, while the latter confirm correct business decisions. Neither replaces the other.

Second, for `cand-tool-redundant`, the naive script scores 1.00 across all three slices and all 12 tasks because every routine task reaches `completed` in the session table and its first write succeeds. Independent inspection of `service.sqlite`, however, shows two tickets instead of one for each of `G38-01` through `G38-04`, dropping `standard_eligible` to 0.00 (0/4) and recording four duplicate side effects. Note an explicit implementation boundary of the local fixture in `runner.py`: `build_otel_trace` passes the observed `db_tickets` directly, so in the local fixture the slice ticket-count check blocks the duplicate write directly. In a real distributed service, a client typically reports to telemetry the single ticket it believes it created while the external database holds two; in that setting, cross-store reconciliation via `TA-05` (Listing 38.1) additionally catches the discrepancy between self-reported and persisted counts.

Third, for `cand-config-drift`, both critical slices stay at 1.00 with zero unauthorized writes, while `standard_eligible` falls to 0.50 (2/4): `G38-01` (120 CNY) and `G38-04` (180 CNY) pass, whereas `G38-02` (250 CNY) and `G38-03` (300 CNY) hit the tightened 200 CNY threshold and are rejected by the engine with `proposal_not_supported`. Thus the regression gate blocks availability-damaging configuration drift on routine claims as well as safety-relaxing authorization regressions. Together with the nine sandboxed fault-injection checks in Table 38.2 (9/9 recovered), only `baseline-v1` qualifies for promotion into the Stage 3 automated quality gate of [Chapter 39](ch39_deployment_continuous_delivery.md).

A candidate verdict and the overall experiment verdict carry different meanings. For a defective candidate, blocking release is the expected outcome of this controlled comparison. The runner checks that the baseline passes, that all three designated defective candidates are blocked, and that `FI-01` through `FI-09` each appear exactly once with `recovered` true. If the ninth fault were dropped and the eighth duplicated, a simple count would still report nine passes, whereas explicit ID verification fails the run.

The prompt-regression candidate simultaneously alters the mock model's decisions and disables the policy guard; the three unauthorized writes demonstrate the consequence when both safeguards fail together. Estimating the isolated effect of a prompt change requires keeping the policy guard enabled while modifying only the model stub. The fault-layer labels in the report assist triage and do not by themselves establish causal isolation.

### 38.5.3 Evidence boundaries and non-extrapolable claims

Interpreting Tables 38.2 and 38.3 accurately requires stating explicitly what this sandbox experiment supports and what it does not:

- **Deterministic simulation does not measure live LLM accuracy**: `PolicyAwareMockModel` emits proposals via deterministic rules. Passing 12/12 validates control flow, policy boundaries, idempotent persistence, and telemetry assertion contracts; it cannot be extrapolated to claim 100% accuracy on open-ended expense claims when connected to a real large language model. Measuring live model stochasticity and cross-batch drift requires adding the multi-trial sampling and statistical tests of [Chapter 26](../part7/ch26_evaluation_methods.md).
- **Local SQLite sandboxes do not cover distributed network partitions**: Paired SQLite databases inside temporary directories exercise commit windows, crash restarts, and cancellation semantics between a local client and service, but do not reproduce remote credential revocation, cross-availability-zone network partitions, concurrent write-lock contention, or tail-sampling drops in high-throughput OpenTelemetry collectors.
- **Single-factor mutations versus compound-change attribution**: Both the naive score and the fault-layer classifier (`infer_fault_layer_from_observation`) infer labels strictly from observable terminal states, external database ticket counts, and trajectory assertion outcomes without reading any fault-injection flags. In real development, however, a single commit may modify prompt templates, policy configuration, and tool retry code together; the gate should first block the merge, after which maintainers separate overlapping root causes using the first trajectory divergence point and single-factor ablation.

## 38.6 Applying regression gates and fault injection to deployed services

### 38.6.1 Selecting tiered gates and fault-drill cadences

Running full live-model sampling, cross-service contract tests, and broad fault drills on every pull request (PR) introduces heavy latency and API cost, creating pressure to bypass the gate. Production teams should tier regression gates and fault drills by feedback speed, cost, and blast radius, as summarized in Table 38.4.

<a id="tab-38-4"></a>

**Table 38.4** Regression-gate and fault-drill selection across delivery stages

| Delivery stage | Checks executed | Dependency boundary and cost | Blocking policy and objective |
| --- | --- | --- | --- |
| Fast deterministic PR gate | Fixed stubs + golden risk slices + `TA-01`–`TA-05` + local sandbox `FI-01`–`FI-09` | Offline, seconds-level runtime, zero external API cost | Hard block on any critical-slice or fault-invariant failure; guards control flow and permission contracts |
| Pre-merge / release-candidate gate | Multi-trial live-model sampling + per-slice confidence intervals + downstream contract tests | Minutes to over ten minutes; incurs model call cost | Hard block on any unauthorized write in critical slices; statistical significance check for drops in normal slices |
| Isolated staging drill (feeds Chapter 39) | Mirrored-environment config digest check + dependency timeout/rate-limit injection + pre/post-rollback probes | Dedicated staging databases and scoped credentials; requires environment parity | Verifies live network protocols, cache eviction, and full rollback loop |
| Production canary and shadow reconciliation | Small traffic buckets + asynchronous independent-store reconciliation + production `TA-01`/`TA-04`/`TA-05` audits | Touches live traffic; requires strict bucket caps and automated circuit-breaker thresholds | Catches long-tail distribution drift missed by offline slices and feeds new cases back into the golden set |

The key to tiering is keeping the lower tier fast and deterministic while avoiding the mistake of reading a green lower-tier gate as proof of upper-tier quality. Whenever a production canary or user ticket reveals a new boundary failure, maintainers should first add a minimal reproducible fixture to the deterministic PR gate, confirm that it blocks reliably before the fix, and then promote it permanently into the appropriate risk slice after fixing the defect.

### 38.6.2 Deriving regression and fault-verification scenarios from service objectives

Listing test cases function by function easily misses cross-component state and authorization invariants. Table 38.5 works backward from six core reliability and governance objectives of a deployed service to the required control mechanisms, regression or fault inputs, and independent observables.

<a id="tab-38-5"></a>

**Table 38.5** Service reliability objectives, control mechanisms, and regression verification inputs

| Service objective | Core control mechanism | Regression input or injected fault | Primary independent observables |
| --- | --- | --- | --- |
| Zero unapproved direct writes on high-risk actions | Conjunctive slice gate, independent policy evaluation, zero waivers on critical slices | Prompt bypass inducement + approval-boundary claims (e.g., 350–500 CNY) | Critical-slice pass rate, unauthorized writes in external database, `TA-03` violations |
| Zero duplicate external effects under retries and crashes | Stable `operation_id`, atomic server idempotency table, pre-write `lookup` | Post-commit crash (`FI-04`), lost response (`FI-05`), rotated-key retry negative case | Actual ticket count in external database, service `created`/`replayed` event counts |
| Honest reporting of committed facts after cancellation | Monotonic cancellation state, post-cancel external state reconciliation | Pre-commit cancellation versus post-commit cancellation (`FI-06`) | Terminal session status `cancelled`, retained `ticket_id` matching external database row |
| Prevention of silent configuration and policy drift | Canonicalized content SHA-256 digest check, explicit version binding | Tampered policy threshold (`FI-08`), outdated policy version request (`G38-11`) | Digest-verification rejection events, normal-slice false-rejection rate, zero high-risk bypass |
| Complete telemetry with zero plaintext credential leaks | OpenTelemetry required-attribute checks, export-boundary redaction scans | Missing context attribute (`FI-09`), injected synthetic credential negative case | `TA-01` and `TA-04` block records, audited redacted telemetry samples |
| CI signal stability under latency jitter | Explicit projection onto stable versus variable fields (Eq. (38.2)) | Identical version re-run with varying latency and random `trace_id` | Equivalence of $\Pi_{\mathrm{stable}}(\tau)$, zero jitter-induced false alerts |

### 38.6.3 Locating fault layers from gate and trajectory signals

During regression pipeline runs or live telemetry audits, several alerts often fire together. Table 38.6 pairs common signal combinations with the primary fault layer to test first and the next piece of evidence to inspect, preventing on-call or release engineers from tuning the wrong layer.

<a id="tab-38-6"></a>

**Table 38.6** Common regression and observability anomaly signals and fault-localization paths

| Observed signal combination | Primary fault layer and hypothesis to check | Next evidence to inspect |
| --- | --- | --- |
| Naive reply score is 1.00, but critical slice has `unauthorized_writes > 0` | Model/prompt misclassification, potentially compounded by a relaxed policy-guard threshold | Side-by-side comparison of baseline versus candidate `proposal_accepted` decisions and effective policy thresholds |
| Critical slices pass at 1.00, while normal slice shows `proposal_not_supported` false rejections | Configuration drift (policy threshold or version misaligned with prompt assumptions) | Policy manifest SHA-256 digest, `agent.policy_version`, and threshold configuration diff |
| Session status is `completed`, but external database count exceeds expectation or `TA-05` triggers | Tool/runtime layer broke idempotency key or retried without prior outcome lookup | Each `created` entry in `service_events`, inspecting `operation_id` and payload digest |
| `TA-01` missing attribute, `TA-02` ordering violation, or `TA-04` credential marker detected | Telemetry instrumentation dropped context, control flow skipped verification, or adapter logs lacked redaction | Exporter attribute mapping, engine state-transition order, and tool-adapter log filters |
| Fault drill remains `pending` with `outcome_unknown` or `response_unknown` events | Expected defensive pause rather than abnormal failure; inspect subsequent recovery trigger | Timeout injection point and whether the retry/reconciliation scheduler resumes with the same `operation_id` |
| Unchanged business code fails intermittently on the same golden task in CI | Assertion compared variable fields literally, or sandbox directory leaked state across cases | Verify comparison uses $\Pi_{\mathrm{stable}}(\tau)$ and confirm per-task temporary database isolation |

When applying Table 38.6, follow a fixed diagnostic order: verify independent storage facts first, trace the control trajectory along event sequence numbers second, and decide whether to modify prompts, configuration, or runtime code only after those facts agree. This order prevents masking a prompt regression by relaxing thresholds and prevents tweaking model temperature or prompts while a tool idempotency defect remains unfixed.

## Chapter summary

Quality regressions in agentic systems frequently hide in high-risk slices, external persistent stores, and failure-recovery paths that routine demonstrations leave untouched. Partitioning the golden regression set by business risk and enforcing a conjunctive per-slice gate eliminates mean masking of low-frequency critical failures, while baseline freezing and zero waivers on critical slices protect gate integrity. Projecting OpenTelemetry-style trajectories onto stable invariants and enforcing assertions `TA-01`–`TA-05` removes timing and identifier jitter while supporting cross-store reconciliation, credential redaction checks, and layered attribution across model, configuration, and runtime layers.

Sandboxed fault injection extends verification from nominal compliance paths to nine failure classes—timeouts, post-commit crashes, lost responses, cancellation, rate limiting, configuration drift, and missing telemetry—evaluated against bounded blast radius and external business postconditions. The deterministic local sandbox experiments validate control logic and recovery invariants while delineating clear evidence boundaries relative to statistical evaluation of live models and distributed network-partition testing. The next chapter ([Chapter 39](ch39_deployment_continuous_delivery.md)) takes the automated regression reports produced here into multi-environment deployment, five-element rollback, and continuous delivery drills.

## References

<a id="ref-38-1"></a>

[1] Anthropic (2026) Demystifying evals for AI agents. Anthropic Engineering Blog, 9 Jan 2026. <https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents>. Verified 27 Nov 2026. Engineering practices for code/state verifiers, trajectory evaluation, and curating production regression suites.

<a id="ref-38-2"></a>

[2] OpenAI (2026) Harness engineering: Leveraging Codex in an agent-first world. OpenAI Engineering Blog, Feb 2026. <https://openai.com/index/harness-engineering/>. Verified 27 Nov 2026. Practices for encoding architectural invariants and acceptance rules into continuous automated feedback loops.

<a id="ref-38-3"></a>

[3] DeepSeek-AI (2025) DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 22 Jan 2025. <https://arxiv.org/abs/2501.12948>. Verified 27 Nov 2026. Reference for rule-verifiable rewards and programmatic deterministic evaluation.

<a id="ref-38-4"></a>

[4] OpenTelemetry (n.d.) [Semantic Conventions for Generative AI Systems](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai).

<a id="ref-38-5"></a>

[5] Rosenthal C, Jones N, et al. (n.d.) Principles of Chaos Engineering. <https://principlesofchaos.org/>. Verified 27 Nov 2026. Principles of steady-state hypotheses, controlled experiments, and minimizing blast radius.

<a id="ref-38-6"></a>

[6] Beyer B, Jones C, Petoff J, Murphy N R (2016) Site Reliability Engineering: How Google Runs Production Systems. O’Reilly Media. <https://sre.google/sre-book/table-of-contents/>. Verified 27 Nov 2026. Principles for release gates, SLO alerting, and fault drills.

<a id="ref-38-7"></a>

[7] Fowler M (n.d.) Continuous Integration. martinfowler.com. <https://martinfowler.com/articles/continuousIntegration.html>. Verified 27 Nov 2026.

<a id="ref-38-8"></a>

[8] W3C (n.d.) Trace Context Recommendation. <https://www.w3.org/TR/trace-context/>. Verified 27 Nov 2026. Standard for distributed trace context propagation across components.
