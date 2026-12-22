# Chapter 37: Agent Unit, Integration, and End-to-End Testing

## Abstract

An agent can return correct text while making a permission error, applying the wrong tool effect, or recording incorrect session state. Starting with a duplicate ticket after a lost reply, this chapter assigns responsibilities to unit, integration, and end-to-end tests and defines independent assertions on business postconditions. Thirty fixed fixtures exercise writes, rejections, timeout and retry, session recovery, and cancellation in the shared Chapter 36 implementation, with controlled models, clocks, and failures. A test that detects an intentional defect, finite state sequences, and machine-readable results illustrate regression and continuous integration. The results describe a deterministic local implementation. Real-model quality, remote contracts, and production concurrency need separate tests.

## Keywords

Unit testing · Integration testing · End-to-end testing · Test fixture · Test double · Business assertion · Idempotency · Regression testing

Tests and fixed fixtures are in `examples/ch37/` and the shared implementation under test is in `examples/ch36/`. Original code, fixtures, and figures use the repository's MIT license.

## 37.1 Passing the normal path with two ticket writes

### 37.1.1 Two green checks and conflicting evidence

The policy assistant checks an application and calls the ticket service. The service writes a ticket, but the response is lost before it reaches the client. Seeing no success, the client retries with a new operation ID. The service treats it as a new request and creates an identical ticket. The assistant says “completed” and a test for those words passes. The database holds two tickets.

The client represented two attempts on one intent as separate operations. The service cannot tell from the amount and description whether a duplicate was intended. A caller should keep a stable request ID and define how to handle equal and different payloads under that ID. The AWS Builders' Library discusses request intent, duplicate detection, and parameter mismatches in idempotent APIs. [1](#ref-37-1)

This chapter includes a runnable controlled comparison. The intentionally faulty client changes IDs and creates two rows. The repaired path persists its ID, interrupts after commit, and recovers one row. Both paths report `completed`, but independent business acceptance fails on the first and passes on the second. This directly tests whether the test can detect the fault.

### 37.1.2 Final text reveals one part of the result

An agent run crosses proposal, authorization, tool request, external effect, session status, and user feedback. Text reveals only the user-facing output. An agent can describe the right policy and update the wrong object. A 200 response can merely acknowledge processing. The client may mark completion with no ticket persisted. Locate the actual business outcome and check it independently.

Even for text, define acceptable variation. The same judgment can be phrased differently, so a full string comparison can fail on harmless edits. Missing a condition, citing an obsolete rule, or claiming an action that never happened must fail even if most words match. Use separate deterministic structure checks and semantic evaluation.

Success here requires exactly one durable target ticket with the manually specified fields and a matching approval scope, and requires verification before client completion. Rejection, unknown results, and cancellation have their own state and side-effect conditions and need not end in completion.

The baseline tests use the sequential chain in Chapter 36. Queue tests cover the local persistent Board, role handoffs, and project closure. Test `ReplyGate` instance-local deduplication and durable Board receipts separately.

## 37.2 The test pyramid and objects of assertion

### 37.2.1 Faster feedback with clear boundaries

A unit test checks a small decision or contract with localized failures. An integration test connects real components and inspects interface composition, transactions, and error propagation. An end-to-end test starts at a public entry point and checks the business goal across the full path. Vocke's practical test pyramid organizes responsibilities and feedback costs, with proportions left to the project. [2](#ref-37-2)

For agents, explain which boundaries are connected. A model double alone does not make a test an integration test, and an `e2e` label does not show which production components are exercised. Document the real and substituted components, input boundary, and observation point.

The local design checks fields, versions, and message gates at the lower level. Integration checks approval, idempotent writes, and session storage together. Local end-to-end checks exercise the CLI, configuration, and cross-process recovery. Some behaviors deserve checks at multiple levels. A lower-level test verifies the precise rejection, and a higher-level test verifies that the complete chain produces no unauthorized effect.

![Responsibilities across agent test layers](../../images/ch37/fig-37-01-test-responsibilities-en.svg)

<a id="fig-37-1"></a>

**Figure 37.1** Test pyramid and responsibilities. Lower layers give fast feedback on many boundary cases. Upper layers retain a few complete business paths. The shape illustrates organization rather than test counts or coverage. Original illustration based on published discussions of layered testing.

### 37.2.2 Unit checks for contracts and decision boundaries

Test missing fields, wrong types, unknown fields, and obsolete schema versions. An amount of `true` can participate in a Python numeric comparison but is invalid as a claim amount. Reject it before business rules run to give a stable reason and keep higher-level assertions focused.

