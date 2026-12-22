# Chapter 19: Multi-Agent Communication and Coordination

## Abstract

Multi-agent collaboration needs rules for when messages arrive, when execution authorization takes effect, and when a result can change task state. Starting from duplicate claims and late submissions, this chapter compares message passing, shared task boards, and blackboards. It distinguishes tasks, messages, assignment epochs, and results, then specifies the rules for claiming, acknowledging, leasing, renewing, submitting, verifying, canceling, and reassigning work. It covers deduplication, atomic updates, clocks, and external side effects. A fault scenario with three workers and twenty tasks includes an event-by-event walkthrough and a local persistent queue run that distinguish simulated behavior, business effects, and distributed execution.

## Keywords

Communication protocol · Coordination · Lease · Acknowledgment · Assignment epoch · Idempotency · Consistency · Failure recovery

## 19.1 Duplicate claims and late results

### 19.1.1 Two members both report completion

Return to the enterprise policy-research and ticketing assistant. The coordinator asks worker A to check the policies for a claim and prepare a draft. A starts reading the policies, but its claim acknowledgment is lost. The coordinator assumes work never started and assigns the same task to B. B returns a result quickly, and the verifier accepts it. A then submits a draft that still cites older intermediate material. The system overwrites the task record with the last message to arrive, and the user receives A's version. This fictional case illustrates a protocol failure.

Both workers may have carried out the task they saw carefully, and the coordinator was trying to prevent a stall. The failure came from ambiguous state. Who held the assignment? Was the original grant still valid? When did the new worker take over? Could a late message replace a verified result? A group chat alone fails to establish a unique answer.

In [Chapter 18](ch18_multi_agent_roles.md), the team assigned accountability for the root task and bounded its delegation budget. Those rules identify who drives the task to closure. Concurrent changes to the same record need further rules for which messages request a transition, which checks the recipient performs, how requests are rejected, and how to query and resume after message loss.

A prompt asking workers to avoid duplicates gives them no way to discover a reassignment. Silence also leaves the coordinator unable to tell whether a worker missed the task, is still running, or has finished but failed to report. Make the relationship between authorization and result checkable. Treat timeouts as uncertain outcomes.

### 19.1.2 Arrival order and effective order

Track at least two timelines. The message timeline records sends, delivery, redelivery, and acknowledgment. The task timeline records grants, revocation, takeover, candidate acceptance, and closure. Messages can arrive out of order or repeat. Task transitions still require their stated preconditions.

If A holds assignment epoch seven and B holds epoch eight, A's late submission cannot replace the accepted result from epoch eight. Current authorization and task state determine which result takes effect. The older result may still be useful for an audit or additional research.

Wall-clock timestamps from different machines do not establish the causal order of distributed events. Lamport's work on event ordering and logical clocks provides a basis for analyzing that relationship. [1](#ref-19-1) The protocol uses request correlation, task versions, and authoritative state to interpret messages. Timestamps help diagnosis, while the authorization checks govern effects.

### 19.1.3 Safety and recovery conditions

The protocol requires three safety properties. A task can have at most one execution grant the system recognizes as valid at a time. Submissions from stale assignments, canceled tasks, or mismatched revisions cannot change the current result. Redelivery cannot apply a closure operation twice. These guarantees require the receiver to run the checks and update durable authoritative state atomically. External services need their own enforcement.

When communication recovers, the state service is available, and a qualified executor and enough budget remain, the protocol must be able to resume a stalled task or give it a clear terminal state. If these preconditions fail, the system can stop automated processing and escalate. Test the safety guarantees and recovery conditions separately.

[Chapter 20](ch20_collective_reasoning.md) takes up disagreements over evidence and opinions. This protocol first attaches the deliberations and decisions to the right task and grant.

## 19.2 Communication and state models

### 19.2.1 Message passing with explicit recipients and obligations

Message passing sends requests, evidence, or status updates to a specific recipient or a controlled topic. It works well with clear handoffs, isolated context, and asynchronous waits. A policy researcher can send evidence to a verifier, and a coordinator can notify the current worker to stop.

Track successful sends, receives, processing, and durable results separately. A sender can crash after sending, the recipient can exit partway through, and a response can be lost. A message therefore needs an identity, a correlation, and explicit conditions for acceptance. A record stating that a request was sent to B leaves current ownership unresolved.

