# Chapter 28: Reliability and Failure Engineering

## Abstract

To assess an agent’s reliability, ask whether it delivers the required result on time, how faults spread, and what state survives recovery. This chapter examines how deadlines, retry budgets, idempotency checks, circuit breakers, and isolation limit the impact of failures. A slow tool, CPU experiments covering eight fault classes, and a lost response to an order submission illustrate how failures cascade and how to reconcile local records with external outcomes.

## Keywords

Cascading failures · Retry storms · Circuit breakers · Fault injection · Graceful degradation · Reliability budgets

## 28.1 Reliability, failure dependencies and recovery

### 28.1.1 Service failure and fault trees

An internal fault can produce an erroneous state that propagates across dependencies and becomes visible at the service boundary. A version check can reject a stale cache entry before delivery, yet fetching a replacement may exhaust the deadline. Correctness and timeliness can therefore yield different verdicts on one fault.

Reliability concerns fulfillment of a function under stated conditions over a specified interval. Availability concerns readiness when service is required. A brief interruption followed by rapid recovery may barely affect monthly uptime while losing the only deadline-sensitive task in progress. Recovery analysis needs separate timelines for resumption of traffic and resolution of affected objects.

Take “no valid result by the deadline” as the top event in a fault tree. Failure of any mandatory step can trigger it. Where either a primary or a fallback path suffices, both must fail to trigger that branch. Logical conjunction does not imply statistical independence. The paths may share an account quota, configuration or data source.

Suppose a common dependency fails with probability 1%, disabling both paths. Otherwise the paths fail independently with probability 2% each. Joint failure has probability 0.01 plus 0.99 times the square of 0.02, or 1.0396%. Even eliminating both local faults leaves a 1% floor. The value of isolation depends on which shared dependency it removes.

Redundancy across paths differs from redundancy over time. Suppose the first call fails with probability 0.1. Let $r$ be the conditional probability that a second attempt fails given failure of the first. Both fail with probability $0.1r$. Independent transient faults with $r=0.1$ leave a failure probability of 0.01. Persistent overload with $r=0.9$ leaves 0.09 despite the same retry opportunity. Estimating retry value requires observations conditional on earlier failure.

Suppose the client stops at the first success and can make up to $k$ attempts. After each failure it retries if an attempt remains, with enough time and budget to do so. If the first attempt fails with probability $p_1$ and every subsequent attempt fails with probability $r$ conditional on all previous failures, the probability of $k$ consecutive failures is $p_1 r^{k-1}$. For $p_1=0.1$ and $k=3$, this probability is $0.001$ when $r=0.1$ and $0.081$ when $r=0.9$. In the latter case, tasks that fail on the first attempt use $2+r=2.9$ attempts on average. Across all tasks the mean is $1+0.1+0.09=1.19$. If a deadline prevents a retry, the task can fail before using the allowance.

Simultaneous retries also change the conditions faced by other clients. A downstream service accepting a hundred calls per second may already have ninety-five new calls scheduled. Reissuing ten failed calls in that second exceeds capacity. Each client may have time left while aggregate behavior prolongs the incident. Count reserved retries against capacity when admitting new requests.

### 28.1.2 How a Slow Tool Propagates Failure

In this illustrative incident, the P95 latency of an order lookup tool rises from 300 ms to 8 seconds. The model runtime retries after waiting 5 seconds. The workflow controller reruns the failed step, and the API gateway is configured to retry network calls as well. Each layer permits up to three attempts, so the counts multiply. As the queue grows, new requests also time out and generate more retries. Rolling back the day’s prompt change fails to reduce load. The original trigger was tool latency, and retries and queued work have since become sources of failure themselves.

