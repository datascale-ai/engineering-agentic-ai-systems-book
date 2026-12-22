---
title: "Chapter 12: Action Execution and Side-Effect Control"
chapter: 12
part: 3
owner: "C"
status: draft
version: "zh-g1-0.2"
date: "2026-11-02"
---

# Chapter 12: Action Execution and Side-Effect Control

**Action Execution and Side-Effect Control**

The source identifies C as the internal writer and gives no publication byline, affiliation, conflict-of-interest statement, or funding declaration. Version zh-g1-0.2, 2026-11-02. The designated independent reviewer D has not reviewed this draft. The budget of 33 equivalent publication pages is an estimate. Actual length depends on layout in the common template.

**Abstract**: After an agent sends a write request to an external system, a timeout observed by the client does not prove business failure. Starting from a teaching case in which a ticket is created twice, this chapter distinguishes read-only, reversible-write, and irreversible operations, and explains how authorization binds to business intent, parameters, and resource boundaries. It then uses a local ticket adapter, SQLite, a simulated quota ledger, and a file directory to explain idempotency keys, atomic commit, status queries, budgeted retries, and Saga compensation. Deterministic fault experiments show a lost response after commit, duplicate delivery, and failed compensation, with results checked by reading back business tables. Readers learn to preserve uncertainty when the result is unknown and to provide traceable evidence for later acceptance and human handling.

**Keywords**: action execution; side effect; idempotency; status verification; transaction boundary; compensation; retry budget.

**Prerequisites**: HTTP requests and responses, relational database transactions, Python fundamentals, and [tool selection and pre-call validation in Ch11](ch11_tool_discovery_calling.md). This chapter addresses controls during an operation. Cross-step business acceptance is handled in [Ch13](ch13_action_traces_recovery.md).

**Code and data entry points**: `examples/ch12/action_executor.py`, `run_experiment.py`, `idempotency_cases.jsonl`, and `side_effect_register.md` in the repository. Tests are under `tests/ch12/`. The version is `ch12-proposal-v0.2`, implemented with the standard library and distributed under the repository MIT license. Inputs are original synthetic data and contain no enterprise, payment, or personal data. File hashes and the measured environment are recorded in this chapter's engineering evidence index. `Action` and `ActionResult` are isolated teaching proposals and are not yet public contracts for the whole book.

**Figures and tables**: Fig-12-01 shows the timeout and server-side commit sequence. Fig-12-02 shows a Saga and its compensation-failure path. Tab-12-01 covers risk, Tab-12-02 retries, Tab-12-03 fault slices, Tab-12-04 boundary cases, and Tab-12-05 terminology. All are original to this chapter and use the repository license. The two figures are SVGs, the table sources are Markdown, and labels are TSV. First references appear in 12.1 and 12.4, followed by 12.2, 12.4, 12.5, 12.5, and 12.6.

After completing this chapter, readers should be able to define side-effect boundaries for actions, distinguish a failed response from an unknown business result, design idempotency and query mechanisms for redelivery of the same intent, and choose retry, compensation, or human handling according to error semantics, authorization, and budget. They should also be able to verify these judgments by reading back business state instead of checking only whether the executor returned success.

## 12.1 Duplicate Creation After a Timeout

### Why One Ticket Became Two

**Case-12-01: Policy research and ticket assistant, a teaching construction.** A user asks the assistant to create a ticket awaiting approval for an internal policy exception. The tool-selection module finds the correct creation tool, parameters pass schema validation, and pre-call authorization allows a draft to be created. After sending the request, the executor waits two seconds without receiving a response. It records “creation failed” and sends a second request. The second request returns a ticket number, so the assistant tells the user that the ticket was created. Later, an approver sees two identical tickets.

The initial assumption is that a timeout means the server did not complete the operation. The client log records only the send time and timeout event, so it cannot support that assumption. The server business table shows that the first ticket was submitted earlier. What was lost was the response after submission. The second call used a new business-request identity, so the server had no reason to treat it as a duplicate. The fix must change both execution semantics and evidence. Keep an idempotency key for the original business intent, query the result with that key, and record the timeout as an uncertain observation instead of an immediate business failure. This is a typical problem addressed by idempotent APIs.[1], [2]

**Fig-12-01 design**: The client sends a keyed request → the server commits the ticket and key in one transaction → the response is lost → the client reports `UNKNOWN` → the client queries with the original key → the observation is committed.

![Fig-12-01 timeout and server-side commit sequence](../../images/ch12/figures/Fig-12-01.svg)

*Fig-12-01: Original teaching sequence for this chapter. The ticket and idempotency record are in one SQLite transaction. Fault step 4 loses only the response. Steps 5–7 remove the uncertainty by querying the original operation. These conditions are not a guarantee for every remote service.*

The problem must be understood on two timelines. The server's critical moment is transaction commit. The client's critical moment is obtaining enough evidence to judge the result. These moments often differ. A disconnect before commit, a disconnect after commit, and a client that stops waiting while the service is still processing can all appear as similar timeout exceptions. From the exception type alone, the executor cannot infer which moment the server reached.

For that reason, this chapter separates operation results into at least “observed committed,” “supported evidence of not committed,” “unknown,” and “request rejected.” Unknown is business information that must be preserved. It forbids creating a new intent, triggers a query budget, and opens a path for human reconciliation. If it is compressed into failure too early, later retries and replanning may create a second side effect.

### Call Completion and Business Completion

An HTTP status expresses the semantics of one protocol exchange. In particular, `202 Accepted` means that processing has been accepted. It does not promise that processing has completed, and the response should provide current status or a status-monitoring entry point.[1] Even when an endpoint returns `201 Created`, it states only that a resource was created within its contract. “Approval obtained,” “policy compliant,” and “the user's goal completed” are separate acceptance conditions. The executor must retain the resource reference and readback evidence for Ch13 to judge later business results.

Conversely, an error response cannot be interpreted as zero side effects in every case. Stripe's official documentation explicitly requires some `500` results to be treated as uncertain and reconciled through object state, request records, or events. Trying with a new idempotency key may create the business object again.[5] This chapter uses that material to explain the boundary of error semantics. It does not connect to Stripe or apply its behavior to other services.

The fix in this case is not “add a retry loop.” The repaired executor must know which intent is being redelivered, which evidence is sufficient to stop writing, and which queries still cannot remove uncertainty. The local experiment later retains a sample in which querying is unavailable. A ticket really exists in the business table, yet the client must still report `unknown`. This shows that observation capability and the state of the real world can be separate.

## 12.2 Side Effects and Authorization Models

### From Tool Names to Business Effects

A side effect is a change to externally observable state. Creating a record, changing a file, reserving quota, and sending a notification are typical side effects. A read can also create an audit entry, incur billing, or leave an access trace. HTTP safe methods and idempotent methods are different concepts. A safe method is primarily expected to read, while idempotency compares the expected effect of one execution with multiple executions. A log entry may be added for every request without automatically making the requested business effect non-idempotent.[1]

Risk classification must follow the actual business object. Marking a tool `write=true` tells the executor that a write occurs, but does not decide authorization or recovery. Changing an unpublished draft and changing a published decision both modify a record, yet have different consequences. “Reversible” must name who can restore which state, within what period, and under which preconditions. Without those conditions, “supports undo” is not an executable description.

**Tab-12-01: Operation risks and control gates.** This is an original teaching taxonomy. “Reversible” means conditional business recovery.

| Risk | Example | Authorization and preview | Execution condition | Remaining limits |
|---|---|---|---|---|
| Read-only | Policy search, ticket query | Limit tenant, index, fields, and purpose. Use least query privilege. | Check result version, sensitive fields, and call budget. | Reads may create audit or billing traces. Stale results may mislead later actions. |
| Reversible write | Create a draft, reserve simulated quota, replace a recoverable export | Preview target, parameters, version, and compensation. Bind approval. | Idempotency and status query. Keep a backup or old version when needed, and reserve compensation budget. | Concurrent changes, external notifications, or compensation faults may prevent recovery. |
| Irreversible operation | Send an external notification, permanently delete an object without backup | State the impact and irreversibility. Add a human gate proportional to risk. | Execute only within the authorized scope. Never bypass an unknown result with a new key. | Disseminated information and completed external effects may be impossible to retract. |

These classes must not be mechanically equated with an HTTP method. `DELETE` can be idempotent in protocol semantics, while its business consequence may remain irreversible. Repeating deletion of an object has no additional expected effect, but does not restore the deleted data. A draft can often be closed as business compensation, yet explicit idempotency is still needed for safe redelivery.

### Authorization Must Bind to the Action That Will Actually Execute

Ch11 handles tool selection, parameter validation, and pre-call authorization. This chapter consumes that decision and checks at actual delivery time that it still applies. Tool descriptions, model explanations, and guesses about what the user would probably approve cannot replace trusted authorization. A concrete confirmation should identify at least the principal, tenant, resource, operation type, key parameters, version, maximum call budget, possible side effects, and irreversible boundary.

