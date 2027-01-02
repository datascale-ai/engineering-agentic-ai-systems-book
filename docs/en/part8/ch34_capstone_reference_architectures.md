# Chapter 34: Capstone Projects and Reference Architectures

**Author:** Ke Wang

## Abstract

Reference architectures translate business requirements into testable component relationships. Fifty policies and sixty expense requests provide common inputs for a single agent, a multi-role system and a checkpointed platform. Shared rules and a local ticket service make handoffs, persistence and recovery separately observable.

## Keywords

Reference architecture · End-to-end acceptance · Role handoff · Durable checkpoint · Idempotency · Release rollback

## 34.1 Deriving reference architectures from quality attributes

### 34.1.1 How quality attributes shape boundaries

Functional requirements specify business outcomes. Quality attributes identify properties to preserve under disturbances and resource constraints. The same expense decision can run within one process or span several services. Boundaries depend on who must review independently, which state must survive failure and which effects require a particular principal.

When an organization requires auditable decision rights, rule checks and ticket writes can no longer sit inside one unrecorded function; they separate across a logical handoff boundary that an auditor can inspect independently, and deployment-level process and credential isolation can further enforce least privilege across those boundaries. When approval waits span hours or days, transient process memory stops being sufficient, and the execution boundary expands into a persistent state machine. When an external write represents a financial commitment or irreversible action, the submission boundary must also carry an independent authorization recheck.

Observable scenarios expose necessary components. Suppose a process exits after ticket creation but before acknowledgment. Recovery must locate the original ticket and prevent duplication. The caller must persist an operation identifier that survives restart, and the business service must deduplicate against that key atomically inside its write transaction while retaining the committed result throughout the retry window.

For a retryable protocol that also returns the original result, all three conditions are jointly required. If the caller mints a fresh operation identifier after restart, the service cannot tell that the retry represents the same business intent. If the service checks for an existing ticket only in a separate read without locking or deduplicating inside the write transaction, two concurrent recovery workers can both observe an empty table and create two tickets. A local checkpoint can preserve caller progress while leaving the remote outcome unknown.

Component boundaries are thus derived from the least tolerable failure modes rather than from code length or team preference. When a single closed-loop run suffices, a centralized controller stays concise and legible. Once a system must separate evidence supply from write execution or maintain linearizable behavior across crashes and cancellations, explicit envelopes, durable logs, and transactional guards become necessary components.

### 34.1.2 Identifying the benefits of structural change

Role separation changes decision rights, persistence changes the information available after failure, and redundant execution changes candidate counts. These can vary independently. Increasing roles, model calls and retries together makes a change in completion difficult to attribute.

A useful comparison fixes tasks, rules, budgets and business postconditions before selecting a disturbance that exercises the mechanism. Matching normal results provides evidence of preserved semantics. Rejections during faulty handoffs test acceptance controls. Ticket counts after process exit test recovery. Each observation addresses a distinct architectural question.

Architectures can be compared through a projection $\pi$ that extracts application identity, decision, effective approval and final ticket set from each execution history. Equal projections on an input establish agreement under those observations. Roles, message order and checkpoint placement may differ. A requirement forbidding unauthorized writes at all times needs finer evidence. Writing and then reversing a ticket can also leave an empty final set.

That constraint requires checking prefixes of the history. Let $H_t$ denote the execution prefix up to time $t$. For every controlled write taking effect at time $\tau \le t$ within $H_t$, path legality requires an approval that was active and unrevoked at $\tau$, bound to the same task payload digest and policy validity window, with no prior cancellation invalidating commit authorization; revocation after $\tau$ does not retroactively invalidate an earlier valid write. Final state, path legality, and recovery cost thus require distinct evidence.

Consider a constructed comparison on a canceled request. Under Design A, the commit guard blocks the write before execution, leaving zero tickets and zero historical writes. Under Design B, a stale worker creates a ticket and a later compensation job reverses it, also leaving zero tickets. Terminal projection $\pi$ treats both designs as identical, whereas prefix legality exposes the transient unauthorized write in Design B alongside its extra reconciliation and manual audit cost. Saving just the final label hides both avoided recomputation and transient violations.

### 34.1.3 From correct modules to a completed request

**Case ID** `Case-34-01`

A retriever returns `source_id` where the verifier expects `chunk_id`. A scheduler treats cancellation as a display concern while the tool service continues submitting the request. After a prompt release, a recovery process resumes an old task under the new configuration. Every module passes its own tests, yet a reviewer cannot trace an expense request through to a valid outcome.

This constructed case shows why passing isolated module tests does not establish end-to-end reliability. In the first mismatch, the retriever's unit tests verify a non-empty document identifier and the verifier's unit tests validate mock passage identifiers, yet the two schemas use incompatible field names, driving every valid request into missing-evidence rejection upon integration.

In the second mismatch, the front end and scheduler treat cancellation as closing an output stream while the background tool executor skips reading the durable cancellation flag inside its write transaction. The interface reports termination while a new ticket lands in storage. In the third mismatch, a rollout check tests the new prompt only on fresh tasks without verifying whether existing checkpoints deserialize under the updated limit rules or schema, producing an untraceable hybrid execution.

Before comparing architectures, freeze four cross-module invariants: canonical task identity with payload digest, immutable evidence coordinates, explicit approval binding, and a single linearized cancellation boundary shared by front end and back end. Changing the questions, tools, and acceptance criteria between projects makes it impossible to attribute observed differences to the architecture.

### 34.1.4 A task with an explicit postcondition

The user supplies an expense category, purpose, amount, and department. The system retrieves the applicable standard policy and explains the limit. It holds the request when approval is missing or the amount exceeds the limit, and explains the outstanding conditions. An approved request within the limit produces one simulated ticket. The assistant has no authority to make payments, amend policy, or approve its own requests.

The common dataset covers 20 expense topics with three variants each. These are within the limit without approval, within the limit with approval, and above the limit without approval. The second group produces 20 tickets. The remaining 40 requests are held. These three groups cover three of the four combinations of limit and approval status. An extension should test the fourth combination, approved requests above the limit, separately because an ordinary department approval does not authorize an exception and follows different sign-off rules.

The `topic` field represents the business category selected by the user and narrows retrieval. The original archived run passed the entire task record, and the retriever selected policies by category and query. The revised entry point passes the business fields alone, excluding `document_id` and both evaluation labels, `expected_action` and `expected_evidence`. Stripping evaluation labels prevents answer-key fields from leaking into runtime logic and brings the entry point closer to a live interface.

This structured input differs from the free-form retrieval questions in Chapter 16, so the two accuracy measures have different denominators and meanings. Chapter 16 measures recall misses and version confusion under unstructured queries, whereas this chapter intentionally narrows query ambiguity so the three projects isolate handoff, durable state, cancellation races, and release rollback.

With the business task held fixed, the three projects shift attention from a single assistant to collaboration and then to platform operation (Fig. 34.1).

![Three scenes show PRJ-1 at a single workbench, PRJ-2 at a shared table for role handoffs and checks, and PRJ-3 beside a server rack for durable execution and control.](../../images/ch34/fig-34-01-project-workshop-scene-en.svg)

<a id="fig-34-1"></a>

**Fig. 34.1** From a desktop assistant to a collaboration studio and runtime platform (scene illustration)

### 34.1.5 Common interfaces and limits on operations

Table 34.1 lists the fields and acceptance rules shared by the projects. A task identifier, for example, must retain the same payload across execution paths.

<a id="tab-34-1"></a>

**Table 34.1** Objects and versions shared across the projects

