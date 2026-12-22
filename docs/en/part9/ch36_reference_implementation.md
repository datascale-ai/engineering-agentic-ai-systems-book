# Chapter 36: Reference Implementation Architecture, Configuration, and Reproducible Environments

## Abstract

An agentic system's results depend on source code, dependencies, configuration, data, models, and external services. A commit ID or random seed alone can identify only part of a run. Starting with different results for one task on two machines, this chapter defines the modules of a shared reference implementation and distinguishes environment declarations, dependency locks, input manifests, and resolved run records. A local ticket assistant requiring no API keys demonstrates content verification, independent acceptance, interruption after commit, and recovery from persistent state. The chapter also covers configuration overrides, version compatibility, and change review. The implementation provides bounded slices of three capstone projects. Its checks run on the same machine and provide a baseline for separate verification of real model quality, cross-host reproducibility, and production operation.

## Keywords

Reference implementation · Reproducible environment · Run manifest · Configuration drift · Content digest · Dependency locking · Provenance · Independent acceptance

The code and data are in `examples/ch36/`, and the tests are in `examples/ch37/`. Code, original fixtures, and original figures use the repository's MIT license.

## 36.1 Configuration drift and different results for the same task

### 36.1.1 Two successful runs can be different experiments

An enterprise policy assistant receives an expense request for 250. Developer A uses `P20-A@2.0`, under which a domestic claim with a valid receipt and amount up to 300 can enter the basic write flow. Developer B still has an older policy and has changed the default retry allowance from 2 to 5. They run the same script and see “completed.” A later check shows differences in the decision inputs, call limits, and output directories. B also read a ticket left by a previous run.

This constructed case illustrates common drift. Identical filenames and commands can hide different inputs. A script can resolve data relative to the current directory, let environment variables override configuration, download the latest policy, or reuse an old output. Run records make it possible to trace differences to the algorithm, conditions, or residual state.

Define the reproducibility target first. On the basic path, the same application should create exactly one ticket with the required fields under a specified policy and approval scope, leaving inspectable state and events. Terminal output and SQLite bytes can vary while the target object, business fields, count of effects, and final state meet the same acceptance criteria. Latency or real-model quality studies need additional timing rules, tasks, and statistical methods.

### 36.1.2 The reference implementation as a checkable baseline

A **reference implementation** makes interfaces and required behaviors concrete so readers can run a baseline and compare it with alternatives. Specify input format, control flow, rejection conditions, and independent checks. A small example can fulfill this purpose if its claimed paths run with the supplied files and environment.

