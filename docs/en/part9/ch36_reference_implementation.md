# Chapter 36: Reference Implementation Architecture, Configuration, and Reproducible Environments

## Abstract

Reproducibility depends on experimental conditions, run records and prespecified comparisons. This chapter distinguishes environment declarations, resolved dependencies and effective inputs, then examines drift, isolation and compatibility. Three reference scenarios of a local ticket assistant exercise content checks, interruption after commit and durable recovery. The evidence covers same-host verification.

## Keywords

Reference implementation · Reproducible environment · Run manifest · Configuration drift · Dependency locking · Independent acceptance

The code and data are in `examples/ch36/`, and the tests are in `examples/ch37/`. Code, original fixtures, and original figures use the repository's MIT license.

## 36.1 Reproducibility and experiment identity

### 36.1.1 Experimental conditions, individual runs and comparison rules

An experiment specifies a question and the conditions allowed to vary. A run instantiates those conditions at a particular time. Runs can differ in process identifier, directory and start time while answering the same question. Conversely, two processes reading the same configuration file may conduct different experiments if dependency resolution or persistent state differs.

Let $P$ represent the program and dependencies, $I$ the input and effective configuration, $S$ the initial state and $E$ the sequence of external events. Write the observable record as $R(P,I,S,E)$. Studying one configuration change requires an account of how the other conditions are controlled. A lockfile constrains part of $P$ and a data manifest describes part of $I$. Neither establishes whether a transaction already exists or what a service returned during a wait.