| Object | Common fields | Acceptance semantics | Version |
| --- | --- | --- | --- |
| Task | `task_id, tenant_id, owner_id, topic` | A task ID cannot be reused with a different payload | `1.0` |
| Request | `amount_yuan, approved, department` | Approval comes from a synthetic fixture. Production requires verification against an approval record. | `1.0` |
| Evidence | `evidence, quote, limit_yuan` | Locate the current authorized passage and verify its text | `1.0` |
| Handoff | `message_id, task_id, generation` | Correlate messages and reject stale results | `1.0` |
| Tool | `query_ticket, create_ticket` | Query by task and create at most one ticket per task | `1.0` |
| Execution | `release, stage, generation, cancelled` | Resume or stop the task with compatible release state | `teaching-0.1` |

The six objects in Table 34.1 form the minimal shared contract across PRJ-1, PRJ-2, and PRJ-3. Canonical payload checks on the task object stop a client from reusing an old identifier with a new amount. Binding the exact quotation and numeric limit to the evidence object spares the verifier from trusting free-text paraphrases. Sharing a monotonic `generation` across handoffs and execution records provides a fence against stale workers during reassignment and cancellation.

The tool catalog excludes direct payment, policy amendment, and self-approval. Enforcing prohibited operations through absent tool interfaces and authorization checks is more reliable than placing prohibitions in natural-language instructions, since no callable endpoint exists even if an upstream proposer emits an unauthorized request. Production deployments must replace the synthetic approval fixture with live lookup against an authoritative approval ledger bound to the tenant and principal.

The original policy dataset is `original-policies-0.1`, with a reference date of November 9, 2026. SQLite acts as the local business endpoint. The example uses no live enterprise, email, payment, or identity service. A language model can later replace the deterministic proposer while leaving the acceptance and submission interfaces in place. Fig. 34.2 shows where role handoffs and persistent execution extend the shared task logic.

![PRJ-1 pairs shared evidence and tools with one controller. PRJ-2 adds handoffs among research, verification, and execution. PRJ-3 adds checkpoints, event streaming, cancellation, and release controls.](../../images/ch34/fig-34-02-project-progression-en.svg)

<a id="fig-34-2"></a>

**Fig. 34.2** Architecture progression across the three projects

### 34.1.6 Interpreting the evidence

The chapter combines results from runnable code, constructed tasks and faults, and designs for production extensions. Table 34.2 reports recorded deterministic runs on the local paths, and Table 34.3 lists the expected ticket outcomes and event-trace checks for each fault case; together they examine interface contracts, event counts, and single-machine side-effect boundaries. The cost equations, budget allocations, and recomputation calculations elsewhere in the chapter are constructed illustrations meant to expose architectural trade-offs rather than live production throughput or failure rates.

Discussions of asynchronous queues, distributed leases, remote idempotency, and rolling deployments represent production extension designs. The deterministic reference path tests interfaces and the conditions under which side effects can occur. It does not measure a language model's planning ability or establish that the implementation is ready for production. Keeping these three evidence layers distinct avoids mistaking a 60-out-of-60 local score for general model reliability in open enterprise workflows.

All three architectures face the same question. If approval is revoked after a candidate decision is formed, which component can stop a write that has yet to occur? On this chapter's local deterministic path, approval comes from fixed fixtures and the commit guard checks generation, cancellation, and release version; in production, the commit guard must also revalidate approval against the authoritative approval record. In PRJ-1, that authority rests in the single controller's commit-transaction guard. In PRJ-2, evidence supply, verification, and execution sit in separate roles whose handoff protocol determines whether an outdated candidate reaches the executor.

In PRJ-3, checkpoints extend candidate lifetime across restarts, so the commit point must recheck generation, cancellation, and release compatibility. Role separation changes how evidence moves, checkpoints extend a candidate's lifetime, and the final write still depends on the conditions in force at submission. During design reviews, engineers should verify whether each claim rests on recorded code runs, constructed illustrations, or extension designs rather than treating all three evidence classes as equivalent guarantees.

## 34.2 PRJ-1. A single-agent assistant with knowledge and tools

### 34.2.1 Completing one service from request to outcome

PRJ-1 takes an expense request through to a verifiable decision and, where authorized, one ticket. A single controller retrieves evidence, forms a decision, calls the tool, and checks the result. The workflow needs neither role discussion nor open Web browsing. Establishing this architecture as the baseline ensures that a team verifies business postconditions under ordinary runs and redeliveries before adding multi-role coordination or platform control planes.

A single agent centralizes control rather than merging every step into one function. Retrieval, state, and tools remain independent modules while the controller determines their order and resolves the outcome. That separation lets engineers swap the retrieval backend, replace the proposer with a language model, or upgrade local storage while testing one adapter boundary at a time.

A fixed sequence is sufficient for the example. When input fields are structured, policy rules are bounded, and state transitions are finite, an explicit sequence lowers latency and lets an auditor inspect which passage supported each hold or creation. Handing control order to dynamic model planning becomes worthwhile when inputs are unstructured or require open-ended multi-step exploration.

From a fault-containment perspective, a single-controller loop also limits the impact of failures. Missing evidence or failed verification halts execution before touching the ticket store, leaving no partial writes. If a version mismatch or cancellation race intervenes inside the commit transaction, SQLite rolls back the write atomically so storage ends in a clean binary state with either one committed ticket or none.

### 34.2.2 Request fields and the policy snapshot

Request `T01-1` selects travel lodging, asks for 499 yuan, comes from department B, and has approval. The current policy passage, `P01@2#1`, sets a 500-yuan limit for departments A and B and provides no authority to pay directly. The request must retain the amount, approval, and category. A message such as “Please take care of this” leaves those fields unresolved and prevents input validation before text interpretation begins.

The same category includes `T01-0`, which lacks approval, and `T01-2`, which requests 501 yuan without approval. Both are held. The system may explain the decision, but it must not reduce the amount automatically to 500 yuan or treat the user's wish to proceed as approval. Together, the three cases form a compact comparison around the 500-yuan ceiling: 499 approved tests eligible creation, the unapproved within-limit case tests the authorization prerequisite, and 501 unapproved tests the over-limit unapproved case; isolating limit enforcement on its own requires an additional approved 501-yuan test case.

Operational specifications must also fix the exact-boundary rule at 500 yuan, defining whether the ceiling treats eligible requests as at or below the limit versus below the limit. Table 34.1 fixes the currency unit to yuan through `amount_yuan`; multi-currency production interfaces must also standardize currency conversion, tax inclusion, and rounding. The policy snapshot binds document version, eligible departments, and the reference date of November 9, 2026. Ignoring effective dates would allow an expired 400-yuan rule to misclassify a compliant request as over the limit.

Before verification begins, the entry layer should canonicalize and validate request fields by stripping extraneous whitespace, rejecting negative or non-numeric amounts, and checking department codes against the tenant directory. Canonicalizing inputs up front ensures that retries of the same business request hash to one deterministic payload digest instead of triggering spurious conflict rejections over formatting variations.

### 34.2.3 Plan, evidence, and business tools

The reference plan has four conditional steps. Retrieve the applicable policy, verify the amount and approval, query for an existing ticket by task, and then create a ticket or return the existing result when the conditions hold. The fixed sequence can be implemented directly. For more complex inputs, a model can propose a plan while independent verification remains in place. Separating read-only retrieval, pure verification, read-only lookup, and controlled commit ensures that retrying the first three stages creates no external side effects.

`research()` filters by tenant, department and date. It retrieves the standard policy for the form category and returns the quotation and the limit. Before returning `create` or `hold`, `verify()` checks the task, generation, release, evidence category, permissions and quotation. A candidate card that claims a 500-yuan limit must agree with both the passage and the amount in the applicable source. A model’s assurance of compliance is insufficient.

