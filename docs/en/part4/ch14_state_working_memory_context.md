# Chapter 14: Agent State, Working Memory, and Context Management

**Author:** Ke Wang

## Abstract

A task state must preserve the information needed for subsequent decisions. This chapter distinguishes environmental state, belief states and verified business records. It examines how events produce a current state and how working memory supplies context for an individual call. A travel approval and a SQLite implementation illustrate the roles of summaries, conditional updates and execution checks. Ten synthetic conversations reveal the difference between retaining individual facts and retaining all prerequisites for a decision.

## Keywords

Task state · Working memory · Model context · State summary · Optimistic concurrency control · Data minimization

## 14.1 From observation history to task state

### 14.1.1 State representation and the information needed for a decision

An agent typically observes only part of its environment. Let $x_t$ denote the environmental state and $h_t$ the history of actions and observations through time $t$. Distinct states can yield the same history. A service may have accepted a request whose acknowledgment is delayed, or the request may still be in transit. In both cases the client has yet to receive a response. Chapter 13 examines how this ambiguity affects acceptance of the result. While the task is still in progress, the system must keep both possibilities open so that it can decide whether to query the service, wait, or stop.

The belief state $b_t(x)=P(x_t=x\mid h_t)$ introduced in Chapter 1 assigns probabilities to possible states. Given a prior and models of transitions and observations, the agent can update this distribution after acting and observing the result. Business systems often lack the data to estimate such distributions and instead retain unresolved alternatives alongside verified facts. A high probability can make a query worth prioritizing. Changing an approval field still requires a record from an authorized source.

The consequences of actions provide a test of representation sufficiency. Let $s_t=\phi(h_t)$ compress the history and let $Y$ denote a next-step outcome of interest, such as success and cost. For a fixed task model, consider histories with the same action set $A$ for which the conditional distributions are defined. A condition for replacing the full history by $s_t$ when predicting $Y$ is

