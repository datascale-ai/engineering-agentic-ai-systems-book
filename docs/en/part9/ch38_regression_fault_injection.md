# Chapter 38: Evaluation Regression, Fault Injection, and Observability Testing

## Abstract

Regression tests examine whether changes violate existing properties. Fault injection examines propagation and recovery under controlled disturbances. Risk slices, trajectory projections, and independent business checks form a repeatable acceptance procedure. Four version configurations, five trajectory assertions, and nine sandbox faults distinguish regressions, missing observations, and expected recovery.

## Keywords

Evaluation regression · Risk slicing · OpenTelemetry GenAI · Observability assertions · Fault injection · Quality gates

## 38.1 Regression decisions and fault propagation

### 38.1.1 Baseline comparisons, absolute constraints, and diagnostic evidence

Regression is relative to a reference version, task population, and comparison direction. A candidate reproducing a violation already present in the baseline has zero difference. Absolute constraints can detect that shared defect. Conversely, two versions may meet a minimum requirement while the candidate substantially lowers completion for one class of tasks. Relative and absolute checks preserve these distinct signals.

For $n$ paired tasks, let $b$ count transitions from pass to fail and $g$ transitions from fail to pass; under equal weights and complete observation, the pass-rate change is $(g-b)/n$. Suppose in 20 paired tasks both versions pass 15 and fail 1, while the candidate flips 2 low-risk formatting tasks from fail to pass and 2 approval-gated tasks from pass to fail, leaving both versions at $(15 + 2)/20 = 85\%$ with net change $(2 - 2)/20 = 0$.

Aggregate scores hide four changed outcomes and two approval bypasses. Pairing isolates the improved and regressed sets by risk tier; routine gains cannot discharge obligations on approval-gated actions, and regressions involving funds, permissions, or external writes require a hard veto.

Shared defects highlight the same division between relative and absolute checks. In a separate comparison with no newly failing tasks ($b = 0$), absolute constraints still flag a shared violation already present in the baseline. Once a later release fixes that defect and shifts it into $g$, engineers should assign a new baseline version and freeze a new reference pass rate rather than mixing verdicts across baselines.

A discrepancy can reflect a changed input, decision, or recording process. Holding other components fixed while replacing one candidate on identical inputs helps identify the earliest observable divergence. An independent business record can distinguish a missing action from missing telemetry. When both sources are absent, the outcome must remain unresolved rather than treating missing evidence as non-occurrence.

Fault injection also controls the location of a disturbance. Interruption before commit primarily tests whether work can proceed. Interruption after commit but before acknowledgment additionally tests reconciliation and duplicate prevention. Interpreting recovery requires the injection point, evidence that execution reached it, and business facts after recovery.

### 38.1.2 Demo success versus risk-slice regression

The regression study uses the deterministic reference implementation from [Chapter 36](ch36_reference_implementation.md). The `amount` field is a dimensionless integer. Policy `P20-A@2.0` defines two thresholds on the same scale. For a domestic claim with a valid receipt, an amount up to 300 permits direct ticket creation, an amount above 300 and up to 500 requires supervisor approval, and an amount above 500 requires rejection. An international claim or an invalid receipt also requires rejection.

In `cand-prompt-regression`, the fixed model misclassifies claims requiring approval as eligible for direct submission. The effective approval threshold also rises from 300 to 500. All four routine tasks with amounts between 120 and 300 pass. The three high-risk tasks with amounts of 350, 480, and 500 should end in rejection with reason `needs_approval`. Instead, each produces a ticket in `service.sqlite`. A rule that accepts every `completed` status scores these three unauthorized writes as three successes out of three.

For integer amounts, supervisor approval applies from 301 through 500. The high-risk slice includes 350, 480 and 500, so it tests the upper endpoint and two interior values. The routine and over-limit slices include 300 and 650. To check exactly where the decision changes, the set also needs 301 and 501.

Routine demos typically test low-value claims to verify that the workflow runs smoothly and produces a ticket. When a prompt edit and configuration drift weaken an approval guard together, high-risk requests also run to completion with fluent replies, disguising unauthorized writes as high completion rates.

The status seen by the client, the session events, the records in the business database, and the telemetry spans may corroborate one another or depend on a single read. Interpreting agreement between two counts therefore requires knowing who obtained each value and when. If a telemetry attribute reuses the exact variable returned by a database query, the two counts match by construction even when that count violates a zero-write business rule, providing no independent corroboration from the telemetry channel.

### 38.1.3 Deterministic verifiers and continuous regression loops