“Allow ticket creation” must not be expanded into “allow any number of tickets and notifications to external recipients.” The local case creates only a pending record. It does not mean that approval was granted or that a notification was sent. If a later plan adds notification, it is another action with separate authorization. Retries must not exceed the authorized count. Redelivery of one intent can seek the original one effect, but cannot silently become a second business intent.

Authorization is also constrained by time and version. A file version, ticket state, or policy version can change after preview and before execution. The executor must use a conditional update or recheck before delivery. It must not obtain approval using old parameters and then execute against new parameters. An authorization fingerprint can bind stable normalized business parameters, but a hash is not authentication and does not prove that the issuer is trusted or replace server-side permission checks.

The teaching `Grant` binds tenant, action fingerprint, stable key, and expiry. Tests or trusted calling code construct it. It cannot be deserialized directly from model output and treated as approval. `Action` accepts only the specified tool version and a title between 1 and 200 characters. Identity fields are limited to 1–128 characters. This demonstrates input allowlists and authorization binding. It does not implement a complete identity service, signed approval credentials, a revocation list, or a real clock service. These limits must be read together with the passing tests.

### Boundaries for Four Types of External Operations

**APIs and search.** For read-only policy retrieval, the boundary includes tenant, index, query length, returned fields, and resource budget. A read-only label does not exempt data-access permission. For a ticket-creation API, the executor also carries a stable business intent, an allowed target, the tool version, and a status-query method. The server should return an operation or resource reference so the original request remains findable after a timeout. Do not judge an effect solely by the word “success” in response text.

`LocalTicketAPI` is a local-method API that uses deterministic exceptions to simulate transport faults. It opens no HTTP port and does not validate TLS, proxy behavior, HTTP connection pools, or real network timeouts. A real adapter must map endpoint-specific receipt, commit, rate-limit, and query semantics into the executor. It must not map every `OSError` to “not sent.”

**Files.** A file-write boundary includes allowed directories, file names, maximum data, overwrite rules, and recovery. The example permits `tickets.json` only in the experiment’s exclusive directory, rejects traversal and identified symlink targets, writes a temporary file first, and replaces the target. This avoids exposing partial JSON. It does not make the database and export file one transaction or prove power-loss durability.

Path normalization solves only part of the problem. If an untrusted process can modify the directory, a link can still be replaced between checking and opening. The usable condition here is an experiment-exclusive directory, a fixed file name, and no malicious concurrent process. A production file adapter needs OS-supported directory handles, permissions, and stronger creation constraints. The example rejects arbitrary user paths and never recursively deletes a user directory.

**Databases.** SQL parameter binding and database permissions have different jobs. Binding prevents data from becoming SQL syntax. Permissions limit which tables and rows the connection can operate on. The example fixes table and SQL statements, binds business values through placeholders, and isolates idempotency with a unique `(tenant, key)` constraint. SQLite is a local file database, and the experiment process owns that file. This does not prove permission isolation for a multi-tenant production database. A real database normally uses a dedicated account and endpoint and prevents a model from composing arbitrary administrative statements.

**Code execution.** An executor can inherit files, network, environment variables, and child-process capabilities. Setting `cwd` to a temporary directory does not revoke those capabilities. The example starts only a fixed trusted Python program, reads a fixed export, and counts rows. It uses an argument list and `shell=False`, and runs no user code, batch file, or arbitrary command. Python documentation explains the escaping responsibility introduced by explicit shell invocation and the special behavior of Windows batch files. A Boolean flag alone cannot form a secure sandbox.[9]

If untrusted code must run, the execution boundary also needs operating-system or container controls for identity, mounts, network, credentials, process count, memory, and time, together with verification of process-tree termination. This chapter does not implement that boundary. It demonstrates the narrower policy of allowing only fixed trusted tasks. A file written or request sent before a child process is terminated does not disappear automatically, which is the same issue raised by cancellation semantics later.

### Register Side Effects Before Defining Retry Policies

Before configuring “retry three times” for a tool, complete the side-effect register. State the business effect, idempotency scope, source of readback state, errors that clearly did not commit, errors whose result is unknown, compensation, and the owner of a failed compensation. The accompanying `side_effect_register.md` supplies completed examples for the local ticket, simulated ledger, export file, and fixed program. Later recovery material can connect to these entries by their evidence.

### Describe an Action Boundary with an Effects Checklist

Before execution, expand a tool name into a checkable effects list. “Submit a policy-exception application” may create a draft, upload an attachment, name an approver, and send a notification. These appear to be one user task but involve different resources, permissions, and recovery abilities. If a creation endpoint sends a notification automatically, the register must include that observable effect. It may determine whether automatic retry is allowed.

This chapter recommends four checklist groups: target object, possible changes, quantity limit, and external propagation. The target specifies which tenant and resource can change. Possible changes distinguish creation, overwrite, append, and state transition. A quantity limit states how many objects one action can affect. External propagation says whether other people or systems will see the result. The list need not predict every internal log record. It makes the business consequences that a trusted adapter must declare visible to the caller.

For a draft ticket, the allowed target can be the current tenant’s application queue, the expected effect one pending ticket, the quantity limit one, and the propagation scope no external notification. If the service also reserves quota, that reservation belongs in the list. Conversely, finding a record afterward does not prove that the whole list is satisfied. The record may exist while the attachment upload failed. The executor should report each fact and leave complete-goal acceptance to the later verifier.

Quantity limits must be enforced at the actual execution boundary. “Create only one” in model output is not an implementation. The example uses a stable key and database record so redelivery remains associated with the original resource. A batch call can affect hundreds of objects even when it is one network request. It needs a fixed object set or reviewable selection condition, a maximum impact count, and per-item states for partial success.

### Conditional Updates Protect the State Used for Preview

Authorization can bind the right parameters while execution still targets the wrong object state. Suppose an operator previews version v7 and approves changing title A to B. Another user then changes the title to C. An executor that checks only modification permission may overwrite C with B, even though the approver never saw C. This is stale preview state, not duplicate delivery. An idempotency key prevents one intent from producing two effects, but cannot by itself stop different intents from overwriting one another.

The service should test the write precondition and perform the write together. A database can require resource ID, tenant, and expected version to match, then increment the version on success. Zero affected rows must not be interpreted as completion. HTTP can use `If-Match` when supported. RFC 9110 explains that it matches the entity tag of the current representation to prevent an accidental concurrent overwrite.[1] The version field here is a teaching description and does not claim that every API accepts the same field.

When a precondition fails, the executor should read the current state, form a new preview, and determine whether fresh approval is required. It must not update the expected version to the latest value and continue automatically. That would solve a technical conflict while bypassing the business condition bound to approval. Nor should it generate new keys repeatedly to evade a version check. A new key cannot turn stale authorization into new authorization.

The local ticket example implements creation only. Passing same-database deduplication tests is not evidence that concurrent updates cannot overwrite data. A future modification adapter would need separate tests for conditional-update failure, re-preview and re-approval, and redelivery of the same modification intent. Two invariants must hold: old approval cannot overwrite new state, and one intent cannot execute twice.

### Write Permission and Verification Permission Need Separate Designs

Permission to create a ticket does not imply permission to read every ticket in the tenant. Yet without any verification permission, a client cannot confirm an original request after a lost response. Engineering needs a narrow operation-query capability. It should query only the authorized intent and return its submission status and necessary resource reference, rather than exposing arbitrary search.

This capability can bind a trusted principal, tenant, and operation identity. A client key locates a record but does not prove ownership of the business object. The server must check that the querying principal may observe the operation. Otherwise, anyone who guesses or obtains the key may read another party’s result. Hashing a title into a key does not automatically solve sensitivity. Low-entropy parameters can be guessed and logs can correlate business activity over time.

The local `Grant` demonstrates delivery authorization only. A trusted local process performs status queries, without an independent query-credential service. A real integration must define the scope and expiry of both permissions. After write approval expires, a restricted read-only reconciliation permission may still be needed for the original operation. The model cannot extend it. Cancellation and revocation must also distinguish stopping new writes from retaining necessary audit observation.

### Reversibility Requires an Executable Recovery Condition

Calling an operation a reversible write must identify the recovery object, permitted window, dependent state, and completion evidence. Closing an unprocessed draft may require only that it remain a draft. Closing a ticket already handled by an approver may require another business procedure. Both may appear as “cancel” in a UI but have different recovery conditions. Without the distinction in the tool contract, an executor may attach a generic delete compensation to every creation.

A recovery action can change visible history. Closing a draft leaves an audit record, and readers do not forget that they saw it. Recovery should therefore target an acceptable current business state rather than claim that time ran backward. The simulated quota case defines recovery as “the original reservation no longer consumes quota and its processing record remains queryable.” It does not require deleting the reservation or treat historical records as compensation failure.

