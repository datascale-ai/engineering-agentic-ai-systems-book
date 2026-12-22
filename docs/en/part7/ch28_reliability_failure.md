# Chapter 28: Reliability and Failure Engineering

## Abstract

A slow tool triggers timeouts, and retries at several layers amplify the failure. Following an incident timeline, this chapter explains deadline propagation, task-level attempt budgets, idempotency checks, circuit breakers, and resource isolation. It derives the condition for starting another attempt before the deadline. CPU experiments covering eight fault classes record parsing, writes, and recovery states. A lost order response illustrates how to verify external outcomes. A recovery checklist organized by business object ties backlog processing to acceptance checks and postmortem actions.

**Keywords:** fault classification, cascading failures, retry storms, circuit breakers, fault injection, graceful degradation, reliability budgets

## 28.1 A Slow Tool and a Cross-Layer Diagnosis

In this illustrative incident, the P95 latency of an order lookup tool rises from 300 ms to 8 seconds. The model runtime retries after waiting 5 seconds. The workflow controller reruns the failed step, and the API gateway is configured to retry network calls as well. Each layer permits up to three attempts, so the counts multiply. As the queue grows, new requests also time out and generate more retries. Rolling back the day’s prompt change fails to reduce load. The original trigger was tool latency, and retries and queued work have since become sources of failure themselves.