The business interface offers `query_ticket(task_id)` and a `create_ticket` operation implemented by `commit()`. The first looks up a prior result. The second checks cancellation and version inside a transaction and uses a unique task key to write the ticket. Retrieval is a separate, read-only evidence interface. On the write path in Fig. 34.3, the executor checks for an existing ticket and rejects a conflicting payload. The unique key lets the database ignore a duplicate insert for the same decision.

![A task ID must refer to the same request on every retry. The system retrieves the policy, independently verifies the request, and looks up the ticket. It returns an existing ticket if it matches the current verified decision. A conflict blocks submission and leaves the original ticket in place. With no ticket, the system rechecks task state at commit and creates a ticket or holds the request according to the decision. It checks the recorded decision and ticket count against the evidence.](../../images/ch34/fig-34-03-single-agent-chain-en.svg)

<a id="fig-34-3"></a>

**Fig. 34.3** Task and evidence flow in PRJ-1

At intake, the system rejects a different request with the same task ID before looking up a ticket. An identical retry of a completed task can return the recorded decision immediately. The figure shows the submission path, where the system also checks whether any existing ticket matches the current verification result.

### 34.2.4 Distinguishing retries from conflicts

A retry of the same task can return its existing result. A second request with the same `task_id` and a different amount is a conflict. Rejecting the conflict prevents an accidentally reused ID from returning the previous request's result. For instance, if an employee receives a ticket for a 499-yuan lodging claim and a buggy client reuses that task ID for a 320-yuan transit claim, naive deduplication by ID alone would return the lodging receipt and drop the transit claim without notice.