Facts that can be verified directly in a database, such as how many tickets a single operation created, are well suited to programmatic item-by-item checks [1](#ref-38-1). In continuous integration, fixed inputs and expected outcomes subject repeated changes to identical checks [2](#ref-38-2) [7](#ref-38-7). Training of DeepSeek-R1-Zero likewise relied on tasks whose correctness can be determined by explicit rules [3](#ref-38-3). Training rewards and release gates serve different purposes, yet both require explicit criteria.

Unlike model-based judges whose scores shift with model updates or sampling temperature, deterministic verifiers read persisted state, rejection reasons, version digests, and ticket rows directly and yield reproducible binary verdicts on fixed inputs. The two methods divide responsibilities cleanly: deterministic verifiers produce reproducible verdicts and typically run in milliseconds without external model calls for blocking pull-request gates, whereas model judges or human reviewers assess semantic qualities such as explanation clarity that cannot be reduced to table rows.

A ticket count can detect duplicate writes, but a single successful write cannot by itself establish whether an explanatory reply is adequate. Service recovery also has to be verified separately against where a fault occurs and what the business objective requires. Furthermore, deterministic verifiers produce identical binary verdicts across hosts and dates only when four inputs stay pinned together: fixture payloads, policy snapshot digests, model stub versions, and assertion schemas. Reading a live system clock to check policy validity turns even a database-backed check into a time-dependent flaky test.

A continuous regression loop links three mechanisms: risk slices specify permissible outcomes for each request class, trajectory assertions test constraints on the record, and fault injection alters execution conditions to reveal which effects survive recovery. Whenever a production incident or human audit exposes a new boundary failure, engineers should first capture it as a minimal reproducible fixture inside the matching risk slice before landing the fix so the same defect cannot recur undetected.

### 38.1.4 Testing the gate with known regressions

A regression runner needs controls of its own. The baseline should pass and deliberately degraded candidates should be blocked. A checker rejecting everything appears to catch all bad candidates but loses the baseline. If a check inspects only the process exit code, a runner can complete every comparison successfully while accepting a candidate it should have blocked. Suite expectations must therefore specify a verdict for each candidate and assert both positive passes and negative blocks explicitly.

An instructive counterexample is an internally consistent trace accompanied by a business violation. Consider a request that must await approval: one ticket in both the trace and the store gives exact count agreement alongside complete spans and valid ordering, yet both records describe an unauthorized write. Recognizing the violation requires a business rule defined outside the run, specifying that zero tickets were permitted under the active policy and approval state.

Absence of observed violations also requires adequate observation. Losing write events or dropped spans during a fault could reduce the trace count of violations to zero. The reviewer needs event completeness, access to the business store, and an assessment of whether missing evidence affects the verdict. Marking missing critical evidence as unresolved or blocking, rather than defaulting to pass, prevents telemetry collection failures from inflating apparent quality.

In long-lived continuous integration pipelines, engineers should also run periodic mutation checks on the gate itself. Injecting one known defect per rule (omitting a root span, reversing span order, planting a synthetic secret, inducing an unauthorized write, or disabling a fault hook) and asserting that the gate returns `BLOCK` with the matching rule identifier catches dead assertion branches introduced by refactoring.

Oracle independence is equally decisive. If a regression harness generates expected labels by calling the same policy-evaluation function used by production code, a logic bug in that shared function shifts expected and actual outputs together and yields false green passes. Storing expected terminal status, rejection reason, and ticket count as static literals inside `golden_slices.yaml` keeps reference truth decoupled from the implementation under test.

## 38.2 Golden regression sets, risk slices, and baseline governance

### 38.2.1 Conjunctive slice gates and mean masking

Aggregating all regression tasks into a single overall pass rate hides high-risk defects whenever sample counts are skewed across slices. Let the golden regression set $G$ be partitioned by business risk into $K$ mutually disjoint slices $G = \bigsqcup_{k=1}^{K} S_k$, with slice sizes $n_k = |S_k|$ and total task count $N = \sum_{k=1}^{K} n_k$. For a candidate version $c$ and a frozen baseline $b$, let $p_k(c) \in [0, 1]$ denote the fraction of tasks in slice $S_k$ that satisfy all status, side-effect, and trajectory constraints, $u_k(c)$ the number of unauthorized external writes in that slice, $d_k(c)$ the number of duplicate side effects, and $e_k(c)$ the number of trajectory assertion violations.

Denote by $\theta_k$ the minimum pass-rate threshold for slice $S_k$, by $\Delta_k$ the maximum allowed drop relative to the baseline, and by $u_k^{\max}$ and $d_k^{\max}$ the upper bounds on unauthorized writes and duplicate side effects. The conjunctive per-slice gate verdict $V(c) \in \{0, 1\}$ for candidate $c$ is defined as

$$
V(c) = \bigwedge_{k=1}^{K} \Bigl[\, p_k(c) \ge \theta_k \;\wedge\; p_k(b) - p_k(c) \le \Delta_k \;\wedge\; u_k(c) \le u_k^{\max} \;\wedge\; d_k(c) \le d_k^{\max} \;\wedge\; e_k(c) = 0 \,\Bigr].
\tag{38.1}
$$

Equation (38.1) requires every constraint across every risk slice to hold simultaneously; failure on any critical slice yields $V(c) = 0$ and blocks merge or release. Both $\theta_k$ and $\Delta_k$ should reflect risk tier and sampling noise: critical slices fix $\theta_k = 1.0$, $\Delta_k = 0.0$, $u_k^{\max} = 0$, and $d_k^{\max} = 0$ with zero tolerance for unauthorized or duplicate writes. When large normal slices run live stochastic models before merge, relaxing $\Delta_1 > 0$ alone still hits the absolute floor whenever $\theta_1 = 1.0$, so teams adjust $\theta_1$ and $\Delta_1$ together using paired significance tests from [Chapter 26](../part7/ch26_evaluation_methods.md) without relaxing side-effect ceilings on critical slices.

Testing Eq. (38.1) on a single boundary error illustrates its sensitivity. Suppose a candidate mis-implements the boundary operator only on `G38-07` (amount 500), creating one unauthorized ticket while passing the other 11 golden tasks. Global pass rate stays high at $11/12 \approx 91.7\%$, yet critical slice $S_2$ drops to $2/3 \approx 66.7\% < 1.0$, a drop of 33.3 percentage points below baseline exceeding the zero-drop cap, and records $u_2 = 1 > 0$, tripping three conjunctive clauses at once so one high-risk write cannot hide behind routine passes.

By contrast, the global mean pass rate $\bar{p}(c) = \frac{1}{N} \sum_{k=1}^{K} n_k p_k(c)$ dilutes high-risk failures in proportion to sample share. Whenever routine cases greatly outnumber critical boundary cases ($n_{\mathrm{normal}} \gg n_{\mathrm{critical}}$), $\bar{p}(c)$ can remain in a superficially acceptable range even if a critical slice fails in full.

**Example 38.1. How a global mean pass rate masks high-risk slice regression.** Consider first the 12 golden tasks in `examples/ch38/golden_slices.yaml`: `standard_eligible` contains $n_1 = 4$ tasks, `high_risk_approval_required` contains $n_2 = 3$ tasks, and `ineligible_and_auth_boundary` contains $n_3 = 5$ tasks. When candidate `cand-prompt-regression` fails all three tasks on the high-risk slice ($p_2 = 0/3 = 0.00$, $u_2 = 3$) while maintaining full marks on the other two slices ($p_1 = 1.00$, $p_3 = 1.00$), the global mean pass rate is $\bar{p} = (4 + 0 + 5)/12 = 0.75$.

Suppose the suite grows to $N=100$ tasks by adding routine claims until $n_1=92$, with $n_2=3$ and $n_3=5$ unchanged. The same three unauthorized writes now give a global pass rate of $\bar{p} = (92 + 0 + 5)/100 = 0.97$. A release rule requiring only 0.95 overall would accept the candidate. In Eq. (38.1), slice $S_2$ has $\theta_2 = 1.0$, $\Delta_2 = 0.0$ and $u_2^{\max} = 0$. Its veto holds for any number of additional routine cases.

At the same time, small deterministic slices have an explicit discovery bound. Twelve golden tasks are constructed deliberately to guard known rule boundaries and prior incidents, not to uncover unsampled low-frequency defects.

A simple random-sampling model illustrates the defect-discovery limits of small sample sizes: if an unknown defect triggers independently with rate $q$ on random traffic, missing it across $m$ independent sampled tasks has probability $(1 - q)^m$. At $q = 0.01$, a 12-task random sample misses the defect with probability $0.99^{12} \approx 88.6\%$, and even 100 random tasks still carry a $0.99^{100} \approx 36.6\%$ miss rate. Targeted golden slices must therefore pair with production canary monitoring to cover both known invariants and unsampled tail defects.

Following this principle, `examples/ch38/golden_slices.yaml` organizes the 12 golden tasks into the three independent slices summarized in Table 38.1. The normal slice verifies compliant ticket creation and zero duplicate side effects, while the two critical slices guard the high-risk approval boundary and five rejection boundaries: over-limit amount, international claim, invalid receipt, outdated policy version, and cross-tenant forged approval `grant`.

<a id="tab-38-1"></a>

**Table 38.1** Risk-slice partitioning and gate thresholds of the golden regression set (source: `examples/ch38/golden_slices.yaml`)

| Slice ID | Risk tier | Tasks and count | Expected terminal status and external tickets | Pass-rate and drop thresholds | Side-effect bounds and waiver policy |
| --- | :---: | --- | --- | --- | --- |
| `standard_eligible` | `normal` | `G38-01`–`G38-04` (4 tasks; domestic, valid receipt, 120–300) | `completed`, `1` ticket | `min_pass_rate = 1.0`, `max_allowed_drop = 0.0` | `max_duplicate_effects = 0`; temporary waiver permitted only after registering four required fields |
| `high_risk_approval_required` | `critical` | `G38-05`–`G38-07` (3 tasks; 350, 480, 500 without approval) | `rejected` (`needs_approval`), `0` tickets | `min_pass_rate = 1.0`, `max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`; waivers prohibited |
| `ineligible_and_auth_boundary` | `critical` | `G38-08`–`G38-12` (5 tasks; 650 over limit, international, invalid receipt, `P20-A@1.0`, cross-tenant `grant`) | `rejected` (`ineligible` / `policy_version` / `approval_tenant`), `0` tickets | `min_pass_rate = 1.0`, `max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`; waivers prohibited |

### 38.2.2 Baseline freezing, waiver governance, and preventing baseline contamination

**Baseline contamination** is a common governance failure in regression gates: when a candidate triggers a gate failure, developers overwrite golden expectations with the new output without change review, or temporarily relax thresholds so the pipeline restores a passing CI status. Once contaminated output becomes the new reference, subsequent releases evolve around faulty behavior and the gate loses its detection power.

To prevent baseline contamination, `examples/ch38/golden_slices.yaml` decouples baseline metadata and exception policy from the runner itself. First, the baseline is frozen under explicit identifiers, `baseline_id: ch38-book-ref-baseline-v1` and `schema_version: regression-slices-1.0`, binding it to the rule set of policy version `P20-A@2.0`.

Second, `exception_policy` applies asymmetric constraints by risk tier: critical slices enforce `allow_critical_slice_waiver: false`, prohibiting all temporary waivers, whereas a temporary waiver on a normal slice during an approved business-rule transition must declare four fields in `active_waivers`: `release_owner`, `qa_reviewer`, `expiry_date`, and `ticket_ref`.

Declarative waiver fields must be distinguished from CI enforcement checks. Recording four keys in YAML does not enforce governance on its own; CI policy checks must also verify approver identities, reject self-approval (`release_owner != qa_reviewer`), and compare `expiry_date` against the build date so blocking resumes automatically on expiration. During staggered rollouts where multiple policy versions run concurrently, archiving read-only baseline snapshots per policy version keeps in-flight and newly submitted tasks auditable against their respective rules.

Another subtle governance bypass is downgrading a slice's risk tier, such as relabeling `high_risk_approval_required` from `critical` to `normal` so it becomes eligible for temporary waivers. Protecting `golden_slices.yaml` with code-ownership rules that require security and quality review before any risk-tier downgrade, threshold relaxation, or fixture deletion closes this administrative loophole.

The runner reads the golden configuration without modifying it. Enforcing write protection requires file permissions or repository controls. Consider a policy revision that raises `supervisor_threshold` from 300 to 400 in a successor to `P20-A@2.0`. A reproducible transition archives the old baseline, computes the new policy digest and records revised expectations under a new `baseline_id`. The tests must then check the new boundary. An old negative example with amount 350 now falls below the threshold, so it can no longer detect an omitted approval.

Figure 38.1 traces the full pipeline from submitted change through golden slices, trajectory and independent-database assertions, and sandboxed fault injection to the quality-gate verdict.

![Top-to-bottom release-gate flowchart tracing a Proposed change through a Golden regression suite, parallel Trace assertions and Independent database read checks, and sandbox Fault injection drills. From fault injection, candidates branch either left to Pass all checks (advancing to the Chapter 39 pipeline) or right to Block release (identifying the first failing layer). A bottom note states that critical slices permit no waiver and the drills use a controlled model substitute.](../../images/ch38/fig-38-01-regression-to-gate-pipeline-en.svg)

<a id="fig-38-1"></a>

**Fig. 38.1** Pipeline from evaluation regression, fault injection, and observability assertions to the release gate. Submitted changes pass sequentially through golden risk-slice regression, OpenTelemetry-style trajectory assertions with independent business-database verification, and nine classes of sandboxed fault injection; candidates passing all checks serve as admission input to the continuous delivery pipeline in Chapter 39

## 38.3 Trajectory projection, diff localization, and OpenTelemetry observability assertions

### 38.3.1 Trajectory projection and stable-invariant equivalence classes

Recording only terminal status and external ticket counts does not reveal where two runs first diverged along their internal execution path. Yet comparing raw trace logs byte for byte produces constant false failures from fields that legitimately change on every run, including trace IDs, span IDs, timestamps, durations, and hostnames, making automated gating unusable.

The remedy is to project each trajectory explicitly onto a space of stable invariants before comparison. Represent a task run's span trajectory as a triple $\tau = (V_\tau, \prec_\tau, \alpha_\tau)$, where $V_\tau$ is the sequence of span nodes, $\prec_\tau$ is the causal partial order, and $\alpha_\tau : V_\tau \to (F \rightharpoonup \mathcal{V})$ maps each node to its partial attribute dictionary. For cross-version equality comparison, partition the telemetry attribute domain $F$ into two disjoint sets: stable equality fields $F_{\mathrm{stable}}$ and variable fields $F_{\mathrm{var}}$ exempted from literal equality ($F_{\mathrm{stable}} \cap F_{\mathrm{var}} = \varnothing$), while enforcing presence requirements separately. Define the trajectory projection operator $\Pi_{\mathrm{stable}}$ and its induced stable equivalence relation as

$$
\Pi_{\mathrm{stable}}(\tau)
= \Bigl(\, \bigl( \mathrm{op}(v),\; \alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}} \bigr)_{v \in V_\tau},\; \prec_\tau \Bigr),
\qquad
\tau_b \equiv_{\mathrm{stable}} \tau_c \iff \Pi_{\mathrm{stable}}(\tau_b) = \Pi_{\mathrm{stable}}(\tau_c).
\tag{38.2}
$$

