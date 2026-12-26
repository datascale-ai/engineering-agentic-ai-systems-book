# Chapter 27: Benchmarking, Performance Analysis, and Capacity Planning

## Abstract

Capacity is the sustained load a service can handle for a given task mix, arrival process and service objective. This chapter compares open and closed workloads and derives throughput bounds from resource demand. A peak-load case connects queueing, tail latency, timeouts and cost per successful task to benchmark design, profiling and scaling decisions.

## Keywords

Benchmarking · End-to-end task latency · Throughput · Concurrency · Queueing · Load testing · Profiling · Capacity planning · Cost per successful task

## 27.1 Workload models and capacity limits

### 27.1.1 Arrival processes and feedback

An open workload schedules arrivals by an external clock. A new request may arrive while its predecessor is still running. A closed workload maintains a fixed population whose members wait for a response and a think interval before issuing another request. Independent background jobs often fit the first model and population-limited interactions the second. Both can share a service.

Suppose ten users each keep one request outstanding with negligible think time. In steady operation, increasing mean response time from half a second to two seconds reduces the aggregate issue rate from about twenty to five requests per second. Slower responses automatically relieve pressure. If external jobs continue arriving at twenty per second, the closed test misses the waiting that would have accumulated. Scheduled arrivals, actual starts and completions all belong in the benchmark record.

### 27.1.2 Resource demand and shifting bottlenecks

Demand on an exclusive resource pool sums occupancy across visits. Suppose each task occupies one of two identical slots for a total of 100 milliseconds on average. The slots impose an ideal ceiling of twenty tasks per second. Two calls per task to a shared interface limited to thirty calls per second reduce the sustained ceiling to fifteen. Adding slots alone cannot lift that limit.

These bounds omit bursts and waiting. A batch can push its last task past a deadline even when average demand fits. Variation in service times further widens waiting times near saturation. Deliverable capacity must also satisfy tail latency, failure rate and queue stability requirements under representative arrivals.

A discrete model illustrates the difference. Let $B_t$ be the backlog just before $A_t$ arrivals at the start of second $t$. With capacity for 15 equal tasks per second, $B_{t+1}=\max(0,B_t+A_t-15)$. From an empty queue, twelve arrivals each second for four seconds leave zero backlog at each boundary. Delivering all 48 at once instead leaves 33, 18, 3 and 0. Mean arrival rate and final queue length coincide.

Under a two-slot deadline only 30 burst arrivals can finish on time. Sampling queue length after four seconds misses the entire overload. For variable task sizes the recurrence can track outstanding work at the bottleneck, with execution order determining which requests miss deadlines.

### 27.1.3 Long-tail failures during peak periods

Continuing the illustrative case from Chapter 26, suppose an enterprise opens its procurement agent to several departments. In the pilot run, the average end-to-end task latency is 18 s, below the 25 s target set by the team. During low-traffic weekday mornings, users can complete catalog lookups, budget checks, and procurement draft generation in succession, and the model latency shown on the dashboard has no obvious anomaly.

After month-end purchase requests are submitted in a burst, users begin reporting that the page stays on “Checking quote” for a long time. Monitoring shows that average latency has risen only to 23 s, which still looks close to the target, but P95 has reached 92 s and about 8% of tasks time out. Further inspection finds little change in model call time; most of the waiting occurs before the quote tool: the tool connection pool is exhausted and subsequent calls wait in a local queue, while a few long tasks fan out repeated queries and keep holding connections.

The mean neither shows the tail that users actually experience nor explains where time is spent. Optimizing model inference alone leaves the main bottleneck in place, while adding application replicas directly makes all replicas compete for the same external tool quota and can worsen timeouts.

This scenario shows that performance judgment requires observing the time distribution, task structure, queue position, failures, and resource constraints together. The chapter builds the end-to-end time model, then uses controlled load to find capacity boundaries, and incorporates quality and cost into scale-out decisions.

### 27.1.4 Why the mean cannot describe tails and timeouts