Recovery can also overwrite a legitimate change made by another party. If a reservation was consumed later, releasing the original amount may corrupt quota. If a ticket changed, restoring an old snapshot may erase work. Recovery must execute with a current-state precondition and pause for reconciliation when it does not hold. Backups and compensation functions are recovery materials, not proof that recovery is allowed.

For an irreversible step, design can reduce early exposure by producing a reviewable preview, completing required checks, and submitting only while approval remains valid. This does not remove risk. It places the irreversible effect after an explicit authorization gate. The final action still needs stable identity, status verification, and failure handoff.

### Restricting Outputs and the Execution Environment Is Also Side-Effect Control

File and code tools often restrict the input command while leaving output destinations broad. A task that can read arbitrary environment variables, send to any network destination, or write unlimited data still has a wide capability surface. Resource boundaries must cover readable material, writable locations, output size, process and network capability, and ownership of artifacts after execution.

The example lets a fixed program read fixed JSON and return only a count on standard output. It does not expose ticket titles or a database path. This narrows the example’s permission surface but is not a general code sandbox. `shell=False` prevents one command-interpreter path. It does not stop the program from using file or network APIs, and Python isolation is not an operating-system security boundary.[9]

File replacement also separates atomic visibility from recovery. A reader may see an old or new snapshot and still need to know which database read produced it. If export fails, recovery should regenerate a snapshot from confirmed business state rather than create another ticket. A downstream reader of the old snapshot will not have its later action undone by the new export. Registering the file artifact as a separate effect exposes this limit during design.

## 12.3 Execution, Idempotency, and Transactions

### Intent Identity and Delivery Identity

Idempotency first answers which two requests should be treated as the same event. Identical content does not necessarily represent the same business intent. A user may legitimately create two tickets with the same title for different purposes. Conversely, after queue redelivery or runtime recovery, the same intent may arrive at a different time over a different connection, yet it should still create only one ticket. The deduplication key must therefore express the caller-confirmed business intent, rather than substituting a hash of the parameter contents. AWS engineering material likewise distinguishes caller-provided request identity from intent inferred from content.[2]

The local proposal uses `(tenant, key)` as the idempotency scope and a separate fingerprint that binds the task, tool identifier, tool version, and business parameters. The fingerprint is not the idempotency key. The key says “this is the same intent”, while the fingerprint checks whether that intent was silently changed. The same tenant, key, and fingerprint return the original resource. The same key with a different fingerprint returns a conflict. The same key under another tenant belongs to another scope. Every retry reuses the original key. Delivery counts are recorded separately from the original action identity so that one business effect can be explained as the result of multiple requests.

An idempotency key must not be generated randomly for every call, because a retry would then be mistaken for a new intent. A safer flow allocates and persists the key before a write is allowed, associates it with the plan version and approved action, and carries it through every delivery path. The example inputs use stable `Ch12-local-*` IDs and contain no names, email addresses, or policy text. Persistence across multiple instances or runtime restarts belongs to Ch23. The local server in this chapter persists keys, while client-side plan state is not yet connected to the runtime.

### Key Records and Side Effects Must Commit Together

A seemingly reasonable but dangerous implementation is “look up the key, create the ticket, then store the key”. If the process exits after creating the ticket, the business effect exists while the deduplication record is missing, so the next request creates another ticket. Reversing the order to “store the key first, then create” does not remove the gap. A failure can leave an occupied key without the business effect. AWS material treats the key record and the mutation as jointly subject to an atomic commit requirement.[2]

`TicketStore.create` checks the unique key, inserts the ticket, and records the operation in one SQLite transaction. The transaction acquires write access with `BEGIN IMMEDIATE`. The primary key prevents two rows for the same tenant and key in that database. The algorithm takes a validated Action and an optional idempotency key and returns a resource ID or an explicit conflict. The comparison group deliberately omits the key. The control group always supplies it.

The following abridged logic follows `TicketStore.create` in `examples/ch12/action_executor.py`, version `ch12-proposal-v0.2`, which contains the full implementation.

```text
BEGIN IMMEDIATE
old = lookup(tenant, key)
if old exists:
    if old.fingerprint != current.fingerprint: reject conflict
    else: return old.ticket_id without inserting another ticket
else:
    insert ticket
    insert operation(tenant, key, fingerprint, ticket_id)
COMMIT
```

The guarantee depends on a single database, a unique constraint, a common key space, and consistent use of the transaction. SQLite’s account of atomic commit specifies underlying assumptions about locks, file systems, and disk writes.[8] An ordinary exception rollback test cannot validate every hardware failure. Here an exception after ticket insertion but before key insertion checks that neither commits. The test neither simulates sudden power loss nor establishes disk controller behavior.

A preliminary client lookup that finds no record cannot rule out races. Two calls may both observe an empty result. Enforce mutual exclusion and uniqueness at the service boundary that produces the effect. The test uses 4 threads to deliver 12 requests with one key, then reopens the database. All calls must return the same ticket ID and the business table must contain one row. This supports the local SQLite deduplication invariant without establishing equivalent guarantees for a multiregion remote service.

Key records have a cost. With K retained intents and fixed-size fingerprints and resource references, storage grows linearly with K. A primary key index supports lookup, but lock waits, hot keys, and connection costs require measurement. The example reports neither throughput nor tail latency. Moving to remote storage requires a fresh justification of atomic scope, conflict policy, and retention, even if the class name stays the same.

### Status Queries Are a Separate Capability

A query should locate the original operation identity whenever possible, rather than perform a fuzzy title search. A title search may mistake another legitimate ticket and cannot reliably distinguish “not created” from “not yet indexed”. The example `query` operation looks up the operation table by tenant and key and compares the fingerprint again. Thus even the query path cannot disguise a same-key, different-parameter request as a success.

A query result must also state its authority. Failure to find a key in the local database can support the conclusion that the local atomic operation has not committed. In a remote system, replica lag, insufficient query permission, retention cleanup, and asynchronous acceptance can all prevent a `404` from supporting the same conclusion. The adapter must distinguish “authoritatively confirmed as not submitted” from “no record is visible to me yet”. The latter remains unknown and requires further read-only verification or escalation.

A query confirming commitment establishes only that the operation had produced the associated resource at observation time. The resource may later change, and cross-step acceptance remains separate. If a retry returns a historical response after another legitimate operation has closed the resource, preserve the creation history and read the current state. AWS’s discussion of late arrivals illustrates why response semantics and resource lifecycles must be defined together.[2]

This chapter returns `resource_id`, query count, write-attempt count, the termination reason, and event excerpts. A production adapter should also provide observation time, state version, and evidence references. These fields still need alignment with the shared semantics in A/F. They must not be presented as book-wide standards merely because this chapter needs them.

### Idempotency Is Not a Permanent Promise of Repeated Responses

A service may cache the initial response, or it may guarantee only that the business effect is not duplicated. These choices produce different recovery experiences. Stripe API v1 documentation states that the same key can return the initial result during its retention period, including some `500` responses. Validation failures and concurrent conflicts that occur before endpoint execution have different retention behavior.[4] Therefore, “try again until a successful response arrives” cannot be an unconditional algorithm.

When keys have a retention period, queue delay, offline clients, and backup recovery must also be considered. Stripe API v1 gives cleanup after at least 24 hours as a concrete example and states that reusing a key after cleanup creates a new request.[4] That number is a contract for a particular service, not a default for every idempotency implementation. The local example never cleans up keys. It demonstrates stable deduplication without claiming to solve storage governance for indefinite retention.

If recovery may redeliver a very old operation, it should first check the retention window or use a durable business uniqueness constraint, operation archive, and human reconciliation. A missing or expired key must not automatically mean that rebuilding the effect is safe. Likewise, a backup that restores the business table but omits the deduplication table can still break the original invariant. Disaster recovery must treat these records as associated assets.

### Transaction Boundaries Determine What Can Be Recovered

The local transaction covers only tickets and operation records in the same SQLite database. Exporting a JSON file is a later independent action, and reading it from a child process is another action. Putting these steps in one Python function does not enlarge the database transaction. If export fails after the database commits, the correct record is “ticket created, export pending recovery”. Re-running the whole function without distinguishing the boundary turns a local file failure into a duplicate business write.

Isolation levels address concurrent visibility, but they do not replace cross-system transactions. PostgreSQL documentation distinguishes Read Committed, Repeatable Read, and Serializable, and requires applications to handle serialization failures and retry the complete transaction from the beginning when necessary.[7] This does not mean that external notifications carried inside a transaction can be resent unconditionally. A database rollback cannot retract a message already received by another system.

One design stores the business write and the intent to send in the local transaction, then lets a sender deliver it while the receiver deduplicates by stable identity. This requires a durable queue, send records, and a consumer protocol. This chapter does not implement a complete transactional outbox and does not present it as a validated feature. The design reminds readers to model “local commit” and “remote observation” separately. The next section uses Saga and compensation to explain the recovery boundary across services.

