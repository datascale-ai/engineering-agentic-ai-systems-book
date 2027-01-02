# Chapter 22: Agent Orchestration and Execution Runtimes

## Abstract

Orchestration specifies dependencies, scheduling allocates scarce resources, and the runtime governs execution and cancellation. This chapter derives concurrency and queueing constraints from readiness conditions and service demand and analyzes tenant isolation, deadlines, and worker takeover after failure. A local asynchronous simulation of 50 tasks for two tenants illustrates the trade-offs among completion, occupancy, and tail latency. Task termination, resource release, and reversal of external effects require separate evidence.

## Keywords

Asynchronous runtime · Backpressure · Structured concurrency · Tenant isolation · Cancellation propagation · Failure recovery

The [task graph in Chapter 9](../part3/ch09_task_decomposition_planning.md) defines execution dependencies, and the [external action semantics in Chapter 12](../part3/ch12_action_execution.md) define business effects. The runtime implements both within resource and lifecycle constraints. This chapter develops the design, then uses a Python standard-library simulation to examine resource limits and outcomes when local scheduling interacts with tool waits.

## 22.1 Task dependencies and resource scheduling

### 22.1.1 From dependencies to feasible schedules

A task graph admits a family of execution orders. A node requiring all predecessor results becomes ready when the last input arrives. A node accepting any qualifying result may proceed as soon as one input passes validation. Identical edges can therefore imply different degrees of parallelism and different waiting times. The second rule leaves the system responsible for outstanding branches, particularly those that have already issued external requests.

Once the first qualifying branch passes validation and advances the successor node, remaining in-flight branches must be handled according to their side-effect class. For read-only retrieval or candidate-generation branches, the runtime should issue cancellation immediately to reclaim connections, execution slots, and model quotas. For write-capable branches that modify external state, speculative first-wins dispatch should not be used unless the business contract explicitly allows compensating redundant branches; otherwise local speedup produces duplicate writes and costly reconciliation.

The ready set describes work that could logically begin. The scheduler selects a feasible subset under resource constraints. A request may require a connection, tenant quota, and a tool permit simultaneously. If workers acquire connections before queueing for permits, the wait contributes to connection occupancy. The position of the admission point changes the demand observed by downstream components.

Consider a constructed two-resource example. Suppose a tool call takes $S = 100$ ms of active service time and the downstream connection pool holds 10 connections. If workers borrow a connection first and then queue an average of $W_{\text{permit}} = 300$ ms for an execution permit, each call occupies its connection for $S + W_{\text{permit}} = 400$ ms, cutting connection-limited throughput capacity from 100 calls per second to 25 calls per second (actual system throughput may still be capped by tool permits). Deferring connection acquisition until all execution permits are granted restores connection occupancy to actual service time without adding hardware.

### 22.1.2 Equal opportunities and equal resource shares

Alternating between two tenants can give each the same number of starts. Suppose requests hold an exclusive device for 10 and 90 milliseconds respectively. After ten rounds the tenants have occupied it for 100 and 900 milliseconds. A service priced by device time should account for this difference in its measure of fairness. A strict waiting limit for short requests also requires examining arrivals immediately after a long request starts.

Charging estimated cost against a quota can regulate long-run shares, but estimation errors accumulate. A scheduler can reconcile balances against actual usage on completion and limit the length of a single nonpreemptible operation. Reconciliation changes subsequent allocations. The second control bounds the time until the current holder yields the device. Long-run shares alone say little about individual deadlines.

The unit of service changes the interpretation of fairness. For two equally weighted tenants with continuous backlogs and service allocations $x_1,x_2$, Jain's index [1](#ref-22-1) is $J=(x_1+x_2)^2/[2(x_1^2+x_2^2)]$. Letting $r = x_2 / x_1 > 0$ denote the allocation ratio between the two tenants yields the closed form

$$
J(r) = \frac{(1+r)^2}{2(1+r^2)}.
$$

Over the ten alternating rounds above, counting starts gives $r = 1$ and $J(1) = 1$. Counting device time gives 100 ms versus 900 ms, or $r = 9$, so $J(9) = 100 / 164 \approx 0.61$; as $r$ grows larger, $J(r)$ approaches its lower bound of $1/2$. The same trace supports opposing fairness verdicts depending on whether the service metric counts scheduling opportunities, device occupancy, or the fraction of submitted demand served.

Even when start opportunities achieve $J = 1$, per-request waiting bounds still depend on nonpreemptible work granularity. On a single nonpreemptible device, if a 10 ms short query arrives right after a 90 ms long request enters service and is scheduled next, it can still wait up to 90 ms before starting, pushing its end-to-end duration to 100 ms, ten times its own service time. A single nonpreemptible quantum bounds only the remaining block from the current occupant rather than general queueing wait, so capping slice length must be paired with queue bounds or dedicated short-query slots.

With reservations, service time can first be divided by the contracted share. A tenant with insufficient demand may leave its reservation unused without experiencing exclusion. Conversely, giving each tenant one millisecond also yields an index of 1. Aggregate completion counts alone cannot separate lack of ready work from repeated scheduler exclusion, so each dispatch decision should record the ready set, total service delivered, and longest uninterrupted wait to inspect demand, utilization, and starvation separately.

### 22.1.3 Congestion under fan-out

Consider a hypothetical enterprise policy assistant serving two tenants. Alpha mostly submits individual travel queries. Beta compares multiple policies in batches at month end. The engineering team replaces the synchronous loop with asynchronous calls so a slow tool will no longer block other requests. In a demonstration, a single task can consult five sources in parallel, substantially reducing its wait.

Concurrent arrivals change the result. Beta submits eight audits in succession. After planning, each issues five queries, making forty steps ready. Some wait for a legacy enterprise resource planning (ERP) interface and keep connections occupied. Alpha's short queries queue behind this work. When an employee presses Cancel, the application places the cancellation message at the back of the same queue. The interface says “Stopping” while execution continues.

**Fan-out changes the unit of resource demand.** Ingress monitoring sees eight requests and downstream systems see forty calls. If one quarter of those branches time out and retry once, cumulative execution attempts climb to fifty. Each active branch simultaneously holds a network connection, step context, and response buffer, with peak concurrent occupancy determined by how those attempts overlap in time, so eight ingress tasks conceal forty to fifty cumulative call attempts underneath. Tasks, steps, attempts, and active calls describe different properties and need separate measures.

An asynchronous coroutine can yield its thread while waiting for input or output. The connection, quota, downstream service capacity, and task state can remain occupied. Switching a blocking call to `async` reduces one local cost of waiting and leaves external capacity unchanged. If cancellation shares the congested data path, a longer queue delays the stop signal further, depriving the system of timely load shedding precisely when backlog peaks.

### 22.1.4 Responsibilities of orchestration, scheduling, and the runtime

Orchestration specifies relationships among steps, such as consulting five policies before synthesizing a conclusion. Scheduling assigns resources to ready steps, such as admitting Alpha's short queries first. The runtime manages the execution lifecycle, including connections, deadlines, cancellation, exceptions, state handoff, and cleanup. Each function depends on the other two and handles a different decision.

A statically valid directed acyclic graph (DAG) establishes valid dependencies and leaves the timing of resource allocation open. A tightly bounded thread pool restricts concurrent execution but has no knowledge of which business steps may be canceled, which failures can be retried, or whether a write took effect. The runtime design has to connect task semantics to resource constraints.

Table 22.1 distinguishes the objects involved.

<a id="tab-22-1"></a>

**Table 22.1** Objects from business request through execution

| Object | Example | Typical counts | Question |
| --- | --- | --- | --- |
| Task | A policy audit request | Received, accepted, completed, and rejected tasks | Did the system achieve the user's goal? |
| Step | Look up one policy or create one ticket | Ready, waiting, and active steps | Which dependencies are satisfied and which resources are available? |
| Attempt | First call and retry of one step | Attempts, error classes, and budget consumed | Is this a new effect or a retry of the same one? |
| Execution resource | Connection, slot, or sandbox | Current and peak occupancy | Who holds it and when must it be released? |
| External business effect | Ticket record, email, or payment | Committed, unknown, and compensated effects | What persists after the local task ends? |

The design and experiments keep these categories separate. A task rejected for overload may have completed planning or earlier work before requesting resources for a later fan-out. Rejection metrics must identify which stage rejected the work.

If the orchestrator starts every branch without consulting the scheduler, the runtime can exceed its concurrency limit. A different failure occurs when the scheduler silently drops a required step. A join that checks only whether the queue is empty can then report success with evidence missing. The join must account for each required predecessor, including any explicit rejection.

## 22.2 The execution lifecycle and fault boundaries

### 22.2.1 From ready nodes to controlled execution