Even when $P$, $I$, and $S$ are identical, omitting the external event sequence $E$ can still make a run non-reproducible. Suppose two runs share identical code, manifests, and empty storage, yet the first receives a normal service reply while the second hits a transient lookup timeout, records `lookup_timeout`, and stays `pending`: without capturing that timeout inside $E$, inspecting code versions and configuration files alone cannot explain why the two runs ended in different observed states. Records must cover the conditions that actually affect the outcome [1](#ref-36-1).

On deterministic paths, a projection $\pi$ extracts business fields for comparing $\pi(R)$ across runs under fixed conditions. Declare the projection boundary upfront: business object identity, core fields, effect counts, and key event orderings belong inside $\pi$ as required invariants, whereas process IDs, wall-clock timestamps, host paths, and SQLite page layouts remain permissible environmental variation.

In stochastic systems, fixing a single random sequence helps locate divergence and reconstruct incidents, but cannot estimate the probability of reproducing a result with fresh samples. Whenever the goal is statistical performance estimation or comparing alternatives under stochastic model sampling, retrieval tie-breaking, or concurrent scheduling, single-run replay is no longer sufficient and repetitions across seeds or tasks with a prespecified tolerance are required. The two designs support incident reconstruction and population estimation respectively.

A projection that is too narrow can also mask different experimental conditions. Suppose initial state $S_1$ is empty while $S_2$ already holds a committed ticket for the same `(tenant, operation_id)` and payload: under a naive projection $\pi_{\mathrm{naive}}$ that inspects only terminal `ticket_count`, $\pi_{\mathrm{naive}}(R(P,I,S_1,E)) = \pi_{\mathrm{naive}}(R(P,I,S_2,E)) = 1$ even though the first run performed initial creation and the second performed recovery or reuse. Including pre-run state, service-side `created` event deltas, and session event sequences inside $\pi$ preserves experimental identity across runs.

This chapter uses exact projection comparison on deterministic paths. Starting from empty storage exercises initial creation, whereas starting from an existing receipt exercises cross-process recovery. Both conditions are reproducible, yet they differ in initial state $S$ and must be registered and compared separately. Without recording $S$, two successful returns leave actual write behavior unresolved.

### 36.1.2 Two successful runs can be different experiments

An enterprise policy assistant receives an expense request for 250. Developer A uses `P20-A@2.0`, under which a domestic claim with a valid receipt and amount up to 300 can enter the basic write flow with a cap of 2 creation attempts (one initial call plus one retry). Developer B still has an older policy and has raised the default attempt cap from 2 to 5. They run the same script and see “completed.” A later check shows differences in the decision inputs, call limits, and output directories. B also read a ticket left by a previous run.

This constructed case illustrates common drift. Identical filenames and commands can hide different inputs. A script can resolve data relative to the current directory, let environment variables override configuration, download the latest policy, or reuse an old output.

For example, if a script resolves a relative path `fixtures/policy.json` from the current working directory, Developer A running at the repository root reads the new policy `P20-A@2.0`, while Developer B running inside an old working subdirectory loads a stale policy copy without warning. If a lingering environment variable `MAX_ATTEMPTS=5` overrides the manifest's 2-attempt cap without appearing in run metadata, both runs still print completed while executing different control paths and retry budgets.

The tuple $(P,I,S,E)$ helps locate the source of a discrepancy. An unlocked dependency changes the program environment $P$. A relative path, an environment variable or a policy fetched at run time can change the effective inputs $I$. A previous run’s SQLite files change the initial state $S$. A download timeout or an unrecorded reply to a retry changes the event sequence $E$. Matching commands and filenames alone cannot establish that two records $R(P,I,S,E)$ describe the same experiment.

Even when both developers run in fresh empty directories, inspecting `summary.json` alone can miss input drift. Suppose Developer B raises `amount_limit` to 1,000 in the policy file and reseals the local baseline for that revised policy: for the baseline amount of 250, both runs still create 1 ticket and report `oracle_passed=true`, yet the admission boundary has shifted. Comparing input digests inside `resolved_manifest.json` catches condition drift even when business outcomes happen to coincide.

Define the reproducibility target first. On the basic path, the same application should create exactly one ticket with the required fields under a specified policy and approval scope, leaving inspectable state and events. Terminal output and SQLite bytes can vary while the target object, business fields, count of effects, and final state meet the same acceptance criteria. Latency or real-model quality studies need additional timing rules, tasks, and statistical methods.

### 36.1.3 The reference implementation as a checkable baseline

A **reference implementation** makes interfaces and required behaviors concrete so readers can run a baseline and compare it with alternatives. Specify input format, control flow, rejection conditions, and independent checks. A small example can fulfill this purpose if its claimed paths run with the supplied files and environment.

Reproducible computation requires tracing outcomes to the program version, inputs, parameters, and steps. Sandve et al. emphasize retaining process information and linking written claims to particular results. [1](#ref-36-1) For agents, also record model configuration, knowledge version, tool semantics, and external state. Those can change with no source edit. The chapter fixes the local factors it controls and identifies the evidence needed for other parts.

A seed controls only the designated random source. Remote models, external databases, hardware, and numerical libraries can still differ. This chapter uses two deterministic stand-ins in `adapters.py`, `FixedModel` and `ControlledClock`, so readers can focus on configuration, state, and recovery.

The two substitutes control different sources of variation. `ControlledClock` starts at `clock_start_ms` in the manifest. Its `advance()` method rejects a negative step with `clock_must_not_go_backwards`, so the host clock cannot shift a test across an approval or task deadline. Each call to `FixedModel.propose()` increments `calls` and copies the configured response. The caller can modify the result without changing the fixture. The counter reveals whether recovery invoked the model again. Neither property measures model accuracy or establishes determinism outside these controlled inputs.

Using a reference implementation as a checkable baseline also requires linking every prose claim to a concrete command, input digest, and independent acceptance check. Turning interface contracts, rejection codes, and state tables into runnable code ensures that subsequent model substitutions, storage migrations, or concurrency extensions can be tested against the same behavioral invariants.

This baseline anchors the evidence chain across Part IX. Chapter 36 freezes deterministic inputs, contract rules, and two-database local behavior; Chapter 37 runs independent behavioral assertions and controlled defect probes against the same core; and Chapters 38 and 39 integrate those checks into fault-injection regression suites and release-rollback gates. Without this frozen baseline, later test or regression failures cannot be attributed cleanly to a code change, environmental drift, or an uncontrolled initial state.

### 36.1.4 Distinguishing creation from recovery by receipt

Following the projection rules above, the clearest evidence distinguishing initial creation from cross-process recovery comes from comparisons of pre-run and post-run SQLite state across runs. Recording pre-run rows in `service.sqlite` and `session.sqlite` keyed by business operation identifier and diffing them against post-run table rows and event logs reconstructs actual side-effect history without relying on brittle raw database byte equality.

Three diff patterns separate the outcomes cleanly. First, in clean initial creation, pre-run `tickets`, `service_events`, and `sessions` are empty; after the run, `tickets` grows from 0 to 1 row, `service_events` gains 1 `created` event, and `sessions` records `attempts=1` with `status=completed`.

Second, in post-commit cross-process recovery, Phase 1 stops after the service commits: the pre-resume databases already contain 1 row in `tickets` and 1 `created` event in `service_events`, while `sessions` remains `pending` with `ticket_id` unset. After Phase 2 resumes, `tickets` stays at 1 row, `created` stays at 1 with no `replayed` event added, `sessions.attempts` remains 1, status advances to `completed`, and `events` appends `outcome_resolved`, `postcondition_verified`, and `completed`.

A third, hypothetical history deletes the original ticket and creates a replacement. The live ticket count can stay at one. If the service preserves a creation event for each insertion, the cumulative count rises from one to two. A changed ticket identifier is a reason to investigate, but an unchanged identifier cannot exclude recreation. If the event history is also lost, final database contents may not distinguish these histories.

The local `snapshot()` function checks five post-run conditions against `expected.json`. It compares status, ticket count, cumulative creation count, payload and approval scope. It also records the session event sequence. The reproduction driver checks child exit codes. Neither step archives a general before-and-after comparison. To examine a disputed write, retain the two database states at the interruption and compare them with the resumed state. Chapter 37 demonstrates such a comparison for the post-commit interruption.

To localize cross-environment variation, first repeat the run in an independent empty directory with identical assets to rule out residual state, then substitute one dependency or configuration item at a time and archive the earliest step producing a database state diff alongside its resolved environment manifest.

## 36.2 Repository and module boundaries

### 36.2.1 Reading responsibilities from the directory structure

The shared core lives in `examples/ch36/src/book_reference/`. `contracts.py` defines tasks, proposals, policy decisions, and approval scope. `adapters.py` supplies the fixed model and controlled clock. `storage.py` implements client session storage and the local ticket service. `engine.py` coordinates these components, and `cli.py` handles manifests, content verification, outputs, and reproduction commands. `run.py` is a stable entry point to that core.

Tests are in `examples/ch37/tests/` and fixed behavior fixtures in `examples/ch37/fixtures/`. Tests invoke the shared core and independently read durable results using business requirements rather than maintaining a more permissive duplicate engine in the test tree.

Sharing helper logic between implementation and verification can hide defects in both places at once. Suppose a buggy edit drops `policy_version` from `payload_for()`: the engine writes a truncated `tickets.payload_json`, and if the test oracle also calls `payload_for()` to build its expected object, both sides omit the same field and every assertion still passes. Storing manually authored six-field literals in `expected.json` and reading raw SQLite rows directly breaks this common-mode blind spot.

```text
examples/
├── ch36/
│   ├── run.py / run_study.py
│   ├── run_manifest.toml
│   ├── pyproject.toml / uv.lock / asset_inventory.json
│   ├── fixtures/                  # Policies, tasks, fixed proposals, and manual expectations
│   └── src/book_reference/        # Shared execution core
└── ch37/
    ├── fixtures/cases.jsonl        # 30 fixed behavior fixtures
    ├── tests/                     # Contract, integration, and local end-to-end tests
    └── regression_probe.py        # Controlled defect comparison
```

Both entry points use the same business logic. Fig. 36.1 shows where the extended implementation adds a persistent task board and separate worker processes.

![Module dependencies and independent tests for the shared reference implementation](../../images/ch36/fig-36-01-module-dependencies.svg)

<a id="fig-36-1"></a>

**Fig. 36.1** The baseline entry point and engineering extension share a business core. The baseline demonstrates sequential work and process recovery. The engineering extension adds a persistent task board and independent role processes

Direct dependencies toward stable contracts through a four-layer acyclic module hierarchy that forbids reverse imports and cycles. At layer 0, `contracts.py` imports no internal modules and owns `Rejected`, `SimulatedCrash`, deterministic `canonical` JSON encoding, SHA-256 `digest`, `validate_task`, `policy_decision`, immutable `Approval`, and `ReplyGate`.

At layer 1, `adapters.py` and `storage.py` depend only on `contracts.py` and stay independent of each other, encapsulating the model stand-in, controlled clock, and both SQLite stores. At layer 2, `engine.py` depends only on `contracts.py` and accepts store, service, model, and clock instances via dependency injection, importing neither `sqlite3` nor `tomllib` so control flow can be tested independently of storage drivers and config formats.

At layer 3, `cli.py` and `run.py` handle manifest parsing, inventory verification, output isolation, engine assembly, and independent `snapshot()` verification over fresh database connections. The asset inventory covers 38 files: 6 root configuration and entry files, 13 Python modules under `src/book_reference/`, and 19 fixtures and study inputs under `fixtures/`; `run_study.py` imports the same `book_reference` package without duplicating contracts or storage code.

The engine concerns itself only with proposals, prior operation state, and postcondition verification, while adapters translate external responses into contract outcomes preserving rejection, timeout, and unknown semantics. Keeping dependencies unidirectional ensures that substituting a model or database backend requires checking one explicit boundary instead of auditing every entry point.

### 36.2.2 Defining minimum input and explicit execution authorization

A basic task requires `schema_version`, `task_id`, `tenant`, `revision`, `assignment_epoch`, amount, domestic flag, receipt flag, and policy version. `validate_task` checks an exact nine-field allowlist, raising `Rejected` with stable reason codes on outdated versions, unknown keys, empty strings, or overlong identifiers. Using `type(value) is int` prevents Python booleans (`True` and `False`) from passing as amounts `1` or `0`, while enforcing `amount >= 0` and `revision` and `assignment_epoch >= 1`. Binding identity and revision prevents recovery from attaching a new task to stale session state.

In `adapters.py`, `propose(task)` supplies `message_id`, `task_id`, `revision` and `assignment_epoch`. The fixed response supplies `decision` and `evidence`. The resulting six fields form the proposal interface, which a replacement adapter must preserve.

`ReplyGate` checks the fields, types and task binding. An instance stores proposal digests by tenant, task ID and message ID. Within the same instance an identical duplicate returns `False` and a changed duplicate raises `reply_duplicate_conflict`. The local engine constructs a new instance for each fresh proposal. Deduplication across calls or processes would require a shared record. The engine independently computes the policy decision and checks for the versioned references to clauses 1 and 2. It rejects a disagreement or missing reference with `proposal_not_supported`. The presence of identifiers alone cannot establish support for a free-text claim.

The local driver constructs a separate immutable `Approval` grant binding tenant, the six-field `payload_for` digest, expiration time, and permission flag. Before any new write, the service checks `approval_missing`, `approval_tenant`, `approval_scope`, and `approval_expired`, so a model claiming approval leaves the grant untouched. The trusted in-memory grant illustrates role separation without replacing production authentication and authorization services.

Consistent cross-process digest matching relies on shared canonical serialization. `canonical()` in `contracts.py` emits sorted-key compact UTF-8 JSON without ASCII escaping before `digest()` computes SHA-256. If client and server each called default `json.dumps()`, differing key order or whitespace would turn equivalent payloads into unequal byte strings, triggering spurious `approval_scope` or `idempotency_conflict` errors during valid recovery. Centralizing canonical encoding in the zero-dependency contract layer eliminates this serialization drift.

Keep task, operation, and run identity distinct. `task_id` identifies the business task and `operation_id` a logical action, while the output directory identifies a run record. Several runs during recovery can refer to one action. Replacing those identifiers on every start can break recovery and deduplication. Reusing an operation ID for a different intent can incorrectly suppress a new action.

### 36.2.3 The minimum execution path through business facts

Validate the task, accept and check the proposal, and persist an intent only if the policy permits the operation. The intent binds a payload and stable operation ID. Look it up in the ticket service. When a trusted lookup finds no prior effect and the remaining time and attempts allow, ask to create the ticket. Finally verify stored fields and approval digest before saving session state `completed`. Every unmet condition has a distinguishable rejection or waiting outcome.

The fictional policy limits applications to domestic expenses with valid receipts and amounts no greater than 500. Expenses exceeding 300 require separate supervisory approval. The base path returns `needs_approval` in that branch and has no process for acquiring supervisor approval. Before a new effect, the policy and the authorization for that write must both pass.

The following excerpt shows the critical ordering. Consult the source for the complete exception paths.

```python
store.transition(task, "pending", "intent_saved",
                         operation_id=operation_id, payload_json=payload_json)
ticket_id = service.lookup(task["tenant"], operation_id, payload)
if ticket_id is None:
    ticket_id = service.create(task["tenant"], operation_id,
                               payload, approval, clock.now_ms)
if service.verify(task["tenant"], ticket_id, payload):
    store.transition(task, "completed", "completed", ticket_id=ticket_id)
```

The excerpt shows durable intent, lookup before creation, and independent verification. The full implementation also covers budget, timeout, cancellation, and interruption. A missing row under the local `lookup` contract permits continued evaluation for creation. A lookup timeout leaves the answer unknown. On timeout, `Engine` keeps the task `pending` rather than issuing another write immediately.

In the full execution chain, `SessionStore.transition()` enforces an explicit transition table: `new` moves only to `new`, `pending`, `rejected`, or `cancelled`; `pending` moves only to `pending`, `completed`, `rejected`, or `cancelled`; and terminal states (`completed`, `rejected`, `cancelled`) may only append self-state events, rejecting any exit attempt with `terminal_session` or `state_transition`.

After `lookup` returns `None` and before calling `service.create`, `Engine.run()` checks two resource gates in fixed order: first `clock.now_ms >= deadline_ms`, which transitions the session to `rejected` while recording event `deadline_reached` (`reason="deadline"`), and then `attempts >= max_attempts`, which transitions to `rejected` while recording event `budget_reached` (`reason="attempt_budget"`). Only when both gates pass does it commit `attempts + 1` and `action_requested` in a local transaction before issuing the create call, ensuring lost replies or timeouts cannot bypass the attempt cap.

Four fault hooks distinguish the points at which execution can stop. On a fresh run, `before_send` raises `SimulatedCrash` after `intent_saved`, with `attempts=0` and an empty service database. The other three hooks take effect after commit. With `after_commit`, the engine crashes with `attempts=1` and a new process must recover the outcome. With `cancel_after_commit`, the engine cancels the session and checks the service immediately. With `response_lost`, it records `response_unknown` and calls `lookup()` again in the same process.

Comparing event orderings also separates policy rejection from post-commit interruption at a glance. On the nominal path, `PRJ-1` appends `session_created`, `proposal_accepted`, `intent_saved`, `action_requested`, `postcondition_verified`, and `completed`; `PRJ-2` inserts `research_verified` after `proposal_accepted`; and `PRJ-3` retains the `PRJ-2` verification step (`research_verified`) and adds `outcome_resolved` on resumption. By contrast, for amount 350, `policy_decision` returns `needs_approval`: if the proposal matches with `needs_approval` and complete clauses, the trace transitions from `proposal_accepted` to `rejected` (`reason="needs_approval"`); if an unupdated fixed proposal still proposes `eligible`, the engine rejects with `proposal_not_supported` first, and neither branch writes `intent_saved`, `action_requested`, or any `service.sqlite` row.

### 36.2.4 Narrow extensions for the three project entry points

PRJ-1 demonstrates proposals, policy checks, bounded writes, and independent verification. It supplies an original task and two policies so readers can inspect the result chain from scratch. A full project can extend this with the formal policy corpus, retrieval, and additional tools. PRJ-2 runs the exact same engine core while persisting an extra `research_verified` event after policy evaluation to show where research, execution, and verification checks sit in sequence.

PRJ-3 reuses the same task and ticket service: Phase 1 runs with `--fault after_commit` to raise `SimulatedCrash` after service commit and exit with status 42 before client completion, and Phase 2 starts a fresh process with `--resume` to reopen the durable session and finish recovery. Production concurrency, streaming interruptions, authentication, evaluation, observability, releases, and rollback require evidence beyond this local recovery slice.

Sharing one engine and storage contract across all three slices lets readers attribute behavioral changes directly to research verification or cross-process recovery instead of duplicated business code. Duplicating data, authorization, and service logic per project would confound too many variables. Retain the core contracts and acceptance criteria while replacing adapters, and test explicit version conversions whenever public fields diverge from `demo-1`.

The separate `run_study.py project2` path uses a persistent task board and independent role processes for 8 tasks, 24 role work items, and 3 eligible tickets. Placing sequential slices alongside this multi-process study separates single-process control logic from concurrent coordination boundaries: `PRJ-1–3` isolate proposal checking, approval scoping, and two-database crash recovery, whereas `project2` exposes task lease contention, out-of-order messages, and stale `assignment_epoch` rejections by `ReplyGate` over the same underlying ticket table and uniqueness constraint. Consult the two reports for their respective paths.

### 36.2.5 Separate stores preserve the inconsistency window

`session.sqlite` defines `sessions` and `events` tables holding task digests, stable operation IDs, saved payload snapshots, attempt counts, linked ticket IDs, and ordered client events. `service.sqlite` defines `tickets` and `service_events` tables storing ticket payloads, payload digests, approved digests, creation timestamps, and service-side events.

Inside `create()`, the service starts a `BEGIN IMMEDIATE` transaction to serialize local writers, then atomically performs idempotency lookup, all four `Approval` checks, ticket insertion under `UNIQUE(tenant, operation_id)`, and `created` event logging, rolling back on any exception. A repeat call with the same `(tenant, operation_id)` and matching payload digest logs a `replayed` event and returns the existing ticket ID, whereas a differing payload digest raises `idempotency_conflict`. The client persists its intent and events in its own local transaction, leaving the two SQLite files outside any shared distributed transaction.

Payload-digest comparison prevents silent corruption under key reuse with altered intent. Suppose `T-DEMO-01:1:create` has already created a ticket for amount 250, and an upstream defect changes the amount to 260 without bumping `revision` while reusing the same operation ID: `TicketService.lookup()` detects the `payload_digest` mismatch and raises `idempotency_conflict`, neither creating a second ticket for 260 nor misrepresenting the 250 ticket as the result of the 260 request.

That separation exposes the interval after service commit and before the client records the result. On restart, recover the operation ID and query the result without inferring that a pending client record means no effect.

The architecture also clarifies cancellation boundaries. Under `cancel_after_commit`, although the client moves to `cancelled` after the service commits, `_finish_cancelled()` queries the service by `operation_id` and records the committed ticket under `cancelled_outcome_checked`, or logs `cancelled_outcome_unknown` on lookup timeout for manual review. Cancellation blocks future writes without erasing committed tickets. The local uniqueness constraint does not by itself deliver distributed exactly-once semantics across replicas, regions, deletions, or key expiry, and rerunning a completed session returns its stored state rather than reverifying later external edits.

### 36.2.6 Replacing the model adapter

A live model adapter implements the same `propose(task)` contract, assembling the six-field dictionary (`message_id`, `task_id`, `revision`, `assignment_epoch`, `decision`, `evidence`) inside the adapter while explicitly handling malformed output, refusals, truncation, rate limits, and request timeouts. Record model ID, prompt version, output schema, decoding temperature, and token limits in the run record, and document potential provider-side drift whenever a vendor cannot pin model snapshots. After substitution, rerun the Chapter 37 contract and permission suites before adding live-task evaluation.

Three recurring live-model failure modes illustrate why the contract layer remains essential. First, a model may output valid JSON classifying an amount of 350 as `eligible` or omitting clause `#2`: because `policy_decision` returns `needs_approval` for 350, the engine rejects the proposal with `proposal_not_supported` before saving any write intent.

Second, a retry can reuse a `message_id` with a changed decision. The duplicate-message tests pass both proposals through one `ReplyGate`. A receiver that must detect changes across restarts needs durable message history. Third, a model can assert that a supervisor approved a request. Such text cannot change the `Approval` object that the local service checks before a new write.

Resource accounting must scale alongside the adapter. The baseline `max_attempts` parameter bounds only ticket creation attempts, leaving prompt and completion tokens, inference latency, and remote API fees unmeasured. Live integrations must add explicit token, monetary, and wall-clock budget vectors and define whether retries and multi-agent roles draw from a shared root budget.

Keep approval grants, database connections, and arbitrary script execution outside model construction. Use a fixed validated tool set and have the trusted runtime supply least-privilege credentials. Check task correctness independently of API success, and evaluate the live model separately from the stand-in.

Before promoting a live model adapter to active dispatch, run a shadow comparison across the frozen fixture suite alongside `FixedModel`. Recording decision agreement rate, `proposal_not_supported` rejection rate, malformed-output incidence, and response-latency percentiles establishes whether boundary risk is acceptable before exposing live writes to stochastic proposals.

### 36.2.7 Mapping concepts from earlier chapters to modules

From decision to action, the tool boundary in [Chapter 11](../part3/ch11_tool_discovery_calling.md) corresponds here to limited lookup, create, and internal postcondition verification methods. [Chapter 12](../part3/ch12_action_execution.md) corresponds to the service grant checks and postcondition. The model has no direct SQL access and cannot invoke unregistered tool operations, while `verify` is an internal engine-only check rather than a model-callable tool; adding a tool operation requires an explicit interface change.

From state to recovery, [Chapter 14](../part4/ch14_state_working_memory_context.md) distinguishes working state from long-term information. The session database saves intent and attempt count. [Chapter 22](../part6/ch22_orchestration_runtime.md) assigns steps to runtime orchestration, here expressed by a sequential `Engine`. [Chapter 23](../part6/ch23_sessions_events_state.md) maps to the sessions and events tables. Natural-language summaries explain traces alongside the structured fields that govern later actions.

From organization to evidence, [Chapter 18](../part5/ch18_multi_agent_roles.md) maps research, execution, and verification to distinct checks. `ReplyGate` locally checks the revisions and assignment epochs from [Chapter 19](../part5/ch19_multi_agent_communication.md). Identify producers, consumers, and their inputs before extending the protocol to durable messaging and takeover. A new role changes behavior only if it constrains inputs, permissions, or acceptance.

Use this mapping for systematic architecture review. First, trace every stated safety guarantee backward to an explicit function and constraint, such as mapping duplicate-creation prevention to `service.sqlite`'s uniqueness constraint and pre-create `lookup`; any unmapped guarantee signals either deferred design or an implementation gap.

Second, check for over-concentrated components: any module that simultaneously generates proposals, mints approvals, and declares completion violates separation of duties. Third, trace how each `Rejected` reason code propagates from lower boundaries to callers and persisted events so adapters cannot swallow errors or convert them into empty replies. Each module should document both the evidence it produces and how failures surface.

The two databases allow independent inspection. Session events and service events both store `sequence`, `kind` and `details_json`. Session rows also carry the tenant and task identifiers. Each database assigns its own sequence numbers. A smaller number in one log does not establish that its event preceded an event in the other. Use the persisted intent, operation identifier and recorded receipt to relate the two histories. A broader evaluation requires an explicit mapping from these records to the metrics in Chapters 26–28.

## 36.3 Configuration, data, and environment manifests

### 36.3.1 Project declaration, lock, and run manifest

`pyproject.toml` defines project metadata and dependency constraints. `uv.lock` records the resolution, and `run_manifest.toml` selects inputs, budget, and environmental conventions for a run. Each answers a distinct question: the project file bounds acceptable version ranges, the lockfile pins one resolved dependency graph, and the run manifest binds concrete tasks, policies, budgets, and expectations into a verifiable experiment input. The Python Packaging specification structures project and tool configuration. [2](#ref-36-2) An installable environment still needs tasks and expected results for evaluation.

The basic core has no third-party runtime dependencies. The declaration and lock document Python compatibility and the place for future dependency changes. The declaration allows Python 3.11 through 3.14, while this run manifest requires 3.12; their intersection defines the acceptance target, and the runtime logs observed patch and library versions into `resolved_manifest.json`. The local self-check used CPython 3.12.14 and SQLite 3.53.1 rather than whatever patch release a documentation page happens to display.

Before reading the TOML manifest, both `run_one()` and `reproduce()` in `cli.py` call `verify_inventory()`. This order distinguishes a change to a recorded file from an error in the manifest structure. It relies on an independently trusted copy of the inventory. A matching set of local files and digests does not by itself identify who distributed them.

Two different lockfiles serve different purposes. The project in `examples/ch36/` declares no external packages. Its `uv.lock` describes the local project and interpreter range. The repository root declares the documentation dependencies and a `test` extra that includes pytest. The root lockfile resolves those packages. Rebuilding only the chapter environment suffices to run the baseline, but does not install the test runner used in Chapter 37.

The reference implementation declares environment and dependency constraints in `pyproject.toml` and locks the resolved dependencies in `uv.lock`. Python 3.12 provides `tomllib` to read `run_manifest.toml`. Table 36.1 distinguishes conditions specified before execution from facts recorded during a run.

<a id="tab-36-1"></a>

**Table 36.1** Responsibilities of run manifest fields and result records. Example values come from the local baseline. The runtime records digests and the actual environment

| Object or field | Local form and meaning | Handling absence or change |
| --- | --- | --- |
| `schema_version`, `baseline_id` | `reference-demo-1`, `ch36-local-0.1` | Reject unsupported format, record a changed baseline separately |
| `projects` | Three available example entry points | CLI accepts allowlisted choices |
| `environment` | Python minor version, lock path, and standard-library mode | Resolve incompatibility in the environment before running |
| `inputs.task`, `inputs.policy` | Task and policy files | Require files within fixtures |
| `inputs.model_response`, `inputs.prompt` | Fixed proposal and prompt interface description | Record both versions. The stand-in does not run the prompt |
| `inputs.expected` | Manually specified fields and counts of effects | Review expected values independently whenever the rules change. Do not fill them in automatically from the output of the system under test. |
| `budget` | Attempt cap, deadline, controlled start time, and grant expiration | Reject invalid types or ordering |
| `asset_inventory.json` | SHA-256 for the raw bytes of listed assets | Refuse ordinary execution on missing files, extra code, or digest drift |
| `resolved_manifest.json` | Effective manifest, project, digests, and actual environment | Resume only with the original identity |
| State, events, and acceptance | Two SQLite databases, `events.json`, and `summary.json` | Retain underlying facts and failure reasons |

### 36.3.2 Input templates and resolved run records

The template specifies intended inputs and constraints. The resolved record describes what ran. For example, “Python 3.12” expands to a patch version, SQLite version, and operating system. Record the digest of the file found at a template path. Together these layers reveal changed content at the same path or a different installation under the same constraint.

The local baseline excludes arbitrary environment overrides. The CLI selects project, output path, resume, and an explicit example fault point. The manifest controls policy, inputs, time, and budget. This reduces implicit inputs at the cost of ad hoc overrides.

In multi-environment production deployments where layered configuration is required, publish a four-level configuration precedence scheme followed by a frozen, validated snapshot: first, compiled schema defaults; second, the versioned base manifest; third, deployment-environment profiles such as staging or production resource caps; and fourth, explicit CLI or orchestrator run overrides. Once startup validation passes, freeze the effective values and their originating layers into an immutable resolved snapshot.

Layered configuration remains safe only when parameters are separated into operational settings and identity-bearing experimental settings. Output directories and log verbosity generally leave business semantics intact. Policy versions, task payloads, retry caps, clock start times, approval deadlines, and concurrency settings that can affect ordering or throttling alter execution paths or experimental identity: overriding any of them from a higher layer must mint a new baseline identifier rather than resuming an existing session. Here, resume compares the full `identity` tuple (project, manifest, and asset digests) and rejects any mismatch with `resume_baseline_conflict`.

In a system implementing this extension, a staging profile might raise `max_attempts` from 2 to 3. The resolved entry should record both the value 3 and its origin. The local runner has no such profile or command-line override. To examine the effect of a changed attempt limit in the local example, treat the changed configuration as a separate baseline and start from a new output directory.

For a fresh run, `prepare_output()` writes three records to `resolved_manifest.json`. The `identity` record contains the manifest, asset digests and selected project. The `environment` record describes the runtime, host, timestamp and Git revision when available. The `approval_source` entry identifies the trusted local grant fixture. On resume, the runner compares the identity record. An environment difference alone is not a mismatch in this comparison.

The clock also belongs to the configuration. With `approval_expires_at_ms=4000` and `deadline_ms=5000`, a fresh, eligible request at controlled time 4500 passes the engine’s deadline check but fails the service’s approval check with `approval_expired`. At time 5000 the engine stops before requesting a new write. Both thresholds use the same simulated clock. Substituting a Unix timestamp in just one component would invalidate the comparison.

When new conditions are genuinely needed, start a new baseline and run while retaining the earlier report as evidence of the original conditions. The budget excerpt governs attempts and controlled time. `max_attempts` caps attempts. A model integration must add its own token or billing measures and hard caps, including whether roles share a root budget.

```toml
[budget]
max_attempts = 2
deadline_ms = 5000
clock_start_ms = 1000
approval_expires_at_ms = 4000
```

The parser verifies types and ordering (`clock_start_ms < approval_expires_at_ms <= deadline_ms`) before execution begins. Interpret every value inside a single clock domain, and define monotonic clocks, fixed deadlines, and restart conversions explicitly before testing a live runtime.

A reviewer first identifies the inputs used and then checks the effects of the run. Fig. 36.2 links the first question to the asset inventory and the second to the execution records.

![Version lineage for code, configuration, data, and results](../../images/ch36/fig-36-02-version-lineage.svg)

<a id="fig-36-2"></a>

**Fig. 36.2** Locate inputs through the release commit and inventory, then check business facts against persistent state, events, and summary. Content digests detect drift

SLSA describes provenance as verifiable information about where, when, and how a software artifact was produced. [3](#ref-36-3) The local JSON reports help trace artifacts and the processes that produced them. They do not establish compliance with any SLSA level. Git commits, digests, timestamps, and review serve different purposes. Trusted distribution also needs signatures and verification provided by the release process.

### 36.3.3 Making input limitations visible in a data card

The `fixtures/` directory contains the policy, base task, fixed proposal, prompt interface notes, manually specified expectations, and a data card. The card documents the version, license, construction method, and scope of the inputs. `fixtures/task.json` fixes tenant `course`, task ID `T-DEMO-01`, revision 1, assignment epoch 1, and `amount=250`, sharing the same dimensionless integer scale as policy `P20-A@2.0`'s threshold of 300 and limit of 500. The `demo-1` fixture specifies no currency or monetary unit from which to infer a real amount. Tickets are local SQLite records with no live user accounts or payment connections.

The service payload is a projection of the task. `payload_for()` selects `task_id`, `revision`, `amount`, `domestic`, `receipt_valid` and `policy_version`. These are the six fields in the expected payload. The schema version and assignment epoch are checked outside this payload. The tenant participates separately in the session key `(tenant, task_id)`, the ticket uniqueness constraint on `(tenant, operation_id)` and the approval. Comparing the payload alone therefore cannot verify tenant isolation.

Holding the policy version fixed, `policy_decision` partitions amounts into three regions: up to `supervisor_threshold` (300) returns `eligible` for the baseline write path; 301 through `amount_limit` (500) returns `needs_approval` requiring separate supervisor authorization; and above 500, or any false `domestic` or `receipt_valid` flag, returns `ineligible`. Additional authorization could allow a request in the middle range to proceed, whereas this minimal implementation handles only requests needing no supervisor sign-off.

A manually written `expected.json` specifies final state, ticket count, `created` event count, and target fields independently of engine execution. Revise expectations and add boundary fixtures after reviewing a policy change; copying engine outputs into the answer key would allow an implementation defect to define correctness. The verifier also confirms that stored `approved_digest` equals the canonical digest of the expected payload, binding outcome records directly to authorization scope.

The fixed response is versioned data. Changing `decision` or removing evidence can change a control path, so verify its digest. The stand-in does not execute the prompt. Retain the prompt file as documentation of the future interface. Actual model runs need separate records of inputs, replies, and evaluation.

### 36.3.4 Using content digests to locate drift, including line endings

The inventory covers `.gitattributes`, entry points `run.py` and `run_study.py`, project declaration, lock, run manifest, all Python files under `src/`, and all files under `fixtures/`. It excludes itself, virtual environments, caches, and outputs. At startup, `verify_inventory()` re-enumerates the exact same set, so even dropping an untracked debug `.py` file inside `src/` triggers `asset_drift`. SHA-256 identifies the exact distributed bytes.

Line endings affect the digest. Suppose a fixture with 50 LF line endings is checked out on Windows under `core.autocrlf=true` without a `.gitattributes` LF rule: converting each LF to CRLF adds 50 bytes, changing its SHA-256 and triggering startup rejection even though JSON parsing still succeeds. The example pins LF in a local `.gitattributes` and includes it in the inventory. Define the relevant layer for Unicode normalization, encoding, and compression in advance.

Using raw-byte SHA-256 instead of AST or canonical-JSON hashes is deliberate because the tracked closure mixes Python source files, TOML manifests, Markdown data cards, plain-text prompts, and lockfiles. One format-agnostic byte hash covers all 38 files uniformly without maintaining separate, divergence-prone normalizers for every file type.

Matching digests establish content consistency with a chosen baseline. Excluding `asset_inventory.json` itself and output directories avoids a circular self-hash while still binding all 38 runtime files; the inventory file itself is anchored by a controlled Git commit or external release signature. A match against an altered baseline says nothing about who produced it, so obtain the baseline from a trusted source and handle signing, provenance verification, and access control through the release process.

### 36.3.5 Locking dependencies and rebuilding virtual environments

Virtual environments isolate packages for an interpreter. Python documents that they are generally nonportable and should be recreated from declarations at the target path. [4](#ref-36-4) Rebuild from the lock and record actual interpreter and SQLite versions instead of copying `.venv`.

`uv sync --locked` checks the lock against the project metadata and fails if the lock needs an update. The `--frozen` option omits the freshness check [5](#ref-36-5). Suppose a maintainer raises a dependency’s lower bound in `pyproject.toml` beyond the version in the lock. A frozen installation can still use that version. The acceptance command uses `--locked` to surface the conflict before installation. Resolving dependencies is then a separate maintenance decision.

The lock file does not capture every detail of the platform, system libraries, or hardware. Even with zero third-party packages, bundled SQLite versions vary across CPython builds (for example from 3.45 to 3.53.1), affecting lock error messages, JSON functions, or query plans; path handling, file locking, and clock precision also vary by platform. Recording both interpreter and SQLite versions helps diagnose cross-host differences.

When rebuilding on air-gapped or restricted hosts, keep installation-time network provenance separate from runtime zero-network execution. Pre-stage trusted CPython 3.12 builds and locked test-dependency caches with verified cache hashes; once execution starts, the baseline calls only the Python standard library and local fixtures with zero outbound requests. The baseline requires no GPU, and any live model or vector index adding system dependencies must document them separately.

### 36.3.6 Secret inputs through trusted boundaries

The basic path needs no API key and does not enumerate or store the user's environment. Unknown fields are rejected, and tests use a fixed dummy value to exercise rejection of an extra `api_key`. A future live adapter can obtain secrets from a trusted credential system. Preserve references or scopes in the run record while keeping the secrets elsewhere.

OWASP discusses centralized storage, rotation, audit, and lifecycle controls. [6](#ref-36-6) Audit which identities used which permissions under what conditions. Leakage frequently occurs through four secondary channels: unredacted exception tracebacks, `resolved_manifest.json` capturing startup environments, `events.json` logging request details, and SQLite `details_json` columns. When integrating external credential systems, record only `credential_ref` and `permission_scope` in manifests and enforce uniform redaction across all four channels.

Reproducible configuration can specify how to authenticate and which permissions and credential sources are required while allowing each operator to use their own authorization. Engineering pipelines should prohibit three common shortcuts: dumping `os.environ` into diagnostic reports, logging raw authorization headers inside `service_events`, and embedding personal keys inside `run_manifest.toml`. A task that requires an author's private account or undocumented manual steps has prerequisites outside the no-key baseline.

### 36.3.7 Validating structure and meaning during configuration parsing

Valid TOML can specify `max_attempts = 0`, start after the deadline or name a directory in place of a file. In `load_manifest()`, `exact_fields` checks the six top-level keys and the fields in each nested section. The loader also checks that every input resolves to a file under `fixtures`. Budget values must be nonnegative integers, excluding booleans. The bounds are `1 <= max_attempts <= 10` and `clock_start_ms < approval_expires_at_ms <= deadline_ms`. All these checks precede any business write.

Allowlist validation can affect compatibility. A tolerant consumer might ignore a new optional field, while this parser rejects it. Document which versions interoperate, raise the schema version as needed, and supply conversions. Explicit rejection prevents ignored fields from looking like active safeguards.

Resolve paths relative to the asset package root `ROOT` via `Path(__file__).resolve().parents[2]` rather than the current working directory. Each manifest input path is resolved and checked with `is_relative_to(fixtures)`, blocking CWD drift, external paths, traversal patterns such as `../outside.json`, and symlinks pointing outside the package; `prepare_output()` likewise rejects output directories placed inside `ROOT`, `src/`, or `fixtures/`.

That output-path guard is essential. Without output-path and non-empty-directory guards, accidentally running with `--output examples/ch36/fixtures` or `examples/ch36/src` would place generated `resolved_manifest.json` and SQLite databases inside `asset_inventory.json`'s recursive scan scope, causing subsequent runs to fail continuously with `asset_drift`, while writing into the package root similarly pollutes the workspace layout. Blocking unsafe output paths before writing any file protects the controlled baseline from accidental contamination.

Separate running from maintenance. Choosing a project and a new output path is ordinary use. Policy, budget, or expected-value edits change conditions. Updating the inventory accepts a new baseline. Distinct entry points leave changes to the experiment reviewable and keep failures explainable.

## 36.4 From a clean checkout to a reproducible run

### 36.4.1 Establishing provenance and prerequisites

Get the source at the chosen release commit and check the inventory. `git archive` reads the specified commit's tree, so uncommitted edits are outside that archive. By contrast, running directly inside a dirty working tree lets uncommitted edits or untracked modules alter execution; `provenance()` therefore records both `git_head` and `asset_inventory.json` explicitly, reminding reviewers that a commit SHA alone does not establish exact working-tree bytes without per-file digest checks. [7](#ref-36-7)

A Git revision alone does not describe an uncommitted edit. If a local change to `engine.py` leaves the inventory untouched, startup rejects it with `asset_drift`. After an explicit reseal, the local files can match the new inventory even if neither has been committed. To let a colleague recover the same inputs, supply the revision containing both changes and retain the inventory recorded at execution.

In a disciplined clean-room verification sequence, the reproducer exports the target commit with `git archive` into a fresh temporary directory and records the exported commit SHA separately, since an archive tree omits `.git` and `provenance()` therefore records `git_head` as null inside it. The operator then logs the `uv` version, Python patch release, and `sqlite3.sqlite_version`, and completes `uv sync --locked` plus inventory validation before creating any output directory. Halting immediately if any preflight step fails prevents half-populated directories under `outputs/` and ensures every archived report starts from a preflight-verified baseline.

Use a fresh output directory to avoid prior databases and caches. Record the actual interpreter and distinguish same-machine from cross-machine evidence in the environment matrix.

Install uv and Python 3.12. Obtaining the interpreter or root project test dependencies may require network access. The run itself uses only local fixtures and the standard library, with no model or external ticket-service requests. In a restricted environment, prepare a trusted interpreter and cache and record their provenance. Table 36.2 records environment setup and verification of business outcomes separately so that discrepancies can be traced.

<a id="tab-36-2"></a>

**Table 36.2** Checklist for reproduction in a clean environment. Record actual evidence and identify the operator on each run

| Checkpoint | Acceptance condition | Evidence to retain |
| --- | --- | --- |
| Source provenance | Specified release tree and its matching inventory | Revision, asset inventory, and differences |
| Environment reconstruction | Rebuild without an old `.venv` using the declared versions | Python, uv, SQLite, and operating system |
| Dependencies | `uv sync --locked` succeeds | Installation command and any errors |
| Inputs | Required fixtures are present and match digests | Input paths and per-file digests |
| Effective configuration | Overrides are known and effective values recorded | `resolved_manifest.json` |
| Isolated output | New or empty directory with no reused tickets | Run directory |
| Three entry points | Baseline, role verification, and cross-process recovery pass | Project reports and process exit codes |
| Business acceptance | One target ticket and one creation event, matching fields and approval scope | Databases, events, and independent check results |
| Failure diagnosis | Drift and conflicting identities are rejected with reasons | Failure logs and repair explanation |
| Independent reproduction | Another student follows the published steps | Operator, date, environment, and acknowledgment |

### 36.4.2 Producing inspectable results with the same commands

Run from the repository root. Use a new or empty `outputs/ch36-first` directory and choose another name on a rerun to preserve the initial results.

```powershell
uv sync --project examples/ch36 --python 3.12 --locked
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run.py reproduce --output outputs/ch36-first
```

The final line should be `{"passed": true, "project_slices": 3}`. The driver launches each slice as an independent child process and records every command, return code, and standard output in `reproduction.json`. PRJ-1 and PRJ-2 each run once and must exit 0. PRJ-3 runs in two phases: Phase 1 invokes `--fault after_commit` to interrupt after service commit and exit with 42, and Phase 2 starts a fresh process with `--resume` to finish recovery and exit 0.

The expected child exit codes in order are 0, 0, 42 and 0. The third code signals the requested interruption after the service commit. If that child exits normally, the driver rejects the run. A normal exit on the final child means that the resumed snapshot passed the five checks. The top-level result follows from these exit codes. A claim about the exact recovery sequence requires examining the event records as well.

Each project output directory contains `resolved_manifest.json`, both SQLite databases, `events.json`, and `summary.json`. Rather than reusing in-memory engine objects, `snapshot()` opens fresh SQLite connections directly to `service.sqlite` and `session.sqlite` and evaluates five Boolean checks: `status` (terminal session status), `ticket_count`, `created_event_count`, `payload` (stored field equality), and `approved_scope` (`approved_digest` matching the expected payload digest).

Start review with `oracle_passed` in `summary.json`, then inspect all five checks alongside raw database rows. A terminal pass line without durable databases and event logs cannot complete reproduction acceptance. Persisting execution traces and independent checks side by side lets reviewers trace any summary figure back to underlying SQLite rows.

<a id="local-study-entry"></a>

To run the extended comparison, use Python 3.12 from the repository root with a destination that does not yet exist.

```powershell
python examples/ch36/run_study.py experiments --output outputs/ch19-first
```

This runs the local comparisons for Chapters 19–21 in sequence. The Chapter 19 records are in `outputs/ch19-first/ch19/report.json`. The Chapter 20 and 21 records are in the sibling `ch20` and `ch21` directories.

### 36.4.3 Comparing business invariants

All three slices should finish `completed` with one ticket, one `created` event, amount 250, policy `P20-A@2.0`, other fields matching manual expectations, and an approval digest bound to the payload. PRJ-2 also requires `research_verified`. PRJ-3 must record `outcome_resolved` on resume with the original operation ID.

Each of the five checks in `snapshot()` guards an independent failure mode. Omitting `created_event_count` would let a delete-and-recreate sequence with 2 creations hide behind a surviving ticket count of 1. Omitting `approved_scope` would miss a ticket with valid fields written under a mismatched approval digest. Omitting `status` would accept a committed ticket whose client session remained `pending`, while omitting `payload` or `ticket_count` would hide field tampering or duplicate tickets. All five must hold for `oracle_passed` to become true.

UTC timestamps, platform strings, full host paths, and SQLite page layouts can differ while acceptance passes. Byte-for-byte reproduction would require controlling serialization, times, and layout. A changed amount, tenant, ticket count, `created` event count, or missing `research_verified` or `outcome_resolved` event cannot be dismissed as formatting variance.

The archived run in `examples/ch36/reports/` used CPython 3.12.14, SQLite 3.53.1 and uv 0.12.8. Each of its three resolved manifests lists 17 assets. The expanded inventory in this edition lists 38, including inputs for the separate studies. Matching business summaries across these versions does not establish identical inputs. Record the inventory from the run being reported and start the new baseline in an empty directory.

Readers can verify the drift barrier with a quick drill: edit `supervisor_threshold` once inside a disposable copy of the policy file and rerun the reproduction command. Startup fails immediately with `asset_drift` and a non-zero exit code without touching either database. Compare the drifted file against the inventory first: restore an accidental edit, or update expectations, boundary tests, and the sealed baseline after review if the policy rule intentionally changed.

### 36.4.4 Diagnosing the first boundary that failed

Diagnose failures along the execution timeline starting at the earliest broken boundary. Preflight checks cover inventory, interpreter, and dependencies: for `asset_drift`, compare source, configuration, and fixture digests before any inventory update; for `python_minor`, switch to Python 3.12; if the lock disagrees with project metadata, distinguish an omitted relock from a deliberate dependency upgrade. Formalize a new baseline only after the change is understood and tested.

`output_path` protects the project root, its ancestors and the `src` and `fixtures` trees. For a fresh run, `output_not_empty` identifies an existing path that is not an empty directory. On resumption, `resume_missing_state` identifies a missing manifest or database, and `resume_baseline_conflict` a change in the original run identity. At session load, `session_task_conflict` means that the same tenant and task ID now identify a different task digest.

During execution, if a client stays `pending`, inspect `events.json` for event kinds paired with detail `reason` codes: inquiry timeouts record `outcome_unknown` with `reason="lookup_timeout"`, create timeouts or lost replies record `response_unknown` with `reason="response_timeout"` or `reason="response_lost"`, and failed postcondition checks record `verification_pending` with `reason="postcondition_unknown"`. The service's durable records distinguish an unexecuted request from one that committed without a reply. When inquiry is unavailable, preserve the unknown state, avoid further side effects, and hand off.

Specifically, the `verification_pending` event with `reason="postcondition_unknown"` reflects a failed `service.verify()` check. That check reads `payload_json` and `approved_digest` directly from `tickets` and returns true only when the deserialized payload matches the expected payload and `approved_digest` equals its canonical digest. If the service truncates a field without raising an error or stores a mismatched approval digest, `Engine.run()` logs `verification_pending` and keeps the session `pending` instead of marking it `completed` based on a returned ticket ID.

It is also useful to contrast `response_lost` with `after_commit`. Under `response_lost`, the same process records `response_unknown` and immediately runs a follow-up `service.lookup()` to close the loop without crossing a process boundary or reloading manifest identity. Under `after_commit`, the client exits so Phase 2 must first pass `prepare_output()`'s `resolved_manifest.json` identity check before resuming. Separating in-process packet loss from cross-process crash recovery tests both boundaries independently.

The local authoritative lookup is a SQLite read. A live service may have eventual consistency, caching, or query permissions. On substitution, verify the meaning of “not found” under the new service before using the local recovery rule.

### 36.4.5 Reading the post-commit recovery report

Comparing database snapshots across the two phases of PRJ-3 makes every step of cross-process recovery concrete. The persisted operation ID is `T-DEMO-01:1:create`. After Phase 1 interrupts, `session.sqlite` shows `status='pending'`, `attempts=1`, and `ticket_id=None`, with `events` containing `session_created`, `proposal_accepted`, `research_verified`, `intent_saved`, and `action_requested`. At the same moment, `service.sqlite` already holds one ticket row for amount 250 and one `created` row in `service_events`. The client process exited while the business effect was already durable in the other database.

Phase 2 verifies the original manifest identity in `resolved_manifest.json`, reopens the session, sees persisted `payload_json`, and skips model proposal and policy re-evaluation. It calls `service.lookup()` with the same tenant, operation ID, and payload, finds the existing ticket, and appends `outcome_resolved`. Because lookup succeeds before `create()` is invoked, `service.sqlite` gains neither a second ticket nor a `replayed` event. After `service.verify()` confirms fields and approval digest, the session records `postcondition_verified` and `completed`, binds `ticket_id`, and leaves `attempts` at 1.

One recovery test gives the second engine a fresh `FixedModel` whose proposed decision would be `ineligible`. After resumption the new adapter’s call count is zero, and the session still carries the original payload and operation ID. A separate database read finds the original creation event and no replay event. This checks that the client reconciles the persisted operation even if a fresh proposal would differ. It does not test sampling behavior of a live model.

Two recovery-failure branches are equally instructive during post-mortem analysis. If a cleanup script accidentally deletes `resolved_manifest.json` or either SQLite database between phases, Phase 2 halts in `prepare_output()` with `resume_missing_state` rather than recreating a ticket without its ledger.

If a maintainer edits `policy.json` or `engine.py` after the crash without resealing, startup fails first in `verify_inventory()` with `asset_drift`; `resume_baseline_conflict` fires once a newly resealed baseline passes content integrity checks yet mismatches the persisted session identity in `resolved_manifest.json`, preventing two incompatible code versions from executing inside one half-committed session.

If the service has two tickets, check whether the operation ID changed between attempts or the uniqueness constraint failed. If there is one ticket and the client remains incomplete, inspect lookup, payload comparison, and approval binding. These conditions direct the diagnosis.

The raw output retains sequence numbers and necessary event details. `summary.json` contains the acceptance fields with evidence in the corresponding databases and `events.json`. If redacting or reducing attachments, preserve stable links and content identity and document the affected fields.

### 36.4.6 Recording actual checks in the environment matrix

Interpreter compatibility and verification on an operating system are distinct. The reported run used Windows, CPython 3.12.14, and SQLite 3.53.1. The workflow specifies Ubuntu and Python 3.12. The reported self-check included no remote run. Record commands and evidence separately for each operating system, patch version, and service combination.

Paths, encodings, and file handles often expose platform differences first. The example uses UTF-8 for files, pins LF for assets, and closes SQLite connections after tests. The commands need no personal credentials or copied user configuration. If a terminal renders Chinese incorrectly, check encoding and original bytes independently. Digests still need to match.

Three cross-platform details require explicit handling across Windows and Linux. First, path normalization: `current_assets()` formats every inventory key with `relative_to(root).as_posix()`, preventing Windows backslashes from mismatching Linux forward-slash manifests. Second, handle cleanup: Windows locks database files and blocks temporary directory removal whenever any `sqlite3.Connection` stays open, so `run_one()` closes both `store` and `service` inside a `finally` block. Third, decoupling terminal code pages from UTF-8 file I/O keeps JSON serialization and SHA-256 digests platform-independent.

Expand the matrix according to the intended audience. A single-machine, no-key claim can be checked on the published platforms. Containers, queue workers, or tenants require corresponding startup, state, and authorization tests. Each verified row in the matrix should record operating system, CPU architecture, Python patch version, SQLite version, `uv` version, commit SHA, inventory match status, reproduction exit code, and operator identity, leaving every untested combination explicitly marked as unverified.

Distinguish preflight input failures from failed business acceptance. Policy digest drift is a preflight error. Two directory rules pair together: baseline reproduction requires a fresh empty directory guarded by `output_not_empty`, whereas verifying post-commit recovery requires preserving both interrupted SQLite databases, the operation ID, and `resolved_manifest.json` so the link to the original ticket stays intact.

## 36.5 Change governance and maintenance

### 36.5.1 Reviewing four kinds of changes

Source changes affect ordering and failure handling. Configuration changes affect resources, tools, and permissions. Data changes affect the evidence for judgments. Dependency changes affect parsing or execution. Even a single changed line can alter a result. Explain the affected behaviors and preserved invariants with matching artifacts: behavior test diffs for source edits, merged manifest diffs for config edits, data-card and expectation reviews for data edits, and lockfile diffs plus rebuild logs for dependency updates.

With the supervisor threshold lowered from 300 to 200, `policy_decision` returns `needs_approval` for the baseline amount of 250. A matching proposal leads to rejection with `needs_approval`. The old `eligible` proposal instead fails the agreement check with `proposal_not_supported`. Both paths reduce the ticket count from 1 to 0. The change calls for a deliberate revision to the expectation or the example task and boundary checks at 200 and 201. Copying a run into `expected.json` alone obscures whether the rule changed or the result is wrong.

Routine maintenance also distinguishes additive test expansion from breaking baseline edits. Appending a boundary case to `examples/ch37/fixtures/cases.jsonl` leaves the 38 core assets of `ch36-local-0.1` untouched and preserves existing reproduction baselines, whereas editing `examples/ch36/fixtures/policy.json` or `contracts.py` allowlists requires bumping `baseline_id`, updating `expected.json`, and sealing a new inventory.

Avoid bundling multiple change categories into a single unpartitioned commit. If one commit upgrades the Python patch release, lowers `supervisor_threshold` from 300 to 200, and edits a timeout branch in `engine.py` at the same time, a failing reproduction cannot be attributed cleanly to interpreter drift, policy revision, or a code defect. Separating dependency upgrades, configuration changes, and source edits into independently verified units keeps every regression attributable to a single cause.

Figure colors and manuscript wording generally lie outside the runtime inventory. Publish exactly which assets are covered. Matching the listed content leaves manuscript, formal team data, and deployment configuration outside this local lock. Fig. 36.3 shows how to trace a discrepancy to its source and when the baseline may be updated.

![Review process for configuration overrides and baseline changes](../../images/ch36/fig-36-03-configuration-review-en.svg)

<a id="fig-36-3"></a>

**Fig. 36.3** Configuration and change review. The local entry point uses no implicit environment overrides. It saves effective identity after verifying configuration and content. After locating and testing a change, a maintainer explicitly updates the inventory. The dashed path returns to reproduction with the new baseline. Original illustration

### 36.5.2 Version numbers as compatibility information

SemVer distinguishes major, minor, and patch releases by compatibility of a public API. [8](#ref-36-8) First define what is public, which may include task fields, message schemas, manifests, actions, and result semantics. A version bump from 0.1 to 0.2 alone cannot settle which consumers still work.

The example distinguishes task schema `demo-1`, manifest schema `reference-demo-1`, and asset baseline `ch36-local-0.1`. A fixture or source revision may preserve the task schema. Conversely, a small field rename can break every consumer. Record schema and behavioral changes explicitly.

Maintainers follow a three-tier rule to decide which identifier to bump. Fixing an internal bug in `engine.py` without changing schemas keeps `demo-1` and `reference-demo-1` intact while bumping `baseline_id` and resealing the inventory. Adding a required budget key to `run_manifest.toml` increments the manifest schema to `reference-demo-2` alongside `baseline_id`. Adding or removing a required task field increments the task schema to `demo-2` and requires an explicit session migration path.

Handle saved state conservatively. Suppose an older release created ticket `T-DEMO-01:1:create` under `task_id:revision:create`, and a buggy new release bypasses baseline compatibility checks and recomputes `operation_id` as `tenant:task_id:revision:create` instead of reading the persisted value from `session.sqlite`: lookup misses the existing ticket and creates a duplicate using a different key that does not conflict with the existing unique entry.

Compatibility depends on both the stored schema and how readers access it. Adding a nullable column can still break a positional insert or a consumer expecting a fixed number of columns. Changing the JSON encoding can alter a digest even when the business values agree. The local runner rejects changed assets before resumption, so it provides no migration evidence. A migration test must explicitly check the old task, the operation key, the stored payload and its approval under the intended compatibility rules.

### 36.5.3 Leaving reviewable maintenance evidence

Record the issue and expected behavior, change implementation or data, run relevant behavior tests, and check unchanged expectations. A regression test for a defect should fail with the defect and pass with the fix. In Chapter 37, `regression_probe.py` and the duplicate-write comparison operationalize this rule by running the suite against both controlled buggy variants and the fixed core, confirming that reintroduced defects actually break tests instead of passing tautological assertions.

Only an explicit maintenance invocation of `seal` recalculates the inventory. `run` and `reproduce` do not call it automatically. After review, regenerate and inspect the digest diff with the recorded reason.

```powershell
uv run --project examples/ch36 --python 3.12 python examples/ch36/run.py seal --reason reviewed-change-description
```

`seal` records a new baseline as a separate action. It does not verify human approval. Wiring automatic resealing into ordinary run scripts would absorb accidental file corruption into a fresh manifest on the first failure, defeating integrity checks.

A sound maintenance loop runs in fixed order: log the issue and expected behavior, edit controlled assets, run shared behavior tests, invoke `seal --reason` explicitly, execute `reproduce` into a fresh empty directory, and obtain reviewer sign-off on the digest diff. Define maintainer, reviewer, and handoff responsibilities and retain each person's actual record.

Reproduce in a fresh directory after updating, then run shared tests and documentation checks. After adding a real model, rerun the original no-key path so readers can independently verify the control logic. Record external requirements and costs for the integration separately.

### 36.5.4 Rolling back software and business effects

Checking out previous source leaves already-created tickets in place. Reverting configuration leaves database state in place. A rollback plan separates four layers (code, configuration, state schemas, and external side effects), identifying what can revert directly, what requires forward migration or read-only freezing, and what demands business compensation.

Suppose `v2` introduces a prefix for operation IDs and commits a ticket in `service.sqlite`. An unrelated incident forces a client rollback to `v1` while the task is still in flight. A faulty client skips the baseline identity check and reconstructs a legacy key instead of reading the saved `operation_id` from `session.sqlite`. Its lookup now misses the ticket. A second submission under the legacy key satisfies the uniqueness constraint and creates a duplicate. Safe recovery depends on persisted keys, compatible key resolution across versions or draining in-flight sessions before switching binaries.

Production rollbacks therefore follow a four-step drain protocol: pause new task intake to the outgoing release, wait for in-flight sessions to reach terminal states or explicit pause points, reconcile every in-flight operation ID against `service_events`, and only then switch binaries and configuration once cross-version key conflicts are ruled out.

This example stores local outputs for examination. Remove a disposable output only once it is no longer needed. A deployment exercise in Chapter 39 connects release version, recovery goals, business verification, and ownership to run identity and Chapter 37 tests, ensuring rollback restores both software binaries and historical authorization boundaries.

The same recovery run can support both persistence and avoiding a repeated write. Cite it as one shared trace when using it for both claims.

In Fig. 36.4a the service has recorded the creation under K, while the session still awaits a receipt. Both paths in Fig. 36.4b begin with that discrepancy. A miss for K′ tells the client nothing about the outcome under K. A uniqueness constraint can admit both keys for the same business intent. If the client cannot interpret the saved ID reliably, it must suspend recovery before issuing another write.

![The service has already stored ticket T under key K. The client recovers T by reading K from the session. In the hypothetical second path, an older client derives K′ and creates a duplicate ticket.](../../images/ch36/fig-36-04-saved-operation-id-en.svg)

<a id="fig-36-4"></a>

**Fig. 36.4** Recovery with a saved operation ID. (a) The service commits ticket T before the client saves its receipt. (b) Looking up K recovers T. In the hypothetical lower path, an older client reconstructs a different key K′ and creates a duplicate

### 36.5.5 Providing checkable materials for handoff

Environment maintainers can provide locks and manifest specifications, tool maintainers action and acceptance contracts, and runtime maintainers events, time, and recovery rules. The chapter must confirm the supplied components at their actual integration points. Check both producers and consumers against the same semantics.

Include schema version, field meanings, success and rejection examples, allowed transitions, and commands. Before integrating, a consumer should pass at least four minimal checks: one policy-compliant creation path, one threshold or authorization rejection path, one idempotent lookup-and-recovery path under identical operation ID and payload, and one lookup-timeout path preserving `pending`. Document any naming, authorization, or timing disagreement and the component responsible for resolution.

The local `demo-1` uses `(tenant, task_id)` as the session key and binds the entire task digest. Incrementing `revision` alone does not authorize resume in the existing session. Use a fresh task ID and output or migrate explicitly. A public version protocol must define revision branching, settlement of old actions, and the point when new approval takes effect. Test those choices.

Let independent operators retain their own reproduction records. The author can supply assets and explain expected evidence. `examples/ch36/reports/` serves solely as the author's self-check baseline: independent reproducers should generate their own `reproduction.json` and `summary.json` in a fresh output directory and compare projections rather than overwriting the baseline reports in place. If a run fails, keep its original conditions and before-and-after differences to distinguish ambiguous documentation, configuration mismatch, and defects.

Archiving raw outputs separately from their comparison projections allows later checks when acceptance rules tighten. For instance, if a review later adds checking that `approved_digest` matches the ticket payload, keeping `service.sqlite` and `events.json` lets reviewers recompute the projection retroactively, whereas a single equality flag can no longer recover discarded fields even when the original program version is known.

## Chapter summary

This chapter builds a reproducible baseline around a shared local ticket core linking task validation, fixed proposal checks, independent approval grants, two-database persistence, and independent acceptance. Architecturally, four unidirectional dependency layers isolate business contracts, adapters, and orchestration drivers; operationally, environment declarations, lockfiles, run manifests, and byte-level asset inventories pin code, dependencies, inputs, and configuration sources against implicit overrides and path drift.

At verification time, comparisons of pre-run and post-run SQLite state and event logs separate initial creation, cross-process recovery, and concealed recreation cleanly. The persistent-queue extension shares the same business core while maintaining its own task board and results. Chapter 37 builds independent tests and controlled defect probes on this baseline, and Chapters 38 and 39 integrate it into fault regression and deployment rollback gates.

## References

<a id="fn:r36-sandve"></a>
<a id="ref-36-1"></a>

[1] Sandve G K, Nekrutenko A, Taylor J, Hovig E (2013) Ten Simple Rules for Reproducible Computational Research. *PLoS Computational Biology* 9(10):e1003285. Rules 1, 6, and 9 cover process tracing, randomness records, and linking claims to results. [DOI:10.1371/journal.pcbi.1003285](https://doi.org/10.1371/journal.pcbi.1003285)

<a id="fn:r36-pyproject"></a>
<a id="ref-36-2"></a>

[2] Python Packaging Authority (n.d.) [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/). Accessed 11 November 2026. Project metadata, dependency, and tool configuration.

<a id="fn:r36-slsa"></a>
<a id="ref-36-3"></a>

[3] SLSA (n.d.) [Provenance, specification v1.2](https://slsa.dev/spec/v1.2/provenance). Accessed 11 November 2026. General definition of provenance.

<a id="fn:r36-venv"></a>
<a id="ref-36-4"></a>

[4] Python Software Foundation (n.d.) [venv — Creation of virtual environments, Python 3.12](https://docs.python.org/3.12/library/venv.html). Accessed 11 November 2026. Guidance on rebuilding nonportable environments.

<a id="fn:r36-uv"></a>
<a id="ref-36-5"></a>

[5] Astral (n.d.) [Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/). Accessed 11 November 2026. Lock validation, `--locked`, and `--frozen`.

<a id="fn:r36-owasp"></a>
<a id="ref-36-6"></a>

[6] OWASP (n.d.) [Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html). Accessed 11 November 2026. Secret management, audit, and lifecycle.

<a id="fn:r36-git"></a>
<a id="ref-36-7"></a>

[7] Git (n.d.) [git-archive documentation](https://git-scm.com/docs/git-archive). Accessed 11 November 2026. Archiving a specified tree.

<a id="fn:r36-semver"></a>
<a id="ref-36-8"></a>

[8] Preston-Werner T (n.d.) [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html). Accessed 11 November 2026. Major, minor, and patch releases and public API compatibility.