### Check Deduplication Design with an Invariant

For a fixed tenant t, intent key k, and fingerprint f, let R be the set of ticket resources eventually associated with repeated deliveries. Local creation deduplication aims to maintain this invariant: while the original key record remains valid and the server has not bypassed the deduplication path, R contains at most one resource. The invariant constrains the business effect, not the number of requests, and does not require every delivery to receive a response. R may be empty if the business operation has not committed. If the client cannot obtain evidence, its observed state may remain `unknown`.

A second invariant is also required. A key in the same scope must not be interpreted as two different fingerprints. Otherwise the first request creates A, while the second returns the original resource and silently swallows the caller’s belief that it was executing B. Returning “already processed” is insufficient. The server must reject the intent conflict and let the caller determine which approval and parameters should continue. AWS’s discussion of one request identity with different intents describes this boundary.[2]

Two legitimate, different intents must not be forced together even when their titles and other parameters are identical. Experiment B12-02 uses two keys with the same title and obtains two tickets and two operation records. This is the correct result because the input explicitly expresses two intents. It rejects the simplification that a hash of identical parameters is automatically the business deduplication key. The rule for deciding duplication comes from the business identity contract and cannot be chosen by the executor from textual similarity.

### Persist the Intent Before Sending the Request

Server-side persistence of deduplication records solves only part of the problem after a request arrives. If the client generates key K before the first send, crashes, forgets K, and uses K2, the server still treats the requests as two events. Intent assignment must therefore precede the first delivery and enter recoverable task state. The system can first create an immutable action snapshot containing the task and plan versions, tool and catalog versions, normalized parameters, approval reference, and key, and only then allow the executor to send.

Here, “immutable” means that once delivery is allowed, the parameters used for the decision do not change in place for the same intent. Otherwise authorization may inspect one title while serialization reads another. A real execution boundary should copy and freeze the request snapshot or use a synchronization mechanism with the same guarantee. The teaching implementation assumes a trusted caller does not mutate the payload concurrently during execution. It does not turn Python dictionary mutability into a production guarantee.

Request snapshots and diagnostic information should also be separate. Retry counts, connection IDs, and timestamps usually change per delivery and must not be added casually to the business fingerprint, or every retry becomes a conflicting parameter set. Fields that change the business interpretation should be bound, such as tool and catalog versions. If a newer tool changes a default, an old request must not be reinterpreted merely because its field names match. Defaults for omitted parameters should be fixed before approval so that approval and execution do not use different behavior.

This distinction is especially important during plan revision. Ch10 may change steps that have not executed, but an action that may already have produced an effect must retain its original intent and be checked before recovery. Revised parameters must not be written back into the original object and replayed. If the business really decides to perform a different action, it must explicitly close or hand off the old intent and obtain authorization for the new action. The new intent does not erase the fact that the old intent remains unresolved.

### Concurrent Duplicate Requests Must Meet at the Commit Boundary

Consider two workers delivering the same key at the same time. If both first cache an in-process “not found” result, create tickets independently, and write the key asynchronously, both effects may be produced. An in-process lock constrains only callers that share that lock. Another process, standby instance, or worker after restart may not be controlled by it. The constraint that prevents duplicate effects must therefore sit at the boundary where the service commits the effect, rather than only in the client retry loop.

The example starts with `BEGIN IMMEDIATE`, then checks the primary key, inserts the ticket, and writes the operation record in one transaction. SQLite documentation states that IMMEDIATE immediately attempts to start a write transaction, and another active write transaction may cause `SQLITE_BUSY`. It is not a cost-free or conflict-free concurrency scheme.[10] The wait time configured on the local connection is an implementation setting, not a promise that every write completes under every load.

A lock-wait failure must not be unconditionally converted into “the business operation did not happen”. The adapter must know which attempt and transaction phase failed, and whether an earlier delivery remains unresolved. A new connection’s inability to acquire the write lock supports only the conclusion that this connection has not performed a controlled write. It does not prove that another worker did not process the original key. When possible, the service should query the original operation instead of hiding hot-key contention by increasing the lock wait.

If the design first records “in progress” in another table and then calls a remote service, the transaction boundary changes again. Completing the record does not mean that the remote effect completed. A recovery worker sees a record without a terminal state and needs to know whether the original executor is still working, how to obtain the server result, and how to prevent two recovery workers from writing at the same time. Such a design usually also requires durable ownership and a server-side constraint. Adding only a timeout lease field cannot invalidate a request already in flight from the old executor. This chapter does not implement that recovery protocol and does not generalize the local SQLite serial-write result to it.

### A “Not Found” Query Needs a Complete Evidence Chain

For a query result to support re-execution, it must answer at least three questions. Is the query about the original intent? Does it cover a state source that could have received the original request? Does the observation time allow the original request still to be in flight? A title search does not satisfy the first question. An asynchronous search index does not necessarily satisfy the second. An empty result observed while the original request may still be queued does not satisfy the third. If any one of these is unclear, the empty result means only that this observation found no object.

A finding of not_committed needs evidence. A 404 alone is insufficient. A real service might expose an explicit operation state, a rejection record, or a mechanism preventing the original request from committing later. The endpoint contract determines what suffices. In this example no other path can commit asynchronously for the same intent before the local transaction returns. Reading the same database by the original key therefore has a narrow but clear meaning. The result depends on that synchronous assumption.

B12-03 deliberately misclassifies a stale read as not_committed. The executor dispatches once more, but reuse of the original key leaves one ticket after two service requests. Server-side deduplication limits some consequences of a faulty query policy without validating it. The same mistake could still create inconsistencies if the key expired, a request bypassed deduplication, or a later action prematurely released resources based on the wrong state.

Even when a query confirms commitment, retain the original key, fingerprint, resource reference, and observation location to establish the link to this intent. Finding a similar ticket is weaker evidence than finding that key K maps to resource 1. Caching that mapping as an immutable account of current state would overlook later closure or revision. Represent historical commitment separately from current resource state.

### Check the Transaction Implementation Through Four Failure Windows

Trace four failure windows during creation. First, a failure before the database transaction starts leaves storage untouched. Second, if the ticket has been inserted but the key has not, the code must end the transaction with neither committed. Third, after COMMIT but before response delivery, the effect exists and the client must verify it by key. Fourth, if the client obtained a resource reference but has yet to record it in task state, recovery must retrieve the original intent without creating a new one.

The existing rollback test covers the second window. The lost-response experiment covers the third. Persisting client task state is an integration requirement for Ch23. The runtime implementation is absent, so the fourth window remains unverified. Specifying coverage shows what the tests contribute and prevents a test count from being mistaken for coverage of every crash window.

Python connection management also affects the reliability of this check. `with connection` commits or rolls back a transaction without automatically closing the connection. The official documentation recommends `contextlib.closing` when closure must be managed.[11] This revision explicitly closes connections in the store and simulated ledger to avoid relying on garbage collection. Releasing a connection does not undo a business operation. A committed ticket should survive closure.

Interpret database exceptions according to the interface. SQLite explains that some errors may undo the current statement or roll back the entire transaction. Applications need to determine whether the transaction remains active.[10] The example’s create method explicitly rolls back and rethrows exceptions without automatically marking them safe to retry. Any finer classification needs evidence specific to the adapter’s driver and transaction controls.

### Cleanup and Backups Must Preserve Associations, Not Only Objects

An idempotency record can look like a temporary cache, but it identifies redeliveries. Suppose ticket 1 survives cleanup while its operation record disappears. The current implementation treats a redelivery with the same key as unprocessed and creates ticket 2. B12-04 deliberately deletes the operation record from a fresh experimental database and observes the ticket count rise from 1 to 2. This boundary counterexample implements no legitimate time-to-live (TTL) cleanup feature.

Retention must cover the longest possible redelivery window unless another stable business constraint prevents duplicates after cleanup. If deduplication is guaranteed only for a stated period, recovery needs that window and must route older requests to reconciliation. A system that erases verifiable identity history cannot promise every offline client that old keys will always be safe. Stripe’s retention guidance and AWS’s discussion of late arrivals illustrate this limit.[2], [4]

Backup restoration poses the same risk. Restoring tickets without their matching operation records preserves business objects but changes how redelivery is interpreted. B12-05 uses Python’s Connection.backup to copy the local database, then deliberately removes operation records from one copy. After redelivery the paired copy still has one ticket and the mismatched copy has two.[11] This is a local counterexample involving record associations. It certifies neither production disaster recovery nor crash consistency.

Treat business effects and deduplication evidence as linked recovery objects. Check snapshot times, schema versions, and event positions. Migrations must specify how to interpret old keys and fingerprints. A new normalization algorithm that cannot recognize historical fingerprints may report false conflicts. Ignoring every difference may swallow a genuinely new intent. Store the version explicitly and test migrations without relaxing comparisons ad hoc in exception handlers.