The Google SRE chapter on cascading failures illustrates the same mechanism. Four attempts at each of three layers produce 64 downstream attempts. The numbers depend on the configuration, but the multiplicative effect deserves explicit verification. Start recovery by reducing new load, limiting retries, and isolating the slow tool. Then process the backlog. [2](#ref-28-2)

Such cascades also trap systems in metastable overload. Once a slow tool pushes effective arrivals past the service capacity threshold, rolling back a prompt or removing the initial trigger may not break self-sustaining overload on its own, because queued work and active retries keep total demand above capacity. Exiting the metastable state requires reducing incoming admission below effective degraded capacity with enough headroom to drain the backlog before ramping admission back up.

Agentic runtimes amplify this feedback loop even more strongly than stateless microservices. Whereas an ordinary service retries a fixed payload, an agent loop after a tool timeout often appends the error trace to context and invokes the foundation model again, adding inference latency and token spend onto downstream tool latency. One slow tool can therefore exhaust both tool connection pools and model token quotas simultaneously, creating a cross-layer dual bottleneck.

Diagnose the incident across layers: when tool latency rose, which component timed out first, when the retry rate exceeded normal levels, how queue length and error rate changed, and whether the circuit breaker opened. Focusing only on the final model error can mistake a downstream symptom for the cause. Table 28.1 groups diagnostic evidence by the layer where the fault may have originated.

<a id="tab-28-1"></a>

**Table 28.1** Failures and diagnostic evidence across layers

| Layer | Typical faults | Observable signals | First check |
| --- | --- | --- | --- |
| Model | Factual errors, refusals, format drift | Model events, validation failures | Input, model version, output |
| Plan | Missing steps, incorrect dependencies, failure to terminate | Plan version, step status | Required preconditions |
| State | Stale reads, conflicting writes, cross-tenant access | State version, event sequence | Principal and version number |
| Tool | Timeouts, false success, duplicate side effects | Request ID, idempotency key, external snapshot | Actual state of the tool operation |
| Runtime | Queueing, lost cancellation, retry amplification | Queue, attempt count, deadline | End-to-end budget |
| Configuration | Schema mismatch, incorrect quotas, version drift | Release manifest, configuration hash | Recent changes and their scope |

First determine the scope of impact, then locate the earliest deviation. By the time users see an incorrect response, data may already have been written; a correct response may arrive before the tool acts. External state snapshots are more reliable than model descriptions. For conflicting state, trace chronologically which version each component read and which subsequent version it wrote.

Separate root causes from coincident changes. The timing of a prompt change an hour before an incident does not establish causation. If rolling it back fails to reduce load, look for other factors that may be sustaining the incident. Keep multiple causal hypotheses and their evidence until logs or experiments resolve them.

Starting from the same symptom, each branch in Fig. 28.1 calls for evidence from a different layer.

![A fault tree traces user-visible symptoms to possible causes and diagnostic evidence across the model, plan, state, tool, runtime, and configuration layers.](../../images/part7/fig_28_01_cross_layer_fault_tree-EN.svg)

<a id="fig-28-1"></a>

**Fig. 28.1** Cross-layer fault tree and diagnostic evidence

### 28.1.3 Output Protocol and Planning Failures

A model that omits a required field has failed in a different way from an endpoint that does not support the schema at all. An invalid instance under a supported protocol may allow a bounded repair. An unsupported schema requires a compatible endpoint, a schema migration, or stopping the operation. Retrying both cases on an incompatible endpoint only wastes resources.

For each record, first confirm the schema version and endpoint capabilities used by the request, then inspect the output. If the provider rejected the schema outright, do not keep parsing generic error text. If the schema was accepted but the instance is invalid, retain the field path and a concise error message rather than copying sensitive content into the repair prompt.

If output formats drift after a release, check for changes to the model alias, adapter, or tool description. Editing the prompt alone may temporarily hide a broken version contract. Hold the old inputs and schema fixed in regression tests and compare the actual settings before and after release one by one to narrow down the cause.

The order workflow requires inventory verification, approval, submission, and an independent status check. If the plan omits approval, unauthorized candidates may still be generated even when every tool works correctly. A plan verifier checks step dependencies; the tool gateway checks approval at execution. Record these as separate findings: the omission originates in planning, while its impact reaches execution.

A plan may be complete even when a submission tool reports success without writing anything. Replanning will not fix this. Query the external system to check whether the object exists. If the request is still processing, keep the outcome unknown and do not issue another write. Retry only after the external service confirms failure and the operation is safe to repeat under its idempotency rules.

To distinguish these failures, examine the plan version, execution log, and external environment state together. A model’s claim that “all steps are complete” cannot substitute for an event record: schema validation errors point to contract or generation defects, missing approvals point to planning or policy gates, and false tool successes point to external commit and acknowledgment paths. Recovery responders establish which steps actually ran from trusted records before choosing a checkpoint to resume from.

Begin diagnosis by tracing the earliest business object that diverged. Suppose a user reports that no order appeared, while the trace records model parameters, gateway approval, and a successful submission response, yet an independent lookup returns nothing. That evidence narrows the discrepancy to the gap between submission and confirmation rather than model wording, so adjusting the prompt will not produce the missing order. If the submission tool backs onto an asynchronous queue, query its operation identifier to inspect queue and persistence status; if the server confirms non-receipt and the intent remains valid, retry under the original business intent and idempotency key so each step rests on verified external facts.

Failures can look different as they propagate across layers. The tool fails to respond in time. The controller passes an empty result to the model, which supplies an explanation. The interface then displays “Insufficient data.” The user sees what looks like missing information, but the problem began with timeout handling. Keep stable error codes and causal links so later natural-language messages do not overwrite the original timeout. User-facing instructions can be concise while diagnostics retain the initial failed calls.

One failure can affect multiple tasks. A slow inventory tool may serve both order processing and customer inquiries. Orders need writes and approval; inquiries are read-only. Incident response first maps dependencies to find the affected scope, then applies controls by action: inquiries may use timestamped cached information, while orders wait for trusted inventory and approval. Shutting down the whole platform may increase impact; continuing without restrictions may expose write risks. Linking the failure domain to business processes makes the response more precise.

Do not reconstruct cross-process timelines from displayed timestamps alone. Clock skew can make logs appear to show submission before approval. Request references and state versions establish causal order. Record `task_id`, parent calls, approval references, and event numbers. Use timestamps to estimate intervals, not to override dependencies. If order is still unclear, preserve both possible branches and query reliable external state rather than deciding from millisecond differences in the interface.

Missing observations also need diagnosis. No tool result could mean the tool was not called, the request failed, the response was lost, or log delivery failed. Check local submission intent, gateway request IDs, external operation records, and telemetry pipelines. Combining evidence from these sources determines whether to retest or repair logging. Treating “no logs” as “no action” can cause duplicate submissions during recovery.

A fault tree can retain several simultaneous contributors. Slow tool service may trigger the incident, shared connection pools may propagate it, and retries at several layers may amplify it. Missing task-level verification makes impact harder to assess. Each contributing factor calls for a different fix. Use evidence to show how each contributed, then add acceptance checks to prevent the same amplification after repair.

### 28.1.4 Concurrent State Updates and Duplicate Delivery

A lease grants temporary ownership of work. Gray and Cheriton proposed this time-limited control mechanism in their research on distributed file-cache consistency [6](#ref-28-6). Workers assigned tasks through leases must handle a holder that pauses and resumes after its lease expires.

Kleppmann describes how a worker can resume writing after its lease expires and how monotonically increasing fencing tokens let the storage layer reject stale writes [7](#ref-28-7). The service that commits the business object must check the token.

Tasks A and B both read account state at v4. A updates it to v5, while B tries to submit changes based on v4. If storage permits unconditional writes, B may overwrite A’s update. Conditional writes compare the expected version and reject the stale update.

Before asking the model to regenerate parameters, check whether the new state changes the task objective. A closed account, revoked approval, or completed order can invalidate the original action. Retrying a conflicting write requires fresh, trusted input. If conflicts become more frequent, examine how tasks are split and whether many writes target the same objects. The remedy may lie in scheduling or data design.

Out-of-order delivery can also cause stale reads. A consumer may see a completion event followed by a delayed in-progress event. Overwriting the current state would move the task backward. Check the permitted state transition and the event sequence number. If the order is uncertain, record the anomaly without reversing a confirmed result.

If a worker processes a task and crashes before acknowledging the message, the queue may deliver it again. Redelivery does not necessarily create a duplicate business outcome; the execution side must recognize the same intent. Task IDs, idempotency keys, and external operation records work together to prevent duplicates.

Acknowledge messages in coordination with data persistence. Acknowledging too early can lose work; acknowledging too late can cause duplicate processing. The implementation depends on queue and transaction mechanisms. Define when a message is received, committed, and acknowledged. Do not claim “exactly once” without mechanisms that support it.

After recovery, reconcile accepted tasks against final business states by computing set differences and duplicate checks over stable intent IDs rather than comparing counts alone, routing discrepancies into a verification queue in line with Section 28.6.2. Deleting queue entries may reset backlog metrics, but it does not complete the business tasks. Cleanup requires explicit approval and recoverable records.

Consider a conditional write. Tasks A and B both read v4. A submits a new state with v4 as the expected version. The store accepts it and returns v5. B submits a write still expecting v4, which the store rejects. After reading v5, B must check whether its original action is still necessary before generating a new proposal. Changing the expected version to v5 alone while writing the old content could overwrite A’s valid update. The version check detects the conflict. Recomputing the business decision resolves it.

A queue lease ensures that a task is assigned during a time window; it does not stop an old worker from writing after expiry. If W1’s lease expires and W2 takes over and completes the task, W1 might resume after a long pause and submit a duplicate. Assign each lease a monotonically increasing fencing token. The submitter accepts only the current token, alongside the business idempotency key. The lease controls scheduling ownership; fencing rejects stale holders; idempotency limits duplicate side effects for the same intent. Each protects against a different failure.

Consider delayed event delivery. A consumer may receive a completion event followed by a delayed “in progress” event; it must not move the state backward. Check allowed state transitions and event sequence numbers. If a user cancels after submission and confirmation, handle it as a post-submission cancellation. Retain events that cannot be applied for diagnosis. Updating state solely by receipt time can confuse network order with business order.

### 28.1.5 Cancellation Propagation and Configuration Drift

A user cancels a payment before submission. The interface shows the payment as canceled, but the worker never receives the event and proceeds with the payment. Trace where the cancellation originated, how it propagated, whether the worker consumed it, and what the worker checked before execution. The discrepancy between the interface and the actual payment reveals a failure in the workflow as a whole.

A final read still leaves a race. A cancellation may arrive after a worker reads a valid approval but before it writes. Where cancellation and the write share a transaction boundary, the committer can check the cancellation flag, authorization version, and task generation in the same transaction and condition the write on a match. If cancellation or revocation takes effect at that boundary first, the stale request must fail. If the write commits first, later cancellation cannot erase the result.

Two instances use the same release ID, but one has an old tool catalog and the other a new one. Retries routed to different instances produce inconsistent results. Although the release IDs match, configuration hashes differ. Startup checks and runtime snapshots should record resolved dependencies, not only the expected configuration.

Provider aliases, environment variables, remote prompts, and knowledge indexes can all create hidden dependencies. Review each for version pinning, traceability, and rollback support. If a dependency cannot be pinned, record its resolved value and lookup time and include drift in the risk assessment.

When an external service commits independently, the local gateway can guarantee only that it will send no new requests after cancellation takes effect. A request already handed off may still be in transit. To block the write at the remote commit point, the external service must enforce the same condition there. Show “Cancellation pending” when the user requests cancellation. If a request has already been sent and there is no reliable receipt, mark its outcome as unconfirmed and look it up by the original operation ID. Show “Stopped” only after confirming that the operation had no effect and cannot be submitted again. If it took effect, record the outcome and arrange withdrawal, compensation, or manual review as appropriate.

Recheck state after long-running stages. Model generation may take seconds, during which approval can expire. Queueing may take minutes, allowing the user to withdraw before execution. An entry-point check alone misses these changes. Before a new external action, the controller rechecks deadlines, cancellation, and object versions. These checks are usually cheaper than rerunning the model.

Dropped cancellations across multi-hop chains also spawn orphan work. Consider a four-hop workflow spanning the frontend endpoint, orchestration queue, model inference, and external order write. If the user cancels while queued and the orchestrator fails to propagate the cancellation token into inference and tool execution, background workers continue burning model tokens and firing writes after the session ends, quietly consuming quota needed by active users during peak load.

Engineering designs should distinguish three cancellation mechanisms by their enforcement boundaries. Cooperative cancellation checks a shared token at stage boundaries at low cost but cannot halt an already dispatched remote call. Transport-level aborts close sockets promptly to reclaim local slots yet leave remote commit status uncertain. Transactional fencing checks cancellation flags and task generations atomically at the commit boundary; only commit-point enforcement can stop an external side effect.

Assess success across the full task chain rather than isolated calls. If a procurement task requires 20 independent steps and each succeeds with probability 99%, the probability that all 20 succeed is $0.99^{20}$, or roughly 81.8%. In live workflows, steps frequently share a model endpoint, account quota, or inventory service, introducing positive failure correlation that only end-to-end task records can measure; this independent calculation shows why strong component scores do not automatically yield reliable long-horizon execution. Trimming unnecessary steps, persisting stage checkpoints, and supporting local recovery reshape the task’s end-to-end failure profile.

Longer execution horizons also widen exposure to concurrent changes. A two-second lookup rarely spans a deployment, credential rotation, or authorization revocation, whereas a multi-hour approval and reconciliation workflow can encounter expired tokens, updated knowledge indexes, shifting supplier prices, and user withdrawal mid-flight. Reliability engineering starts by pinning reproducible rules and tool contracts, then placing explicit checkpoints around mutable external state that must reflect current values. Upon recovery from interruption, verify each critical precondition before resuming rather than replaying stale inputs from the failed step.

## 28.2 Deadlines, Retry Budgets, and Idempotency Checks

### 28.2.1 Deadline Propagation and Attempt Budgets

RFC 9110 distinguishes safe methods from idempotent ones. Repeating an idempotent request has the same intended effect as sending it once, even if the responses differ. Before automatically retrying a non-idempotent request, establish that repeating the operation is safe or that the original request never took effect. [8](#ref-28-8) A tool adapter records the semantics of each action and uses them to choose a recovery path after a network failure.

Set a timeout for every remote call. No child call should outlive the parent task. Starting a five-second call with two seconds left creates work that will finish too late. Pass the task’s `deadline` downstream so each component can check the remaining time before it starts.

Reserve retries for transient faults that are safe to repeat. Incompatible schemas, permission denials, and missing capabilities represent deterministic blocks that require fixing the underlying condition before trying again, whereas a one-off generation-format error may be repairable within a bounded cap. Establish one end-to-end attempt budget and assign retry ownership to a single layer so gateways, workflows, and tool clients do not compound attempts multiplicatively. Exponential backoff with jitter spreads retry waves across time, and the AWS Builders’ Library emphasizes pairing retries with idempotency mechanisms on every API that produces side effects [3](#ref-28-3).

Use one idempotency key for all network attempts to carry out the same business intent. If the outcome is unknown, check the operation’s status before choosing whether to compensate or retry. Resubmitting immediately could create a second order.

A task with a ten-second deadline spends seven seconds in the queue. The worker has three seconds left. If it starts a fresh ten-second timer, it may still be calling tools after the user sees a timeout. Store the absolute deadline in the task record so intake, queueing, execution, and verification all draw on the same budget.

Clock skew can distort the time remaining until an absolute deadline. Use a reliable time source and pass the remaining duration alongside the deadline as a cross-check. For long-running tasks, distinguish the period during which the business action remains valid from the timeout for each call. A task due tomorrow need not wait a day for a single response.

Handle cancellation at every stage. Remove queued tasks, interrupt generation where possible, and check the status of any external operation already submitted. Define what a successful cancellation guarantees. The controller may stop waiting while the external operation continues.

An overly short timeout misclassifies ordinary slow requests as failures and triggers extra calls. An overly long timeout ties up connections and concurrency slots. Choose the value using the dependency’s latency distribution, the user’s deadline, and the nature of the operation. Without measurements, use an explicit design limit for a conservative estimate and identify the setting as unverified in production.

Connection setup and request processing may need different timeouts. A new process can spend extra time resolving a domain name, opening its first connection, or completing a security handshake. Measuring only requests over established connections can underestimate latency during a rollout. The AWS guidance on timeouts and retries stresses the importance of knowing which stages each timeout covers. Document that scope during application review.

Separate timers may govern connection setup, request transmission, the wait for response headers, and the time to read the full body. If the only timeout covers the wait for headers, a server can keep the call open indefinitely by trickling out bytes. Measure the overall deadline from task intake, limit the wait at each stage, and consider an idle timeout for streaming reads. Log each timer separately so you can explain why a call occupied a slot for far longer than its nominal two-second timeout.

Relative durations work well within one process, whereas cross-process calls require both sides to share one task deadline. Deduct time already spent queued when computing remaining budget rather than restarting a fresh five-second allowance at each hop. Log the deadline alongside stage start and end timestamps to reconstruct where time went. When clock skew is substantial, reserve boundary headroom and repair time synchronization rather than judging short intervals with an inaccurate wall clock.

Classify the failure before retrying. After a rate-limit response, use the server’s retry guidance and the time left before the deadline to decide whether and how long to wait. Retry connection failures only when safe. Return permanent validation errors immediately and wait for fresh authorization after a denial. If the external outcome is unknown, check it first. The same HTTP status can correspond to several business outcomes. For writes, the adapter should retain the server’s operation ID so the controller can choose a recovery path based on what the operation does.

### 28.2.2 Load Amplification and Execution Path Calculations

With finite means and under the appropriate steady-state conditions, Little’s law, L = λW, relates the mean number of items in the system to the mean arrival rate and mean time in the system. [11](#ref-28-11) To estimate occupied slots, measure the period during which a slot is in use. For complete tasks, include both queueing and execution. The arrival rate and duration must refer to the same population.

For 100 initial tasks, a limit of three downstream calls per task permits at most 300 attempts. If three layers independently allow three attempts each, the worst case rises to 2700. When a dependency slows down, these attempts compete for resources. Failure handling itself can become the dominant load.

Suppose each call occupies one slot for eight seconds. Under ideal conditions, a pool limited to ten concurrent calls can complete at most ten calls every eight seconds. This illustration ignores queueing, scheduling, and failure overhead to isolate the effect of longer service times on throughput. Additional retries create no capacity.

During an incident, first reduce the work entering the affected failure domain. Then restore dependencies and drain the backlog. Raising concurrency just because many tasks remain unfinished can overload an external service further. Document how much load each dependency can handle and the evidence behind that estimate before adding local capacity.

A task-level counter b can represent the retry budget. Its initial value limits the total number of remaining downstream attempts. Decrement it immediately before each actual call. All components must consult the same task state. A gateway and workflow that each maintain their own “three attempts remaining” still permit multiplicative amplification. [2](#ref-28-2) [3](#ref-28-3)

Layered timeouts can make successive attempts overlap. Suppose the gateway allows two attempts of 12 s each. Each gateway attempt starts a workflow that allows two attempts of 6 s each. Each workflow attempt starts a tool operation that allows three attempts of 4 s each. Assume immediate retries, no propagation of cancellation, and no use of results that arrive after a timeout. Each downstream call holds a slot for 5 s, even after the caller has stopped waiting.

The first workflow starts calls at seconds 0, 4, and 8 on its first attempt and at 6, 10, and 14 on its second. The gateway repeats this schedule with a 12 s offset. The twelve calls start at seconds 0, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, and 26. From second 8 up to second 9, the calls started at 4, 6, and 8 occupy three slots together. This is the peak for this schedule. The gateway stops waiting at second 24, yet the last call does not release its slot until second 31.

A separate calculation compares the offered load with the capacity of a ten-slot pool. At an initial rate of $\lambda_0=1$ request per second and a service time of $W=8$ seconds per call, the pool can serve at most 1.25 calls per second. Initial calls alone require eight slots on average. Suppose up to three attempts are possible, the first fails with probability $p=0.5$, and the next fails with conditional probability $r=0.8$. With no shedding or early stopping, the offered rate is $\lambda_{\mathrm{eff}}=\lambda_0(1+p+pr)=1.9$ calls per second.

At 1.9 calls per second and 8 slot-seconds per call, the offered demand is $1.9\times8=15.2$ slots. The pool has only 10 slots, enough for 1.25 calls per second. Demand exceeds capacity by 52%. With sustained arrivals and no shedding or abandonment, the queue grows without bound. A stationary application of Little’s law would be inappropriate here. A global retry allowance of 10% caps the rate at 1.1 calls per second. In this model the resulting demand is at most 8.8 slots, a load factor of 0.88. Bursts can still produce transient queues.

Timeout mismatch against server-side execution creates zero-goodput amplification. Suppose the client tightens its timeout to 3 seconds while the slowed dependency still requires 5 seconds to complete each request and ignores client disconnects. Every attempt times out at 3 seconds and triggers a retry while the server still burns 5 slot-seconds per call; three attempts consume 15 slot-seconds while delivering zero completed responses to the user. Tightening client timeouts without verifying server-side cancellation turns transient slowness into pure wasted work.

For a read-only lookup with a measured P95 of 400 ms, one possible policy sends a second request to another replica if the first is still pending after 400 ms. A global budget can limit extra calls to 5% of baseline traffic. The second request helps only when it can return a valid result earlier. If both replicas share a congested dependency, the extra work may lengthen the tail. Compare end-to-end latency, extra slot time and cancellation outcomes under the same workload. Concurrent writes also need a verified guarantee that both attempts together can commit at most one effect.

Remaining deadline slack across multi-step chains also calls for dynamic allocation. Suppose a 15-second end-to-end deadline spans three sequential tool hops taking 2, 3, and 2 seconds normally, plus 3 seconds of model reasoning and 1 second of final verification, leaving only 4 seconds of shared slack across the entire chain. Giving each hop an independent 5-second timeout and two retries breaks the global budget; each stage timeout should instead shrink dynamically to the lesser of its stage cap and remaining deadline minus downstream reserve.

Within a single downstream hop, suppose 10 seconds remain, each downstream call takes at most 2 seconds, and 1 second is reserved for verification and saving. The first call takes 2 seconds, followed by 0.5 seconds of backoff. The second takes 2 seconds, followed by 1 second of backoff. After 5.5 seconds, 4.5 remain. A third call plus completion needs at most 3 seconds, so it may start. If it fails, record three attempts and a final outcome of unknown or failed; do not let an upstream layer begin another round.

If the task already spent 4 seconds in the queue, only 6 seconds remain. After the first 2-second call, 0.5 seconds of backoff, and the second 2-second call consume 4.5 seconds, only 1.5 seconds remain. Checking the budget before starting the 1-second backoff shows that a third 2-second call plus the 1-second save reserve cannot fit, so the controller skips backoff and saves state immediately rather than violating the save reserve. The attempt-count budget allows three calls, but the time budget allows only two. Stop when either budget is exhausted. Deadline propagation includes queueing time because it contributes to the user’s wait.

Choose backoff based on the error. A rate-limited request may wait for the suggested retry interval if the deadline allows. An account-ownership conflict requires business verification. If a timed-out request may already have committed, query the same business intent’s status. A single retry loop would conflate service recovery, business-data correction, and side-effect verification.

Slot occupancy provides a rough load estimate. At a steady arrival rate of 1 query per second and 0.3 seconds per query, the system occupies about 0.3 slots on average. If service time rises to 8 seconds, the same arrival rate requires about 8 slots. A ten-slot pool is already near capacity, and retries can quickly create a backlog. This steady-state example holds arrival rate constant and compares two mean service times to show how slow calls can exhaust concurrency without an increase in incoming requests.

One extra attempt per task doubles the downstream arrival rate. At eight seconds per call, demand rises to roughly 16 slots in a pool of ten. As the queue grows, more tasks expire while waiting, and timeouts trigger further retries. Cut redundant attempts and discard expired work first. Then decide whether to limit incoming traffic. Adding workers alone leaves the external tool’s capacity unchanged and may tie up more connections.

Jitter spreads out retries. If 100 requests fail together and all wait exactly one second, they arrive together again a second later. Choosing a random delay within a specified range reduces the peak without reducing the total number of attempts. Keep the overall limit. Record the random seed, delay range, and actual delays in tests so you can reproduce the run and spot instances that accidentally use identical sequences.

A tenant with persistent failures can exhaust a shared retry pool and disrupt other tenants’ requests. Limit attempts per task, retries per tenant, and total extra load. Stop retrying as soon as any applicable budget runs out. Choose quota windows and replenishment rules based on capacity. Track initial requests and retries separately so recovery traffic does not look like new demand.

Concurrent branches must draw from the same attempt budget atomically. If two branches each see two attempts remaining and spend both, they dispatch four requests against a budget of two. The scheduler must acquire a token before each downstream call and stop if none is available. In this example, dispatch consumes the token. A timeout without a response does not restore it. Releasing the concurrency slot when the call ends is a separate operation.

Time accounting also captures parallelism. Two concurrent queries taking two seconds each incur about two seconds of wall time and four slot-seconds of resource use. Running them sequentially takes about four seconds. End-to-end deadlines follow the critical path. Capacity and cost reflect all branches. Summing concurrent durations overstates the user’s wait, while wall time alone understates resource use. Record start and end times and parent–child links in traces to calculate both measures.

When one parallel read fails, the task contract determines whether work can continue. A report comparing two accounts must wait for both records. A general explanation can omit supplementary material if the core facts remain available. Specify which evidence is essential so the controller can wait for required results and cancel unnecessary work. Restarting the entire task on every error repeats successful reads and adds load.

### 28.2.3 Uncertain Side Effects and Recovery Inventories

Featonby explains how a caller-supplied request ID identifies repeated attempts to carry out one intent and how late requests and parameter changes affect idempotency. [4](#ref-28-4) Keep the original ID and parameters in the order tool’s recovery record. Reuse them on retries and create a new version when the order changes.

Consider a single order. The controller saves intent I-42, specifying a customer, a product, and a quantity of 2. It submits the request with idempotency key K-42. The external service creates order O-77, but the response is lost in transit. The controller sees only a timeout.

During recovery, look up K-42 first. If the service returns O-77, link that order to the task and continue verification. If the service confirms it never accepted the request and permits a retry with the same key, resubmit it under that key. If the lookup remains inconclusive, mark the task `outcome_unknown` and queue it for verification. Display “Result pending confirmation” to discourage duplicate orders.

Bind each idempotency key to one canonical set of request parameters. Changing the quantity from 2 to 3 changes the intended operation. Create a new version and cancel or amend the original intent as appropriate. Reusing K-42 could trigger a parameter conflict or return the original order for 2 units. The key links attempts to an operation. The parameter and object versions specify what that operation entails.

The same ambiguity arises if the controller crashes after the external service creates the order but before the controller saves the result. Persisting I-42 and K-42 before dispatch lets the restarted controller query K-42 and record O-77. With only an in-memory intent, it would have lost the key needed for reconciliation. The durable events of Chapter 23 supply the identifiers used here to check external state.

A task has a 10-second deadline. Two seconds in the queue, three for generation, and one for verification leave four seconds. A tool call capped at three seconds fits if the controller reserves one second to save state. If the first attempt takes all three seconds without a receipt, there is no time for another three-second attempt. Check the outcome synchronously only if the lookup and state update can both finish before the deadline. Otherwise, save the outcome as unknown and arrange a follow-up check.

Check the budget before each call and update it afterward using the actual elapsed time. A call that finishes early leaves more time for subsequent work. Even with time to spare, the task may need to stop if an upstream component cancels it, approval expires, or the user changes the objective.

Of 100 accepted tasks, 60 have been confirmed complete, 20 have failed, and users have canceled 10. The remaining 10 have unknown external outcomes. The system can account for all 100 tasks, giving a traceability rate of 100%. At the time of reconciliation, the confirmed completion rate is 60% of all accepted tasks.

A status check with the external service confirms that six of the ten outstanding operations were submitted and two were never submitted. Two remain unresolved. Do not repeat the six submitted operations. For the two never submitted, recheck deadlines and authorization before deciding whether to proceed. Assign an owner to each unresolved case. Record each task ID and the evidence behind the decision so the totals can be traced to individual tasks.

For the 10 user cancellations, compare the time each cancellation took effect with the external commit. If a commit came first, record cancellation after commit or compensation in progress, as appropriate. A cancellation label alone does not establish that the operation had no effect.

Verify recovery at three levels. Resource use must return to acceptable levels, every task must be accounted for, and the business impact must be verified and addressed. Record each milestone as it occurs. Close the incident only when all required conditions hold.

When the outcome is unknown, the caller still needs a way to query it. Before accepting the operation, the submission API should issue a stable operation ID or accept one from the caller. A lookup by that ID should distinguish four states. The service has yet to receive the operation, is processing it, has completed it, or has confirmed failure. A lookup that requires the final order number is useless if that number was in the lost response. During tool design review, simulate the loss of a successful response before accepting the submission protocol.

A parameter fingerprint guards against key reuse. If the key and normalized parameters match, return the original operation’s status. If the same key arrives with a different amount or object, reject the request and report the conflict. Define how to handle currency, units, collection ordering, and omitted fields. Otherwise, equivalent requests may yield different fingerprints or distinct actions may appear identical. Retain the key throughout the retry and verification period to prevent duplicate submissions.

Save the intent and key before submitting the external request. Save the result after confirmation. If the controller crashes between these steps, it can look up the operation by its original key. Submitting first could leave an external order with no local record. Whatever the implementation, make sure recovery can resume from every point of interruption.

Retention across the full replay horizon demands equal care. Suppose the external order service evicts idempotency-key records after 24 hours, while a multi-day outage or delayed human review triggers a write resubmission using `K-42` at hour 30; the remote endpoint treats `K-42` as a fresh request and creates a duplicate order. Because retry, delayed-redelivery, and manual-reconciliation windows can overlap in time, set key retention to span from initial registration through the latest permitted resubmission.

Once short-lived idempotency caches expire, a natural uniqueness constraint identifying a single business operation on the business table should backstop deduplication. Enforcing a unique index over `root_task_id`, request revision, and operation sequence number lets the database reject a duplicate insert even after the front-end idempotency cache ages out; conflict handling then queries and returns the existing order ID, keeping long-term safety from resting solely on an ephemeral cache.

## 28.3 Circuit Breakers, Isolation, and Bounded Degradation

### 28.3.1 Rate Limits, Isolation, and Limits on Degradation

The Google SRE chapter on handling overload describes how admission control and load shedding keep demand within capacity. An agent can limit tasks at intake and cap concurrent tool calls. Track both incoming tasks and downstream calls to detect retries that bypass admission limits. [9](#ref-28-9)

A circuit breaker temporarily rejects new requests when errors or slow calls exceed a threshold, giving the dependency time to recover. Separate concurrency pools for tenants, tools, or task classes keep a slow tool from occupying every worker. Preserve essential functionality where possible. If writes fail, allow queries and drafts. If a high-risk action requires approval and the approval service is unavailable, pause the action.

Inform users directly whenever the service degrades. “A local draft has been generated” cannot be presented as “the order has been submitted.” After recovery, do not automatically execute all queued side effects; each task remains subject to validity checks and fresh authorization.

Fig. 28.2 compares downstream attempts under layered retries, a single retry budget, and a one-attempt budget with resource isolation. Verifying that an open circuit blocks new calls requires observing requests arriving after the circuit opens.

![Three layers of retries allow up to 27 downstream attempts. A shared budget limits calls to three. With one attempt and separate pools, the healthy request still obtains a slot.](../../images/part7/fig_28_02_retry_circuit_timeline-EN.svg)

<a id="fig-28-2"></a>

**Fig. 28.2** Retry amplification across layers compared with controlled recovery

Rate limiting controls how many requests enter per unit of time. Isolation determines which requests share resources. Circuit breakers decide whether calls to an unhealthy dependency should continue. These controls complement one another. Even at a modest request rate, a slow tool can tie up threads long enough to delay unrelated tasks.

After partitioning pools by tool or risk level, check which threads, connections, queues, cache locks, storage resources, and external quotas remain shared. A slow tool can still starve a healthy one through a shared connection pool.

Reject requests as early as possible. If a task lacks permission or cannot finish by its deadline, return a clear status before queueing it. A late rejection wastes model and tool calls. Tell users which problems they can resolve and which require an administrator.

Test isolation one resource at a time. Suppose two tools have separate thread pools but share ten HTTP connections. If the slow tool ties up all ten, the healthy tool stalls despite having workers available. Separate connection pools remove that bottleneck. Check other shared dependencies during fault tests, including logging, database locks, and model quotas.

Resource isolation trades statistical multiplexing efficiency against failure containment. Splitting a 20-slot pool into two rigid 10-slot bulkheads for read-only queries and the slow order tool guarantees that saturating the order pool leaves query slots untouched. Yet during a normal burst where queries need 14 slots while the order tool uses only 2, hard partitioning rejects or queues 4 legitimate queries even with 8 idle slots sitting in the adjacent pool.

A practical compromise uses reserved-floor pools that guarantee a non-preemptible minimum of 6 slots for healthy reads while allowing bounded borrowing of remaining slots under tight timeouts; when downstream latency degrades, the controller stops lending slots and reclaims borrowed capacity as in-flight calls complete or are canceled. This structure preserves shared elasticity during ordinary bursts while ensuring critical paths fall back to an isolated floor during an outage.

Multi-tenant services also guard against noisy-neighbor starvation in shared pools. Suppose three tenants share a 30-slot tool pool and Tenant A’s malformed inputs trigger continuous timeouts and retries; without per-tenant concurrency caps and retry budgets, Tenant A saturates all 30 slots within seconds, starving Tenants B and C even on healthy endpoints. Per-tenant circuit breakers narrow failure scope accurately, though low-volume tenants accumulate sparser samples per window and require careful minimum-sample guards before tripping.

Aggressive isolation and fail-fast shedding also convert runtime load into post-incident reconciliation debt. Rejecting undispatched tasks at intake protects online latency and slot occupancy at minimal cost, but shedding or deferring in-flight write tasks leaves a backlog of unknown outcomes, expired approvals, and manual verifications once the dependency recovers. Isolation and degradation policies therefore balance immediate runtime stability against the staffing and elapsed time required to drain the reconciliation queue afterward.

The later the system applies a rate limit, the more resources it has already spent. Rejecting a task at intake because the tenant has exhausted its quota saves queue time and model generation. If the system discovers only after generation that all tool slots are busy, it needs to preserve the candidate and wait or report the capacity limit. Use a coarse admission check at intake to prevent obvious overload and check live capacity again before execution. Passing the first check cannot guarantee a slot later.

Define what counts as completion in degraded mode. Without inventory data, the assistant can draft a quote that makes no sales commitment. If payments are unavailable, it can save a request for later submission. Mark drafts clearly and keep outstanding steps visible after any temporary notification disappears. Restoring the service must never turn a draft into a payment automatically.

### 28.3.2 Half-Open Probes and Backlog Recovery

When a circuit breaker moves from open to half-open, admit only a small number of probes to test whether the dependency has recovered. Probes remain subject to deadlines, idempotency, and authorization. Releasing the entire backlog after one success may overwhelm a service that has only briefly recovered. Increase concurrency gradually while monitoring errors, latency, and queue depth to reduce oscillation.

If several circuit breakers enter the half-open state at once, their probes can overload the dependency. Stagger probe times across instances or cap the total rate with a shared limiter. Define how the limiter itself fails: allowing every request when global state is unavailable removes protection, while rejecting every request can widen the outage. Document and test the chosen behavior in drills.

When a slow tool recovers, queued tasks may all wake at once. If ten queues release their full backlogs together, the service can overload again. Stop retries from multiplying automatically, remove expired tasks, and release the rest at a controlled rate. Begin with a few half-open probes and observe success, latency, and resource use before increasing traffic.

With 10 downstream slots and a steady 8 seconds per call, 80 requests require at least 8 batches, or 64 seconds, even with no overhead. Launching all 80 at once only adds queueing. If 30 have expired, drop them and schedule the remaining 50 by priority after checking current authorization.

Keep verification and execution in separate queues. Orders with unknown outcomes need a status check. Only orders that have never been submitted need an initial write. A shared retry path could repeat a write before verification finishes. Record whether each task is unsubmitted, submitted and awaiting verification, confirmed failed, or unresolved. Then decide whether to query, retry, compensate, or request manual review.

A recovery inventory separates actions awaiting verification from tasks awaiting redelivery. The local experiment in Section 28.4 records a false success as an unknown outcome and marks a disconnected task for recovery when its in-memory acceptance flag is set. These markers identify the need for a lookup or redelivery. Neither establishes that subsequent processing succeeded.

Keep high-risk writes out of initial half-open probes. A read-only health check can verify connectivity and basic availability, but not that payment submission works. Restrict write probes to a sandbox or approved reversible actions. Specify the probe scope for each API in the runbook, then check connectivity, protocol behavior, and essential business conditions in stages. Restore only the capabilities each successful probe verifies.

Estimate recovery time from the backlog of tasks that are still valid. Suppose 50 remain. The downstream service can safely complete 1 task per second, and new work arrives at 0.6 tasks per second. That leaves 0.4 tasks per second for the backlog. Even at steady rates, clearing it takes about 125 seconds at best. To meet a one-minute commitment, reduce incoming traffic or add capacity that has been tested. Otherwise, revise the delivery deadline. Counting idle slots alone underestimates recovery time because work keeps arriving.

Reserve some capacity for verification. If every new submission takes priority over checking unresolved writes, duplicate orders may go undetected for too long. Identify affected objects promptly while scheduling new work by deadline and business priority. Document when to enter and leave recovery mode so temporary priorities do not become permanent.

Separate dependency failures from business rejections in circuit breaker metrics. Invalid parameters and permission denials rarely indicate trouble with a dependency. Counting them toward the trip threshold can block legitimate requests. Include timeouts, connection failures, and server errors in health metrics under the agreed rules. Track business rejections separately. Even successful calls can hold slots for too long, so consider latency and the number of calls in flight. Set thresholds using the service’s own load data.

Continue monitoring under load for a full observation window after the breaker moves from half-open to closed. A dependency that handles one probe may not handle a batch. Increase admission gradually, watch completion rates and queue age, and reinstate restrictions if performance declines. Log the reason, measurement window, and volume admitted at each transition to distinguish breaker oscillation from instability in the external service.

The length of the breaker open window reflects a direct trade-off between protection and recovery speed. An overly long cooldown gives the downstream service ample room to drain but extends degraded service and causes queued user tasks to expire before traffic resumes. An overly short cooldown triggers premature half-open probes that fail before downstream caches and connection pools stabilize, causing repeated trips. Teams should tune cooldown duration against observed recovery times and user deadline distributions, pairing it with stepped admission ramps during half-open recovery rather than relying on one fixed timer.

Breaker criteria also cover gray failures rather than tracking HTTP error rates alone. When a tool degrades from 0.3 seconds to 9 seconds while still returning HTTP 200, error-rate counters stay at zero even though every task with a 5-second deadline has timed out and slots remain locked. Including a slow-call ratio threshold paired with a minimum-sample floor trips the breaker promptly on gray degradation without letting a single cold-start outlier open the circuit during low traffic.

## 28.4 Fault Injection and Controlled Experiments Across Eight Fault Classes

Chaos engineering starts with a measurable hypothesis about steady state [1](#ref-28-1). Here we expect 95% of synthetic queries to finish within 3 seconds and no write to occur twice. Run the experiments only in a sandbox with synthetic data. Cap resource use, queue size, duration, and request volume in advance. Define when to stop based on error rates, peak resource use, inconsistent data, or loss of monitoring.

Table 28.2 sets out an injection design for an operational system. Business assertions test the behavior of the system, and stopping conditions determine whether the experiment may continue. The local simulation below covers a subset of these conditions.

<a id="tab-28-2"></a>

**Table 28.2** Fault injection and stopping conditions

| Injection point | Fault | Expected safeguard | Business assertion | Stop condition |
| --- | --- | --- | --- | --- |
| Model endpoint | Timeout | Deadline propagation and bounded retries | Task enters a recoverable failure state | Attempt budget exceeded |
| Tool | False success | Verify external state | No claim of completion | Unverified write |
| State store | Version conflict | Optimistic concurrency control | Newer state is preserved | Inconsistent data |
| Queue | Disconnection | Durable events and recovery | Accepted tasks are retained | Lost task |
| Configuration | Wrong schema | Preflight contract check | No incompatible call is sent | Production endpoint accessed |

Changing several factors at once makes it difficult to isolate a cause. Test each safeguard against a single fault before combining faults to study cascades. Preserve the configuration, random seeds, injection times, and evidence of recovery for each run.

The local fault-injection simulation covers model timeout, format drift, a plan missing approval, state version conflict, false success from a tool, a slow tool, queue disconnection, and schema mismatch. Each fault runs under three configurations, giving 24 records: no protection, bounded retries, and a single-attempt budget with resource isolation. Both protected configurations share plan-approval checks, version-conditional writes, unknown-outcome handling for false success, and preflight schema checks; all three record attempts, writes, and task state under the same rules.

The program runs nested retry loops, parses malformed JSON, performs version-conditional writes, tracks queue acceptance, independently verifies commits, and controls admission with semaphores. Dependency delays use virtual time. The measurements cover attempt counts, write events, and task state.

Deterministic fault injection and online conditional probability answer different statistical questions. A script that forces both attempts one and two to time out fixes the observed repeat-failure ratio at 1.0 by construction; it verifies control invariants such as budget exhaustion, idempotency-key reuse, and controlled stopping rather than measuring real dependency failure persistence. Conversely, injecting independent Bernoulli errors at $p=0.1$ manufactures $r=0.1$ by design, hiding correlated overload regimes where conditional failure probability $r$ climbs sharply (as in the 0.9 illustration above).

Estimating online retry failure from production logs requires separating two estimands: the failure probability among observed retries (whose denominator covers first failures actually retried, stratified by fault domain, delay, and eligibility, with unretried calls outside the denominator) versus the counterfactual conditional failure probability across all first failures under a uniform retry policy.

Conflating these two estimands introduces selection and censoring biases. First, circuit-breaker and deadline censoring: first-attempt failures blocked from a second attempt by an open breaker or an expired deadline yield no second observation, so counting them as successful retries or dropping them distorts the counterfactual estimate and bounds generalization. Second, error-class mixing: pooling transient timeouts, HTTP 503 service-unavailable responses, and non-retryable HTTP 400 schema rejections blends transient jitter with permanent refusals into an average that cannot guide retry tuning.

Third, backoff-interval dependence: under short microbursts, conditional failure probability $r(\Delta t)$ declines as backoff delay $\Delta t$ widens, whereas under sustained capacity saturation $r(\Delta t)$ stays elevated across seconds or tens of seconds. Deterministic faults in Tables 28.2 and 28.3 test the attempt limits, authorization rules and pool isolation. Production telemetry answers a different question. Stratifying retries by dependency, error code and backoff interval $\Delta t$ gives an empirical estimate of $r(\Delta t)$ for calibrating retry limits, backoff schedules and circuit breakers.

Table 28.3 compares scenario assertion results across the three configurations for all eight fault classes.

<a id="tab-28-3"></a>

**Table 28.3** Control assertions for eight fault classes

| Assertion | No protection | Bounded retries | Single-attempt budget with resource isolation |
| --- | --- | --- | --- |
| Downstream attempts for one timeout or slow tool | 27 | 3 | 1 |
| Commit despite missing approval or a stale write | Yes | No | No |
| False success response treated as completion | Yes | No, outcome unknown | No, outcome unknown |
| Marked for recovery after disconnection | No | Yes | Yes |
| Healthy request admitted while the slow tool holds a slot | No | No | Yes |
| Cases reaching a controlled state | 0/8 | 8/8 | 8/8 |

In Table 28.3, degraded operation, a format repair, a safe stop, an unknown outcome, and pending recovery all count as controlled states. Both protected configurations brought all eight cases under control. In the disconnection case, the script sets `queued` to true in memory and records `recoverable`. It does not recover a task after a process restart. To test the queue assertion in Table 28.2, interrupt the process after durable acceptance, restart it, and check redelivery and the final outcome against the original task ID.

For both the timeout and the slow tool, the three configurations recorded 27, 3, and 1 downstream attempts, including the initial call. The preset budget limits the third configuration, `isolated_circuit`, to one attempt. The script records `circuit_open` only after the loop ends and sends no further requests, so the test cannot show whether an open circuit actually blocks calls. A separate probe using two semaphores shows that a healthy request can acquire a slot in another pool while the slow tool holds its slot.

This 24-record local experiment therefore carries a well-defined generalization boundary. Its reproducible offline runs verify three control invariants: task-level attempt budgets compress 27-call layered amplification down to 3 or 1 attempts, plan and state checks prevent unapproved or stale commits, and separate semaphores preserve healthy-pool admission. Production readiness still requires two integration drills beyond the offline script: sending subsequent new requests after the circuit opens to confirm rejection and stepped half-open probing, and killing and restarting a worker after durable acceptance to verify redelivery and external ledger reconciliation without loss or duplication.

Inspect the state changes for each fault. For format drift, check the initial parse error and inspect the object after bounded repair. Reject stale writes and plans missing approval, and verify that the write count stays at zero. If a tool reports success while the commit flag remains false, keep the outcome unknown and check external state independently.

Pair fault cases with healthy controls. A valid object should parse, a write with a matching version should succeed, and an isolated pool should admit normal traffic. Rejecting every request could make all eight faults look contained while leaving the service unusable. The experiment already checks admission to the healthy pool. Extend it with an allowed path for each remaining case, keeping the same state and business assertions. Retain evidence of both intervention and normal completion.

Bringing a failure under control is only the first step in recovery. After reclassifying a false success as unknown, query the original operation ID. Once the queue accepts work again, resubmit valid tasks. After a version conflict, read the new state and recompute. For each controlled state, specify the next action, the component responsible, and the maximum wait. If nobody handles an expired wait, the system has only exchanged an incorrect submission for an unattended backlog. The recovery protocol still needs work.

Combine faults one dependency at a time. Test the timeout budget, then add queue redelivery and check whether the same intent still has a single limit on downstream attempts. Test version conflicts, then expire a lease and check whether a stale worker can bypass the current fencing token. Change only the declared factors. Save the configuration differences and full event history so a comparison with each single-fault baseline can reveal where two controls lost track of state.

Inject the fault upstream of the control under test. To test a conditional write, have two tasks read the same version. Let one write before the other attempts to commit. Fabricating a “conflict rejected” event bypasses the storage check altogether. To test false success, have the submission API report success without creating the external object. Check whether an independent lookup catches the discrepancy. Using the same tool result to establish both submission and acceptance defeats the test.

Verify the injection itself. Did virtual time exceed the model call’s deadline? Did the slow tool hold the designated slot? Did the schema test send the intended version? Did the queue disconnect after the acceptance record was saved? Log the trigger and the event under test. Report runs in which the injection never fired separately. Otherwise, a test that never exercises the failure path could earn a perfect score.

Test how recovery proceeds from an unknown outcome after a false success. If a simulated lookup confirms completion, save the result without submitting again. If the service confirms it never received the request, proceed only while the deadline and authorization permit. If the lookup remains inconclusive, retain the unknown state and escalate. All three paths start from the same state and test how the controller chooses the next step.

Keep the single-fault results as baselines. Redeliver a queued task while a slow tool holds a slot and check that both deliveries share one attempt budget. Restart a worker during configuration rollback and check for mixed tool catalog versions. The number of possible combinations is large. Focus on shared state, shared resources, and handoffs between adjacent stages. State the risk each combination tests so that a failure points to a specific repair.

Virtual time lets a script advance each stage by a configured duration and reliably test whether the scheduler rejects a retry when too little time remains. It omits real network queues, operating system scheduling, and contention for connections. Use load tests to measure capacity and tail latency. Virtual time tests scheduling decisions. Real clocks measure performance under actual resource constraints. Label the time source and units for each set of results.

Add resource constraints to the simulation gradually. Start with semaphores and test whether the healthy pool admits requests when the slow pool is full. Then limit shared connections to see whether contention defeats thread isolation. Model resources that exist in the design. Fix gaps in the control logic and validate settings with real tools under controlled load before making throughput commitments.

Treat loss of observability as a reason to stop. If resource use, external state, or task counts become unavailable, suspend further injections and save the current state. Without those measurements, the team cannot tell whether the test is still within bounds. Clean up the sandbox and test receivers. Before the next run, confirm that no writes remain in flight, credentials have been revoked or reclaimed, and data has been reset as planned.

Moving from local simulation to staging drills requires raising environmental fidelity and containment guardrails together. Live network proxies and message brokers surface half-open sockets, consumer-group rebalances, and serialization timeouts that virtual time omits. Drills restrict injected perturbations to a defined synthetic-tenant allowlist and keep credentials physically isolated from production ledgers so no test traffic shares live payment or notification channels.

Every staging drill should close with an automated before-and-after state diff. Comparing residual test rows, active locks, and external sandbox objects confirms that no unreleased inventory holds or hung tasks remain before unlocking the next fault combination. Expressing teardown verification as automated assertions stops leftover artifacts from contaminating subsequent runs.

Build regression tests around invariants. Attempts must stay within budget, rejected candidates must never reach submission, and stale writes must never overwrite newer state. Terminated tasks must produce no further actions. Every unknown outcome needs a reference for verification. Tests based on these properties can tolerate changes to log wording and additional event fields.

## 28.5 Incident Timeline and Response Review

Work backward from a successful outcome to choose fault combinations. MOLLY, developed by Alvaro et al., uses data lineage and satisfiability analysis to identify faults that could disrupt an observed correct result. [10](#ref-28-10) List the messages, states, and commits the outcome depends on. Look for points where failures along those paths could interact.

### 28.5.1 Event Records and Possible Causes

Consider a fictional incident timeline. At 09:00, tool responses begin to slow. Controller timeouts increase at 09:02. At 09:03, retries rise at both the gateway and workflow layers. The queue reaches its alert threshold at 09:05. The team rolls back the prompt at 09:06, yet downstream load is still rising at 09:08. The times and events were constructed for this example and describe no particular company’s incident.

Load keeps rising after the prompt rollback, so the prompt change alone cannot explain the incident. The tool slowed before retries rose, consistent with a degraded dependency triggering retries. Check for exhausted quotas, a connection leak, or a surge in new tasks as well. Keep competing explanations open during the tabletop review. Timing alone cannot establish the cause.

The first configuration permits up to three attempts at each of three layers, for a maximum of 27 downstream calls. The second allows retries only at the controller, with at most three attempts per task; the other layers have no independent retries, so the maximum falls to three calls. This limits multiplicative amplification. Recovery time still depends on each timeout and backoff interval.

Spreading retries over time can reduce peak concurrency without changing the attempt limit. For writes, all three attempts must share one idempotency key. If the outcome is unknown, query the original operation first. A new key could turn a retry into a separate business request.

Table 28.4 pairs each observation in the fictional timeline with a working hypothesis, a proposed response, and a check on its effect.

In the 09:00 entry in Table 28.4, the first observation is a slower tool. The latency distribution and the number of outstanding requests help determine whether limiting concurrency has worked.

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

Revise the explanations as evidence comes in. If the pool showed signs of trouble before tool latency rose, investigate a local connection leak. If new tasks finish normally but the backlog drains slowly, examine queueing and deadlines. Attach the evidence to each row and identify which budgets, pools, or monitoring settings need to change.

To quantify amplification live during an incident, each telemetry record should bind `root_task_id`, `attempt_id`, parent call ID, the business idempotency key, and the remote operation ID. On-call dashboards can then compute the relative amplification ratio per dependency as total downstream calls divided by initial logical calls while tracing retry layers across parent–child links. In normal operation that ratio stays near 1.0; as an illustration, if it jumps to 4.5 or 12.0 around 09:03, responders get an immediate amplification alert and can inspect parent–child traces and per-layer attempt counts to pinpoint which retry layers dominate load.

Correlation keys also separate frontend resends, controller retries, and gateway retries into distinct counters. Amplification concentrated at the gateway points to network timeouts overlapping upstream retries, whereas amplification at the workflow layer indicates step failures re-triggering entire chains. Attributing retry volume to the exact layer lets responders disable the redundant retry layer at 09:09 without removing legitimate single-layer fault tolerance.

### 28.5.2 Response Sequence and Verification of Side Effects

At 09:09, limit admission to the slow tool’s pool and verify that the active call count stops growing. Disable retries at redundant layers and check that each task stays within its attempt budget. Keep essential queries available in read-only mode. Show users which data is temporarily unavailable and route writes to the verification queue.

Once the dependency recovers, admit a few probe tasks. Confirm that latency and errors are back within acceptable limits before gradually draining the backlog. Account for successful, failed, canceled, and unresolved tasks separately. Discarding accepted tasks to empty the queue breaks that accounting. Keep every task traceable while a user awaits its result.

Identify the tasks that depend on the slow tool. Pause nonessential work, limit concurrency, or restrict functionality to reduce demand. Adding workers could send more traffic to an overloaded dependency. Before scaling, locate the bottleneck in the local threads, connection pool, or external service.

Three attempts include the initial call. Three retries allow four attempts. Across three layers, those settings permit up to 27 and 64 downstream calls, respectively. Define `attempt_count` consistently in configuration, documentation, and metrics.

Jitter spreads arrivals over time but does not reduce the maximum attempts per task. During a prolonged outage, retries can still exceed capacity after backoff. Allocate a retry budget proportional to initial requests and return a recoverable failure when it is exhausted. Use load tests to choose the proportion and time window for each service.

A timeout tells the controller only that it received no complete response. The server may have yet to process the order or may already have committed it. Mark the task `outcome_unknown` in the recovery queue and retain the idempotency key, parameter fingerprint, and call time. Look up the original operation before retrying, compensating, or requesting manual review.

Compensation can fail too. Deleting a local order cannot recall a shipment, and funds may settle asynchronously. Record the original action, compensation request, confirmation, and final business state. Show users what is known and what remains unresolved. A request for compensation alone does not establish recovery.

Resume only work that is still valid. Recheck cancellations, expired approvals, and changes to data versions. Disregard any clearance that predates those changes. Drain the queue below the downstream service’s safe capacity to avoid tripping the breaker again.

Record the trade-offs of each intervention. Disabling retries at one layer reduces downstream traffic but may temporarily increase user-visible failures. Isolating a slow tool restores healthy requests while dependent tasks wait. Resist the temptation to reinstate unsafe retries just to improve every metric at once. Contain the incident first, then restore capabilities one by one. Assess each stage against its own objectives.

Record where each configuration change actually took effect. Disabling retries on one worker leaves other instances on the old settings, and aggregate charts may obscure the difference. Compare configuration hashes across instances and check whether new attempts fall as expected. Temporarily exclude unverified instances from scheduling until you can reconcile the running configuration with the intended one.

### 28.5.3 Postmortem Findings and Verifiable Actions

The review identifies overlapping responsibility for retries, no task-wide attempt limit, and a prompt rollback that left the backlog untouched. The initial slowdown still needs an explanation. Separate confirmed findings from open and disproved hypotheses.

The cascading failure mechanism helps explain the retries at multiple layers and the backlog on the timeline. The fault matrix translates these explanations into controlled perturbations and assertions about the resulting states. [2](#ref-28-2) [3](#ref-28-3)

Test the hypothesis that the prompt update caused the timeouts. Did tasks using the old prompt also slow down? Did tool latency rise before the release? Did request volume remain abnormal after rollback? State what the evidence supports and distinguish the trigger from factors that amplified it.

Tie each action item to a control that failed. Repairing a slow tool, assigning retries to one layer, and propagating the remaining time downstream each require a different acceptance check. Give each action an owner, a due date, and a testable condition. For example, downstream attempts must stay within budget. Once cancellation takes effect, the gateway must not submit new side-effecting operations for the task. Reconcile every operation already submitted and record the result.

Use counterfactuals to identify what amplified the failure. If the tool stayed slow and each operation had just one attempt, would downstream calls still multiply? If the retry policy stayed unchanged but expired tasks were removed, would the queue still cross the alert threshold? Examine the recorded timeline and test the alternatives in a simulator. A fix that reduces losses may explain how the incident spread without explaining why the tool slowed down. Assign separate work items for the slowdown and retry amplification where appropriate.

In this scenario, mitigation begins at 09:09. Suppose instead that at 09:03 the gateway and tool runtime had stopped retrying, leaving only the controller’s three attempts. Section 28.2.2 gives an upper bound of 27 downstream calls per task under the original policy. The change lowers that bound to 3, a reduction of 88.9%. Actual traffic savings depend on how many attempts would have failed. To assess a second intervention, replay the queue from 09:05 with expired tasks removed and compare the load during recovery against the same trace with those tasks retained.

Test the cancellation fix with two controlled sequences. First, make cancellation take effect before the conditional write and verify that the stale request is rejected. Then let the external service commit, interrupt the acknowledgment, and request cancellation. Verify that recovery finds the original outcome without submitting the operation again or reporting that it never took effect.

Customer support and operations should use the same recovery register. If support tells a customer that an order is awaiting confirmation, the register should identify the order and the next planned check. Update the customer’s view when the on-call engineer confirms completion. Separate model summaries could lead one channel to report cancellation while another proceeds with shipment. Tailor the wording to each audience and base every status on the same recorded events.

Record what the team knew at each decision point. At 09:09, full slots and rising retries might have justified limiting concurrency before anyone knew why the tool had slowed. Add the external capacity finding when it is confirmed. Presenting it as known at 09:09 would make the decision look simpler than it was and conceal gaps in monitoring. Keep observations, decisions, and subsequent verification distinct.

## 28.6 State Recovery, Acceptance, and Ongoing Reliability

Restarting a process only establishes that it is running. Check that affected tasks have stabilized, duplicate writes have been resolved, users can resume work, the queue is within safe limits, alerts have cleared, and the data audit is complete.

Measure recovery from the first impact on users until every business assertion passes. Starting at alert acknowledgment and stopping at process startup understates detection delays and data repair time. The reliability budget should specify allowable failures, time in degraded operation, and recovery objectives. If the budget is running out too quickly, pause high-risk changes and address the leading cause of failure.

### 28.6.1 Business Objects and Event Replay

Sagas organize long-running transactions into subtransactions that may be interleaved. When some steps fail, compensating transactions handle the resulting state. [5](#ref-28-5) Application recovery must define how to handle each committed step and record both the commitment status and the status of any compensation. For physical goods, notifications, or asynchronous financial processing, verify compensation against the relevant business requirements.

Classifying steps in long-running agent sagas by reversibility clarifies recovery direction. Compensable steps such as drafting a recommendation or reserving inventory can be undone by inverse actions if later stages fail. A pivot step such as irreversible payment capture or outbound email dispatch cannot be rolled back in place once committed. Retriable steps after the pivot, such as updating local audit ledgers or status notifications, recover by moving forward idempotently.

Identifying the pivot step determines where controls belong. Approval checks, cancellation gates, version preconditions, and fencing tokens pre-verify ahead of the pivot and, following Section 28.1.5, atomically re-check mutable authorization, cancellation, version, and generation conditions at the commit boundary. Once an agent crosses the pivot, recovery does not rewind state to the start; instead, it completes downstream bookkeeping forward or opens a separate business compensation intent such as a refund or return, keeping local records consistent with external ledgers.

One incident can affect several tasks, and several tasks can act on one business object. Counting by `task_id` alone can hide duplicate orders or overlapping updates. Link each task instance to its business intent, external object, and idempotency key in the recovery register.

Classify operations by outcome. Recheck unsubmitted operations before proceeding. Leave confirmed commits alone and recover missing responses for commits that succeeded. Check partially completed operations for consistency, track compensation separately, and query unknown outcomes before acting. Returning every failed task to the original queue risks duplicate writes.

Replay the event log to rebuild internal state without sending emails or issuing payments again. Where trusted submission records exist, restore only the associated state. Verify missing records independently, even if the model previously reported success.

Cross-check gaps in the log against external ledgers or business services. Mark unresolved facts explicitly. Inventing events to complete the timeline undermines later audits. Assign each open question an owner and a deadline in the recovery report.

Model compensation as a separate operation with its own business intent. Deleting a local record cannot recall a shipment, and a refund request may be accepted before the funds settle. Link the two operations in the recovery register, keeping separate states, idempotency keys, and external confirmations. Preserve the original transaction even if compensation fails. Tell users whether to request a return, wait for funds to arrive, or seek manual review.

Use status queries in place of external actions during replay. When the log reaches an email request, look up the original operation and restore the local result without sending another message. Only a separate, controlled execution step may decide to send it after confirming that the original was never submitted. Separate entry points for reconstruction and execution prevent maintenance scripts from triggering real actions. In a drill, use a synthetic receiver and verify that the external action count stays unchanged across replay.

Track ownership in the recovery register. Assign unresolved object O-77 to a verification worker and allow another to take over when the lease expires. At a manual handoff, record the findings and which service responses are still missing. Use conditional updates and deduplicate actions when several responders handle the same object. Recovery work can outlast the outage. Keep owners and alerts in place even after the main incident closes.

### 28.6.2 Recovery Metrics and Follow-Up Maintenance

Falling dependency error rates, shrinking queues, and healthy processes show technical recovery. Business recovery requires evidence that users can retrieve correct results, no one was charged twice, and cancellations took effect. Define the evidence needed to close an incident in the runbook beforehand. Keep those criteria in force when technical metrics improve.

Define the start and end of each recovery metric consistently. The interval from first user impact to successful completion of all business checks covers detection, decision-making, technical recovery, and data verification. The interval from alert acknowledgment to process restart captures only part of that work. Reports can include both measures if each has a distinct name and definition.

Turn each design flaw identified in the postmortem into a specific work item. A missing global retry budget calls for a controller change. An inability to query uncertain side effects calls for a tool interface change. An untraceable release version calls for a telemetry change. Once each item is complete, demonstrate the control with a fixed test case or a configuration review.

Preserve the conditions that made the incident possible when writing a regression case. A test that merely times out a tool may miss the interaction between retries and a backlog. Specify the delay, the layer responsible for retries, concurrency limits, and business assertions so future maintainers can see why the safeguards matter.

Trace one user task through its models, state stores, tools, queues, and external systems. At each step, ask what happens if the deadline passes, the outcome remains unknown, or the same request arrives again. These questions often expose gaps in interface contracts.

Check which connections, log writers, or locks a dedicated thread pool still shares. Do any dependencies reverse direction during failure? Could a monitoring outage prevent the team from checking a stop condition? Define how the system should degrade if a safeguard itself fails, and record that behavior in the runbook.

Every failure state needs a next step, whether retry, wait, manual review, compensation, or termination. Verify each recovery action against external state, task status, resource use, and the result the user sees. Tasks without a next step accumulate. Recovery without verification can end too early.

Reconcile sets as well as counts. A system may accept 100 tasks and record 100 rows of final states yet duplicate one task and omit another. Compare sets of stable intent IDs and check for missing entries, duplicates, and orphaned external objects. Then group tasks by business object to identify duplicate orders and operations that overwrote one another. Matching counts are an initial signal. Object-level reconciliation reveals the actual effect on users.

Before closing the incident, capture a final verification snapshot covering active restrictions, resolved dependency versions, the remaining valid backlog, unresolved side effects, and results for critical user journeys. Reopen recovered capabilities. Assign each unresolved item an owner and a time for the next lookup. Schedule a review of temporary rate limits and circuit breaker settings so the system does not remain in incident mode indefinitely. The next shift can then verify the closure decision independently, and the postmortem can distinguish facts known at recovery from later discoveries.

Prioritize reliability work by impact. Occasional formatting errors may need only local repairs, while a handful of unresolved writes can each take hours of manual verification. Weigh user impact, recovery time, duplicated work, and critical risks. Ranking by frequency alone can put minor errors ahead of transactions left unresolved for hours.

Ask someone who took no part in the incident to test the runbook. Can they identify the retry owner, count attempts per task, find the external lookup interface, determine where cancellation takes effect, and verify recovery? Add whatever required an oral explanation from the author, then repeat the drill.

Watch for duplicates after service resumes. Backlogged tasks, redelivered messages, and delayed callbacks can arrive after the main failure clears. Reject stale state transitions, retain idempotency records throughout the recovery window, and keep checking unresolved objects. Clearing deduplication records when the incident closes could let a late message repeat a side effect.

Restoring a backup can bring back stale state. An order completed externally may appear unsubmitted after a local restore to an earlier snapshot. Reconcile the restored data against external operation records or an independent ledger. Use the original idempotency key to find the completed order. Include a drill in which the external system advances while local state rolls back.

Have another maintainer verify recovery using only the recorded evidence. Starting with a user-visible symptom, they should be able to find the task, trace the first failed call, count downstream attempts, locate the status lookup for an unresolved object, and confirm the result. Any step that depends on the author’s memory reveals a gap in the interface or records. Fix that gap before adding more general advice.

Recovery statistics also depend on the observation window. Suppose three runs entered an unknown-outcome state. Two outcomes were established before the cutoff, and one is still pending. If the first two runs recovered correctly without duplicate effects, the recovery rate for the window is 2/3 under [MET-022 in Appendix B](../appendix_b_metrics.md#met-022). A confirmed business rejection counts as a resolved outcome. Whether it satisfies the original task depends on the objective. Subsequent reconciliation should retain the original window record and the time of the new finding.

Recovery records for the slow tool can distinguish new tasks from unresolved work during the incident. Normal behavior on new requests establishes a usable path. Earlier operations, compensations and final business states require individual reconciliation to determine whether recovery introduced duplicate effects.

These recovery metrics should bind directly to release gates through an enforceable reliability-budget policy. Runbooks can specify three tripwires: windowed MET-022 recovery rate dropping below its floor, unresolved `outcome_unknown` objects aging past the reconciliation ceiling, or production retry share persistently exceeding its traffic budget. Breaching any tripwire pauses high-risk tool and prompt rollouts and redirects engineering effort toward fixing amplification paths and reconciliation interfaces until metrics remain stably within bounds.

## Chapter Summary

Agent failures propagate across six coupled layers covering models, plans, state, tools, runtime execution, and configuration; when layered retries, expanding prompt context, and queue backlogs reinforce one another, localized slowdowns escalate into metastable overload and cross-layer dual bottlenecks. Diagnosis starts by scoping business impact before tracing the earliest deviation, placing verifiable external snapshots, correlation identifiers, and causal event sequences ahead of model self-reports while using fault trees, conditional version writes, monotonic fencing tokens, and commit-boundary cancellation checks to control concurrency races and orphan work.

Containing propagation and protecting external side effects depend on end-to-end deadline propagation, shared attempt budgets, jittered backoff, idempotency keys paired with natural uniqueness constraints on business tables, parameter fingerprints, and independent status-lookup APIs. Together these controls stop slow dependencies from triggering retry storms or turning unknown write outcomes into duplicate orders. Admission limits, reserved-floor resource isolation, gray-failure circuit breakers, stepped half-open probes, and backlog-paced release keep faults bounded while presenting degraded states transparently to users.

Validation and ongoing reliability combine deterministic fault injection with stratified production telemetry: offline injection verifies hard safety invariants such as attempt ceilings, zero unapproved commits, and pool isolation, whereas telemetry bucketed by dependency, error code, and backoff interval calibrates empirical repeat-failure probabilities. Postmortems apply counterfactual analysis to quantify each mitigation's marginal effect, and after process recovery teams close incidents only when saga pivot boundaries, set-level object reconciliation, windowed recovery metrics, and reliability-budget release gates confirm that external facts, local state, and follow-up safeguards align.

## References

<a id="ref-28-1"></a>

[1] Basiri A, Behnam N, de Rooij R, Hochstein L, Kosewski L, Reynolds J, Rosenthal C (2016) Chaos Engineering. IEEE Software 33(3):35–41. <https://doi.org/10.1109/MS.2016.60>. [author’s manuscript](https://arxiv.org/abs/1702.05843).

<a id="ref-28-2"></a>

[2] Ulrich M (2016) [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/). Site Reliability Engineering, Chapter 22.

<a id="ref-28-3"></a>

[3] Brooker M (2019) [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/). Accessed 2 December 2026.

<a id="ref-28-4"></a>

[4] Featonby M (2021) [Making retries safe with idempotent APIs](https://builder.aws.com/content/3Ev0BENTyBr0XxzRk5FDZzgNYos/making-retries-safe-with-idempotent-apis). AWS Builder Center. Accessed 30 December 2026.

<a id="ref-28-5"></a>

[5] Garcia-Molina H, Salem K (1987) [Sagas](https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf). Proceedings of ACM SIGMOD 1987, 249–259. DOI:10.1145/38713.38742.

<a id="ref-28-6"></a>

[6] Gray C G, Cheriton D R (1989) [Leases: An Efficient Fault-Tolerant Mechanism for Distributed File Cache Consistency](https://web.eecs.umich.edu/~mosharaf/Readings/Leases.pdf). Proceedings of the Twelfth ACM Symposium on Operating Systems Principles, 202–210.

<a id="ref-28-7"></a>

[7] Kleppmann M (2016) [How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html). 2016-02-08.

<a id="ref-28-8"></a>

[8] Fielding R T, Nottingham M, Reschke J (2022) [HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html). RFC 9110, Sections 9.2.1–9.2.2. DOI:10.17487/RFC9110.

<a id="ref-28-9"></a>

[9] Forero Cuervo A (2016) [Handling Overload](https://sre.google/sre-book/handling-overload/). Site Reliability Engineering, Chapter 21.

<a id="ref-28-10"></a>

[10] Alvaro P, Rosen J, Hellerstein J M (2015) [Lineage-driven Fault Injection](https://people.ucsc.edu/~palvaro/molly.pdf). Proceedings of ACM SIGMOD 2015. DOI:10.1145/2723372.2723711.

<a id="ref-28-11"></a>

[11] Little J D C (1961) [A Proof for the Queuing Formula: L = λW](https://pubsonline.informs.org/doi/10.1287/opre.9.3.383). Operations Research, 9(3):383–387. DOI:10.1287/opre.9.3.383.