A minimal executor repeatedly identifies nodes whose dependencies are satisfied, executes them, stores results, and updates successors. In serial execution, controlling the number of resources is straightforward. When several nodes are ready simultaneously, the executor also needs a policy for allocating resources.

Consider a task that reads an assignment, consults five policies in parallel, and combines the results. After reading, five queries become ready. With two tool slots, two can run and three wait. As a query completes, the scheduler releases its slot and selects the next ready node. The join step waits until all five predecessors reach the specified completion state. If one source fails, the task contract determines whether the system may combine the remaining four. A free slot does not authorize skipping a dependency.

Tracing those five queries across two slots highlights how state transitions couple to task contracts. While the first two queries execute, the next three wait in the ready state and the join node remains blocked on unmet dependencies.

If the third query fails for lack of permission or a downstream error before another in-flight query finishes under a strict all-five contract, the orchestrator moves the task into failure teardown, cancels any queries not yet started to free their queue positions, and signals cancellation to in-flight branches. Under a four-of-five quorum contract, the remaining two proceed and the join node becomes ready once four valid results arrive. The scheduler allocates slots within the contract's feasible set without altering join semantics.

Three states follow from this distinction. Nodes with unmet dependencies are ineligible for scheduling. Ready nodes without resources wait for scheduling. Nodes with resources enter execution. Recording all three as pending obscures dependency delay, queue time, and service time, and makes it harder to locate where cancellation occurred.

The executor also needs a control path that can change the lifecycle. On user cancellation, a deadline, or service shutdown, it should stop issuing new work and handle waiting and running nodes. If cancellation queues behind the five queries, heavier load delays stopping precisely when the control path is most needed. Reserve a separate queue or scheduling opportunity for the control plane, with model and tool calls on the data plane.

In Fig. 22.1a the cancellation channel reaches two recipients. The scheduler stops dispatching steps for the canceled task. The workers request cancellation of the steps already in progress. Section 22.5.1 specifies the queue and concurrency limits for the bounded policy. If a process stops after an external write but before recording the reply, the recovery path in Fig. 22.1b uses the original operation ID to query the resource.

![Cancellation bypasses the queue to stop dispatch and signal workers. The simulator logs progress in memory. A recovery design saves the write intent and ID before dispatch, then uses that ID to verify the outcome after restart.](../../images/ch22/fig-22-01-runtime-fault-domains-sample-en.svg)

<a id="fig-22-1"></a>

**Fig. 22.1** Runtime control and recovery. (a) Solid arrows show work and data flows. Dashed arrows carry cancellation signals. The local simulation records progress in memory. (b) To recover after a restart, the system must persist the write intent and operation ID before dispatch

The two cancellation paths in Fig. 22.1a can still share a failure mode. If work and cancellation run on the same event loop, a long synchronous parsing or compression operation can delay both. If the system must tolerate an unresponsive worker process or memory exhaustion, an independent supervisor needs a way to terminate workers and check the outcome of their operations.

### 22.2.2 Adapters and resource ownership

Model and tool adapters translate external protocol outcomes into internal results such as success, explicit denial, rate limiting, timeout, or unknown outcome. Turning every exception into an empty string leaves the scheduler without the information needed to decide whether to retry or reconcile state.

A subtler error classifies client timeouts or broken connections as safe-to-retry failures. For read-only lookups that adds overhead, whereas for external writes it can create duplicate records when the upstream server already committed. Adapters must therefore separate confirmed non-execution from unknown outcomes while declaring connection lifetimes, call timeouts, and side-effect classes.

Assign resource lifetimes to explicit owners. Request-scoped objects should be released when the request ends. The service should own its shared pools. Write receipts should remain available until outcome reconciliation is complete. A single task object that owns all three can close shared connections or erase recovery evidence on cancellation. Clear ownership limits cleanup to the resources that belong to the relevant scope.

For a shared tool adapter, the service creates the pool at startup and registers its shutdown callback. Tasks borrow connections and return them when done. On shutdown the service applies two-phase draining: it first closes ingress admission and waits up to a grace deadline for in-flight calls to complete or observe cancellation, then closes the underlying pool. Write receipts must be persisted to durable storage before releasing worker memory. If a callback fails, allow other cleanup steps to run and aggregate exceptions.

A service registry can register, look up, and replace adapters. Removing an entry leaves open the question of what to do with connections still in use. The registry describes access to an object. The ownership protocol decides when it may be closed.

### 22.2.3 Scheduling, resource, and business invariants

A cancellable runtime should satisfy three observable invariants. A new step may start only if its dependencies have been met and the task is still active. Every acquired resource has a release path. Task termination must preserve records of effects that occurred or whose outcomes are unknown.

Each invariant comes with concrete failure preconditions and verification signals. The scheduling invariant requires checking dependency satisfaction and non-terminated task status atomically before dispatch; it breaks when a scheduler acts on a stale readiness snapshot after cancellation arrives or omits mutual exclusion between transitioning to canceled state and starting a step. Verification distinguishes signal receipt ($t_1$) from the effective time of the atomic cancellation state transition ($t_2$), using that transition time as the boundary forbidding new dispatches.

The resource invariant requires every permit, connection handle, and sandbox instance to be released across completion, failure, timeout, and cancellation paths. It commonly fails during multi-resource acquisition: a task acquires a tenant permit, blocks waiting for a global slot, and receives cancellation without releasing the tenant permit in its exception path, or a failing cleanup callback skips remaining releases. Comparing cumulative acquisitions and releases per resource type and checking for zero residual handles after drain verifies this invariant.

The business-effect invariant requires recording write intent and an action-level idempotency key in a durable ledger before dispatching an external write. It fails if logging happens only after the remote call returns or if cancellation wipes an in-memory operation table, leaving committed writes untracked after a crash or timeout. Reconciling committed and outcome-unknown ledger entries against target business systems ensures that a locally canceled task retains traceable links to pending remote outcomes.

These three invariants often fail together under concurrent faults. A client timeout can trigger a retry in the same millisecond that the user cancels. Without serialization, cancellation can release the tenant’s permit and mark the task as terminated. The retry path may still read the old state and launch a second call. That call violates both the scheduling rule and the resource limit. Funneling state transitions, permit release, and retry dispatch through a single guarded state-machine transition preserves the local scheduling and resource invariants under races, while durable tracking of external writes still relies on write-ahead intent logging.

## 22.3 Deriving concurrency limits, queue sizes, and budgets

### 22.3.1 Service demand and capacity

First define the resource boundary. Consider execution slots for one tool. A call holds a slot until it receives a response or finishes local cleanup. Let $\lambda_{\mathrm{task}}$ be the task arrival rate into this workload and $M$ the number of attempts using this tool per task, including retries. If attempt $j$ occupies a slot for $S_j$, total service demand per task is $D_{\mathrm{task}}=\sum_{j=1}^{M}S_j$. For $C$ equivalent slots, estimate normalized offered load relative to capacity as follows.

$$
\rho=\frac{\lambda_{\mathrm{task}}\,\mathbb E[D_{\mathrm{task}}]}{C}
\approx\frac{\lambda_{\mathrm{task}}\,\mathbb E[M]\,\mathbb E[S]}{C}.
\tag{22.1}
$$

Equation (22.1) measures normalized offered load and equals mean slot utilization when the system is stable, lossless, and work-conserving; under overload $\rho$ can exceed 1 while actual utilization cannot exceed 1. The approximation factors demand into a representative mean attempt count and a representative service time. When mean service time is weighted across all executed attempts, total demand equals mean attempt count times attempt-weighted mean service time exactly. In practice, however, engineers often multiply mean attempt count by an unweighted per-task mean call duration; when slower tasks also time out and retry more frequently, positive covariance causes that product to underestimate true slot demand.

A constructed mixed-load example verifies this bias. Suppose half of the tasks are fast, taking 1 attempt of 0.1 s, and the other half are slow, taking 5 attempts of 0.5 s each due to retries. The per-task mean attempt count is 3 and the unweighted per-task mean call duration is 0.3 s, whose product yields 0.9 slot-seconds per task.

The actual expected demand per task is $0.5\times(1\times 0.1) + 0.5\times(5\times 0.5) = 1.30$ slot-seconds per task, corresponding to an attempt-weighted mean duration of $2.6/6 \approx 0.433$ s; the naive product understates slot occupancy by about 31%. Units must match as well: tasks per second multiplied by slot-seconds per task yields mean demand in slots, and dividing by available slots gives dimensionless $\rho$. This estimates mean load and provides no tail latency prediction.