### Request Deduplication and Business Uniqueness Are Different Constraints

Same-key deduplication prevents repeated effects from redelivery of one intent. Business uniqueness determines whether distinct intents may coexist. A rule might allow only one active ticket per application number. If two operators assign different keys to the same application, the idempotency layer sees two intents. A business uniqueness constraint or state check must decide whether to reject the second ticket. The keys alone cannot detect the conflict.

Establish the application identity recognized by the business, then associate action identities with it. The application may span creation, additional materials, and withdrawal. Each action still needs its own idempotency identity. Using the application ID as every action’s key may cause a document update to collide with the creation record. Changing the application ID for each action defeats the business constraint. Define object, intent, and delivery separately.

Database constraints should reflect this distinction. If only one active ticket is permitted per application, enforce the rule on the controlled commit path and specify whether reapplication is allowed after closure or withdrawal. Never return the original ticket indiscriminately on conflict. It may belong to a different legitimate process that the caller cannot read. Return conflict information within the caller’s permissions and leave the next decision to the business layer. The example has no application number field and tests only request deduplication, leaving stronger domain uniqueness untested.

Acceptance should distinguish two failures. Two tickets under one key indicate failed request deduplication. Two different keys violating the one-ticket-per-application rule indicate a failed business constraint. Both can look like duplicate tickets, but they require different fixes. Check key stability, retention, and atomic recording in the first case, then business object identity and concurrency constraints in the second. Longer retry intervals rarely explain or resolve either identity error.

## 12.4 Retry and Compensation Design

### Retries Are Decisions Constrained by Conditions

An error code answers only part of the question. The executor must assess outcome certainty, whether the fault may be transient, whether redelivery is safe, and whether authorization and budget remain valid. First determine what the evidence establishes about the original operation. Then decide whether the remaining resources permit another action. Never bypass an unknown outcome by generating a new intent.

**Tab-12-02. Retry decisions.**

| Signal | Certainty about the business outcome | Verification | Next action |
|---|---|---|---|
| Trusted adapter proves dispatch never occurred | Confirmed uncommitted | No inference from a timeout is necessary | Retry with the same key within the authorization, write limit, and deadline |
| Timeout or disconnect after sending | Unknown | Check the original operation without creating a new intent | Stop if committed. Preserve uncertainty if unresolved. Retry under policy once noncommitment is confirmed |
| Query timeout or replica returns 404 | Unknown | Authoritative read or later reconciliation | When the query budget runs out, flag for verification without recreating the object |
| 429 or 503 | Depends on endpoint semantics | Determine whether the service may have accepted the request | Follow service retry guidance and budget limits. The status code alone is insufficient |
| Invalid arguments or different arguments under the same key | Rejection or conflict | Inspect the original request, preview, and existing record | Revise the plan and renew authorization. Never mask a conflict by changing keys |
| Service replays a cached 500 | Possibly committed | Reconcile the business object, request, or event | The same key may still return 500. Never gamble on a second attempt under a new key |
| Cancellation arrives while the operation may be in flight | Unknown or committed | Perform necessary read-only checks | Halt further dispatches. Reversal requires a separately authorized action |

Services may give specific instructions, such as Stripe’s `Stripe-Should-Retry` header. Let the adapter interpret them. A single hard-coded list of status codes cannot apply to all services.[5] Authentication failures, different arguments under one key, and program defects usually require a change in conditions. Repeating the same request cannot repair them automatically.

The local code catches only two defined transport faults. `NotSubmitted` means the adapter knows delivery did not occur. `AmbiguousTimeout` means the outcome is unknown. Treating general program exceptions as retryable could conceal missing fields or database corruption in a loop and amplify side effects when outcomes are uncertain.

### Budget Writes, Queries, and Time

Set separate limits on write attempts, queries, and total elapsed time. Count the initial dispatch as a write attempt. A three-attempt cap does not allow three retries after the first attempt. Each delivery here allows up to 3 write attempts and 2 queries under a shared logical deadline of 10 seconds. A runtime would need to persist the aggregate budget across calls. The example totals usage only in the report and enforces no global task allowance.

Backoff increases the interval between attempts. Jitter prevents many clients from resending at once. The local executor illustrates full jitter with capped exponential backoff. After failure n, the delay ranges from 0 to `min(cap, base × 2^(n-1))`. Skip the next write if the wait would cross the deadline. For reproducibility the experiment sets base to 0 and uses a fixed logical clock. Results exclude real waits, network latency, and production retry performance.

AWS engineering guidance explains that independent retries at several layers can multiply downstream requests. Combine backoff with local rate limits and budgets.[3] If the model’s tool layer, SDK, and queue retry independently, a three-attempt limit at one layer may not explain actual traffic. Specify which layer controls retries and which redeliveries share a business identity and total budget. An outer loop limit alone is insufficient.

Interpret `Retry-After` as a relative delay in seconds or an HTTP date according to the specification, then reconcile it with the local deadline.[1] Resending after that deadline violates the user’s time budget. The example neither parses HTTP headers nor implements real request timeouts. It cannot interrupt an arbitrary blocked low-level call. A real adapter must propagate the remaining time to connection and read timeouts and verify the outcome after a timeout.

### Saga Handles Partial Completion with Business Corrections

**Case-12-02. Policy rejects ticket creation after a simulated quota reservation.** The example uses a local instructional ledger with no payment processing. T1 reserves 10 units and commits. T2 receives a definitive policy rejection before creating the ticket. T1 has ended, so its database transaction can no longer roll back. The system issues C1 to release the original reservation and restore a state in which work can proceed.

The original Saga paper divides a long transaction into subtransactions that can interleave with other transactions and provides compensation for partial completion. Compensation corrects the original operation semantically. Other transactions may have observed or changed intermediate state, so the database need not return to its initial state.[6] Here releasing quota reduces the allocation from 10 to 0 while retaining ledger evidence of both reservation and release.

**Fig-12-02 design.** T1 commits the reservation → T2 confirms rejection → C1 releases it. Success leaves 0 units allocated. Failure leaves 10 allocated and records a need for human intervention.

![Fig-12-02 Saga and compensation failure paths](../../images/ch12/figures/Fig-12-02.svg)

*Fig-12-02: Original teaching flow for this chapter. Because T2 is rejected before delivery, C1 may run immediately. If T2 is unknown, query first. A failed compensation leaves the reservation and audit record for human reconciliation.*

Compensation is itself an action with authorization, identity, timeout, query, and retry concerns. Releasing a reservation requires a stable compensation identity linked to the original step. Repeated releases must never drive the allocation below zero. The example links the reservation through saga_id and changes only `reserved` to `released` under a state condition. Subsequent calls report that release has already occurred. Recovery must use current ledger state. Sending a compensation request alone cannot establish completion.

Compensation in reverse order is common when steps have ordering dependencies, but not every operation has an acceptable inverse. Sent notifications, data already downloaded by external users, and actions beyond a revocation window may allow only an explanatory or corrective follow-up. Before execution, designers must decide which steps may later be compensated, which should be deferred, and who owns disposition when recovery is incomplete. Naming a function `rollback` does not create these capabilities.

### Compensation Failure Must Be Preserved as a Result

Inject a failure into C1. The business still has 10 units allocated. The system must neither mark the Saga rolled back nor retry indefinitely until the logs look successful. The example retains the `reserved` record and writes `manual_review / C1_unavailable`. The operator receives the reservation identity, remaining quota, compensation error, and verification method and can resume under the original compensation identity once conditions recover. Here manual_review is a local proposal, outside the book’s shared enumerations.

Compensation could fail long before modern APIs existed. In “Other Errors,” the original Saga paper discusses errors in compensation code that prevent further progress and suggests alternative code or human intervention.[6] This limitation rules out any promise of automatic recovery for every cross-service transaction. A production coordinator also needs durable progress records, ownership of recovery, and concurrency control. The function here illustrates one known failed step and its compensation branch. It implements none of those coordinator features.

If T2 times out instead of definitively rejecting the operation, releasing T1 immediately may leave a created ticket without its required reservation. Verify the original step before triggering compensation. For an unknown T2 outcome, retain the original reservation and association and query the ticket operation. Proceed only when a known state and the business rules permit compensation. An unresolved record reflects the business facts more faithfully than an apparently tidy ending unsupported by evidence.

### Cancellation stops future work but preserves history

A cancellation signal and business compensation are different. Cancellation may ask the executor to stop deliveries that have not started, stop later plan steps, or stop showing stale results to the user. It does not make a committed transaction disappear. If cancellation arrives while a request is in flight, an authorized read-only check may still be needed to determine what side effects occurred before deciding whether to request revocation or compensation.