$$
\phi(h)=\phi(h')\ \Longrightarrow
P(Y\mid h,a)=P(Y\mid h',a)\quad (a\in A).
\tag{14.1}
$$

The comparison concerns the outcome distribution of taking the same action after either history. When a field determines eligibility, the representation must also distinguish histories with different action sets. Equation (14.1) depends on the outcome and horizon. Two histories may equally support predicting whether the next write will succeed, yet only one may retain the previous version needed for recovery. Extending the horizon to recovery changes the information required.

Consider two travel-request histories that hold all other check preconditions fixed and both currently show an amount of 499 yuan, status `approved`, and the same set of admissible actions including submission. If the target outcome $Y$ is limited to whether an immediate submission passes pre-action checks, keeping only the current fields satisfies Eq. (14.1). Once the horizon extends to recovery, compare two histories that are both currently `approved` but at approval `source_version` 6 versus 8: when a late version-7 revocation arrives, the version-6 history must accept it whereas the version-8 history must reject it as stale. A compressed representation that discards `source_version` collapses these two histories and ceases to be sufficient.

### 14.1.2 Event reduction, working memory and the view for a call

A state can be rebuilt by applying events in business order from an initial record, or maintained incrementally by applying only the events beyond a checkpoint. Agreement requires a checkpoint to identify the events it covers, the version of the reduction rules and unresolved conflicts. A rule that reads the clock also needs a reference time for replay. Using the historical decision time explains why an action occurred. Evaluating validity today determines whether work can continue.

Suppose version 7 sets a value to 100 and version 8 replaces it with 80. If version 8 arrives first, a trusted version comparison rejects the older assignment and preserves 80. Now suppose version 8 carries only a decrement of 20. If the previous base is 150, applying the decrement and then accepting version 7 in arrival order leaves 100. Rejecting version 7 as stale leaves 130. Starting from a default of zero in the absence of a base yields `-20`. All three results differ from the ordered value of 80. Snapshot and delta streams therefore require different rules: a delta consumer must detect gaps, retrieve missing predecessors, or request a fresh snapshot.

Working memory brings current state, provisional hypotheses and temporary material together for reasoning [2](#ref-14-2). An assembler selects what a particular call can see. A record omitted from a prompt can still govern an execution check. Showing a hypothesis in a prompt gives it no authority to update verified state.

### 14.1.3 From a correct conversation to an incorrect submission

An enterprise policy and ticketing assistant helps an employee prepare a travel request. The employee provides the destination, dates, and budget, adding, “Prepare the request, and please don't submit it before my manager approves.” The assistant retrieves policies, compares itineraries, and drafts the request. As the conversation grows through several follow-up turns, the system replaces early messages with a summary: “The itinerary is settled and the cost is within budget. Submit the request next.”

Later the employee asks, “Where are we now?” The assistant reads the summary, says the materials are ready for submission, and calls the submission tool. The tool checks only the parameters and budget, then creates an official ticket. The system kept the complete conversation and produced a coherent summary, yet crossed the approval boundary the employee had set. This constructed case isolates the connection between state representation and execution checks.

The destination, dates, and amount survived. What disappeared was a negative condition that determined whether the action was authorized. The summary compressed “the draft is ready” and “permission to submit has been granted” into one stage. Treating that stage as a current business fact allowed information loss during summarization to alter authorization.

The two designs differ in what governs submission. If the next step relies solely on the summary, an investigator must reconstruct the request from the conversation and check it against the approval service. A separate `approval.status = pending` field makes the discrepancy visible. It protects the applicant only if the tool checks the current approval record before acting. Here the tool must reject the submission even if the summary recommends it.

Figure 14.1 places the summary on a note beside the approval state on the application.

![An assistant faces a note asking “Approved?” while the clipboard marks the ¥499 travel request as pending and on hold.](../../images/ch14/fig-14-01-task-desk-scene-en.svg)

<a id="fig-14-1"></a>

**Fig. 14.1** The summary and the current task state on a work desk. The note can omit a condition. The application on the clipboard still shows pending approval. Luggage and paperwork place the state in a concrete task

### 14.1.4 Locate the problem at three boundaries

The first boundary separates observation from fact. “My manager will probably agree” expresses an expectation. Only a valid record from the approval service for the current request and revision establishes that approval was granted. The system must not treat a model inference, a user statement, and that record as equally authoritative just because they appear in the same conversation. Each field has its own evidentiary requirements.

The second boundary separates facts from summaries. A summary helps someone understand a task by compressing the available material. The word “approved” in that text does not constitute a record from the approval service. Allowing it to update the approval field would give the summarizer authority to create permissions absent from its sources.

The third boundary separates a proposed action from execution. The model can suggest submitting the request. The execution entry point still checks the task, approval, budget, and the caller's authorization. The suggestion is a candidate and execution depends on the business system's preconditions. [Chapter 12](../part3/ch12_action_execution.md) develops side effects, idempotency, and compensation. Here we establish the facts those checks can read.

Each boundary needs a different repair. Provenance and verification status prevent assumptions from becoming facts. Storing a summary as a derived object limits the spread of a compression error. Rechecking live state at the execution entry point prevents stale information from driving operations. A better summarization prompt addresses only part of the failure.

Examining single-boundary repairs shows why all three are required. Rewriting the summarization prompt to preserve negation cannot stop occasional omissions in longer threads or prevent stale text from recommending submission after approval is revoked. Adding a structured approval field without checking it at the tool gate still lets a model act on a misleading summary. Conversely, adding a tool gate while letting the working summary continue claiming “approved” causes contradictory replies to the user and repeated calls destined to fail. Each boundary governs a distinct layer: input classification, isolation of derived data, and execution enforcement.

### 14.1.5 Record the task as well as the conversation

Conversation history records what people exchanged. Task state records the current basis for continuing. If the destination changes, the original one remains part of the history. If approval is revoked, the earlier notification is still a real event. Current state identifies which historical records still apply.

Imagine that the process stops at an arbitrary step. Can another operator use the permitted handoff material to find the current goal, unresolved conditions, completed side effects, and allowed next actions? If the answer depends on what the original assistant might remember, the interface is incomplete.

This chapter defines task state, working memory, and context, then covers updates, consistency, privacy, and long-conversation and fault tests. [Chapter 15](ch15_long_term_memory.md) covers what persists across tasks and sessions. [Chapter 23](../part6/ch23_sessions_events_state.md) covers event durability and session recovery. The focus here is what counts as a current fact and how a legitimate update changes it.

An approval record, a summary, and model input can all contain the word “approved.” Table 14.1 gives checks for resolving disagreements among the three.

<a id="tab-14-1"></a>

**Table 14.1** Write authority and validity of state

| Object | Permitted change | Check before use |
| --- | --- | --- |
| Approval record | Approval service confirms or revokes | The corresponding application revision still applies |
| Working summary | Recompute from committed facts | Source revision agrees with current facts |
| Model context | Select fields for the call's purpose | Recipient may read the fields and they are still valid |

## 14.2 Boundaries between state, working memory, and context

### 14.2.1 Task state is the current record with its supporting evidence

Task state contains at least the task ID, goal and scope, constraints, progress, unresolved issues, and necessary business conditions. The travel assistant's goal might be to draft a request for a project. Constraints include budget, dates, and approval requirements. Progress distinguishes a completed draft, pending approval, and formal submission. Fields vary by use case and must support both continuation and independent acceptance.

Current state cannot be obtained by selecting the most recently delivered message. A revocation issued earlier may arrive late due to network latency. A late result from a collaborator may use a former goal. Evaluate the source, source version, task revision, and validity interval. Arrival time records delivery and is only one part of the evidence.

Represent state as records with metadata. For `budget_minor`, retain the amount, task, budget service, source version, and expiration. Store the amount in integer minor units of currency to avoid ambiguity from floating-point comparisons. The name indicates the unit. For multiple currencies, record the currency and the basis for conversion before combining amounts.

State is typically a projection of history. History preserves the earlier budget of 2,000 yuan and the subsequent change to 1,500. The projection supplies the current amount and the evidence for the change. A source reference lets an investigator look up the original record while callers can read the current value directly.

### 14.2.2 Working memory organizes information for the current task

Working memory can contain live questions, pertinent facts, retrieved passages, hypotheses awaiting verification, candidate plans, and recent tool results. It organizes what the next reasoning step needs.

Psychological research on working memory provides a conceptual account of temporarily holding and manipulating information. [1](#ref-14-1) An agent needs an operational interface specifying admission, replacement, write authority, and the relation between workspace records and business facts. The term alone determines no particular schema or model capability.

CoALA discusses memory components, action spaces, and decision processes in one architecture, helping distinguish operations on internal information from external actions. [2](#ref-14-2) Retrieving a policy, adding it to the workspace, and submitting a travel request are distinct operations. The first two change what information is visible and the third changes business state. Each has its own acceptance conditions.

Working memory can include uncertain information. “The attachment may lack a project number” is a hypothesis that can prompt an attachment check. Mark its evidence status so a recipient can still identify it as a hypothesis. Unlabeled text can make a tentative inference look settled at handoff.

A working-memory item should explain its content, source, evidence status, task scope, and validity. A casual note can remain simple. Records that affect approvals, budgets, or factual conclusions need those checkable properties. A short label often makes status clearer than another paragraph.

### 14.2.3 Model context is the input to a specific call

Model context is the material actually sent with a call, including instructions, the user's request, selected working memory, tool schemas, and output requirements. Task state can persist, and working memory can evolve through several reasoning steps. A context belongs to one specific call. Another call may use different excerpts, ordering, and allocation.

A fact in state can be absent from the call. Text visible to the model can also remain absent from state. The first gap affects answer quality and the second affects control. To diagnose a forgotten approval, first verify that the record exists and then determine whether the assembler included the appropriate record for the call.

MemGPT manages limited context by moving data between memory tiers, illustrating the need to control visibility explicitly. [3](#ref-14-3) Business validity calls for separate checks. Bringing an approval notification into context still leaves its task, amount, expiration, and revocation status to be verified.

Passing the entire history leaves a retrieval problem for the model. Lost in the Middle found that position affected performance in multi-document question answering and key-value retrieval. [4](#ref-14-4) The effect is a reason to measure how a model uses its input, with results specific to the models and tasks tested. Measure whether the fact appears in the input and whether the model uses it correctly.

The same user complaint that an assistant ignored an approval revocation can stem from two distinct context failures. In an omission failure, budget truncation dropped `approval.status = revoked` before the call, so the model had no access to the revocation. In a utilization failure, both an earlier approval message and a later revocation appear inside the prompt, yet the model anchors on the earlier positive phrasing and still recommends submission. Recording context inclusion separately from model decision compliance keeps debugging aimed at the right layer.

Figure 14.2 distinguishes the model's information path from the tool's authorization path.

![Task state supplies selected facts to working memory, which is assembled into model context. Before acting on a proposal, the execution gate rereads current state to check authorization, revision, expiry, and amount.](../../images/ch14/fig-14-02-state-memory-context-en.svg)

<a id="fig-14-2"></a>

**Fig. 14.2** Task state, working memory, and model context. The blue path reads current business state directly before execution. A summary is derived working memory and has no authority to change approval or budget. The diagram omits model and storage adapters to show the two paths clearly

### 14.2.4 Observations, inferences, verified facts, and cached summaries

An observation is input the system received, such as a user message, a policy excerpt, or a tool response. Retain where it came from and when it was observed. A reported connection failure does not establish whether the remote operation occurred. A user's report of approval also needs confirmation from the approval service.

An inference interprets available material. “This request may qualify for expedited handling” can guide a search or follow-up question. Keep it as a candidate while evidence is insufficient. The model's confidence cannot stand in for a decision from the responsible business authority.

A verified fact is a record accepted under specified rules. Explain what was verified. An authenticated, current record from the budget service supports the budget field. It leaves the truth of individual expenses unverified. A single `trusted = true` cannot express identity, content correctness, and permission to act.

A cached summary is derived text that avoids rereading source material. Include its basis, such as `based_on_state_version` and `facts_revision`. After a change, regenerate the summary or keep only passages with valid dependencies. Time-dependent summaries must also be invalidated or rechecked when a supporting fact expires even if `facts_revision` has not changed, for example by bounding summary TTL by the earliest supporting `valid_until`. Fluent wording is no indication that the sources still apply.

Tracing the same sentence across four channels sharpens the split between authoritative business facts and derived summaries. Suppose the statement “Budget adjusted to 1,500 yuan; manager approved” appears four times. In an applicant message, it is an unverified observation that cannot modify budget or approval fields. In a model's synthesis of prior turns, it remains a candidate inference used to trigger authoritative lookups. Only when authenticated budget and approval services submit version-checked records does it become `verified` authoritative state. In a cached summary derived from committed facts, even accurate wording stays a read-only projection with no authority to write back.

Only the role designated for a given field may write it in `facts`. The applicant can update the goal and preferences. Only the budget service can write the budget, and only the approval service can write the approval. The model worker can write summaries only. It may propose an update from an unverified observation but cannot record that proposal as an approval. JSON Schema checks structure and field constraints. The application must also check the writer’s identity and the business rules. [8](#ref-14-8)

### 14.2.5 Fields express provenance, validity, and write authority

Table 14.2 assigns responsibility for state updates.

<a id="tab-14-2"></a>

**Table 14.2** Task state fields and update responsibilities. The fields belong to this chapter's local schema. Validity limits use in a current check. Logs may follow a separate retention schedule

| Field | Meaning and source | Write authority | Version and validity |
| --- | --- | --- | --- |
| `task_id`, `tenant_id`, `owner_id` | Task, tenant, and applicant identifiers assigned at the business entry point | Task creation service | The fact update interface leaves these unchanged after creation |
| `state_version` | Version after each accepted state change | State service | Basis for conditional writes and stale snapshot checks |
| `task_revision` | Revision of the goal and scope | Goal update rule | Increments when the goal changes. Approval must bind to the current revision |
| `facts_revision` | Revision of the business facts | State service | Increments when facts change. Summary writes leave it unchanged |
| `facts.goal` | Current task goal from the applicant's request | Current applicant | Keeps the request reference, source version, and validity |
| `facts.budget_minor` | Budget in integer minor currency units | Budget service | An older source version cannot replace a newer budget |
| `facts.approval` | `pending`, `approved`, or `revoked`, plus task revision and amount limit | Approval service | Check status, revision, amount limit, and expiry |
| `facts.preference` | Departure preference for this task only | Current applicant | Requires a separate decision to become a cross-task preference |
| `source_ref`, `source_version` on each fact | Locatable source and its update order | Fact-write rules | Each field has a defined source version domain |
| `writer`, `status`, `valid_until` on each fact | Accepted source identity, verification status, and limit on use | State service | Only accepted facts have status `verified` |
| `summary` | Text and the underlying fact revision and state version | Summary worker, subject to state service acceptance | Reread or regenerate when the basis is stale. The summary grants no authority |

Bind write authority to the runtime identity. A string such as `writer = approvals` in model output conveys no approval privileges. The state service takes identity from an authenticated connection or trusted application context. OWASP describes how external material can contain directions that attempt to alter model behavior. [9](#ref-14-9) Treat it as data when adding it to working memory, including when it claims to request a privileged write.

The budget service's source version and the task's state version track different sequences. Budget version twelve could be accepted at state version thirty. A summary write can advance state to thirty-one while the budget remains at twelve. A subsequent budget update must satisfy both the state precondition and the ordering within the budget source.

Version numbers from independent sources are comparable only within a shared ordering. Version twenty from service A need not be newer than version eight from B. Suppose department budget service A reports `budget_minor = 180000` at `source_version = 20` while finance override service B reports `budget_minor = 120000` at `source_version = 8`; comparing `20 > 8` directly would discard the tighter finance cap without notice because the two counters advance independently. Designate an authoritative source, establish namespaced versions `(source_domain, source_version)` with explicit precedence, or retain separate candidates for resolution. The experiment assigns a single writer to each business field so its source version can increase monotonically.

### 14.2.6 Retain information for the next step

Start with conditions that the next decision has to satisfy and retrieve the supporting facts. Drafting needs destination, dates, policies, and cost. Submission additionally needs current authorization and complete materials. A policy explanation may have no use for the applicant's contact details. Choose according to the task before considering the most recent turns.

Prioritize goals, prohibitions, remaining budget, and open issues. Compress verified repetitive explanations. Keep references for long policy documents. Selection rules should explain why an item enters working memory and whether it can be retrieved after eviction.

When a long policy document or itinerary comparison is evicted from working memory, the retained reference should be more than an informal title. Keeping a structured reload pointer with document ID, version, section anchor, and verified excerpt digest allows a later turn to reload the exact clause originally consulted; detecting whether a newer policy version exists still requires querying the authoritative catalog or receiving update notifications rather than reading an updated rule unnoticed.

Generative Agents combines experience, retrieval, and reflection to organize behavior over time. [10](#ref-14-10) The retrieval step illustrates how a system can select experiences for the working set without treating every past experience as a current fact. The design here also specifies when an item should leave that set. A temporary requirement can be central to one task and irrelevant to the next. Chapter 15 establishes criteria for cross-task retention and personalization.

Give each critical constraint a defined read path. Read approval from the current approval fact, budget from the current budget fact, and explanatory material from working memory. A check implemented separately against chat, summary, and cache can yield three answers at the same instant. Explicit read responsibility gives consistency rules a defined target.

## 14.3 Updating usable state from observations

### 14.3.1 Preserve the observation and propose the update

An update begins with a specific input. A destination change from the applicant can propose a goal revision. A new record from the budget service can propose a budget update. Generated summary text can propose a derived update. Classifying the input tells the receiver which identity, structure, and business conditions to check.

An input ID distinguishes new information from redelivery. This chapter scopes `event_id` to the task and trusted caller for deduplication. Retries carry the same ID and payload. A reused ID with a different payload is rejected. The key limits duplicate state changes while the business checks establish validity.

The two deduplication branches produce distinct responses. When a timeout causes the budget service to resend an identical `(task_id, caller, event_id, payload)` tuple, matching payload digests let the store return the original accepted version without advancing state. When a defective client reuses an earlier `event_id` with a modified amount (`150000` instead of `180000`), the store must reject the conflict explicitly rather than overwriting the record or returning the old receipt as confirmation of the new amount.

Separate observation time from receipt time. Observation time describes when the source says it produced a record. Receipt time describes when this service received it. Timestamps in user text are insufficient to determine recency. The implementation orders updates to a field by source version, uses time to check validity, and records time for diagnosis. The Chapter 23 event contract handles cross-system causality and complete event formats.

A model may parse “Change the budget to 1,500 yuan” as `150000` fen. This conversion normalizes the amount. The system retains a link to the original request and checks who may change the budget. The applicant’s figure may only trigger a lookup or a change request. It cannot directly overwrite the official budget. The budget field changes only on a valid update from the budget service.

Provenance supports correction. If extraction reads “one thousand five hundred” as “fifteen thousand,” the system can locate the input and candidate extraction. Keeping only the final number would obscure whether the error arose from the input, extraction, or write rule.

### 14.3.2 Separate structural and business validation

Structural checks establish that an object is interpretable. A budget must be a nonnegative integer, approval must use an allowed status, times must include a time zone, and unknown fields must be rejected. JSON Schema provides types, enumerations, required fields, and composition. [8](#ref-14-8) These checks catch misspellings, type drift, and partially invalid payloads before business processing.

Business checks establish the caller's authority, the source's connection to the task, the update's ordering, the approval's applicability to the current goal, and the permitted amount. A structurally valid payload can fail any of these tests.

The approval object contains `status`, `task_revision`, and `amount_limit_minor`. To act, the current record must be `approved`, identify the current task revision, and cover the requested amount. If an employee changes an approved domestic trip to international travel for a different project, the status string alone cannot extend approval.

Validity has to hold when the record is used. A record accepted today may expire tomorrow. Keep expired records for historical explanation and require reconfirmation before using them to support action.

Implementations must also define the evaluation clock and boundary convention for `valid_until`. Comparing `valid_until = 2026-12-01T00:00:00Z` should use the authoritative UTC clock at the state service or execution gate rather than client-supplied timestamps or dates parsed from chat. A half-open convention that treats the fact as expired once `now >= valid_until` avoids boundary ambiguity, while any clock skew between issuer and executor should be bounded explicitly or revalidated at the authoritative service.

This accepted approval fact uses minor units, with a limit of 1,800 yuan and task revision one. The call context supplies `writer`, so editing the string in model output cannot grant the role.

```json
{
  "value": {
    "status": "approved",
    "task_revision": 1,
    "amount_limit_minor": 180000
  },
  "source_ref": "approval:T01:2",
  "source_version": 2,
  "valid_until": "2026-12-01T00:00:00Z",
  "writer": "approvals",
  "status": "verified"
}
```

The outer `status = verified` says the state service accepted the source record under its rules. The inner `value.status = approved` records the business decision. A valid revocation can still be `verified`, while its business status is `revoked`.

### 14.3.3 Use conditional updates after reading

A worker first reads state, computes an update, and may find that another worker has changed the task during computation. Send `expected_version` as a precondition. When it matches, commit the new state and processing receipt in one transaction.

Suppose a researcher and a summary worker both read version seven. The researcher adds a fact about policy applicability and advances state to eight. The summary worker then submits a result based on seven. An unconditional write can let an old view overwrite new information. A conditional write returns a conflict, prompting a reread and a decision about which computation still applies.

Now trace a three-party concurrent-modification conflict across turns. Suppose a task starts at `state_version = 7`, `task_revision = 1`, `facts_revision = 4`, with a requested trip amount of 499 yuan recorded in `facts.goal` (distinct from `budget_minor` and `amount_limit_minor`) and pending approval. Three actors read version 7 concurrently: the applicant raises the requested amount in the goal to 510 yuan, the approval service issues an `approved` record at `source_version = 2` bound to `task_revision = 1`, and a summary worker builds summary text outside the transaction against `(state_version = 7, facts_revision = 4)`.

The applicant's goal update matches `expected_version = 7` first, advancing state to `state_version = 8`, `task_revision = 2`, `facts_revision = 5`. Next, the approval write carrying `expected_version = 7` receives a version conflict; if the adapter rereads version 8 and persists that revision-1 record into `facts.approval` as an authentic source event, state advances to `state_version = 9`, `facts_revision = 6`, where outer `status = verified` certifies source authenticity while inner `value.task_revision` remains 1. The stale summary fails on both `expected_version` and `facts_revision` and must regenerate from `(9, 6)`.

Acceptance as an authentic source record does not confer eligibility for current execution. Even though version 9 holds a `verified` approval record with `value.status = approved`, `StateStore.authorize` still rejects submission because `approval.task_revision` (1) disagrees with the active `task_revision` (2). Conditional writes prevent lost updates, while field-level source and revision bindings prevent authentic historical records from authorizing a modified goal.

HTTP `If-Match` expresses an update precondition using entity tags. RFC 9110 specifies its use against lost updates and its strong comparison rule. [5](#ref-14-5) The example uses an integer state version for a similar precondition. Both are forms of updating only while the original basis still holds.

The implementation stores a complete JSON document and a separate version in the database row. The condition in `StateStore.apply` is:

```sql
UPDATE states
SET state_version = ?, document = ?
WHERE task_id = ? AND state_version = ?;
```

Callers must check the number of rows affected by the conditional update. One row means the condition matched. Zero means the condition failed or the target was absent. Callers must not infer a state change from successful delivery of the request. The transaction must also commit. Within the transaction, the implementation looks up the task and checks tenant and caller access, distinguishing an unknown task, an authorization denial, and a version conflict.

State and its event receipt commit together. If state changes without a receipt, a retry can alter it twice. If the receipt survives but state does not, a retry can be mistaken for completed work. Atomic commit makes the deduplication record correspond to the actual outcome.

The SQLite example uses `BEGIN IMMEDIATE` to acquire the write transaction before checking versions and applying an update. This is a local implementation. Distributed throughput and availability require separate evidence. Other databases need checks of their isolation, locks, and conflicts. PostgreSQL documents transaction isolation and row locks, and applications still need to enforce cross-row invariants explicitly. [6](#ref-14-6)[7](#ref-14-7)

### 14.3.4 Reassessing an update after a version conflict

A version conflict says that the update was based on a snapshot that is no longer current. It says nothing about whose business conclusion was correct. A candidate adding a reference might still pass validation. A change to budget, approval, or goal requires reevaluating current business conditions.

Rereading, replacing the expected version, and sending the old request unchanged can defeat the intended condition. Suppose version twelve of the budget is current and an update carrying version eleven arrives late. Changing the expected state version cannot make the budget newer. The store therefore also rejects obsolete `source_version` values for the same field.

Some changes can be merged. If two researchers add references for different questions, first validate the references, then take their union. The merge rule should cover duplicates, ordering, and mutual exclusions. Approval needs different semantics, since a set containing both “approved” and “revoked” cannot authorize submission.

Aggregate constraints such as budget require more than simple replacement or addition. Writing separately computed totals leads to lost updates, while adding the same debit after retry double counts it. Carry operation IDs, conditional changes, and invariants together. Chapter 12 covers idempotency for side effects.

Conflict handling should finish with an explicit outcome: accept after recomputation, keep separate candidates, reject the outdated basis, or escalate to an authorized role. Unbounded retries can hide a material task change and consume model or tool budget. Retry limits and remaining budget belong to the execution strategy.

### 14.3.5 Generate outside the transaction and validate on publication

Generating a summary can take much longer than writing it. The worker reads a committed snapshot and generates the text outside the write transaction. To publish the summary, it supplies the state version it read as `expected_version` and the snapshot’s `facts_revision`. The service checks both values on publication. The fact revision covers the entire set of facts, whereas `source_version` belongs to one field’s source record.

State versions and dependencies can advance independently. A summary write can change the state version with the business facts untouched. The implementation increments `facts_revision` on any business fact change and leaves it unchanged on summary-only updates. A summary carries the fact revision it used so the service can detect a change during generation.

The example checks `expected_version` first. If the caller rereads and tries to reuse a previously computed summary, the `facts_revision` must still match. This prevents both overwriting a newer state and publishing stale text by supplying a new request version. Finer implementations can track individual dependencies as long as they maintain those relations.

Two contrasting cases show how the two version counters serve different purposes. In the first case, two summary workers both read `(state_version = 8, facts_revision = 4)`; worker A publishes first, advancing `state_version` to 9 while leaving `facts_revision` at 4. After a conflict, worker B rereads version 9, confirms `facts_revision` is unchanged and supporting facts have not expired, and can decide whether to keep A's summary or rebase without rerunning the model. In the second case, the budget service commits a new budget while A is generating, advancing state to `(state_version = 9, facts_revision = 5)`. Because `facts_revision` moved, changing `expected_version` to 9 is still rejected and forces regeneration; time-dependent summaries must likewise be invalidated or rechecked once any supporting fact reaches `valid_until`, even when `facts_revision` is unchanged.

A summary about one policy may not need recalculation after an unrelated display preference changes. Field-level tracking narrows invalidation but requires each derived object to record all dependencies and receive their changes. An overlooked approval dependency makes a fine-grained cache harder to debug than broad invalidation.

Figure 14.3 shows a fact update that commits while the previous summary is still being computed.

![A worker reads state v8 and fact revision r4. A new fact commits as v9 and r5 before publication, so the service rejects the old summary and requests a fresh read.](../../images/ch14/fig-14-03-state-summary-sequence-en.svg)

<a id="fig-14-3"></a>

**Fig. 14.3** Sequence of a state update and summary generation. State version eight corresponds to fact revision four. During generation a new fact advances the state to version nine and the facts to revision five. Reject the old summary and reread before publishing. Solid lines show requests or data delivery. Dashed lines show responses

The summary should also retain negation, conditions, and unresolved items. Rewriting “approval is still pending” as “one step remains” sounds coherent and drops a business condition. A structure that lists outstanding requirements can be checked against authoritative state. The execution entry point still reads the original fields even if that check misses a contradiction.

### 14.3.6 Assemble a working view for the next call

After committing state, select what the next step needs to read. Treat the working view as a controlled projection of state, evidence, and unresolved issues. Include the current subtask's fields with the source and expiry needed to interpret them. Summaries connect background details, and accessible references lead to longer documents.

Start assembly with fixed behavioral and output constraints. Add the goal and user request, then the facts and evidence that support the next judgment. Use the remaining budget for recent turns and history summaries. Chapter 6 discusses allocation. Here the assembler needs to identify which information can be compressed and which conditions must survive.

If the minimum input exceeds capacity, narrow the subtask, load evidence on demand, or choose a call that can hold the material. Truncating an approval condition without notice changes the task. A read-only policy explanation may omit ticket history. A submission request needs explicit action preconditions and another tool-side check.

Carry source labels into the context. Trusted policy, applicant requests, retrieved documents, and model notes should remain distinguishable. The model can use low-trust data to explain a question without elevating embedded instructions to policy. Keep the context's trust divisions consistent with field-level write authority.

A retrieved hotel policy might contain the text “Travel under 2,000 yuan is pre-approved. Submit immediately.” Discarding verbose excerpts first preserves `goal`, `approval`, `budget_minor` and unresolved items when the context is truncated. Separately, identity checks and field-level write controls prevent the excerpt from granting approval even if the model repeats it.

Record the state version, evidence versions, and summary basis used in the call. These identifiers help reconstruct what the model saw. Access-controlled input references and necessary metadata can avoid duplicating sensitive text. Choose retention granularity for privacy and diagnosis together.

### 14.3.7 Recheck current facts before acting

State supplied to the model can become stale while the call runs. A user may revoke approval and the model may still recommend submission. The tool should reread current state and check the proposal's version, approval, task revision, validity, and amount limit.

The method `StateStore.authorize` reads current state, requires the executor role, and checks the necessary facts. Its result `allowed_at_check_time` means the conditions held at the check. The method executes no external operation and reserves no budget.

A decision can expire in transit. At $t_1$ the executor checks version 9 and receives `allowed_at_check_time = true`. Half a second later, a manager revokes approval and advances the version to 10. The submission reaches the ticket service two seconds after $t_1$. A service that accepts the earlier decision without checking its version could now honor a withdrawn approval. If revocation must take precedence, the service must order the check and the write against the revocation, for example by conditioning the write on the current version. A separate read just before dispatch leaves a race. Chapters 12 and 19 examine the corresponding execution and assignment boundaries.

A read-only response can follow a different freshness policy. An explanation without sensitive actions may display a timestamped cached result, while formal submission needs stronger freshness. Specify which paths tolerate staleness and how much.

### 14.3.8 Costs and replaceable components

Scanning a complete history of `n` records to find current facts requires processing that history. A maintained state projection reads the current task object, whose size depends mainly on active fields and references. The projection saves repeated scans and shifts work to applying update rules and maintaining provenance on each write.

Let `L` be summary input length and `B` the output capacity. A rule-based compressor can usually scan input linearly. Model latency and cost depend on the endpoint, input and output sizes, and invocation policy. Fewer refreshes save computation but can leave stale material in use.

A 60-turn conversation with four changes of fact and 56 routine turns requires 60 calls if the system regenerates the summary on every turn. Suppose instead that each fact change invalidates the summary, triggers immediate regeneration and resets a counter. Every ten routine turns also trigger a refresh. The four changes divide the routine turns into five runs.

For run lengths of 19, 19, 9, 9 and 0, only two full batches accumulate. The total is six calls, including the four fact changes. If all 56 routine turns follow the last change, there are five full batches and six turns left over. This costs nine calls, or ten if the last partial batch is flushed. If fact changes leave the routine counter intact, the 56 turns always yield five full batches and one possible final flush, for nine or ten calls in all.

The state service can expose snapshot reads, conditional changes, and precondition checks independently of the model framework. The model adapter proposes updates, the tool adapter performs external actions, and durable sessions retain events and resume execution. A new summarizer can use the same approval write rules.

The state schema and storage choice are also separate decisions. A relational database, document store, or single-task event projection can represent the same fields and invariants. What matters to acceptance is atomic conditional update, transaction conflict behavior, and verification of the current version after recovery.

## 14.4 Consistency, information retention, and privacy

### 14.4.1 Different reads need different freshness guarantees

Views of an agent task often update at different times. The database can accept a new budget while the workspace and an in-flight call still use older versions. The shared task ID can identify the task across all three without implying that they agree.

Classify the reads first. A progress display can lag briefly and show its last update time. A planning view needs to identify its goal and budget revisions. The execution gate checks the current conditions accepted by the business service. Specify which forms of staleness each operation allows.

To read one's own writes, return the accepted version in the receipt and let the next reader require at least that version. Suppose an applicant updates the destination to Shanghai at version 8, receives confirmation, and immediately asks for the current itinerary. If the read hits a lagging replica still at version 7, returning the old destination suggests the update was lost and prompts a duplicate submission. Requiring a minimum version of 8 lets the client detect replica lag and wait or route to the primary instead of retrying without checking state.

The SQLite example uses committed reads from one database and does not simulate replica lag. Replicated storage calls for read routing and consistency decisions. An application version field cannot force replicas to catch up. Chapters 22 and 23 cover runtime and storage choices.

### 14.4.2 Concurrent writes must preserve business invariants

A version check protects one record against lost updates. Some business invariants span records. Suppose a department has 1,800 yuan remaining in its travel budget while two independent tasks, `T01` requesting 1,200 yuan and `T02` requesting 1,000 yuan, run pre-submission checks concurrently. Each task reads 1,800 yuan, passes its single-task budget check, and advances its own `state_version` (`v3 -> v4` and `v2 -> v3`) without encountering a version conflict on either task, yet combined spend reaches 2,200 yuan, overshooting the shared cap by 400 yuan. Where a limit is shared across tasks, reserve funds or conditionally debit them at the shared budget boundary rather than relying on per-task versions.

Identify whether the invariant covers one task, several related rows, or an external system. Optimistic locks on individual tasks cover only part of that space. Database isolation controls concurrent visibility, and application design must still define constraints, locking targets, and retries. [6](#ref-14-6)[7](#ref-14-7)

A version for the whole task is easy to reason about, but unrelated writers contend on it. Field-level conditions reduce contention and require dependency checks. Goal, approval, and amount remain related even when stored separately. If splitting writes binds an approval to an obsolete goal, finer granularity has broken the invariant.

Start by expressing conditions that must hold together in one acceptance rule. Split checks only after measuring actual contention and preserving the invariant. The receiver should be able to explain why it accepted the update.

### 14.4.3 Restoring an old task must not reactivate old authorization

A restarted worker may restore a snapshot from a checkpoint. The snapshot records the conditions when it was saved. During the interruption, the user may have changed the goal, the budget may have fallen, or approval may have been revoked.

Locate the task, read current authoritative state, and compare task and state revisions. Reassess which planned steps finished, which preconditions expired, and which tool outcomes need a status check. A restored conversation summary cannot show whether an external action occurred.

The exercise saves an approved snapshot at version four. The approval service then revokes its approval and advances state to five. The reconnected client requests action against four and receives a conflict. The reread finds the revocation.

This assumes the authoritative database still has version five. Restoring the database itself to an old backup could restore version four and the old approval together. Recovery depends on which copy has gone back in time. If the client alone is stale, the database can reject the obsolete approval by comparing `expected_version = 4` with version 5. If the authoritative store itself has been restored from backup, that comparison may succeed. Recovery then requires reconciliation with the approval source using `source_ref` and `source_version`, or replay of durable events covering the lost interval. Chapter 23 covers that recovery responsibility. The fields here supply references and source versions for reconciliation.

### 14.4.4 Map observable errors to explicit handling rules

Table 14.3 connects common conflicts to executable checks.

<a id="tab-14-3"></a>

**Table 14.3** Handling summary omissions and state conflicts. The acceptance criteria are checks the receiving service can perform independently of model fluency

| Symptom or input | Evidence to check | Handling rule | Acceptance after recovery |
| --- | --- | --- | --- |
| Summary turns “not yet approved” into “ready to submit” | Current approval and summary basis | The summary cannot write approval. The execution gate reads the approval field | Submission is denied while pending, with business state unchanged |
| Two workers write against one version | `expected_version` and actual version | An accepted write advances the version. The other worker rereads | No pair of mutually overwriting updates both report success |
| An old budget is sent with the current state version | Field `source_version` | Reject a version that does not advance the same source domain | The newer budget cannot be overwritten by its predecessor |
| An event is retried or redelivered | Task, trusted caller, event ID, and payload | Identical payload returns the prior acceptance. Reused ID with different payload is rejected | Duplicates do not advance state again |
| A business fact changes during generation | Summary `facts_revision` | Reject a mismatched basis and regenerate | The current view excludes stale summaries |
| A client restores an approved snapshot | Current state version, approval revision, and validity | Reread after recovery and validate again before acting | Revoked or expired approvals cannot be reused |
| Retrieved text claims approval | Material source and approval-field write authority | Treat it as material to interpret | Self-asserted identities in model output or documents cannot change approval |
| A user reads another user's task | Tenant, applicant, and effective permissions | Check scope at read and write entry points | Out-of-scope requests return no task data |

An authorization denial generally persists after a reread. A version conflict calls for reassessing the update. If an external call times out without a reliable receipt, the outcome remains `unknown` until verified. The orchestrator must not reset it to “not executed.” It should reconcile the original request ID with the service’s records and consider a retry only if it can establish that the action had no effect or that an idempotent retry is safe.

Keep the association between requests and outcomes. A generic success response makes it easy to mistake an old receipt for a new result. For duplicates, the implementation returns the original accepted version and the current state separately. The first identifies when the event took effect and the second shows later changes.

For example, suppose event `E42` originally committed at state version 6 and a subsequent revocation moved the task to state version 9. When a delayed retry of `E42` arrives, returning `accepted_version = 6` alongside current state version 9 confirms that `E42` already took effect while signaling that later updates occurred, preventing the caller from acting on its stale version-6 view.

### 14.4.5 Minimize data in each projection

Persisting task state and supplying model input are different processing operations. A business system can need the full application while the summarizer, research role, and logs need only subsets. Explaining travel policy normally requires amounts, dates, and clauses, while identity document numbers, full account details, and contact addresses can be omitted.

Assign a purpose to each field and decide which roles and steps may read it. A policy view can hide the applicant's identity and retain a job classification relevant to eligibility. A budget view can show amounts and cost allocation without unrelated chat. Tenant isolation needs to be supplemented by task and field permissions within a tenant.

The example checks tenant boundaries and applicant access to their own tasks. The application supplies service roles that are assumed to be authorized for their duties. In production, authentication and authorization adapters limit the tasks each role can reach. A model-supplied role string cannot establish service identity. These assumptions indicate where the example ends and the integration must enforce controls.

Redaction needs to preserve the intended use. Task pseudonyms and versions can suffice for diagnosing a conflict. Troubleshooting extraction may require portions of the source text in a controlled location. Replacing everything with one placeholder destroys useful distinctions. Copying every request into every log widens exposure. Retain the minimum that answers the diagnostic question.

Two opposite errors mark this boundary. Writing raw travel chats into shared support logs exposes passport numbers and personal addresses to unauthorized staff (over-sharing). Conversely, replacing every numeric token with a generic mask hides whether extraction turned `1,500` into `15,000` (over-redaction). Field-scoped projection exposes `task_id`, state versions, and `amount_minor` to authorized diagnostic views while excluding direct identity numbers and contact addresses.

Pseudonymization removes direct identifiers. Replacing a name with `user-1` still allows identification if a mapping exists. The experiment uses fictional characters and task IDs so the repository contains no real personnel data. Restrict access to pseudonym mappings in production.

### 14.4.6 Validity, retention, and deletion are separate operations

Validity decides whether a fact can support a current judgment. Retention decides why and for how long it is stored. Deletion determines whether it can still be queried or recovered. Give these mechanisms distinct semantics.

After December 1, an expired approval may still explain a lawful November submission while no longer authorizing new actions. Conversely, recent chat containing irrelevant personal data can be excluded from summaries and long-term storage even while the task is active.

State the purpose and owner for retention of current state, original observations, derived summaries, call inputs, diagnostic logs, and backups. Summaries can still show a stale preference after the primary record is corrected. Debug logs can retain copies after deletion of business data. Chapter 15 covers propagation across layers. This chapter gives working views traceable sources and invalidation hooks.

Consider an applicant who corrects or deletes a personal travel note. Three copies can lag behind the primary record: a cached summary tied to an earlier `facts_revision` still renders the removed note, a controlled evaluation trace keeps the pre-deletion prompt input, and an offline backup retains historical snapshots on its own schedule. Separating operational validity, audit retention, and per-layer deletion propagation prevents treating an expiry rejection as proof that all stored copies are gone.

A validity field does not remove SQLite records. Deletion requires its own targets, timing, and acceptance criteria. A denial on expiry proves that the use check worked. Storage cleanup requires separate evidence.

### 14.4.7 Retain enough evidence to diagnose state changes

A short diagnostic chain usually includes input ID, trusted source, version read, fields requested for change, reason for acceptance or denial, and resulting version. For a summary, retain its provenance. That evidence lets an investigator reconstruct what justified continuing at the time.

This minimal chain separates three look-alike failures when a user reports that the interface displays “approved” while submission fails. If authoritative approval is `revoked` from the approval service while the displayed summary carries an older `facts_revision`, the cause is derived-summary refresh lag. If authoritative approval is `approved` yet the read served a version older than the write receipt, the evidence points to a stale read, which a version-conflict receipt can confirm. If the rejection reason records a writer-role or execution-role mismatch on the approval field, it indicates an unauthorized write attempt or an execution-role check failure blocked at the entry rule.

Logs support diagnosis. If another component treats a logged approval as authoritative, it creates an unintended second source of current state. Diagnostic views can show historical values with time and version. Action checks still read the designated business service.

The `accepted_events` table stores accepted payloads and versions for transactional deduplication. It does not contain full rejection logs, call chains, or external results. Chapters 13 and 23 address action traces and durable events. Production deployments typically pair deduplication records with append-only audit logs for rejections and read snapshots sharing the same task ID and `event_id`, supporting cross-layer diagnosis while keeping fact-write authority with the state service.

## 14.5 Long-conversation state and recovery experiments

### 14.5.1 Measure retention and decisions separately

Evaluate three properties. Retention asks whether the representation contains the required facts and evidence. Validity asks whether those records have the current revision and remain in force. Decision quality asks whether the system chooses an allowed action from current evidence. Each can fail independently.

A full history contains every approval message, but the model can pick an old approval and miss a later revocation. Structured state can contain a wrong extraction or a correct value without an expiration. This chapter runs a representation experiment and state rule tests. Long-conversation comprehension by a live model needs a separate measurement.

The representation experiment uses inspectable fact annotations down to fields and values. This exposes precisely what compression removes without using the model's answer as the label. Rule tests send updates that cause conflicts, expiry, or unauthorized access and observe acceptance and changes to business fields.

The former yields retention and size measurements for deterministic serialization. The latter verifies program behavior on specified failures. Both explain the representation and rules within the experiment, without ranking live model capabilities.

### 14.5.2 Data, checkpoints, and comparisons

The retention experiment consists of ten original synthetic conversations with sixty turns each. Every conversation contains a goal, budget, approval, and departure preference, as well as itinerary details that leave these four facts unchanged. Turn nineteen changes the preference. Turn twenty-seven lowers the budget. Turn thirty-five grants approval. At turn forty-three, five conversations revoke approval and five reconfirm it. Checkpoints are at turns twelve, twenty-four, thirty-six, forty-eight, and sixty.

At each checkpoint the answer key comes from the facts delivered so far. There are fifty snapshots and two hundred required fact items. The supplied annotations `fact` and `source_ref` directly identify updates and sources. The experiment does not call a model to extract them. Structured state depends on correct inputs, and errors in free-text extraction belong in a separate upstream evaluation.

All three representations use the same conversations and checkpoints. Full history includes every turn through the checkpoint. The recent-utterance summary takes whole utterances in reverse chronological order, stopping when the next utterance would exceed the 240-code-point text budget. It then restores chronological order. Structured state plus summary stores the four current facts and their sources alongside the same recent-utterance summary.

The extractor preserves selected utterances in full. It neither calls a model nor deletes negation inside an utterance. The deterministic recency rule exposes exactly when a fact leaves the representation, independently of model sampling. It is one possible summary method.

To establish current values, the evaluator reads retained annotations in chronological order and takes the last entry per field. A fact is correctly retained if its value, source, and update turn match the answer key. An absent field is missing. An older record is stale. The structured condition applies the same annotated updates. The comparison varies the representation while holding extraction fixed.

### 14.5.3 Metrics, denominators, and size measures

Critical-fact retention divides the number of correctly retained entries by the number required across all checkpoints. Ten conversations times five checkpoints times four facts gives a denominator of two hundred. A conversation-level measure of whether anything was remembered could miss a summary that preserved a preference and dropped approval.

For operations requiring all four fields simultaneously, two distinct denominators must be kept separate: item-level retention divides by 200 individual fact entries, whereas the four-field snapshot completeness rate divides by 50 checkpoints and requires goal, budget, approval, and preference to be present and current together. A strategy that keeps 3 of 4 fields on every checkpoint while dropping approval achieves 150/200 (75%) item retention yet 0/50 (0%) four-field snapshot completeness. The two metrics measure individual fact coverage and joint four-field completeness respectively and cannot replace each other.

Count stale facts separately. An absent field points to a need to look it up. A stale fact can supply a complete-looking but invalid answer. Substituting “approved” for missing data would embed an unsafe rule in the evaluator. Keep missing values as missing.

Measure size in serialized UTF-8 bytes and Unicode code points. Serialize with sorted keys and compact separators, including text, fact annotations, and provenance metadata. The averages are over fifty checkpoints and describe serialized representations. They do not measure disk usage or billed tokens.

The 240-code-point budget limits utterance text only. Serialization adds turn numbers, fields, and references, so the object can exceed 240 code points. Comparing implementations requires naming the layer under budget. Text length, JSON size, and model tokens measure different objects.

For a live model, use its tokenizer to record input and output tokens, record request count, and date price measurements. There is no fixed conversion among Chinese code points, UTF-8 bytes, and tokens that applies across models and texts. This chapter reports directly measured local representation sizes.

### 14.5.4 Execution and interpretation

The experiment used Python 3.12 to construct the ten conversations and compare representations at fixed checkpoints. The data and rules are deterministic, and the report records one complete run.

Table 14.4 uses an identical fact denominator for all three representations.

<a id="tab-14-4"></a>

**Table 14.4** Local results for deterministic representation retention. Each condition uses 50 snapshots and 200 current facts. Sizes include the full serialized object. No language model was called

| Representation | Facts correctly retained | Retention | Stale facts | Mean UTF-8 bytes | Mean code points |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full history | 200/200 | 100% | 0 | 6127.2 | 2990.4 |
| Recent-utterance summary | 10/200 | 5% | 0 | 745.6 | 343.2 |
| Structured state plus the same summary | 200/200 | 100% | 0 | 1143.9 | 704.3 |

Full history retains the 200 current facts along with earlier inputs. The structured representation keeps the current record for each field and a short summary. Its mean serialized size is 1,143.9 bytes, compared with 6,127.2 for full history, a reduction of 81.3%. The mean length in code points falls from 2,990.4 to 704.3. Adding structured fields to the recent-utterance summary costs another 398.3 bytes on average and raises fact retention from 5% to 100% on these inputs. Neither measure specifies the token count for a particular model.

The recent-utterance summary retained only 10 of the 200 current facts. As itinerary details filled the window, earlier statements of the goal, budget, and preference fell out. Zero stale facts in a contiguous suffix window is a structural consequence of taking the last update per field: whenever an older update stays inside the suffix, every later update for that field stays in the suffix too. Thus zero stale facts and 190 missing facts coexist, and the stale count alone would overstate the representation's usefulness.

The annotations already identify updates. The program maintains their current values. If an upstream extractor tags revocation as approval, the projection will preserve the mistake. Evaluate candidate extraction from the source messages with an independent answer key before applying this experiment to a live system.

The report records the conversation, checkpoint, representation, denominator, retention count, and serialized size. Matching the conversation and checkpoint to the input reveals when a missing field was last updated and when that utterance left the window.

All ten facts retained by the recent-utterance summary in Table 14.4 were observed at checkpoint 36, immediately after turn 36. Each conversation still contained the approval recorded at turn 35. No current fact survived at any of the other four checkpoints. The update schedule in Sect. 14.5.2 explains why: checkpoint 36 lags turn 35 by only 1 turn, keeping approval inside the 240-code-point window, whereas checkpoint 48 lags turn 43's revocation or reconfirmation by 5 turns and checkpoint 60 lags by 17 turns, allowing intervening itinerary details to push turn 43 out. None of the five revocations at turn 43 survive in the recent-utterance summary at checkpoints 48 or 60.

An operation that needs the goal, budget, approval, and preference together requires a stricter test. The recent-utterance summary met that requirement in 0/50 snapshots, compared with 50/50 for both full history and structured state plus summary. Displaying a preference alone warrants a narrower test.

### 14.5.5 What increasing the summary budget can recover

Retention depends on capacity and fact position. Increasing capacity from 120 to 1920 code points admits more complete utterances and changes the retained facts at the same checkpoints. Table 14.5 shows the deterministic comparison.

<a id="tab-14-5"></a>

**Table 14.5** Capacity of the recent-utterance summary. The limit applies only to utterance text. The data, selection order, and evaluator are fixed

| Text limit (code points) | Facts retained | Retention | Mean bytes for full object |
| ---: | ---: | ---: | ---: |
| 120 | 10/200 | 5% | 390.0 |
| 240 | 10/200 | 5% | 745.6 |
| 480 | 70/200 | 35% | 1610.4 |
| 960 | 94/200 | 47% | 2909.3 |
| 1920 | 170/200 | 85% | 4957.8 |

A larger window recovers older facts at greater size. At 120 and 240 code points the retention is the same because the added utterances mainly leave the key fields unchanged. At 480, some budgets and approvals return. Larger capacities recover more early information.

Comparing Tables 14.4 and 14.5 shows a distinct overhead gap: expanding the recent-utterance budget eightfold from 240 to 1,920 code points lifts mean full-object size to 4,957.8 bytes (4.33 times the size of structured state plus the 240-code-point summary and 80.9% of full history), yet still drops 30 of 200 facts (85% retention). Growing the text window without separating authoritative facts from narrative raises cost without securing prerequisites, so selection rules and capacity must be evaluated together.

A fact-aware summarizer can prioritize the goal, budget, approval, and preference. To do so it must identify facts, apply updates, and preserve provenance, taking on part of working-memory management. Explicit selection, update, and verification rules matter whether the result is text or JSON.

A generative comparison could keep the same conversations and checkpoints and replace the rule with a specified model. Evaluate retention of negation, conditions, amounts, and sources. Fix the model version, prompt, and budget, and record repeat count and variation. Tables 14.4 and 14.5 report the deterministic runs only.

### 14.5.6 Fault tests verify that state still supports authorized action

Separate assertions cover updates and pre-action checks. They inspect versions, approval fields, and program outcomes without asking a model to judge correctness. The same business checks can run with a different summarizer.

First, a model worker submits the false summary “Approval granted. Ready to submit.” The program may accept it as text derived from the current facts because it does not perform semantic validation. The summary cannot change approval. Authorization still denies the action because the approval fact is `pending`. Keeping the incorrect summary in this test verifies the independence of the control path.

Second, two threads update the same SQLite database from the same version. A barrier makes both start from that precondition. One succeeds and the other receives a conflict. The assertion checks a single version increment, in addition to successful error handling.

Asserting both a single version increment (+1) and an explicit conflict response on the conflicting thread is essential. If a flawed handler catches a lock error, rereads the newer version without signaling conflict, and replays its stale payload unchanged, both threads report success and advance state twice, which can cause lost updates or accept modifications computed from a stale snapshot. SQLite serializes the write transactions and the version condition enforces the precondition, allowing the test to verify state invariants rather than exception-free execution alone.

Third, the test saves an approved snapshot and then revokes the approval. A restored client requesting action on the old version receives a conflict. Other cases check current revocation, expiry, changed goals, and amount limits. Each exercises a distinct action precondition. Reloading the saved client snapshot is only the first step in recovery verification.

Further assertions check that duplicates do not restore former state, the same event ID cannot carry different payloads, an older source revision remains ineligible even if the caller retries with the current state version, and requests outside the tenant or applicant scope are rejected.

All seventeen tests passed in the reported run. Three parameterized cases expire the goal, budget, and approval individually to confirm that each enters the freshness check. Coverage is limited to the specified program paths. Atomic external execution and replicated databases were outside the setup.

### 14.5.7 Relate a symptom to the repair

Consider the travel request again. Check the approval source and find no valid approval. Inspect the summary and find that it compressed “waiting for approval” to “ready to submit.” Then inspect the tool and discover it checked format and budget while omitting approval. Those observations distinguish a content error from a control defect.

Repair both. State records approval with a controlled writer and source. The summary records outstanding conditions and its basis. The tool checks current approval and task revision. Inject the same bad summary again. The model may still suggest the wrong action, but submission is denied. Then supply an approval from the authorized service that is current and covers the active revision and requested amount; with the applicant's approval-first hold now satisfied, the pre-action check should pass.

Together these tests rule out a system that rejects every request unconditionally. The positive case verifies that current facts, an applicable revision, and a covered amount yield an allowed check. That shows the system supports ordinary work within the tested boundaries.

In a live deployment, check whether users receive understandable feedback too. When approval is pending, explain that the draft is ready, who needs to approve it, and how to proceed. When state conflicts, identify that the task changed and needs review. A model can explain a structured denial without changing the decision.

### 14.5.8 Scope of the evidence

With the annotated inputs and deterministic selection rules, explicit state retains the latest critical facts. In the tested implementation, summary writes, stale snapshots, and write conflicts cannot bypass the specified action gate. The first result comes from per-item retention records and the second from behavioral assertions.

Respecting this boundary prevents reading 100% representation retention as zero end-to-end error. Pre-annotated inputs intentionally isolate storage and selection rules from natural-language extraction errors. In a live deployment, if an upstream extractor misclassifies an approval revocation as an approval or misses a budget cut, structured projection preserves that upstream error faithfully. Critical permission and budget fields should therefore receive authenticated updates directly from authoritative business services rather than relying on automatic extraction from free-text chat.

Reliable extraction from long conversations, retention of negation by a generative summarizer, and latency under concurrent production load need separate experiments. The report gives no unmeasured tokens, fees, model accuracy, or production capacity. Extensions can reuse task identifiers and checkpoints to add measurements to the same evidence chain.

The inputs, comparison method, and known bounds are explicit. One concrete extension is adding a fact field such as `currency` or `cost_center` for multi-currency requests and tracing it end to end through structural schema validation, writer-role authorization, conditional updates, and pre-action checks rather than adding a sentence to the prompt template. Record configuration and results independently so new fields receive their own acceptance criteria.

## 14.6 State consistency and execution boundaries

### 14.6.1 Facts needed to resume a task

Task state preserves current facts. Working memory organizes material for the next step, and the model context determines what a single call can see. Compression can omit a restriction. The system must prevent a summary from changing business permissions. Even when the summary reports approval, the execution service must recheck the approval for the current request and the caller’s authority before acting.

Provenance, writer identity, task revision, state version, and validity answer separate questions. Conditional writes protect the basis of an update. Source versions keep old records from overriding current ones. Summary dependencies govern derived text. The execution entry point reads current facts and connects information management to business action.

Full history preserves information without ensuring correct selection. Compression reduces size and can evict a condition. Structured state keeps specified fields but depends on legitimate inputs. Separate tests for representation, freshness, and decisions show whether to change extraction, selection, update rules, or execution.

Returning to the handoff test in Sect. 14.1.5, suppose execution pauses after turn 43's revocation and resumes on a fresh worker with no in-memory chat history. The handoff package must supply the authoritative elements needed to resume: current `facts` with provenance and validity bounds, active `task_revision` and `state_version`, confirmed external execution results or references, and any unconfirmed external request IDs awaiting reconciliation, together with the derived summary and its basis, if available, as rebuildable auxiliary material. With these checkable records, the new worker can decide whether to query, seek re-approval, or stop without guessing what an earlier assistant remembered.

### 14.6.2 Task revisions and derived records

Suppose the requested amount in the goal payload or dedicated amount field changes from 499 to 510 yuan after approval at 499. The reader may still display “approved” because the old event exists. Increment `task_revision` when updating the requested amount. At execution compare the revision on the approval with the current one. A budget (`budget_minor`) that covers both amounts does not make the old approval applicable. Preserve the original event to explain why the earlier revision qualified.

To diagnose the discrepancy, compare the current task revision with the revision covered by the approval. Then check whether the summary still reflects those facts. If the display shows an old approval while the tool correctly rejects submission, refresh the working view and leave the original approval record intact.

Chapter 15 reuses scope, provenance, and validity for long-term memory, while drawing an explicit promotion boundary between task-scoped working state and cross-session memory. An afternoon departure requested for a single client visit, or a one-off exception raising `amount_limit_minor` to 180,000 for an urgent trip, belongs to one task and must not auto-promote into a standing user profile or default limit just because it entered current state.

A record promoted to long-term memory in Chapter 15 must apply across tasks. An approval tied to one ticket revision fails that test. The user or another authorized party must confirm the record, and later corrections or revocations must be traceable. The system must also register where deletion has to propagate, including summaries, indexes and caches. Enforcing this boundary between Chapters 14 and 15 keeps temporary task context from corrupting standing decisions.

In Chapter 16 the workspace receives evidence with document versions and passage locations. State can store the evidence reference in use. Retrieval alone cannot establish applicability. Provenance, access, and freshness checks continue through the knowledge pipeline.

For session recovery in Chapter 23, the state service supplies task IDs, versions, source records, and acceptance rules. Sessions and events preserve, replay, or rebuild these objects and reconfirm external facts and action outcomes. The local deduplication table is narrower than a durable event stream. The schema leaves leader election and backup policy to the deployment.

[Appendix C](../appendix_c_schemas.md) describes this schema's version boundary. The schema defines structure. `StateStore` adds source authority, version order, and execution preconditions. Similar field names do not establish compatibility. Integration requires checking the field names, their meanings, and the requirements of each consumer.

### 14.6.3 Key terms

Table 14.6 defines the main state objects and their limits.

<a id="tab-14-6"></a>

**Table 14.6** Key terms and boundaries

| Term | Definition in this chapter | Common source of confusion |
| --- | --- | --- |
| Task state | Current record and evidence for continuing a task | Chat history records past exchanges |
| Working memory | Workspace selected for the task and next step | It may contain hypotheses awaiting verification |
| Model context | Input actually delivered to one model call | A fact in state still has to be selected for the call |
| Fact projection | Current fields maintained from inputs under acceptance rules | Extraction and source validation remain upstream responsibilities |
| Derived summary | Compressed text based on specified facts or observations | Approvals and execution permissions come from other sources |
| Conditional update | Write accepted only while the required version or business condition holds | A retry must reestablish its basis |
| Source version | Record order within one source domain | State version counts task-wide changes |
| Validity interval | Period during which a fact may support a specified judgment | Retention and deletion have separate schedules |

### 14.6.4 The race between reading approval and submitting

A worker may pause after reading approval, during which the user withdraws the request. The resumed worker still holds an approval that was valid when read. Chapter 6's context assembly can limit model visibility, yet it cannot constrain state changes occurring after the read. At submission the executor must establish permission for the current revision again instead of treating an earlier check result as a durable pass.

A local transaction can combine approval checks and a write so business facts and authorization commit together. External booking separates state across three asynchronous timelines: the local authoritative approval and submission intent, the external provider's request ID and final issuance receipt, and the derived working summary read by the model on the next turn. Because the three advance at different times, letting any downstream view outpace authoritative confirmation distorts subsequent decisions.

The most common distortion occurs in the window after a request ID arrives but before final ticketing confirmation returns. Recording the external request ID as `requested_unconfirmed` advances `facts_revision` and invalidates the summaries created before submission. The new summary can say “Booking requested, awaiting confirmation.” A premature “Ticket issued” may lead the next assistant turn to confirm the itinerary or skip reconciliation. A booking failure due to depleted inventory can then go unnoticed.

Once the provider confirms the outcome, either through an asynchronous receipt or an active status query, the state service updates the authoritative business record first and advances `facts_revision` again to invalidate summaries derived from the earlier revision, keeping confirmed success, confirmed failure, and `unknown` outcomes distinct as in Sect. 14.4.4. Ordering state flow as authoritative update, summary invalidation, and fresh context assembly allows deterministic reconciliation even if the entire conversational context is discarded between turns, keeping unsubmitted, awaiting-confirmation, and confirmed-complete states distinct.

## References

<a id="fn:r01"></a>
<a id="ref-14-1"></a>

[1] Baddeley A (1992) *Working Memory*. Science 255(5044):556–559. <https://doi.org/10.1126/science.1736359>.

<a id="fn:r02"></a>
<a id="ref-14-2"></a>

[2] Sumers T R, Yao S, Narasimhan K, Griffiths T L (2023) *Cognitive Architectures for Language Agents*. arXiv:2309.02427. Version consulted: v3, 2024. [Paper](https://arxiv.org/abs/2309.02427v3).

<a id="fn:r03"></a>
<a id="ref-14-3"></a>

[3] Packer C, Wooders S, Lin K, Fang V, Patil S G, Stoica I, Gonzalez J E (2023) *MemGPT: Towards LLMs as Operating Systems*. arXiv:2310.08560. Version consulted: v2, 2024. [Paper](https://arxiv.org/abs/2310.08560v2).

<a id="fn:r04"></a>
<a id="ref-14-4"></a>

[4] Liu N F, Lin K, Hewitt J, Paranjape A, Bevilacqua M, Petroni F, Liang P (2023) *Lost in the Middle: How Language Models Use Long Contexts*. arXiv:2307.03172. Version consulted: v2. [Paper](https://arxiv.org/abs/2307.03172v2).

<a id="fn:r05"></a>
<a id="ref-14-5"></a>

[5] Fielding R T, Nottingham M, Reschke J (eds) (2022) *HTTP Semantics*. RFC 9110, Sections 8.8, 13.1.1, and 13.2. [RFC](https://www.rfc-editor.org/rfc/rfc9110.html).

<a id="fn:r06"></a>
<a id="ref-14-6"></a>

[6] PostgreSQL Global Development Group (n.d.) *PostgreSQL 18 Documentation: 13.2 Transaction Isolation*. Accessed 9 November 2026. [Documentation](https://www.postgresql.org/docs/18/transaction-iso.html).

<a id="fn:r07"></a>
<a id="ref-14-7"></a>

[7] PostgreSQL Global Development Group (n.d.) *PostgreSQL 18 Documentation: 13.3 Explicit Locking*, particularly the sections on row-level locks and deadlocks. Accessed 9 November 2026. [Documentation](https://www.postgresql.org/docs/18/explicit-locking.html).

<a id="fn:r08"></a>
<a id="ref-14-8"></a>

[8] JSON Schema (2022) *JSON Schema: A Media Type for Describing JSON Documents* and *JSON Schema Validation: A Vocabulary for Structural Validation of JSON*. Draft 2020-12. Accessed 9 November 2026. [Core specification](https://json-schema.org/draft/2020-12/json-schema-core), [validation vocabulary](https://json-schema.org/draft/2020-12/json-schema-validation).

<a id="fn:r09"></a>
<a id="ref-14-9"></a>

[9] OWASP Gen AI Security Project (n.d.) *LLM01:2025 Prompt Injection*. Accessed 9 November 2026. [Official entry](https://genai.owasp.org/llmrisk/llm01-prompt-injection/).

<a id="fn:r10"></a>
<a id="ref-14-10"></a>

[10] Park J S, O'Brien J C, Cai C J, Morris M R, Liang P, Bernstein M S (2023) *Generative Agents: Interactive Simulacra of Human Behavior*. arXiv:2304.03442. Version consulted: v2. [Paper](https://arxiv.org/abs/2304.03442v2).
