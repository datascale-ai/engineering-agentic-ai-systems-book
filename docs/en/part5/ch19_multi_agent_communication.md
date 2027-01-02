# Chapter 19: Multi-Agent Communication and Coordination

## Abstract

A coordination protocol must maintain a unique valid assignment despite late, duplicated or lost messages. This chapter distinguishes topology, causal order and state commitment, compares message passing, task boards and blackboards, and examines safety and progress through claims, renewals and takeover.

## Keywords

Communication protocol · Lease · Acknowledgment · Assignment epoch · Idempotency · Failure recovery

## 19.1 Message passing and coordination semantics

### 19.1.1 Information flow and decision rights

A communication network determines who can send information to whom, whereas a coordination protocol specifies what information suffices to change shared state. In a star network of $n$ members including the coordinator, sending one request to and receiving one reply from each of the $n-1$ peers requires $2(n-1)$ unicasts per round trip, though the hub can quickly become a queueing point.

Direct exchange in a fully connected network entails $n(n-1)$ sends if each of $n$ members unicasts once to every other member per round; for $n=10$, a fully connected round requires 90 unicasts compared with 18 in a star topology. A shared task board turns point-to-point message exchange into reads and writes against a common record, shifting complexity from connection count to concurrency control, state refresh, and conflict resolution.

Choosing a communication mechanism depends on what members need to know and who holds final decision authority. Independent subtasks that need no intermediate coordination can report to a join point only upon completion, which fits star message passing. Tasks that jointly modify one business object or involve competing claims need a consistent view of the underlying facts and atomic commitment, which fits a shared task board as the authoritative state boundary. A blackboard lets workers discover next steps from shared intermediate results when processing order is hard to predict in advance, provided it is paired with scheduling rules specifying when knowledge sources are activated and how stale results are invalidated.

During architecture reviews, message reachability must be evaluated separately from authority to mutate state. Even when a fully connected topology lets every member hear the entire conversation, it grants no member unilateral authority to close a task or overwrite another member's conclusion; only a request validated by the coordination protocol and committed to authoritative state constitutes a valid change to shared work.

### 19.1.2 Causal order and unique commitment