The example checks cancellation before dispatching a write. After a lost response following commitment, it permits necessary status queries even if the caller cancels at that point. The test explicitly requires the ticket to survive. In real systems F coordinates cancellation scope, event order, and query authorization. This chapter supplies consumer requirements without introducing public event names. Compensation after cancellation still depends on business authorization. Cancellation grants no blanket permission to reverse operations.

### Per-Delivery Budget Is Not the Whole Task Budget

Suppose each execute call allows 3 attempts and the queue delivers the same task 4 times. Resetting the counter on each call permits up to 12 attempts. In the new B12-06 case, every attempt fails before transmission. The service receives 0 requests, yet the client consumes 12 write attempts. Even with no business effects, this shows why a per-call budget cannot bound recovery costs for the entire task.

A production runtime must persist budget ownership alongside the business identity and update the remaining allowance before allocating another attempt. Workers need a shared, auditable total. Each cannot assume it still has three attempts. These semantics must align with F’s scheduling, cancellation, and recovery mechanisms. This chapter specifies only what consumers require. Automatically granting a fresh budget on client restart or a change of plan version would undermine the original cost limit.

Time limits also have different scopes. The user task deadline, authorization expiry, service request timeout, and query waiting period may all differ. The next write must satisfy every applicable limit. Time left on the task does not imply that approval remains valid. A separate policy determines whether read-only verification may continue after write authorization expires. When the outcome is uncertain, stopping writes leaves a duty to reconcile. Hand off the remaining observations with the original identity.

### Define Compensation Success in Business Terms

A successful compensation response does not necessarily show that the business state has recovered. For the quota mock, acceptance requires the original reservation to reach `released` with zero occupancy. If compensation was only accepted by a queue, state verification must still wait. Likewise, adding a “cancelled” note to a ticket may not change its current state. Compensation acceptance must read the affected business object, rather than relying on a function name or log wording.

Multistep compensation may have dependencies. If T2 consumed T1’s reservation, releasing T1 before checking T2 could invalidate a completed step’s precondition. Identify these dependencies before choosing an order when outcomes are unknown. Saga permits compensation to interleave with other transactions. The original paper offers no guarantee that other observers cannot see intermediate states.[6] Designers therefore need to examine what other operations saw during recovery as well as whether the final total returned to its original value.

### Choose Between Query-First and Direct Redelivery

The control group queries first after a timeout to make the relationship between observation evidence and side effects explicit. It does not claim that every unknown result must be handled through a query. If an endpoint guarantees that replaying the same key will not add the intended effect, the key remains valid, and parameters and authorization are unchanged, a client may replay the original key within budget. RFC retry semantics for idempotent methods and AWS guidance on caller request identity support this conditional approach.[1], [2]

The choice depends on the service’s actual capabilities. A query endpoint may be independently available, cheaper, and able to return a clear terminal state, making it useful for avoiding another write. A service may instead provide reliable same-key replay while queries are temporarily unavailable, in which case waiting for a query is not the only way to make progress. Both paths depend on the original intent identity. “Direct redelivery” must not be replaced with “try again with a new key.”

If the service replays a cached 500, another call with the same key may add neither side effects nor business evidence. Further spending of the write budget may be pointless. Reconcile objects or events instead.[4], [5] Once the key falls outside its retention window, the earlier safety assumption also lapses. Past support for idempotency cannot justify continued replay. Assess safety and the ability to make progress separately.

Accordingly, this chapter’s implementation uses the conservative query-first strategy and stops when the query remains unknown. It is a narrowly defined execution strategy. An extension that replays the same key after a query failure must state the endpoint guarantee and key-retention conditions, add budget and cached-error tests, and report observations separately. An unexecuted local path cannot be used to explain existing experimental output.

### A Stop Path Should Leave a Task That Can Be Continued

Budget exhaustion, expired authorization, a key conflict, and failed compensation can all halt automation. Each requires a different handoff. For an unknown outcome with no budget left, provide the original intent, write and query counts, and the next verification entry point. If authorization expires before a confirmed nondelivery, retain the preview for a fresh, valid approval. For a key conflict, show how the two request versions relate without silently choosing one set of arguments.

“Please retry” is an inadequate handoff. The operator needs to know which facts are established, which states remain beyond the client’s view, and whether the next step could produce another side effect. If the original ticket was submitted, the operator may only need to confirm it and resume approval. If compensation left 10 units allocated, the operator must also check the original reservation and release conditions. A generic failure message erases those distinctions.

A record that allows work to resume should carry as little sensitive data as possible. Resource references, fingerprints, essential versions, error classes, and evidence locations usually suffice. There is no need to copy entire policies or credentials. Business and governance policies still determine retention and access. Ch12 supplies action facts. Ch13 uses them with task acceptance criteria to select a recovery path. This handoff neither permits the executor to declare an unknown outcome successful nor obliges it to continue indefinitely whenever a stop condition occurs.

## 12.5 External-Operation Fault Experiments

### Inputs, Groups, and Observation Method

**Exp-12-01** compares blind retries with idempotency keys plus status queries. The 5 original local tasks in `idempotency_cases.jsonl` each represent one business intent to create a single draft ticket. Each group receives 7 deliveries, including one duplicate each for two tasks. The task IDs run from `Ch12-local-001` through `005`. They are separate from the book-wide shared tasks that D/A have yet to finalize. Do not pool them directly with other chapters’ task sets to compute a success rate.

Both groups use the same `TicketStore` implementation and fault script, with separate fresh databases. The blind-retry group deliberately sends no idempotency key and performs no state query, continuing after the specified transport error. The control group carries the original key and queries state first after an uncertain timeout. The comparison is between two execution strategies, not separate estimates of the causal contribution of the key and the query. Separating those contributions would require an additional idempotency-only group and a separately documented design.

The fault script injects failures at submission boundaries. `after_commit` raises after the database commit to simulate a lost response. `before_send` fails before storage is called and provides trusted evidence of non-delivery. Duplicate deliveries reuse the original business intent. The unavailable-query sample makes both state queries return unknown. The script does not cut a real network and does not involve a model. SQLite writes, queries, file export, and fixed-program reads do run locally.

Each delivery allows at most 3 write attempts, 2 queries, and 10 logical seconds. Test faults incur no real wait. The logical clock stays at 0 and the backoff base is 0. The budget therefore tests call counts and decision paths and yields no measurement of actual timeout latency. A separate test advances the clock to check that dispatch stops at the deadline. It does not measure the ability to interrupt requests.

Observe executor returns and business effects separately. After each sample, the program independently queries SQL for the actual row count in the business table. A return of `status == committed` alone cannot establish uniqueness. The numerator for tasks with exactly one effect counts tasks with precisely one ticket in the table. The denominator is fixed at 5 intents per group. Extra effects sum `max(ticket count−1, 0)` over intents. Duplicate service requests sum `max(requests actually received by the service−1, 0)` over intents. Write attempts include failures before transmission and must be distinguished from requests the service receives. Unknown outcomes are counted per delivery, with 7 deliveries per group.

### Runs and Results

The local run on 2026-11-02 used Windows 10 build 19045, Python 3.11.11, and SQLite 3.45.3. The following commands ran from the repository root in the existing environment and directed output to the chapter directory.

```powershell
uv run --no-sync python examples/ch12/run_experiment.py --output editorial/author-c/Ch12/runs
uv run --no-sync pytest tests/ch12 -q -o cache_dir=editorial/author-c/Ch12/pytest-cache
```

`--no-sync` reuses the prepared repository dependencies so multiple chapters avoid writing to a shared environment concurrently. In a fresh environment, install dependencies following the repository README first. Each run creates a separate `run-*` subdirectory without clearing existing databases. Raw output, environment details, and database paths appear in `editorial/author-c/Ch12/runs/revision02/results.json`. See the engineering evidence index for input and implementation hashes. The command requires no paid account or external service.

The table reports observed local output. Ticket counts were read back separately for each of the 5 business intents.

**Tab-12-03. Business effects by fault scenario.**

|Task scenario|Blind-retry tickets|Tickets with idempotency and queries|Control group observation|Explanation|
|---|---:|---:|---|---|
|001 Lost response after commit|2|1|committed|One write and one query recovered the original result in the control group|
|002 Duplicate delivery|2|1|committed twice|The service received two requests and returned the same resource|
|003 Confirmed unsent|1|1|committed|The first attempt never reached the service. Both groups continued within budget|
|004 Lost response and unavailable queries|2|1|unknown|The control group neither creates a second ticket nor falsely reports success|
|005 Lost response and duplicate delivery|3|1|committed twice|The control group queried the original result and deduplicated the later delivery|

In aggregate, only 1/5 intents in the blind-retry group produced a unique effect, with 5 extra effects. The control group achieved 5/5 with 0 extra effects. Blind retries made 11 write attempts. The service received 10 requests, including 5 duplicates under the definition above. The control group made 8 write attempts and 4 queries. The service received 7 write requests, including 2 duplicates. The control group retained an unknown outcome for 1/7 deliveries. Every blind-retry delivery eventually received a success response, yet duplicate tickets still appeared.