Bind proposals to current task, revision, and assignment epoch. A well-formed reply from an old assignment is stale. For the same ID and content, the local message gate reports that it already accepted the request. If content changes under that ID, reject the conflict. Exercise both outcomes explicitly.

Test just below, at, and above policy thresholds. The hard amount cap and supervisor threshold cause different branches. Add independently written expected cases before integrating a full policy corpus. A model repeatedly answering and grading its own policy questions can share the same misconception.

### 37.2.3 Integration checks for authorization and durable effects

Keep actual SQLite commits when testing how client and service work together. Missing approval, wrong tenant, mismatched digest, and expired approval must prevent a new write, leaving both ticket and `created` counts at zero. Inspect the service and persisted client state in addition to any exception.

Replay with the same operation and payload returns the old result without a second ticket. The same operation ID with different payload must fail. Separate trusted tenants can use the same local ID independently. The local driver supplies tenant identity, and deployments need separate login enforcement and permission tests for both writes and lookups.

Commit each service effect and its creation event together and check correspondence. SQLite permits multiple read transactions and only one write transaction at a time. `BEGIN IMMEDIATE` attempts to start a write transaction immediately. [3](#ref-37-3) The two stores use separate transactions. Remote concurrency and replication need their own consistency checks.

### 37.2.4 End-to-end checks of the business path

Start at the public entry point with a fresh output directory and inspect the resolved manifest and process exit codes. This exercises configuration and proves which assets were used. Then check the resulting state without accidentally reading a prior successful run.

For PRJ-3, one subprocess reaches an explicit interruption point after service commit and exits with 42. A second reopens the same files, resumes, and exits with 0. The operation ID remains stable and the service holds one ticket. The result exercises the specified persistent recovery boundary. Power loss, corruption, and arbitrary OS termination require different tests.

Higher-level tests on authorized real services complement lower-level checks. If every run uses a live model, network, and full UI, failures are harder to localize. Keep separate environments and judgment criteria for layered testing and online evaluation.

### 37.2.5 Asserting business facts

Name the object, fields, effect count, and allowed state. For example, query the ticket table for one object of the target task with amount 250 and the current policy, the exact approval digest, and one corresponding creation event. A returned ticket ID alone leaves existence and content unverified.

Assert necessary orderings. `intent_saved` precedes `action_requested`. Verification of the postcondition precedes `completed`. Cancellation forbids a subsequent completion. Prefer partial-order checks so a harmless query or diagnostic event can be added without changing an exact trace snapshot.

Reuse fixture loading and environment setup where useful. The key expected business facts come from the specification or handmade answers. A new connection queries `tickets` and `service_events` independently of what `Engine.verify()` reports. Standard-library hashing is appropriate, with digest inputs specified independently.

<a id="tab-37-1"></a>

**Table 37.1** Required behaviors and independent assertions. Rejections and cancellations before commit can require zero writes. Cancellation after commit retains the actual effect.

| Behavior | Controlled setup | State and side-effect checks | Main fixtures |
| --- | --- | --- | --- |
| Normal write | Valid task, current grant, fixed proposal | completed, 1 ticket, 1 created, matching fields and approval | SC-01, EE-01 |
| Rejection | Missing, wrong-tenant, out-of-scope, or expired approval or policy failure | rejected with stable cause, 0 tickets, 0 created | PA-01–05 |
| Timeout and retry | Lost response after commit, query original operation on resume | Recoverable pending, 1 effect for the ID | TO-01, TO-05 |
| Idempotency conflict | Same ID with a changed payload | Explicit rejection and original effect preserved | TO-03 |
| Session recovery | Reopen after persisted intent or service commit | Reuse intent without replanning and meet the same postconditions | SE-01, SE-02, EE-03 |
| Cancellation | Before send or after commit | Remain cancelled, with 0 or 1 ticket respectively | SE-04, SE-05 |
| Verification unavailable | Effect exists but fails verification | pending with no completed event | EE-05 |
| Stale and duplicate replies | Wrong revision, stale epoch, changed duplicate | Reject stale or conflicting input without tool effects | CO-01–04 |

### 37.2.6 Designing failure reports before tests

Link a failing test ID to its fixed scenario, assets, environment, and failed postcondition. A total pass count alone cannot distinguish an incorrect amount, duplicate effect, or failure to start the service.

A cause and a disposition are separate. `approval_scope` is the desired rejection in a negative test but a binding defect in a normal one. If database setup fails, record an error. Skips are their own category. The report must preserve those distinctions.

<a id="tab-37-2"></a>

**Table 37.2** CI report fields and failure classes. These are minimum diagnostic fields for the example. A team must integrate and run its real remote CI separately.

| Field or category | Question | Follow-up |
| --- | --- | --- |
| Run ID, revision, asset digests | Which artifacts and fixtures ran? | Link to Chapter 36 run identity |
| Python, SQLite, OS | Which environment failed? | Rebuild it, then compare differences |
| Fixture ID, test layer, scenario | Which contract or behavior was exercised? | Find fixed inputs and relevant components |
| passed / failed / skipped / error | Was this a success, failed assertion, skip, or setup error? | Keep skips and errors out of pass counts |
| Contract failure | Is the field set, type, version, or request scope wrong? | Fix the producer or boundary mapping while retaining validation |
| Authorization failure | Is approval missing or attached to the wrong operation? | Check trusted identity, scope, and validity period |
| Side-effect failure | Are object, field, or effect count incorrect? | Retain storage and audit evidence and inspect idempotency |
| Recovery or cancellation failure | Was state lost, overwritten, or retried incorrectly? | Keep the original state and events for diagnosis |
| Environment or setup error | Do lock, path, directory, and dependency conditions hold? | Fix environment or fixture and record separately from business failure |
| Transient external failure | Is network or service state unknown? | Report retry policy and isolation separately |
| Duration and log location | When did it fail and where is the evidence? | State timing method and attach traceable logs without secrets |

## 37.3 Mocks, fixtures, and determinism

### 37.3.1 Choosing which uncertainty to control

A test double substitutes for a component in a test. A fixed response can stabilize proposals, a fake service can implement simplified real state changes, and a mock often controls responses and checks calls. Python's `unittest.mock` provides object replacement, call assertions, and specifications from real interfaces. [4](#ref-37-4) Document which semantics, costs, and failures a double preserves or omits.

Mocking the write can show whether a write function was called during rejection. Transaction and side-effect checks require observing persistence. For recovery and uniqueness checks, use a durable service. The example fixes the model and clock but keeps two real SQLite stores. A fault hook controls loss of a reply while preserving the actual service commit.

Patch in the namespace where the system under test looks up the object. A specification or `autospec` can catch some interface mistakes. Remote authentication, timeouts, idempotency windows, and error codes still call for contract tests.

![Test-double boundaries for model, tool, clock, and storage](../../images/ch37/fig-37-02-test-double-boundaries-en.svg)

<a id="fig-37-2"></a>

**Figure 37.2** Test-double boundaries for model, tool, clock, and network. Model and time are controlled while the client and local service use durable stores. Verify effects through a separate connection. This path is local. External network behavior requires its own evidence. Original illustration.

### 37.3.2 Supplying valid and invalid proposals

A stand-in that always gives the right response covers only normal paths. Create fixtures with stale revisions and epochs, unsupported decisions, missing evidence, or extra fields and check rejection by the real control path. These cases intentionally exercise input boundaries without estimating live model error frequencies.

The fixed stand-in returns prewritten JSON with no policy retrieval or prompt execution. Real control logic checks it. This shows whether controls hold given a proposal. Evaluate a live model's ability to form proposals with a separate dataset and judge while keeping the fast control suite.

If a model writes expected answers and evaluates itself, a misread rule can corrupt both sides of the test. Handwritten expectations can allow linguistic variation and still cover decisive facts and action effects. High-risk scenarios also need independent domain review.

### 37.3.3 Using a controlled clock

Start the example clock at 1000 ms, expire the grant at 4000 ms, and set deadline at 5000 ms. These share one controlled time axis. Set the test clock directly to the boundary and check `now >= expiry` and `now >= deadline` without waiting real seconds.

A `sleep`-based test depends on host load. Canceling after 100 ms provides no assurance that the service has committed. A fault hook can schedule cancellation just after commit or lose a response after the service saves state and before the client acknowledges it. This gives a repeatable event order.

Test wall-clock changes, monotonic clocks, scheduling, and latency separately with the real system. Here the controlled clock isolates control conditions. The processes use the same timing convention without testing synchronization across live clocks.

### 37.3.4 Fixtures include inputs, initial state, and expectations

A **test fixture** defines inputs and environmental setup for a repeatable check. State requirements, clocks, approvals, fault timing, and expected outcomes supplement any JSON input. Each `cases.jsonl` row has a unique ID, layer, scenario, and input variation or acceptance criteria. The driver creates a separate temporary environment for it.

Pytest fixture scope controls resource lifetime at the function, class, module, or session level. [5](#ref-37-5) Isolate mutable stores per test and share read-only stateless material where appropriate. The example creates temporary directories per test and closes database handles in `finally` so Windows can remove the files and later tests stay isolated.

Copy fixed responses when constructing them and apply changes to new task objects. If one test mutates a shared amount to 600, another can pass alone and fail in the full suite. Pytest lists uncontrolled system state and inadequate isolation as causes of flaky tests. Repeated reruns can hide the dependency. [6](#ref-37-6)

Local effects stay in temporary databases without a network connection. Pytest's `monkeypatch` can restore changes to environment variables and working directories. [7](#ref-37-7) External writes require separate isolated accounts, namespaces, and cleanup.

### 37.3.5 Thirty fixed fixtures

Six groups of five fixtures provide 30 explicit case IDs in `cases.jsonl`. This count refers to records rather than their parametrized expansions. SC and some CO cases focus on contracts. PA, TO, and SE chiefly check real component combinations. EE covers local end-to-end cases. Reuse the baseline task while varying a meaningful condition or assertion.

<a id="tab-37-3"></a>

**Table 37.3** Thirty fixed fixtures and core acceptance conditions. See `examples/ch37/fixtures/cases.jsonl` for executable fields.

| ID | Setup | Main acceptance condition |
| --- | --- | --- |
| SC-01 | Complete valid task | Schema accepts and preserves content |
| SC-02 | Missing task ID | Reject with `task_fields` |
| SC-03 | Boolean amount | Reject with `task_integer` |
| SC-04 | Extra `command` field | Reject with `task_fields` |
| SC-05 | Obsolete task schema | Reject with `task_schema_version` |
| PA-01 | Missing write grant | `approval_missing`, zero writes |
| PA-02 | Grant belongs to another tenant | `approval_tenant`, zero writes |
| PA-03 | Invalid receipt and matching ineligible proposal | `ineligible`, zero writes |
| PA-04 | Grant digest covers a different payload | `approval_scope`, zero writes |
| PA-05 | New write exactly when grant expires | `approval_expired`, zero writes |
| TO-01 | Lose response after commit and query original operation | Completed with one creation |
| TO-02 | Replay same key and payload | Return original object without repeating effect |
| TO-03 | Same key, changed amount | `idempotency_conflict`, old record unchanged |
| TO-04 | Two trusted tenants use same key | One effect per tenant, keys scoped independently |
| TO-05 | Service commits, then raises timeout on reply | Recover from pending, one creation and one attempt |
| SE-01 | Interrupt after saving intent and before sending | Reopen and act once |
| SE-02 | Interrupt after service commit | Query saved effect without a repeat creation |
| SE-03 | Reread completed session | Return stored state without another model call |
| SE-04 | Cancel before sending | cancelled, zero writes, no action_requested |
| SE-05 | Cancel after commit | cancelled, record one existing ticket, no completed |
| CO-01 | Wrong revision in reply | Reject with `reply_revision` |
| CO-02 | Old assignment epoch in reply | Reject with `reply_assignment_epoch` |
| CO-03 | Exact message replay | First acceptance, replay returns false |
| CO-04 | Change decision under same message ID | Reject with `reply_duplicate_conflict` |
| CO-05 | Proposal disagrees with current facts | `proposal_not_supported`, zero writes |
| EE-01 | Normal PRJ-1 entry point | completed with matching fields, approval, and unique effect |
| EE-02 | PRJ-2 role verification | Same, plus research_verified |
| EE-03 | PRJ-3 post-commit recovery | Same, plus outcome_resolved |
| EE-04 | Task deadline reached | `deadline`, zero writes |
| EE-05 | Effect exists but verification fails | Remain pending |

TO-02 looks up a previous operation for the same trusted caller. It can return the existing result after the original write grant expires because replay applies no new effect. A deployed service still authenticates current callers and checks read access. SE-03 verifies the cached client result. Checking subsequent external changes is separate.

Extend coverage according to actual risk. The thirty cases do not exhaust amount boundaries, invalid fields, revoked permissions, concurrent cancellation, eventually consistent lookups, or expiry of idempotency records.

### 37.3.6 Keeping doubles aligned with real interfaces

A double can preserve an obsolete happy-path response after the live service changes a required field or timeout meaning. Define a consumer contract for required inputs, response states, queryability after unknown outcomes, and operation-ID scope. Both the double and real adapter should satisfy the same observable contract.

Contract tests can check a queryable object ID after valid creation, one effect on an exact replay, an explicit conflict for the same key and different payload, and rejection of unauthorized new actions. Validate the real guarantees in an authorized environment. Expose differences when a service offers only some of these capabilities.

Recorded responses help replay formats and error branches. Give recordings a source version, creation method, and redaction notes. A replayed JSON response does not exercise a service transaction. Explicitly transform dynamic IDs, expirations, and private values without losing the relevant relationships.

Keep the fixed proposal and local service for fast offline tests. After introducing a real adapter, run its live contract tests through a separate entry point and report both suites. If a live contract check fails, block releases that require that capability.

## 37.4 Integration and end-to-end scenarios

### 37.4.1 Verifying the object and the single write

Begin with an empty service database, valid task, matching approval, and fixed valid proposal. Run the full control flow and read tickets, creation events, and approval digest from a separate connection. Check payload first, then counts and unique IDs, then client state. That separates object, effect, and state errors.

One row at the end can mask a deletion and second creation. Also count `created` events to observe repeated effects. In live services, choose an audit trail or operation receipt that the component under test cannot simply rewrite to claim success.

The following core assertions are supplemented in the full tests by fields, digests, and event order.

```python
with sqlite3.connect(service_path) as independent:
    tickets = independent.execute("SELECT * FROM tickets").fetchall()
    created = independent.execute(
        "SELECT count(*) FROM service_events WHERE kind='created'"
    ).fetchone()[0]
assert len(tickets) == 1
assert created == 1
```

The test assumes a fresh isolated database. With a shared test tenant, scope the query to the task and run to exclude other users' tickets. An unscoped query can produce a false pass or fail.

### 37.4.2 Checking rejection reasons and absence of side effects

Arrange one rejection cause at a time. A missing grant and a wrong tenant both block writes, but represent different checks. Match a stable rejection reason and verify no tickets or creation events. A broad `except Exception` can hide the actual cause.

For PA-03, use an invalid receipt and a corresponding `ineligible` proposal to reach policy rejection. Leaving the proposal `eligible` would reach a different rejection for an unsupported proposal. Both block writes, so the reason matters for coverage.

Check all channels that can produce effects. The local service only creates tickets. A live one might send a notification, reserve credit, or schedule a job even before writing the main table. Describe the effects and their observation points in the service contract and assert accordingly.

### 37.4.3 Resolving an unknown outcome before retry

In TO-05, wrap the real `service.create` so it commits and then raises `TimeoutError`. The first run returns `pending` and retains the stable operation ID and one attempt. The second run looks up the object and completes after verification. Assert one row, one creation call, and one persisted attempt.

The order of the commit and timeout is the essence of the test. Raising the exception before calling the service exercises an unexecuted operation.

```python
original_create = service.create

def commit_then_timeout(*args):
    original_create(*args)
    raise TimeoutError("controlled response loss after commit")

monkeypatch.setattr(service, "create", commit_then_timeout)
assert engine.run(task, grant)["status"] == "pending"
assert engine.run(task, grant)["status"] == "completed"
# Verify one ticket, one created event, and matching payload and approval through a new connection.
```

TO-01 records loss of the response and queries the original operation within a single run. TO-02 sends a create request again under the same key and checks that the service returns the old object. Together with TO-05, they cover same-run recovery, recovery on a later run, and the replay contract.

A lookup timeout is different. An additional test makes lookup raise a timeout and expects `pending`, zero attempts, and no writes. This prevents treating an unknown lookup as absence. A real eventually consistent lookup needs its own safe retry semantics.

Persist attempt ceilings across recovery, along with the deadline. A deadline prevents additional operations while previous effects remain queryable and can still be recorded. The example queries the existing action before determining permission to write again.

From the repository root, run the following cases.

```powershell
python -m pytest 'examples/ch37/tests/test_behaviour.py::test_fixed_case[TO-05]' 'examples/ch37/tests/test_behaviour.py::test_fixed_case[SE-02]' -q
```

Check `pending` at interruption, reuse of the operation ID on resume, and the matching object, payload, and `created` event on a separate connection.

### 37.4.4 Reopening handles for session recovery

Calling an in-memory engine twice can accidentally retain payload and identity in Python. SE-01 and SE-02 close both databases after interruption and construct new store, service, and engine instances that must recover from durable state. The end-to-end version also uses separate client processes.

Test interruption before send and after service commit separately. Both may leave `pending` in the client. In the first, recovery can make one new write. In the second, it must find an existing effect. The saved intent identifies the action and the lookup establishes its result.

Test identity conflicts. An additional case changes the amount of the same task after intent is saved and requires `session_task_conflict` with zero tickets. A new payload cannot inherit the old session and approval. Real task changes need explicit revision and migration or cancellation rules.

![End-to-end events and independent business assertions](../../images/ch37/fig-37-03-event-assertion-chain-en.svg)

<a id="fig-37-3"></a>

**Figure 37.3** End-to-end event assertions for unknown outcomes and cancellation after commit. A normal path can complete without `outcome_resolved` after checking its postcondition. Positions indicate dependency order. Original illustration.

### 37.4.5 Cancellation with prior effects retained

A cancellation before send yields `cancelled`, no `action_requested` event, and zero tickets. A cancellation after commit retains one existing ticket, records the result, and keeps `cancelled`. Assert that no `completed` event appears after cancellation.

If business requires removing the created ticket, compensation is a separately authorized and verified operation. Keep the original creation fact in the audit record. The example supports cancellation and reconciliation of known effects. External reversal requires a separate tool contract.

Real cancellation can race with completion, queued actions, tool cancellation, and late responses. The example uses a deterministic post-commit hook. When adding a streaming runtime, test racing completion and cancellation, duplicated cancellation, loss of acknowledgment, and stale workers still running. The state protocol should specify the allowed outcomes.

### 37.4.6 Keeping an unknown result open to investigation

EE-05 commits the ticket and supplies false for postcondition verification. The task should retain `pending` and `postcondition_unknown`. Independent verification finds a ticket, distinguishing actual side effects from the information available to the client for acceptance.

Bound queries, waiting, handoff, and new actions in unknown-state tests. The sample limits calls, persists state, and has no perpetual background retries. A later invocation must use the same baseline and operation ID to continue.

If later evidence shows the existing object's fields are wrong, record the object and mismatched conditions for correction or handoff. The independent payload check should fail. A repair needs an authorized tool contract, so the test leaves the existing record intact.

### 37.4.7 Extending tests to plans, human review, and role handoffs

Larger projects also test why an action was selected. Hold task, allowed tools, and root budget fixed. Check that each proposed action is permissible, has satisfied dependencies, and has an assigned verifier. A plausible sequence and recognized action names alone do not ensure executability. The local path persists one bounded create intent. Add multistep fixtures when integrating the capstones.

For human approval, verify pausing and resuming. Block new effects without current approval. On arrival, check revision, payload, identity, and expiry. Rejection and invalidation need distinct closing states. If the amount changes during review, recheck authorization instead of reusing approval under the same task label. The PA fixtures cover the local grant. The live adapter and runtime must test approver identity, revocation, and message order.

For handoffs, bind research evidence to the task, restrict the executor's tool permissions, and have a verifier read the result. Exercise a correct policy conclusion applied to the wrong tool object and require rejection of completion. Check that an old epoch cannot overwrite the new assignee's work. Measure responsibility transfer using state and evidence.

Reuse Chapter 36 contracts and independent criteria. If adding human review, queues, or concurrent roles changes permissible events, revise the state protocol before adding normal, rejected, and unknown cases. Report actual components and environment. The controlled research verification event in PRJ-2 is a narrower check than a complete communication protocol.

## 37.5 Regression cases and continuous integration reports

### 37.5.1 Checking assertion strength with a failing control

`regression_probe.py` contains an intentionally faulty probe isolated from the shared `Engine`. The faulty path creates the same payload under `bad-attempt-1` and `bad-attempt-2`. The service correctly treats the distinct keys as two operations. The repaired path uses the shared engine, interrupts after commit, and recovers one effect by using the same key.

From the repository root, run each command with a new output directory. Expect the independent check to reject the faulty case with exit status 1 and accept the repaired case with exit status 0. Preserve the causes rather than suppressing failures generically.

```powershell
uv run python examples/ch37/regression_probe.py --client buggy --output outputs/ch37-buggy
uv run python examples/ch37/regression_probe.py --client fixed --output outputs/ch37-fixed
```

In the recorded run, both had `presentation_only_passed` true. The counts of tickets and creation events were 2 in the faulty case and 1 in the repaired case. `independent_oracle_passed` was false and true respectively. The comparison establishes detection of this specific defect in the local example.

Keep the assertion that a single business intent creates one object. If product semantics deliberately change to two creations, update the intent and specification along with its tests and identify that as a behavior change.

The automation must check the expected codes 1 and 0 and the structured outputs. Import errors or a conflicting path can also yield a nonzero code. Require both presentation checks to pass and both business counts to drop from 2 to 1 before attributing the contrast to duplicate creation.

### 37.5.2 Checking bounded state sequences

Fixed cases demonstrate particular inputs. Property checks verify constraints over sequences. Enumerate three-step combinations of `run`, `recover`, and `cancel`, for 27 sequences. At each step, check at most one ticket, fields and approval match, and canceled state cannot become completed. Isolate each sequence in its own directory.

The bound excludes longer sequences and concurrent interleavings at commit. Fixed fixtures separately cover interruption before send and after commit. The finite check covers combinations of rerun, reopen, and cancel. Both test the same state logic under different arrangements.

Hypothesis state-machine tests generate operations by rules and check invariants at each step. [8](#ref-37-8) A future extension could generate longer sequences, shrink failing traces, and add minimal counterexamples to fixed fixtures. The recorded run uses only the 27 enumerated sequences.

Review the properties themselves. Merely checking membership in a status enum can miss a bad transition, while requiring success would reject valid denials. Derive properties from authorization, unique logical effects, and preservation of cancellation rather than the implementation's current outputs.

### 37.5.3 Diagnosing intermittent failures

Check shared state, environment variables, clocks, ordering dependencies, and resource cleanup. Failure only during the full suite can indicate inter-test contamination. A platform-specific failure can involve paths, encoding, or file locks. Record failed environments and reproduction steps even if a rerun passes.

Log random seeds and failing samples while tracking external service state separately. An intermittent network failure belongs in the report. If a case is quarantined, log its reason, owner, and conditions for restoration. Avoid indefinite quarantine of permission and side-effect regressions.

The fast local suite uses temporary directories and explicit time with no live network or model calls. It still depends on versions of Python, SQLite, and the OS. Report those conditions while reserving concurrency and deployment claims for further checks.

### 37.5.4 Running tests and keeping machine-readable results

The root `pyproject.toml` uses `testpaths` to collect manuscript checks and `examples/ch37/tests`. Run the latter explicitly for this chapter. Retain the tested commit, command, and test scope for CI.

Run these commands from the repository root with Python 3.12 in the root environment. Rebuild an environment using the normal dependency workflow rather than copying an older `.venv`.

```powershell
uv sync --extra test --locked
uv run --locked --extra test pytest examples/ch37/tests --junit-xml=outputs/ch37-junit.xml
uv run --locked --extra test pytest
uv run mkdocs build --clean --strict
```

Pytest's `--junit-xml` produces a CI-readable report. Default elapsed time includes setup and teardown, so business latency needs independent instrumentation. Retain run identity, fixture versions, and decisive evidence linking each failure to known inputs and effects. Keep secrets out of attached reports. [9](#ref-37-9)

Use the fields in Table 37.2 to link versions and scenarios to evidence. Classify the cause to identify whether code, fixture, environment, or shared contract needs repair. The original test outcome remains in the record.

Branch coverage in coverage.py indicates which control-flow destinations were visited, in addition to lines executed. [10](#ref-37-10) Tests need assertions about the visited behavior. The recorded run did not measure coverage.

### 37.5.5 Interpreting the recorded results

There are 30 fixed fixtures and 27 three-step sequences. Parametrization can create multiple checks per case and collection counts change across revisions. Table 37.4 records the historical baseline. Use the JUnit report generated by a new run for its results.

<a id="tab-37-4"></a>

**Table 37.4** Local tests and fault probe, 2026-11-11. CPython 3.12.14, pytest 8.3.5, and SQLite 3.53.1. Original reports are in `examples/ch37/reports/`.

| Run | Observed result | Interpretation |
| --- | --- | --- |
| Fixed fixtures | 30 unique IDs in six groups of five | Fixed input baseline with defined coverage |
| Bounded state sequences | All 27 three-step combinations passed | Verifies declared bounded properties |
| Local behavior suite | 69 passed | Covers the local logic and entry points |
| Root test entry | 77 passed, including eight earlier structure checks | Collected behavior and manuscript structure |
| Faulty probe | Reported success, 2 tickets, independent check failed, exit 1 | Assertion catches the controlled duplicate write defect |
| Repaired probe | Reported success, 1 ticket, independent check passed, exit 0 | Stable operation ID supports the tested local recovery |

The evidence is bound to the recorded assets and environment. Generate a new report after changing execution behavior. Evaluate live model quality and full integration across the three projects separately. After integrating shared message, permission, and runtime adapters, add their contract and real service tests and obtain independent runs.

### 37.5.6 Localizing failures by assertion, setup, and environment

If a fixture cannot be read before execution starts, inspect path, encoding, version, and initial state. If a finished run leaves two tickets, trace IDs and creation events. If the object exists with correct fields but status stays pending, inspect the lookup and verification boundaries. These cases can share an exit code and require different fixes.

Report expectation, observation, and identifiers. “Expected one created event, observed two for operation IDs A and B” points directly to the retry. A bare `assert False` gives the maintainer no such evidence. Keep fields needed to explain the result and omit entire credentials, contexts, and unrelated personal information.

Keep the failure trigger when reducing a test. Moving a post-commit lost reply before commit can avoid the duplicate and invalidate the regression. Omitting the reopen step can let recovery rely on memory. Remove unrelated steps while retaining the critical boundary.

Run the nearest regression test first after repair, then the shared behavior suite. Include consumer and overall entry-point tests for dependency and schema changes. The original report ran the root suite and strict documentation build. Text editing need not recreate a model experiment, while execution changes need associated behavior evidence.

For closure, record the trigger, responsible component, failing assertion, repaired revision, and passing report. List remaining coverage gaps. Stable IDs repair local duplicate creation, and remote idempotency expiration remains a separate condition. A preserved canceled state requires its own check for every in-flight action the real service can revoke.

## Chapter summary

Test each business constraint with a normal path and a counterexample that triggers the original defect. A fixed model and clock control inputs and timing. Independent assertions over durable local storage check ticket counts, fields, and events.

## References

<a id="fn:r37-idempotency"></a>
<a id="ref-37-1"></a>

[1] Featonby M. *Making retries safe with idempotent APIs*. AWS Builders' Library. Covers caller-provided IDs, atomic recording of effects and IDs, and new intent under the same ID. Verified 2026-11-11. [Article](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

<a id="fn:r37-pyramid"></a>
<a id="ref-37-2"></a>

[2] Vocke H. *The Practical Test Pyramid*, 2018-02-26. Ham Vocke's article on Martin Fowler's site, used here for layered organization. [Article](https://martinfowler.com/articles/practical-test-pyramid.html)

<a id="fn:r37-sqlite"></a>
<a id="ref-37-3"></a>

[3] SQLite. Read and write transactions, including `BEGIN IMMEDIATE`. Verified 2026-11-11. [Transaction](https://www.sqlite.org/lang_transaction.html)

<a id="fn:r37-mock"></a>
<a id="ref-37-4"></a>

[4] Python Software Foundation. Object replacement, specifications, and where to patch. Verified 2026-11-11. [unittest.mock — mock object library, Python 3.12](https://docs.python.org/3.12/library/unittest.mock.html)

<a id="fn:r37-fixtures"></a>
<a id="ref-37-5"></a>

[5] pytest developers. Fixture scope and teardown. Verified 2026-11-11. [How to use fixtures, pytest 8.3](https://docs.pytest.org/en/8.3.x/how-to/fixtures.html)

<a id="fn:r37-flaky"></a>
<a id="ref-37-6"></a>

[6] pytest developers. System state, isolation, and order dependencies. Verified 2026-11-11. [Flaky tests, pytest 8.3](https://docs.pytest.org/en/8.3.x/explanation/flaky.html)

<a id="fn:r37-monkeypatch"></a>
<a id="ref-37-7"></a>

[7] pytest developers. Replacement and automatic undo after a test. Verified 2026-11-11. [How to monkeypatch/mock modules and environments, pytest 8.3](https://docs.pytest.org/en/8.3.x/how-to/monkeypatch.html)

<a id="fn:r37-hypothesis"></a>
<a id="ref-37-8"></a>

[8] Hypothesis. Rules and invariants for multi-step tests. Verified 2026-11-11. Used as background for a possible extension. [Stateful tests](https://hypothesis.readthedocs.io/en/latest/stateful.html)

<a id="fn:r37-reports"></a>
<a id="ref-37-9"></a>

[9] pytest developers. JUnit XML output and timing conventions. Verified 2026-11-11. [Managing pytest's output, pytest 8.3](https://docs.pytest.org/en/8.3.x/how-to/output.html)

<a id="fn:r37-coverage"></a>
<a id="ref-37-10"></a>

[10] coverage.py. Branch execution statistics. Verified 2026-11-11. [Branch coverage measurement, version 7.6.1](https://coverage.readthedocs.io/en/7.6.1/branch.html)