**Example 22.1. Capacity under fan-out and retries.** At 2 tasks per second, an average of 3 attempts per task occupying a slot for 0.2 s each needs about 1.2 slots. With 2 slots, $\rho\approx0.6$. At 8 attempts per task, the requirement rises to 3.2 slots and $\rho\approx1.6$. If the system continues to admit work at the same rate without drops or degradation and the service rate is unchanged, backlog grows. The ingress task rate has stayed the same while average service demand has exceeded capacity.

Even $\rho<1$ cannot guarantee a service deadline. Bursts, long-tailed service times, resource contention, and correlated retries can produce large tail delays. Measure service times and quotas separately for models, read interfaces, and write interfaces. One concurrency limit rarely represents all these constraints.

Little's law relates the mean number of requests, effective arrival rate, and time in a stable system [3](#ref-22-3).

$$
L=\lambda_{\mathrm{eff}}W.
\tag{22.2}
$$

If the boundary includes queueing and service, $L$ is the mean number of requests within that boundary and $W$ the mean total time there. For only the waiting queue, use its mean size and waiting time. Where the system rejects requests, $\lambda_{\mathrm{eff}}$ must correspond to the requests crossing the measured boundary. Suppose 20 tasks arrive per second, eight are rejected immediately and 12 enter the system. At a mean residence time of 0.5 s per admitted task, $L = 12 \times 0.5 = 6$ tasks are present on average. Using the arrival rate of 20 would give 10 and conceal the 40% rejection rate. A growing backlog also invalidates a steady-state capacity argument.

Concurrency and rate represent independent limits. The second case in Example 22.1 requires 16 calls per second. With a downstream quota of 10 per second, even ten local slots cannot sustain all of that demand. Concurrency limits simultaneous occupancy. Rate limits bound calls issued per window. Tokens, bytes, and money can impose additional budgets.

### 22.3.2 Queueing, backpressure, and admission

A bounded queue absorbs brief bursts. When the service rate stays below the arrival rate, the designer must still choose among rejection, delay, degradation, rate limiting, and capacity expansion. Unbounded waiting postpones that decision until user timeouts or memory exhaustion.

Choose queue capacity alongside deadlines. In a simplified workload with similar service times, let $n_{\mathrm{ahead}}$ be the number of unfinished steps ahead across $C$ equivalent slots, $\bar{s}$ the representative step duration, and $t_{\mathrm{clean}}$ the time reserved for verification and cleanup. A rough mean-value turnaround estimate is

$$
\widehat{T}_{\mathrm{est}} = \left(\frac{n_{\mathrm{ahead}}}{C} + 1\right)\bar{s} + t_{\mathrm{clean}}.
$$

With 12 steps ahead, three slots, a representative duration of 0.2 s, and negligible cleanup, this estimate gives 0.8 s of waiting and 1.0 s to completion. An admission rule based on that estimate would reject a task with only 0.3 s remaining. The calculation treats queued work as divisible across slots. If all steps instead take the same time and all slots start idle, the actual waiting time is $\lfloor n_{\mathrm{ahead}}/C\rfloor\bar{s}$. With one step ahead and three idle slots, waiting is zero. Once slots are occupied, residual service times also matter. Neither expression gives a P95 guarantee.

Backpressure turns downstream capacity limits into a closed control loop rather than a single-point cap. A closed admission and backpressure loop couples three signals: active execution slot occupancy, bounded queue depth with estimated drain time, and an ingress gate enforcing tenant quotas and remaining deadlines. When execution slots saturate and projected queue wait nears remaining deadlines, the ingress gate should reject new arrivals or route them to background jobs while returning explicit backoff guidance instead of accumulating unbounded waiting coroutines outside the queue.

Open-loop throttling is a common production failure mode. If a team caps only an internal worker queue while an ingress gateway keeps accepting connections and buffering pending arrivals in heap memory, backpressure breaks at the first boundary and backlog moves into process memory and event-loop ready lists. Complete admission control places explicit capacity bounds and rejection exits at every waiting layer.

Under heterogeneous step durations, admitting work by raw queue count alone creates another blind spot. Suppose 20 ms quick lookups and 800 ms slow tool calls share a first-in, first-out queue capped at 20 items: a full queue of 20 items drains in 400 ms on one slot when all entries are quick lookups, yet takes 16 s when all entries are slow calls, a fortyfold spread. Tracking queued work by estimated remaining service time per class, or monitoring the actual sojourn time of the head-of-line item, provides more accurate deadline admission and backpressure signaling than item count alone.

**Example 22.2. How a larger queue changes completions.** Six tasks J1–J6 arrive at 0 ms. Each occupies one tool slot for 100 ms. There are two equivalent slots, served in arrival order with task IDs breaking ties, no preemption or retries, and negligible scheduling overhead. The scheduler fills idle slots first, allows two more tasks to wait, and immediately rejects requests beyond that limit.

J1 and J2 run during 0–100 ms, and J3 and J4 during 100–200 ms. J5 and J6 are rejected at ingress. Four complete, two are rejected, and the peak queue depth is two. With four waiting positions, all six are admitted and the last pair runs during 200–300 ms. The queue increases the number that can wait, while the service rate remains two completions per 100 ms.

Suppose all six tasks have a deadline of 250 ms. At arrival, J5 has four steps ahead and J6 has five. In the larger queue both start at 200 ms and finish at 300 ms. Thus both queues deliver four tasks on time. The larger queue exchanges two immediate rejections for two late completions. If work has no value after its deadline, checking the predicted completion time before admission saves two slots for one 100 ms service interval.

Retries also change the arrival process. Suppose attempts independently encounter retryable failure with probability $p$, and at most $r$ retries are allowed. The expected number of attempts is

$$
\mathbb E[A]=1+p+\cdots+p^r
=\frac{1-p^{r+1}}{1-p},\qquad 0\leq p<1.
\tag{22.3}
$$

Substituting Eq. (22.3) into Eq. (22.1), suppose the workload issues 3 initial calls per task (excluding retries) at 0.2 s per call, 2 tasks per second, and 2 slots, giving a base offered load of $\rho_0 = 0.6$.

Assuming retries share the same mean slot demand with at most $r = 2$ retries, effective offered load scales to $\rho(p) = \rho_0 \cdot \mathbb E[A]$. At $p = 0.2$, $\mathbb E[A] = 1.24$ and $\rho(0.2) = 0.744 < 1$. If downstream degradation lifts $p$ to 0.6, $\mathbb E[A] = 1 + 0.6 + 0.36 = 1.96$ and effective load climbs to $\rho(0.6) = 1.176 > 1$; at $p = 0.8$, $\mathbb E[A] = 2.44$ and offered load reaches $1.464$.

This calculation exposes self-reinforcing congestion feedback and retry-amplified overload inside an admission loop: congestion raises failure probability $p$, retries multiply effective arrivals, and higher load drives failure rates up further. Failures during actual overload are often correlated, so Eq. (22.3) illustrates the scale rather than establishing a prediction. Alongside exponential backoff and jitter, runtimes should enforce a dedicated retry budget capping retry share relative to normal traffic, combined with deadlines and idempotent write semantics to break self-amplifying overload.

Table 22.2 describes several responses to queue overload.

<a id="tab-22-2"></a>

**Table 22.2** Responses to queue overload

| Policy | When it fits | Related behavior to specify | Risk to check |
| --- | --- | --- | --- |
| Reject immediately | Interactive workload with upstream coordination of retries | Explicit errors, suggested retry time, and idempotency | Synchronized retries create another burst |
| Wait with a deadline | Brief burst and a caller that can tolerate delay | Waiting deadline and cancellation while queued | Unbounded buildup of waiting requests |
| Defer as a background job | Large batches suitable for asynchronous delivery | Job ID, status query, and durable storage | Users infer the job has already finished |
| Degrade or reduce work | The business allows partial sources or lower precision | Disclose omissions and changes in quality | Omit required evidence without informing the user |

Distinguish required dependencies from optional enrichment. If two of five searches provide background only, a tight budget may justify omitting them. If all five correspond to required legal jurisdictions, a full queue does not justify reporting the task complete without them. The scheduler needs these semantics from the task design.

### 22.3.3 Bounded workers and structured concurrency

A semaphore around tool calls can bound active calls while tens of thousands of coroutines wait. Connections remain bounded while coroutines, request bodies, and context can consume increasing memory. A stronger local design uses finitely many workers and a bounded queue. The producer waits or rejects work when the queue is full, and all child tasks belong to a scope that can shut down as a unit.

Structured concurrency nests child lifetimes inside a parent scope. Normal exit waits for children. An error that requires stopping cancels sibling tasks and waits for cleanup. Python 3.11's `asyncio.TaskGroup` implements this structure [4](#ref-22-4) [5](#ref-22-5). Application code still decides which business failures should stop execution and how to handle already committed remote effects. A local failure that permits continuation should be represented explicitly as a business result.