Both direct and brokered messaging need application-level state. A broker can route, buffer, and redeliver messages. Business acceptance belongs to the application. RabbitMQ separates publisher confirms from consumer acknowledgments, showing why each acknowledgment needs a named party and a specific responsibility. [2](#ref-19-2)

Scope a grant request to one bounded item or an explicit batch. Free text that asks for twenty tasks and receives a single “received” does not identify which work was authorized or remains pending. A batch interface can return a queryable outcome for each logical task.

### 19.2.2 A shared task board with safe updates

A shared task board lets members read work records and request updates. Store pending tasks, current executors, candidate results, and acceptance status. Workers can use the board to find out who is checking an approval rule and which draft is being verified.

A shared store still needs concurrency controls. A and B could both read `ready` and then unconditionally overwrite the assignee, each believing the claim succeeded. Combine the check that the task is claimable and the write of the grant into one indivisible update, or use an equivalent storage guarantee. Only a successful update authorizes execution.

A board notification can lag behind the record. Someone may have already claimed a task by the time another worker sees the notification that it is available. Treat the notification as a reason to query again or submit a conditional request. A stale cached display can be acceptable for users, while authorization checks must follow the agreed consistency semantics.

The **authoritative task state** is the record on which the protocol bases acceptance. A logical service can manage it with a replicated store behind it. [Chapter 22](../part6/ch22_orchestration_runtime.md) and [Chapter 23](../part6/ch23_sessions_events_state.md) discuss replication, leader selection, and persistence.

### 19.2.3 Incremental contributions on a blackboard

A blackboard organizes intermediate problems and partial solutions in a shared space. Knowledge sources contribute according to the current problem state. A task board primarily tracks ownership and workflow, while the blackboard also tracks emerging candidate explanations and which changes trigger further work. Nii distinguishes knowledge sources, the shared problem state, and control. A concrete implementation must supply each component. [3](#ref-19-3)

A policy blackboard can layer application facts, relevant clauses, applicability judgments, and open conflicts. Adding that approval is still pending can trigger a check of approval criteria. A policy-version change can return an earlier candidate to verification. Workers contribute incrementally to the same problem state.

Define who may post facts, edit verified clauses, trigger recomputation, and suppress repeated triggers. Letting every contributor overwrite the conclusion can combine inconsistent views. Keep authorization, versions, and budgets explicit.

The three mechanisms can coexist. Send notifications through messages, record claims and closure on a task board, and organize evidence and interpretations on a blackboard. Set an authoritative location for each kind of information. The task record owns assignments, the versioned repository owns original evidence, and the discussion space holds intermediate opinions. Members can exchange information flexibly without treating local views as authoritative.

### 19.2.4 Discussion content and control messages

Members use natural language to explain policies, ask questions, and compare reasons. A suggestion to close a task can inform a decision. A `close_task` request must identify the actor, task, and preconditions. Keep those different forms separate so quoted documents, model replies, and chat text cannot acquire control authority.

Use explicit control types for claims, lease grants, renewal, candidate submission, cancellation, and status queries. The recipient runs fixed checks for the type. Content from a task remains untrusted data even when it asks for immediate approval.

Bind discussion to the right context. An explanation for T07 belongs outside T08's verification record. A comment on an older policy version requires review before it supports a newer one. Store large materials as versioned objects or objects identified by content digests, and send references with short explanations. The recipient still checks access and confirms that a referenced object is an appropriate source.

When converting model suggestions into control requests, controlled application logic supplies missing fields, checks schema and permissions, and calls the protocol endpoint. Identity comes from an authenticated connection, a credential, or an equivalent security context. A claim such as `sender: coordinator` in the message must match that identity.

### 19.2.5 Identifiers and their distinct scopes

`task_id` identifies the persistent logical task across redelivery and worker changes. `message_id` identifies one control request or event and stays the same when the same semantic payload is sent again. `assignment_epoch` distinguishes successive execution grants for the same task. The distinction lets the protocol recognize a retry or a valid takeover.

**Task revision** changes when facts, scope, or acceptance criteria change. **State version** changes on accepted updates such as a claim, lease renewal, or candidate acceptance, and supports conditional writes. A current assignee could prepare an answer using the old amount. Check its task revision as well as its epoch. A renewal can change the state version while retaining the same policy facts.

Event identifiers need namespaces. CloudEvents 1.0.2 identifies an event by its source and ID and permits retransmission with the same ID. [4](#ref-19-4) This protocol deduplicates by authenticated source and `message_id`. Applying the CloudEvents specification and coordinating tasks are separate implementation concerns.

Table 19.1 distinguishes retransmission identity from current authorization.

<a id="tab-19-1"></a>

**Table 19.1** Control-message fields and idempotency boundaries. The table describes the conceptual protocol. The implementation fields are mapped below.

| Field or group | Question answered | Receiver checks |
| --- | --- | --- |
| `schema_version`, `type` | How is the message interpreted and which operation is requested? | Version and type are supported and the payload matches the schema |
| `task_id`, `parent_task_id` | Which work and delegation chain does it belong to? | Task exists, scope is accessible, and the parent-child relation agrees with authorization |
| `message_id`, source | Is this a redelivery of the same request? | Deduplicate within the authenticated source namespace and require stable content for a given ID |
| `sender`, `receiver` | Who requests processing and by whom? | Claims match authenticated identities and task and operation permissions |
| `correlation_id`, `reply_to` | Which request does the acknowledgment answer? | Verify correlation before accepting it as the result of this request |
| `task_revision` | Which facts, scope, and acceptance criteria apply? | Compare with the current accepted revision |
| `assignment_epoch`, `lease_id` | Which execution grant is used? | Holder, epoch, and lease match, and state allows the operation |
| `deadline` and lease expiration | How long can the task and grant remain active? | Use authoritative time and the current record. The sender cannot extend the deadline on its own |
| `result_id`, `payload_ref`, `payload_digest` | Which candidate is being delivered? | Object is retrievable, matches the digest, has valid structure, and is bound to the task |
| `evidence_refs` | Which materials support the decision? | Source versions, locators, and access scope follow the contract |
| `expected_state_version` | Which observed state permits the update? | Apply snapshot conditions and reread on conflict before retrying |
| `ack_for`, `outcome`, state summary | What decision did the receiver make? | Distinguish durable acceptance, rejection, and the task's subsequent state |
| `trace_id` and session correlation | How can diagnostic records be connected? | Align formal fields with the runtime chapters. These fields carry no authority |

Requirements depend on the message type. A claim request has yet to receive a lease. A query can omit a result. A submission is bound to the current grant and task revision. A field inventory still needs per-message rules.

The local implementation uses `coordination-local-1`. It maps task revision to `revision`, assignment epoch to `epoch`, and expiration in authoritative time to `lease_until`. Holder, epoch, and expiration define the authorization together, without the separate `lease_id` shown below. `candidate_id` identifies the candidate and acknowledgments check the digest of the request body. See [Appendix C](../appendix_c_schemas.md).

### 19.2.6 Contents of a submission request

This conceptual request shows how the task, revision, assignment, and candidate are bound. Transport authentication and actual artifact addresses are omitted.

```json
{
  "schema_version": "coordination-draft-0.1",
  "type": "submit_result",
  "task_id": "T07",
  "message_id": "worker-b:submit:42",
  "sender": "worker-b",
  "receiver": "task-authority",
  "task_revision": 3,
  "assignment_epoch": 8,
  "lease_id": "lease-T07-8",
  "result_id": "result-T07-8-a",
  "payload_ref": "draft:T07:8:a",
  "payload_digest": "<SHA-256 digest of the candidate content>",
  "evidence_refs": ["P04@1.0:P04#1"]
}
```

After checking JSON structure, verify that the connection belongs to `worker-b`, that B holds T07, that revision 3 remains current, that the lease is still valid, and that the candidate is retrievable. Acceptance at this point admits a candidate. Its policy judgment still requires verification and the accountable role must close the root task.

Keep schema-constrained control fields separate from free text. The text can explain “pending approval.” A string such as `completed=true` appended to the text has no effect on task state. The message format supports validation and the transition rules govern the resulting update.

## 19.3 Task assignment and coordination protocol

### 19.3.1 Claiming pending work

The protocol uses six primary states. `ready` is assignable, `leased` has a valid execution grant, and `submitted` has a durable candidate awaiting acceptance and closure. The terminal states for the current round are `completed`, `cancelled`, and `escalated`. Track the application status separately. Research can finish with a correct report that approval is still pending.

A member requests a claim. The authority checks that the task is claimable, the member is qualified and authorized, the deadline is in the future, and the root budget covers work and recovery. On success it atomically records the holder, a higher assignment epoch, a unique lease identifier, expiration, and a budget reservation, then advances the state version.

If A and B request a claim simultaneously, only one conditional write can succeed. Return an explicit rejection or a result that requires another query to the other worker. A stale observation of availability carries no authorization. The committed grant supplies it.

The assignment epoch increases with each new grant, need not be consecutive, and stays unchanged on retry of the same request. Revocation or expiry invalidates the grant and can return the task to `ready`. The next successful claim obtains a higher epoch. Even before then, the protocol rejects late submissions by checking state, holder, and expiry.

The lease clock starts when the grant is persisted. The worker starts after receiving a valid grant receipt or confirming through an authoritative query that it currently holds the task. A lost receipt can leave the task occupied temporarily with no work underway. Queries, redelivery, and expiry address that availability cost while preserving a single recognized holder.

### 19.3.2 What an acknowledgment confirms

A transport acknowledgment can confirm a broker received a message. A grant receipt confirms a durable assignment. A submission receipt conveys whether the candidate was accepted or rejected. A completion notice follows verification and closure. Each ends a different wait. Stop the corresponding retries only after obtaining an acknowledgment correlated to that request.

A broker receipt does not permit a submitter to delete its only copy of a candidate because the application may still need it. An accepted candidate receipt allows stopping submission retries. The user still awaits verification and final delivery. The verifier may find a clause inapplicable or the owner may require further research after inputs change.

Return the request identity, outcome, and a queryable state summary. Use stable rejection reasons such as expired lease, revision mismatch, or conflicting candidate content. An HTTP success or a generic “handled” does not tell the caller whether the result took effect. Keep that application meaning consistent across transports.

Figure 19.1 shows the normal sequence from claim to closure. Candidate acceptance precedes independent verification, and completion follows closure by the accountable role. Record the worker's grant separately from the root task's accountability.

![Sequence for claim, execution, candidate submission, verification, and closure](../../images/ch19/fig-19-01-task-sequence.svg)

<a id="fig-19-1"></a>

**Figure 19.1** Three stages of coordination. The authority persists the lease and then accepts the candidate durably. Final closure waits for independent verification. If an acknowledgment is lost, query the original request so its effect is applied only once.

When a durable receipt exists, compare the payload and return the recorded outcome. For a new request, check current conditions.

- A claim requires a `ready` task, a valid deadline, and enough budget. It records the holder and epoch and sets `leased`.
- A renewal requires the current holder and a lease that has yet to expire. It updates expiration and keeps `leased`.
- A submission requires `leased` and a valid revision, epoch, and expiration. It records the candidate and receipt and sets `submitted`.
- Closure requires verification bound to the current candidate and an authorized actor. It sets `completed`.
- Cancellation requires authorization and a nonterminal task. Once `cancelled`, the task rejects late candidates.

### 19.3.3 Leases, time sources, and bounded renewal

A **lease** is an authorization with an expiration. When a worker fails to return, expiry lets the system recover without waiting indefinitely for release. Gray and Cheriton studied leases and their timing assumptions for distributed cache consistency. Task scheduling borrows the mechanism of time-limited authorization. [5](#ref-19-5)

The authoritative service checks expiration. A new submission can be accepted only if the grant is valid and the authoritative processing time is strictly before the deadline. Arrival exactly at the deadline is expired. A worker's claim that it finished earlier cannot settle that check because messages can stall and client clocks can be unreliable. Allow time for transmission and processing.

A local worker clock schedules reminders and early renewal attempts. The current holder requests renewal using the existing epoch and lease identity. Accept it while the old lease is still valid, subject to the root deadline, remaining budget, and maximum duration. A late request cannot revive an expired grant.

A heartbeat shows recent connectivity. Progress and entitlement to renewal need independent checks. If heartbeats trigger renewal, verify task, holder, progress, and limits so an unproductive worker cannot occupy the task indefinitely.

A single-process simulation can use one virtual clock. A monotonic timestamp from a process may be incomparable after a service restart or node failover. The runtime needs persistent expiration semantics, cross-node clock assumptions, or conservative recovery. If expiry is uncertain, defer granting write authority to a new worker until the old grant can be ruled out.

An expired worker may still be running or sending requests. The receiver must enforce authorization after expiry. An external resource must also recognize stale grants, as discussed in Section 19.4.

### 19.3.4 Candidate submission and independent acceptance

Protocol checks precede business checks. First validate identity, permissions, schema, deduplication and payload consistency, task revision, assignment, lease, and state. Then check whether the clauses support the judgment and the draft meets requirements. A correctly formatted and authorized submission may still contain an incorrect answer.

For a new submission, the authority conditionally updates a task that is still `leased`, recording candidate ID, content digest, evidence references, and receipt in one update and moving to `submitted`. If cancellation, expiration, or reassignment took effect first, reject the submission. If submission won the race, follow the `submitted` rules. The authoritative update order decides which operation succeeded.

Include time in the atomic decision. A valid lease observed before the deadline can expire before a write. Define when acceptance takes effect and ensure the authoritative time at that point is strictly below expiration. If the storage transaction cannot express the time condition, implement an equivalent serialized decision and explain how it survives restart and failover.

After durable acceptance, use a verification deadline, owner checks, and escalation rules. The original execution timer cannot reassign a task in `submitted`. Separating the two timeouts protects a candidate under review and gives the authority a way to recover if the verifier disappears.

Bind verification to the specific candidate, including its result ID, digest, task revision, and assignment. An earlier pass cannot approve a later revision. Returned candidates need a reason and a next step, such as supplying facts, revising the draft, rerunning research, or seeking human review. Invalidate the old candidate's eligibility to take effect before granting a new assignment.

The accountable role confirms that the verification targets the current candidate, checks required outputs, reconciles the budget, and requests conditional closure. The `completed` record binds the final candidate and basis of acceptance. Retries can receive historical receipts, and late comments can be logged, while closure happens once.

### 19.3.5 Expiration, relinquishment, and takeover

Expiration first revokes the old grant. Clear the active holder, retain the assignment and spending records, stop scheduling work that depends on the old grant, and return an eligible task to `ready`. If the remaining budget, deadline, or reassignment limit rules out continuation, the accountable role sets `escalated`. Recovery draws from the root budget already in use.

A worker that relinquishes work must hand it over under the protocol. Its request identifies the current epoch, completed material, outstanding items, and in-flight operations. Once relinquishment is accepted, that worker loses the authority to submit new results. If the receipt is lost, it queries or replays the original request and waits for confirmation of its rights.

A worker takeover can transfer research from A to B with the same accountable role. If the owner also changes, apply the explicit handover in Chapter 18 and record the new owner and effective point. Ownership remains specific even when a worker disappears.

Figure 19.2 shows the main states and recovery paths. Replayed historical receipts produce no new transition. Rejected submissions from stale assignments or expired leases leave the current state intact.

![Lease-based task states and paths for return, cancellation, and escalation](../../images/ch19/fig-19-02-reassignment-state-en.svg)

<a id="fig-19-2"></a>

**Figure 19.2** Conflict resolution and reassignment state machine. Expiration applies to grants without a submitted candidate. The `submitted` state uses separate verification and closure rules. Claiming again after a return increases the assignment epoch. Cancellation and escalation require authorization and conditional updates. Old epochs cannot change current state. Original protocol diagram.

### 19.3.6 Cancellation, disputes, and adjudication

A cancellation request takes effect for subsequent updates only when accepted by the authority. The requester needs permission and supplies a target and reason. If completion already occurred, return the completed state and relevant record. If cancellation wins before submission, reject the subsequent candidate.

An authorized actor can also cancel a `submitted` task. Prevent the candidate from proceeding to automatic closure and prevent late verification from reactivating it. If an external action already took effect, follow the action protocol for compensation, human handling, or a report that it cannot be undone. Record the stop and any reversal of prior effects independently.

Negotiation can help choose a replacement or interpret a conflict. Its outcome needs an authorized update. Even if three members agree to assign B, B must wait for the authority to revoke the earlier grant, issue a new one, and acknowledge the change.

For disputes over evidence, freeze the candidate and version under discussion. Record who can adjudicate and how the decision takes effect. Chapter 20 covers evidence comparison and judgment. Escalate and preserve completed material if discussion exceeds budget or automated authority.

### 19.3.7 Allocation policy and protocol conditions

The protocol governs how an assignment becomes valid. The allocation policy chooses which work goes to whom. A coordinator can push tasks or have workers pull them from a shared board. Selection can use round robin, capabilities, permissions, estimated duration, or load. Every strategy goes through the same authoritative endpoint and respects current leases.

Push is useful when a coordinator knows global dependencies and priorities. Track member capacity so assignments do not pile up for busy workers. Pull suits independent tasks and variable worker availability. Separate discovery from claiming and use bounded backoff on contention. Backoff schedules the next attempt while keeping authorization and budget checks in force.

Business readiness belongs in the eligibility test. A draft task depends on a verified applicable policy version, even while unowned. The authoritative record can store dependencies and required result versions and check them at grant time. When an upstream result is returned for revision, reassess accepted downstream work against the dependency rules. Chapter 22 covers complex dependency graphs. The assignment protocol defines where these conditions are checked.

Treat a member's claimed retrieval skill or capacity estimate as input to selection. The permission service decides policy access and queryable reservations determine available capacity. If workers claim to be free while taking invisible assignments, deduplication cannot prevent overcommitment. Define when to reserve, release, and recover capacity and count the changes in scheduling costs.

On takeover, share task revision, verified sources, status of the old candidate, pending items, and spending. An old draft can guide the new worker. The new candidate still needs to be bound to the fresh grant and accepted. If rechecking costs more than the remaining budget, escalate.

Allocation also affects how long work waits. Always choosing the fastest task can starve longer important work. Ranking workers by completions can encourage splitting work into small tasks. Retain waits, lost claim races, reassignments, and deadline reasons so schedulers can diagnose fairness and capacity. These metrics can explain unfinished tasks even when stale-result rejection works correctly.

## 19.4 Conflict and consistency

### 19.4.1 Preventing repeated effects on redelivery

Expect redelivery during recovery. Missing an acknowledgment leaves the sender uncertain whether the receiver committed. Retry with the same logical request ID and payload and retrieve its recorded result. RabbitMQ documents how lost acknowledgments can cause retransmission and duplication. [2](#ref-19-2)

A deduplication record needs a request namespace and ID, a payload digest, an outcome, and a suitable state association. The same ID and semantic payload indicate a retry. Reject a changed payload under the same ID as a conflict. Bind the sender-supplied ID to an authenticated source so workers cannot collide with one another's requests.

Place deduplication and the task update inside a recoverable atomic boundary. If a process records the message as seen before updating the task and then crashes, retries may skip the update. If it changes the task first and crashes before recording the outcome, retries may apply it again. Commit the state change, outcome, and any pending outbound events together or recover with equivalent semantics.

Keep historical receipts distinct from current status. A candidate legitimately accepted yesterday might have been canceled today after an input correction. Replaying the request can report “accepted at the time, currently canceled.” Further action requires a query and a current grant.

Table 19.2 links recovery actions with the roles that can perform them.

<a id="tab-19-2"></a>

**Table 19.2** Coordination fault detection, recovery, and responsibility. Recovery remains subject to root budget, deadline, and authorization.

| Fault | Evidence | Recovery action | Responsibility and acceptance conditions |
| --- | --- | --- | --- |
| Duplicate claim or submission | Same authenticated source, message ID, and payload | Return the original result once | Authority records the decision and rejects a changed payload under the ID |
| Competing claims | Concurrent conditional updates to one claimable state | One grant takes effect. The other worker queries or takes other work | Coordinator manages allocation and the accountable role can query the holder |
| Lost grant receipt | Claimant has no receipt, while authority may have one | Replay the claim or query while retaining the original lease start | A retry cannot issue a second grant or automatically renew |
| Lost submission or result acknowledgment | Sender cannot confirm durable acceptance | Query and replay the original submission if unresolved | Return the historical receipt if accepted, with no repeated closure |
| Late submission from old worker | Holder, epoch, lease, or revision mismatch | Reject the transition and retain the cause and audit evidence | Current worker continues, and the original owner retains closure responsibility |
| Late renewal or unresponsive worker | Expired in authoritative time with no valid candidate | Revoke and either reassign within limits or escalate | Receiver enforces revocation alongside any stop notification |
| Result or verification after cancellation | Cancellation is authoritative and terminal | Reject reactivation and return terminal state and related records | Late messages cannot close again or initiate external operations |
| Verifier exits | Candidate remains submitted when the verification deadline arrives | Retain candidate and reassign verification or escalate | The earlier execution lease expiry does not restart research |
| Coordination service unavailable or partitioned | Trusted current state cannot be obtained | Stop issuing new grants, reconcile after recovery, and escalate at limits | Available authority or the human path decides. Recovery depends on communication |

### 19.4.2 Out-of-order delivery and fencing stale grants

A fresh message ID can carry an expired authorization. A can submit an ID never seen before after B takes over. Reject it by checking epoch, lease, revision, and state in addition to deduplication.

If old workers can still reach an external resource, the receiving resource must reject stale grants. A fencing token can increase with each new grant so the service rejects an older token. Chubby's sequencer illustrates checking sequence information at the receiver of a protected operation. [6](#ref-19-6)

`assignment_epoch` orders grants within one task. It provides no ordering for different tasks. Two tasks may both hold epoch eight and modify the same ticket. Use a sequence scoped to the shared resource with a check at its boundary, or use business concurrency control.

Fencing and business idempotency cover different properties. A current worker can legally send the same business request twice. A fence checks its authorization, while an idempotency key checks whether the logical operation already took effect. A stale worker may submit a previously unseen operation. Check both properties at the action boundary.

### 19.4.3 Four kinds of version

Schema version governs field parsing. Task revision identifies the accepted facts and scope. Assignment epoch identifies the execution grant. State version identifies the snapshot for a conditional write. Each advances for different reasons.

For revision 3 and assignment 8, a draft using the amount from revision 2 is invalid even with a current lease. The coordinator assesses whether the changed input revokes current work and directs the member to the current revision. A comment that the amount changed cannot ensure candidates are bound to the correct inputs.

A conditional update can read state version v and write only if v is still current. On failure, reread and decide again. The compare and the update must be atomic. The etcd transaction documentation illustrates this storage capability. [7](#ref-19-7)

Treat dependency on an exact state snapshot as a property of the operation. A renewal may advance state version without changing assignment or task revision. A submission can validate those fields against the current record and use its version internally to write. A management operation that depends on the snapshot can explicitly supply an expected version.

### 19.4.4 Authoritative state, notifications, and persistence

State writes and notifications can fail independently. A service might accept a candidate and crash before notifying the verifier, leaving work stalled. If it announces completion before the state write succeeds, the recipient can act on a false claim. The protocol needs a way to reconcile these operations.

One design records the deduplication receipt and pending event in the same transaction as the task change. Recovery can resume delivery, and the receiver handles duplicates by event and candidate ID. Periodically checking submitted work without completed verification can also trigger bounded recovery. These approaches require runtime persistence and recovery.

Large results often live outside the task record. A mutable file address may return a different draft by verification time. Bind the candidate to a digest and unambiguous object version and accept the reference only after the artifact is durable. If upload succeeds and task submission fails, the unreferenced object can be collected later.

Allow state notifications, subscriptions, and caches to lag. etcd documents different guarantees for key-value operations and watchers, including the lack of a fixed upper bound on watch delivery delay. Use notifications to expedite work and read authoritative state for claim and submission decisions. An unobserved change can already have taken effect. [8](#ref-19-8)

### 19.4.5 Messages, task state, and business effects

Messaging records delivery and processing. Task state identifies the current grant and candidate. Business state reports actual effects such as ticket creation or payment. Connect the identifiers and acceptance conditions across all three layers.

Suppose a member submits a draft and calls a ticket service. The service creates the ticket and its reply is lost. Reissuing the create call with a fresh message ID risks a second ticket. Give the underlying operation a stable business idempotency key, provide a result query or equivalent mechanism, and include the actual ticket state in acceptance. Where the service lacks those capabilities, restrict automatic retries or request manual reconciliation.

The end-to-end principle places some correctness checks at the endpoint with knowledge of the business operation. [9](#ref-19-9) Reliable delivery of a research candidate and an authorized external action with one effect are separate outcomes.

State the object and boundary of any exactly-once claim. A test can show one task closure or one effect for an idempotency key. Queue delivery semantics apply within the queue's guarantees. A cross-service workflow needs its own evidence.

### 19.4.6 Retention and prolonged network partitions

Deduplication history needs a retention policy. Removing it early can make an old message look new. Consider retry deadlines, maximum message lifetime, terminal-state retention, and history queries. With an unbounded delivery delay, a fixed cache duration alone cannot exclude all old messages.

Terminal states and authorization checks provide another boundary. After compressing detailed receipts, stale submissions must still leave completed, canceled, or expired work inactive. On deletion, retain necessary terminal markers or reject unknown old tasks. Specify whether IDs can be reused and how long history is retained.

A worker cut off from the authority may still compute but cannot verify that its lease is current. Stop submissions and external actions that require current authorization. Other components must also avoid creating independent authorities and issuing grants for the same tasks when the original authority is unavailable.

The FLP result identifies the termination limit of deterministic consensus in a particular asynchronous failure model. [10](#ref-19-10) State the communication, timing, and storage assumptions behind a recovery claim. After a finite outage, work can continue when those assumptions hold. A lasting partition can require a safe stop and escalation.

## 19.5 Protocol fault experiment

### 19.5.1 Question and comparison groups

`Exp-19-01` asks whether coordination prevents repeated effects and stale overwrites while recovering or exiting within limits under identical tasks, workers, and failures. Start with a fixed twenty-task, three-worker comparison and walk through specific faults event by event. Section 19.5.6 reports the two protocols running locally on SQLite.

The simplified baseline dispatches a task once, receives a result, and stores it chiefly by `task_id`. It can dispatch again after the wait limit and holds no durable application receipt, lease, assignment epoch, or deduplication result. Both groups keep identity checks, the same policies, and the same business acceptance standard so coordination is the changed factor.

The proposed protocol grants leases atomically through the authority, binds submissions to revision and epoch, supports queries and receipt replay, and verifies candidates before the accountable role closes. Count its acknowledgments, queries, renewals, and recovery work in the comparison.

The comparison changes several mechanisms together. To measure the contribution of an individual control, remove it separately with other conditions held fixed. The current study focuses on complete failure paths and acceptance conditions.

### 19.5.2 Fixed tasks and event schedule

Tasks T01–T20 each require an independent policy check and draft with predefined facts, policy versions, candidate criteria, and an accountable role. The initial assignments rotate among W1, W2, and W3. Workers have permission for read-only research and local drafts. Ticket submission, approval, and payment remain outside this experiment, isolating coordination from business side effects.

Use relative virtual ticks for the walkthrough. The initial grant takes effect at tick 0 and expires at 6. The normal candidate arrives at 3, is verified at 4, and closes at 5. The root deadline is 16. Each new grant takes a higher epoch and allows six ticks from its effective time. These are parameters of the walkthrough.

One implementation can separate starts of groups of three tasks by twenty ticks and resolve events with the same tick by fixed sequence. Normal tasks release workers before bounded takeover. Competing takeovers queue by a fixed rule. Both groups share tasks, worker capacity, wait limits, and fault scripts. Inject a fault only for messages the group actually sends.

<a id="tab-19-3"></a>

**Table 19.3** Twenty-task fault comparison design. Each row describes criteria to observe.

| Task | Fixed scenario | Checks for the proposed protocol | Observations for the simplified baseline |
| --- | --- | --- | --- |
| T01–T04 | Normal delivery with no added fault | Correlate authorization, candidate, and closure and require one authorized completion | Result delivery plus basic message and waiting cost |
| T05–T07 | Same submission repeats once, repeatedly, or after closure | Replay original receipt without a new effect or completion. Reject changed payload | Duplicate acceptance, repeated verification, or a changed terminal state |
| T08 | Old worker result arrives after the new worker finishes | Earlier epoch cannot overwrite the current result | Whether last arrival wins |
| T09 | Pass for a returned candidate arrives after its replacement | Verification is bound to a candidate, revision, and effective state | Whether an old pass applies to the new draft |
| T10 | Old worker's renewal arrives after reassignment | Old lease cannot be revived or extend the new grant | Ambiguous authorization or duplicate execution |
| T11 | Receipt for initial grant is lost | Same claim returns the grant or current expiry without a new lease | Whether a worker that never starts stalls the task, and what redispatch changes |
| T12 | Candidate accepted, submission receipt lost | Query or replay returns the earlier outcome without repeating the effect | Whether retransmission writes again or drives closure again |
| T13 | First candidate submission is lost before arrival | Bounded retry still checks expiry and hands off on expiration | Whether the task lacks a result after the worker reports finishing |
| T14–T16 | Submit before, exactly at, and after expiry | Respectively check valid, expired, and expired authorization, retaining race order | Whether work already relinquished is accepted |
| T17 | Member exits after claiming and before submitting | Bounded takeover or escalation after revocation, with accountability retained | Whether work stalls or repeats concurrently after timeout |
| T18 | Member exits after durable candidate acceptance | Preserve the candidate and continue verification through the old expiry | Whether accepted work is treated as unexecuted |
| T19 | Cancellation takes effect before the candidate arrives | Preserve cancellation and reject reactivation | Whether a late result creates a completion |
| T20 | Worker-authority partition lasts until the deadline, and the owner can still reach the authority | Stop automatic execution and escalate at the deadline | Indefinite waits, blind redispatch, or false success |

T11–T13 lose messages at different points. After a grant receipt is lost, the worker is uncertain about authorization. After a submission receipt is lost, it is uncertain about acceptance. When the submission itself is lost, the authority can still be waiting for a candidate. The recovery action depends on where the loss occurs.

For T14–T16, the authority accepts a submission at the effective point of the conditional update. A submission already past expiry at that point is rejected even if the timeout scanner still shows `leased`. Test time and state conditions separately.

T20 assumes the accountable role can still update the authority and record escalation. If the owner too loses access, it can report a local stop while waiting for recovery. Test that extended case separately from durable escalation.

### 19.5.3 Timeline for rejection of a stale result

In T08, W1 holds epoch seven and misses delivery while paused or delayed in sending. After expiry, W2 acquires epoch eight and completes the task. W1's result arrives afterward. Table 19.4 walks through the expected transitions in virtual ticks.

<a id="tab-19-4"></a>

**Table 19.4** Takeover and late submission, event by event. The root revision stays fixed and the coordinator remains accountable.

| Tick | Event at the authority | Check and decision | Resulting authoritative state |
| ---: | --- | --- | --- |
| 0 | Grant epoch 7 to W1, expiring at 6 | Persist holder, epoch, and lease | leased, W1, epoch 7 |
| 3 | W1 result has yet to arrive | No candidate to accept. Execution remains uncertain | leased, W1, epoch 7 |
| 6 | Process lease expiration | No accepted candidate, revoke the old grant | ready, no valid holder |
| 7 | W2 requests takeover | Atomically grant epoch 8, expiring at 13 | leased, W2, epoch 8 |
| 10 | W2 submits R8 | Identity, revision, epoch, lease, and deadline match, accept candidate | submitted, candidate R8 |
| 11 | Verifier passes R8 | Object and digest match, record verification | submitted, R8 verified |
| 12 | Accountable role requests closure | Conditional closure binds R8 and verification evidence | completed, final result R8 |
| 14 | W1 submits a new message ID with epoch 7 | Fresh message with an expired grant and a terminal task, reject the transition | completed, still R8 |

The fresh ID from W1 can pass deduplication. Only the current-state, epoch, and lease checks protect R8. If W2 repeats its accepted submission, return the historical receipt even after completion.

The timeline shows 12 ticks from initial grant to closure and 6 ticks from expiry to closure. The two intervals use different starting points and describe this case. A mean over twenty tasks needs a separate calculation.

### 19.5.4 Lost acknowledgments after successful effects

In T12, W2 submits candidate M at tick 3. The authority atomically accepts it and stores the receipt, but the reply is lost. The verifier processes M at tick 4. On local timeout, W2 repeats the original payload with the same message ID. After authentication and schema checks, the receiver finds the settled request and returns its receipt and current state. Candidate acceptance and closure remain single effects.

If the task has reached `completed`, retain the record that the submission was accepted earlier. If the same ID comes with a different candidate, return a payload conflict.

A lost grant receipt follows the same rule. When the initial lease ends at 6 and the worker queries at 5, a historical receipt confirms one tick remains. A query at 7 can still retrieve the original grant and must also report its expiration. The worker has no current authority to start.

An absent acknowledgment leaves the sender unsure and may call for a query. A clear rejection is a settled decision that may require revised input, a new grant, or escalation. Blindly restarting after any timeout can duplicate work and effects.

### 19.5.5 Metrics, denominators, and independent acceptance

Measure safety, recovery, and overhead separately. Safety includes repeated effects, stale grants accepted, unauthorized closure, and reactivation after cancellation. Recovery includes completion, cancellation, or escalation by deadline and reasons for unresolved tasks. Overhead includes sends, receipts, queries, renewals, retries, and recovery work. A valid recovery must preserve safety and make bounded progress.

Count delivery attempts and applied effects independently. The same message can arrive three times and produce one accepted candidate. Two different messages that each repeat the same closure violate idempotency. For each transition, use revision, assignment, and candidate records to distinguish retries from legitimate review and replacement.

A task temporarily missing from a queue may remain live in authoritative state with a valid holder and lease. At deadline, count a missing deliverable, cancellation, or escalation with no identifiable actor to continue as unresolved. Report completed, canceled, escalated, and pending separately. Escalations do not count as business success.

Table 19.5 separates task outcomes, communication overhead, and recovery.

<a id="tab-19-5"></a>

**Table 19.5** Reporting metrics for comparing protocols. Use actual observations when running the implementation.

| Metric | Calculation or observation | Required context |
| --- | --- | --- |
| Qualified completions | Tasks matching predetermined answers, evidence, and single-closure rules, denominator 20 | Keep all tasks in the denominator and list cancellations and escalations separately |
| Repeated effective operations | Count effective transitions after the first for the same logical operation | Separate duplicates in delivery from duplicate effects and legitimate revision, return, or takeover |
| Stale or conflicting acceptance | Accepted outcomes with a mismatched grant, revision, or candidate | Also retain rejection counts and causes |
| Unresolved tasks | Tasks without a valid outcome or explicit exit by the deadline | List owner, last state, and boundary that failed |
| Recovery interval | Tick difference from the predefined failure point to the recovered terminal state | Use comparable starting points and list unrecovered tasks separately |
| Messages and overhead | All sends by category, including lost messages, receipts, queries, and renewals | Count broadcast per actual recipient and state whether internal replication is included |

Independently verify the authoritative sequence against the known tasks and fault scenarios. Each normal completion needs a current candidate, valid verification, and one authorized closure. Each rejected message should have a reason. Each takeover should show when the old grant stopped and the new one took effect. Check each task to expose failures hidden by totals.

Deterministic replay checks that state and reasons stay stable for the same setup. For random network delays or real model outputs, specify repetitions, fault distributions, and uncertainty. Three runs of a fixed script alone give no statistical significance.

### 19.5.6 Running the local persistent queue

The local comparison replays fixed T01–T20 events against an actual SQLite authoritative task board. It provides deterministic protocol evidence from a local run. Virtual ticks are used to explain order and do not represent measured network performance.

Logical workers W1, W2, and W3 rotate. Task starts are 20 ticks apart, leases last 6 ticks, and deadlines are 16 ticks after task start. The actual run uses serial task slots to avoid capacity contention. The optional three-at-a-time schedule was outside this run. It persists claims and epochs, candidates, receipts, budget, and state events. Throughput and multihost concurrency remain unmeasured.

Both groups share inputs and intended faults. Each uses its own acknowledgment and retransmission rules. They create no external tickets and use the same expected drafts and independent checks. The simpler configuration performs no undefined queries. The comparison changes leases, receipts, and epochs together.

<a id="tab-19-6"></a>

**Table 19.6** Actual local results for twenty tasks. The denominator is 20. Cancellations and escalations are outside business completions.

| Item | Persistent coordination protocol | Simplified application |
| --- | ---: | ---: |
| Qualified completions | 18/20 | 8/20 |
| Cancellation / partition escalation | 1/1, both with clear terminal states and owners | Late result can take effect after cancellation. Partitioned task stays unresolved |
| Unresolved tasks | 0 | 4 |
| Budget | Authoritative RPC requests 83/240 | Per-task sends are reported separately from the protocol budget |

The protocol group attempted 84 requests and 83 receipts. The authority received 83 requests and charged them against the RPC budget. The lost request still counts as a send attempt. All 20/20 per-task acceptance checks passed. These include rejection exactly at expiry, rejection of stale renewal and overwrite, prevention of closure based on old verification, no repeated effect on replay, and continued verification after an executor exits with a durable candidate. The baseline's 8 completions characterize the application and fault script used here.

The records contain each task input, message schema, fault location, and state transition. Check state, failure reason, send and receipt attempts, recovery start, and unresolved outcomes for each task. Duplicate sends and duplicate business effects are distinct. Local SQLite state supplies neither real network identity checks nor multimaster replication.

See the [local study entry point in Chapter 36](../part9/ch36_reference_implementation.md#local-study-entry) for commands and reports. Tables 19.3–19.6 document the tasks, faults, and metrics.

### 19.5.7 Submitting again after takeover

Suppose A loses the acknowledgment after submitting. Its candidate is later returned and B takes a new epoch. When A resends, the service checks identity and read authorization and looks up the request in the sender namespace. If the ID and payload digest match, it can return a receipt for the old epoch. B retains the current grant.

If A reuses the ID with different content, reject the conflict so the historical acceptance is not attached to the new content. If A chooses a fresh ID, process it as a new submission and reject the stale epoch and holder. None of these paths should trigger a ticket write. Check any actual write separately by operation ID with the ticket service.

If A disappears awaiting a ticket-creation reply, B can reject decisions from A's old epoch after taking over. The ticket may already exist. B needs the original operation ID to query business state. If the result is temporarily unavailable, record both that B has current authority and that the original result remains unknown. The task assignment establishes the first fact and only business evidence can resolve the second. See [Chapter 13](../part3/ch13_action_traces_recovery.md).

## Chapter summary

The authoritative record establishes current execution authority. Durable acceptance of a candidate precedes verification, and redelivery can recover a historical receipt. Cancellation, escalation, and completion have distinct terminal states. Confirm actual ticket creation with the business service.

## References

These sources document communication, authorization, and consistency mechanisms and their limits. The protocol, task schedule, and timelines were developed for this chapter. Online sources were verified on 2026-11-06.

<a id="fn:r01"></a>
<a id="ref-19-1"></a>

[1] Lamport, L. Time, clocks, and the ordering of events in a distributed system. *Communications of the ACM* **21**(7), 558–565 (1978). [doi:10.1145/359545.359563](https://doi.org/10.1145/359545.359563) · [Author's copy](https://lamport.azurewebsites.net/pubs/time-clocks.pdf)

<a id="fn:r04"></a>
<a id="ref-19-2"></a>

[2] RabbitMQ. *Consumer Acknowledgements and Publisher Confirms* and *Reliability Guide*. Official documentation, version 4.4 at access. The pages can change. The example leaves the choice of broker open. [Acknowledgments](https://www.rabbitmq.com/docs/confirms) · [Reliability](https://www.rabbitmq.com/docs/reliability)

<a id="fn:r02"></a>
<a id="ref-19-3"></a>

[3] Nii, H. P. PART ONE: The Blackboard Model of Problem Solving and the Evolution of Blackboard Architectures. *AI Magazine* **7**(2), 38–53 (1986). [doi:10.1609/aimag.v7i2.537](https://doi.org/10.1609/aimag.v7i2.537) · [Publisher full text](https://onlinelibrary.wiley.com/doi/10.1609/aimag.v7i2.537)

<a id="fn:r03"></a>
<a id="ref-19-4"></a>

[4] Cloud Native Computing Foundation. *CloudEvents Specification*, version 1.0.2. The chapter uses the distinction between event source and identifier. [Versioned specification](https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/spec.md)

<a id="fn:r05"></a>
<a id="ref-19-5"></a>

[5] Gray, C. G. & Cheriton, D. R. Leases: an efficient fault-tolerant mechanism for distributed file cache consistency. *Proceedings of the Twelfth ACM Symposium on Operating Systems Principles*, 202–210 (1989). [doi:10.1145/74850.74870](https://doi.org/10.1145/74850.74870) · [University-hosted paper](https://www.cs.cmu.edu/afs/cs.cmu.edu/academic/class/15712-s12/www/papers/gray89.pdf)

<a id="fn:r06"></a>
<a id="ref-19-6"></a>

[6] Burrows, M. The Chubby lock service for loosely-coupled distributed systems. *7th USENIX Symposium on Operating Systems Design and Implementation*, 335–350 (2006), especially §2.4. [Proceedings full text](https://www.usenix.org/legacy/event/osdi06/tech/full_papers/burrows/burrows_html/)

<a id="fn:r07"></a>
<a id="ref-19-7"></a>

[7] etcd. *etcd API*, v3.6 documentation, “Transaction”. Illustrates conditional comparison and atomic updates. The local run uses SQLite. [Official versioned documentation](https://etcd.io/docs/v3.6/learning/api/#transaction)

<a id="fn:r10"></a>
<a id="ref-19-8"></a>

[8] etcd. *etcd API guarantees*, v3.6 documentation. The KV, Watch, and Lease guarantees each apply at their respective boundaries. [Official versioned documentation](https://etcd.io/docs/v3.6/learning/api_guarantees/)

<a id="fn:r08"></a>
<a id="ref-19-9"></a>

[9] Saltzer, J. H., Reed, D. P. & Clark, D. D. End-to-end arguments in system design. *ACM Transactions on Computer Systems* **2**(4), 277–288 (1984). [doi:10.1145/357401.357402](https://doi.org/10.1145/357401.357402) · [University-hosted paper](https://www.cs.cmu.edu/afs/cs.cmu.edu/academic/class/15712-s12/www/papers/saltzer84.pdf)

<a id="fn:r09"></a>
<a id="ref-19-10"></a>

[10] Fischer, M. J., Lynch, N. A. & Paterson, M. S. Impossibility of distributed consensus with one faulty process. *Journal of the ACM* **32**(2), 374–382 (1985). [doi:10.1145/3149.214121](https://doi.org/10.1145/3149.214121) · [Institutional copy](https://groups.csail.mit.edu/tds/papers/Lynch/jacm85.pdf)