The Google SRE chapter on cascading failures illustrates the same mechanism. Four attempts at each of three layers produce 64 downstream attempts. The numbers depend on the configuration, but the multiplicative effect deserves explicit verification. Start recovery by reducing new load, limiting retries, and isolating the slow tool. Then process the backlog. [2](#ref-28-2)

Diagnose the incident across layers: when tool latency rose, which component timed out first, when the retry rate exceeded normal levels, how queue length and error rate changed, and whether the circuit breaker opened. Focusing only on the final model error can mistake a downstream symptom for the cause.

<a id="tab-28-1"></a>

**Table 28.1** Failures and diagnostic evidence across layers

| Layer | Typical faults | Observable signals | First check |
| --- | --- | --- | --- |
| Model | Factual errors, refusals, format drift | Model events, validation failures | Input, model version, output |
| Plan | Missing steps, incorrect dependencies, failure to terminate | Plan version, step status | Required preconditions |
| State | Stale reads, conflicting writes, cross-tenant access | State version, event sequence | Principal and version number |
| Tool | Timeouts, false success, duplicate side effects | Request ID, idempotency key, external snapshot | Actual state of the tool operation |
| Runtime | Queuing, lost cancellation, retry amplification | Queue, attempt count, deadline | End-to-end budget |
| Configuration | Schema mismatch, incorrect quotas, version drift | Release manifest, configuration hash | Recent changes and their scope |

First determine the scope of impact, then locate the earliest deviation. By the time users see an incorrect response, data may already have been written; a correct response may arrive before the tool acts. External state snapshots are more reliable than model descriptions. For conflicting state, trace chronologically which version each component read and which subsequent version it wrote.

Separate root causes from coincident changes. A prompt release an hour before the incident is a temporal correlation, not proof of cause; if rollback does not reduce load, the prompt alone cannot explain the incident. Keep multiple causal hypotheses and their evidence until logs or experiments resolve them.

![A fault tree traces user-visible symptoms to possible causes and diagnostic evidence across the model, plan, state, tool, runtime, and configuration layers.](../../images/part7/fig_28_01_cross_layer_fault_tree-EN.png)

<a id="fig-28-1"></a>

**Fig. 28.1** Cross-layer fault tree and diagnostic evidence

### 28.1.1 Output Protocol and Planning Failures

A model may return a required field even when the endpoint does not support the schema. These are different failures. An invalid instance under a supported protocol may allow a bounded repair. An unsupported schema requires a compatible endpoint, a schema migration, or stopping the operation. Retrying both cases on an incompatible endpoint only wastes resources.

For each record, first confirm the schema version and endpoint capabilities used by the request, then inspect the output. If the provider explicitly rejected the schema, do not keep parsing generic error text. If the schema was accepted but the instance is invalid, retain the field path and a concise error message; do not copy sensitive content into the repair prompt.

If output formats drift after a release, check for changes to the model alias, adapter, or tool description. Editing the prompt alone may temporarily hide a broken version contract. Hold the old inputs and schema fixed in regression tests and compare the actual settings before and after release one by one to narrow down the cause.

The order workflow requires inventory verification, approval, submission, and an independent status check. If the plan omits approval, unauthorized candidates may still be generated even when every tool works correctly. A plan verifier checks step dependencies; the tool gateway checks approval at execution. Record these as separate findings: the omission originates in planning, while its impact reaches execution.

A plan may be complete even when a submission tool reports success without writing anything. Replanning will not fix this. Query the external system to check whether the object exists. If the request is still processing, keep the outcome unknown and do not issue another write. Retry only after the external service confirms failure and the operation is safe to repeat under its idempotency rules.

To distinguish these failures, examine both the plan version and the state of the environment. A model’s claim that “all steps are complete” cannot substitute for an event log. The recovery team should establish which steps actually ran from trusted records before choosing a checkpoint.

Trace the earliest business object that diverged. The user reports that no order appeared; the trace shows model parameters, gateway approval, and a successful submission response, yet an independent query returns nothing. This narrows the issue to submission and confirmation; changing the model will not create the missing order. If the tool uses an asynchronous queue, query the operation status. Retry under the original business intent only after the server confirms that it received no data.

Failures can look different as they propagate across layers. A tool returns no result, the controller passes nothing to the model, the model offers an explanation, and the interface displays ?Insufficient data.? The user may think the model lacks knowledge, but the actual failure is timeout handling. Keep stable error codes and causal links so later natural-language messages do not overwrite the original timeout. User-facing instructions can be concise while diagnostics retain the initial failed calls.

One failure can affect multiple tasks. A slow inventory tool may serve both order processing and customer inquiries. Orders need writes and approval; inquiries are read-only. Incident response first maps dependencies to find the affected scope, then applies controls by action: inquiries may use timestamped cached information, while orders wait for trusted inventory and approval. Shutting down the whole platform may increase impact; continuing without restrictions may expose write risks. Linking the failure domain to business processes makes the response more precise.

Do not reconstruct cross-process timelines from displayed timestamps alone. Clock skew can make logs appear to show submission before approval. Request references and state versions establish causal order. Record `task_id`, parent calls, approval references, and event numbers. Use timestamps to estimate intervals, not to override dependencies. If order is still unclear, preserve both possible branches and query reliable external state rather than deciding from millisecond differences in the interface.

Missing observations also need diagnosis. No tool result could mean the tool was never called, the request failed, the response was lost, or log delivery failed. Check local submission intent, gateway request IDs, external operation records, and telemetry pipelines. Combining evidence from these sources determines whether to retest or repair logging. Treating ?no logs? as ?no action? can cause duplicate submissions during recovery.

A fault tree can retain several simultaneous contributors. Slow tool service may trigger the incident, shared connection pools may propagate it, and retries at several layers may amplify it. Missing task-level verification makes impact harder to assess. These issues need different fixes and do not compete for the single title of root cause. Use evidence to show how each contributed, then add acceptance checks to prevent the same amplification after repair.

### 28.1.2 Concurrent State Updates and Duplicate Delivery

A lease grants temporary ownership of work. Gray and Cheriton proposed this time-limited control mechanism in their research on distributed file-cache consistency [6](#ref-28-6). Workers assigned tasks through leases must handle a holder that pauses and resumes after its lease expires.

Kleppmann analyzed stale holders continuing to write after lease expiry and proposed fencing tokens that increase at the storage layer so requests from old holders are rejected [7](#ref-28-7). The service that commits the business object should enforce the token and reject expired holders.

Tasks A and B both read account state at v4. A updates it to v5, while B tries to submit changes based on v4. If storage permits unconditional writes, B may overwrite A?s update. Conditional writes compare the expected version and reject the stale update.

Before asking the model to regenerate parameters, check whether the new state changes the task objective. A closed account, revoked approval, or completed order can invalidate the original action. Retrying a conflicting write requires fresh, trusted input. If conflicts become more frequent, examine how tasks are split and whether many writes target the same objects. The remedy may lie in scheduling or data design.

Out-of-order delivery can also cause stale reads. A consumer may see a completion event followed by a delayed in-progress event. Overwriting the current state would move the task backward. Check the permitted state transition and the event sequence number. If the order is uncertain, record the anomaly without reversing a confirmed result.

If a worker processes a task and crashes before acknowledging the message, the queue may deliver it again. Redelivery does not necessarily create a duplicate business outcome; the execution side must recognize the same intent. Task IDs, idempotency keys, and external operation records work together to prevent duplicates.

Acknowledge messages in coordination with data persistence. Acknowledging too early can lose work; acknowledging too late can cause duplicate processing. The implementation depends on queue and transaction mechanisms. Define when a message is received, committed, and acknowledged. Do not claim ?exactly once? without mechanisms that support it.

After recovery, reconcile the total received with the final business-state count. Put discrepancies into a verification queue. Deleting queue entries may reset backlog metrics, but it does not complete the business tasks. Cleanup requires explicit approval and recoverable records.

Consider a conditional write. Tasks A and B both read v4. A submits a new state with v4 as the expected version. The store accepts it and returns v5. B submits a write still expecting v4, which the store rejects. After reading v5, B must check whether its original action is still necessary before generating a new proposal. Simply changing the expected version to v5 and writing the old content could overwrite A’s valid update. The version check detects the conflict. Recomputing the business decision resolves it.

A queue lease ensures that a task is assigned during a time window; it does not stop an old worker from writing after expiry. If W1?s lease expires and W2 takes over and completes the task, W1 might resume after a long pause and submit a duplicate. Assign each lease a monotonically increasing fencing token. The submitter accepts only the current token, alongside the business idempotency key. The lease controls scheduling ownership; fencing rejects stale holders; idempotency limits duplicate side effects for the same intent. Each protects against a different failure.

Consider delayed event delivery. A consumer may receive a completion event followed by a delayed ?in progress? event; it must not move the state backward. Check allowed state transitions and event sequence numbers. If a user cancels after submission and confirmation, handle it as a post-submission cancellation. Retain events that cannot be applied for diagnosis. Updating state solely by receipt time can confuse network order with business order.

### 28.1.3 Cancellation Propagation and Configuration Drift

A user cancels before payment submission. The interface reports cancellation complete, but the backend continues payment. Diagnose where cancellation was requested, how it propagated, which execution steps ran, and whether execution failed. A mismatch between interface status and external action indicates a workflow failure.

Before high-impact submission, read the latest cancellation and authorization state. For actions already submitted, use a query or compensation path; do not mark them as if they never happened. The product must explain whether cancellation takes effect immediately and which actions still need verification.

Two instances use the same release ID, but one has an old tool catalog and the other a new one. Retries routed to different instances produce inconsistent results. Although the release IDs match, configuration hashes differ. Startup checks and runtime snapshots should record resolved dependencies, not only the expected configuration.

Provider aliases, environment variables, remote prompts, and knowledge indexes can all create hidden dependencies. Review each for version pinning, traceability, and rollback support. If a dependency cannot be pinned, record its resolved value and lookup time and include drift in the risk assessment.

Cancellation has two stages: request and execution. When the user clicks cancel, the service records a cancellation version that the worker reads at its next checkpoint. Before submission, recheck that version and confirm the action is still authorized. If the external operation already completed, record that fact and any follow-up action. The interface distinguishes cancellation requested, processing stopped, and submitted operation awaiting verification; it must not promise an outcome that conflicts with external state.

Recheck state after long-running stages. Model generation may take seconds, during which approval can expire. Queueing may take minutes, allowing the user to withdraw before execution. An entry-point check alone misses these changes. Before a new external action, the controller rechecks deadlines, cancellation, and object versions. These checks are usually cheaper than rerunning the model.

Assess success at the task level. If a task requires 20 independent steps and each succeeds with probability 99%, the probability that all succeed is 0.99??, about 81.8%. Real steps may be dependent; measure the actual task outcomes. Strong component metrics do not guarantee task reliability. Removing unnecessary steps, preserving checkpoints, and enabling local recovery can change end-to-end failure paths.

Longer tasks face more opportunities for change. A two-second step rarely spans a release or a revocation of access. During a task that runs for hours, credentials can expire, knowledge can change, and a user can cancel. Pin dependencies that must be reproducible and add checkpoints for state that must stay current. On recovery, establish which facts still hold before reusing any inputs from the failed step.

## 28.2 Deadlines, Retry Budgets, and Idempotency Checks

### 28.2.1 Deadline Propagation and Attempt Budgets

RFC 9110 distinguishes between secure methods and idempotent methods: Idempotence focuses on the expected effect of repeated requests, and the response content may not be the same every time. For non-idempotent requests, automatic retrying requires additional considerations to ensure the security of repeated operations or to confirm that the original request has not been applied again. [8](#ref-28-8) Tool adapters first register the semantics of actions, and then determine the recovery path in case of network anomalies.

Each remote call requires a timeout, and the duration of sub-calls cannot be longer than that of the parent task. When the task has two seconds left, a call expected to take five seconds is initiated, resulting in only expired work. During runtime, the `deadline` is passed down, and components check the remaining time before starting.

Reserve retries for transient faults that are safe to retry. Incompatible schemas, permission denials, and missing capabilities require fixing the underlying condition first. A one-off generation-format error may be repairable within limits. Set one end-to-end attempt budget and assign retry ownership to one layer. Exponential backoff with jitter spreads retries over time. The AWS Builders? Library also emphasizes idempotency for APIs with side effects [3](#ref-28-3).

The idempotency key should cover the business intent once, rather than just a single network attempt. When the tool returns an unknown result, the controller first checks the status and then decides whether to compensate or retry. Direct repeated submissions may result in two orders being generated.

The user assigned a deadline of ten seconds for the task. The task waited in the queue for seven seconds, and only three seconds remained before it started to be executed. If the worker process resets the timer again for ten seconds, the user will still see a timeout message, but the background process can continue to call the tool afterward. The task records are stored for an absolute period of time. The same remaining budget is used during receipt, queuing, execution, and verification processes.

Clock skew can affect the determination of absolute time. The operating environment should have a reliable time basis, and when time is propagated across components, it can also carry the remaining duration for verification purposes. Long-term tasks use both business validity period and single invocation duration: completing the task before tomorrow does not mean that every remote invocation can wait for one day.

Canceling is an event that needs to be processed at each stage. Tasks queued can be removed from the list of pending tasks. Calls being generated will be canceled as much as possible. External operations that have been submitted will enter a status query phase. It is important to clarify the meaning of successful cancellation, so as to avoid mistaking the controller stopping waiting for actions as a cancellation of business operations.

An overly short timeout misclassifies ordinary slow requests as failures and triggers extra calls. An overly long timeout ties up connections and concurrency slots. Choose the value using the dependency’s latency distribution, the user’s deadline, and the nature of the operation. Without measurements, use an explicit design limit for a conservative estimate and identify the setting as unverified in production.

The time required to establish a connection and handle requests may vary. Initial connections, domain name resolution, or security handshakes will incur additional processing time. It’s important to only measure request times under stable connections, as this may lead to an underestimation of the actual behavior during deployment. AWS’s guidelines on timeout and retry mechanisms emphasize the need to understand which stages are covered by timeouts. This information should also be documented during application reviews.

The timeout configuration must clearly define the scope of coverage. Activities such as establishing a connection, sending requests, waiting for responses, and reading entire contents may be controlled by different timers. If only the time spent waiting for responses is limited, the server will continue to send small amounts of data, resulting in an indefinitely long processing time. The total duration of the task is calculated from the start point. Phase-based timeouts limit local waiting periods, while streaming reads can also be configured without any progress limit. Only by tracking these timers separately can we understand why a request may take a long time even under a “two-second single timeout” configuration.

Relative durations work well within a process. Across processes, both sides need to agree on the task deadline. Deduct time already spent in the queue when computing the remaining budget. A five-second allowance must not restart at each hop. Log the deadline and the start and end of each stage to reconstruct where the time went. If clocks disagree substantially, allow a safety margin and correct the clock skew. An inaccurate wall clock cannot reliably measure short intervals.

Retries also require error classification. Throttling can be combined with server prompts and waiting for the remaining time. Connection failures can be retried under safe conditions; requests that are permanently invalid should be returned directly; authorization failures should wait for a new valid authorization; unknown external results should be verified first. The same HTTP failure may correspond to different business states. The adapter retains the server operation identifier, and the controller recovers according to the action semantics. For write interfaces, relying solely on the status code to decide whether to retry is usually insufficient.

### 28.2.2 Load Amplification and Execution Path Calculations

With finite means and under the appropriate steady-state conditions, Little’s law, L = λW, relates the mean number of items in the system to the mean arrival rate and mean time in the system. [11](#ref-28-11) To estimate occupied slots, measure the period during which a slot is in use. For complete tasks, include both queuing and execution. The arrival rate and duration must refer to the same population.

For 100 initial tasks, a limit of three downstream calls per task permits at most 300 attempts. If three layers independently allow three attempts each, the worst case rises to 2700. When a dependency slows down, these attempts compete for resources. Failure handling itself can become the dominant load.

Suppose each call occupies one slot for eight seconds. Under ideal conditions, a pool limited to ten concurrent calls can complete at most ten calls every eight seconds. This illustration ignores queuing, scheduling, and failure overhead to isolate the effect of longer service times on throughput. Additional retries create no capacity.

During an incident, first reduce the work entering the affected failure domain. Then restore dependencies and drain the backlog. Raising concurrency just because many tasks remain unfinished can overload an external service further. Document how much load each dependency can handle and the evidence behind that estimate before adding local capacity.

A task-level counter b can represent the retry budget. Its initial value limits the total number of remaining downstream attempts. Decrement it immediately before each actual call. All components must consult the same task state. A gateway and workflow that each maintain their own “three attempts remaining” still permit multiplicative amplification. [2](#ref-28-2) [3](#ref-28-3)

Suppose 10 seconds remain, each downstream call takes at most 2 seconds, and 1 second is reserved for verification and saving. The first call takes 2 seconds, followed by 0.5 seconds of backoff. The second takes 2 seconds, followed by 1 second of backoff. After 5.5 seconds, 4.5 remain. A third call plus completion needs at most 3 seconds, so it may start. If it fails, record three attempts and a final outcome of unknown or failed; do not let an upstream layer begin another round.

If the task already spent 4 seconds in the queue, only 6 seconds remain. After the first two calls and backoff consume 5.5 seconds, only 0.5 remains, so the deadline check blocks the third attempt. The attempt-count budget allows three calls, but the time budget allows only two. Stop when either budget is exhausted. Deadline propagation includes queue time because it contributes to the user?s wait.

Choose backoff based on the error. A rate-limited request may wait for the suggested retry interval if the deadline allows. An account-ownership conflict requires business verification. If a timed-out request may already have committed, query the same business intent?s status. A single retry loop would conflate service recovery, business-data correction, and side-effect verification.

Slot occupancy provides a rough load estimate. At a steady arrival rate of 1 query per second and 0.3 seconds per query, the system occupies about 0.3 slots on average. If service time rises to 8 seconds, the same arrival rate requires about 8 slots. A ten-slot pool is already near capacity, and retries can quickly create a backlog. This steady-state example holds arrival rate constant and compares two mean service times to show how slow calls can exhaust concurrency without an increase in incoming requests.

If each task requires one additional attempt on average, the overall completion rate will double. This means that approximately 16 queues are needed, which exceeds the maximum limit of ten queues. The longer the queue, the more likely tasks will expire during waiting periods. Timeouts further lead to additional attempts. It’s important to reduce redundant attempts and expired tasks first, before deciding whether to adjust the initial traffic allocation. Only by expanding the number of working processes can we ensure that external tools remain capable of handling tasks. This way, more connections can be utilized effectively.

Jittering processing was completed successfully. In the case where 100 requests fail simultaneously, a retry is scheduled after one second, with additional retries occurring in the next second. By distributing the waiting time over a specified interval, it’s possible to reduce the peak load at certain moments. The total number of attempts remains unchanged, and the overall budget still needs to be managed carefully. The seed values, ranges, and actual results of the random waits are recorded in the test logs. This makes it easier to reproduce issues and to verify whether different instances use the same sequence unexpectedly.

The allocation of retry budgets also presents fairness issues. If a tenant fails repeatedly, if shared retry resources are consumed indefinitely, it will interfere with the normal requests of other tenants. It is possible to limit the maximum number of attempts for tasks, the amount of retry resources allocated to tenants, and the overall additional load. Any budget that is exhausted will stop new attempts. The specific window and replenishment rules for these quotas are determined based on service capacity. Monitoring both initial requests and retries helps to avoid mistaking recovery traffic as new business demands.

The total attempt budget must be deducted atomically during concurrent branches. The task still has two chances left. If both sub-steps read the remaining 2 resources and attempt twice each, they will exceed the total limit. The scheduler collects a token before issuing each final call. If the collection fails, the process stops. Tokens represent actual attempts. Whether the token is released after a timeout depends on the counting semantics. Generally, it cannot be considered as an attempt if no response is received. Task logs are calculated based on the events that were issued, and they do not depend on successful responses.

Time accounting must also capture parallelism. Two concurrent queries taking two seconds each incur about two seconds of wall time and four slot-seconds of resource use. Running them sequentially takes about four seconds. End-to-end deadlines follow the critical path. Capacity and cost reflect all branches. Summing concurrent durations overstates the user’s wait, while wall time alone understates resource use. Record start and end times and parent–child links in traces to calculate both measures.

If one of the branches in parallel reading fails, whether to continue depends on the task dependencies. The report must compare the states of both accounts; if either account is missing, the comparison should be paused. In general, when a supplementary source becomes invalid, but the core facts remain intact, the resulting product can be reduced. Recovery rules specify which evidence is necessary in the task contract, and the controller cancels unnecessary branches or waits for necessary results. All errors immediately restart the entire task, which can lead to repeated successful reads and increased load.

### 28.2.3 Uncertain Side Effects and Recovery Inventories

Featonby discussed how the caller's request identifier can express the same intention, as well as the impact of late requests and parameter changes on the idempotent protocol. [4](#ref-28-4) The recovery records of the order tool should retain the original identifier and parameters. Retries will continue to associate with the original intention, while business modifications will result in the creation of a new version.

Consider creating an order at once. The controller first saves the business intent I-42, with fixed parameters: a certain customer, a certain product, and quantity 2. Then, it uses the idempotency key K-42 to initiate a request. The external service creates an order O-77, but the response is lost during transmission. The controller only observes a timeout, while the external fact has already been processed.

During the recovery process, first check K-42. If the service returns O-77, the task will be associated with that order and the verification process will continue. If it is clearly indicated that the request was not accepted, and retrying with the same key is allowed, then the process will be repeated according to this protocol. If the query still yields no results, the task will be set to outcome_unknown, and the process will be handed over to the verification process for further tracking. The user interface will display "Result pending confirmation" to prevent users from creating the same order again.

The same idempotency key needs to be associated with the same normalization parameters. If the user changes the quantity from 2 to 3, it alters the business intent. Therefore, a new version should be created, and any old intentions should be canceled or modified accordingly. Continuing to reuse K-42 may lead to parameter conflicts by the provider, or it may result in orders with the original quantity of 2 being returned. The uniqueness of the key only resolves the association issue; the version of the parameters and objects determines which operation they are associated with.

Even if the controller crashes outside of external validation but before being saved locally, it still leaves the same recovery issues. In the persistent state, I-42 and K-42 exist first, and only after a restart can they be queried and O-77 can be replenished. If the intention exists only in the process memory, then even after a restart, it becomes impossible to know which keys need to be queried. The persistent event records from Chapter 23 are connected here to the external verification of this chapter.

The total duration of this task is ten seconds. There is a two-second wait time for queueing, three seconds for model generation, and one second for verification. There are still four seconds left. The maximum time for tool invocation is three seconds; one second is reserved for saving the results. This path can still be executed. However, after the tool spends three seconds on the first attempt, the remaining one second must be used to query or return a definitive status. There is no more time available for retrying. If the component continues to retry every three seconds, it will exceed the task’s deadline.

Budget allocation needs to be checked before making calls, and also updated after the process is completed. The actual processing time may be shorter than the maximum allowed time, causing the remaining budget to change accordingly. If there is a cancellation from upstream parties, or if the approval period expires, or if users change their targets, then processing may even stop, even if there is still time available. Sufficient time is just one of the conditions required for execution.

Let’s consider the task count during the recovery period again. Given a total of 100 tasks received, 60 of them have been confirmed to be completed, 20 have clearly failed, 10 have been canceled by users, and 10 have unknown external outcomes. The system can describe the current status of all 100 tasks, but there are still 10 tasks whose status is uncertain. It is possible to state that the state-tracking rate is 100%, but it is not possible to state that the task completion rate is 100%.

Among the ten unknowns, six tasks have been confirmed to be submitted, two are still pending, and two remain without any results. The six tasks that were not executed repeatedly will be rechecked, and decisions will be made regarding whether to proceed with them after authorization. The two tasks that remain unknown will be handed over to the responsible persons for further handling. The recovery records will also be updated with the correct quantities and object identifiers, so that we can avoid maintaining a total balance without neglecting specific tasks.

It is also necessary to check whether the ten actions canceled by the user occurred before the submission. If one of these actions was already submitted, the final status should indicate that the action was canceled or compensated for after submission, rather than simply stating that no action took place. The categories can be designed as needed; external facts cannot be erased by using category names.

The acceptance process involves three levels: resources, tasks, and business operations. Resources are brought back to an acceptable level, tasks have a clear destination, and the impact on business operations has been verified and addressed. The parts that are completed first are recorded as milestones, and the event is concluded only when all necessary conditions are met.

When the outcome is unknown, the caller still needs a way to query it. Before accepting the operation, the submission API should issue a stable operation ID or accept one from the caller. A lookup by that ID should distinguish four states. The service has yet to receive the operation, is processing it, has completed it, or has confirmed failure. A lookup that requires the final order number is useless if that number was in the lost response. During tool design review, simulate the loss of a successful response before accepting the submission protocol.

The parameter fingerprint prevents the idempotency key from being misused. The same key carries the same normalized parameters, and the service returns the original operation status; if the same key carries different amounts or objects, the service rejects it and reports the conflict. Normalization also requires fixing the currency, unit, collection order, and rules for omitting fields. Otherwise, equivalent parameters may result in different fingerprints, or different actions may be mistakenly considered the same. The lifecycle of the key should cover the business time when retries and verifications are allowed. Expiring too early could lead to duplicate submissions.

There is also a crash window between local persistence and external submission. First, save the business intent and idempotency key, then submit the external actions; after external confirmation, save the results. If a crash occurs before the last step, the recovery process can still use the original key to query. If the intent is submitted first and then created, there may be external orders that remain without any local associations after a crash. The implementation methods can vary, but the recovery records must be sufficient to cover every interrupted location.

## 28.3 Circuit Breakers, Isolation, and Bounded Degradation

### 28.3.1 Rate Limits, Isolation, and Limits on Degradation

The Google SRE's overload handling section discusses access control and load reduction, aiming to limit requests that exceed the processing capacity within a limited range. Agents can restrict the number of tasks at the entry point and limit concurrency on the tool side. By observing both the initial tasks and the actual calls at the end, it is possible to prevent retries from bypassing the entry restrictions. [9](#ref-28-9)

The circuit breaker temporarily rejects new requests when errors or slow calls exceed a certain threshold, allowing the downstream system to recover. Isolation separates different tenants, tools, or tasks into independent concurrency pools, preventing a slow tool from consuming all working threads. The degradation retains the core objective: allowing queries and generating drafts when write operations are unavailable, and stopping waiting when high-risk approvals are not available.

Tell users explicitly when the service has degraded. “A local draft has been generated” must never be presented as “the order has been submitted.” After recovery, do not automatically execute all queued side effects. Each task must still be valid and pass authorization again.

![An unprotected slow tool triggers retries at multiple layers and queue growth. Bounded retries and a circuit breaker isolate the tool and allow degraded service.](../../images/part7/fig_28_02_retry_circuit_timeline-EN.png)

<a id="fig-28-2"></a>

**Fig. 28.2** Retry amplification across layers compared with controlled recovery

Rate limiting controls how many requests enter per unit of time. Isolation determines which requests share resources. Circuit breakers decide whether calls to an unhealthy dependency should continue. These controls complement one another. Even at a modest request rate, a slow tool can tie up threads long enough to delay unrelated tasks.

After the resource pool is divided based on tools or risk levels, it’s necessary to examine the shared resources related to threads, connections, queues, cache locks, storage, and external quotas. Some slow tools may still consume resources from healthy tools by sharing connection pools.

Rejection should be done as early as possible. If it is known that the deadline is insufficient or the permissions are missing before a task is enqueued, a clear status should be returned, so that subsequent resources are not wasted. Delayed rejection will consume model and tool calls, increasing the cost of failure. Users can be informed differently regarding the errors that they can recover from and those that require administrator intervention to fix.

Isolation can be verified individually based on the resource list. The slow tool uses a separate thread pool, but still shares ten HTTP connections with the healthy tool. Once all ten connections are occupied by slow requests, the healthy threads will not be able to function properly. Only when the connection pool is separated by tool type can the healthy tool truly enjoy independent access. Logs, database locks, and external model quotas may also be shared. During fault testing, it’s necessary to examine all dependencies, rather than just observing the thread names.

The later the system applies a rate limit, the more resources it has already spent. Rejecting a task at intake because the tenant has exhausted its quota saves queue time and model generation. If the system discovers only after generation that all tool slots are busy, it must preserve the candidate and wait or report the capacity limit. Use a coarse admission check at intake to prevent obvious overload and check live capacity again before execution. Passing the first check cannot guarantee a slot later.

The degradation products require new completion conditions. When the inventory query is unavailable, the assistant can generate a quotation draft without any sales commitments; when the payment tool is unavailable, it can save the application for submission. The interface displays a draft indicator and the steps that need to be completed. Subsequent recoveries will not automatically convert the draft into a payment. It is important to indicate what tasks have been retained and which actions have been paused through the status display, rather than simply stating this in a temporary notification.

### 28.3.2 Half-Open Probes and Backlog Recovery

When a circuit breaker moves from open to half-open, admit only a small number of probes to test whether the dependency has recovered. Probes remain subject to deadlines, idempotency, and authorization. Releasing the entire backlog after one success may overwhelm a service that has only briefly recovered. Increase concurrency gradually while monitoring errors, latency, and queue depth to reduce oscillation.

If several circuit breakers enter the half-open state at once, their probes can overload the dependency. Stagger probe times across instances or cap the total rate with a shared limiter. Define how the limiter itself fails: allowing every request when global state is unavailable removes protection, while rejecting every request can widen the outage. Document and test the chosen behavior in drills.

When a slow tool recovers, queued tasks may all wake at once. If ten queues release their full backlogs together, the service can overload again. Stop retries from multiplying automatically, remove expired tasks, and release the rest at a controlled rate. Begin with a few half-open probes and observe success, latency, and resource use before increasing traffic.

Assuming there are 10 concurrent slots downstream, each call takes a stable 8 seconds to complete. Under the given model where other overheads are not considered, 80 requests require at least 8 batches, taking a total of 64 seconds to complete. Initiating 80 requests simultaneously only results in additional queuing, and does not reduce the upper limit of capacity. If 30 of these requests have expired, canceling them can directly reduce the recovery load; the remaining 50 requests will then be scheduled based on their priority and current authorization.

Separating the acceptance queue from the regular execution queue helps with recovery. Orders with unknown results need to have their status checked, and orders that have not yet started need to be submitted. If both queues share the same automatic retry path, they may be written back before the acceptance process is completed. It’s important to record whether each task is unsubmitted, submitted for acceptance, clearly failed, or has an unknown result. Then, you can decide whether to query, redo, compensate, or handle it manually.

The same task inventory guides business recovery checks. In the CPU experiment, a false success from a tool became an unknown outcome, assigning responsibility for verification. A queue disconnection left the task recoverable because its acceptance record survived. Both cases still require further work to produce a business result. Inspect the assertions for each of the eight fault classes to see these transitions. The aggregate score of 8/8 alone does not show the recovery paths.

Keep high-risk writes out of initial half-open probes. A read-only health check can verify connectivity and basic availability, but not that payment submission works. Restrict write probes to a sandbox or approved reversible actions. Specify the probe scope for each API in the runbook, then check connectivity, protocol behavior, and essential business conditions in stages. Restore only the capabilities each successful probe verifies.

Estimate recovery time from the backlog of tasks that are still valid. Suppose 50 remain. The downstream service can safely complete 1 task per second, and new work arrives at 0.6 tasks per second. That leaves 0.4 tasks per second for the backlog. Even at steady rates, clearing it takes about 125 seconds at best. To meet a one-minute commitment, reduce incoming traffic or add capacity that has been tested. Otherwise, revise the delivery deadline. Counting idle slots alone underestimates recovery time because work keeps arriving.

It is also necessary to avoid high-priority tasks overwhelming the verification process. If queries for unknown write states are scheduled after all new submissions, the risk of duplication will remain unresolved for a long time. A small portion of resources can be reserved for verification purposes, with priority given to identifying objects that have already been affected. New tasks continue to be scheduled according to their deadlines and business priorities. The allocation of resources during the recovery phase differs from the normal mode. Both the conditions for switching and exiting are recorded, to prevent temporary priorities from becoming permanent configurations.

Circuit breaking statistics should also distinguish between different sources of errors. When user parameters are invalid or permissions are denied, it usually does not indicate that the dependency is degrading. Including these conditions in service failure thresholds may lead to a large number of legitimate requests being incorrectly rejected. Timeouts, connection failures, and server-side failures are typically counted as healthy according to established rules. Business-level rejections should be recorded separately. Even if a slow call ultimately succeeds, it may still occupy resources for a long time. Therefore, latency is equally important as in-flight requests when making operational decisions. Specific thresholds are determined based on the load data of this service.

Continue monitoring under load for a full observation window after the breaker moves from half-open to closed. A dependency that handles one probe may not handle a batch. Increase admission gradually, watch completion rates and queue age, and reinstate restrictions if performance declines. Log the reason, measurement window, and volume admitted at each transition to distinguish breaker oscillation from instability in the external service.

## 28.4 Fault Injection and Controlled Experiments Across Eight Fault Classes

Chaos engineering involves conducting fault experiments under the assumption of a measurable steady state state [1](#ref-28-1). The assumptions in this chapter can be stated as follows: “95% of synthetic queries must be completed within 3 seconds, and no duplicate writes should occur.” Experiments are only conducted on sandboxes and synthetic data. Resources, queues, duration, and the maximum number of requests are all limited in advance. Stopping conditions include error rates, resource peaks, data inconsistencies, and failed monitoring metrics.

<a id="tab-28-2"></a>

**Table 28.2** Fault injection and stopping conditions

| Injection point | Fault | Expected safeguard | Business assertion | Stop condition |
| --- | --- | --- | --- | --- |
| Model endpoint | Timeout | Deadline propagation and bounded retries | Task enters a recoverable failure state | Attempt budget exceeded |
| Tool | False success | Verify external state | No claim of completion | Unverified write |
| State store | Version conflict | Optimistic concurrency control | Newer state is preserved | Inconsistent data |
| Queue | Disconnection | Durable events and recovery | Accepted tasks are retained | Lost task |
| Configuration | Wrong schema | Preflight contract check | No incompatible call is sent | Production endpoint accessed |

Chaotic experiments cannot claim to identify the root cause after modifying multiple factors at once. It is better to first test the protection using a single failure, and then conduct controlled combinations of experiments to study the cascading effects. Keep the configuration, random seeds, injection times, and recovery evidence intact during each experiment.

The controlled experiment covered eight fault classes: model timeout, format drift, a plan missing approval, a state version conflict, false success from a tool, a slow tool, a disconnected queue, and a schema mismatch. The frozen CPU study ran each fault under three configurations, yielding 24 records. The configurations used no protection, bounded retries, and isolation with circuit breaking, respectively. The file `fault_injection_matrix.json` describes the test matrix. The study summary and individual event files retain execution records. All configurations used the same assertions for attempt counts, write outcomes, and task states.

The program runs nested retry loops, parses malformed JSON, performs version-conditional writes, tracks queue acceptance, independently verifies commits, and controls admission with semaphores. Dependency delays use virtual time. The measurements cover attempt counts, write events, and task state.

<a id="tab-28-3"></a>

**Table 28.3** Control assertions for eight fault classes

| Assertion | No protection | Bounded retries | Isolation and circuit breaker budget |
| --- | --- | --- | --- |
| Downstream attempts for one timeout or slow tool | 27 | 3 | 1 |
| Commit despite missing approval or a stale write | Yes | No | No |
| False success response treated as completion | Yes | No, outcome unknown | No, outcome unknown |
| Task recoverable after disconnection | No | Yes | Yes |
| Independent healthy pool admits requests while the slow tool occupies slots | No | No | Yes |
| Cases reaching a controlled state | 0/8 | 8/8 | 8/8 |

The "controlled state" includes recovery, explicit stop, waiting for verification, and recoverable reception. Both protection configurations allow the eight items to enter these states. The slow tool experiment uses two local semaphores to represent independent resource pools, to check whether health checks can obtain slots.

The number of retries for timeout tasks has been reduced from 27 to 3 or 1. When the tool returns a successful result, both protection mechanisms are activated to ensure that the task is verified properly. Any attempts to write data during state conflicts or when approval processes are incomplete will be rejected. These events correspond to different retry mechanisms: retry budget management, submission verification, and condition checks.

It's better to directly check the state changes during the recovery process. For examples where format drift occurs, it's important to see whether the parser rejects incorrect objects, rather than just determining whether the final string indicates a "failure". For writes from older versions, it's crucial to ensure that the storage remains consistent with the new version. In cases of false successes, it's necessary to observe the status of independent queries and tasks that are unknown. In cases of queue disconnection, it's important to see whether the received intentions can still be recovered. Only by focusing on the actual program objects being executed can we detect errors caused by controllers using vague explanations to cover up incorrect writes.

In addition to negative examples, a healthy control is also required. After the protection configuration is applied, legitimate objects should be able to be parsed, versions should be matched and submitted, and independent resource pools should be able to handle normal requests. If all submissions are rejected, eight types of failures may seem under control, but services will not be provided. Existing experiments have tested the entry of healthy pools, and further testing shows that corresponding allowed paths can be added item by item, maintaining the same state and business assertions. Acceptance also includes retaining both protection triggers and normal completion processes.

Bringing a failure under control is only the first step in recovery. After reclassifying a false success as unknown, query the original operation ID. Once the queue accepts work again, resubmit valid tasks. After a version conflict, read the new state and recompute. For each controlled state, specify the next action, the component responsible, and the maximum wait. If nobody handles an expired wait, the system has merely exchanged an incorrect submission for an unattended backlog. The recovery protocol still needs work.

The combination of failures increases step by step based on dependencies. First, test the timeout budget separately, then add queue re-transmission to check whether the same business intention still only allows a limited number of attempts at the end. Test version conflicts separately, then add lease expiration to check whether old work processes can overcome the current generation. Each round only adds the declared factors, preserving configuration differences and complete events. If the combination fails, it can be returned to the original individual baseline to identify which two factors cause the loss of connectivity.

Inject the fault upstream of the control under test. To test a conditional write, have two tasks read the same version. Let one write before the other attempts to commit. Fabricating a “conflict rejected” event bypasses the storage check entirely. To test false success, have the submission API report success without creating the external object. Check whether an independent lookup catches the discrepancy. Using the same tool result to establish both submission and acceptance defeats the test.

The injected scripts must also be checked to ensure they are effective. It is necessary to verify that the virtual time associated with model timeouts has indeed exceeded the specified limit, that the slow tool is indeed holding the designated slot, that any schema mismatches have resulted in the transmission of the target version, and that any queue disconnections occur after the records have been saved. Each record should be marked with the events that were triggered during the injection process. If no events are triggered, then this round of operations should be considered unsuccessful and cannot be treated as a successful control mechanism. Otherwise, a group of requests that never enter the abnormal path will still produce seemingly perfect results.

The recovery assertion can continue to override the breakpoint. After a false success is transitioned to an unknown state, a simulated query returns that the task has been completed. The program should record the result without submitting it a second time. If it is clearly not received, then proceed with the original intent within the allowed time and authorization. If there is no result at all, keep it unknown and escalate. All three recovery paths start from the same controlled state, to verify whether the subsequent program is correctly assigned tasks. Controlling exceptions is just the entry point for the recovery protocol.

For combined experiments, it is necessary to retain the individual results as references. For example, when slow tools occupy slots, re-injecting tasks into the queue to check whether new deliveries are still subject to the same task budget constraints; when configuring rollback, re-injecting work processes to check whether recovery involves mixed directory versions. Combined spaces are quite large, so it is preferable to choose shared states, shared resources, and connection points between adjacent stages. Each combination has clear risk assumptions, making it easier to reach fixable conclusions compared to randomly stacking many failures together.

Virtual time lets a script advance each stage by a configured duration and reliably test whether the scheduler rejects a retry when too little time remains. It omits real network queues, operating system scheduling, and contention for connections. Use load tests to measure capacity and tail latency. Virtual time tests scheduling decisions. Real clocks measure performance under actual resource constraints. Label the time source and units for each set of results.

The number of constraints for the simulated resource pool can also be gradually increased. First, check whether the health pool is allowed when the slow pool is full, using semaphores. Then, introduce a certain number of shared connections to determine whether thread isolation is offset by connection dependencies. Each additional resource object should correspond to actual design requirements. If any control paths are found to be missing during simulation, adjust the corresponding control logic accordingly. After simulation, verify the parameters using real tools and controlled loads. Do not simply convert the results from simulation into production throughput commitments without proper verification.

The stop condition should be checked through the observability itself. If it is not possible to read the resource level, external status, or total task volume during the injection process, the experiment should pause to add new disturbances and save the existing state. Continuing to pressurize when the impact range cannot be seen will result in losing the originally controlled boundaries. Both sandbox resources and test receivers have their own cleanup steps. After completing the process, ensure that there are no in-flight writes, credentials have been revoked or recovered, and data has been reset as planned before starting the next round.

In experimental regression, we can focus on invariants, rather than relying on complete logs. The total number of attempts for tasks should not exceed the upper limit. Candidates that fail to pass will not be considered for submission. Old versions cannot overwrite new states. Tasks that terminate no longer generate any new actions. Unknown results must be verified and referenced accordingly. The wording of logs and additional fields related to events can vary, as long as the invariants remain valid. This approach is more suitable for maintenance purposes, as it avoids maintaining irrelevant formatting just to pass tests.

## 28.5 Incident Timeline and Response Review

Fault combinations can also be selected in the reverse order of their dependence on successful outcomes. Alvaro et al.’s MOLLY utilizes data lineage and compatibility analysis to identify which faults could disrupt the observed correct outcomes. [10](#ref-28-10) When designing combination experiments, it’s easier to locate problems by first listing the messages, states, and commits that depend on each other. This approach avoids arbitrarily combining disturbances together.

### 28.5.1 Event Records and Possible Causes

Consider a fictional incident timeline. At 09:00, tool responses begin to slow. Controller timeouts increase at 09:02. At 09:03, retries rise at both the gateway and workflow layers. The queue reaches its alert threshold at 09:05. The team rolls back the prompt at 09:06, yet downstream load is still rising at 09:08. The times and events were constructed for this example and describe no particular company’s incident.

The prompt indicates that the failure persists even after rollback, suggesting that the changes alone are insufficient to explain all the phenomena. The tool becomes slower initially, and then the retry rate increases. This is a candidate mechanism that supports "dependency degradation triggering increased retries". It is still necessary to investigate whether there is a quota exhaustion, connection pool leakage, or some other sudden increase in tasks. The desktop review retains multiple explanations to avoid announcing the root cause based solely on the order of events.

The first configuration permits up to three attempts at each of three layers, for a maximum of 27 downstream calls. The second allows retries only at the controller, with at most three attempts per task; the other layers have no independent retries, so the maximum falls to three calls. This limits multiplicative amplification. Recovery time still depends on each timeout and backoff interval.

After retries are distributed across time windows, the instantaneous concurrency may decrease, but the total number of calls is still constrained by the same upper limit. If the operation involves writing data, the three attempts share the same idempotency key for the business intent. When the request result is unknown, it is necessary to query the original state first. Creating a new key for retrying will turn the recovery action into a new business request.

Slow tool accidents can be recorded using a worksheet based on the process of "observation—hypothesis—action—acceptance". The timing is derived from the instructional event records in this chapter, and the actions listed in the worksheet are based on the order proposed in those records.

<a id="tab-28-4"></a>

**Table 28.4** Incident timeline and evidence for response decisions

| Time and observation | Working explanation | Response | Next check |
| --- | --- | --- | --- |
| 09:00 Tool slows down | Dependency service time increases | Limit concurrency at the slow tool | Tool latency percentiles and in-flight count |
| 09:02 Controller timeouts increase | Individual timeouts trigger retries | Tighten the task-level attempt budget | Actual downstream attempts per task |
| 09:03 Gateway and workflow both retry | Retries multiply across layers | Assign retry ownership to one layer | Whether the parent–child call graph still branches |
| 09:05 Queue alert | Arrival rate exceeds capacity | Throttle arrivals and remove expired items | Active backlog and longest wait |
| 09:06 Prompt rollback | A prompt change remains a possible cause | Record the rollback and continue checking dependencies | Whether downstream load falls after rollback |
| 09:08 Load continues to rise | Backlog and retries sustain demand | Stop automatic expansion, isolate the fault, and limit recovery traffic | New attempt rate, admission of healthy requests, and business reconciliation |

This table allows for interpretation based on subsequent evidence. If the connection pool was already abnormal before the tool’s latency increased, it is necessary to investigate local resource leaks. If new requests continue to be processed normally after recovery, but the backlog remains slow, then focus should shift to queues and time limits. The final evidence should be attached to the corresponding rows, and action items should be assigned to budgets, resource pools, or monitoring configurations.

### 28.5.2 Response Sequence and Verification of Side Effects

At 09:09, we first limit new tasks to the slow tool concurrency pool. The acceptance condition is that the number of active calls in this pool does not increase anymore. Subsequently, we disable the duplicate retry layer. The acceptance condition is that the number of attempts recorded for tasks does not exceed the budget. For core queries, we enable read-only degradation, so users will clearly see that some data is temporarily unavailable. Writing tasks are placed in the pending verification queue.

Once the dependency recovers, admit a few probe tasks. Confirm that latency and errors are back within acceptable limits before gradually draining the backlog. Account for successful, failed, canceled, and unresolved tasks separately. Discarding accepted tasks to empty the queue breaks that accounting. Keep every task traceable while a user awaits its result.

After a slow tool failure occurs, the first step is usually to restrict requests that access the affected area. The staff will first determine which tasks rely on this tool, then pause non-core tasks, reduce concurrency, or enable restricted modes of operation. Directly increasing the number of working processes may push additional requests onto already overloaded systems. It’s important to identify whether the bottleneck lies in local threads, connection pools, or external dependencies before proceeding with any scaling efforts.

The retry configuration requires a clear understanding of the definition of “number of attempts”. Typically, three attempts include the initial request; however, three retries could actually mean four attempts. Each layer allows for three attempts, resulting in a maximum of 27 end calls. With three retries per layer, there could be up to 64 attempts in total. It’s important to use a consistent term like “`attempt_count`” in both the configuration documents and metrics, so that the same term doesn’t refer to two different quantities.

Jitter spreads arrivals over time but does not reduce the maximum attempts per task. During a prolonged outage, retries can still exceed capacity after backoff. Allocate a retry budget proportional to initial requests and return a recoverable failure when it is exhausted. Use load tests to choose the proportion and time window for each service.

After the order tool times out, the controller only knows that no complete response was received. It may not have been processed by the server yet, or it may have already been submitted. The recovery queue marks these tasks as `outcome_unknown`, retaining the business idempotency key, parameter fingerprints, and call time. The verification process first checks the original operation, and then decides whether to retry, compensate, or transfer the task to human intervention.

The compensation may also fail. Physical items that have already been sent cannot be recovered by deleting the local order, and the funds may also go through an asynchronous process. The review records the original actions, compensation requests, compensation confirmations, and the final business state. The user interface displays known facts and items that need confirmation. It is not possible to claim that the recovery is complete immediately after submitting the compensation request.

When the queue recovers, only the tasks that are still valid will be processed. Tasks that have been canceled by users, whose approval dates have passed, or whose data versions have changed will be rechecked. They cannot use the same pass tags as before the failure. The recovery rate is lower than the downstream security capacity to prevent excessive traffic from triggering circuit breaking again.

Emergency records should also capture the consequences of actions taken. After closing one layer and retrying, the end-user call rate decreases, but there may be a temporary increase in user failures due to the recovery process. After isolating slow tools, healthy requests can be restored, while the tasks dependent on the slow tools continue to wait. These changes should be recorded accurately when achieving the desired outcomes. It is important not to restore dangerous retries just to make all curves improve at the same time. First, control the spread of impacts, then restore services one by one, and monitor the indicators in relation to the current stage.

For each configuration change during the recovery process, specify the applicable range. Only when one worker process is shut down, the remaining instances continue to use the old configuration. The aggregated curve may not show the full effect of the changes. Record the actual configuration hash values and instance lists to ensure that the new attempts result in the expected improvements. Unknown instances are not considered as having been fully recovered; they can be temporarily removed from the task scheduling process until verification is completed. The difference between the desired configuration and the actual running configuration is a fact that must be addressed during the recovery process.

### 28.5.3 Postmortem Findings and Verifiable Actions

The design flaws that can be identified in this example include repeated responsibility for retries, lack of a total attempt budget, and the prompt rollback not addressing the backlog during runtime. The underlying reasons for the slowdown of the trigger tool still require further evidence. During the review process, it is necessary to list the hypotheses that have been confirmed, those that still need explanation, and those that have been disproven.

The cascading failure mechanism helps explain the retries at multiple layers and the backlog on the timeline. The fault matrix translates these explanations into controlled perturbations and assertions about the resulting states. [2](#ref-28-2) [3](#ref-28-3)

Assuming the team believes that the prompt update caused the timeout, the review should look for evidence to refute this claim: whether tasks that did not use the new prompt also slowed down, whether external tool delays preceded the increase after the release, and whether the number of requests remained abnormal after the rollback. After clarifying the evidence supporting the claim, it is necessary to distinguish between triggering factors and amplifying factors.

Action items should correspond to effective controls. If the root cause is tool performance degradation, fixing the tool and establishing capacity alerts are direct actions; unifying retry responsibilities, extending the duration, and increasing the number of idempotent state queries limit subsequent impacts. Simply stating "enhancing monitoring and raising awareness" without specifying acceptance criteria is insufficient. Each action should have designated responsible persons, deadlines, and executable assertions. For example, the number of attempts at the end should not exceed the budget, and canceled tasks should no longer cause side effects.

Replaying the process allows for the use of counterfactual checks to magnify the impact of certain factors. If the tool remains slow, but we only keep one attempt at the operation, will the number of downstream calls continue to increase? If the retry configuration remains unchanged, but expired tasks are removed, will the queue still exceed its capacity? These questions can be analyzed using both frozen timelines and simulators. The fact that a certain fix reduces losses does not mean it explains the initial trigger; the slowdown in the tool and the amplification effect of retries can be attributed to different factors.

After adding a cancellation check, inject a cancellation before submission and verify that no subsequent side effect occurs.

Communication should also use the same list of businesses. When customer service informs users of the order results, the backend should have corresponding information for unknown objects and query plans. After the duty officer confirms that the task has been completed, the user's status should be updated accordingly. Different channels interpret incidents based on model summaries, which can lead to situations where one side claims an order has been canceled, while continuing to deliver goods. The recovery event becomes a unified source of facts. Text descriptions are tailored to the audience, without making any assumptions about business outcomes.

Recording the timeline and the reasons behind the decisions made at that time is important. At 09:09, when concurrency was limited, it might have been impossible to understand the underlying causes of the issue. We could only take action based on the filling of slots and repeated attempts. Later, it was confirmed that the problem stemmed from external capacity issues, and we provided additional explanations for the final decision. If we describe knowledge that we already had at that time as knowledge acquired later, it will make the plan seem too simple, thereby masking the real monitoring requirements necessary for making decisions. Recording observations, decisions, and subsequent verifications can help preserve useful experience for future failures.

## 28.6 State Recovery, Acceptance, and Ongoing Reliability

The restart of the service process only proves that the process is still alive. To ensure business recovery, it is also necessary to check whether the affected tasks have reached a stable state, whether any duplicate writes have been eliminated, whether users can continue to operate, whether the queue has returned to a safe level, whether any alarms have been resolved, and whether the data audit is complete.

Measure recovery from the first impact on users until every business assertion passes. Starting at alert acknowledgment and stopping at process startup understates detection delays and data repair time. The reliability budget should specify allowable failures, time in degraded operation, and recovery objectives. If the budget is running out too quickly, pause high-risk changes and address the leading cause of failure.

### 28.6.1 Business Objects and Event Replay

Sagas organize long-running transactions into subtransactions that may be interleaved. When some steps fail, compensating transactions handle the resulting state. [5](#ref-28-5) Application recovery must define how to handle each committed step and record both the commitment status and the status of any compensation. For physical goods, notifications, or asynchronous financial processing, verify compensation against the relevant business requirements.

A single incident may affect multiple tasks, and multiple tasks may operate on the same business object. Counting only by task_id will result in missing duplicate orders or overlapping states. The recovery list is associated with business intentions, external objects, idempotency keys, and task instances.

Objects can be categorized into uncommitted, committed and confirmed, committed but with lost responses, partially completed, compensated, and still unknown. Each category requires different handling methods. Uncommitted objects can be re-verified before execution. Confirmed objects do not need to be submitted again. Partially completed objects should first check for consistency. Objects in the unknown state should be queried first. The recovery process should not simply put all failed tasks back into the original queue.

Event logs can help in recovering internal states, but when replaying, completed emails or payments cannot be resent. The controller distinguishes between state reconstruction and external actions. When there are existing trusted submission records, replay only recovers the associated states; when records are missing, verification is required, and decisions cannot be made based on what the model has previously deemed "successful".

The logs may also be incomplete. When key events are missing, the system uses external ledgers or business services to cross-check the information and marks the uncertain parts. To make the timeline appear complete, events without evidence are filled in, which can undermine subsequent audits. The recovery report allows for the retention of unknowns, but specifies the handlers and deadlines for these unknown items.

Compensation can be established with new intentions based on business semantics. If the original order has already been shipped, simply deleting the local record will not cause the package to be returned; if a refund request is accepted, it may not have been settled yet. The original action and compensation action each have their own states, idempotency keys, and external confirmations. The recovery list associates them. If compensation fails, the original facts are retained, and the original task is not rewritten as if it never happened. Users need to be shown the actual steps they can take, such as applying for a return, waiting for the payment to arrive, or having a manual review.

During replay, external actions can be replaced by query interfaces. When the event is reconstructed to the state of "once requested", the original operation status is read and the local results are recovered; no more emails are sent. Only when it is confirmed that the request was never submitted, will a new controlled execution phase decide to perform the necessary actions. Using different entry points for reading and reconstructing the event helps prevent errors in maintaining business operations. The experiment uses a synthetic receiver, ensuring that the total number of external actions does not increase before and after replay.

The recovery list also retains ownership. The unknown object O-77 is handed over to a verification process, and can be taken over after the lease expires. During manual takeover, it is necessary to record what has been found and which service results are still missing. When multiple personnel are handling the same object at the same time, condition updates and action duplication are also required. Even after the production traffic has been restored, these recovery tasks may still continue to run. They cannot be lost due to the main incident causing a shutdown, thereby ensuring that the responsible person and alarms are not compromised.

### 28.6.2 Recovery Metrics and Follow-Up Maintenance

The error rate of dependencies, the decline in queues, and the health of processes are technical evidence. The ability of users to obtain correct results, no duplicate charges, and the cancellation of already effective actions are business evidence. What evidence is required to be satisfied after an incident ends should be defined in advance in the operating manual. The acceptance requirements should not be temporarily lowered once indicators have recovered.

Define the start and end of each recovery metric consistently. The interval from first user impact to successful completion of all business checks covers detection, decision-making, technical recovery, and data verification. The interval from alert acknowledgment to process restart captures only part of that work. Reports can include both measures if each has a distinct name and definition.

Turn each design flaw identified in the postmortem into a specific work item. A missing global retry budget calls for a controller change. An inability to query uncertain side effects calls for a tool interface change. An untraceable release version calls for a telemetry change. Once each item is complete, demonstrate the control with a fixed test case or a configuration review.

When adding regression materials to cases, it is important to retain the key conditions within the incidents. Writing simply as "The tool will time out" may not cover issues that occur during multiple retries and queue backlogs. Regression materials should include details such as the duration, retry responsibilities, concurrency limits, and business assertions, so that future maintainers can understand why protection measures are necessary.

Let’s start by focusing on a specific user task. List the models, states, tools, queues, and external systems that this task goes through. For each of these components, ask three questions: What will happen if the deadline is exceeded? What will happen if the outcome is unknown? What will happen if the same request occurs again? These three conditions are sufficient to uncover many potential interface vulnerabilities.

Next, check the shared resources. Determine whether the tool-specific thread pool still shares connections, log writing capabilities, or locks with other tasks. Check for any dependencies that could cause issues during failures. Ensure that monitoring mechanisms are functioning properly to avoid failure-to-stop situations. It’s also important to consider potential degradation behaviors in the components involved, and these should be defined in the operating manual.

Finally, check the recovery evidence. Every failed state should have a destination: retrying, waiting, transferring to human intervention, compensation, or explicit termination. Every recovery action should have an acceptance check: external status, task status, resource levels, and user results. States without a destination will accumulate, and recoveries without acceptance will end prematurely.

Reconcile sets as well as counts. A system may accept 100 tasks and record 100 rows of final states yet duplicate one task and omit another. Compare sets of stable intent IDs and check for missing entries, duplicates, and orphaned external objects. Then group tasks by business object to identify duplicate orders and operations that overwrote one another. Matching counts are an initial signal. Object-level reconciliation reveals the actual effect on users.

Before closing the incident, capture a final verification snapshot covering active restrictions, resolved dependency versions, the remaining valid backlog, unresolved side effects, and results for critical user journeys. Reopen recovered capabilities. Assign each unresolved item an owner and a time for the next lookup. Schedule a review of temporary rate limits and circuit breaker settings so the system does not remain in incident mode indefinitely. The next shift can then verify the closure decision independently, and the postmortem can distinguish facts known at recovery from later discoveries.

Reliability-based work can be prioritized based on the number of failures. In cases where a few model formats fail within a month, only local repairs are needed. However, for other types of unknown writes, although the number of occurrences is small, the average verification time is long and it requires human effort. By analyzing factors such as user impact, recovery time, repetitive consumption, and key risks, we can prioritize the correction of the most critical issues. Simply sorting by the number of errors might lead to high-frequency, low-impact problems being prioritized over those that are unknown for a longer period of time.

The operation manual should also undergo actual inspections by newcomers. Those who were not involved in the incident should use the records to identify the current retry owner, the total number of attempts made, external query entries, effective cancellation locations, and acceptance conditions for recovery. If the operation can only be carried out based on the oral explanations of the original author, then the document has not taken over the responsibility for the operation. The objects that cannot be found should be added to the list, and the process should be rechecked during the review session. Only then does the subsequent maintenance begin.

The repeated risks after the service recovers still need to be monitored. Delayed backlog tasks, re-delivery to the queue, and delayed external callbacks may change their status after the main failure is resolved. The state machine refuses outdated events, and the idempotent records continue to cover the business recovery window, verifying that the queue processes objects that have not yet been confirmed. It is not possible to clear all duplicate information immediately at the end of the failure; otherwise, a delayed message could be recreated, resulting in side effects.

Recovery of backups also brings back the old state. Suppose an external order has been completed, and the local database is restored to the snapshot before submission. In this case, the task becomes unsubmitted again. The recovery process requires external operation records or independent business ledger verification. The original idempotency markers can be retained as needed to retrieve the completed objects. Backups can restore data files, but business consistency still depends on cross-system confirmation. Recovery drills should include conditions where external progress is advanced while the local system returns to the old state.

The final acceptance of reliability can be entrusted to another maintainer, who will complete it using fixed materials. Starting from the user symptom localization task, they will trace back to the first failed call, calculate the actual end attempt, identify the query entry for the unknown object, and then confirm the recovery result. Any step in this process requires the author to supplement with memory-based explanations or to indicate that there are still gaps in the interface. Filling these gaps is more useful than adding another paragraph of general reliability instructions.

Recovery statistics also depend on the observation window. Suppose three runs entered an unknown-outcome state. Two outcomes were established before the cutoff, and one is still pending. If the first two runs recovered correctly without duplicate effects, the recovery rate for the window is 2/3 under [MET-022 in Appendix B](../appendix_b_metrics.md#met-022). A confirmed business rejection counts as a resolved outcome. Whether it satisfies the original task depends on the objective. Subsequent reconciliation should retain the original window record and the time of the new finding.

## Chapter Summary

Agent failures propagate across models, plans, state, tools, and the runtime. Begin diagnosis by establishing the scope of impact and the first deviation. Give external state and event order priority over the model’s account. Timeouts, retry budgets, idempotency, circuit breakers, isolation, and degraded operation work together to limit propagation. Fault injection requires a defined steady state, scope, and stopping conditions. After the process recovers, verify task state, external outcomes, and data integrity.

## References

<a id="ref-28-1"></a>

[1] Basiri A, Behnam N, de Rooij R, Hochstein L, Kosewski L, Reynolds J, Rosenthal C (2016) Chaos Engineering. IEEE Software 33(3):35–41. <https://doi.org/10.1109/MS.2016.60>. [author’s manuscript](https://arxiv.org/abs/1702.05843).

<a id="ref-28-2"></a>

[2] Ulrich M (2016). [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/). Site Reliability Engineering, Chapter 22.

<a id="ref-28-3"></a>

[3] Brooker M (2019). [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/). [2026-12-02].

<a id="ref-28-4"></a>

[4] Featonby M (n.d.). [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/). Amazon Builders’ Library. [2026-12-07].

<a id="ref-28-5"></a>

[5] Garcia-Molina H, Salem K (1987). [Sagas](https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf). Proceedings of ACM SIGMOD 1987, 249–259. DOI:10.1145/38713.38742.

<a id="ref-28-6"></a>

[6] Gray C G, Cheriton D R (1989). [Leases: An Efficient Fault-Tolerant Mechanism for Distributed File Cache Consistency](https://web.eecs.umich.edu/~mosharaf/Readings/Leases.pdf). Proceedings of the Twelfth ACM Symposium on Operating Systems Principles, 202–210.

<a id="ref-28-7"></a>

[7] Kleppmann M (2016). [How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html). 2016-02-08.

<a id="ref-28-8"></a>

[8] Fielding R T, Nottingham M, Reschke J (2022). [HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html). RFC 9110, Sections 9.2.1–9.2.2. DOI:10.17487/RFC9110.

<a id="ref-28-9"></a>

[9] Forero Cuervo A (2016). [Handling Overload](https://sre.google/sre-book/handling-overload/). Site Reliability Engineering, Chapter 21.

<a id="ref-28-10"></a>

[10] Alvaro P, Rosen J, Hellerstein J M (2015). [Lineage-driven Fault Injection](https://people.ucsc.edu/~palvaro/molly.pdf). Proceedings of ACM SIGMOD 2015. DOI:10.1145/2723372.2723711.

<a id="ref-28-11"></a>

[11] Little J D C (1961). [A Proof for the Queuing Formula: L = λW](https://pubsonline.informs.org/doi/10.1287/opre.9.3.383). Operations Research, 9(3):383–387. DOI:10.1287/opre.9.3.383.