A response-only success metric would reward the wrong strategy. The control group’s unknown result indicates insufficient client evidence for completion. A ticket can still exist in the business table. Report side-effect uniqueness, observation certainty, and budgets together, with explicit denominators. These five fault inputs demonstrate mechanisms. They are not a random sample and support no calculation of model capability, confidence intervals, or external service reliability.

### Successful and Failed Compensation

**Exp-12-02** uses two independent simulated ledgers for the successful and failed compensation branches of Case-12-02. Each fixed scenario runs once. Both reserve 10 units and receive a policy rejection at T2 before ticket creation. Only C1 availability differs. SQL readback of the original reservation and durable handling record determines success independently of whether the function returns.

Successful compensation yielded `released` and `compensated / C1_release_committed`, with 0 units allocated. The failure branch yielded `reserved` and `manual_review / C1_unavailable`, with 10 still allocated. The raw JSON and respective SQLite databases preserve both results. The failure provides expected fault evidence. Retain it in the summary and never count it as a successful rollback.

A unit test also induces a compensation failure in the same ledger, simulates a repair, and repeats the release. It checks that the final allocation is 0 with no double deduction. This supports idempotency of the local state update. It cannot establish correctness of a full Saga coordinator under crashes, competing recovery workers, or cross-service delays. The original implementation has no recovery scheduler, human ticketing system, or unbounded background retries.

### Reference adapters for files and a fixed program

The experiment also creates one original ticket and exports it to a fixed `tickets.json` for a fixed trusted subprocess to read. Actual output was `{"ticket_rows": 1}`. A path traversal test requires rejection of `../escape.json` before writing. A midtransaction failure must leave neither ticket nor key. Concurrent redelivery must still leave just one effect after reopening the database.

These chapter self-tests check the implementation against business invariants. They help expose implementation errors early and cannot replace review or an independent reproduction by D in a clean environment. The code sandbox illustrates only a narrowly authorized entry point and documented resource boundaries. The tests did not cover untrusted program isolation, malicious link races, surviving subprocess trees, real network timeouts, power loss, or long-term key cleanup. Success with a fixed program says nothing about those cases.

### From failure evidence to design

The comparison does not justify applying this executor to every write API. The service must support verifiable intent identity, the local key and effect must commit in a controlled transaction, queries must distinguish unknown from absent, and authorization and budget must remain valid before redelivery. If any condition is missing, the safe choice may be to stop automated writes and preserve a record for reconciliation.

The chapter makes no claim of inherent remote exactly-once execution. Duplicate deliveries still occur, effect deduplication depends on specific storage and contracts, and observations may remain inconclusive. Before deployment, repeat these fault paths with real adapters, verify service versions, concurrency, key retention, and recovery semantics, then obtain independent review and security assessment.

### Exp-12-03. Finding where guarantees break down

The first two experiments illustrated protection and compensation under controlled conditions. This revision adds `boundary_cases.py` to probe those conditions with six fixed inputs. Each uses a fresh local database. Abnormal queries and missing records are explicit fault injections. Operation records are deleted only in this run’s directory. This is no storage cleanup API and touches no existing user business data.

The first input makes the first query after a timeout inconclusive and restores the second. The trace contains one dispatch, one timeout, and two queries yielding unknown then committed. The business and operation tables each contain one row. No extra write occurs. The added opportunity to observe is budgeted. This case uses one more query than 001. Unlike 004, query service recovers before budget exhaustion. Treating all three as a single “timeout success” would obscure these differences.

The second input uses the same title for two explicit business intents. SQL shows two tickets and two operation records with distinct resource IDs. This tests the definition of identity. An acceptance script that always demanded one ticket per title would reject a legitimate request. The number of intents determines the criterion. Deduplicate one intent across deliveries and allow distinct intents to complete independently.

The third input deliberately makes the query adapter incorrectly report confirmed noncommitment. The executor sends a second request with the same key. The service receives two requests, yet the business table contains only one ticket. This sample preserves evidence of both an adapter defect and server-side protection. It cannot justify driving recovery from stale queries. It shows only that another constraint blocked duplicate creation on this local path while the key remained valid.

The fourth input creates one ticket normally, loses the key record, and redelivers under the original key. The result is two tickets and one new operation record. The client can still receive committed even though the original guarantee of a unique effect has failed. Checking only the returned status or the absence of duplicate primary keys in the operations table misses the problem. The business effect was duplicated without violating the primary key constraint.

The fifth input checks whether restored data remain paired. The program makes two copies of the same committed database, keeps one intact, injects a missing operation record into the other, and redelivers to each. The intact copy retains one ticket. The mismatched copy has two. Recovery acceptance must include redelivery. Opening the backup or checking that ticket rows survived is insufficient. The test did not simulate power loss, cross-machine transfer, or concurrent backup loads, so its conclusions cannot extend to those settings.

The sixth input calls the executor four times, each time failing before dispatch. Raw output shows 12 write attempts, 0 service receipts, and 0 business effects. The reset exposes a scope problem. Every call respects its three-attempt cap while the task as a whole exceeds three attempts. This counterexample informs the contract requirement for a runtime-defined budget across deliveries. Changing the reporting denominator to “per call” would conceal the cumulative cost.

**Tab-12-04. Boundary cases and the limits of the evidence.**

|Boundary input|Observed business outcome|Supported conclusion|Unsupported conclusion|
|---|---|---|---|
|B12-01 Query recovery|1 ticket, 2 queries|Unknown can become committed within budget|Probability of real network recovery|
|B12-02 New intent with identical arguments|2 tickets, 2 key records|Identical arguments do not establish identical intent|Reliable deduplication by arbitrary text similarity|
|B12-03 Misleading stale read|2 service receipts, 1 ticket|Server deduplication under the same key limits some consequences|Stale queries are authoritative evidence|
|B12-04 Lost key record|2 tickets, 1 new key record|The guarantee depends on retaining identity history|The example implements safe TTL cleanup|
|B12-05 Mismatched restored records|1 ticket in the intact copy, 2 in the mismatched copy|Recovery must check the link between business records and keys|Production disaster recovery has passed acceptance|
|B12-06 Budget reset across deliveries|12 attempts across 4 calls|A per-call budget cannot represent the task total|A durable global budget is implemented|

Raw results in `editorial/author-c/Ch12/runs/revision02/boundary_results.json` contain six records and the database directory for this run. Each fixed input ran once. A counterexample that behaves as predicted does not count as business success. Keep these inputs separate from the five intents in Exp-12-01. Review each input, business table, and scope of inference. In particular, retain evidence of failures such as B12-04/05, where a response arrived despite duplicate effects.

The original ticket and compensation experiments were also rerun. Results for the original five tasks remained unchanged in both groups. With tests for query recovery, legitimate repeated intents, key loss, paired backups, and authorization boundaries, 22 chapter tests and 8 root structure tests passed, 30 in total. This counts local assertions exercised, not the percentage of all faults covered. D had not independently reproduced the run. Neither real HTTP nor production endpoints were connected.

### Recheck an Unknown Result from Primary Evidence

In reviewing the results, distinguish what the runner observed from what the acceptance script permits one to infer. For the original 004 control case, first check the JSON for just one write attempt, two queries, and a final unknown result. Then use the recorded database path to read the business table. Finding one ticket is consistent with the client’s unknown result. The reviewer with local database access obtained evidence that the client lacked at the time.

The accompanying `verify_evidence.py` uses a read-only database connection without importing the executor. It checks 10 input/group pairs and two Saga branches, verifies that 004 retains unknown, and checks the write and query budgets for each call. Run it separately after the experiment.

```powershell
uv run --no-sync python examples/ch12/verify_evidence.py --report editorial/author-c/Ch12/runs/revision02/results.json
```

Ticket counts come directly from the database. The script compares observed values against the prespecified fault criteria without inferring counts from the JSON effects field. Missing inputs, duplicate report rows, or unexpected business table counts trigger errors. For the Saga branches it compares the original reservation state, remaining allocation, and durable handling records to avoid relying on a single return code.

This check assumes that the reviewer can read the local experimental database and that no other program modifies it during verification. It provides no side channel for querying remote services. Ordinary model calls must never receive this local read access. Moving a report to another machine requires transferring the associated databases and updating explicit path mappings. JSON alone cannot reproduce SQL evidence. Delivering evidence access alongside the execution environment gives independent reviewers readable objects to inspect.

## 12.6 Summary and Action Checklist

The execution layer turns authorized intent into an observable external action that can be constrained and handed off. A reliable final state may be committed, explicitly uncommitted, in conflict, or awaiting reconciliation. Preserving uncertainty prevents retries, plan recovery, and human intervention from producing mutually contradictory accounts of the same operation.