Listing 22.1 implements a self-contained bounded worker pool. `Queue(maxsize=3)` bounds waiting items, two workers bound concurrent execution, and a full queue applies backpressure to the producer. The example illustrates resource and scope relationships without multi-tenancy, persistence, deadlines, or write semantics.

```python
import asyncio

async def bounded_map(items, operation):
    queue = asyncio.Queue(maxsize=3)
    results = []
    stop = object()

    async def consume():
        while True:
            item = await queue.get()
            try:
                if item is stop:
                    return
                results.append(await operation(item))
            finally:
                queue.task_done()

    async with asyncio.TaskGroup() as group:
        for _ in range(2):
            group.create_task(consume())
        for item in items:
            await queue.put(item)
        for _ in range(2):
            await queue.put(stop)
    return results

async def demonstrate():
    active = 0
    peak = 0

    async def work(value):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        try:
            await asyncio.sleep(0.001)
            if value < 0:
                raise ValueError("injected failure")
            return value * value
        finally:
            active -= 1

    values = await bounded_map(range(6), work)
    assert sorted(values) == [0, 1, 4, 9, 16, 25]
    assert peak <= 2 and active == 0

    failed = False
    try:
        await bounded_map([1, -1, 2, 3, 4], work)
    except* ValueError:
        failed = True
    assert failed and active == 0

if __name__ == "__main__":
    asyncio.run(demonstrate())
```

*Listing 22.1 A bounded queue, two workers, and cleanup after failure. Requires Python 3.11 or later. Results arrive in completion order, so the assertion sorts them.*

Three waits explain the bounds. While the producer is blocked on `queue.put()`, it creates no new consumers. Consumers waiting at `queue.get()` hold no tool execution slots. At most two consumers can enter `operation()` concurrently. If a consumer raises an unhandled exception other than cancellation, `TaskGroup` cancels remaining tasks and waits for them to exit before propagating the corresponding exception. `CancelledError` does not trigger the same sibling-failure handling. The `finally` block releases local resource accounting, but exit still depends on coroutines responding to cancellation. Synchronous blocking or code that suppresses cancellation can delay the entire scope.

Bounded workers do not establish a total memory bound. `results` grows with completions, and `items` can already be a large list. A streaming memory bound needs lazy input and a bounded output channel. Worker counts bound parallel work. Input, queue, and output storage determine the overall memory requirement.

The negative-value test checks that the parent scope exits after a failure and releases resources acquired inside `work()`. It does not show that unstarted work persists or that each input runs once. A durable job system needs those semantics separately. Parent cancellation also requires a separate test. Cancel while work is queued, executing, or being collected, then check child exit, resource release, and propagation of cancellation. A negative argument triggers a different path.

In production asynchronous services, structured concurrency commonly fails through three coding habits. Bare `except` clauses, `except BaseException`, or explicit handlers that catch and suppress cancellation (in Python 3.11, `CancelledError` inherits from `BaseException` rather than `Exception`) can stall parent-scope exit indefinitely. Synchronous blocking parsers or network clients invoked on the event-loop thread halt cooperative scheduling across the entire worker pool.

A third hazard arises when workers exit while a queue is full. If all consumers stop and the producer lies outside their cancellation scope, the next enqueue operation can block indefinitely. Even within a `TaskGroup`, canceling individual consumers does not automatically cancel the producer. No worker may remain to free a slot. Placing the producer inside the managed scope, supervising unexpected consumer exits, and offloading blocking calls to bounded thread or process pools reduces the risk of shutdown hangs under combined failure and backpressure.

### 22.3.4 Propagating deadlines and budgets

Within a common monotonic clock domain, a task ending at deadline $D$ with current time $t$ has $\max(0,D-t)$ time left for all later steps. Monotonic readings on separate hosts cannot be directly subtracted, wall clocks across hosts cannot be assumed aligned, and without synchronized clocks a receiver cannot measure one-way network transit delay directly. Pass a relative remaining budget, subtract locally measured hop processing time, and reserve an estimated transit margin so clock skew does not admit expired requests to downstream write endpoints.

That remaining budget covers queueing, connection acquisition, calls, retries, and result processing. If every retry receives the full original allowance, locally valid timeouts can still exceed the user's overall deadline.

Suppose 600 ms remain and 100 ms are reserved for verification and cleanup. The next tool call and its queue wait share at most 500 ms. After 200 ms of queueing, the call has 300 ms. If it consumes those 300 ms, the controller should reconcile the outcome or stop. A retry is eligible only when time remains and the error class permits one.

Cost and call counts can propagate the same way. Before starting a branch, reserve funds atomically against a shared task ledger and reconcile unused amounts upon completion or cancellation. If five parallel branches each read 100 remaining cost units without atomic reservation, every branch can launch an expensive call simultaneously and exceed the task cap. Billing after remote cancellation depends on the service protocol. The ledger should record the actual charge rather than inferring it from local status.

While awaiting human approval, save the task and release its execution slot. On resumption, recheck remaining time, current data, and authorization. This separates lengthy business waits from scarce compute resources and gives recovery a defined point of entry.

## 22.4 Tenant isolation, cancellation, and recovery

### 22.4.1 Resource allocation and fairness across tenants

A global limit protects shared capacity. A per-tenant limit prevents one tenant from monopolizing it. Both limits must account for queued work as well as running tasks. A semaphore per tenant alone leaves a scheduling problem. If tasks acquire a global slot before waiting for a tenant slot, a tenant already at its limit can tie up global capacity while its tasks sit idle. Inconsistent acquisition orders across resources can also lead to deadlock.

Within a single process, the runtime can impose a common acquisition order and ensure that every cancellation path releases the first permit once acquired. For tasks that use several tools, separate limits per downstream service can keep a slow enterprise resource planning (ERP) call from tying up unrelated model capacity.

Consider a pool with 4 global slots and 2 slots per tenant. If tasks acquire a global slot before a tenant slot, 4 concurrent steps from Beta fill Beta's 2 tenant slots while the remaining 2 steps hold global slots idle waiting for Beta's tenant permits, blocking an idle tenant Alpha from obtaining any global slot. Acquiring the tenant permit before the global slot, or checking the full resource combination atomically before allocation, prevents this resource-hoarding and permit-induced blocking problem.

Static limits leave open the question of weighted fairness. When tenant Alpha is idle, can Beta borrow its reserved capacity? Should an expensive task count as much as a short query? Choosing among round-robin scheduling, weighted queues, and separate pools requires comparing demand served, resource consumption, and waiting time in light of business priorities.

Work-conserving schedulers let Beta borrow idle capacity to raise overall throughput, yet when Alpha resumes in a burst, reclamation delay for a borrowed slot can reach up to one nonpreemptible service quantum. Non-work-conserving hard partitions trade away idle utilization in exchange for more predictable short-query response times.

Jain's index summarizes how evenly a nonnegative quantity is distributed [1](#ref-22-1). For $n$ tenants, let $x_i$ be the service delivered to tenant $i$, measured in the same units over the same time window. For a nonzero denominator,

$$
J(x_1,\ldots,x_n)=\frac{\left(\sum_{i=1}^{n}x_i\right)^2}
{n\sum_{i=1}^{n}x_i^2},\qquad \frac1n\leq J\leq1.
\tag{22.4}
$$

Suppose two tenants receive 30 and 10 slot-seconds of execution time. Then $J=0.8$. If the agreed service weights are 3:1, dividing each allocation by its weight gives 10 and 10, and the index becomes 1. Whether the allocation is fair depends on the objective specified in advance. Even an index close to 1 says little about service quality unless the report identifies what went into the calculation, such as throughput, execution time, or the fraction of demand served.

Tenants can experience similar latencies while receiving inadequate service. Both may be slow, or the system may reject most of one tenant's tasks. Comparing tail latency only among completed tasks can then give an impression of parity. Without per-dispatch records of which tenants held ready steps, a fairness summary also cannot tell whether lower service reflects sparse demand, slow external dependencies, or scheduler starvation while ready. An evaluation should report demand, ready waits, completions, rejection rates, and latency distributions together for each tenant. Section 22.5 illustrates this point using results from a single simulation.

### 22.4.2 Cancellation propagation and resource cleanup

Cancellation takes time. Let $t_0$ be the instant the user requests cancellation, $t_1$ the instant the runtime receives the signal, $t_2$ the point at which it stops initiating new actions, and $t_3$ the completion of local cleanup. With all four timestamps in the same clock domain, the elapsed time decomposes as follows.

$$
T_{\mathrm{cancel}}=t_3-t_0
=(t_1-t_0)+(t_2-t_1)+(t_3-t_2).
\tag{22.5}
$$