Local execution order, the relation between a send and its corresponding receipt, and their transitive closure define a causal partial order [1](#ref-19-1). Two independent reports may be unordered. Arrival order is adequate for display but cannot establish whose authority is newer. The assignment service must order changes in ownership of a given task.

Let $e$ be the current valid assignment epoch and $e'$ the epoch carried by a submitter. If the service checks $e'=e$, worker identity, task revision, and submission eligibility in a single atomic operation and moves the state from pending to completed, it excludes a second terminal transition on that revision.

Splitting the epoch check and result write into two non-atomic steps creates a classic time-of-check-to-time-of-use (TOCTOU) race. Suppose member A reads the current epoch $e=7$ at tick 5, sees that it matches its own $e'=7$, and then pauses because of garbage collection or a network stall. At tick 6 A's lease expires; at tick 7 member B lawfully obtains epoch $e=8$ and completes the task at tick 10. When A resumes at tick 11 and issues an unconditional write based on its tick-5 read, it directly overwrites B's verified result. Even though the read was accurate at the moment it occurred, lacking an atomic conditional update violates unique-commitment safety.

Preventing duplicate commitment is a safety property. Progress after a worker fails depends on regaining access to the authoritative service, obtaining a new epoch, and retrieving the required inputs. During a prolonged partition, refusing unconfirmed submissions preserves safety while requiring separate recovery or human intervention.

Even when neither operation causally precedes the other, executing both offline is safe only if the merge rule preserves the required business constraints. Suppose member A adds an independently identified source and member B adds another. If shared state is a set of sources and merge is set union, reordering, duplicate delivery, and batched merging leave the final set unchanged. These properties rely on commutativity, idempotence, and associativity respectively, so replicas converge given eventual delivery.

If the same identifier can also be withdrawn, a grow-only union breaks business semantics. Suppose replica 1 withdraws an obsolete policy source S4 after receiving a policy revision bulletin, while disconnected replica 2 still holds S4 in its local set. When connectivity returns, taking a direct set union causes replica 2 to resurrect the withdrawn entry S4 into the global evidence set. Revocable evidence therefore requires tombstones or observed-remove semantics to record withdrawals and version relations explicitly, whereas exclusive claims still require single-authority epoch fencing.

Exclusive claims behave differently. Starting from an unclaimed task, two replicas may each approve a different claimant. A deterministic tie-break after reconnection can reconcile the records even though the losing claimant has already sent a reply. Eventual agreement and exclusive authority throughout execution are separately testable properties.

A protocol can therefore permit offline evidence collection while reserving delivery for a boundary that verifies the current epoch. Disconnection then affects delivery time. Replicating authority to deliver offline can change the number of commitments made to the outside world.

### 19.1.3 Two members both report completion

Return to the enterprise policy-research and ticketing assistant. The coordinator asks worker A to check the policies for a claim and prepare a draft. A starts reading the policies, but its claim acknowledgment is lost. The coordinator assumes work has not started and assigns the same task to B. B returns a result quickly, and the verifier accepts it. A then submits a draft that still cites older intermediate material. The system overwrites the task record with the last message to arrive, and the user receives A's version. This fictional case illustrates a protocol failure.

Both workers may have carried out the task they saw carefully, and the coordinator was trying to prevent a stall. The failure came from ambiguous state. Who held the assignment? Was the original grant still valid? When did the new worker take over? Could a late message replace a verified result? A group chat alone fails to establish a unique answer.

In [Chapter 18](ch18_multi_agent_roles.md), the team assigned accountability for the root task and bounded its delegation budget. Those rules identify who drives the task to closure. Concurrent changes to the same record need further rules for which messages request a transition, which checks the recipient performs, how requests are rejected, and how to query and resume after message loss.

A prompt asking workers to avoid duplicates gives them no way to discover a reassignment. Silence also leaves the coordinator unable to tell whether a worker missed the task, is still running, or has finished but failed to report. Make the relationship between authorization and result checkable. Treat timeouts as uncertain outcomes.

### 19.1.4 Arrival order and effective order

Track at least two timelines. The message timeline records sends, delivery, redelivery, and acknowledgment. The task timeline records grants, revocation, takeover, candidate acceptance, and closure. Messages can arrive out of order or repeat. Task transitions still require their stated preconditions.

If A holds assignment epoch seven and B holds epoch eight, A's late submission cannot replace the accepted result from epoch eight. Current authorization and task state determine which result takes effect. The older result may still be useful for an audit or additional research.

Wall-clock timestamps from different machines do not establish the causal order of distributed events. If member A's host clock runs 3 seconds ahead of the authoritative service while member B's host clock lags by 2 seconds, a late submission from A under an older epoch can carry a later local timestamp than B's current result; adjudicating by sender wall clocks would mistake the obsolete epoch for the newer conclusion.

Lamport's work on event ordering and logical clocks provides a basis for analyzing causal precedence. [1](#ref-19-1) Accordingly, this chapter interprets messages through request correlation, task versions, and authoritative state without requiring synchronized cross-host clocks for every task. For any single task, the monotonically increasing `assignment_epoch` and `state_version` maintained by the authority already provide a verifiable total order over all ownership changes and state advances, avoiding host clock-drift hazards; log timestamps assist diagnosis but cannot replace protocol authorization checks.

### 19.1.5 Safety and recovery conditions

The protocol requires three safety properties. A task can have at most one execution grant the system recognizes as valid at a time. Submissions from stale assignments, canceled tasks, or mismatched revisions cannot change the current result. Redelivery cannot apply a closure operation twice. These guarantees require the receiver to run the checks and update durable authoritative state atomically, and do not imply that arbitrary external services enforce the same checks automatically.

When evaluating a coordination protocol, unique ownership must be measured separately from final task completion. Unique ownership is a safety invariant ensuring that at most one executor holds a valid grant at any moment and that no expired or canceled assignment can alter the authoritative outcome. Final task completion is a business delivery outcome that depends on external progress conditions such as recovered connectivity, available executors, solvable inputs, and remaining budget.

Separating the two keeps protocol termination distinct from business delivery. A task that rejects a late candidate after cancellation and settles in `cancelled`, or moves to `escalated` under persistent partition at the deadline, contributes zero business completions yet satisfies unique ownership and protocol terminal-state closure. Conversely, a simplified system lacking epoch and cancellation checks that marks a late draft as completed produces a disqualified outcome that violates safety.

The protocol also requires conditional recovery: when communication recovers, the state service is available, and a qualified executor and enough budget remain, a stalled task can be resumed or moved into a clear terminal state. If these preconditions fail, the system can stop automated processing and escalate rather than promising that every task will succeed.

Safety rules constrain errors while recovery rules specify when progress can continue, so the two must be designed and verified separately. [Chapter 20](ch20_collective_reasoning.md) takes up disagreements over evidence and opinions. This chapter first attaches deliberations and decisions to the right task and grant context.

## 19.2 Communication and state models

### 19.2.1 Message passing with explicit recipients and obligations

Message passing sends requests, evidence, or status updates to a specific recipient or a controlled topic. It works well with clear handoffs, isolated context, and asynchronous waits. A policy researcher can send evidence to a verifier, and a coordinator can notify the current worker to stop.

Track successful sends, receives, processing, and durable results separately. A sender can crash after sending, the recipient can exit partway through, and a response can be lost. A message therefore needs an identity, a correlation, and explicit conditions for acceptance. A record stating that a request was sent to B leaves current ownership unresolved.

Both direct and brokered messaging need application-level state. A broker can route, buffer, and redeliver messages, but business acceptance belongs to the application. RabbitMQ separates publisher confirms from consumer acknowledgments, showing why each acknowledgment needs a named party and a specific responsibility. [2](#ref-19-2) Application task completion requires its own definition.

A single policy-research handoff separates four distinct acknowledgment boundaries. The broker publisher confirm shows only that the broker accepted publication under its confirmation rules rather than guaranteeing delivery to a specific downstream queue. The consumer delivery acknowledgment tells the broker to retire that delivery and is not returned to the original publisher. The durable `submitted` receipt from the task authority confirms that the candidate entered the state machine, while only the `completed` notice issued after independent verification and closure marks the research task finished.

If a receiving consumer acknowledges delivery to the broker before persisting `submitted` in the task board and then crashes, while the sender deletes its only local draft after receiving a transport-level acceptance signal, that candidate is lost from the entire pipeline.

Scope a grant request to one bounded item or an explicit batch. Free text that asks for twenty tasks and receives a single “received” does not identify which work was authorized or remains pending. A batch interface can return a queryable outcome for each logical task.

### 19.2.2 A shared task board with safe updates

A shared task board lets members read work records and request updates. Store pending tasks, current executors, candidate results, and acceptance status. Workers can use the board to find out who is checking an approval rule and which draft is being verified.

A shared store still needs concurrency controls. Workers A and B may simultaneously read `ready` with `state_version=1` and each submit a conditional update `WHERE state='ready' AND state_version=1`. Under atomic compare-and-update semantics, only the first commit affects one row and obtains the new epoch, while the second affects zero rows and receives an explicit conflict response requiring a fresh authoritative read rather than execution. Falling back to an unconditional overwrite lets both believe their claim succeeded; only a committed atomic update confers execution authority.

A board notification can lag behind the record. Someone may have already claimed a task by the time another worker sees the notification that it is available. Treat the notification as a reason to query again or submit a conditional request. A stale cached display can be acceptable for users, while authorization checks must follow the agreed consistency semantics.

The **authoritative task state** is the record on which the protocol bases acceptance. A logical service can manage it with a replicated store behind it. [Chapter 22](../part6/ch22_orchestration_runtime.md) and [Chapter 23](../part6/ch23_sessions_events_state.md) discuss replication, leader selection, and persistence.

### 19.2.3 Incremental contributions on a blackboard

A blackboard organizes intermediate problems and partial solutions in a shared space. Knowledge sources contribute according to the current problem state. A task board primarily tracks ownership and workflow, while the blackboard also tracks emerging candidate explanations and which changes trigger further work. Nii distinguishes knowledge sources, the shared problem state, and control. A concrete implementation must supply each component. [3](#ref-19-3)

A policy blackboard can layer application facts, relevant clauses, applicability judgments, and open conflicts. Adding that approval is still pending can trigger a check of approval criteria. A policy-version change can return an earlier candidate to verification. Workers contribute incrementally to the same problem state.

This flexibility also increases control requirements. Clear rules must define who may post facts, who may edit verified clauses, which changes trigger recomputation, and how repeated triggers are suppressed.

For example, if knowledge source A marks a clause as needing further evidence and activates knowledge source B, and B reads a stale cache, flips the clause back to satisfied, and retriggers A, the blackboard can oscillate between the two views until the budget is exhausted unless version-checked conditional writes and bounded retriggering are enforced. Letting every contributor overwrite the conclusion turns the blackboard into a convergence point for inconsistent views; a shared problem space does not replace authorization, versions, and budget control.

The three mechanisms can coexist. Send notifications through messages, record claims and closure on a task board, and organize evidence and interpretations on a blackboard. Set an authoritative location for each kind of information. The task record owns assignments, the versioned repository owns original evidence, and the discussion space holds intermediate opinions. Members can exchange information flexibly without treating local views as authoritative.

### 19.2.4 Discussion content and control messages

Members use natural language to explain policies, ask questions, and compare reasons. A suggestion to close a task can inform a decision. A `close_task` request must identify the actor, task, and preconditions. Keep those different forms separate so quoted documents, model replies, and chat text cannot acquire control authority.

Use explicit control types for claims, lease grants, renewal, candidate submission, cancellation, and status queries. The recipient runs fixed checks for the type. Content from a task remains untrusted data even when it asks for immediate approval.

This separation determines whether untrusted data can cross into the control plane during instruction injection. Suppose an external expense attachment embeds a control-like fragment such as `{"type": "close_task", "sender": "coordinator"}` and a research summary quotes it verbatim. Because the control endpoint refuses to parse in-band directives from free text, enforces an allowlist schema over message types, and verifies sender identity from the authenticated transport connection, that quoted fragment remains inert data and cannot trigger any state transition.

Bind discussion to the right context. An explanation for T07 belongs outside T08's verification record. A comment on an older policy version requires review before it supports a newer one. Store large materials as versioned objects or objects identified by content digests, and send references with short explanations. The recipient still checks access and confirms that a referenced object is an appropriate source.

When converting model suggestions into control requests, controlled application logic supplies missing fields, checks schema and permissions, and calls the protocol endpoint. Identity comes from an authenticated connection, a credential, or an equivalent security context. A claim such as `sender: coordinator` in the message must match that identity.

### 19.2.5 Identifiers and their distinct scopes

`task_id` identifies the persistent logical task across redelivery and worker changes. `message_id` identifies one control request or event and stays the same when the same semantic payload is sent again. `assignment_epoch` distinguishes successive execution grants for the same task. The distinction lets the protocol recognize a retry or a valid takeover.

**Task revision** changes when facts, scope, or acceptance criteria change. **State version** changes on accepted updates such as a claim, lease renewal, or candidate acceptance, and supports conditional writes. A current assignee could prepare an answer using the old amount. Check its task revision as well as its epoch. A renewal can change the state version while retaining the same policy facts.

An interaction across all three identifiers shows why task revision, assignment epoch, and state version stay orthogonal. Suppose member B holds the active grant `assignment_epoch=8` and a valid lease renewal has just advanced `state_version` from 12 to 13, after which the user edits the reimbursement amount during drafting, raising `task_revision` from 2 to 3 and advancing `state_version` to 14. When B submits a draft built against revision 2, its epoch still matches and state-version progression is expected; only the `task_revision` check catches that the candidate rests on outdated business premises.

Event identifiers need namespaces. CloudEvents 1.0.2 identifies an event by its source and ID and permits retransmission with the same ID. [4](#ref-19-4) This protocol deduplicates by authenticated source and `message_id`. Applying the CloudEvents specification and coordinating tasks are separate implementation concerns.

Table 19.1 distinguishes retransmission identity from current authorization.

<a id="tab-19-1"></a>

**Table 19.1** Control-message fields and idempotency boundaries. The table describes the conceptual protocol. The implementation fields are mapped below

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

Valid JSON structure alone is insufficient to accept a candidate. Here `payload_digest` protects candidate artifact integrity, while deduplication compares a canonical `request_digest` covering revision, epoch, evidence references, and payload fields. The authoritative receiver runs six admission checks in fixed order: verifying that `schema_version` and `type` are supported and satisfy the submission schema, confirming that authenticated transport identity and declared `sender` both match `worker-b`, and looking up `message_id` inside `worker-b`'s deduplication namespace to return the stored receipt when `request_digest` matches or reject with a payload-conflict error on mismatch.

After those initial checks pass, the receiver confirms that T07 is in `leased`, held by `worker-b`, bound to `lease_id` `lease-T07-8`, still at `task_revision` 3 and `assignment_epoch` 8, and that authoritative time precedes both lease expiry and task deadline. Before the write transaction begins, it also pre-verifies that the external candidate object referenced by `payload_ref` is durably persisted and matches `payload_digest`.

The final transaction enforces uniqueness of `(sender, message_id)`. A concurrent retry with the same `request_digest` receives the stored receipt. A different digest causes rejection. For a new request, the transaction rechecks state, `lease_id`, revision, epoch and time bounds against the authority’s clock. It saves the validated candidate and receipt and moves the task to `submitted` atomically. Passing all six checks admits a candidate; its policy judgment still requires independent verification, and the accountable role must still close the root task.

If any step fails, the receiver returns the corresponding stable error code without altering the active candidate: an identity mismatch yields permission denied, a task revision now at 4 yields revision mismatch, and a digest mismatch yields artifact corruption. Keep schema-constrained control fields separate from free text. The text can explain “pending approval,” yet appending `completed=true` to the body cannot bypass the state-update endpoint. Clear message formats make checking possible, while full state-transition rules decide what may happen next.

## 19.3 Task assignment and coordination protocol

### 19.3.1 Claiming pending work

The protocol uses six primary states divided into three active states and three valid terminal states. Among active states, `ready` is assignable, `leased` marks a recorded lease whose active validity depends jointly on state and authoritative time bounds, and `submitted` holds a durable candidate awaiting verification and closure. Among terminal states, `completed` records normal closure after independent verification, `cancelled` records an authorized stop, and `escalated` freezes automated dispatch upon deadline, budget exhaustion, or persistent partition. All three terminal states are absorbing and refuse return to any active state. Track protocol terminal state separately from application business status so research can complete while accurately reporting pending approval.

A member requests a claim. The authority checks that the task is claimable, the member is qualified and authorized, the deadline is in the future, and the root budget covers work and recovery. On success it atomically records the holder, a higher assignment epoch, a unique lease identifier, expiration, and a budget reservation, then advances the state version.

If A and B request a claim simultaneously, only one conditional write can succeed. Return an explicit rejection or a result that requires another query to the other worker. A stale observation of availability carries no authorization. The committed grant supplies it.

The assignment epoch increases with each new grant, need not be consecutive, and stays unchanged on retry of the same request. Revocation or expiry invalidates the grant and can return the task to `ready`. The next successful claim obtains a higher epoch. Even before then, the protocol rejects late submissions by checking state, holder, and expiry.

The lease clock starts when the grant is persisted rather than waiting indefinitely for client notification. The worker starts only after receiving a valid grant receipt or confirming through an authoritative query that it currently holds the task. A lost receipt can leave the task occupied temporarily with no work underway, an availability cost addressed through queries, redelivery, and expiry rather than issuing concurrent grants to multiple workers.

A lost-grant-receipt scenario quantifies this trade-off directly in virtual ticks. The authority persists a grant at tick 0 with expiry at tick 6, and the grant receipt is lost in transit. If the claimant queries status or retries the same claim at tick 2, the authority returns the existing lease without incrementing the epoch, leaving 4 ticks before expiry at tick 6 so that 3 ticks of normal research still submit by tick 5.

Even if the worker stays silent, the worst case is waiting through the 6-tick lease-hold bound before automatic revocation opens the task for takeover and execution. Trading a few ticks of availability delay for no overlapping valid grants is an explicit safety-first choice.

### 19.3.2 What an acknowledgment confirms

A transport acknowledgment can confirm a broker received a message. A grant receipt confirms a durable assignment. A submission receipt conveys whether the candidate was accepted or rejected. A completion notice follows verification and closure. Each ends a different wait. Stop the corresponding retries only after obtaining an acknowledgment correlated to that request.

A broker receipt does not permit a submitter to delete its only copy of a candidate because the application may still need it. An accepted candidate receipt allows stopping submission retries. The user still awaits verification and final delivery. The verifier may find a clause inapplicable or the owner may require further research after inputs change.

Return the request identity, outcome, and a queryable state summary. Use stable rejection reasons such as expired lease, revision mismatch, or conflicting candidate content. An HTTP success or a generic “handled” does not tell the caller whether the result took effect. Keep that application meaning consistent across transports.

Figure 19.1 shows the normal sequence from claim to closure. Candidate acceptance precedes independent verification, and completion follows closure by the accountable role. Record the worker's grant separately from the root task's accountability.

![Sequence for claim, execution, candidate submission, verification, and closure](../../images/ch19/fig-19-01-task-sequence.svg)

<a id="fig-19-1"></a>

**Fig. 19.1** Three stages of coordination. The authority persists the lease and then accepts the candidate durably. Final closure waits for independent verification. If an acknowledgment is lost, query the original request so its effect is applied only once

When a durable receipt already exists for the request, the authority compares canonical `request_digest` values, returning the recorded outcome on a match and reporting a payload conflict on mismatch. For an unseen request the transition depends on the operation. A claim requires a `ready` task, a valid deadline and sufficient root budget. It records the holder, increments the epoch and moves the task to `leased`. A renewal by the current holder with a matching epoch and an unexpired lease extends the expiry without leaving `leased`. Submission requires a valid lease, matching revision and epoch, and a check against authoritative time. Saving the candidate and receipt and entering `submitted` form one atomic change.

Transitions into the three valid terminal states likewise require explicit preconditions. Closure requires the task to be in `submitted`, passing verification bound to the current candidate, an authorized accountable actor, and authoritative time earlier than the root deadline (if closure and deadline coincide, the tie-break rule rejects closure and routes to escalation), transitioning to `completed`. Cancellation requires cancellation authority and a nonterminal task, transitioning to `cancelled` and rejecting all new state-advancing requests while still returning the historical decision alongside current `cancelled` state for exact replays of already-processed requests.

Escalation requires verifiable grounds such as an elapsed deadline, exhausted root budget, exceeded reassignment limit, or persistent partition, together with an authorized actor. Transitioning to `escalated` freezes automated dispatch for the round while durably recording the accountable owner, last active state, and unresolved cause.

### 19.3.3 Leases, time sources, and bounded renewal

A **lease** is an authorization with an expiration. When a worker fails to return, expiry lets the system recover without waiting indefinitely for release. Gray and Cheriton studied leases and their timing assumptions for distributed cache consistency. Task scheduling borrows the mechanism of time-limited authorization. [5](#ref-19-5)

When deciding whether to accept a candidate for the first time, the authority checks the grant and its own clock at the instant the conditional update takes effect. The grant must still be valid, and the authoritative clock time $t_{\mathrm{auth}}$ must be earlier than both the lease expiration time $t_{\mathrm{lease}}$ and the task deadline $t_{\mathrm{deadline}}$, satisfying $t_{\mathrm{auth}} < \min(t_{\mathrm{lease}}, t_{\mathrm{deadline}})$. Reaching either limit rules out a new submission. The worker's reported finish time cannot settle this check because messages can stall and client clocks can be unreliable, so executors should leave margin for transmission and processing.

A local worker clock schedules reminders and early renewal attempts without unilaterally extending the authoritative lease. The current holder requests renewal using the existing epoch and lease identity, and the authority accepts it only while the old lease remains valid and within the root deadline, remaining budget, and maximum duration. A late request cannot revive an expired grant.

Lease duration carries a quantifiable two-sided trade-off. When normal research takes 3 ticks against a 16-tick root deadline, setting a short 2-tick lease forces every healthy worker into frequent renewals and turns minor network jitter into false expirations and takeover churn.

Conversely, setting an overly long 14-tick lease means that if a worker crashes at tick 1, the authority waits until tick 14 to revoke the grant, leaving only 2 ticks before the deadline, which is too little time for a replacement worker to research and verify. Engineering practice places single-lease duration slightly above normal execution plus round-trip time while preserving enough deadline slack for at least one takeover and verification cycle.

Consider a stale-lease scenario caused by a process pause. Member A holds epoch-7 lease expiring at tick 6, but stalls for 5 ticks starting at tick 4. At tick 6 the authority revokes the expired lease, and at tick 7 it grants epoch 8 to member B. When A wakes at tick 9 believing its lease is still active, it sends a renewal followed by a submission; because the authority checks current holder, epoch, and authoritative time together, both requests are rejected immediately, preventing expired grants from writing after takeover.

A heartbeat shows recent connectivity. Progress and entitlement to renewal need independent checks. If heartbeats trigger renewal, verify task, holder, progress, and limits so an unproductive worker cannot occupy the task indefinitely.

A single-process simulation can use one virtual clock. A monotonic timestamp from a process may be incomparable after a service restart or node failover. The runtime needs persistent expiration semantics, cross-node clock assumptions, or conservative recovery. If expiry is uncertain, defer granting write authority to a new worker until the old grant can be ruled out.

An expired worker may still be running or sending requests. The receiver must enforce authorization after expiry. An external resource must also recognize stale grants, as discussed in Section 19.4.

### 19.3.4 Candidate submission and independent acceptance

Protocol checks precede business checks. First validate identity, permissions, schema, deduplication and payload consistency, task revision, assignment, lease, and state. Then check whether the clauses support the judgment and the draft meets requirements. A correctly formatted and authorized submission may still contain an incorrect answer.

For a new submission, the authority conditionally updates a task that is still `leased`, recording candidate ID, content digest, evidence references, and receipt in one update and moving to `submitted`. If cancellation, expiration, or reassignment took effect first, reject the submission. If submission won the race, follow the `submitted` rules. The authoritative update order decides which operation succeeded.

Include time in the atomic decision. A valid lease observed before the deadline can expire before a write. Define when acceptance takes effect and ensure the authoritative time at that point remains earlier than expiration. If the storage transaction cannot express the time condition, implement an equivalent serialized decision and explain how it survives restart and failover.

Once a candidate is durably accepted, the original execution lease no longer governs waiting for verification, and that timer cannot reassign a task already in `submitted`. Suppose member A submits successfully at tick 5 and enters `submitted`, while the verifier returns its review at tick 7: if the system mistakenly lets the tick-6 execution-lease timer fire expiration and redispatch, it treats an already delivered candidate under review as unexecuted work and repeats all research.

The system instead uses separate verification deadlines, owner checks, and escalation rules to handle an unresponsive verifier. Separating execution and verification timeouts protects candidates under review from needless replacement.

Bind verification to the specific candidate, including its result ID, digest, task revision, and assignment. An earlier pass cannot approve a later revision. Returned candidates need a reason and a next step, such as supplying facts, revising the draft, rerunning research, or seeking human review. Invalidate the old candidate's eligibility to take effect before granting a new assignment.

The accountable role confirms that the task remains in `submitted`, that passing verification targets the current candidate, that required outputs are present and budget is reconciled, and that authoritative time has not reached the root deadline (applying the escalation tie-break if closure and deadline collide), then requests conditional closure. The `completed` record binds the final candidate and basis of acceptance. Retries can receive historical receipts, and late comments can be logged, while closure happens once.

### 19.3.5 Expiration, relinquishment, and takeover

Expiration first revokes the old grant. Clear the active holder, retain the assignment and spending records, stop scheduling work that depends on the old grant, and return an eligible task to `ready`. If the remaining budget, deadline, or reassignment limit rules out continuation, the accountable role sets `escalated`. Recovery draws from the root budget already in use.

A worker that relinquishes work must hand it over under the protocol. Its request identifies the current epoch, completed material, outstanding items, and in-flight operations. Once relinquishment is accepted, that worker loses the authority to submit new results. If the receipt is lost, it queries or replays the original request rather than reporting relinquishment while continuing to act as the holder.

Explicit relinquishment cuts recovery latency relative to waiting for a crash timeout. Suppose member A acquires epoch 1 at tick 0 with expiry at tick 6. If A discovers at tick 2 that it lacks permission for a key policy source and submits a relinquishment request, the authority revokes epoch 1 immediately at tick 2 and returns the task to `ready`, letting member B acquire epoch 2 at tick 3. Compared with waiting for immediate takeover at tick 6 expiry, explicit handover advances the replacement worker's start time by 3 ticks while preserving monotonic epochs and reusable intermediate findings.

A worker takeover can transfer research from A to B with the same accountable role. If the owner also changes, apply the explicit handover in Chapter 18 and record the new owner and effective point. Ownership remains specific even when a worker disappears.

Figure 19.2 shows the main states and recovery paths. Replayed historical receipts produce no new transition. Rejected submissions from stale assignments or expired leases leave the current state intact.

![Lease-based task states and paths for return, cancellation, and escalation](../../images/ch19/fig-19-02-reassignment-state-en.svg)

<a id="fig-19-2"></a>

**Fig. 19.2** Conflict resolution and reassignment state machine. Expiration applies to grants without a submitted candidate. The `submitted` state uses separate verification and closure rules. Claiming again after a return increases the assignment epoch. Cancellation and escalation require authorization and conditional updates. Old epochs cannot change current state. Original protocol diagram

### 19.3.6 Cancellation, disputes, and adjudication

A cancellation request takes effect for subsequent updates only when accepted by the authority, with proper requester permissions, target, and reason. An authorized conditional update can cancel a `ready`, `leased` or `submitted` task. The resulting `cancelled` state is absorbing. No new claim, renewal, submission, verification or closure can advance it. An exact replay of a previously processed request still returns its historical decision, together with the current `cancelled` state and the cancellation record. If completion already occurred before cancellation arrived, return `completed` and its evidence; if cancellation wins before candidate acceptance, reject the late candidate.

An authorized actor can also cancel a `submitted` task, stripping the active candidate of automatic-closure eligibility and blocking late verification from reactivating it. If an external action already took effect, cancelling task state does not undo the business operation; follow the action protocol for compensation, human handling, or a report that it cannot be reversed. Record stopping further work and reversing prior side effects separately.

Alongside cancellation, `escalated` serves as the second non-completion terminal state. When a task in `ready`, `leased`, or `submitted` hits the root budget cap, reassignment limit, task deadline, or persistent executor partition while an authorized owner can still update authoritative state, the authority conditionally writes `escalated` and durably records the owner, last active state, spent budget, and escalation reason. Like `cancelled`, `escalated` permanently halts automated dispatch and stale-epoch writes for the round; further recovery proceeds through human intervention or a controlled successor task.

Including `completed`, `cancelled`, and `escalated` together as valid terminal states draws a clean boundary between safe termination and business delivery. All three confirm that the coordination protocol closed ownership without leaving an orphaned task, yet only an independently verified `completed` task counts toward business completions.

Negotiation can help choose a replacement or interpret a conflict. Its outcome needs an authorized update. Even if three members agree to assign B, B must wait for the authority to revoke the earlier grant, issue a new one, and acknowledge the change.

For disputes over evidence, freeze the candidate and version under discussion. Record who can adjudicate and how the decision takes effect. Chapter 20 covers evidence comparison and judgment. Escalate and preserve completed material if discussion exceeds budget or automated authority.

### 19.3.7 Allocation policy and protocol conditions

The protocol governs how an assignment becomes valid. The allocation policy chooses which work goes to whom. A coordinator can push tasks or have workers pull them from a shared board. Selection can use round robin, capabilities, permissions, estimated duration, or load. Every strategy goes through the same authoritative endpoint and respects current leases.

Push is useful when a coordinator knows global dependencies and priorities, provided it tracks member capacity so assignments do not pile up for busy workers. Pull suits independent tasks and variable worker availability, separating discovery from claiming with bounded backoff on contention. Backoff schedules the next attempt without conferring authority or expanding root budget.

Each allocation mode fails differently under load. Under push dispatch, if a slow worker hides an unreported local backlog, urgent tasks pushed by the coordinator sit behind that queue until multiple leases expire together. Under pull dispatch, if ten idle workers receive a `ready` notification simultaneously and race to claim one task, atomic conditional writes approve only one while the other nine trigger wasted contention and retry traffic. Combining explicit capacity reservations with jittered bounded backoff mitigates hidden single-worker queues and helps keep claim contention within budget.

Business readiness belongs in the eligibility test. A draft task depends on a verified applicable policy version, even while unowned. The authoritative record can store dependencies and required result versions and check them at grant time. When an upstream result is returned for revision, reassess accepted downstream work against the dependency rules. Chapter 22 covers complex dependency graphs. The assignment protocol defines where these conditions are checked.

Treat a member's claimed retrieval skill or capacity estimate as input to selection. The permission service decides policy access and queryable reservations determine available capacity. If workers claim to be free while taking invisible assignments, deduplication cannot prevent overcommitment. Define when to reserve, release, and recover capacity and count the changes in scheduling costs.

On takeover, share task revision, verified sources, status of the old candidate, pending items, and spending. An old draft can guide the new worker. The new candidate still needs to be bound to the fresh grant and accepted. If rechecking costs more than the remaining budget, escalate.

Allocation also affects how long work waits. Consistently choosing the fastest task can starve longer important work. Ranking workers by completions can encourage splitting work into small tasks. Retain waits, lost claim races, reassignments, and deadline reasons so schedulers can diagnose fairness and capacity. These metrics can explain unfinished tasks even when stale-result rejection works correctly.

## 19.4 Conflict and consistency

### 19.4.1 Preventing repeated effects on redelivery

Expect redelivery during recovery. Missing an acknowledgment leaves the sender uncertain whether the receiver committed. Retry with the same logical request ID and payload and retrieve its recorded result. RabbitMQ documents how lost acknowledgments can cause retransmission and duplication. [2](#ref-19-2)

A deduplication record needs a request namespace and ID, a canonical `request_digest`, an outcome, and a suitable state association. A lookup by `(sender, message_id)` has three outcomes. An unseen pair proceeds to authorization and state checks. A known pair with a matching `request_digest` returns the historical receipt, even after closure or cancellation. A different digest for the same pair signals a payload conflict and leaves the original decision intact. Bind the sender-supplied ID to an authenticated source so workers cannot collide with one another's requests.

Place deduplication and the task update inside a recoverable atomic boundary. Two half-committed crash orders show why: if the service writes the deduplication marker first and crashes before updating task state, retries hit the marker and skip the update, stalling the task; if it updates task state first and crashes before storing the receipt, retries find no deduplication record and apply the transition or notification twice. Commit the task change, deduplication receipt, and pending outbound events together or recover with equivalent semantics.

Keep historical receipts distinct from current status. A candidate legitimately accepted yesterday might have been canceled today after an input correction. Replaying the request can report “accepted at the time, currently canceled.” Further action requires a query and a current grant.

Table 19.2 links recovery actions with the roles that can perform them.

<a id="tab-19-2"></a>

**Table 19.2** Coordination fault detection, recovery, and responsibility. Recovery remains subject to root budget, deadline, and authorization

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

After B takes over, A may send a message with a previously unseen `message_id`. The message passes the duplicate check, but A no longer holds the grant. Check the assignment epoch, lease, task revision, and current state before accepting a new submission.

External resources need additional isolation against stale grants. Suppose member A issues an external write request while holding epoch 7, and that packet stalls in transit. After A's lease expires, member B acquires epoch 8 and completes both the revised draft and the external ticket update; A's delayed epoch-7 request then reaches the ticketing service. If the external service verifies only the caller account without comparing a fencing sequence, A's late write overwrites B's newer update.

Preventing such out-of-order overwrites requires protected external writes to carry a monotonically increasing fencing token generated with each new grant. A fencing check rejects operations from epochs older than the highest epoch already recorded by the resource; if an epoch-8 write has not yet reached the external resource, an expired epoch-7 request may still pass a resource-side check alone unless authorization state is synchronized. Chubby's sequencer illustrates checking sequence information at the receiver of a protected operation rather than relying on the client's belief that it still holds a lock. [6](#ref-19-6)

`assignment_epoch` orders grants within one task. It provides no ordering for different tasks. Two tasks may both hold epoch eight and modify the same ticket. Use a sequence scoped to the shared resource with a check at its boundary, or use business concurrency control.

Fencing and business idempotency cover different properties. A current worker can legally send the same business request twice. A fencing token lets the resource reject requests older than the highest epoch it has recorded without alone proving that the request still holds the authority's current grant, while an idempotency key checks whether the logical operation already took effect. A stale worker may submit a previously unseen operation. Check both properties at the action boundary.

### 19.4.3 Four kinds of version

Schema version governs field parsing. Task revision identifies the accepted facts and scope. Assignment epoch identifies the execution grant. State version identifies the snapshot for a conditional write. Each advances for different reasons.

For revision 3 and assignment 8, a draft using the amount from revision 2 is invalid even with a current lease. The coordinator assesses whether the changed input revokes current work and directs the member to the current revision. A comment that the amount changed cannot ensure candidates are bound to the correct inputs.

A conditional update can read state version v and write only if v is still current. On failure, reread and decide again. The compare and the update must be atomic. The etcd transaction documentation illustrates this storage capability. [7](#ref-19-7)

Treat dependency on an exact state snapshot as a property of the operation. A renewal may advance state version without changing assignment or task revision. A submission can validate those fields against the current record and use its version internally to write. A management operation that depends on the snapshot can explicitly supply an expected version.

Suppose member B begins drafting at `task_revision=3`, `assignment_epoch=8`, and `state_version=12`, and performs a valid renewal midway that advances `state_version` to 13 while task facts and grant ownership remain unchanged. If the submission interface rigidly requires `expected_state_version=12`, B's valid draft is rejected as a spurious conflict, forcing needless retries or a missed deadline. By contrast, when a coordinator updates task scope based on a specific observed draft, supplying an expected state version prevents concurrent administrative changes from overwriting one another unnoticed.

### 19.4.4 Authoritative state, notifications, and persistence

State writes and notifications do not always share one transaction, and two crash orders expose the gap. If the service sends a candidate-accepted notice to the verifier first and crashes before persisting `submitted`, the verifier receives a phantom notice pointing to empty state. Conversely, if the service persists `submitted` first and crashes before sending the notice, the task sits unverified in `submitted`. A reliable protocol must specify how to bridge this gap.

A proven pattern is the transactional outbox: within the same local transaction that updates task state, write both the deduplication receipt and a pending outbound notification record, letting a background relay deliver messages in order while the receiver deduplicates by event and candidate ID. A complementary safeguard periodically scans `submitted` tasks that exceed their verification timeout and triggers bounded redispatch or escalation. Both paths rest on durable authoritative state.

Large results often live outside the task record. A mutable file address may return a different draft by verification time. Bind the candidate to a digest and unambiguous object version and accept the reference only after the artifact is durable. If upload succeeds and task submission fails, the unreferenced object can be collected later.

Allow state notifications, subscriptions, and caches to lag. etcd documents different guarantees for key-value operations and watchers, including the lack of a fixed upper bound on watch delivery delay. Use notifications to expedite work and read authoritative state for claim and submission decisions. An unobserved change can already have taken effect. [8](#ref-19-8)

The failure boundary in Fig. 19.3 lies between the local commit and delivery to the verifier. A crash before the commit leaves none of the three records. After the commit, a replacement relay can find the pending notification. If the first relay delivered it just before failing, the verifier may receive it twice. The event and candidate identifiers let the verifier recognize that case.

![One transaction saves the submitted candidate, receipt and pending notification. A relay delivers the event. The verifier deduplicates notifications and checks the current candidate against authoritative state.](../../images/ch19/fig-19-03-transactional-outbox-en.svg)

<a id="fig-19-3"></a>

**Fig. 19.3** A transactional outbox. The dashed box encloses the task update, receipt and notification committed together. Delivery can repeat after a crash. The verifier checks the current candidate against the authoritative task state

### 19.4.5 Messages, task state, and business effects

Messaging records delivery and processing. Task state identifies the current grant and candidate. Business state reports actual effects such as ticket creation or payment. Connect the identifiers and acceptance conditions across all three layers.

Suppose a member submits a draft and calls a ticket service. The service creates the ticket and its reply is lost. Reissuing the create call with a fresh message ID risks a second ticket. Give the underlying operation a stable business idempotency key, provide a result query or equivalent mechanism, and include the actual ticket state in acceptance. Where the service lacks those capabilities, restrict automatic retries or request manual reconciliation.

The end-to-end principle places correctness checks at the endpoint with knowledge of the business operation, while lower communication layers cover only their stated scope. [9](#ref-19-9) Separating acceptance of a research candidate from external ticket creation prevents a reliably delivered draft from being mistaken for an approved, single-effect external action.

Local guarantees do not replace end-to-end verification. Suppose the message queue upholds at-least-once delivery and the task board upholds single task closure, yet the downstream ticket API neither accepts an idempotency key nor supports lookup by business ID.

When the first create request commits remotely and its reply drops at the network boundary, any upper-layer retry creates a duplicate ticket without alerting the caller. Controls in the first two layers still cannot prevent duplicate external side effects without endpoint idempotency or external state reconciliation.

State the object and boundary of any exactly-once claim. A test can show one task closure or one effect for an idempotency key. Queue delivery semantics apply within the queue's guarantees. A cross-service workflow needs its own evidence.

### 19.4.6 Retention and prolonged network partitions

Deduplication history needs a retention policy, because early eviction makes a long-delayed retry look like a new request. Suppose a deduplication cache retains entries for 10 minutes while a briefly disconnected client resends its old submission after 15 minutes; once evicted from the cache, the original `message_id` appears unseen to a cache-only check. Design retention around retry deadlines, maximum message lifetime, terminal-state retention, and history queries; without a bounded delivery delay, a fixed cache window alone cannot rule out all stale messages.

Terminal states and authorization checks therefore serve as a second layer of protection outside the deduplication cache. Even after detailed deduplication receipts age out or are compacted, durable terminal markers (`completed`, `cancelled`, or `escalated`) and monotonically higher assignment epochs still block late submissions from reactivating finished work. When deleting tasks, retain necessary terminal markers or reject unknown old task IDs so obsolete identifiers are not reinterpreted as fresh work, and document ID reuse and history retention in the shared protocol.

A worker cut off from the authority may still compute but cannot verify that its lease is current, so it must halt submissions and external actions that require active authorization. Likewise, when the authority itself is unreachable, other components must refrain from creating independent authorities to dispatch the same tasks.

If a partitioned coordinator starts a standby task board and redispatches T07 without isolating the old authority, both sides of the partition can grant active leases concurrently without knowing of each other. Even if both boards reconcile records after the partition heals, workers on both sides may already have committed conflicting external actions. Only the side retaining valid authoritative write access may record `escalated`; an isolated side without confirmed authority must halt locally and wait for recovery rather than trading safety for split-brain availability.

The FLP result identifies the termination limit of deterministic consensus in a particular asynchronous failure model. [10](#ref-19-10) State the communication, timing, and storage assumptions behind a recovery claim. After a finite outage, work can continue when those assumptions hold. A lasting partition can require a safe stop and escalation.

## 19.5 Protocol fault experiment

### 19.5.1 Question and comparison groups

`Exp-19-01` asks whether coordination prevents repeated effects and stale overwrites while recovering or exiting within limits under identical tasks, workers, and failures. Start with a fixed twenty-task, three-worker comparison and walk through specific faults event by event. Section 19.5.6 reports the two protocols running locally on SQLite.

The simplified baseline dispatches a task once, receives a result, and stores it chiefly by `task_id`. It can dispatch again after the wait limit and holds no durable application receipt, lease, assignment epoch, or deduplication result. Both groups keep identity checks, the same policies, and the same business acceptance standard so coordination is the changed factor.

The proposed protocol grants leases atomically through the authority, binds submissions to revision and epoch, supports queries and receipt replay, and verifies candidates before the accountable role closes. Count its acknowledgments, queries, renewals, and recovery work in the comparison.

The comparison changes several mechanisms together. To measure the contribution of an individual control, remove it separately with other conditions held fixed. The current study focuses on complete failure paths and acceptance conditions.

In a single-factor ablation follow-up, each fault group in Table 19.3 defines targeted test scenarios for individual controls. Although secondary checks such as `submitted` state, current holder, and `lease_id` may still block some violations, weakening deduplication targets duplicate-effect exposure in T05–T07 and receipt-loss retries in T12, while weakening assignment-epoch fencing targets stale late arrivals in T08 and stale renewals in T10.

Similarly, weakening the authoritative time-boundary check provides a distinguishing test across expired submissions in T15 and T16, while weakening terminal-state immutability tests whether a late candidate can reactivate the canceled task in T19. Mapping each control hypothesis explicitly to its corresponding fault cluster prepares future studies to quantify marginal safety gain against communication cost.

### 19.5.2 Fixed tasks and event schedule

Tasks T01–T20 each require an independent policy check and draft with predefined facts, policy versions, candidate criteria, and an accountable role. The initial assignments rotate among W1, W2, and W3. Workers have permission for read-only research and local drafts. Ticket submission, approval, and payment remain outside this experiment, isolating coordination from business side effects.

Use relative virtual ticks for the walkthrough. The initial grant takes effect at tick 0 and expires at 6. The normal candidate arrives at 3, is verified at 4, and closes at 5. The root deadline is 16. Each new grant takes a higher epoch and allows six ticks from its effective time. These are parameters of the walkthrough.

One implementation can separate starts of groups of three tasks by twenty ticks and resolve events with the same tick by fixed sequence. Normal tasks release workers before bounded takeover. Competing takeovers queue by a fixed rule. Both groups share tasks, worker capacity, wait limits, and fault scripts. Inject a fault only for messages the group actually sends. Table 19.3 lists the observations to make for each fault. The measured outcomes are reported separately.

<a id="tab-19-3"></a>

**Table 19.3** Twenty-task fault comparison design. Each row describes criteria to observe

| Task | Fixed scenario | Checks for the proposed protocol | Observations for the simplified baseline |
| --- | --- | --- | --- |
| T01–T04 | Normal delivery with no added fault | Correlate authorization, candidate, and closure and require one authorized completion | Result delivery plus basic message and waiting cost |
| T05–T07 | Same submission repeats once, repeatedly, or after closure | Replay original receipt without a new effect or completion. Reject changed payload | Duplicate acceptance, repeated verification, or a changed terminal state |
| T08 | Old worker result arrives after the new worker finishes | Earlier epoch cannot overwrite the current result | Whether last arrival wins |
| T09 | Pass for a returned candidate arrives after its replacement | Verification is bound to a candidate, revision, and effective state | Whether an old pass applies to the new draft |
| T10 | Old worker's renewal arrives after reassignment | Old lease cannot be revived or extend the new grant | Ambiguous authorization or duplicate execution |
| T11 | Receipt for initial grant is lost | Same claim returns the grant or current expiry without a new lease | Whether a worker that does not start stalls the task, and what redispatch changes |
| T12 | Candidate accepted, submission receipt lost | Return the stored receipt when the same sender retries the original message unchanged. Do not accept the candidate again | Whether a retry repeats a write or triggers closure again |
| T13 | First candidate submission is lost before arrival | Bounded retry still checks expiry and hands off on expiration | Whether the task lacks a result after the worker reports finishing |
| T14–T16 | First submission at tick 5, 6, or 7 with a lease expiring at tick 6 | Only tick 5 passes the time check. Reject the original worker's submission at ticks 6 and 7 | Whether the system accepts a result after the worker loses authority |
| T17 | Member exits after claiming and before submitting | Bounded takeover or escalation after revocation, with accountability retained | Whether work stalls or repeats concurrently after timeout |
| T18 | Member exits after durable candidate acceptance | Preserve the candidate and continue verification through the old expiry | Whether accepted work is treated as unexecuted |
| T19 | Cancellation takes effect before the candidate arrives | Preserve cancellation and reject reactivation | Whether a late result creates a completion |
| T20 | Worker-authority partition lasts until the deadline, and the owner can still reach the authority | Stop automatic execution and escalate at the deadline | Indefinite waits, blind redispatch, or false success |

T11–T13 lose messages at different points. After a grant receipt is lost, the worker is uncertain about authorization. After a submission receipt is lost, it is uncertain about acceptance. When the submission itself is lost, the authority can still be waiting for a candidate. The recovery action depends on where the loss occurs.

T14–T16 test the first acceptance of a candidate. At the instant the conditional update takes effect, reject a new submission if the authoritative clock has reached either the lease expiration time or the task deadline, even if the record still shows `leased`. In these scripts the lease expires at tick 6 relative to the start of each task. The original worker's submission passes the time check at tick 5 in T14. The authority rejects it exactly at expiry in T15 (tick 6) and after expiry in T16 (tick 7). Test the time and state conditions separately.

T20 assumes the accountable role can still update the authority and record escalation. If the owner too loses access, it can report a local stop while waiting for recovery. Test that extended case separately from durable escalation.

### 19.5.3 Timeline for rejection of a stale result

Table 19.4 illustrates the late arrival in T08 with a hypothetical handoff. Suppose W1 holds epoch 7 and misses delivery while paused or delayed in sending. After the lease expires, W2 acquires epoch 8 and completes the task. W1’s result arrives later. The workers, epochs, and virtual ticks illustrate the transition rules. Section 19.5.6 gives the trace from the local run.

<a id="tab-19-4"></a>

**Table 19.4** Takeover and late submission, event by event. The root revision stays fixed and the coordinator remains accountable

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

This timeline shows that deduplication and stale-grant checks cannot replace each other. At tick 14, W1 supplies a new `message_id` but a stale `epoch 7`. Deduplication has no record of the message. The checks on the lease, epoch and terminal state protect R8. W2 instead resends an accepted `message_id` after closure. The matching record supplies the original receipt without closing the task a second time.

The timeline shows 12 ticks from initial grant to closure and 6 ticks from expiry to closure. The two intervals use different starting points and describe this case. A mean over twenty tasks needs a separate calculation.

### 19.5.4 Lost acknowledgments after successful effects

In T12, W3 submits candidate M at tick 3 relative to the task start. The authority accepts M and stores the receipt atomically, but the reply is lost. At tick 4, W3 resends the original message unchanged. The authority returns the stored receipt, and the verifier then processes M once.

Even after the lease expires or the task deadline passes, the same authenticated sender can retrieve a stored receipt by retrying with the same `message_id` and an unchanged message body, including the payload. When returning the receipt, the authority must neither accept M again nor restart closure. The receipt records the original decision even if the task has since reached `completed`. Report the current state separately from that decision. If the sender reuses the ID with a different payload, report a conflict.

A lost grant receipt follows the same rule. When the initial lease ends at 6 and the worker queries at 5, a historical receipt confirms one tick remains without extending the lease from the query time. A query at 7 can still retrieve the original grant and must also report its expiration so the worker does not start new work.

Placing T11 and T12 side by side separates three historical query outcomes at the authority. For a lease expiring at tick 6, a query at tick 5 returns an active grant with one tick left. The worker may proceed or renew. At tick 7 the same query returns an expired record, which grants no authority to act. After closure, a replay of the accepted submission with the same message ID and `request_digest` returns both the original receipt and the current `completed` status. No second closure occurs.

An absent acknowledgment leaves the sender unsure and may call for a query. A clear rejection is a settled decision that may require revised input, a new grant, or escalation. Restarting unconditionally after any timeout can duplicate work and effects.

### 19.5.5 Metrics, denominators, and independent acceptance

Measure safety, recovery, and overhead separately, keeping unique ownership distinct from final business completion. Report four complementary metrics side by side, distinguishing event-level violation counts from 20-task ratios: unique-ownership safety counts total violation events across dual grants, repeated effects, stale overwrites, and post-cancellation reactivations, while protocol terminal-state compliance counts tasks that reach their prescribed valid terminal state (`completed`, `cancelled`, or `escalated`) with a traceable accountable owner.

Qualified business completion rate counts only independently verified, uniquely closed `completed` tasks in the numerator while keeping canceled and escalated tasks in the denominator of 20, and unresolved tasks count items that remain nonterminal or lack accountable ownership at the deadline. The local-run summary table in Section 19.5.6 aggregates core task outcomes and the authoritative RPC budget, whereas harness-level metrics such as per-task recovery intervals and simplified-baseline transport totals reside in the run logs, with send attempts tracked separately from authoritative RPCs.

Count delivery attempts and applied effects independently. The same message can arrive three times and produce one accepted candidate. Two different messages that each repeat the same closure violate idempotency. For each transition, use revision, assignment, and candidate records to distinguish retries from legitimate review and replacement.

A task temporarily missing from a queue may remain live in authoritative state with a valid holder and lease. At deadline, count a missing deliverable, cancellation, or escalation with no identifiable actor to continue as unresolved. Report completed, canceled, escalated, and pending separately. Escalations do not count as business success.

Table 19.5 separates task outcomes, communication overhead, and recovery.

<a id="tab-19-5"></a>

**Table 19.5** Reporting metrics for comparing protocols. Use actual observations when running the implementation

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

The results in Table 19.6 come from replaying fixed event sequences for T01–T20 with SQLite as the authoritative task board. It provides deterministic protocol evidence from a local run. Virtual ticks are used to explain order and do not represent measured network performance.

Logical workers W1, W2, and W3 rotate. Task starts are 20 ticks apart, leases last 6 ticks, and deadlines are 16 ticks after task start. The actual run uses serial task slots to avoid capacity contention. The optional three-at-a-time schedule was outside this run. It persists claims and epochs, candidates, receipts, budget, and state events. Throughput and multihost concurrency remain unmeasured.

In the recorded run of T08, W2 acquired epoch 1 at tick 140, and W3 took over with epoch 2 at tick 147. The board closed the task at tick 150 and rejected W2’s late message at tick 152. As in Table 19.4, the decisive facts are the order of the grants and the restriction on writes after closure. The board’s `closed` state corresponds to `completed` after successful verification in the protocol. Both `cancelled` and `escalated` are terminal states, but neither counts as business completion.

Both groups share inputs and intended faults. Each uses its own acknowledgment and retransmission rules. They create no external tickets and use the same expected drafts and independent checks. The simpler configuration performs no undefined queries. The comparison changes leases, receipts, and epochs together.

<a id="tab-19-6"></a>

**Table 19.6** Local results for 20 tasks. Business completion rates use all 20 tasks as the denominator and exclude cancellations and escalations from the numerator. The RPC budget counts requests that reach the authority

| Item | Persistent coordination protocol | Simplified application |
| --- | ---: | ---: |
| Qualified completions | 18/20 | 8/20 |
| Cancellation and escalation under partition | One cancellation and one escalation, each with a terminal state and an accountable owner | A late result can take effect after cancellation. The partitioned task remains unresolved. |
| Unresolved tasks | 0 | 4 |
| Budget | 83 RPC requests reached the authority against a budget of 240 | Send attempts are reported separately for each task. |

Table 19.6 can be read along two orthogonal axes: unique ownership and final completion. Along the safety axis, an obsolete epoch cannot renew a lease or overwrite a result after takeover, an old verification cannot close a new candidate, and a late candidate cannot reactivate a canceled task; these safeguards protect single valid ownership at every instant. Yet a coordinator that does not dispatch work also avoids conflict, so the completion axis must trace each task at the deadline to its accountable owner and valid terminal state.

In Table 19.6, T01–T18 each closed once after verification and before the deadline. The protocol rejected ten messages. The counts for T08, T09, T10, T15, T16, and T19 were 2, 1, 3, 1, 1, and 2. No duplicate effect, stale overwrite, or reactivation after cancellation was observed in these runs. Counting rejected messages measures events. Counting completed tasks measures a separate outcome.

In T19, authorized cancellation took effect before the candidate arrived, so rejecting the late candidate and ending in `cancelled` is the required protocol behavior; in T20, worker isolation persisted to the deadline and the reachable owner recorded `escalated`. Because both entered valid terminal states under their rules, the protocol achieved 20/20 protocol terminal-state compliance and 0 unresolved tasks while reporting 18/20 business completions. If the T20 owner also lost authority access, escalation would lack a persisted record and the task would remain unresolved.

Breaking down the 12 failures in the simplified baseline explains why a raw closed label is misleading. Of the 16 tasks labeled `closed`, eight violated a safety or uniqueness condition. T05 accepted one duplicate candidate and T06 accepted three. In T08, T10, T15 and T16, missing lease and epoch checks allowed late results to overwrite newer outcomes or repeat effects after timeout or reassignment. T09 accepted a late verification for a returned draft and closed twice. In T19 a late candidate moved a canceled task back to `closed`.

Four tasks remained unresolved. A duplicate submission returned T07 from `closed` to `submitted`. T11 stayed in `leased` after the assignment reply was lost because the baseline lacked both a retry and a status query. In T13 the first submission was lost and never retransmitted. A persistent partition left T20 open without escalation at the deadline. Only 8 tasks (T01–T04, T12, T14, T17, and T18) qualified as valid completions, with T12 avoiding duplication only because the simplified baseline omitted retries. Reporting “16/20 closed” would hide safety violations on half (50%) of those tasks.

The transport log counts 84 request attempts. The first submission for T13 was lost, so 83 requests reached the authority and consumed 83 of its 240 RPC units (34.6%). Of 83 reply attempts, two acknowledgments were lost. A lost reply can hide an effect that already occurred. A lost request cannot have that effect at the receiving endpoint. The comparison changes several controls at once, including leases, epochs, deduplication, and conditional closure. It cannot assign the improvement to one control or establish behavior under multiple writable replicas.

Taken together, Table 19.6 shows why treating terminal coverage as business completion miscounts `cancelled` and `escalated` exits as deliveries, whereas counting completions alone cannot separate controlled exits from orphaned failures. See the [local study entry point in Chapter 36](../part9/ch36_reference_implementation.md#local-study-entry) for commands and reports; Tables 19.3–19.6 document the tasks, faults, and metrics directly.

### 19.5.7 Submitting again after takeover

Suppose A loses the acknowledgment after submitting. Its candidate is later returned and B takes a new epoch. When A resends, the service checks identity and read authorization and looks up the request in the sender namespace. If the ID and canonical `request_digest` match, it can return a receipt for the old epoch. B retains the current grant.

If A reuses the ID with different content, reject the conflict so the historical acceptance is not attached to the new content. If A chooses a fresh ID, process it as a new submission and reject the stale epoch and holder. None of these paths should trigger a ticket write. Check any actual write separately by operation ID with the ticket service.

Suppose worker A sends a ticket-creation request and disappears before receiving a reply. After takeover, worker B holds a higher epoch, so the protocol guarantees B unique authority to advance the task and blocks new decisions from A's obsolete epoch, yet protocol-level ownership handover itself cannot prove that the external ticket was not already created.

Worker B must first obtain the original business operation ID and query the external ticketing service's authoritative record. If business status is temporarily unavailable, the handover record should preserve both independent facts: that B holds active coordination authority, and that the prior ticket-creation outcome remains unknown. Coordination ownership establishes the first fact, whereas only the idempotent execution boundaries of Chapter 12 and the business-acceptance evidence of [Chapter 13](../part3/ch13_action_traces_recovery.md) can resolve the second.

## Chapter summary

Multi-agent coordination centers on preserving unique valid ownership despite out-of-order, duplicated, or lost messages and process pauses, without conflating unique ownership with business completion. This chapter decouples the message timeline from the task timeline through authoritative task state, requiring claims, renewals, submissions, closures, cancellations, and escalations to execute as atomic conditional updates that verify authenticated identity, task revision, assignment epoch, authoritative time, and request deduplication.

`completed`, `cancelled`, and `escalated` form the protocol's valid absorbing terminal states, with only independently verified `completed` tasks counted as business deliveries; real external side effects such as ticket creation still require fencing tokens, business idempotency keys, and external state verification for end-to-end verification.

## References

These sources document communication, authorization, and consistency mechanisms and their limits. The protocol, task schedule, and timelines were developed for this chapter. Online sources were verified on 2026-11-06.

<a id="fn:r01"></a>
<a id="ref-19-1"></a>

[1] Lamport L (1978) Time, clocks, and the ordering of events in a distributed system. *Communications of the ACM* 21(7):558–565. [doi:10.1145/359545.359563](https://doi.org/10.1145/359545.359563) · [Author's copy](https://lamport.azurewebsites.net/pubs/time-clocks.pdf)

<a id="fn:r04"></a>
<a id="ref-19-2"></a>

[2] RabbitMQ (n.d.) *Consumer Acknowledgements and Publisher Confirms* and *Reliability Guide*. Official documentation, version 4.4 at access. The pages can change. The example leaves the choice of broker open. [Acknowledgments](https://www.rabbitmq.com/docs/confirms) · [Reliability](https://www.rabbitmq.com/docs/reliability)

<a id="fn:r02"></a>
<a id="ref-19-3"></a>

[3] Nii H P (1986) The Blackboard Model of Problem Solving and the Evolution of Blackboard Architectures. *AI Magazine* 7(2):38–53. [doi:10.1609/aimag.v7i2.537](https://doi.org/10.1609/aimag.v7i2.537) · [AAAI article and PDF](https://ojs.aaai.org/aimagazine/index.php/aimagazine/article/view/537)

<a id="fn:r03"></a>
<a id="ref-19-4"></a>

[4] Cloud Native Computing Foundation (2022) *CloudEvents Specification*, version 1.0.2. The chapter uses the distinction between event source and identifier. [Versioned specification](https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/spec.md)

<a id="fn:r05"></a>
<a id="ref-19-5"></a>

[5] Gray C G, Cheriton D R (1989) Leases: an efficient fault-tolerant mechanism for distributed file cache consistency. *Proceedings of the Twelfth ACM Symposium on Operating Systems Principles*, 202–210. [doi:10.1145/74850.74870](https://doi.org/10.1145/74850.74870) · [University-hosted paper](https://www.cs.cmu.edu/afs/cs.cmu.edu/academic/class/15712-s12/www/papers/gray89.pdf)

<a id="fn:r06"></a>
<a id="ref-19-6"></a>

[6] Burrows M (2006) The Chubby lock service for loosely-coupled distributed systems. *7th USENIX Symposium on Operating Systems Design and Implementation*, 335–350, especially §2.4. [Proceedings full text](https://www.usenix.org/legacy/event/osdi06/tech/full_papers/burrows/burrows_html/)

<a id="fn:r07"></a>
<a id="ref-19-7"></a>

[7] etcd (n.d.) *etcd API*, v3.6 documentation, “Transaction”. Illustrates conditional comparison and atomic updates. The local run uses SQLite. [Official versioned documentation](https://etcd.io/docs/v3.6/learning/api/#transaction)

<a id="fn:r10"></a>
<a id="ref-19-8"></a>

[8] etcd (n.d.) *etcd API guarantees*, v3.6 documentation. The KV, Watch, and Lease guarantees each apply at their respective boundaries. [Official versioned documentation](https://etcd.io/docs/v3.6/learning/api_guarantees/)

<a id="fn:r08"></a>
<a id="ref-19-9"></a>

[9] Saltzer J H, Reed D P, Clark D D (1984) End-to-end arguments in system design. *ACM Transactions on Computer Systems* 2(4):277–288. [doi:10.1145/357401.357402](https://doi.org/10.1145/357401.357402) · [University-hosted paper](https://www.cs.cmu.edu/afs/cs.cmu.edu/academic/class/15712-s12/www/papers/saltzer84.pdf)

<a id="fn:r09"></a>
<a id="ref-19-10"></a>

[10] Fischer M J, Lynch N A, Paterson M S (1985) Impossibility of distributed consensus with one faulty process. *Journal of the ACM* 32(2):374–382. [doi:10.1145/3149.214121](https://doi.org/10.1145/3149.214121) · [Institutional copy](https://groups.csail.mit.edu/tds/papers/Lynch/jacm85.pdf)