Average latency is easily pulled down by a large number of short tasks. Among one hundred tasks, if ninety complete within 10 s and ten take 100 s, and if the first ninety each take exactly 10 s, the mean is 19 s even though one in ten users waits far beyond the normal experience. P50 describes the typical task, P90, P95, and P99 describe the tail, and the maximum and timeout rate expose extreme cases [2](#ref-27-2).

Percentiles must state the sample count, time window, and estimation method together. For example, with the nearest-rank method and 60 observations sorted in ascending order, P95 is the 57th value, consistent with the convention for archived runs in [Chapter 34](../part8/ch34_capstone_reference_architectures.md#tab-34-2) (Table 34.2). Linear interpolation may produce different results for the same data. With only 20 runs, P99 is nearly equivalent to the maximum and represents the distribution poorly; aggregating a whole day into a single P95 can also hide peak periods. Reports should slice by fixed window, task type, and success status.

Timed-out tasks must not disappear from latency statistics. If the system terminates at 60 s, the report can record their latency as a censored value and report the timeout rate separately, giving both the latency of successful tasks and the time-bounded distribution over all started tasks. Reporting only successful tasks makes a version that times out more often look faster.

### 27.1.5 Model speed is not task speed

An agentic task may contain multiple model calls, retrieval, tool execution, approval waits, and state persistence. A fast first token from the model does not mean that tools complete quickly, and a fast single tool call does not mean that ten serial steps are fast. End-to-end task latency is determined jointly by the number of calls, the dependency structure, and waits.

Parallelism does not automatically shorten total time either. Two independent queries can run in parallel, but the subsequent synthesis must wait for both; excessive fan-out contends for connections, triggers rate limits, and increases failures. Performance optimization requires identifying the critical path rather than simply executing every step concurrently.

An end-to-end task may also span human approval. Business time spent waiting for approval and system processing time should be recorded separately. The former affects business turnaround, and the latter reflects platform capacity; a single merged number supports neither system optimization nor process evaluation.

### 27.1.6 Benchmarking starts with a clear question

Performance experiments can answer different questions: how many tasks a single instance can handle, whether adding replicas increases throughput, which resource saturates first, how large a queue a burst requires, or what one successful task costs. Different questions call for different load models and metrics.

Benchmark targets should be bound to the quality definitions of Chapter 26. Performance comparisons include only systems that meet the same task success and risk thresholds; otherwise a version that skips verification steps may look faster. The raw report also retains the resource consumption of all attempts so that failures and retries are not excluded from cost.

## 27.2 Basic quantities of end-to-end time and capacity

### 27.2.1 Time to first meaningful response and end-to-end task latency

Time to first meaningful response runs from when the system accepts the request until the user sees the first meaningful feedback. In a streaming interface, this can be the first comprehensible passage of text; a fixed placeholder such as “Received” should not count as a valid first response. End-to-end task latency runs from request acceptance until the task reaches a terminal state, including success, correct refusal, cancellation, timeout, and failure.

Time to first token is a model service metric and does not necessarily equal the user's first response. A request may first wait in a scheduling queue, and model output may pass through safety filtering and network buffering. The rendering layer can end the first-response timer only after content actually reaches the user interface.

Interactive tasks should also record stage progress times, such as the start of retrieval, waiting for approval, and tool completion. Good progress feedback improves the experience but cannot substitute for end-to-end task performance. A system must ensure both timely feedback and eventual task completion.

### 27.2.2 Service time, waiting time, and business time

Service time is the time a request actually occupies a resource for processing, and waiting time is the time it spends queueing before obtaining that resource. In an end-to-end system, every stage may contain both: a model gateway queues before inference, a tool pool queues before execution, and event writes may wait for a connection.

System time can be expressed as the sum of service time and waiting time for each critical-path stage, plus transport and rendering overhead. For parallel branches, take the longest branch that determines when subsequent steps can start rather than summing all branches. Retries and fallbacks form new stages and should be counted along the actual trajectory.

Human approval time belongs to business turnaround time. Capacity reports can give system active processing time, system queueing time, and human wait time separately, so that technical optimization and process optimization each have a clear object.

![End-to-end waterfall for an agent task showing scheduling waits, model calls, retrieval, parallel tools, verification, state writes, transport, and rendering, with service time and waiting time distinguished](../../images/part7/fig_27_01_end_to_end_waterfall-EN.svg)

<a id="fig-27-1"></a>

**Fig. 27.1** End-to-end time breakdown of an agent task

### 27.2.3 Model, retrieval, tool, and platform time

Model time should record at least queueing, time to first token, generation, and the complete response. When the system calls the model several times, it should record the call-level distribution, calls per task, and cumulative time. Cumulative model time can exceed end-to-end time because parallel calls overlap.

Retrieval time can be divided into query construction, vector or keyword search, reranking, and document retrieval. Tool time includes adapter validation, network connection, server-side processing, retries, and result transformation. Scheduling time includes task enqueue, worker lease acquisition, and waiting for a concurrency permit.

Transport and rendering are often overlooked. Cross-region networks, streaming buffers, serialization, front-end rendering, and client devices all affect the latency users perceive. Server completion time and browser completion time should be recorded through correlatable events rather than assumed to be identical.

### 27.2.4 Concurrency, throughput, and arrival rate

Concurrency is the number of tasks being processed or occupying resources in the system at a given moment; throughput is the number of tasks completed per unit of time; arrival rate is the number of tasks entering the system per unit of time. The three are related but distinct. Raising concurrency can increase throughput while resources are unsaturated; after saturation it only adds queueing and failures.

Under steady state, Little's law relates the average number of tasks in the system L, the average arrival rate λ, and the average time in the system W: L equals λ times W [8](#ref-27-8). It requires an approximately stable observation window and consistent counting of entering and leaving tasks. A rapidly growing queue, burst traffic, or a period with many timeouts cannot be handled by mechanically applying steady-state conclusions.

Throughput requires an explicit completion definition. Tasks started per minute do not equal tasks completed successfully per minute. Reports should distinguish at least arrival throughput, completion throughput, and successful throughput, and give the counts of failures, timeouts, and cancellations.

### 27.2.5 Utilization, saturation point, and backpressure

Utilization describes how busy a resource is. When a single resource approaches full load, a small traffic fluctuation can cause waiting to rise rapidly. The saturation point is not only the moment when CPU reaches 100%; a model token quota, tool concurrency, database connections, or an external rate limit may reach its ceiling first.

Backpressure makes upstream slow down, refuse, or degrade when downstream is congested. Without backpressure, queues grow continuously and tasks expire before they are actually executed. A sound system sets limits on queue length, waiting time, and task deadlines, and returns clear status to users.

Cancellation is also a form of capacity control. If background work continues to occupy models and tools after a user leaves or a task has timed out, it becomes ineffective load. Cancellation signals must propagate through the scheduling, model, tool, and state layers, and release latency should be recorded.

### 27.2.6 Percentiles, windows, and statistical units

Latency percentiles should be computed from task-level data; P95 values from individual instances must not be averaged again. Cross-instance aggregation requires merging raw histograms or using compatible mergeable summaries. Histogram bins must also cover the tail; otherwise all high-latency values fall into the last bucket.

A fixed time window facilitates comparison across load phases. Warm-up, steady-state measurement, and cool-down phases are labeled separately, and primary results use only the steady window specified by the protocol; burst tests retain the full time series to show queue growth and recovery.

Task duration, success status, and risk slice all affect the distribution. The P95 of short tasks does not represent long tasks, and failed tasks may appear faster because of quick rejection. Performance tables must be read together with the task mix.

### 27.2.7 The critical path determines the end-to-end time of parallel tasks

The time of serial steps adds approximately, while the completion time of parallel branches is determined by the slowest necessary branch. Suppose planning takes 2 s, two independent queries take 3 s and 5 s, and verification takes 1 s; if the queries truly run in parallel without additional waiting, the critical path is about 2 plus 5 plus 1, or 8 s, rather than 11 s.

Real systems also incur scheduling and join overhead. Two queries that are logically independent may contend for the same connection pool and execute serially in practice; a nonessential branch mistakenly made a join condition also lengthens the critical path. Waterfall charts should show both logical dependencies and actual start times to identify cases that are written as parallel but run serially.

Optimizing the critical path means addressing stages on the longest dependency chain first. Shortening a noncritical branch improves end-to-end task latency only when it exceeds the current critical branch or releases shared resources. This principle keeps teams from repeatedly optimizing the most visible calls that do not affect end-to-end results.

### 27.2.8 Service demand supports an initial capacity estimate

Service demand is the average amount of a resource that a class of tasks consumes. For example, if a medium task calls the model 3 times on average and each call occupies inference concurrency for 2 s, its model service demand is about 6 concurrency-seconds. If it calls the quote tool 2 times on average at 0.8 s each, its tool demand is about 1.6 connection-seconds. This estimate is used to find potential ceilings and still requires correction through load experiments.

Under ideal conditions, the sustainable throughput of a resource is constrained by its concurrency limit divided by the per-task service demand. With 60 model concurrency and an average demand of 6 concurrency-seconds, the theoretical ceiling is about 10 medium tasks per second. With a tool connection limit of 8 and a demand of 1.6 connection-seconds, the theoretical ceiling is about 5 tasks per second, so the tool may become the bottleneck first.

The calculation assumes a stable task mix, uniform resource utilization, and no rate limits or retries. Tail latency, batching, caching, and contention among different tasks change the actual result. The capacity model uses it as a starting point for experiments rather than treating the theoretical value as a production commitment.

## 27.3 Designing reproducible load experiments

### 27.3.1 Load models derive from actual arrivals and task mix

A load model describes arrival pattern, concurrency, task types, duration, user pauses, retries, and bursts. Letting virtual users loop endlessly produces an unrealistic closed workload in which a slower system reduces its own arrival rate. An open workload generates requests at a predetermined rate and is better suited to testing a service's ability to absorb external arrivals [11](#ref-27-11).

Production logs can supply arrival rates and task proportions, but accident retries, bots, and anomalous traffic must be removed. When a new system lacks logs, business events can be used for estimates, with the assumptions written into the capacity model. The load model is then refined with pilot data.

### 27.3.2 Locating the performance knee with seven load levels

The staircase experiment in this chapter uses seven load levels: an idle baseline and six ratio levels relative to the expected peak R (0.1R, 0.3R, 0.6R, 1.0R, 1.3R, and 1.6R), corresponding to low load, normal load, elevated load, expected peak, over-peak load, and limit load. Specific ratios are adjusted to system cost and risk.

Each level warms up first, then holds a fixed measurement window, and ends with cool-down or reset. A window that is too short is dominated by caches, connection establishment, and random fluctuation; a window that is too long raises cost and increases environment drift. The protocol records the duration, concurrency limit, arrival rate, and sample count for each level.

As load rises, observe successful throughput, P50, P95, P99, queue length, waiting time, error rate, and resource utilization together. Throughput that stops growing while latency continues to rise usually indicates that the system has passed effective capacity.

<a id="tab-27-1"></a>

**Table 27.1** Load levels and primary observation targets

| Level | Relative to expected peak | Primary purpose | Key signals |
| --- | ---: | --- | --- |
| Idle baseline | Near zero | Measure single-task and fixed overhead | Stage service time, cold start |
| Low load | 0.1R | Establish an uncontended baseline | P50, call counts, cost |
| Normal load | 0.3R | Simulate daily operation | Successful throughput, resource utilization |
| Elevated load | 0.6R | Observe the onset of queueing | P95, queue waiting |
| Expected peak | 1.0R | Verify the planning target | SLO, error rate, margin |
| Over-peak load | 1.3R | Identify the knee and backpressure | Saturated resources, rejections, and timeouts |
| Limit load | 1.6R | Verify protection and recovery | Queue limit, degradation, recovery time |

### 27.3.3 Short, medium, and long tasks enter the experiment together

A short task can be a single model call plus one query tool, a medium task contains two to four calls and a few branches, and a long task contains multi-step planning, multiple tools, and verification. Classification is based on trajectory structure and resource demand, not merely on labels assigned from historical duration.

Testing the three classes separately establishes a service demand baseline, while mixed testing reveals interference. A few long tasks can occupy workers, connections, or model concurrency and make many short tasks queue. Reports should give metrics for each of the three classes and overall.

The task mix is fixed across all candidates and load levels. If the high-load phase happens to contain more short tasks, a throughput increase cannot be attributed to system scale-out. The load profile should store the task pool, weights, and random seed.

### 27.3.4 Step, burst, mixed, and cold-start experiments

Step load raises the arrival rate at fixed intervals and is suited to observing the throughput knee and queue growth. Each step needs enough time to approach steady state; if the queue is still growing, the result for that step should not be interpreted as steady-state capacity.

Burst load multiplies the arrival rate for a short period and then returns to normal, checking queue absorption, backpressure, autoscaling, and recovery. Key results include peak queue length, rejection rate, P95 degradation, scale-out activation time, and queue drain time after traffic returns to normal.

Mixed load preserves realistic proportions of short, medium, and long tasks and may include controlled write operations for high-risk tasks. It comes closest to users competing for the same resources and should be the primary basis for capacity conclusions. Single-task microbenchmarks serve diagnosis and do not represent overall capacity.

Cold-start experiments run with no cache, no connections, freshly started instances, or an unestablished model session. They record the difference between the first task and the steady phase and check whether new instances created by scale-out further lengthen the tail once traffic has already risen.

### 27.3.5 Fixed experiment windows and environment configuration

Each experiment records code, model, prompts, tools, data, instance type, instance count, connection pool, queue, concurrency limits, timeouts, retries, network region, and external quotas. Performance is highly sensitive to configuration; a missing item makes reproduction difficult.

Experiment windows should avoid known external maintenance and record the actual service state. Candidate versions run in interleaved or randomized order so that one does not always run in idle periods and another in busy periods. When the environment drifts noticeably, the whole paired set should be rerun.

The load generator is deployed separately from the system under test, with sufficient CPU, network, and connection capacity. When the generator reaches its own limit, requests cannot be sent, creating the illusion that “system throughput has stopped growing while latency remains normal.”

### 27.3.6 Quality checks run throughout performance experiments

Tasks under stress must continue to use the success and constraint judgments of Chapter 26. A system may reduce latency by failing fast, truncating answers, or skipping verification. Every load level should report task success, approval compliance, evidence sufficiency, and state consistency.

Performance targets are constrained by quality thresholds. For example, effective capacity can be defined as the highest sustained successful throughput achievable while both task success and risk thresholds pass. In this way, “high throughput” that produces many erroneous results under overload does not enter capacity conclusions.

### 27.3.7 Warm-up, steady state, and cool-down require separate observation

The warm-up phase establishes connections, loads caches, initializes the runtime, and lets autoscaling reach its starting size. Including warm-up directly in steady-state data can let a single initialization inflate a low-load level; discarding warm-up entirely hides the experience of users during a real cold start. Warm-up is therefore reported separately, and the steady window is used for primary capacity comparisons.

Steady state does not mean that every metric becomes a flat line; it means that arrival rate, completion rate, and queue length show no sustained one-directional drift statistically. If the queue grows every minute, the load cannot be sustained over the long term even if average throughput within the window is stable. The team should extend the observation or lower the level until it can judge whether the system is truly balanced.

The cool-down phase observes backlog drain, connection release, cancellation propagation, and scale-in. Many calls that continue after load stops may indicate that tasks do not respond to cancellation or that the retry queue lacks deadlines. Cool-down evidence directly affects recovery evaluation after burst traffic.

### 27.3.8 The measurement system itself requires validation

The client, ingress, scheduler, model gateway, and tool services share a task identifier. In-process durations are computed from differences of readings on the same monotonic clock. For example, Python's `time.monotonic()` is unaffected by system clock updates, and its absolute readings have no meaning for comparison across nodes [6](#ref-27-6). When merging cross-service timelines, retain the synchronization error bound of each node.

Sampling affects tail visibility. Collecting detailed traces for only a few requests reduces observation cost, but request counts, errors, and latency histograms should cover all runs. If detailed traces retain only successful tasks, bottleneck analysis systematically lacks failure paths.

Observation itself consumes CPU, network, and storage. Tests can compare full observation with the production sampling configuration under the same load to determine whether monitoring overhead is significant. Audit and security events required after release must not be disabled to obtain attractive performance numbers.

## 27.4 Locating bottlenecks from curves and traces

### 27.4.1 Model service bottlenecks

Model bottlenecks appear as increased model queueing, slower time to first token, token quota approaching its limit, or rising throttling responses. Model calls per task and output token counts must be observed together, because an uncontrolled controller loop also creates model load.

Feasible optimizations include reducing unnecessary calls, compressing context, limiting output, merging steps that can be combined, selecting an appropriate model, and setting bounded concurrency. Before switching to a faster model, reverify the quality thresholds of Chapter 26.

### 27.4.2 Tool and external service bottlenecks

Tool bottlenecks appear as rising waiting or service time for a specific tool, connection occupancy, 429 rate limiting, timeouts, and more retries. Even a fast external service may have strict concurrency or rate limits that impose the capacity ceiling for the entire system.

Caching suits stable queries that may be reused and must not be applied to write operations that require real-time consistency. Batching can reduce round trips but increases per-batch waiting and the scope of failure. Every optimization must preserve permission, freshness, and idempotency semantics.

### 27.4.3 Queue, worker, and connection pool bottlenecks

A typical queue bottleneck signal is stable service time with continuously growing waiting time. Adding workers helps only while downstream capacity remains; once downstream is saturated, more workers intensify contention. Queues should record enqueue, acquisition, start, completion, and expiry times.

An undersized connection pool makes requests wait locally, while an oversized pool can overwhelm a database or external service. Pool size should be set in light of downstream limits, call duration, and instance count. When each application replica has its own pool, total connections equal the replica count times the pool limit, and scale-out must account for this amplification.

### 27.4.4 Throttling, timeouts, and failures form feedback loops

External throttling triggers retries, retries add load, and more load triggers more throttling. Without exponential backoff, jitter, and an overall budget, retries can form a retry storm. Performance reports should count initial requests and retries separately.

Timeouts set too short create unnecessary failures, while timeouts set too long hold resources for extended periods. Sound timeouts derive from stage latency distributions, task deadlines, and recovery semantics. When a write times out with an unknown outcome, the system should first query status or use the idempotency key instead of retrying directly.

### 27.4.5 The load generator can also become a bottleneck

The generator should record planned sends, actual sends, send delay, and client errors. When the actual arrival rate is below target while the system under test still has idle resources, check the generator, network, and client connections before declaring that the system has reached capacity.

Multiple generators can raise load but require a common clock and task identifiers. Result aggregation uses server receive events, while client-side timestamps are retained to measure user-side latency.

### 27.4.6 Joint curves identify effective capacity

Judging by the throughput curve alone is prone to error. Load, successful throughput, P95 latency, error rate, and queue length should share one time axis or one load axis. When arrival rate keeps rising, successful throughput flattens, and P95 and error rate rise markedly, the system is approaching or passing the capacity knee.

![Successful throughput, P95 latency, and error rate curves across load levels, marking the linear region, queueing region, saturation point, and protection region](../../images/part7/fig_27_02_load_capacity_curves-EN.svg)

<a id="fig-27-2"></a>

**Fig. 27.2** Relationship among load, successful throughput, P95 end-to-end task latency, and error rate. The curves show qualitative trends

The recommended operating limit is usually below the experimental saturation point to absorb traffic fluctuations, failures, and external service jitter. Margin size is determined by business deadlines, scale-out speed, and risk and cannot be fixed at a simple percentage.

<a id="tab-27-2"></a>

**Table 27.2** Common bottleneck signals and verification experiments

| Candidate bottleneck | Main signals | Verification method | Possible measures |
| --- | --- | --- | --- |
| Model service | Model queueing, rate limiting, slower first token | Fix tool load and vary model concurrency | Call reduction, context control, routing |
| Tool service | Rising P95 and 429 responses for a specific tool | Step load on one tool, quota checks | Bounded concurrency, caching, batching |
| Scheduling queue | Stable service time, growing waiting time | Compare enqueue and start times | Backpressure, priorities, more workers |
| Connection pool | High pool wait while downstream has spare capacity | Change the pool limit and observe downstream | Pool tuning, connection reuse |
| Database | Rising query and lock waits | Query profiling, index and lock checks | Indexes, shorter transactions, read/write separation |
| External throttling | 429 responses and retries growing together | Rate-limit experiments, quota checks | Global rate limiting, backoff, quota requests |
| Load generator | Actual sends below plan | Client resources and send delay | Distributed generators, connection tuning |

### 27.4.7 Controlled experiments verify bottlenecks rather than relying on correlation

Metrics that change together can only generate a bottleneck hypothesis. For example, rising model queueing and end-to-end P95 may indicate insufficient model capacity, or an upstream task may have generated more model calls. Verification changes one key constraint at a time, such as raising model concurrency with the number of calls per task fixed, or lowering the arrival rate while keeping the model configuration unchanged. This check follows the hypothesis, prediction, and experiment steps of performance analysis [3](#ref-27-3). When designing multifactor experiments, Jain's experimental design methods are also a useful reference [5](#ref-27-5).

If adjusting one resource raises successful throughput, reduces the corresponding wait, and other resources still have spare capacity, the evidence for the bottleneck is strengthened. If end-to-end performance does not change, the original metric may be only an accompanying signal. All verification experiments keep the task mix and quality thresholds constant to avoid creating improvement by reducing work.

Hot spots reported by profiling tools also need to be interpreted in task semantics. A CPU hot spot may come from necessary safety checks that removing outright would violate constraints; high event write volume may reflect audit requirements. Optimization can use batching, asynchronous processing, or a more efficient implementation, but a necessary control must not be removed simply because it consumes resources.

## 27.5 Cost, concurrency options, and capacity boundaries

### 27.5.1 Cost per successful task

The numerator of cost per successful task is all relevant costs in the observation window, including consumption by successes, failures, timeouts, and retries; the denominator is the number of tasks that meet the success and risk thresholds of Chapter 26. Summing only the costs of successful runs hides the actual expenditure caused by failed attempts.

Cost can be broken down into model input and output tokens, retrieval and tool calls, compute instances, storage and network, third-party services, and necessary human processing. Fixed costs are allocated within the selected window under consistent rules, and reports also give variable cost to facilitate comparison across scales.

Quality, latency, and cost must be compared on the same task set and budget. A low-cost candidate with a lower success rate may have a higher cost per successful task, and a high-quality candidate with too many calls may exceed what the business can accept.

<a id="tab-27-3"></a>

**Table 27.3** Reporting conventions for cost per successful task

| Cost item | Scope | Allocation method | Notes |
| --- | --- | --- | --- |
| Model calls | All attempts and retries | Actual usage per run | Record input, output, and cached pricing |
| Tools and retrieval | All requests | Per call or service billing | Failed external calls may still be charged |
| Compute resources | Full measurement window | Allocated by instance time | Includes idle headroom and scale-out delay |
| Storage and network | Trajectories, state, and transport | Per window or actual usage | Long trajectories increase downstream cost |
| Human processing | Approval and error correction separated | Estimated by role time | Normal approval is not mixed with rework |
| Per successful task | Sum of the costs above | Divided by verified successful tasks | Failures and timeouts must not be removed from the numerator |

### 27.5.2 Serial execution, bounded concurrency, and unbounded fan-out

Serial execution keeps resource use controlled and the trajectory clear but produces higher end-to-end latency when there are many independent tools. Bounded concurrency allows a limited number of independent branches to run at once, shortening the critical path while protecting downstream systems. Unbounded fan-out may reduce single-task time in the short term but quickly exhausts connections and quotas when many tasks run concurrently.

Concurrency limits should be layered: fan-out per task, tasks per user, tool calls per instance, external requests for the whole service, and provider quotas. Rate limiting inside a single worker alone still allows replicas to exceed a global limit after scale-out.

When comparing concurrency options, keep load, tasks, and quality thresholds the same, and report end-to-end latency, successful throughput, error rate, cost per successful task, and downstream utilization. The best option usually sits where returns begin to diminish while risk has not yet risen rapidly.

### 27.5.3 Queue capacity and task deadlines

Suppose an idle slot completes one task per second. Five tasks arriving two seconds apart over ten seconds encounter no queue. If all five arrive together, the last waits four seconds to start. Both streams average 0.5 tasks per second, yet two tasks in the burst would exceed a two-second waiting allowance. Equal average utilization permits different volumes within the deadline.

Within a queue boundary, the net queue change equals actual enqueues minus departures. Departures include tasks that obtain a resource and start processing, as well as tasks canceled or expired while waiting. Before the queue limit is reached, sustained net inflow grows the backlog. Once the queue is stable, successful throughput, timeouts, and quality thresholds should still be checked separately.

For a stable queue, multiply the long-run departure rate by the mean time spent waiting in that queue to estimate its mean size. Count canceled and expired entries in both quantities when they are part of the queue population. Set a queue limit using the waiting deadline, scheduling policy, and measured behavior under bursts. Tasks should carry a deadline on entry so that tasks predicted to start too late can be rejected or degraded early.

Priorities are useful for distinguishing interactive tasks, background tasks, and high-impact recovery tasks, but they must prevent long-term starvation of low-priority work. Scheduling metrics should report waiting and completion by priority rather than only in aggregate.

### 27.5.4 Scale-out gain and shared bottlenecks

Scale-out gain can be expressed as the successful throughput increment delivered by added resources, observed together with P95, error rate, and cost. Large-scale computing systems need to be examined from the perspective of the whole set of machines and their interconnects [1](#ref-27-1). For example, if application instances double while successful throughput increases by only 20%, check whether shared models, tools, databases, or quotas have become the bottleneck, then verify by changing constraints one at a time.

Horizontal scale-out also amplifies connection pools, cache stampedes, and model concurrency. The capacity model should list per-replica resources and global resources and compute their limits separately. Scale-out tests should cover at least one, two, and multiple replicas, observing whether gains are approximately linear and where they begin to diminish.

Autoscaling based on CPU may be unsuitable for agentic services limited mainly by external quotas. Queue waiting, in-flight tasks, token rate, or tool throttling may be more direct signals, but any policy must account for scale-out activation time and cold-start cost.

### 27.5.5 Measured scope and extrapolation assumptions

Capacity conclusions hold only for the measured configuration, task mix, load range, and environment. If the highest test reaches 100 tasks per minute, the system cannot be claimed to support 1000 tasks per minute. Extrapolation can support planning, but assumptions must be explicit and follow-up verification scheduled. The NIST definition of cloud computing lists on-demand self-service, resource pooling, and measured service as essential characteristics; these characteristics do not remove the boundary above [10](#ref-27-10).

Simple linear extrapolation requires approximately stable resource utilization and scaling efficiency, whereas queueing systems are typically nonlinear near saturation. External quotas, the proportion of long tasks, cache hits, and failure retries all break the linear relationship.

Capacity tables should list the measured ceiling, recommended operating limit, planned peak, and unverified targets separately. The recommended operating limit is determined jointly by quality, P95, errors, and margin, not by choosing the highest load at which the experiment still barely returns results.

### 27.5.6 Capacity models turn demand into resource plans

Capacity model inputs include peak arrival rate, task proportions, service demand for each task class, quality targets, latency targets, external quotas, growth forecasts, and failure margin. Outputs include instance count, workers, concurrency limits, queue limits, connection pools, model and tool quotas, cost, and scale-out triggers.

The model first establishes single-task resource demand from low-load measurements, then corrects for contention effects using mixed load. Gunther organizes capacity planning as a continuous process of assessment and adjustment [4](#ref-27-4). When estimating contention for shared resources, Menascé et al.'s modeling methods for software contention can be consulted [9](#ref-27-9). The chapter uses step and burst experiments to check estimation error and then revises the model accordingly.

<a id="tab-27-4"></a>

**Table 27.4** Core inputs and outputs of capacity planning

| Category | Core fields | Source |
| --- | --- | --- |
| Business load | Normal, peak, burst multiplier, growth rate | Business plan, production logs |
| Task mix | Short, medium, and long proportions; tool distribution; risk slices | Chapter 26 task set, trajectories |
| Service demand | Model, tool, retrieval, and state service time | Low-load profiling |
| Quality constraints | Success rate, approval, state consistency | Chapter 26 metric dictionary |
| Performance targets | Time to first meaningful response, P95 end-to-end task latency, timeout, throughput | Performance budget |
| External constraints | Model tokens, tool rate, connection limits | Provider and platform configuration |
| Resource outputs | Instances, workers, concurrency, queues, connections | Capacity model |
| Economic outputs | Cost per successful task, peak cost, margin cost | Billing and load experiments |

### 27.5.7 An estimation example for a constrained tool scenario

The teaching example sets weekday peak arrivals at an estimated 120 tasks per minute, with short, medium, and long tasks accounting for 50%, 35%, and 15% and averaging 1, 2, and 4 quote-tool calls respectively. If each call occupies a connection for 0.75 s on average, the weighted average number of calls per task is $0.50\times1+0.35\times2+0.15\times4=1.8$, and the average tool service demand is $1.8\times0.75=1.35$ connection-seconds.

With a global limit of 8 concurrent connections for the quote tool, ignoring tails and other overhead, the theoretical processing capacity is about 5.9 tasks per second, or about 356 tasks per minute. This number exceeds the expected peak, but it does not by itself show sufficient capacity, because the tool may also have a requests-per-minute limit and the four calls of a long task create stage-specific fan-out.

The 356 tasks per minute are a planning estimate derived from connection time. If connections stay saturated and requests wait to acquire them, adding application replicas increases contention. If connections remain available while workers stay busy, a useful test adds one replica at a fixed tool quota and tracks both successful throughput and tail latency.

To show how to leave margin, suppose further that mixed load passes all thresholds at 160 tasks per minute and that at 180 tasks per minute tool P95 exceeds the budget and 429 responses appear. Choose 160 tasks per minute as the planned arrival limit for this hypothetical scenario; the expected peak differs from the limit by 40 tasks/min, and the margin calculated against the limit is 25%. Successful throughput should also be recorded separately for each load level.

If the business forecasts a peak of 170 tasks per minute in six months, planning can compare requesting a higher tool quota, extending caching to cover read-only queries, staggering background tasks, and introducing a second provider. Each option requires retesting result consistency, cost, and failure semantics.

### 27.5.8 Failure margin and growth margin should be kept separate

Growth margin absorbs gradual increases in business volume, while failure margin maintains critical tasks when a single instance, a single region, or an external service degrades. Combining the two into a single percentage hides different recovery targets. For example, 20% idle capacity may suffice for daily growth but not for absorbing traffic after one region fails.

The capacity model should list available resources and permitted tasks separately for normal, peak, and degraded states. A failure state may lower the priority of background tasks, tighten long-task concurrency, or route high-risk writes to human confirmation, but it must not quietly lower correctness or permission standards.

Failure margin must also account for correlation. When multiple application replicas share the same model provider, replica redundancy does not protect against provider throttling; when two tool regions use the same database, they do not provide complete fault isolation. Capacity planning and the fault domain analysis in Chapter 28 need to share a resource dependency graph.

## 27.6 Performance budgets and reusable assets

### 27.6.1 Allocating performance budgets along the critical path

Performance engineering requires considering response time targets during design [12](#ref-27-12). This chapter allocates the end-to-end budget across ingress, scheduling, model, retrieval, tool, verification, state, and rendering stages. A budget does not require every call to land exactly on a fixed value; it sets monitorable bounds for P50, P95, timeouts, and errors.

First-response budgets and end-to-end task budgets are set separately. An interactive system can provide comprehensible progress while the complete task still needs tens of seconds, but progress events must come from real state. Background tasks place more weight on completion deadlines, successful throughput, and queue waiting.

Budgets must also differ by task type. Applying a short-query target to long tasks produces many meaningless alerts, while applying a long-task target to short queries hides experience degradation. A shared service level objective can be composed from task slices weighted by business importance.

### 27.6.2 Three dedicated assets

The three files are obtained through the [companion resources](../asset_contract.md).

`capacity_model.md` records the task mix, connection service demand, ideal ceiling, and margin for the quote tool, marking the teaching assumptions item by item.

`load_profile.yaml` stores the open arrival model, load levels, task classes and weights, durations, warm-up and cool-down, concurrency limits, burst patterns, and random seed. The load generator and the report should use the same configuration.

`profiling_report.md` registers the existing local example entry point and the collection conventions for the procurement load test. After formal runs, the report should link versions, time breakdown, load curves, bottleneck evidence, quality results, cost, and capacity boundaries.

The local load generator in the [companion resources](../asset_contract.md) records scheduled dispatch, receipt, service start, and completion separately. A task that joins the queue during warm-up and succeeds inside the measurement window contributes to successful throughput but falls outside the latency cohort defined by arrivals in that window. Conversely, tasks arriving near the end of the window must be followed to completion to avoid missing the longest waits. The simulated quote service uses timed waits, so measurements include local scheduling overhead.

### 27.6.3 Performance reports use a unified structure

<a id="tab-27-5"></a>

**Table 27.5** Suggested structure of a profiling report

| Section | Main content | Key evidence |
| --- | --- | --- |
| Objective and scope | Decision question, target, tasks, quality thresholds | Protocol and Chapter 26 benchmark card |
| Environment configuration | Versions, instances, concurrency, queues, connections, quotas | Configuration snapshot |
| Load design | Levels, durations, arrival model, task mix | `load_profile.yaml` |
| Time breakdown | Time to first meaningful response, end-to-end task latency, service time, and waiting time | Correlated events, waterfall chart |
| Load results | Throughput, percentiles, errors, queues, utilization | Raw time series |
| Bottleneck analysis | Candidate bottlenecks, verification experiments, conclusions | Stage metrics, trajectories |
| Cost and capacity | Cost per successful task, ceiling, margin, extrapolation | Billing, capacity model |
| Improvements and retesting | Measures, expected impact, retest conditions | Owners and acceptance metrics |

Curves in the report are generated from saved raw data. Simulated endpoints and real endpoints are labeled separately, and simulated latency cannot represent actual provider behavior. Raw time series, run identifiers, and configuration snapshots make aggregate conclusions reviewable. Real-time and offline processing can share raw observations and metric definitions. In the OpenTelemetry metrics data model, for example, delta and cumulative aggregation temporality cannot be mixed directly [7](#ref-27-7). The chapter retains temporality and time windows on export so that results can be recomputed offline.

### 27.6.4 From performance budgets to operational governance

The capacity model supplies the recommended operating limit, scale-out triggers, queue protection, external quotas, and cost budget to Chapter 30. After launch, actual arrival rates, task mix, and service demand are written back to the model continuously so that the capacity plan updates as the business changes.

Timeouts, retry storms, ineffective cancellation, and partial execution found in performance experiments feed into the reliability analysis of Chapter 28. Performance and reliability affect each other: failures add retry load, and overload creates more failures, so evidence from both must be reviewed together.

Changing models, prompts, tools, concurrency, or task mix can invalidate earlier capacity conclusions. Teams can build an impact matrix that states which changes require a microbenchmark, a local stress test, or a full capacity retest.

Replaying peak traffic with its original interarrival intervals and comparing it with evenly spaced arrivals isolates burst effects. If only the original trace develops a long tail at the same minute volume, queue depth and quota replenishment during the peak warrant inspection. Minute averages cannot reconstruct that timing.

## Chapter summary

Agent performance is determined jointly by models, retrieval, tools, scheduling, transport, rendering, and queueing. Average latency is insufficient to describe the tail; reports need time to first meaningful response, end-to-end task latency, P50, P95, P99, timeouts, and task slices. Decomposing service time and waiting time locates the critical path, while concurrency, throughput, and arrival rate describe different aspects of system behavior under load. The reproducible experiment design in this chapter uses seven load levels, short, medium, and long tasks, and step, burst, mixed, and cold-start tests, with quality checked continuously under fixed configuration and windows. Bottlenecks may lie in models, tools, queues, connection pools, external quotas, or the load generator, and only joint curves and verification experiments can confirm them. Cost per successful task brings failures and retries into economic evaluation, and the capacity model connects business load, performance budgets, external constraints, and resource options. Together, the load profile, capacity model, and profiling report form the performance evidence that carries experiments into production governance.

## References

<a id="ref-27-1"></a>

[1] Barroso L A, Clidaras J, Hölzle U (2013) The Datacenter as a Computer: An Introduction to the Design of Warehouse-Scale Machines, 2nd edn. Morgan & Claypool. https://doi.org/10.1007/978-3-031-01741-4.

<a id="ref-27-2"></a>

[2] Dean J, Barroso L A (2013) The Tail at Scale. Communications of the ACM 56(2):74–80. https://doi.org/10.1145/2408776.2408794.

<a id="ref-27-3"></a>

[3] Gregg B (n.d.) [Performance Analysis Methodology](https://www.brendangregg.com/methodology.html). Scientific Method.

<a id="ref-27-4"></a>

[4] Gunther N J (2007) Guerrilla Capacity Planning: A Tactical Approach to Planning for Highly Scalable Applications and Services. Springer. https://doi.org/10.1007/978-3-540-31010-5.

<a id="ref-27-5"></a>

[5] Jain R (1991) The Art of Computer Systems Performance Analysis. Wiley. [Publisher description and table of contents](https://www.wiley.com/en-us/The+Art+of+Computer+Systems+Performance+Analysis%3A+Techniques+for+Experimental+Design%2C+Measurement%2C+Simulation%2C+and+Modeling-p-9780471503361).

<a id="ref-27-6"></a>

[6] Python Software Foundation (n.d.) [Time access and conversions](https://docs.python.org/3.11/library/time.html#time.monotonic). Python 3.11 documentation.

<a id="ref-27-7"></a>

[7] OpenTelemetry (n.d.) [Metrics Data Model](https://opentelemetry.io/docs/specs/otel/metrics/data-model/). Sums and aggregation temporality.

<a id="ref-27-8"></a>

[8] Little J D C (1961) A Proof for the Queuing Formula L = λW. Operations Research 9(3):383–387. https://doi.org/10.1287/opre.9.3.383.

<a id="ref-27-9"></a>

[9] Menasce D A, Almeida V A F, Dowdy L W (2004) Performance by Design: Computer Capacity Planning by Example. Prentice Hall.

<a id="ref-27-10"></a>

[10] NIST (2011) The NIST Definition of Cloud Computing. Special Publication 800-145. https://doi.org/10.6028/NIST.SP.800-145.

<a id="ref-27-11"></a>

[11] Schroeder B, Wierman A, Harchol-Balter M (2006) Open Versus Closed: A Cautionary Tale. In: Proceedings of the 3rd USENIX Symposium on Networked Systems Design and Implementation, pp 239–252. https://www.usenix.org/conference/nsdi-06/open-versus-closed-cautionary-tale.

<a id="ref-27-12"></a>

[12] Smith C U, Williams L G (2001) Performance Solutions: A Practical Guide to Creating Responsive, Scalable Software. Addison-Wesley.