For each new tool, inspect the side-effect register. Are the resource and tenant explicit? Is the preview bound to the actual arguments? Does the idempotency key identify the original intent? Is the status query authoritative? Do retries share a budget? Is there a durable record of residual effects after failed compensation? Response text alone, without an object that can be read back, gives insufficient evidence of business completion. If cancellation follows commitment, hand off the actual effects before considering reversal.

Give [Ch13](ch13_action_traces_recovery.md) the original action, tool version, business key, events, resources, and verification outcomes for cross-step acceptance and recovery decisions. Convey durable event and recovery deduplication requirements to [Ch23](../part6/ch23_sessions_events_state.md) and align cancellation with [Ch24](../part6/ch24_streaming_interrupts.md). [Ch28](../part7/ch28_reliability_failure.md) extends fault coverage. [Ch29](../part7/ch29_security_safety_alignment.md) covers permissions and isolation of untrusted code. These responsibilities imply neither finalized interfaces nor completed integration acceptance.

### Key Terms

**Tab-12-05. Key terms and common distinctions.**

|Concept|Technical term|Meaning and common pitfalls|
|---|---|---|
|Observable change|side effect|A change to externally observable state. Even a read may create an audit or billing record|
|Repeat behavior|idempotency|Repeating the same request adds no intended business effect. Responses may differ in wording|
|Logical operation|business intent|One operation the user wants to occur, distinct from each network delivery|
|Intent identifier|idempotency key|A stable key identifying the same intent within the agreed scope and retention period|
|Insufficient evidence|unknown outcome|Current evidence cannot establish commitment. Failure has not been established either|
|Atomic scope|transaction boundary|The scope a particular storage system commits or rolls back as a unit|
|Corrective action|compensation|A later semantic correction to an already committed effect. The original world state may be unrecoverable|
|Resource allowance|retry budget|Explicit limits on writes, queries, time, and other resources|
|Stop request|cancellation|A request to halt subsequent work. Historical side effects remain|

### Five Review Questions

1. Why might an idempotent `DELETE` still count as irreversible? Discuss repeated effects and recoverability separately.
2. An endpoint supports idempotency keys but replays the first `500` for the same key. How should the executor respond? Why is switching keys unsafe?
3. A response is lost after commitment and a replica subsequently returns `404`. The designer proposes creating another ticket immediately. Identify the missing evidence and recommend the next step.
4. The control group achieved a unique effect for 5/5 intents, yet only 6/7 deliveries had known outcomes. What do the denominators measure? Can either result support a model success rate?
5. A user cancels a task while a request is in flight. What should Ch11, Ch12, Ch13, and the runtime each preserve or handle? When is compensation permissible?

### Practical Exercise: A Ticket Executor That Preserves Unknown Results

Start with the chapter’s 5 JSONL tasks and existing implementation. Keep the same business identity across attempts. Add a task in which the first query after a timeout returns unknown and the second finds a committed operation. Limit one confirmed nondelivery case to a single write attempt. Supply the revised inputs, execution commands, raw results, SQL acceptance script, and changes to the side-effect register. Retain a sample that remains unknown after budget exhaustion. Direct access to the test database must never be presented as query evidence available to the client.

Distinguish client returns from independent observations. The sample resolved by the second query should have exactly one ticket. The single-attempt sample whose first write was never sent should have none. A sample with persistent query failures may have one ticket while the client still reports unknown. Extensions include a third group using only idempotency keys without queries, or a test of concurrent conflicts under one key. Real HTTP and a sandbox for untrusted code are outside the basic exercise.

The 100 points cover stable intent and argument conflicts (20), authorization and input boundaries (15), queries and budgets (25), independent SQL evidence and raw results (25), and failures and limitations (15). Fabricated results, omitted unknown states, or a new key used to evade the original outcome invalidate the submission regardless of other scores.

### Instructor Reference Answers and Scoring Notes

Question 1. Idempotency concerns the intended effect of repeated requests. Deleting the same object twice adds no further deletion but cannot recover the data lost on the first call. Full credit requires separating the concepts without mapping HTTP methods directly to risk levels.

Question 2. Retain the original key and reconcile the business object, original request record, or trusted events. The same key may keep returning a cached error. Consider a new intent only once the original outcome is clear and fresh business authorization exists. Switching keys without verification can duplicate effects.[4], [5]

Question 3. Evidence is missing about query authority, the visibility window, and operation identity. A replica’s 404 cannot establish noncommitment. Preserve unknown and verify authoritatively under the original key or query again within budget. If the result remains unresolved, escalate to a human without immediately recreating the object.

Question 4. The 5 counts business intents and the 7 counts deliveries. The former tests effect uniqueness and the latter tests the certainty of client observations. These are local mechanism results for fixed fault inputs with no model calls. They cannot establish model capability or production probabilities.

Question 5. Ch11 supplies the versioned tool, arguments, and trusted authorization context. Ch12 stops further dispatches and verifies in-flight effects. Ch13 preserves acceptance criteria and recovery evidence. The runtime persists cancellation and event order. Compensation requires a business justification and authorization. Cancellation alone grants no general right to reverse actions.

Suggested implementation. Use `after_commit` and `query_failures=1` for the new task. Within two queries the executor should obtain unknown followed by committed. Set `Budget(max_writes=1)` for the single-write case, which ends as not_committed after `before_send`. Count business rows separately with SQL and retain the original JSON and command exit codes. Review the inputs and raw outputs alongside the submitted summary table. These are reference assertions, with no claim that anyone has completed the new exercise.

### Chapter Limitations

The Chinese source is an instructional draft. The fault-injecting transport is a deterministic mock. Persistent business writes, files, and fixed programs use local reference adapters. There are no actual model measurements or external production data. Input size and fault coverage cannot support inferences about production reliability. The experiments excluded real HTTP faults, process crashes or power loss, multiregion concurrency, actual TTL cleanup and production disaster recovery, a full Saga coordinator, and an untrusted-code sandbox. Key loss and mismatched backups were local injections only. A fixed logical clock cannot establish real latency bounds, and ordinary file replacement cannot establish cross-resource transactions.

The local proposal references the current Ch11 draft identifier `ticket.create@1.0 / ch11-v1`. Consumers have not validated the business outcome schema or key-based lookup capability. The A/F state, event, and cancellation semantics remain provisional. The draft lacks publication author details, uniform length calibration, independent review by D, and reproduction in a clean environment. Both figures use SVG. The chapter review log records these limitations. File presence and passing self-tests alone cannot establish G2 acceptance.

### References

[1] Fielding R T, Nottingham M, Reschke J. **HTTP Semantics**. RFC 9110, 2022. DOI: 10.17487/RFC9110. See §9.2.1–2, §10.2.3, and §15.3.3.

[2] Featonby M. **Making retries safe with idempotent APIs**. Amazon Builders’ Library. See caller request identity, ACID, semantic equivalence, late arrivals, and differing intents.

[3] Brooker M. **Timeouts, retries, and backoff with jitter**. AWS. The official redirect page gives 2019-12-05. See multilayer retries, local budgets, and jitter in the official documentation.

[4] Stripe. **Idempotent requests**. API Reference, continuously updated. See the official API v1 discussion of caching, parameter comparison, retention, and when execution begins.

[5] Stripe. **Advanced error handling**. Continuously updated official English documentation. See Network errors, Server errors, Idempotency, and Stripe-Should-Retry.

[6] Garcia-Molina H, Salem K. **Sagas**. Proceedings of ACM SIGMOD, 1987:249–259. DOI: 10.1145/38713.38742. See compensation and intermediate visibility on printed page 250 and Other Errors on pages 254–255. Sources include the DOI and a publicly available university scan.

[7] PostgreSQL Global Development Group. **PostgreSQL 18 Documentation: 13.2. Transaction Isolation**. See isolation levels and transaction retries after serialization failures in the official documentation.

[8] SQLite. **Atomic Commit In SQLite**. Continuously updated official documentation. See §1, §2, §3, and §9. The explanation here concerns rollback mode and cannot be read as WAL implementation details.

[9] Python Software Foundation. **subprocess — Subprocess management**. Official Python 3.11 documentation. The retrieved page displayed 3.11.18. See the run timeout and Security Considerations.

[10] SQLite. **Transaction**. See read and write transactions and IMMEDIATE in §2.1–2.2 and error handling within transactions in §3 of the official documentation.

[11] Python Software Foundation. **sqlite3 — DB-API 2.0 interface for SQLite databases**. Official Python 3.11 documentation. See Connection.backup, the connection context manager, and transaction control.

All original sources were opened and checked on 2026-11-02. The chapter’s `reference_library.md/.bib` and private reference directory retain local research copies, versions, download URLs, MIME types, SHA-256 hashes, and rights restrictions. The public documentation excludes third-party full texts. Online documentation changes, so check the applicable version again when integrating a real service.