The three intervals measure signal propagation, the time to stop launching actions, and cleanup of work already in progress. Across processes, the clocks must be comparable or each interval must be measured separately. A timer that starts when the cancellation token is set omits earlier transmission and queueing delays.

A constructed timing breakdown makes this gap concrete: a user requests cancellation at 0 ms, the message queues behind congested data traffic until the runtime sets the token at 250 ms, new dispatches stop at 255 ms, and local handles finish cleanup at 280 ms. Telemetry starting at token set reports 30 ms, yet the user waited 280 ms, nearly nine tenths of which sat in the control-plane propagation segment $t_1 - t_0$. A remote transaction may also continue after the client disconnects, so reaching $t_3$ locally establishes nothing about reversal of the remote effect.

To shrink the dispatch-stop segment $t_2 - t_1$, place atomic cancellation gates immediately before slot entry and external invocation so terminated tasks halt without launching further retries. Bound the cleanup segment $t_3 - t_2$ with an explicit grace period, after which unresponsive workers are isolated and unconfirmed external writes are logged as outcome unknown.

Cancellation should remove a queued task from consideration for dispatch. Otherwise it may acquire resources later and start running. For a running task, the runtime must wake or interrupt blocked calls and allow cleanup to run. Setting an `Event` does not automatically interrupt another coroutine blocked on `Semaphore.acquire()` or a network read. The implementation can wait for either the cancellation event or the resource, cancel the corresponding task, or use a cancellable queue. Each design needs to account for the interval in which the task holds a tenant permit but has yet to acquire a global permit.

Suppose task A occupies the only global slot. Task B holds a tenant permit and is waiting for that slot when a cancellation request arrives for B. The runtime should withdraw B's pending request for the global slot and release its tenant permit in a `finally` block. B has yet to issue a tool request, so there is no tool call to clean up. When A releases the slot, the scheduler should assign it to another eligible waiter.

If the runtime merely sets a flag, B may remain blocked until A finishes. If B then issues a call immediately, it initiates a new action after cancellation. If it checks the flag and raises an exception but fails to release the tenant permit, subsequent requests from that tenant may remain blocked. A test must inspect both the call log and the availability of the permit for reuse to catch both failures. This intermediate state also explains the need for a consistent acquisition order and an explicit assignment of cleanup responsibilities.

An out-of-band control channel reduces the risk that ordinary work will delay the signal. Cleanup can still take time because of synchronous blocking, the cancellation behavior of third-party libraries, or the cleanup operations themselves. If the cleanup deadline expires, the runtime can isolate the worker process or close the connection and record unconfirmed effects as unknown. A client disconnect supplies no evidence that the remote transaction rolled back.

### 22.4.3 Cancellation and external effects

Suppose a service receives a request to create a ticket and commits the transaction, but the reply is lost. The user then cancels. From the client's perspective, the outcome remains unknown. The runtime should stop subsequent steps and flag the operation for verification. Recovery should query the service using the original stable operation ID. If the record exists, the system should report that the ticket was created and apply the business rules for compensation or human intervention.

Table 22.3 relates the timing of cancellation to what the system can establish about the operation.

<a id="tab-22-3"></a>

**Table 22.3** What the system knows when cancellation arrives

| Point of cancellation | Known facts | Next action | Claim or action to avoid |
| --- | --- | --- | --- |
| Before the write request leaves the client | No remote call was made for this operation | Withdraw the pending action and release resources | Claiming a rollback occurred |
| After dispatch, with the result unknown | The write may have committed | Retain the operation ID and query the outcome | “The timeout proves the write failed” |
| After receipt of commit evidence | The effect has occurred | Stop new actions and compensate or hand off according to policy | “Cancellation automatically reverses all effects” |
| After compensation also fails | Both the original effect and compensation status require verification | Escalate to a human with a traceable case record | Simply marking the operation as never executed |

The business contract defines these semantics. The runtime should retain the facts the contract requires and invoke the appropriate interfaces. [Chapter 12](../part3/ch12_action_execution.md) covers idempotency, compensation, and write outcomes. [Chapter 23](ch23_sessions_events_state.md) addresses events and recovery points. The runtime connects these mechanisms to the execution lifecycle.

Inside the task state machine, local execution terminal states and external-effect reconciliation states should be tracked separately. Upon cancellation, local execution can transition to canceled and stop further dispatch, matching the local terminal counts reported in the experiment summary table in the next section, while any dispatched but unconfirmed write remains pending reconciliation until operation lookup establishes the outcome and completes compensation or manual handoff. User interfaces should distinguish stopping local work from reversing remote effects.

### 22.4.4 Leases, execution generations, and recovery

A lease lets a scheduler reassign a task after losing contact with a worker. A crash, a network partition, and a long process pause can all look alike to the scheduler. The original worker may still be running. If W2 takes over when the lease expires and W1 subsequently resumes, both may believe they have authority to execute the step.

One common safeguard assigns a monotonically increasing *fencing token* at each takeover. The protected storage system or resource service checks the token and rejects requests from older generations. Suppose W1 holds generation 7 and W2 receives generation 8 at takeover. Once the service has accepted 8, it rejects 7. The distinction between granting the lease and recording the token at the resource is critical. During the intervening interval, the resource may still accept an old request. The incoming worker must therefore reconcile effects that may already have occurred.

Tokens must be comparable within the scope of the protected resource or execution authority. Keeping a number in worker memory provides no protection unless the resource checks it. Business operations still need distinct action-level idempotency keys so that the service can distinguish a retry of the same operation from a new action.

Checkpoint recovery for long-running tasks connects execution authority to durable state. A checkpoint identifies the task and records the workflow and schema versions. It stores the outputs or digests of completed steps and the remaining dependency frontier. Recovery also needs an absolute deadline, or a remaining budget with a clock reference, so that it can account for downtime and pauses under the business clock rules. An intent ledger indexed by action-level idempotency keys identifies external writes. Write intent must be persisted before external dispatch; otherwise a crash between sending the request and storing the response leaves recovery blind to the attempt.

After a worker crash or host restart, recovery branches along two dispatch-crash paths according to what the checkpoint recorded. On a crash before intent persistence, the checkpoint confirms no write intent was logged or sent, so recovery replays remaining steps from the last committed checkpoint.

On a crash after write-intent persistence without a confirmed outcome, the checkpoint cannot distinguish an unsent request from a sent request whose acknowledgment was lost. Recovery must not re-execute the write without verification; it acquires a new execution generation, establishes that generation at the resource, and queries the target business system by action-level idempotency key. If the record exists, recovery folds that outcome into the next checkpoint; it retries with the same key only after confirming non-existence or when the target enforces atomic deduplication.

Separate from crash location, long pauses also introduce workflow and schema version compatibility issues when newer code deploys during an approval wait. Recovery reads the pinned workflow and schema versions from the checkpoint and follows a declared compatibility policy: run on a pinned compatible executor, execute an explicit state migration, or escalate to human handoff instead of replaying old state through altered logic.

Turning checkpoint-based at-least-once step execution into effectively-once business effects requires understanding how fencing and idempotency play complementary roles. Resource-side fencing stops stale workers from issuing late writes, yet it does not stop a new generation from duplicating an action whose earlier commit lost its acknowledgment: if generation 7 committed and lost the reply, generation 8 retrying the same write passes fencing. Fencing therefore cannot replace idempotency; preventing cross-generation duplicates requires durable write-ahead intent logging paired with resource-side atomic idempotency or reliable outcome verification.

The trade-off between lease renewal cadence and lease duration directly shapes recovery behavior. Setting lease duration too short turns brief garbage-collection pauses or transient packet drops into false takeovers, causing repeated generation handovers and redundant reconciliation lookups. Setting it too long delays failover after genuine worker crashes and stretches recovery latency for waiting tasks. Equally important, lease heartbeats must reflect forward progress of the execution loop rather than an independent background thread renewing unconditionally; otherwise a deadlocked execution loop keeps extending its lease and blocks timely takeover.

```text
T0  W1 acquires authority to run the step (generation 7).
T1  Contact with W1 is lost. The outcome of an external write is unknown.
T2  The coordinator verifies lease expiry and grants generation 8 to W2.
T3  The resource records generation 8. W2 looks up the operation ID
    before deciding whether to reuse the result or retry.
T4  W1 resumes and sends a write with generation 7. The resource
    rejects it because it has already recorded generation 8.
```