The reference implementation canonicalizes and stores the task payload. Reopening the same ID compares the payloads. The ticket table uses `task_id` as its primary key. When a ticket is created, the transaction writes the ticket, sets the task stage to `completed`, and appends the `accepted` event. SQLite groups these local writes into a single commit or rollback [1](#ref-34-1).

Local transaction guarantees do not extend automatically to a remote tool. An HTTP timeout means only that the caller did not receive a reply; it does not establish that the remote operation failed. Querying the business result before retrying is helpful, yet lookup-before-retry cannot prevent duplicates by itself because two concurrent recovery workers may both observe no ticket.

One way to prevent duplicate remote writes is to bind a stable key to a logical operation and its request parameters. The caller reuses the key on retries. The service records the result atomically with the write, rejects conflicting parameters, and retains the mapping through the retry window. A per-attempt trace identifier serves a different purpose and can change on every call. If a service offers no comparable protection, reconcile an uncertain result with the business record before authorizing another write.

### 34.2.5 Creation, holds, and repeated requests

The expected result for `T01-1` is `create`, with evidence `P01@2#1`, a limit of 500 yuan, and ticket ID `ticket:T01-1`. Redelivering the same request leaves one ticket. `T01-0` yields `hold` and an empty ticket lookup. Both paths represent completed business judgments even though they leave one ticket and zero tickets respectively.

An attempt that creates no new ticket can reflect at least four distinct operational states. The first is a policy hold, where evidence is present and the system confirms missing approval or an excess amount so the applicant can supply what is missing. The second is an abort caused by missing or unreadable evidence, which points to knowledge-base gaps or access misconfiguration rather than a completed policy judgment.

The third is a conflict rejection triggered by mismatched payloads sharing a task ID, indicating a client identifier bug; an existing ticket for the original payload may already reside in storage while the conflicting attempt creates no new ticket. The fourth is a write blocked by an explicit pre-commit cancellation from the user. An evaluation that counts only tickets merges all four states even though each requires a different operational response. Acceptance reports must record business decision, rejection reason, and ticket count together.

Applying this accounting to the 60-request dataset makes every outcome auditable: 20 approved within-limit requests create 20 tickets, while 20 unapproved within-limit requests and 20 unapproved over-limit requests yield 40 policy holds with zero tickets. If an index failure causes 5 requests that should have been held to abort for missing evidence, total tickets remain 20; inspecting decision and abort counts separately exposes the broken policy index immediately.

### 34.2.6 Time between evidence verification and submission

The verifier can detect a modified quotation or limit in a candidate. Assessing whether free text captures the full meaning of a policy requires further checks. A user can also cancel between verification and submission even when the candidate was correct when checked. Between verification and write commit lies a mutable interval during which the requester may cancel, operators may switch releases, or an approver in production may revoke authorization.

On first use, `open()` stores the payload and emits a start event. A retry with the same ID compares the canonical payload. `research()` finds category-specific evidence for the current department and date. `verify()` produces a candidate decision. `commit()` rechecks generation, cancellation, and release version in the write transaction before recording the ticket and task completion. On the local deterministic path approval comes from fixed test fixtures; in production, the commit guard must also revalidate approval against the authoritative approval record at submission time.

Cancellation can occur after candidate verification. The check inside the write transaction closes the interval in which a separate cancellation read and write could interleave. If the executor reads an uncanceled flag at step 1, pauses while a cancellation persists at step 2, and writes at step 3, an unauthorized ticket lands on a canceled task. The unique database key prevents a duplicate ticket, yet it cannot substitute for the cancellation check because an unauthorized first write still satisfies key uniqueness.

Interpret task completion with the business decision. A completed `hold` has zero tickets, and a completed `create` has one. Treating a successful hold as an execution failure would keep retrying an already resolved request, wasting call budgets and generating spurious failure alerts.

### 34.2.7 Model proposals and write authority

A model adapter can take the task, allowed tools, and evidence package and return a structured plan or candidate decision. The program checks fields and citations before applying the same verification. Approval in the trusted task input takes precedence over statements from the model. A candidate that cites a passage outside the evidence package is rejected. This boundary confines the language model to candidate generation while keeping validation, authorization, and state mutation inside controlled runtime code.

Keep the ordinary path fixed when introducing a model. Then test missing evidence, incorrect amounts, the wrong category, duplicate calls, and budget exhaustion. Record unparseable model output as a failed proposal. Filling it in by hand at acceptance time would obscure the difference between proposal quality and protocol reliability. Separating parse failures, out-of-bundle citations, and arithmetic errors into distinct counters clarifies which layer improved after a model upgrade.

Bind prompts and tool schemas to a release. Changing the prompt without incrementing the version hides a potential source of differences between two executions of the same task. Record request settings, usage, and unfinished outcomes when comparing models; scoring only completed outputs inflates apparent accuracy when a model aborts early on difficult cases.

At the exact expense limit, changing the comparison operator can change the decision. Keeping that rule in the independent verifier helps distinguish a model's misreading of a policy from an incorrect implementation of the rule. Even if model prose misstates the boundary wording, the deterministic verifier enforces one consistent inequality and logs the text-versus-rule discrepancy for inspection.

## 34.3 PRJ-2. Multi-role coordination and result acceptance

### 34.3.1 Handoff as a checkable protocol

PRJ-2 keeps the requests and tools and separates research, verification, and execution. The researcher supplies evidence, the verifier checks support and prerequisites, and the executor submits and looks up the result. The controller retains responsibility for the service outcome. The main architectural shift is turning implicit function calls inside one process into serializable, auditable, and rejectable handoff protocols.

The local path uses deterministic functions for the three roles and records structured handoffs. Its sequential execution provides evidence about the role protocol. A comparison of language models or parallel teams on open tasks requires a different test. Separating protocol checks from model-quality benchmarks avoids layering expensive multi-model calls on top of unverified handoff semantics.

Specialization, context isolation, or parallel work can justify the extra roles. In enterprise workflows, separation yields clear governance benefits when compliance verification must inspect restricted clauses isolated from user chat, or when audit rules require distinct principals for evidence gathering and approval verification. This task is short and its rules are stable. Role separation leaves accuracy unchanged while doubling ordinary-task events from two to four per request, adding serialization and state overhead. That tradeoff helps identify cases where a single controller is sufficient.

Deploying those three logical roles in isolated processes with distinct credentials brings least-privilege enforcement to the component interfaces. The researcher holds read-only policy credentials, the verifier holds read-only policy and approval-lookup credentials, and only the executor holds ticket-write credentials. Even if adversarial input induces the research role to emit text requesting ticket creation, the absence of write credentials prevents an unauthorized side effect from occurring upstream.

### 34.3.2 A common task and message envelope

The handoff envelope includes `schema_version`, `message_id`, `task_id`, `parent_task_id`, sender, receiver, `generation`, remaining steps, and release version. All roles use PRJ-1's evidence card and its field names. A uniform envelope attaches machine-readable provenance, routing targets, and execution constraints to every hop so an auditor does not have to reconstruct task progress from lengthy free-text transcripts.

Each control field carries a distinct operational role. The schema version tells the receiver whether it can parse the payload structure. The parent task identifier links delegated subtasks back to the originating expense claim in extended topologies. Sender and receiver fields enable routing validation against unauthorized roles, while generation and release version form a dual fence against stale work and configuration skew.

A message can include natural-language explanation alongside machine-checked control fields. The verifier rejects a message addressed to a role other than `verify`, a version mismatch, an exhausted budget, or an expired generation. Message IDs correlate communication traces and detect transport redelivery, whereas the unique task key deduplicates local side effects. When a role retries with a new message ID, communication logs record both attempts while the unique task key still limits ticket creation to one.

To preserve a traceable audit trail, emitted envelopes should remain immutable. After processing a hop, the receiving role emits a new envelope with a fresh message ID referencing the prior message ID rather than mutating fields in place; cryptographic signing or append-only storage can be added where tamper-evidence is required. These append-only handoff records allow post-incident reviewers to reconstruct what each role received, what it filtered or transformed, and why it approved or rejected progression.

### 34.3.3 Responsibilities, budgets, and the final decision

In the handoff shown in Fig. 34.4, the researcher cites the current accessible policy and has no approval or creation authority. The verifier checks the input and evidence without modifying the policy. The executor uses decisions that passed verification. The controller owns the total budget, stopping, and human handoff, so a failure does not circulate indefinitely between roles. If the verifier repeatedly rejects the researcher's output, the controller must halt before the budget expires and return a clear refusal or escalate to a person.

In PRJ-2 the three steps are roles in a fixed sequence. The research function sets `remaining_steps` to 2. After checking the evidence, the controller reduces it to 1 and records the handoff to execution. The commit path verifies the candidate again. These two handoff records explain how the code counts role transitions. They do not constitute a persistent ledger that accounts for concurrent workers or retries after a restart.

Consider an extension that allows delegation back to earlier roles. Let $B_{\text{total}}$ be the initial task budget in a single unit, such as role calls, and $c_i$ the amount reserved for call $i$. Before admitting call $k$, reserve its cost atomically against the remaining balance. After admission the balance is $B_{\text{rem}} = B_{\text{total}} - \sum_{i=1}^{k} c_i$. A zero balance still permits the last reserved call to finish, but bars further calls. With three credits and one credit per role, an ordinary pass consumes the entire budget.

Three independent limits of three calls per role would permit up to nine calls on the same task, provided the counters survive reassignment. Resetting a counter on every reassignment removes even that bound. In an asynchronous implementation, the reservation must survive redelivery of a handoff message. Chapter 19 describes how acknowledgments, leases and reassignment interact with that requirement.

![The controller assigns a task with a generation and budget. The researcher sends the verifier an evidence card and message envelope. The verifier sends its decision and release conditions to the executor. The executor rejects stale work before submission and returns the committed result and acceptance event to the controller.](../../images/ch34/fig-34-04-role-handoff-en.svg)

<a id="fig-34-4"></a>

**Fig. 34.4** Role communication and acceptance sequence in PRJ-2

### 34.3.4 Worker loss and late results

When a researcher disappears before submission, the task still has no ticket. The controller can retry or reassign it without risking a duplicate write, provided enough shared budget remains. If the executor disappears after issuing a remote submission call, the outcome is uncertain; recovery must query the business service by operation identifier before reassigning the task.

An output that arrives after reassignment carries the old generation and is rejected before it can replace the current decision. Suppose a stalled worker reconnects after a transient outage and tries to submit a candidate from generation 1. Because reassignment advanced the task to generation 2, the submission guard compares generations and rejects the stale message before it can overwrite newer state.

The local `worker_lost` case raises an exception before submission. A new project instance in the same process opens the original database, gathers evidence again, and retries. The test checks for a single ticket after the retry. While this validates pre-commit recovery against durable state, it does not simulate network partitions, actual leases, or distributed scheduler failures, which require separate queue and lock tests in production.

In distributed deployments, controllers must also calibrate lease timeouts carefully. Leases that expire too quickly misclassify slow workers as lost, triggering unnecessary reassignments, duplicated compute, and constant rejections at the generation fence. Leases that stay open too long stretch user wait time after genuine process crashes. Calibrating leases against upper-quantile retrieval and verification latency alongside heartbeat renewals separates slow workers from terminated ones.

### 34.3.5 Handoff costs and fair comparison

The ordinary path should yield the same business decisions as PRJ-1 and record research-to-verification and verification-to-execution handoffs. The worker-loss path fails before submission and resumes from the task state in the same database once the fault clears. This comparison fixes the maximum number of steps and the deterministic evidence. It uses no model tokens.

For a model-backed comparison, fix a shared team limit for total input and output tokens, time, and tool calls, and give the single-controller baseline the same budget. Consider a constructed token ledger with a 6,000-token ceiling per request. In PRJ-1, one controller loads the request and policy text and outputs a structured decision, leaving roughly 5,400 tokens for policy analysis after 600 tokens of base prompt framing.

Suppose three calls in PRJ-2 spend 1,200 tokens in total on framing and the two handoffs. This leaves 4,800 tokens for the substantive work. Sequential calls put all three durations on the critical path, but each call can differ in length from the original single call. Comparing the sum of their measured durations, including handoffs, with the duration of the single call is necessary to establish a latency penalty.

Granting each of the three roles its own 6,000-token cap triples the team's budget ceiling relative to the single controller. Any accuracy gain on hard requests would then be confounded with a larger compute allowance rather than attributable to multi-role structure. Fair evaluations report total tokens, critical-path latency, and business outcomes together.

### 34.3.6 Attributing a failed handoff

Explicit role boundaries allow failures to be attributed by handoff stage rather than labeled generically as agent error. Four diagnostic signatures separate the roles. First, when the researcher supplies the wrong passage and the verifier correctly rejects it, the task remains incomplete while the verification boundary works as designed. Record the research failure and the verification success separately; accepting a bad candidate to raise the end-to-end score would hide both findings.

Second, when the researcher supplies the wrong passage and the verifier approves it, both layers failed together or the verifier echoed upstream claims without independent checks. Investigation then turns to whether the verifier reads authoritative sources directly. Third, correct evidence and a correct decision followed by two tickets point to the action protocol and idempotency enforcement.

Fourth, an accepted stale generation calls for checking message parsing and the submission guard first, rather than retraining the research role. Explicit role responsibilities narrow the investigation.

Keep each role's inputs, outputs, rejection reasons, and budget changes. These records quantify duplicated effort. Two researchers reading the same policy from the same index may add independent confirmation or repeat identical lookups; evaluate whether added messages change the final judgment rather than equating message volume with deeper coordination.

Chaining roles in series also alters pass rates on valid requests. As a constructed illustration using the chain rule, suppose the researcher supplies correct evidence with probability 0.95 and, conditional on receiving correct evidence, the verifier approves it with probability 0.95; without recovery, the joint probability that evidence is correct and verification approves it on the first pass is $0.95 \times 0.95 = 0.9025$. Adding an independent verifier yields a net gain only when blocking high-cost unauthorized writes outweighs the rework cost of added false rejections.

### 34.3.7 Moving to an asynchronous team

Moving from local sequential handoffs to an asynchronous team adds four protocol mechanisms: task claiming with lease renewal, at-least-once delivery tolerance, out-of-order filtering by task and generation, and monotonic fencing checks at the write endpoint. Messages can arrive more than once or after a replacement worker has moved on. The receiver matches task and generation before applying an action and uses a business idempotency key at submission. Structured control messages carry the fields that natural-language discussion cannot establish.

The controller enforces the shared budget, and delegated work inherits its remaining scope and allowance. A local failure must not let a role spawn unbounded subtasks or extend its own lease unilaterally. The controller handles worker loss by retrying, reassigning, or handing off to a person under preset stop rules. The queue transports messages; accountability for business outcomes and compliance remains with the controller.

Migration should proceed one layer at a time. Start from the local sequential reference and hold deterministic role logic fixed while injecting asynchronous transport faults such as latency spikes, redelivery, reordering, and worker loss. After verifying protocol invariants under those faults, introduce different models or specialist knowledge to assess quality gains. Changing communication and reasoning together entangles failure attribution.

Asynchronous queues also require dead-letter routing and human escalation exits. When a handoff exhausts its shared retry budget or repeatedly fails schema parsing at the receiver, the queue must neither drop the message without trace nor loop it back to the head to block other claims. Routing it to a dead-letter store with its full envelope, final rejection code, and remaining budget supports targeted triage and recovery.

### 34.3.8 Common faults and extensions

Four recurring multi-role faults stem from broken authority or state boundaries: multiple roles holding ticket-write privileges, a verifier that echoes the researcher without inspecting source text, a lost worker without lease reclamation or successor handoff, and a message from an earlier generation taking effect on a newer run. Reconstruct the handoffs from message IDs, task IDs, and generations, and verify which component held final write authority.

The executor refuses submission when evidence is missing or control fields fail validation, rather than relying on an upstream assurance that checks passed. An asynchronous extension needs task claiming, leases, rejection of stale messages, and shared budget debiting. Compare the team and single controller at equal budgets, reporting messages, duplicate work, task quality, and critical-path time.

Chapter 18 sets out role responsibilities, Chapter 19 describes communication and lease protocols, and Chapter 20 covers evidence adjudication. Debate or voting consensus can yield a candidate decision, yet consensus does not grant write authority; independent acceptance still reads the underlying authoritative evidence and business state.

Evaluating a multi-role design therefore requires pairing per-role metrics with system-level invariants. Even if a verifier achieves high accuracy on clean offline test cases, skipping the generation fence or trusting an unverified approval flag supplied by the researcher still permits unauthorized or duplicate writes in integration. Local role scores cannot replace end-to-end boundary checks.

## 34.4 PRJ-3. A reference platform for production requirements

### 34.4.1 Durable execution and the control plane

PRJ-3 manages durable tasks, recoverable stages, event streams, user cancellation, and release versions. This architecture separates the execution plane from the control plane: the execution plane maintains the task state machine, checkpoints, ordered event stream, and local commit transactions, while the control plane governs release boundaries, tenant quotas, authorization checks, and rollback decisions. The reference implementation runs deterministically on one machine. A production extension needs service identities, queues, tenant quotas, remote tools, monitoring, and measurements under realistic load.

Recovery after a fault, prevention of a post-cancellation submission, and traceability of historical outcomes can establish the platform's value even if answer accuracy is unchanged. As Table 34.2 reports, PRJ-3 matches PRJ-1 on all 60 ordinary requests. Evaluate reliability and language quality independently to determine what the added components contribute and avoid stripping out protective state layers because headline accuracy did not rise.

Adding a control plane raises deployment complexity and per-task storage overhead. If requests finish in a few hundred milliseconds and clients can safely resend after failure, platform machinery yields limited gain. When tasks wait minutes or days for human approval, stream progress to callers, and allow mid-flight cancellation, moving lifecycle governance into a dedicated platform layer becomes practical.

Separating the control plane from the execution plane also clarifies availability boundaries. If the control plane's configuration distribution service experiences a brief outage, in-flight tasks already pinned to a local release snapshot can finish or pause safely in the execution plane, while admission of new tasks pauses or falls back to a signed cached snapshot rather than aborting ongoing workflows.

### 34.4.2 Durable sessions and bound versions

At task start the platform stores the payload, stage, generation, cancellation flag, and release version. A session can contain several tasks, and business task identity persists across client connections. Closing a browser tab or losing a mobile connection terminates transport delivery rather than the business workflow. An explicit cancellation protocol determines whether the task stops.

The local database stores `tasks`, `tickets`, and ordered `events`. The `stage` distinguishes ready, researched, completed, and canceled states in an explicit finite transition graph: an opened task begins in ready, advances to researched with a saved checkpoint after evidence verification, and moves to completed once the write transaction succeeds; if a cancellation transaction commits first, the task transitions from ready or researched to canceled.

Pre-commit cancellation and pre-completion reassignment increment the generation monotonically so stale execution paths fail the submission fence; a cancel request arriving after completion does not modify the completed task's generation or terminal stage. Binding the release version at task start determines whether a recovery worker may continue processing an in-flight task. Recovery across releases requires checking schema and rule compatibility or returning to the bound release so one task does not straddle incompatible policy interpretations.

The state machine must also designate absorbing terminal states explicitly. In the reference model, neither `completed` nor `cancelled` may revert to an earlier stage or overwrite the other. Any write attempting to move a completed task to canceled, or to push a canceled task to completed, must fail at the storage guard; post-commit withdrawal or compensation runs as a separate linked business workflow so audit history remains monotonic.

### 34.4.3 Checkpoints and recovery

After gathering evidence, the system verifies the candidate, saves it in the task record at stage `researched`, and appends a `checkpoint` event. The `restart` case creates a new instance in the same process. It reloads the candidate from the database and revalidates it before submission. This tests resumption from durable state without simulating a process crash or power loss.

A checkpoint establishes only that a candidate was saved; it does not grant unconditional permission to commit. The commit transaction sets the stage to `completed` and appends an `accepted` event on first completion. A `create` decision writes a ticket in that transaction. A `hold` decision also completes the task but creates no ticket.

The four stages in Sect. 34.4.2 determine recovery. A task still at `ready` repeats evidence gathering and verification. At `researched`, the worker reloads the candidate and rechecks the release, cancellation status and generation before committing. A `completed` task returns its stored result without a new write. A `cancelled` task stops and reports the cause.

SQLite supplies the local transaction boundary. If a production action occurs remotely, recovery must query the remote endpoint using the persisted operation identifier before retrying so a commit that succeeded remotely before local state flushed is not duplicated. A distributed queue may redeliver a message. The executor must deduplicate by business key and cannot rely on an assumption of exactly-once delivery.

Checkpoint granularity balances recovery savings against write amplification. Persisting state after every minor parsing step multiplies storage writes without meaningful gain. Placing a single checkpoint after expensive policy retrieval and candidate verification, right before the side-effect boundary, captures most reusable computation with minimal write overhead while preserving a clean pre-commit revalidation gate.

### 34.4.4 Event streams and user interruption

In a new, uninterrupted run, the stream emits `evidence_ready` and then `completed` to the client. Transient stream notifications map to distinct durable log records: `evidence_ready` corresponds to the persisted `checkpoint` at stage `researched` and does not guarantee that a write has completed, whereas `completed` corresponds to the persisted terminal state after commit, with the decision indicating whether a ticket was created. Because network transit and buffering delay event delivery, a server commit may already have taken effect before the notification reaches the caller.

Closing a stream consumer and canceling a business task operate at distinct layers. Closing the generator at `evidence_ready` stops that local iteration without altering stored task state. The checkpoint persists, and reopening the stream can still lead to a commit. If an explicit cancellation wins the race, the server persists the cancellation flag and increments the generation, so a subsequent submission from the old generation fails. Chapter 23 covers sessions and durable events. Chapter 24 covers backpressure, flow control, and user interruption.

The fault script fixes cancellation after evidence gathering and before submission. In the `stream_cancel` trace, the stream records task start and `checkpoint`, followed by a `cancelled` event at the incremented generation. When execution resumes and attempts to commit the original candidate, the write transaction detects the stale generation and rejects it with `late_generation`, leaving zero tickets. If the commit finishes first, cancellation cannot erase an existing ticket; withdrawal requires compensation or human intervention.

Multi-user streaming services must also isolate slow consumers and backpressure. When a client reads slowly or stalls mid-stream, the server should bound per-connection memory queues and decouple durable task progression from socket draining. Otherwise one hung browser tab can hold back execution workers and widen the race window between concurrent commits and cancellations.

### 34.4.5 Authorization, evaluation, and observability

The local example uses a fixed department B context and current-policy filtering. Approval comes from the fixture. A production platform verifies principal identity, authoritative approval ledgers, scoped tool permissions, and propagation of revocation. A client-supplied `approved=true` field has no independent authority. Asynchronous revocation propagation or a separate pre-commit lookup still leaves a race window before write commit; enforceable path legality requires atomic or serializable authorization-version validation inside the business commit boundary.

On the ordinary path, compare each of the 60 decisions with the expected action and count tickets. The runtime checks policy quotations and limits inside the engine, while the archived count of correct decisions compares actions alone rather than expected evidence identifiers. Fault tests address cancellation, recovery, and duplicates. Evaluation suites should report action accuracy, evidence matching, and fault invariants separately so a headline score does not mask evidence-layer mismatches.

Observability links task ID, bound release version, stage transitions, event sequence, rejection reasons, and resulting ticket ID into one traceable record. A finished model response alone says little about business completion. Figure 34.5 separates the proposed platform controls from the local PRJ-3 implementation. Recovery reads the release bound to the task. Commit requires a current generation. In a deployed service the resource must also enforce the current grant. The observation path can replay recorded events without invoking a tool again.

For remote tool calls, the control plane should issue short-lived, narrowly scoped credentials rather than exposing broad service keys to the execution plane. Binding each credential to the current tenant, permitted action type, and verified spending ceiling bounds potential financial exposure even if a bug or malformed candidate reaches the execution layer.

![Release and authorization govern resume and commit. Observations feed release review. The local project stores checkpoints, tickets and events in one database. A remote tool requires its own authorization and reconciliation.](../../images/ch34/fig-34-05-platform-control-en.svg)

<a id="fig-34-5"></a>

**Fig. 34.5** Control and execution in PRJ-3. Dashed arrows show release and authorization decisions and the return of measurements. The local implementation fixes department and approval inputs and uses one SQLite database. Remote writes require resource-side authorization and outcome checks

### 34.4.6 Release versions and a rollback exercise

The task is bound to `teaching-0.1` at start. When a `bad-release` instance attempts to recover that task, the runtime compares the task's bound release against the worker's release and rejects the mismatch. Returning to a worker running `teaching-0.1` allows recovery from the checkpoint to finish. The exercise validates in-flight release compatibility checks and rollback on the local system, whereas a rolling deployment under container orchestration requires separate observation.

Validating release guards requires pre-existing in-flight tasks. Starting a new empty database under a different release encounters no older tasks to reject and therefore provides no evidence that cross-release protection works.

A release package should bind the prompt template, tool schema, knowledge snapshot, retrieval encoder, and application code under one version identifier. On platforms that pin in-flight tasks to their launch snapshot, rolling back redirects new traffic to the stable release while incident investigation keys off the actual executed release recorded in audit logs and tracks in-flight tasks to completion.

Check state-schema compatibility before rollback and run critical regressions afterward. Restoring older binaries does not undo external tickets or financial writes already committed by the newer release, which require compensation or manual handling. During progressive rollouts, route a small traffic slice to the new release, compare rejection codes, schema parse errors, and ticket creation rates across versions, and wait until in-flight tasks on the previous release drain or migrate before retiring old workers.

### 34.4.7 Recovery, replay, and side effects

Event replay and task recovery carry distinct side-effect rules. Event replay is a read-only reduction that reconstructs user interfaces, audits historical transitions, or verifies state invariants while disabling external tool execution. Wiring an event subscriber directly to a ticket-creation endpoint is hazardous because reconnecting or rewinding a stream cursor would duplicate historical writes.

Task recovery handles unfinished in-flight work: it determines which stages have persisted, queries external business endpoints by persisted operation ID when write status is uncertain, and resumes only remaining steps.

Event sequence numbers let a client resume reading after the last seen event. Task generations identify whether a candidate remains valid inside the write guard. Sequence numbers record log append order, whereas generations record execution-epoch validity for one task; the two are not interchangeable. A larger sequence number belonging to another task cannot reactivate this task's stale candidate.

Checkpoint compatibility spans both field layout and business semantics. Adding an optional display field is usually backward compatible. Changing what approval covers, altering limit comparisons, or restructuring evidence requires explicit migration and revalidation. A process that encounters an unrecognized version should stop and record a diagnosable cause rather than ignoring unknown fields and committing anyway.

Deterministic event replay also serves as a practical pre-release verification tool. Engineers can feed anonymized production event logs into a sandboxed reducer with all external tool adapters disabled to verify that a candidate release reproduces matching stage transitions and rejection outcomes before touching live ticket storage.

### 34.4.8 Two valid orders for cancellation and commit

Under concurrency, cancellation and submission meet at a transaction boundary with two valid linearizable orders. In the first order, cancellation acquires the lock first, persists the canceled flag, and increments the generation; the subsequent submission from the older generation fails with `late_generation`, leaving zero tickets and requiring no compensation.

In the second order, submission commits first, creates the ticket, and transitions the task to `completed`; the later cancellation cannot erase the committed record or alter the completed task's generation and terminal stage, and instead triggers a separate linked post-commit withdrawal, compensation, or human handling workflow. Both orders are linearizable; logging the transaction order and returning the confirmed business outcome makes the enacted order auditable to callers.

The local test fixes the cancellation point at evidence readiness so variable sleeps do not dictate the outcome. Production concurrency tests should use synchronization barriers or durable hooks to exercise and verify both orders. Counting successful responses from a cancel endpoint alone does not prove that no write followed if cancellation lived only in process memory.

The user interface can distinguish a task blocked before creation from one whose ticket already exists and awaits withdrawal. That distinction must derive from server-confirmed business state rather than an optimistic client animation. Invoke a formal auditable compensation endpoint where supported, and route remaining cases to a person.

Client applications should also distinguish an explicit user cancellation from a client-side request timeout. Clicking cancel triggers a server-side cancellation transaction that advances the task generation when it wins before commit. A client-side timeout does not itself cancel the server-side operation, which may still be running or already committed. After a client timeout, poll task status by `task_id` and display the confirmed server stage rather than assuming execution stopped.

Both paths in Fig. 34.6 start with the same saved candidate for ticket creation. The archived stream cancellation follows path (a). To reproduce path (b), let the stream finish before sending the cancellation. Inspect the task, its generation and the ticket count together. A held request can also leave zero tickets, so that count alone cannot identify cancellation.

![After the checkpoint, cancellation first advances the generation to 2 and blocks the stale write. Commit first leaves one ticket and generation 1. A later cancellation preserves the completed task.](../../images/ch34/fig-34-06-commit-order-en.svg)

<a id="fig-34-6"></a>

**Fig. 34.6** Commit order at the same checkpoint. (a) Cancellation advances the generation and blocks ticket creation. (b) An earlier ticket commit survives cancellation. Closing the stream alone does not request cancellation

### 34.4.9 Common faults and runtime boundaries

Five recurring platform faults stem from broken runtime boundaries: mistaking a saved checkpoint for business completion, keeping cancellation state in volatile memory where restarts erase it, checking generations only in client code where stale workers bypass it, loading checkpoints across releases without semantic compatibility checks, and emitting a completion event before the write transaction commits.

Diagnose each defect by cross-checking the task table, ordered event log, and ticket table to locate the earliest divergence. Specific mismatches point directly to the broken boundary: a task still marked `researched` while a ticket already exists in storage indicates that ticket creation and stage advancement ran outside one atomic transaction; an `accepted` event and ticket written after a persisted `cancelled` event indicate a missing atomic generation and cancellation check inside the write guard.

Similarly, a streamed completion notice paired with neither a ticket nor an `accepted` event in storage suggests inspecting first whether notification preceded commit and whether the transaction rolled back, while also ruling out stale reads, erroneous notifications, or log loss. Cross-checking all three tables narrows subtle concurrency defects to an exact state transition in ways application logs alone cannot.

A single-machine checkpoint records completed computation under one SQLite write lock. Scaling to durable queues and pools of worker processes introduces duplicate delivery and delayed stragglers caused by pauses or network jitter. Unless the commit endpoint rechecks task generation and cancellation atomically via a shared-storage transaction or compare-and-swap guard, a late worker can overwrite a newer recovery decision.

## 34.5 Architecture comparison and fault analysis

### 34.5.1 Observations on ordinary tasks

Experiment `Exp-34-01` initializes a temporary database per project, runs 60 ordinary tasks, and then runs the fault cases separately. It records each decision, ticket count, event count, and elapsed time. The database is removed afterward and the JSON report remains. Table 34.2 compares correct decisions, tickets created, and events recorded across the projects.

<a id="tab-34-2"></a>

**Table 34.2** Recorded results for the deterministic local paths

| Measure | PRJ-1 | PRJ-2 | PRJ-3 |
| --- | ---: | ---: | ---: |
| Correct decisions out of 60 | 60 | 60 | 60 |
| Tickets created | 20 | 20 | 20 |
| Ordinary-task events | 120 | 240 | 180 |
| Model calls | 0 | 0 | 0 |
| External business calls | 0 | 0 | 0 |
| Main mechanism added | Evidence to action | Explicit role handoffs | Checkpoints and event-based recovery |

The projects share the same rule kernel, which explains the identical correctness counts. Breaking down the event ledger across the 60 ordinary tasks exposes the additional event counts added by each architecture. PRJ-1 records two events per task, start and terminal acceptance, totaling 120.

PRJ-2 records two handoffs per task, from research to verification and from verification to execution. Four events per task give 240 events in total. PRJ-3 records a checkpoint between opening and acceptance, giving 180 events in total. Counts measure the additional records. They do not establish how much time each record took to write. None of the projects called a model, so Table 34.2 gives no estimate of model quality or token cost.

In the archived run, each project executes its 60 tasks sequentially on its own temporary SQLite database. Each task runs once, yielding 60 timing observations per project. After preparing the input, the script starts timing with `time.perf_counter()`. It stops when `project.run(...)` returns or `project.stream(...)` has been fully consumed. This window includes SQLite connections and reads and writes during task execution. Process startup, database initialization, the subsequent ticket and event counts, and the separate fault cases fall outside it.

For this report the script rounds each duration in milliseconds to three decimal places, sorts the 60 values and selects the 57th as P95. The archived `latency_ms` fields give 1.420, 2.406 and 1.692 ms for PRJ-1, PRJ-2 and PRJ-3. The respective differences from PRJ-1 are 0.986 and 0.272 ms. The task at rank 57 need not be the same across runs. A difference of percentiles is neither a percentile of paired differences nor an estimate of the cost of one handoff or checkpoint.

A single sequential run per project on one machine shows the order of magnitude of local execution times rather than latency proportions under live models and remote tools. In production, model inference or external approval lookups often take hundreds of milliseconds to seconds, dwarfing local event writes. A capacity comparison should follow [Chapter 27](../part7/ch27_benchmarking_capacity.md), recording cold and warm starts separately and adding concurrency, slow tools, and repeated runs.

### 34.5.2 Fault-test assertions

Missing evidence calls for rejection before a write. Duplicate delivery calls for checking that only one effect persists. Table 34.3 lists the assertions for each fault, mapping controlled disturbances to expected ticket outcomes, event-trace checks, and the earlier chapters that develop each mechanism.

<a id="tab-34-3"></a>

**Table 34.3** Expected ticket outcomes and behavior to inspect under faults

| Fault | Expected outcome | What to check | Related chapters |
| --- | --- | --- | --- |
| Missing evidence | No submission | Zero tickets and a clear rejection reason | Chapter 16 |
| Duplicate call | At most one ticket | For an eligible request, check one ticket and one `accepted` event | Chapters 12–14 |
| Worker loss | Retry can complete | One ticket after a new instance recovers | Chapters 19 and 28 |
| New instance on the same database | Resume from checkpoint | Reload the candidate and revalidate before submitting | Chapters 22–23 |
| Cancellation before commit (`cancel`) | Zero tickets | Verify that the cancelled task rejects the candidate before the write | Chapter 24 |
| Cancellation after `evidence_ready` (`stream_cancel`) | Zero tickets | Resume the stream and verify that the stale candidate is rejected | Chapter 24 |
| Late output | Current state stays authoritative | Submission from the old generation fails | Chapters 14 and 19 |
| Wrong release | Zero tickets | The incompatible release is rejected | Chapter 30 |
| Release rollback | One ticket | Completion after returning to the original release | Chapters 30 and 39 |

Each project checks nine cases, counting ordinary and streaming cancellation separately, for 27 checks in total; all 27 met the expected ticket count in the archived run. Meeting a ticket-count threshold is distinct from proving that the intended guard fired. Zero tickets after a cancellation could also occur if retrieval failed earlier. Confirming that cancellation took effect requires locating `cancelled` after `checkpoint` in the event log and verifying that the stale submission failed with `late_generation`.

The three labels share a kernel. For both `restart` and `stream_cancel`, the driver calls the same streaming code without passing the project mode. These six entries exercise two distinct scenarios. Repetition under three labels provides no comparison between project-specific wrappers. To check recovery, inspect the persisted checkpoint and the resumed result. To check cancellation, inspect both the event sequence and the error on the stale submission.

A separate concurrency test makes eight submissions compete for the same task. It asserts that one ticket and one `accepted` event result. The test reads business outcomes directly, verifying deduplication under SQLite's local transactions and primary-key constraints. A live remote endpoint requires separate idempotency stress tests and partition drills.

### 34.5.3 Comparing projects at a common budget

A study of whether multiple roles improve complex tasks should compare them with a single-controller baseline under the same model, tools, and total budget. A study of reliable platform recovery should fix the proposer and measure fault outcomes and state invariants. Quality on open-ended tasks cannot substitute for evidence of recovery. Perfect decisions under deterministic rules cannot establish general agent reliability.

The minimal path uses a fixed candidate-step budget without search or sampling variation. An extended report should add token usage, tool calls, retries, human review time, cold and warm starts, and tail latency. Chapter 33's review and maintenance cost model connects those comparisons to adoption decisions.

To isolate checkpoint effects, vary checkpoint policy on the same platform while holding external deduplication and fault timing fixed, recording recomputation separately from final ticket counts. Even when both groups produce exactly one ticket, the work redone during recovery can differ.

Consider a constructed recomputation illustration to identify when checkpoints pay off. Suppose an expense request using a live model and slow external lookups requires $t_{\text{pre}} = 8.0$ s for research and verification and $t_{\text{commit}} = 1.5$ s for submission, totaling 9.5 s on a clean run. Writing a checkpoint takes $t_{\text{cp}} = 0.1$ s, and reloading plus revalidating after a crash takes $t_{\text{reload}} = 0.1$ s. Assume each task experiences one pre-commit crash after verification with probability $p$ and completes on recovery.

Without checkpoints, a clean run takes 9.5 s, whereas a crashed run repeats research and verification for $8.0 + 8.0 + 1.5 = 17.5$ s of cumulative service time, yielding expected work time

$$
E[T_{\text{no-cp}}] = (1 - p)\cdot 9.5 + p\cdot 17.5 = 9.5 + 8.0\,p.
\tag{34.1}
$$

With checkpoints, a clean run takes $8.0 + 0.1 + 1.5 = 9.6$ s; assuming the pre-commit crash occurs after checkpoint persistence completes, a crashed run reloads, revalidates, and commits for $8.0 + 0.1 + 0.1 + 1.5 = 9.7$ s, yielding expected work time

$$
E[T_{\text{cp}}] = (1 - p)\cdot 9.6 + p\cdot 9.7 = 9.6 + 0.1\,p.
\tag{34.2}
$$

Subtracting Eq. (34.2) from Eq. (34.1) gives an expected saving of $7.9p - 0.1$ seconds. The break-even probability is $p^* = 0.1 / 7.9 \approx 1.27\%$. In 100 hypothetical tasks with 90 clean runs and ten failures at the specified boundary, the totals are $90 \times 9.5 + 10 \times 17.5 = 1030$ s without checkpoints and $90 \times 9.6 + 10 \times 9.7 = 961$ s with them. The difference is 69 s of service time. This model holds the failure location and probability fixed. A crash during checkpoint creation, an invalidated snapshot or a second crash would require additional branches. Elapsed recovery time would also include outage detection and rescheduling.

These totals measure cumulative machine service time rather than external queueing delay. In general, checkpoints reduce expected machine service time only when expected avoided recomputation exceeds total checkpoint persistence and recovery reload overhead; when tasks finish rapidly and pre-commit crashes stay below that threshold, checkpoints serve durable waiting and auditability rather than lowering clean-path latency.

## 34.6 Conditions and costs of architectural evolution

### 34.6.1 Different responsibilities behind the same decision

All three architectures create 20 tickets in Table 34.2. Across 60 requests, PRJ-1, PRJ-2, and PRJ-3 record means of two, four, and three events per request. PRJ-2's two role handoffs let an auditor distinguish transmission of evidence from authority to execute. PRJ-3 records an intermediate state that can be recovered. Event counts depend on logging granularity and provide no direct ranking of architectural complexity or model cost.

Selecting a reference architecture depends on who bears decision and audit responsibility and on the basis of what evidence, rather than on module count. When one department processes requests under a stable policy, runs finish quickly, and one service can verify evidence and commit, PRJ-1 keeps the transaction boundary short and maintenance costs low. Adding roles or a control plane there increases serialization latency and configuration overhead without solving an active operational risk.

An independent verifier lets the organization trace who supplied evidence and who authorized action, while introducing handoff timeouts, shared-budget consumption, and evidence expiry. Separation of duties can reduce shared errors only when the verifier has an independent source, isolated permission view, or effective veto power. Three roles relying on the same wrong policy or stale index can still reach the wrong decision with a complete handoff record. Matching 60-out-of-60 scores therefore do not show that PRJ-1 suffices for multi-day approval waits, nor do higher event counts show that PRJ-2 makes better judgments.

Architectural evolution thus follows the disputes an organization expects to resolve. When a dispute concerns who supplied evidence and who could veto action, PRJ-2's handoffs provide direct evidence. When the question is what remained outstanding at interruption and whether cancellation beat submission, PRJ-3's checkpoints and generation events matter.

Combining both requirements makes each handoff part of recoverable state, persisting the outstanding owner, policy revision relied upon, remaining shared budget, and confirmed actions. Reassigning roles from scratch without checking persisted writes can dispatch a completed write again.

### 34.6.2 Recovery responsibilities depend on the interruption point

A request that waits a long time for approval needs durable progress. A common mistake is assuming that saving progress also saves the right to proceed. PRJ-3 can recover the original candidate from a checkpoint, yet revocation, user cancellation, or a release change during the wait can invalidate it. Restoring computation and re-establishing authorization are two independent checks: a checkpoint proves only that verification succeeded earlier and does not waive the guard at submission time.

Engineering designs must separate pre-commit interruption from post-commit pre-acknowledgment interruption because the two regimes rely on different ground truth and recovery actions. This chapter's `restart` and `stream_cancel` cases both interrupt before commit, when the task sits at the `researched` checkpoint and no ticket exists in storage yet. Their recovered outcomes differ: in `restart`, a fresh instance reloads the checkpoint, revalidates it, and commits one valid ticket; in `stream_cancel`, an explicit cancellation transitions the task to `cancelled` and increments the generation so the stale candidate's commit is rejected locally, preserving zero writes without external compensation.

The independent implementation in [Chapter 36](../part9/ch36_reference_implementation.md) moves the interruption to the interval after the server commits and before the client receives confirmation. Under post-commit interruption, the ticket already exists on the business service while the client's local session remains pending. Even if approval expires or the user requests cancellation afterward, the original ticket still exists.

Recovery cannot assume that unfinished local state means no write occurred; it must query the business endpoint using the persisted operation ID to verify the remote outcome before reconciling local state or initiating formal compensation and manual withdrawal. The two interruption regimes also leave distinct audit trails: pre-commit recovery records either a revalidated commit or a local rejection with zero external artifacts, whereas post-commit recovery produces an operation-lookup reconciliation trace linking local session closure to the confirmed external ticket or compensation record.

Both chapters reuse the PRJ-1, PRJ-2, and PRJ-3 labels while testing distinct fault positions and postconditions: this chapter examines pre-commit candidate validity, role handoffs, and cancellation fences, whereas Chapter 36 onward examines post-commit reconciliation, cross-process recovery, and layered regression acceptance. Do not merge their success rates into one number. Keeping pre-commit and post-commit accountability separate establishes a clear acceptance baseline for the reference implementation, layered testing, fault injection, and rollback delivery in Part IX.

## References

<a id="fn:sqlite"></a>
<a id="ref-34-1"></a>

[1] SQLite (n.d.) *Transaction*. [Official documentation](https://www.sqlite.org/lang_transaction.html). Accessed 9 November 2026. Local transactions and unique keys provide guarantees within one database. They do not guarantee atomic commits across remote services.