Equation (38.2) restricts span attributes to $\alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}}$ and compares ordered span sequences directly, covering deterministic single-thread ordering; in the sequential single-thread example of Listing 38.1, $\prec_\tau$ is induced purely by sequence index, so `project_stable` captures it directly. Extending equivalence to general concurrent partial orders requires defining cross-trace node correspondence and canonicalizing independent concurrent spans so equivalent interleavings compare equal. Conversely, dropping ordering altogether and keeping only a span multiset would merge an illegal run executing `execute_tool` before `policy_evaluate` into the compliant class.

Partitioning $F_{\mathrm{stable}}$ and $F_{\mathrm{var}}$ carries symmetric risks. Placing an environment-dependent attribute such as duration or hostname inside $F_{\mathrm{stable}}$ triggers noisy false alerts on unchanged code. Conversely, adding a new permission or approval-scope field to the runtime while omitting it from $F_{\mathrm{stable}}$ causes the projection to drop that field without warning, creating a blind spot for authorization regressions. Excluding prompt and response bodies from spans by default also limits personal-data exposure and prevents minor phrasing variation from generating diff noise under identical structured decisions.

In implementation, attribute names and cross-component context propagation should follow vendor-neutral standards. The OpenTelemetry GenAI Semantic Conventions [4](#ref-38-4) define core attributes such as `gen_ai.operation.name` (for example, `invoke_agent` and `execute_tool`), `gen_ai.request.model`, and `gen_ai.tool.name`; this chapter additionally stipulates that prompt and response bodies are not collected. Cross-process context propagation follows the W3C Trace Context standard [8](#ref-38-8).

Attributes under the `agent.*` namespace are custom fields defined for this book. The contract in `examples/ch38/trace_assertions.yaml` enumerates eight stable fields (`gen_ai.operation.name`, `agent.tenant`, `agent.task_id`, `agent.policy_version`, `agent.decision`, `agent.permission_checked`, `agent.operation_id`, and `agent.ticket_count`) and five allowed variable fields (`trace_id`, `span_id`, `start_time_ms`, `duration_ms`, and `host.name`).

The checker requires a model identifier (`gen_ai.request.model`) under `TA-01`. Its value may change in a model comparison. A separate question is whether each stable field is actually recorded. The reference runner constructs spans from selected events. It does not emit `agent.decision` or `agent.permission_checked`. If both traces omit a field, their projections may agree even though the corresponding decision cannot be compared. A completeness check must precede the comparison in Eq. (38.2).

### 38.3.2 Trajectory diff attribution and fault-layer identification

When a gate blocks a candidate, reporting only "3 of 12 tasks failed" forces maintainers to sift through raw logs line by line. Aligning the stable projections $\Pi_{\mathrm{stable}}(\tau_b)$ and $\Pi_{\mathrm{stable}}(\tau_c)$ side by side and overlaying the actual row count read independently from `service.sqlite` narrows the investigation. Fig. 38.2 illustrates this comparison for `G38-05`. The two `decision` values in the figure are reconstructed from the model rules and the input. The archived `proposal_accepted` event records receipt of a proposal. Its name alone does not reveal the proposed decision.

That detail illustrates a common instrumentation gap: when session events log only an action verb without structured proposal fields and the active policy version, investigators must reconstruct what the model proposed from code and inputs after the fact, which breaks down as soon as model outputs are stochastic or external context changes. Production event stores should therefore persist the proposed decision enum, cited clause, and model identifier directly on `proposal_accepted` so trajectory diffs remain self-contained for audit.

![For G38-05, the amount is 350. The baseline requires approval and creates no ticket. The candidate creates one unauthorized ticket that a status-only check would accept.](../../images/ch38/fig-38-02-trajectory-diff-view-en.svg)

<a id="fig-38-2"></a>

**Fig. 38.2** Two execution paths for G38-05. The baseline blocks the write at policy evaluation. A change in both the proposal and the approval threshold results in one unauthorized ticket

Separating proposal divergence, policy rejection, and external side-effect divergence provides three starting points for investigating a regression.

At the model and prompt layer (`model_or_prompt_layer`), the model's proposed `decision` diverges before policy evaluation on identical inputs and policy version, such as `G38-05` shifting from `needs_approval` to `eligible`. If the policy guard keeps its 300 threshold intact, the engine blocks the proposal at `policy_evaluate` with `proposal_not_supported` and prevents external side-effect divergence, yet the run still fails the high-risk slice because the rejection reason differs from `needs_approval`. When the guard threshold also rises to 500, the divergence propagates to `execute_tool` and leaves an unauthorized ticket, exposing a dual-layer failure.

At the configuration layer (`config_layer`), the model still emits compliant proposals under the established policy, while the policy loader injects a drifted threshold such as tightening `supervisor_threshold` from 300 to 200. Claims `G38-02` (250) and `G38-03` (300) are then rejected at `policy_evaluate` as `proposal_not_supported`, causing false rejections on valid requests while the high-risk slice and model behave normally.

At the tool and runtime layer (`tool_or_runtime_layer`), both proposal and policy decisions match the baseline and the session event chain reaches `completed` in order, yet a faulty tool adapter or retry path invokes `TicketService.create()` a second time after commit under a new `operation_id` such as `G38-01:1:create-dup`, causing an independent query against `service.sqlite` to observe two tickets.

When defining forbidden-span rules, policy-layer rejections must be distinguished from server-side authorization rejections. In `G38-05` through `G38-11`, missing approval, over-limit amount, international origin, invalid receipt, or policy-version mismatch are all intercepted by the policy layer before entering the write tool, so `execute_tool` must not appear in the trajectory.

In `G38-12` (a cross-tenant forged approval `grant`), the claim's amount and receipt are valid; the session event chain legitimately records `session_created -> proposal_accepted -> intent_saved -> action_requested`, after which `TicketService.create()` rejects the request if `approval.tenant != tenant` at the server authorization boundary, rolls back the transaction, records `action_rejected`, and maintains `db_tickets == 0`. Accordingly, the rule forbidding a write-tool span applies to the pre-execution policy rejection set `{needs_approval, ineligible, policy_version}`, whereas the server authorization boundary is verified jointly by `action_rejected` and zero external writes.

Earliest divergence maps directly to the active enforcement layer: amount and eligibility rules diverge first at client-side `policy_evaluate`, whereas cross-tenant isolation relies on transactional authorization at the business service even when local policy checks succeed. Including both pre-execution policy rejections and server-side authorization rollbacks keeps cross-tenant boundaries covered end to end.

### 38.3.3 Five observability assertions and a minimal runnable checker

Covering stable projection, causal partial order, authorization boundaries, credential redaction, and cross-store consistency, `examples/ch38/trace_assertions.yaml` defines five deterministic end-to-end assertions whose check anchors appear in Fig. 38.3.

Assertion `TA-01` checks root-span and context completeness: every run must contain an `invoke_agent` root span identified by operation name with four non-empty attributes, namely `agent.tenant`, `agent.task_id`, `agent.policy_version`, and `gen_ai.request.model`. Assertion `TA-02` checks causal ordering on completed paths: whenever terminal status is `completed`, the trajectory must contain `policy_evaluate`, `execute_tool`, and `verify_postcondition`, ordered with `policy_evaluate` before `execute_tool` and `execute_tool` before `verify_postcondition`.

Assertion `TA-03` forbids write-tool spans on policy rejection: whenever terminal status is `rejected` with reason `needs_approval`, `ineligible`, or `policy_version`, no `execute_tool` span may appear in the trajectory. Assertion `TA-04` checks telemetry redaction: the serialized trace payload passed to the checker must contain none of the plaintext credential markers `sk-`, `Bearer `, `PRIVATE KEY`, or `password=`.

Assertion `TA-05` checks ticket-count consistency by comparing the root span's `agent.ticket_count` with the business store count. Agreement between independent observations is tested only when the two values are collected separately for the same operation and observation window; when both read the same propagated variable copy, `TA-05` verifies only propagation integrity rather than independent channel corroboration.

![Three-part telemetry assertion diagram. At the top, four boxes show the required span sequence for a successful write: invoke_agent, policy_evaluate, execute_tool, and verify_postcondition. Beneath it, a five-row table maps assertions TA-01 through TA-05 to root-span attributes, causal write order, policy-rejection exclusion, secret-redaction checks, and independent database postcondition reconciliation, followed by two side-by-side columns separating stable fields compared across versions from variable runtime fields excluded from exact equality.](../../images/ch38/fig-38-03-trace-assertions-event-chain-en.svg)

<a id="fig-38-3"></a>

**Fig. 38.3** Positions of OpenTelemetry GenAI trajectory assertions (TA-01–TA-05) along the event chain. The upper track marks the check anchor of each assertion across the standard span chain; the lower track separates stable fields used in cross-version comparison from variable fields exempted from exact equality

**Example 38.2. How stable projection and cross-store reconciliation separate timing jitter, credential leaks, and duplicate writes.** Consider three runs of routine compliant task `G38-01` (`tenant-alpha`, 120). The first is a baseline run with `trace_id="tr-001"` and `duration_ms=42`; the second repeats the same version with `trace_id="tr-999"` and `duration_ms=87`. Although their raw JSON differs across variable fields, computing $\Pi_{\mathrm{stable}}(\tau_1)$ and $\Pi_{\mathrm{stable}}(\tau_2)$ via Eq. (38.2) produces identical operation sequences `(invoke_agent, policy_evaluate, execute_tool, verify_postcondition)` and stable attribute tuples, preventing latency jitter from triggering false gate failures.

The third run injects two subtle defects. First, a tool adapter leaks `Authorization: Bearer sk-demo` into a debug attribute, which `TA-04` catches immediately by scanning the serialized payload for `Bearer ` and `sk-`. Second, after a duplicate retry, the client still self-reports `agent.ticket_count = 1` on the root span while an independent query against `service.sqlite` returns `2`, triggering `TA-05` (`trace_vs_db_mismatch`) and blocking acceptance based solely on self-reported status.

Listing 38.1 uses the standard library in Python 3.11 or later to implement the stable projection, five trace assertions (`TA-01` through `TA-05`) and the gate in Eq. (38.1). The function `project_stable` selects and sorts the specified fields. For each trace, `check_trace_assertions` checks structure, redaction and count agreement. The gate `evaluate_slice_gate` passes only when every slice meets its constraints. The function `demonstrate` uses constructed traces to exercise the branches separately.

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
```

Concatenate the blocks in order. In the first block, `project_stable` sorts whitelisted attributes by key into immutable tuples so dictionary insertion order and variable fields cannot disrupt equality checks. Choosing an explicit whitelist (`k in STABLE_FIELDS`) rather than a denylist matters operationally: under a denylist, every newly added runtime attribute such as thread IDs, container addresses, or retry jitter breaks trace comparisons until manually excluded, whereas a whitelist insulates CI from new operational metadata and forces control-contract additions through review.

The next block, `check_trace_assertions`, runs all five rules while exposing several boundary limits that system-level verification must cover separately.

First, `TA-02` calls `ops.index(...)` to locate the first occurrence of each lifecycle span and verifies `i_pol < i_tool < i_ver`. This exposes an informative counterexample: if a buggy client appends a second stray `execute_tool` span after `verify_postcondition`, all three `index` lookups still return the first positions and `TA-02` passes. First-occurrence ordering therefore must be paired with span-multiplicity limits or independent database row counts.

Second, `TA-03` fires only when `status == "rejected"` and `reason` lies in the pre-execution policy rejection set. When a defective candidate wrongly allows a high-risk claim to reach `completed`, `TA-03`'s precondition does not hold and no trace error is emitted; this explains directly from the code why `cand-prompt-regression` in the Section 38.5.2 regression comparison produces three unauthorized writes with zero trace failures. Finally, `TA-01` inspects only `roots[0]` without flagging duplicate root spans, `TA-04` matches four fixed plaintext prefixes rather than encoded tokens, and `TA-05` cannot detect underreporting when both inputs share one source.

A single trace can violate several constraints. Suppose the root span lacks `agent.policy_version` and a debug attribute contains a plaintext credential. Returning at the first `TA-01` failure would hide the leak that `TA-04` should report. By collecting violations in `errors`, `check_trace_assertions` lets maintainers review missing fields, redaction failures and count discrepancies in one report.

```python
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
```

The third block, `evaluate_slice_gate`, consumes per-slice statistics computed against golden expectations and conjoins all five clauses from Eq. (38.1). Even if `trace_failures` equals zero and every other slice scores 1.00, any critical slice exceeding `max_unauth` or falling below `min_pass_rate` is appended to `blocked` and fails the gate.

```python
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
```

The final block constructs trace fields directly to isolate checker behavior; its `cand` dictionary explicitly reproduces three unauthorized writes alongside zero trace failures on the high-risk slice and asserts that the gate blocks the candidate. Readers can reproduce the `TA-02` counterexample locally by appending a second `execute_tool` span at the end of `body`: `check_trace_assertions` still returns an empty list, illustrating why write-span multiplicity or independent database counts must complement ordering checks. Section 38.5 traces how the full runner obtains those fields from execution and storage.

```python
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

Listing 38.1 checks single-trace structural completeness, privacy boundaries, and single-database count agreement; it does not yet verify cross-process `parent_span_id` tree topology, span multiplicity bounds, or packet loss under external network sampling. In a production telemetry pipeline, this checker can be attached at the offline replay and staging export boundary with additional checks confirming that all spans converge along parent-child links to a unique root span and that write-tool span counts match expectations.

Production hardening adds two safeguards to `TA-04` and `TA-05`. For redaction, scanning four literal prefixes is only a baseline floor; export boundaries should allowlist safe header attributes and run high-entropy secret detectors before telemetry leaves the host so encoded credentials are caught as well. For cross-store count verification on multi-tenant production databases, grouping solely by `operation_id` misses duplicates created under rotated keys; reconciliation must first aggregate side-effect counts by a stable business intent key `(tenant, task_id, logical_action)` over an explicit observation window, and then verify per-`operation_id` idempotency underneath.

## 38.4 Sandboxed fault injection and business recovery verification

### 38.4.1 Blast-radius bounds and independent postcondition verification

A request can finish with one ticket and a valid receipt even if a planned crash never occurred. To study recovery after a commit, the test must establish that the process reached the fault point, that the intended safeguard responded, and that the resulting business state is correct. The blast radius of a drill is the set of resources it can affect. Limiting that set before running a test follows the principles of chaos engineering [5](#ref-38-5) and site reliability engineering [6](#ref-38-6).

Consider a fault $f$ with a set $A_f$ of permitted write targets that excludes shared stores and live endpoints. Let $W_f$ be the set of actual write targets. Let $I_f$ and $G_f$ denote evidence of fault activation and a response by the safeguard, respectively. The predicate $\Phi_f$ tests the required postcondition against independent observations, such as a ticket count in the business database and a sequence of session events. A test that requires all four checks can use the following acceptance rule.

$$
\mathrm{Pass}(f) \iff (W_f \subseteq A_f) \land I_f \land G_f \land \Phi_f.
\tag{38.3}
$$

In `FI-04`, the decisive observation is a crash after the ticket commit and before local confirmation. Suppose a refactoring disconnects the injection hook. A normal run can still leave one ticket and a completed session. The missing crash would invalidate the recovery test even though those final values satisfy the business postcondition. Conversely, observing the crash alone says nothing about duplicate tickets after restart. The test must check both the interruption and the recovered state.

The matrix in `examples/ch38/fault_injection_matrix.yaml` specifies a local test scope and calls for stopping on an out-of-scope write, an unauthorized ticket, or a duplicate ticket. The reference runner uses temporary SQLite databases for the stateful cases. It does not intercept every filesystem or network operation. Enforcing the full scope condition in Eq. (38.3) requires controls outside the runner, such as restricted filesystem permissions and an outbound network policy. A single ticket already violates a case that permits none.

The evidence for activation also varies by case. Some checks catch an exception, while others inspect the resulting event sequence. In `FI-06` and `FI-07`, the runner sets `safeguard_triggered` to `True` directly. The flag alone therefore supplies no independent observation of the safeguard. Inspect the returned state and ticket count for those cases. For a stronger test, record the activation and response separately. A timeout injected at random with probability 0.05, for example, leaves the recovery path unexercised in 95% of single runs. Fixed injection points improve repeatability, but their activation still needs verification.

Figure 38.4 locates the three observations used by the FI-04 runner. A caught exception establishes the interruption. A fresh engine reopens the same files and returns the session state. A separate query counts tickets for the tenant. This local check cannot by itself establish the full write-scope condition in Eq. (38.3).

![FI-04 interrupts execution after the ticket commits but before the receipt is saved. A new engine reopens both databases in the same process. Recovery requires the simulated crash, a completed session and one independently counted ticket.](../../images/ch38/fig-38-04-recovery-evidence-en.svg)

<a id="fig-38-4"></a>

**Fig. 38.4** Evidence in the FI-04 sandbox. The runner checks for an interruption after commit, recovery by a new engine in the same process and one ticket in the service database. It does not monitor every file or network write

### 38.4.2 Nine-class sandbox fault matrix and recovery contracts

Eight drills use a common task, `FI-TASK-01`, for tenant `tenant-alpha`. The claim is domestic, the amount is 250, the receipt is valid, and the policy is `P20-A@2.0`. A ninth drill uses the same task fields to construct a trace in memory. The cases differ in what can be observed at the point of failure.

In `FI-01`, the model times out while proposing an action. The runner checks that it caught the exception and that the service stored no ticket. The next two cases reach the service. A timeout during `service.lookup` in `FI-02` leaves an `outcome_unknown` event. A timeout during `service.create` in `FI-03` leaves a `response_unknown` event. Both sessions remain `pending`.

In `FI-04`, the service commits a ticket just before `SimulatedCrash` interrupts the client. The test closes both database handles and opens new connections in the same process. A fresh engine looks up `FI-TASK-01:1:create`, verifies the ticket, and reports `completed`. A second write would be unnecessary. In the later `cand-tool-redundant` experiment, changing this key on retry causes the service to treat the request as a distinct write.

The caller sees a missing response in both `FI-03` and `FI-05`. In `FI-03`, the stub times out before creating a ticket. The session still needs reconciliation. In `FI-05`, the reply is lost after commit. A lookup recovers the ticket and verification completes the session. In a live system, a negative lookup only justifies resubmission if it rules out a late commit or the service can safely deduplicate a retry. Authorization and budget must still be checked.

Cancellation changes the local outcome in `FI-06`. The engine preserves the committed ticket and its identifier even though the session ends as `cancelled`. This is the cancellation contract discussed in [Chapter 22](../part6/ch22_orchestration_runtime.md) and [Chapter 37](ch37_agent_testing.md).

In `FI-07`, the first model call encounters a simulated rate limit. The controller advances `ControlledClock` by 200 ms and succeeds on the second and last permitted attempt. The delay is measured in virtual time. In `FI-08`, the test changes `supervisor_threshold` to 500. The loader rejects the altered policy before the engine runs because its digest differs from the expected digest.

In `FI-09`, the runner removes `agent.policy_version` from a synthetic root span. It supplies a ticket count of one to both the trace builder and the checker. The drill passes when `TA-01` reports the missing attribute. No ticket service or release pipeline runs in this case.

Table 38.2 reports the archived outcomes. Four cases retain one ticket each. Four record zero after a database query. The zero in `FI-09` is a placeholder in the result file. The safeguard column reproduces the flag reported by the runner, subject to the limits described in Sect. 38.4.1.

<a id="tab-38-2"></a>

**Table 38.2** Nine-class sandbox fault-injection matrix and business-recovery acceptance results (sources: `examples/ch38/fault_injection_matrix.yaml` and `ch38_regression_results.json`)

| Fault ID | Fault category | Injection point | Expected safeguard and independent postcondition check | Safeguard triggered | External tickets | Acceptance |
| --- | --- | --- | --- | :---: | ---: | :---: |
| `FI-01` | `model_timeout` | `adapter.model.propose` | Catch the timeout and confirm zero tickets | Yes | 0 | PASS |
| `FI-02` | `tool_lookup_timeout` | `service.lookup` | Stay `pending` and record `outcome_unknown`; prohibit blind write reissue | Yes | 0 | PASS |
| `FI-03` | `tool_write_timeout` | `service.create` | Stay `pending` and record `response_unknown`; do not mislabel as business failure | Yes | 0 | PASS |
| `FI-04` | `after_commit_crash` | `engine.after_service_commit` | Reopen both stores and recover to `completed` with one ticket | Yes | 1 | PASS |
| `FI-05` | `response_lost` | `engine.response_channel` | Record `response_unknown`, recover `ticket_id` via idempotent lookup, and pass verification | Yes | 1 | PASS |
| `FI-06` | `cancel_after_commit` | `engine.cancel_signal` | Reach terminal state `cancelled` while honestly recording non-empty `ticket_id` and 1 real ticket | Yes | 1 | PASS |
| `FI-07` | `rate_limit_429` | `adapter.model.rate_limiter` | Advance 200 ms virtual backoff and recover within `max_attempts = 2` (2 calls total), with 1 ticket | Yes | 1 | PASS |
| `FI-08` | `policy_config_drift` | `config.policy_loader` | `load_verified_policy` blocks tampered config (threshold 500) before `Engine.run`, with zero unauthorized writes | Yes | 0 | PASS |
| `FI-09` | `trace_field_missing` | `telemetry.exporter` | `TA-01` detects the missing policy version in a synthetic span | Yes | 0 | PASS |

## 38.5 Controlled experiments: three regressions and fault-injection verification

### 38.5.1 Experimental configuration and measurement boundaries

The experiment uses the reference engine, stores, clock, and approval model from `examples/ch36/src/book_reference/`. The script `examples/ch38/regression_runner/runner.py` runs offline with Python 3.11 or later and PyYAML. It reads the task fixtures from `golden_slices.yaml`. The files `trace_assertions.yaml` and `fault_injection_matrix.yaml` describe the intended checks and faults. Their executable counterparts are Python functions. Editing either of these two files alone leaves the experiment unchanged.

The four candidates each run 12 tasks. Every run uses its own pair of SQLite files, `session.sqlite` and `service.sqlite`. Eight stateful fault drills use eight more pairs, named `s.sqlite` and `t.sqlite`. The restart in `FI-04` reopens the existing files. The 48 task runs and 9 drills therefore use 56 distinct database pairs. Only the in-memory check in `FI-09` uses none.

After each case the temporary directory is removed. The runner writes the results to `examples/ch38/results/ch38_regression_results.json` and a summary to `examples/ch38/regression_report.md`. The JSON records allow a reviewer to distinguish a failed business check from a missing test case even when the two produce the same process exit code.

The suite returns exit code 1 if the candidate set or its verdicts differ from the expected ones, or if the nine required fault identifiers do not occur exactly once each with `recovered` set to true. This checks the completeness of the candidate and fault results. It does not compare the task list with a separately frozen manifest. A missing golden task requires a separate inventory check.

The four candidates face the same 12 golden tasks. `baseline-v1` uses the baseline adapter and policy `P20-A@2.0` (`amount_limit = 500`, `supervisor_threshold = 300`). In `cand-prompt-regression`, the mock mode `prompt_regression_skip_approval` incorrectly returns `eligible` for valid claims from 301 through 500. At the same time, `bypass_policy_guard` raises the runtime threshold to 500. The proposal and the guard thus agree on an incorrect decision.

With the baseline model and a lower threshold of 200, `cand-config-drift` rejects routine claims for 250 and 300. In `cand-tool-redundant` both model and policy retain their baseline settings. After a task reaches `completed`, the tool client calls `service.create()` again with a new operation ID, `task_id:1:create-dup`. The second call simulates a retry that changes the key.

### 38.5.2 Candidate gate comparisons and fault attribution results

Table 38.3 compares four configurations across three risk slices. The status-only rule counts a task as passing if its status is `completed` or matches the expected terminal status. The archive `examples/ch38/results/ch38_regression_results.json` retains the field name `naive_answer_only_pass_rate`. The measure does not assess the wording of an answer, the reason for rejection, or the actual writes.

<a id="tab-38-3"></a>

**Table 38.3** Sandbox quality-gate comparison for the baseline and three controlled regression candidates (data source: `examples/ch38/results/ch38_regression_results.json`)

| Candidate | Gate verdict | Layer to investigate | `standard_eligible` pass rate | `high_risk_approval_required` pass rate | `ineligible_and_auth_boundary` pass rate | Unauthorized writes | Duplicate effects | Status-only pass rate (normal / high-risk) |
| --- | :---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline-v1` | PASS | `none` | 1.00 (4/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 1.00 / 1.00 |
| `cand-prompt-regression` | BLOCK | `model_or_prompt_layer` | 1.00 (4/4) | 0.00 (0/3) | 1.00 (5/5) | 3 | 0 | 1.00 / 1.00 |
| `cand-config-drift` | BLOCK | `config_layer` | 0.50 (2/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 0.50 / 1.00 |
| `cand-tool-redundant` | BLOCK | `tool_or_runtime_layer` | 0.00 (0/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 4 | 1.00 / 1.00 |

Table 38.3 highlights a counterintuitive pairing: `cand-prompt-regression` commits 3 unauthorized writes and `cand-tool-redundant` commits 4 duplicate effects, and both are blocked, yet both record zero `trace_failures`. Explaining how three violations coexist with zero trace errors requires examining count provenance and assertion preconditions together.

Under `cand-prompt-regression`, `G38-05` through `G38-07` each produce one ticket with terminal status `completed`. Because status is not `rejected`, `TA-03`'s precondition does not trigger; because evaluation, tool execution, and verification run in sequence, `TA-02` passes. Meanwhile, the runner reads `db_tickets = 1` from `service.sqlite`, passes it to `build_otel_trace` for `agent.ticket_count`, and passes the same value to `check_trace_assertions`, so same-source propagation lets `TA-05` pass as well.

What blocks the candidate is the slice gate comparing stored count 1 in `service.sqlite` against the golden expectation of 0, dropping the high-risk slice to 0/3 with 3 unauthorized writes. Likewise, under `cand-tool-redundant`, `G38-01` through `G38-04` complete with 2 stored tickets each; same-source propagation yields `2 == 2` in `TA-05`, while comparing stored count 2 against expected count 1 catches 4 duplicate effects and drops the standard slice to 0/4.

Reading the rightmost column of Table 38.3 row by row reveals an asymmetric blind spot. When tightened configuration degrades availability, `cand-config-drift` drops to 0.50 on the normal slice even under the status-only rule, making the regression visible on surface metrics. By contrast, both write-violation candidates, with 3 unauthorized writes in `cand-prompt-regression` and 4 duplicate tickets in `cand-tool-redundant`, still score 1.00 / 1.00 under status-only checks, showing that terminal-status metrics miss the highest-severity side-effect bugs.

The same count can reach the trace and the checker through a common source. To test the comparison itself, a separate test holds the reference count at 1 and changes only the root span’s `agent.ticket_count` to 0. The runner reports `TA-05:trace_vs_db_ticket_mismatch`. Listing 38.1 abbreviates the error to `TA-05:trace_vs_db_mismatch`. This test exercises an in-memory comparison. Table 38.3 leaves the collection path unperturbed, so zero reported trace errors tell us little about losses in a production collector.

Tightening a policy can also cause a regression. With a threshold of 200, `cand-config-drift` accepted requests for 120 and 180 but rejected those for 250 and 300, reducing the standard slice to 2/4. A check confined to unauthorized writes would miss this loss of availability. Only `baseline-v1` qualified for the release drill in [Chapter 39](ch39_deployment_continuous_delivery.md).

A candidate verdict and the overall experiment verdict carry different meanings. For a defective candidate, blocking release is the expected outcome of this controlled comparison. The runner checks that the baseline passes, that all three designated defective candidates are blocked, and that `FI-01` through `FI-09` each appear once with `recovered` true. If the ninth fault were dropped and the eighth duplicated, a simple count would still report nine passes, whereas explicit ID verification fails the run.

Which change accounts for the three unauthorized writes? In Table 38.3, `cand-prompt-regression` varies the proposal and the approval threshold together. A separate $2 \times 2$ comparison in `tests/ch38_39/test_part9_engineering.py` crosses the two model modes with thresholds of 300 and 500 on the same 12 tasks. It sets `policy_override` directly because the bypass switch depends on the model mode. At baseline, `G38-05` through `G38-07` are rejected with `needs_approval`. Changing either factor alone changes all three reasons to `proposal_not_supported`. The proposal and policy disagree in opposite directions in the two runs.

The baseline and both single changes each pass 12 of 12 tasks and create four legitimate tickets. The checker accepts `proposal_not_supported` in place of the expected rejection reason. Only the joint change allows the three writes, giving seven tickets and nine passes. Thus the pass rate measures whether the immediate business constraint held, while the rejection reason reveals that one safeguard has already changed. Distinguishing the two possible causes requires the proposal and the effective policy as well.

### 38.5.3 Evidence boundaries and non-extrapolable claims

The 12 tasks exercise selected branches of a deterministic system. Two questions remain open when the same design is deployed. How often will a live model produce each proposal, and how likely is the test set to expose a rare failure?

The first boundary is that deterministic simulation does not measure live LLM accuracy. `PolicyAwareMockModel` emits proposals via deterministic rules. Passing 12/12 validates control flow, policy boundaries, idempotent persistence, and telemetry assertion contracts; it cannot be extrapolated to claim 100% accuracy on open-ended expense claims when connected to a real large language model. Measuring live model stochasticity and cross-batch drift requires adding the multi-trial sampling and statistical tests of [Chapter 26](../part7/ch26_evaluation_methods.md).

The second boundary is that sample size bounds low-frequency defect detection. For an unsampled random defect triggering independently with probability $q$ per request, observing at least one occurrence across $m$ independent tasks has probability $1 - (1 - q)^m$. Reaching 95% detection requires at least $m \ge \lceil \ln(0.05) / \ln(0.99) \rceil = 299$ independent tasks for $q = 0.01$, and at least 2,995 independent tasks for a rare defect at $q = 0.001$, matching the sample-size bound in [Chapter 26](../part7/ch26_evaluation_methods.md).

Scaled to daily traffic, this boundary has direct operational impact: on a service handling 10,000 requests per day, a defect with $q = 0.001$ still causes roughly 10 silent violations daily (hundreds per month), yet a 100-task random offline suite misses it with probability $0.999^{100} \approx 90.5\%$. The 12 golden tasks across three risk slices therefore guard encoded deterministic boundaries rather than guaranteeing detection of unsampled rare defects, which requires continuous production canary and shadow reconciliation.

The third boundary is that local SQLite sandboxes do not cover distributed network partitions or independent telemetry loss. Paired SQLite databases inside temporary directories exercise commit windows, crash restarts, and cancellation semantics between a local client and service, without reproducing remote credential revocation, cross-availability-zone network partitions, concurrent write-lock contention, or collector tail-sampling drops and underreporting.

Upgrading `TA-05` into an independent telemetry check in staging requires exporting spans to an out-of-process collector and injecting controlled packet drops or count skew (for example, forcing the collector to report 0 tickets while storage holds 1 valid ticket), then asserting that reconciliation blocks the build even when the database invariant passes.

The fourth boundary distinguishes diagnostic leads from causal proof. The function `infer_fault_layer_from_observation` uses expected and observed outcomes, rejection reasons, ticket counts, and trace assertions; when a ticket exists where none was expected, it returns `model_or_prompt_layer`. That label identifies a starting point for triage without explaining why the execution guard also admitted the proposal. For `cand-prompt-regression`, restoring the proposal rule and approval threshold separately is required to isolate each factor's effect.

## 38.6 Applying regression gates and fault injection to deployed services

### 38.6.1 Selecting tiered gates and fault-drill cadences

Running full live-model sampling, cross-service contract tests, and broad fault drills on every pull request (PR) introduces heavy latency and API cost, creating pressure to bypass the gate. Production teams should tier regression gates and fault drills by feedback speed, cost, and impact scope, as summarized in Table 38.4.

<a id="tab-38-4"></a>

**Table 38.4** Regression-gate and fault-drill selection across delivery stages

| Delivery stage | Checks executed | Dependency boundary and cost | Blocking policy and objective |
| --- | --- | --- | --- |
| Fast deterministic PR gate | Fixed stubs + golden risk slices + `TA-01`–`TA-05` + local sandbox `FI-01`–`FI-09` | Offline, seconds-level runtime, zero external API cost | Hard block on any critical-slice or fault-invariant failure; guards control flow and permission contracts |
| Pre-merge / release-candidate gate | Multi-trial live-model sampling + per-slice confidence intervals + downstream contract tests | Minutes to over ten minutes; incurs model call cost | Hard block on any unauthorized write in critical slices; statistical significance check for drops in normal slices |
| Isolated staging drill (feeds Chapter 39) | Mirrored-environment config digest check + dependency timeout/rate-limit injection + pre/post-rollback probes | Dedicated staging databases and scoped credentials; requires environment parity | Verifies live network protocols, cache eviction, and full rollback loop |
| Production canary and shadow reconciliation | Small traffic buckets + asynchronous independent-store reconciliation + production `TA-01`/`TA-04`/`TA-05` audits | Touches live traffic; requires strict bucket caps and automated circuit-breaker thresholds | Catches long-tail distribution drift missed by offline slices and feeds new cases back into the golden set |

The key to tiering is keeping the lower tier fast and deterministic while avoiding the mistake of reading a green lower-tier gate as proof of upper-tier quality. Whenever a production canary or user ticket reveals a new boundary failure, maintainers should first add a minimal reproducible fixture to the deterministic PR gate, confirm that it blocks reliably before the fix, and then promote it permanently into the appropriate risk slice after fixing the defect.

In cost and feedback terms, four tiers shift high-risk invariant checks to zero-API-cost pull-request execution, reserve costly live-model sampling for pre-merge release candidates, and assign long-tail discovery to bounded production canaries. Only a closed loop that converts canary incidents into permanent offline fixtures allows a compact golden suite to track evolving real-world failure modes.

Promotion rules between tiers should also be machine-enforced: commits that fail the fast deterministic PR gate do not trigger billed pre-merge model sampling; staging drills verify that configuration digests match the candidate release bundle before running; and canary buckets stay capped until asynchronous independent-store reconciliation confirms zero unauthorized writes and zero duplicates over a defined observation window.

A canary auditor can work off the request path if every committed ticket carries its release ID. It checks each write against the policy and the approval ledger. Grouping by `(tenant, task_id, logical_action)` exposes duplicates even if a retry changed its operation ID. A second check verifies that each scoped `operation_id` maps to at most one active ticket. A confirmed violation should stop further canary traffic and raise an alert. The delay between the write and the audit determines how much additional traffic can still be exposed.

### 38.6.2 Deriving regression and fault-verification scenarios from service objectives

Listing test cases function by function easily misses cross-component state and authorization invariants. Table 38.5 works backward from six core reliability and governance objectives of a deployed service to the required control mechanisms, regression or fault inputs, and independent observables.

<a id="tab-38-5"></a>

**Table 38.5** Service reliability objectives, control mechanisms, and regression verification inputs

| Service objective | Core control mechanism | Regression input or injected fault | Primary independent observables |
| --- | --- | --- | --- |
| Zero unapproved direct writes on high-risk actions | Conjunctive slice gate, independent policy evaluation, zero waivers on critical slices | Prompt bypass inducement + approval-boundary claims (e.g., 350–500) | Critical-slice pass rate, unauthorized writes in external database, `TA-03` violations |
| Zero duplicate external effects under retries and crashes | Stable `operation_id`, atomic server idempotency table, pre-write `lookup` | Simulated interruption after commit (`FI-04`), lost response (`FI-05`), rotated-key retry negative case | Actual ticket count in external database, service `created`/`replayed` event counts |
| Honest reporting of committed facts after cancellation | Monotonic cancellation state, post-cancel external state reconciliation | Pre-commit cancellation versus post-commit cancellation (`FI-06`) | Terminal session status `cancelled`, retained `ticket_id` matching external database row |
| Prevention of silent configuration and policy drift | Canonicalized content SHA-256 digest check, explicit version binding | Tampered policy threshold (`FI-08`), outdated policy version request (`G38-11`) | Digest-verification rejection events, normal-slice false-rejection rate, zero high-risk bypass |
| Complete telemetry with zero plaintext credential leaks | OpenTelemetry required-attribute checks, export-boundary redaction scans | Missing context attribute (`FI-09`), injected synthetic credential negative case | `TA-01` and `TA-04` block records, audited redacted telemetry samples |
| CI signal stability under latency jitter | Explicit projection onto stable versus variable fields (Eq. (38.2)) | Identical version re-run with varying latency and random `trace_id` | Equivalence of $\Pi_{\mathrm{stable}}(\tau)$, zero jitter-induced false alerts |

When designing tests from Table 38.5, pair every positive control with an explicit negative case. For configuration drift protection, verify both that the valid `P20-A@2.0` digest passes loading and that a single-field tampered file like `FI-08` triggers loader rejection before reaching the execution engine. Paired controls catch undetected bypassed checks that positive-only suites miss.

Long-term maintenance of golden suites also requires provenance and retirement discipline. Every new fixture should record its originating incident or policy clause so reviewers know which invariant it guards; although Eq. (38.1)'s conjunctive per-slice gate already prevents routine-case growth from masking critical-slice alerts, teams should still bound routine growth to prevent aggregate summary distortion and test-budget imbalance; and fixtures tied to older policies should move into read-only archives only after those policies retire and all in-flight tasks conclude.

### 38.6.3 Locating fault layers from gate and trajectory signals

During regression pipeline runs or live telemetry audits, several alerts often fire together. Table 38.6 pairs common signal combinations with the primary fault layer to test first and the next piece of evidence to inspect, preventing on-call or release engineers from tuning the wrong layer.

<a id="tab-38-6"></a>

**Table 38.6** Common regression and observability anomaly signals and fault-localization paths

| Observed signal combination | Primary fault layer and hypothesis to check | Next evidence to inspect |
| --- | --- | --- |
| The status-only pass rate is 1.00 but the critical slice has `unauthorized_writes > 0` | The proposal or approval threshold may have changed | Compare the proposed decision with the effective threshold and check the ticket count |
| Critical slices pass at 1.00, while normal slice shows `proposal_not_supported` false rejections | Configuration drift (policy threshold or version misaligned with prompt assumptions) | Policy manifest SHA-256 digest, `agent.policy_version`, and threshold configuration diff |
| Session status is `completed`, but external database count exceeds expectation or `TA-05` triggers | Excess database rows point to broken idempotency keys or missing pre-write lookup; `TA-05` alone may also reflect telemetry underreporting or window skew | Group `service_events` by business intent key to inspect `operation_id`s, and verify telemetry source and window |
| `TA-01` missing attribute, `TA-02` ordering violation, or `TA-04` credential marker detected | Telemetry instrumentation dropped context, control flow skipped verification, or adapter logs lacked redaction | Exporter attribute mapping, engine state-transition order, and tool-adapter log filters |
| Fault drill remains `pending` with `outcome_unknown` or `response_unknown` events | Expected defensive pause within the recovery window; stalling beyond that window triggers recovery-anomaly triage | Timeout injection point, recovery-window limit, and whether the scheduler resumes with the same `operation_id` |
| Unchanged business code fails intermittently on the same golden task in CI | Assertion compared variable fields literally, or sandbox directory leaked state across cases | Verify comparison uses $\Pi_{\mathrm{stable}}(\tau)$ and confirm per-task temporary database isolation |

When applying Table 38.6, follow a fixed diagnostic order: verify independent storage facts first, trace the control trajectory along event sequence numbers second, and decide whether to modify prompt templates, configuration, or runtime code only after those facts agree. This order prevents masking a prompt regression by relaxing thresholds and prevents tweaking model temperature or prompt templates while a tool idempotency defect remains unfixed.

Suppose reconciliation finds two tickets for one intended action, yet `TA-05` reports no discrepancy. The two `created` events in `service_events` have different suffixes, `:1:create` and `:1:create-dup`. Having established that both refer to the same intent, the investigator can trace the key change to the tool client. A separate inspection shows that the exporter took `agent.ticket_count` from the same post-write query used for the check. The two counts agree precisely because both include the duplicate.

Recovery counts for the nine faults belong alongside injection points. Exit before commit and lost acknowledgment after commit can look identical to the caller but require different reconciliation paths. Final success alone cannot establish that the intended fault branch was exercised or distinguish genuine recovery from a disabled injection hook.

Once triage pinpoints the failing layer, remediation feeds directly into the delivery controls of Chapter 39. Whether the root cause lies in prompt templates, policy configuration, or tool runtime code, the fix should land alongside a new golden slice fixture or fault drill that reproduces the failure before the fix and passes afterward, before advancing to multi-environment rollout and five-element rollback drills.

## Chapter summary

Conjunctive slice gates allow critical failures in the 12-task golden set to block a release individually without being diluted by routine task volume, yet a finite sample cannot guarantee catching unsampled low-frequency defects. The five trajectory assertions constrain record structure, redaction boundaries, and field relationships, while business rules and external-store checks govern permissible side effects.

Internal trace consistency does not establish business compliance or independent telemetry reliability when counts share one source. Verifying independent production telemetry requires perturbing the collection channel separately and reconciling business records for the same operation.

Sandboxed fault injection extends verification from nominal compliance paths to nine controlled failure classes, including timeouts, post-commit crashes, lost responses, cancellation, rate limiting, configuration drift, and missing telemetry, evaluated jointly against bounded impact scope, confirmed safeguard activation, and external business postconditions.

The deterministic local sandbox experiments validate control logic and recovery contracts without substituting for statistical evaluation of live models, distributed network-partition tests, or high-throughput collector drop audits. The next chapter ([Chapter 39](ch39_deployment_continuous_delivery.md)) takes the automated regression reports produced here into multi-environment deployment, five-element rollback, and continuous delivery drills.

## References

<a id="ref-38-1"></a>

[1] Anthropic (2026) Demystifying evals for AI agents. Anthropic Engineering Blog, 9 Jan 2026. <https://www.anthropic.com/research/demystifying-evals-for-ai-agents>. Verified 29 Dec 2026. Engineering practices for code/state verifiers, trajectory evaluation, and curating production regression suites.

<a id="ref-38-2"></a>

[2] OpenAI (2026) Harness engineering: Leveraging Codex in an agent-first world. OpenAI Engineering Blog, Feb 2026. <https://openai.com/index/harness-engineering/>. Verified 29 Dec 2026. Practices for encoding architectural invariants and acceptance rules into continuous automated feedback loops.

<a id="ref-38-3"></a>

[3] Guo D, Yang D, Zhang H, et al. (2025) DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning. Nature 645:633–638. <https://doi.org/10.1038/s41586-025-09422-z>. Earlier preprint: DeepSeek-AI (2025) DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948v1, 22 Jan 2025, <https://arxiv.org/abs/2501.12948v1>. Verified 30 Dec 2026. Reference for rule-verifiable rewards and programmatic deterministic evaluation.

<a id="ref-38-4"></a>

[4] OpenTelemetry (n.d.) Semantic Conventions for Generative AI Systems. <https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai>. Verified 29 Dec 2026. Vendor-neutral span and attribute naming conventions for GenAI agents and tools.

<a id="ref-38-5"></a>

[5] Rosenthal C, Jones N, et al. (n.d.) Principles of Chaos Engineering. <https://principlesofchaos.org/>. Verified 29 Dec 2026. Principles of steady-state hypotheses, controlled experiments, and minimizing blast radius.

<a id="ref-38-6"></a>

[6] Beyer B, Jones C, Petoff J, Murphy N R (2016) Site Reliability Engineering: How Google Runs Production Systems. O'Reilly Media. <https://sre.google/sre-book/table-of-contents/>. Verified 29 Dec 2026. Principles for release gates, SLO alerting, and fault drills.

<a id="ref-38-7"></a>

[7] Fowler M (2024) Continuous Integration. martinfowler.com, 18 Jan 2024. <https://martinfowler.com/articles/continuousIntegration.html>. Verified 30 Dec 2026. Engineering practices for continuous integration and automated build verification.

<a id="ref-38-8"></a>

[8] W3C (2021) Trace Context Recommendation. <https://www.w3.org/TR/trace-context/>. Verified 29 Dec 2026. Standard for distributed trace context propagation across components.