Reproducible computation requires tracing outcomes to the program version, inputs, parameters, and steps. Sandve et al. emphasize retaining process information and linking written claims to particular results. [1](#ref-36-1) For agents, also record model configuration, knowledge version, tool semantics, and external state. Those can change with no source edit. The chapter fixes the local factors it controls and identifies the evidence needed for other parts.

A seed controls only the designated random source. Remote models, external databases, hardware, and numerical libraries can still differ. The fixed stand-in here reduces model variability so readers can focus on configuration, state, and recovery. Its fixed responses measure control behavior. Real-model accuracy and reasoning require separate evaluation.

Chapter 37 checks the results with independent assertions. Chapters 38 and 39 connect the checks to fault regression and release gates.

## 36.2 Repository and module boundaries

### 36.2.1 Reading responsibilities from the directory structure

The shared core lives in `examples/ch36/src/book_reference/`. `contracts.py` defines tasks, proposals, policy decisions, and approval scope. `adapters.py` supplies the fixed model and controlled clock. `storage.py` implements client session storage and the local ticket service. `engine.py` coordinates these components, and `cli.py` handles manifests, content verification, outputs, and reproduction commands. `run.py` is a stable entry point to that core.

Tests are in `examples/ch37/tests/` and fixed behavior fixtures in `examples/ch37/fixtures/`. Tests invoke the shared core and independently read durable results using business requirements. Separate directories alone are insufficient. If implementation and verification use the same erroneous field mapping, both can be wrong while the tests pass.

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

![Module dependencies and independent tests for the shared reference implementation](../../images/ch36/fig-36-01-module-dependencies.svg)

<a id="fig-36-1"></a>

**Figure 36.1** The baseline entry point and engineering extension share a business core. The baseline demonstrates sequential work and process recovery. The engineering extension adds a persistent task board and independent role processes.

Direct dependencies toward stable contracts. The engine needs the proposal, prior operation state, and verification result. An adapter translates external responses into the contract and preserves rejection, timeout, and unknown outcomes. This concentrates the checks for a replacement model or tool at one boundary.

### 36.2.2 Defining minimum input and explicit execution authorization

A basic task requires `schema_version`, `task_id`, `tenant`, `revision`, `assignment_epoch`, amount, domestic flag, receipt flag, and policy version. Validate against an allowlist and reject old versions, unknown fields, and wrong types. Use a strict integer check because Python booleans are integer subclasses. Bind identity and revision so a new task cannot attach to the old state during recovery.

The fixed model supplies `decision` and clause references, which are wrapped as a proposal for the current task. Execution checks task identity, revision, epoch, and message ID, then independently compares the judgment with deterministic policy rules. The presence of a clause reference is a minimum structure check. An actual system must verify that the cited evidence supports the claim.

The local driver constructs a separate `Approval` grant that binds tenant, target payload digest, expiration, and permission. The service checks those values before any new write. A model claim of approval leaves the grant untouched. The example uses a trusted object in memory to demonstrate role separation. Real deployments need their own authentication and authorization service.

Keep task, operation, and run identity distinct. `task_id` identifies the business task and `operation_id` a logical action, while the output directory identifies a run record. Several runs during recovery can refer to one action. Replacing those identifiers on every start can break recovery and deduplication. Reusing an operation ID for a different intent can incorrectly suppress a new action.

### 36.2.3 The minimum execution path through business facts

Validate the task, accept and check the proposal, and persist an intent only if the policy permits the operation. The intent binds a payload and stable operation ID. Look it up in the ticket service. When a trusted lookup finds no prior effect and the remaining time and attempts allow, ask to create the ticket. Finally verify stored fields and approval digest before saving session state `completed`. Every unmet condition has a distinguishable rejection or waiting outcome.

The fictional policy limits applications to domestic expenses with valid receipts and amounts no greater than 500. Above 300 requires separate supervisor approval. The base path returns `needs_approval` in that branch and has no process for acquiring supervisor approval. Before a new effect, the policy and the authorization for that write must both pass.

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

### 36.2.4 Narrow extensions for the three project entry points

PRJ-1 demonstrates proposals, policy checks, bounded writes, and independent verification. It supplies an original task and two policies so readers can inspect the result chain from scratch. A full project can extend this with the formal policy corpus, retrieval, and additional tools. PRJ-2 adds a research evidence verification event on the same core to illustrate research, execution, and verification responsibilities. This path calls them in sequence.

PRJ-3 uses the same task and ticket service. It ends one child process after the service commit and before client completion. A second process reopens the durable session to continue. This exercises persistence across processes and recovery from an unknown result. Production concurrency, streaming interruptions, authentication, evaluation, observability, releases, and rollback need evidence beyond that local recovery.

A common baseline lets readers attribute differences to organization or runtime changes. Duplicating the data, authorization, and service for each project would vary too many factors. Retain the core contracts and acceptance criteria while replacing adapters. If public contract fields differ from the local `demo-1`, implement and test an explicit conversion between the versions.

The separate `run_study.py project2` path uses a persistent task board and independent role processes for 8 tasks, 24 role work items, and 3 eligible tickets. It shares the ticket core with the sequential role example. Consult the two reports for their respective paths.

### 36.2.5 Separate stores preserve the inconsistency window

`session.sqlite` stores the client task, stable operation ID, attempts, and events. `service.sqlite` holds tickets and service events. The service writes the ticket and `created` event in one transaction and uses a unique `(tenant, operation_id)` constraint. The client saves its intent and event in its own transaction. The two databases commit separately.

That separation exposes the interval after service commit and before the client records the result. On restart, recover the operation ID and query the result without inferring that a pending client record means no effect. The service rejects the same ID paired with a different payload.

The local constraint verifies the effect within that local service. Replication, multiple regions, object deletion, and expiry of idempotency records need separate checks. Cancellation blocks new actions and retains any ticket already committed. Running a completed session again returns its saved state. Checking for later external modifications is a separate task.

### 36.2.6 Replacing the model adapter

A live adapter implements the same proposal contract and handles invalid format, refusals, truncation, rate limits, and timeouts. Record model ID, prompt version, output schema, and generation options. Where a provider cannot pin a snapshot, document the possibility of drift. Rerun the contract and permission tests after substitution and add evaluation using real tasks.

Keep approval grants, database connections, and arbitrary script execution outside model construction. Use a fixed validated tool set and have the trusted runtime supply least-privilege credentials. Check task correctness independently of API success, and evaluate the live model separately from the stand-in.

### 36.2.7 Mapping concepts from earlier chapters to modules

From decision to action, the tool boundary in [Chapter 11](../part3/ch11_tool_discovery_calling.md) corresponds here to limited lookup, create, and verification methods. [Chapter 12](../part3/ch12_action_execution.md) corresponds to the service grant checks and postcondition. The model has no direct SQL access. A new tool operation requires an explicit interface change.

From state to recovery, [Chapter 14](../part4/ch14_state_working_memory_context.md) distinguishes working state from long-term information. The session database saves intent and attempt count. [Chapter 22](../part6/ch22_orchestration_runtime.md) assigns steps to runtime orchestration, here expressed by a sequential `Engine`. [Chapter 23](../part6/ch23_sessions_events_state.md) maps to the sessions and events tables. Natural-language summaries explain traces alongside the structured fields that govern later actions.

From organization to evidence, [Chapter 18](../part5/ch18_multi_agent_roles.md) maps research, execution, and verification to distinct checks. `ReplyGate` locally checks the revisions and assignment epochs from [Chapter 19](../part5/ch19_multi_agent_communication.md). Identify producers, consumers, and their inputs before extending the protocol to durable messaging and takeover. A new role changes behavior only if it constrains inputs, permissions, or acceptance.

Use this mapping in review. If a guarantee has no responsible component, determine whether it belongs to later design or reflects an implementation gap. If one component generates a judgment, grants approval, and declares success, check that the coupling satisfies the business requirements. Each module should expose its evidence and how a failure reaches its callers.

## 36.3 Configuration, data, and environment manifests

### 36.3.1 Project declaration, lock, and run manifest

`pyproject.toml` defines project metadata and dependency constraints. `uv.lock` records the resolution, and `run_manifest.toml` selects inputs, budget, and environmental conventions for a run. The Python Packaging specification structures project and tool configuration. [2](#ref-36-2) An installable environment still needs tasks and expected results for evaluation.

The basic core has no third-party runtime dependencies. The declaration and lock document Python compatibility and the place for future dependency changes. The declaration allows Python 3.11 through 3.14, while this run manifest requires 3.12. The local self-check used CPython 3.12.14. Record the actual patch version when testing.

The writing plan's `environment.lock` corresponds here to `pyproject.toml` plus `uv.lock`, and `run_manifest.yaml` corresponds to the TOML manifest. The repository uses uv and Python 3.12 includes `tomllib`. If the team adopts YAML, convert at the entry point and retain the same constraints and tests.

<a id="tab-36-1"></a>

**Table 36.1** Responsibilities of run manifest fields and result records. Example values come from the local baseline. The runtime records digests and the actual environment.

| Object or field | Local form and meaning | Handling absence or change |
| --- | --- | --- |
| `schema_version`, `baseline_id` | `reference-demo-1`, `ch36-local-0.1` | Reject unsupported format, record a changed baseline separately |
| `projects` | Three available example entry points | CLI accepts allowlisted choices |
| `environment` | Python minor version, lock path, and standard-library mode | Resolve incompatibility in the environment before running |
| `inputs.task`, `inputs.policy` | Task and policy files | Require files within fixtures |
| `inputs.model_response`, `inputs.prompt` | Fixed proposal and prompt interface description | Record both versions. The stand-in does not run the prompt |
| `inputs.expected` | Manually specified fields and counts of effects | Independently review policy changes before updating expected values |
| `budget` | Attempt cap, deadline, controlled start time, and grant expiration | Reject invalid types or ordering |
| `asset_inventory.json` | SHA-256 for the raw bytes of listed assets | Refuse ordinary execution on missing files, extra code, or digest drift |
| `resolved_manifest.json` | Effective manifest, project, digests, and actual environment | Resume only with the original identity |
| State, events, and acceptance | Two SQLite databases, `events.json`, and `summary.json` | Retain underlying facts and failure reasons |

### 36.3.2 Input templates and resolved run records

The template specifies intended inputs and constraints. The resolved record describes what ran. For example, “Python 3.12” expands to a patch version, SQLite version, and operating system. Record the digest of the file found at a template path. Together these layers reveal changed content at the same path or a different installation under the same constraint.

The local baseline excludes arbitrary environment overrides. The CLI selects project, output path, resume, and an explicit example fault point. The manifest controls policy, inputs, time, and budget. This reduces implicit inputs at the cost of ad hoc overrides. If several configuration layers are added, publish their precedence and record each effective value and its source.

Output location usually leaves business meaning unaffected, while tenant, permissions, policy version, and payload can change authorization. Resume compares the project, manifest, and asset digests. If any changes, start a new baseline and run. Retain the earlier report as evidence of the original conditions.

The budget excerpt governs attempts and controlled time. `max_attempts` caps attempts. A model integration must add its own token or billing measures and hard caps, including whether roles share a root budget.

```toml
[budget]
max_attempts = 2
deadline_ms = 5000
clock_start_ms = 1000
approval_expires_at_ms = 4000
```

The parser checks types and ordering. Start precedes grant expiry, which is no later than the task deadline. Interpret every value in the controlled clock domain. A Unix interpretation of 4000 milliseconds would mark the grant expired, and comparing a relative duration to wall time is also invalid. Define monotonic time, absolute deadlines, and restart conversions before testing a live runtime.

![Version lineage for code, configuration, data, and results](../../images/ch36/fig-36-02-version-lineage.svg)

<a id="fig-36-2"></a>

**Figure 36.2** Locate inputs through the release commit and inventory, then check business facts against persistent state, events, and summary. Content digests detect drift.

SLSA describes provenance as verifiable information about where, when, and how a software artifact was produced. [3](#ref-36-3) The local JSON records objects and processes for traceability. Git commits, digests, timestamps, and review serve different purposes. Trusted distribution also needs signatures and verification provided by the release process.

### 36.3.3 Making input limitations visible in a data card

`fixtures/` contains original policies, one basic task, a fixed proposal, prompt interface notes, manual expectations, and a data card. The amount is an integer in CNY. Tickets are local SQLite rows without real users or accounts, and no payment system is connected. The card states version, license, generation method, intended use, and scope.

A manually written expected outcome specifies final state, ticket count, `created` event count, and target fields. Revise expectations and add boundary fixtures after reviewing a policy change. Copying current engine outputs into the answer key would allow an implementation error to define correctness. Verify that the approval digest covers the intended payload as well.

The fixed response is versioned data. Changing `decision` or removing evidence can change a control path, so verify its digest. The stand-in never executes the prompt. Retain the prompt file as documentation of the future interface. Actual model runs need separate records of inputs, replies, and evaluation.

### 36.3.4 Using content digests to locate drift, including line endings

The inventory covers `.gitattributes`, entry points, project declaration, lock, run manifest, source, and fixtures. It excludes itself, virtual environments, caches, and outputs. The runtime recomputes the same set and detects an extra unreviewed Python file as well as changed or missing content. SHA-256 identifies the exact distributed bytes.

Line endings affect the digest. Git can check out LF source as CRLF without changing program behavior while changing the bytes. The example pins LF in a local `.gitattributes` and includes it in the inventory. Define the relevant layer for Unicode normalization, encoding, and compression in advance.

Matching digests establish content consistency with a chosen baseline. A match against an altered baseline says nothing about who produced it. Obtain the baseline from a trusted source and handle signing, provenance verification, and access control through the release process.

### 36.3.5 Locking dependencies and rebuilding virtual environments

Virtual environments isolate packages for an interpreter. Python documents that they are generally nonportable and should be recreated from declarations at the target path. [4](#ref-36-4) Rebuild from the lock and record actual interpreter and SQLite versions instead of copying `.venv`.

`uv sync --locked` checks the lock against project metadata and fails if an update would be needed. `--frozen` uses the existing lock without checking whether it is stale. [5](#ref-36-5) Acceptance uses the former. Resolve new dependencies explicitly during maintenance so a normal reproduction command keeps the intended environment.

The lock leaves platform, system library, and hardware conditions outside its scope. The Python build determines standard-library SQLite version, and platform differences affect paths, locking, and clock precision. Record them for diagnosis. The baseline requires no GPU. Live models and vector indexes may need additional system requirements.

### 36.3.6 Secret inputs through trusted boundaries

The basic path needs no API key and does not enumerate or store the user's environment. Unknown fields are rejected, and tests use a fixed dummy value to exercise rejection of an extra `api_key`. A future live adapter can obtain secrets from a trusted credential system. Preserve references or scopes in the run record while keeping the secrets elsewhere.

OWASP discusses centralized storage, rotation, audit, and lifecycle controls. [6](#ref-36-6) Audit which identities used which permissions under what conditions. Check error strings, stack traces, and test attachments for unintended disclosure.

Reproducible configuration can specify how to authenticate and which permissions and credential sources are required while allowing each operator to use their own authorization. A task that requires an author's private account or undocumented manual steps has prerequisites outside the no-key baseline.

### 36.3.7 Validating structure and meaning during configuration parsing

Valid TOML can still specify `max_attempts = 0`, start after the deadline, or use a directory where a file is needed. First check field names and types, then check ranges, existence, and relationships. Detect errors before issuing a business write.

Allowlist validation can affect compatibility. A tolerant consumer might ignore a new optional field, while this parser rejects it. Document which versions interoperate, raise the schema version as needed, and supply conversions. Explicit rejection prevents ignored fields from looking like active safeguards.

Resolve paths relative to the manifest's asset package. The example finds `fixtures/` next to the entry point and checks resolved inputs against its boundary. Reject absolute inputs, directory traversal, and links whose targets fall outside the package. This keeps runs bound to the distributed assets.

Separate running from maintenance. Choosing a project and a new output path is ordinary use. Policy, budget, or expected-value edits change conditions. Updating the inventory accepts a new baseline. Distinct entry points leave changes to the experiment reviewable and keep failures explainable.

## 36.4 From a clean checkout to a reproducible run

### 36.4.1 Establishing provenance and prerequisites

Get the source at the chosen release commit and check the inventory. `git archive` reads the specified commit's tree, so uncommitted edits are outside that archive. Asset digests identify the code, lock, and fixtures actually read by the run. [7](#ref-36-7)

Use a fresh output directory to avoid prior databases and caches. Record the actual interpreter and distinguish same-machine from cross-machine evidence in the environment matrix.

Install uv and Python 3.12. Obtaining the interpreter or root project test dependencies may require network access. The run itself uses only local fixtures and the standard library, with no model or external ticket-service requests. In a restricted environment, prepare a trusted interpreter and cache and record their provenance.

<a id="tab-36-2"></a>

**Table 36.2** Checklist for reproduction in a clean environment. Record actual evidence and identify the operator on each run.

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

The final line should be `{"passed": true, "project_slices": 3}`. The driver runs the entry points separately and stores child exit codes and outputs in `reproduction.json`. Under PRJ-3, the first phase intentionally interrupts after service commit and exits with 42. With `--resume` the second client should exit with 0. The top-level command exits successfully only when all expected outcomes hold.

Each project output directory contains the resolved manifest, databases, events, and a summary. Start with `oracle_passed` in `summary.json` and confirm each check on state, count, payload, and approval scope. Follow the summary to durable results to verify the terminal message.

<a id="local-study-entry"></a>

To run the extended comparison, use Python 3.12 from the repository root with a destination that does not yet exist.

```powershell
python examples/ch36/run_study.py experiments --output outputs/ch19-first
```

This runs the local comparisons for Chapters 19–21 in sequence. The Chapter 19 records are in `outputs/ch19-first/ch19/report.json`. The Chapter 20 and 21 records are in the sibling `ch20` and `ch21` directories.

### 36.4.3 Comparing business invariants

All three slices should finish `completed` with one ticket, one `created` event, amount 250, policy `P20-A@2.0`, other fields matching manual expectations, and an approval digest bound to the payload. PRJ-2 also requires `research_verified`. PRJ-3 must record `outcome_resolved` on resume with the original operation ID.

UTC timestamps, platform strings, absolute paths, and SQLite page layouts can differ while acceptance passes. Byte-for-byte reproduction would require controlling serialization, times, and layout. A changed amount, tenant, or count of effects fails business acceptance.

The documented self-check used CPython 3.12.14, SQLite 3.53.1, and uv 0.12.8. All three entry points met the above invariants. PRJ-3 used two sequential client subprocesses. Reports are stored in `examples/ch36/reports/`. They support local control behavior under those conditions.

For example, edit the policy in a disposable copy and run the same command. The baseline should reject it with `asset_drift`. Inspect the asset difference first. Restore an accidental edit. For an intentional rule change, review expected outcomes and tests before accepting a new inventory.

### 36.4.4 Diagnosing the first boundary that failed

For startup `asset_drift`, compare the source, configuration, and fixture digests before any inventory update. For a Python minor-version mismatch, use the required interpreter. If the lock disagrees with the metadata, find whether it was omitted or dependencies changed deliberately. Formalize a new baseline only after the change is understood and tested.

`output_not_empty` points to preexisting content, so choose another output directory. `resume_baseline_conflict` means the current assets differ from the session identity. Recover the original baseline or start a new task. `session_task_conflict` means the task content changed for a tenant and task ID. Treat the changed task as new work or migrate explicitly.

For a client left `pending`, check response timeout, status lookup failure, or unverified postconditions. The service's durable records can distinguish an unexecuted request from one that committed without a reply. When inquiry is unavailable, preserve the unknown state, avoid further side effects, and hand off.

The local authoritative lookup is a SQLite read. A live service may have eventual consistency, caching, or query permissions. On substitution, verify the meaning of “not found” under the new service before using the local recovery rule.

### 36.4.5 Reading the post-commit recovery report

PRJ-3 uses `T-DEMO-01:1:create` as the persisted operation ID. The first run writes `intent_saved` and `action_requested`, and the service has one ticket and one `created` event. The client exits before `completed`. The checkpoint lets readers observe a committed effect and an unfinished client session separately.

The second run checks the manifest identity, reopens the session, and uses the existing intent without querying the fixed model again. It queries the same tenant, ID, and payload, finds the ticket, and records `outcome_resolved`. After verifying fields and approval digest, it records `postcondition_verified` and `completed`. Attempt count stays at 1 because lookup does not create a ticket.

If the service has two tickets, check whether the operation ID changed between attempts or the uniqueness constraint failed. If there is one ticket and the client remains incomplete, inspect lookup, payload comparison, and approval binding. These conditions direct the diagnosis.

The raw output retains sequence numbers and necessary event details. `summary.json` contains the acceptance fields with evidence in the corresponding databases and `events.json`. If redacting or reducing attachments, preserve stable links and content identity and document the affected fields.

### 36.4.6 Recording actual checks in the environment matrix

Interpreter compatibility and verification on an operating system are distinct. The reported run used Windows, CPython 3.12.14, and SQLite 3.53.1. The workflow specifies Ubuntu and Python 3.12. The reported self-check included no remote run. Record commands and evidence separately for each operating system, patch version, and service combination.

Paths, encodings, and file handles often expose platform differences first. The example uses UTF-8 for files, pins LF for assets, and closes SQLite connections after tests. The commands need no personal credentials or copied user configuration. If a terminal renders Chinese incorrectly, check encoding and original bytes independently. Digests still need to match.

Expand the matrix according to the intended audience. A single-machine, no-key claim can be checked on the published platforms. Containers, queue workers, or tenants require corresponding startup, state, and authorization tests. Leave unchecked combinations marked as such.

Distinguish preflight input failures from failed business acceptance. Policy digest drift is a preflight error. If the service already wrote a ticket but the client lacks a reply, recover using the interrupted databases and operation ID. An empty directory is appropriate for baseline reproduction. In the recovery case it would break the link to the original ticket.

## 36.5 Change governance and maintenance

### 36.5.1 Reviewing four kinds of changes

Source changes affect ordering and failure handling. Configuration changes affect resources, tools, and permissions. Data changes affect the evidence for judgments. Dependency changes affect parsing or execution. Even a single changed line can alter a result. Explain the affected behaviors and preserved invariants.

Changing the supervisor approval threshold from 300 to 200 sends the baseline amount of 250 down another branch. Revise the expectations or the example task deliberately and add threshold tests. Copying a run into `expected.json` alone obscures whether the rule changed or the result is wrong.

Figure colors and manuscript wording generally lie outside the runtime inventory. Publish exactly which assets are covered. Matching the listed content leaves manuscript, formal team data, and deployment configuration outside this local lock.

![Review process for configuration overrides and baseline changes](../../images/ch36/fig-36-03-configuration-review-en.svg)

<a id="fig-36-3"></a>

**Figure 36.3** Configuration and change review. The local entry point uses no implicit environment overrides. It saves effective identity after verifying configuration and content. After locating and testing a change, a maintainer explicitly updates the inventory. The dashed path returns to reproduction with the new baseline. Original illustration.

### 36.5.2 Version numbers as compatibility information

SemVer distinguishes major, minor, and patch releases by compatibility of a public API. [8](#ref-36-8) First define what is public, which may include task fields, message schemas, manifests, actions, and result semantics. A version bump from 0.1 to 0.2 alone cannot settle which consumers still work.

The example distinguishes task schema `demo-1`, manifest schema `reference-demo-1`, and asset baseline `ch36-local-0.1`. A fixture or source revision may preserve the task schema. Conversely, a small field rename can break every consumer. Record schema and behavioral changes explicitly.

Handle saved state conservatively. A new operation-ID generator can make an unconfirmed old write look new. Migrate formats explicitly and verify the result, or finish the old task using its original version. The local example requires the same asset identity on resume and leaves migration to deliberate maintenance.

### 36.5.3 Leaving reviewable maintenance evidence

Record the issue and expected behavior, change implementation or data, run relevant behavior tests, and check unchanged expectations. A regression test for a defect should fail with the defect and pass with the fix. Chapter 37 illustrates this using duplicate writes.

Only an explicit maintenance invocation of `seal` recalculates the inventory. `run` and `reproduce` never call it automatically. After review, regenerate and inspect the digest diff with the recorded reason.

```powershell
uv run --project examples/ch36 --python 3.12 python examples/ch36/run.py seal --reason reviewed-change-description
```

`seal` records a new baseline as a separate action. It does not verify human approval. Define maintainer, reviewer, and handoff responsibilities and retain each person's actual record.

Reproduce in a fresh directory after updating, then run shared tests and documentation checks. After adding a real model, rerun the original no-key path so readers can independently verify the control logic. Record external requirements and costs for the integration separately.

### 36.5.4 Rolling back software and business effects

Checking out previous source leaves already-created tickets in place. Reverting configuration leaves database state in place. A rollback plan identifies code, configuration, schemas, and external effects and states which can be reversed or compensated. If two versions can operate on the same task, ID and migration compatibility can determine whether an action repeats.

This example stores local outputs for examination. Remove a disposable output only once it is no longer needed. A deployment exercise in Chapter 39 connects release version, recovery goals, business verification, and ownership to run identity and Chapter 37 tests.

The same recovery run can support both persistence and avoiding a repeated write. Cite it as one shared trace when using it for both claims.

### 36.5.5 Providing checkable materials for handoff

Environment maintainers can provide locks and manifest specifications, tool maintainers action and acceptance contracts, and runtime maintainers events, time, and recovery rules. The chapter must confirm the supplied components at their actual integration points. Check both producers and consumers against the same semantics.

Include schema version, field meanings, success and rejection examples, allowed transitions, and commands. A consumer can demonstrate understanding with a normal and a denied case, plus idempotency and an unknown outcome for side effects. Document any naming, authorization, or timing disagreement and the component responsible for resolution.

The local `demo-1` uses `(tenant, task_id)` as the session key and binds the entire task digest. Incrementing `revision` alone does not authorize resume in the existing session. Use a fresh task ID and output or migrate explicitly. A public version protocol must define revision branching, settlement of old actions, and the point when new approval takes effect. Test those choices.

Let independent operators retain their own reproduction records. The author can supply assets and explain expected evidence. If a run fails, keep its original conditions and before-and-after differences to distinguish ambiguous documentation, configuration mismatch, and defects.

## Chapter summary

The baseline links task inputs, fixed proposals, independent approval, business effects, and acceptance evidence. Reproduction checks object identity, fields, effect counts, and event order. The persistent-queue extension shares the business core and has a separate task board and result records.

## References

<a id="fn:r36-sandve"></a>
<a id="ref-36-1"></a>

[1] Sandve G K, Nekrutenko A, Taylor J, Hovig E. Ten Simple Rules for Reproducible Computational Research. *PLoS Computational Biology*, 2013, 9(10): e1003285. Rules 1, 6, and 9 cover process tracing, randomness records, and linking claims to results. [DOI:10.1371/journal.pcbi.1003285](https://doi.org/10.1371/journal.pcbi.1003285)

<a id="fn:r36-pyproject"></a>
<a id="ref-36-2"></a>

[2] Python Packaging Authority. Project metadata, dependency, and tool configuration. Verified 2026-11-11. [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/)

<a id="fn:r36-slsa"></a>
<a id="ref-36-3"></a>

[3] SLSA. General definition of provenance. Verified 2026-11-11. [Provenance, specification v1.2](https://slsa.dev/spec/v1.2/provenance)

<a id="fn:r36-venv"></a>
<a id="ref-36-4"></a>

[4] Python Software Foundation. Guidance on rebuilding nonportable environments. Verified 2026-11-11. [venv — Creation of virtual environments, Python 3.12](https://docs.python.org/3.12/library/venv.html)

<a id="fn:r36-uv"></a>
<a id="ref-36-5"></a>

[5] Astral. Lock validation, `--locked`, and `--frozen`. Verified 2026-11-11. [Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)

<a id="fn:r36-owasp"></a>
<a id="ref-36-6"></a>

[6] OWASP. Secret management, audit, and lifecycle. Verified 2026-11-11. [Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)

<a id="fn:r36-git"></a>
<a id="ref-36-7"></a>

[7] Git. Archiving a specified tree. Verified 2026-11-11. [git-archive documentation](https://git-scm.com/docs/git-archive)

<a id="fn:r36-semver"></a>
<a id="ref-36-8"></a>

[8] Preston-Werner T. Major, minor, and patch releases and public API compatibility. Verified 2026-11-11. [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