A paused leaseholder can resume after expiry and issue a late write [2](#ref-22-2). If the external application programming interface (API) supports neither fencing nor stable idempotency keys, a local lease alone cannot prevent duplicate effects. A controlled proxy, an operation ledger, or manual reconciliation can reduce the risk. The design must state the limits of each safeguard. Raising an exception, waiting, and retrying within a single process exercises the exception handler. It cannot reproduce contention between two workers that both believe they hold the lease.

Figure 22.2 follows operation K across the handoff. At T3 the resource begins rejecting writes under generation 7. The cutoff says nothing about whether K had already committed at T1. W2 therefore needs the original operation ID as well as its new grant. A later cancellation stops further dispatch and leaves any confirmed effect to be reconciled.

![After W1 loses contact, W2 gains generation 8, installs it at the resource and queries operation K. The resource rejects a later write from generation 7. Cancellation stops new dispatches.](../../images/ch22/fig-22-02-dag-queue-worker-timeline-sample-en.svg)

<a id="fig-22-2"></a>

**Fig. 22.2** Worker takeover in a proposed protocol. At T3 the resource installs generation 8. It can reject later writes from generation 7, but W2 must still query operation K. The local simulation omits cross-host leases and resource-side fencing

## 22.5 Comparison of resource bounds and task service levels

### 22.5.1 Experimental questions and design

Runtime design often seeks lower latency, higher throughput, and reduced resource occupancy. These goals can conflict at fixed capacity. This experiment uses a two-tenant asynchronous workload to ask whether concurrency and queue limits actually bound active resources, and how completion, cancellation, and rejection change together once the limits are imposed. The experiment simulates tool service times using the standard library and contacts no real model, ERP service, or database. It examines local scheduling.

Each tenant submits 25 of the 50 tasks. Alpha has 17 regular tasks, 4 whose first write attempt raises an exception, and 4 canceled tasks. Beta has 12 regular tasks, 8 with five-way fan-out, and 5 that use slow tools. The task graphs, scheduled arrivals, and service time parameters are fixed. Actual coroutine interleavings depend on the event loop and host load, so runtimes, rejection counts, and activity peaks may differ across runs.

Although both tenants submit equal task counts at ingress, Beta's 8 five-way fan-out tasks inject 40 parallel steps upon planning completion and its 5 slow-tool tasks prolong slot occupancy, creating pronounced step-level queue asymmetry between the two tenants. Because Table 22.4 sets a per-tenant queue cap of 18, the two-tenant configuration has an effective aggregate queue ceiling of 36, below the global limit of 40; the bounded peak queue depth of 32 observed in this run therefore sits relative to that effective ceiling of 36.

The three policies share the workload fixture. The serial policy uses one execution slot. The unbounded policy applies no concurrency semaphore. The bounded policy imposes global and per-tenant limits on active and queued steps and enables the cancellation control channel option. Concurrent changes to execution, queueing, and control make this a comparison of policy bundles. Isolating the cause of a latency difference would require holding the other settings fixed.

Table 22.4 gives the parameters of the local asynchronous simulation.

<a id="tab-22-4"></a>

**Table 22.4** Policy settings in the local asynchronous simulation

| Setting | Serial | Unbounded | Bounded |
| --- | --- | --- | --- |
| Global active step limit | 1 | No semaphore limit | 6 |
| Active step limit per tenant | No separate limit | No separate limit | 3 |
| Global queue limit | No rejection threshold | No rejection threshold | 40 |
| Queue limit per tenant | No rejection threshold | No rejection threshold | 18 for each tenant |
| Cancellation control channel option | Off | Off | On |

Explicit implementation parameters drive the experiment. The accompanying `runtime_config.yaml` illustrates a declarative configuration. The simulator does not load it, and deployment settings that have yet to be implemented do not apply to this run. Table 22.4 reflects the actual invocation. Arrivals follow a fixed schedule. Overload checks apply to ready steps, so a parent task can execute some predecessors before being rejected at a later fan-out. Its executed steps and simulated effects remain in the records.

### 22.5.2 Results and the trade-off between resource use and rejection

Table 22.5 reports measurements from one run. Throughput divides completed tasks by the makespan for that policy. Latency percentiles include completed tasks only. Section 22.5.3 defines the interval for cancellation. Resources are measured as active steps and simulated adapter handles, independent of the number of operating system processes.

Percentiles use linear interpolation between sorted observations at zero-based position $(n-1)p$, for $n$ observations and $p=0.95$ for P95. The policies complete 46, 46, and 37 tasks, respectively, and each has 4 cancellation observations. Cancellation P95 is determined largely by the two largest observations and describes this run only. It cannot establish a production tail latency or a service-level commitment.

<a id="tab-22-5"></a>

**Table 22.5** Local asynchronous simulation measurements for 50 tasks

| Metric | Serial | Unbounded concurrency | Bounded concurrency |
| --- | ---: | ---: | ---: |
| Completed / canceled / rejected for overload | 46 / 4 / 0 | 46 / 4 / 0 | 37 / 4 / 9 |
| Simulated retries after exception | 4 | 4 | 4 |
| Simulated committed effects retained among canceled tasks | 2 | 4 | 2 |
| Makespan (ms) | 3,611.45 | 213.83 | 418.34 |
| Effective throughput (tasks/s) | 12.74 | 215.12 | 88.44 |
| Completed-task latency P50 / P95 / P99 (ms) | 2,358.67 / 3,507.13 / 3,513.55 | 37.61 / 94.89 / 96.57 | 203.09 / 328.45 / 336.85 |
| Peak active steps / peak adapter handles | 1 / 1 | 27 / 27 | 6 / 6 |
| Peak queue depth | 49 | 1 | 32 observed, below the global limit of 40 |
| Token set to task exit P95 (ms) | 296.32 | 8.62 | 27.34 |
| Tenant alpha completed / rejected for overload | 21 / 0 | 21 / 0 | 21 / 0 |
| Tenant beta completed / rejected for overload | 25 / 0 | 25 / 0 | 16 / 9 |
| Active handles remaining at shutdown | 0 | 0 | 0 |

The bounded policy limited peak active steps and handles to 6, compared with 27 for the unbounded policy. This shows that the concurrency bound took effect in the simulation. The experiment does not establish that a real service would fail at 27 concurrent calls. Without real downstream rate limits or contention, the unbounded policy was faster under the simulated service times. Production selection needs evidence under operating constraints.

Consider the resource savings alongside all task outcomes. Serial and unbounded policies each completed 46/50, or 92%, with 4 cancellations. The bounded policy completed 37/50, or 74%, canceled 4, and rejected 9, or 18%. The bounded policy's P95 of 328.45 ms applies to a smaller set of completed tasks than the serial P95 of 3,507.13 ms. Their ratio cannot show end-to-end speedup at the same service level. Rejection can be clearer to a user than a timeout and still leaves a request unfulfilled.

The archived field `tenant_jain_fairness` is 0.9836 for the bounded policy. The script substitutes $1000/258.13$ and $1000/334.72$ into Eq. (22.4), using the reciprocal P95 latencies in seconds for completed tasks. These are latency scores, not measured throughput. If the question concerns completed work, Alpha finished 21 tasks and Beta 16. Using those counts instead gives $37^2/[2(21^2+16^2)]=1369/1394\approx0.9821$. The similar numerical values result from two different measurements.

A third comparison asks how much uncanceled demand each tenant received. Alpha completed all 21 remaining tasks after four cancellations. Beta completed 16 of 25, with nine rejected for overload. The fulfillment fractions 1.00 and 0.64 give $J\approx0.9540$. Reporting the rejection rates alongside that index reveals where the loss occurred. Alpha had 0/25 rejected and Beta had 9/25 (36%).

Beta's fan-out increased step-level queue pressure and it incurred more rejections. Even similar tail latencies for completed tasks would leave a large difference in service received. To test isolation, hold Alpha's task distribution and arrival rate fixed, then increase Beta's load and measure whether Alpha still meets completion and tail latency targets.

To attribute a disadvantage to scheduler starvation would require the set of ready tenants at each dispatch and service time allocated to each. Completion counts cannot distinguish waiting on a dependency from repeatedly losing a dispatch opportunity while ready.

Consider how unrecorded ready sets produce false positives for scheduler starvation. Over a 10-second window on a single slot, suppose Alpha completes 20 tasks and Beta completes 4. In Trace 1, Beta's 4 tasks are three-step serial chains where each step waits 1.5 s for an external approval callback before becoming ready; whenever Beta actually has a ready step, the scheduler grants a slot within 50 ms, so Beta experiences no scheduler-induced starvation.

Trace 2 starts with 20 single-step Beta tasks ready. A greedy priority rule repeatedly dispatches short tasks arriving from Alpha. Beta waits eight seconds before Alpha’s load eases. Four Beta tasks then receive slots and finish within the observation window. The remaining 16 time out or are rejected. Aggregate counts of 20 versus 4, or 21 versus 16 in Table 22.5, cannot separate Trace 1 from Trace 2.

Eliminating that ambiguity requires logging not only dispatch-time snapshots (dispatch timestamp, ready-tenant set, selected tenant and step, and non-selection reasons such as unmet dependencies, tenant quotas, or full global slots), but also step-level ready-entry, dispatch, and queue-exit timestamps so each tenant's longest uninterrupted ready wait can be computed accurately.

Resource bounds expose overload through explicit states. Appropriate limits still depend on deadlines, rejection costs, and downstream capacity. When a limit changes, compare the full outcome distribution to see which tasks bear the cost.

One task may release several steps, so six active steps can belong to fewer than six tasks. In Fig. 22.3b the peak falls from 27 under unbounded concurrency to 6 under the bounded policy. Figure 22.3a shows how many tasks each policy completes. Both policies cancel four tasks, but the bounded policy also rejects nine for overload. Those nine remain in the task count. Only completed tasks enter the completion-time percentiles.

![Each policy receives 50 tasks. Serial and unbounded execution each complete 46 and cancel 4. Bounded execution completes 37, cancels 4 and rejects 9. Their respective peaks are 1, 27 and 6 active steps.](../../images/ch22/fig-22-03-load-tradeoff-en.svg)

<a id="fig-22-3"></a>

**Fig. 22.3** Local simulation of three scheduling policies. (a) Each bar accounts for all 50 tasks, including cancellations and overload rejections. (b) The peak counts steps active at the same instant. Bounded execution peaked at 6 steps and rejected 9 tasks

### 22.5.3 Interpreting cancellation and recovery within the measured scope

Equation (22.5) gives the full cancellation interval. This experiment measures from setting the cancellation token to task exit. Policies with the control channel option off include a simulated wait before the token is set. Table 22.5 shows exit response after that point. Measuring the delay perceived by the user requires recording when the cancellation was issued and when the runtime received it.

The location of a wait explains some of the delay. The current path checks cancellation as steps advance. Changing the flag does not wake a coroutine waiting for a semaphore. In the bounded run, active work and resource waits both affected exit time. The case of task B in Sect. 22.4.2 shows what to improve. Make the wait itself cancellable and verify that the exit path returns permits already acquired.

The row for simulated committed effects retained among canceled tasks in Table 22.5 underscores the separation between local cancellation status and committed external effects. In this run across the 4 canceled tasks, more writes committed before cancellation took effect under the unbounded policy (4) than under the serial or bounded policies (2 each). The configurations differ in concurrency, queueing and control options, so the comparison cannot isolate the contribution of concurrency. Earlier dispatch of writes under unbounded execution is one possible explanation. As Table 22.3 shows, a write that enters commit before cancellation takes effect may still change external state. Canceling the local task cannot undo a completed commit.

Recovery here covers exception handling in one process and an in-memory effect ledger. The fault fixture makes the first write step throw before commit. The runtime waits briefly and retries in the same process, retaining committed effects under stable keys. The experiment does not wait a full lease interval or transfer a task to another process. Process loss, takeover, and resource-side fencing need a separate fault environment. Use the results to check local cleanup, retries, and effect records. Apply the execution authority conditions in Sect. 22.4.4 when designing distributed recovery.

This fixed workload with simulated tool service times changes several policies together and reveals associations between resource limits and outcomes. A follow-up can hold cancellation fixed and vary queue capacity, then hold scheduling parameters fixed and vary cancellation propagation. A study of real downstream capacity should introduce server rate limits and resource contention and report completions, rejections, timeouts, and latency distributions across repeated runs.

### 22.5.4 Checking results and designing subsequent comparisons

Checking saved records establishes whether a table was computed from observations as stated. Rerunning the workload tests whether the mechanism holds under new interleavings. A check should inspect per-task outcomes, events, and aggregate metrics. Verify that task counts reconcile, peak steps satisfy the limit, and handles return to zero before examining time and tenant distributions.

A reviewable audit checklist proceeds in three layers. First, verify conservation and bounds: confirm that completed, canceled, overload-rejected, and failed tasks sum exactly to submitted tasks per tenant, that bounded peak active steps stay at or below 6 globally and 3 per tenant, that peak queue depth respects the two-tenant effective ceiling of 36, and that active handles drop to 0 at shutdown. Second, run single-factor ablations: hold queue and concurrency limits fixed, add issuance ($t_0$) and receipt ($t_1$) timestamps, and toggle only the cancellation control channel to isolate $t_1 - t_0$, then hold cancellation fixed while sweeping queue limits to map the completion-versus-latency frontier.

Third, standardize multi-run statistical reporting. A rerun introduces different timings and event orderings, so exact agreement to every decimal place is an inappropriate reproduction criterion. Subsequent benchmarks should execute repeated runs under controlled host load, report medians and inter-run ranges for latency percentiles and rejection counts, and archive service-time settings, arrival schedules, quota parameters, and metric definitions alongside the results.

Follow-up isolation comparisons should also convert ready-set logging into automated acceptance assertions. One design holds Alpha’s arrivals and task mix fixed while increasing Beta’s fan-out and share of slow tools in steps. Alpha’s completion rate and P95 latency should remain within tolerance, with no additional overload rejections attributable to Beta. The step logs should also show when borrowed slots return. Reclamation should take at most one nonpreemptible service interval, and Alpha’s longest continuous wait in the ready set should not grow in proportion to Beta’s backlog.

### 22.5.5 Availability of materials and limits to reproduction

The companion repository includes the simulator, individual outcomes, event stream, and summary metrics for the 50 tasks. These support checking counts, percentiles, and throughput in Table 22.5. The table records one local run. Host load and coroutine interleaving can affect times and rejection counts on a rerun, so these observations provide no performance guarantee. The listing in Sect. 22.3.3 illustrates a local concurrency mechanism. The full simulator and a separate distributed fault test are needed to investigate behavior beyond that mechanism.

Separating what local simulation verifies from what it omits prevents extrapolating laboratory results into production guarantees. The local harness verifies outcome conservation, semaphore-enforced peak concurrency and handle bounds, single-process exception retry accounting, and zero leaked handles on shutdown. It does not exercise real downstream rate-limit backoff and connection contention, packet loss after remote commit with external reconciliation, multi-host process stalls with lease expiry and resource-side fencing, or memory and garbage-collection pauses under large payloads.

Before production deployment, engineering teams should treat local scheduling checks as a fast regression baseline and add pre-production distributed fault tests against real rate-limiting gateways, durable storage, and injectable network partitions. Passing both layers is necessary to establish both local boundary correctness and resilience under live dependency variance.

## 22.6 Applying runtime design to deployed services

### 22.6.1 Selecting an implementation by task lifetime and recovery needs

Two decisions guide runtime selection. Can the task be recomputed after the process exits? Can existing business effects be independently verified? A short read-only query can typically start with a single event loop, a bounded worker pool, and deadlines. A process that waits hours for approval needs durable progress independent of compute resources.

Table 22.6 describes candidate implementation patterns.

<a id="tab-22-6"></a>

**Table 22.6** Runtime implementation patterns and their conditions

| Pattern | Suitable workload | Mechanisms and costs to specify |
| --- | --- | --- |
| In-process event loop and bounded workers | Short I/O tasks that can be recomputed after failure | Ingress and queue limits and cancellation cleanup. Process exit loses progress that has not been persisted |
| Durable queue with workers | Asynchronous jobs with queryable status | Acknowledgment, redelivery, deduplication, and result storage. The application coordinates step state |
| Durable workflow or explicit state machine | Multi-step processes with long waits and checkpoint recovery | State transitions, timers, correlation of external events, and versioning of workflow definitions |
| Execution coordinated across workers | Large fan-out or recovery across hosts | Sharding, execution authority, leases, and rejection of obsolete generations. Coordination and network failures become possible |
| Separate process or sandbox | User code, blocking libraries, or tools that must be forcibly stopped | Resource quotas, process cleanup, and reconciliation across boundaries. Isolation and communication add cost |

Patterns can be combined. A durable workflow may advance business state, dispatch a step into a sandbox, and use an in-process pool for short calls inside the step. At every layer, specify what is retained, when completion is acknowledged, and who retries after a failure. A queue can redeliver a message if the handler finished but its acknowledgment was lost. External effects need stable business IDs and reconciliation. The messaging layer cannot infer whether a repeated request represents the same business action.

A long-running task may outlive its workflow definition. A new version could deploy while an approval is pending. On resumption, recover the original workflow and schema versions and decide whether to continue as defined, migrate explicitly, or hand off. Executing old state with new code can skip conditions left open under the previous definition. Persistence includes a contract for interpreting earlier state in later software.

Scaling across hosts requires both capacity and coordination. Additional workers help with parallel work, while shared databases, model quotas, and downstream rate limits may remain bottlenecks. A local semaphore constrains one worker's calls. Shared quotas require centralized admission, allocated shares, or another coordination mechanism and a policy for new requests when coordination fails.

When a centralized quota coordinator becomes temporarily unreachable, downgrade behavior should differ by action risk. For billable or write-capable tools, failing closed stops new dispatches and prevents breaching downstream budgets at the cost of temporary availability.

For low-risk read-only lookups, issuing short-lived local quota slices to each worker allows bounded progress during an outage while capping maximum overshoot to the sum of active slices. Combined with checkpoint recovery, long tasks can release compute slots when quota is unavailable and re-enqueue with exponential backoff rather than occupying workers while idle. [Chapter 27](../part7/ch27_benchmarking_capacity.md) discusses capacity and [Chapter 30](../part7/ch30_production_governance.md) discusses deployment and operations.

Isolation follows the faults to be tolerated. Short, trusted network calls can share an event loop. Tools that can block synchronously or run untrusted code need a separate execution domain. A host can reclaim resources after terminating a process, while the system still has to verify remote effects. Choose according to task lifetime, recovery commitments, external interfaces, and operating costs.

### 22.6.2 Deriving verification scenarios from service objectives

The two-tenant service introduced in Sect. 22.1.3 has three objectives. It must bound downstream demand, keep short queries available, and let users stop unnecessary work. Separate experiments can examine these objectives so one aggregate performance table does not carry the full argument.

Table 22.7 links objectives to mechanisms, faults, and observables.

<a id="tab-22-7"></a>

**Table 22.7** Service objectives, mechanisms, and verification inputs

| Service objective | Mechanism | Input or fault | Main measurements |
| --- | --- | --- | --- |
| Bound downstream work | Slots, rate limits, and admission control | Increase arrivals and fan-out per task | Active calls, waits, rejections, and cost |
| Keep batch work from delaying short requests indefinitely | Tenant quotas, scheduling weights, or separate pools | Hold short query load fixed while increasing batch demand | Completion, tail latency, and resource share by tenant |
| Stop new work and release local resources on cancellation | Cancellable waits and scoped cleanup | Cancel during queueing, permit acquisition, and tool calls | Time of last new call, permit reuse, and cleanup time |
| Resume after restart without duplicating effects | Durable state, idempotency, and reconciliation | Lose the response after commit, then restart the executor | Operation ID, external outcome, and recovery trace |
| Reject writes from a stale worker after takeover | Resource-side checks of execution generation | Pause an old worker, transfer authority, then resume it | Resource-side accept and reject records |

If a larger queue raises both completion and timeout rates, review admission deadlines. If tenant limits leave global capacity idle while short queries wait, inspect scheduling and the permit acquisition order. Effective iteration links a change in a metric to an execution path that can be investigated and revised.

Converting Table 22.7 into executable release acceptance tests requires pairing quantitative pass criteria with explicit falsification conditions. In a tenant-isolation stress test, hold Alpha's arrival rate and task mix constant while stepping Beta's fan-out concurrency up to fivefold; acceptance requires Alpha's completion rate and P95 latency to stay inside acceptance thresholds with zero unexpected overload rejections.

Acceptance assertions for cancellation cleanup and restart recovery must likewise target intermediate failure states. For cancellation, inject the signal right after a task acquires its tenant permit while waiting on a global slot, confirming no new tool call fires and the tenant permit returns for reuse within the target window.

For restart recovery, drop the response after a simulated remote commit, terminate the executor process, and confirm that restart looks up the existing record by action-level idempotency key instead of creating a duplicate. For stale-worker takeover, resource-side audit logs must explicitly record rejection of generation 7 after generation 8 is established.

### 22.6.3 Using operational signals to locate bottlenecks

Separate dependency wait, admission queueing, resource acquisition, tool service, and cleanup in runtime records. End-to-end time alone cannot reveal whether delay came from a slow tool, another tenant holding resources, or an unfinished predecessor. Correlate task, step, and attempt IDs across these intervals. Log a retry as a new attempt and preserve the link to the original business operation.

Table 22.8 summarizes common combinations of signals and where to investigate.

<a id="tab-22-8"></a>

**Table 22.8** Operational signals and diagnostic evidence

| Signals | Explanation to check | Further evidence |
| --- | --- | --- |
| Queue grows while active slots are full | Tools have slowed, or fan-out or retries have increased demand | Arrival rate, attempt counts, per-tool service times, and rejections |
| Queue grows while active slots remain idle | Dependencies are unmet, permits are acquired in the wrong order, or scheduling is blocked | Predecessor state, permit acquisition and release, and event-loop stalls |
| Cancellation token is set but the task stays active | A resource wait was not interrupted, a call ignores cancellation, or cleanup is blocked | Signal propagation, last new call, and durations of cleanup phases |
| Duplicate external records appear after a restart | Redelivery was treated as a new action, or commit was not reconciled | Stable operation ID, acknowledgments, external lookups, and retry trace |
| Global metrics are healthy while one tenant fails frequently | Aggregation hides differences in demand, rejection, or scheduling | Demand, completions, rejections, resource shares, and latency by tenant |

These signals support hypotheses to verify. Idle slots can indicate a scheduling fault or simply that every task is still waiting for a legitimate predecessor. Check correlated records before tuning. Diagnose at the layer where the failure occurs to avoid hiding slow tools with a larger queue or amplifying downstream overload with more workers.

When one tenant completes fewer tasks in the simulation, its ready set at each scheduling decision matters. Having no eligible work and having eligible work denied a permit can give identical completion counts. Matching each grant to the candidates available at that instant separates dependency delays from admission limits and scheduling choices.

In production incident triage, correlate phase timestamps and ready-set records by task and attempt IDs along a four-step diagnostic sequence. First, inspect ingress admission and rejection causes to check whether quotas or deadlines filtered traffic before queueing. Second, separate dependency wait (from waiting on predecessors to becoming ready) from post-ready enqueue delay (from becoming ready to entering the scheduler queue) to rule out legitimate waits on external approvals or slow predecessors.

Third, pair enqueue-to-slot waiting times with concurrent slot occupancy to distinguish downstream service overload from permit-ordering faults or scheduling skew. Fourth, inspect the action-level idempotency ledger after timeouts or cancellations to verify whether outcome-unknown external writes remain pending. Narrowing hypotheses in this order prevents scaling worker pools indiscriminately when tools are slow or dependencies are unmet.

## Chapter summary

The runtime turns task dependencies into execution subject to resource and lifecycle constraints. Readiness, queueing, and running reflect dependency checks, scheduling waits, and resource occupancy. Fan-out and retries drive step-level service demand, while queues and admission determine how the system handles bursts and sustained overload. Deadlines travel with the task and cover waiting, calls, and cleanup.

Cancellation, recovery, and scaling involve both execution state and external effects. In-process pools, durable queues, workflows, and isolated execution domains solve different parts of the problem. State the recovery commitments and interface conditions for any combination; checkpoint recovery for long tasks uses resource-side fencing to block stale workers and relies on durable write-ahead intent logging paired with action-level atomic idempotency or outcome verification to prevent cross-generation duplicate effects.

The controlled comparison illustrates the trade-off among peak resource use, completion, and rejection, while highlighting why fairness across different service metrics and ready-set logging are necessary to diagnose tenant imbalance. Phase-specific records and fault scenarios let engineers verify these designs in deployed services. The next chapter examines how sessions, events, and state machines preserve lifecycle information.

## References

<a id="ref-22-1"></a>

[1] Jain R, Chiu D-M, Hawe W R (1984) A Quantitative Measure of Fairness and Discrimination for Resource Allocation in Shared Computer Systems. DEC Research Report TR-301. Digital Equipment Corporation. [Public preprint](https://arxiv.org/abs/cs/9809099).

<a id="ref-22-2"></a>

[2] Kleppmann M (2017) Designing Data-Intensive Applications. O'Reilly Media, Sebastopol. ISBN 9781449373320. See also the author's [technical note on distributed locking and fencing tokens](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html).

<a id="ref-22-3"></a>

[3] Little J D C (1961) A Proof for the Queuing Formula: L = λW. Operations Research 9(3):383–387. <https://doi.org/10.1287/opre.9.3.383>.

<a id="ref-22-4"></a>

[4] Python Software Foundation (n.d.) Coroutines and Tasks. Python 3.11.18 documentation. [Official documentation](https://docs.python.org/3.11/library/asyncio-task.html). Accessed 13 Dec 2026.

<a id="ref-22-5"></a>

[5] Smith N J (2018) Notes on Structured Concurrency, or: Go Statement Considered Harmful. [Author's technical essay](https://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/). Accessed 13 Dec 2026.
