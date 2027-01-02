# Chapter 30: Production Deployment, Monitoring, and Governance

## Abstract

Production governance connects service objectives, active versions and accountability to individual tasks. This chapter compares three deployment tiers and examines admission, in-flight work, observability and retirement. An R17/R18 rollback exercise and CPU experiments illustrate how to verify and restore the effective configuration across code, models, prompts, tools, knowledge and caches.

## Keywords

Production deployment · Observability · Service level objectives · Canary rollouts · Rollback · Governance

## 30.1 Production governance and change control

### 30.1.1 Effective state and canary control

A service exposes three distinct states. Desired state records the approved release, deployed state records components loaded by each instance, and effective state records the combination a task actually used. During rolling updates, old instances may finish accepted work while new instances consume previously cached results. A deployment manifest alone cannot reconstruct the evidence behind each decision.

Release governance therefore connects tasks to their runtime composition. A long task can pin dependencies at admission or migrate at an explicit checkpoint. Pinning facilitates review but requires old dependencies to remain available. Migration shortens coexistence while requiring evidence that the new version interprets intermediate state correctly. Both strategies remain subject to current access restrictions after revocation.

A canary release limits exposure while gathering evidence. Random request assignment can balance traffic but split a session across versions. Tenant assignment preserves continuity, although a few large tenants can dominate results. Assignment units affect both the scope of failure and the number of statistically independent observations.

Suppose a thousand canary calls come from only two tenants, each sharing a knowledge configuration. If a configuration triggers failure, repeated requests from the same tenant add no configuration coverage. Expansion decisions should examine task volume, independent configurations and complete business cycles separately. Signals of irreversible harm warrant stopping rules that act before aggregate changes become statistically apparent.

Canary control must account for delayed outcomes. Suppose a service receives one hundred tasks per minute, routes a tenth to the candidate release, and observes outcomes ten minutes later. Even if the first task fails, about a hundred candidate tasks can enter before an outcome-based alarm becomes possible. Two more minutes to roll back add roughly twenty exposures under continued admission. Faster polling saves time only after outcomes appear.

A limit of twenty unverified exposures can instead be implemented as an in-flight cap. Each admission holds a slot until independent confirmation. Long delays stall expansion and slow evidence collection. For rare severe errors, early checks of policy versions and approval paths can pause expansion before outcomes arrive. Subsequent business results remain necessary to validate these leading indicators.

At a steady ten admissions per minute and a fixed ten-minute verification delay, the continuous policy has about 100 unverified tasks in flight. The 120 exposures over twelve minutes count all admissions, including tasks already verified. A cap of 20 unverified tasks lets the first 20 enter in about two minutes, then stalls admission until the first results arrive. If slots are immediately reused after verification, the long-run rate is at most $20/10=2$ tasks per minute. The cap bounds outstanding exposure. It permits more than 20 admissions over the lifetime of the test. A separate cumulative limit is needed if every admission incurs an irreversible cost.

Across a task's lifecycle, release timing, active index or policy versions, and in-flight task state define three key audit checkpoints. Admission at time $t_{\text{in}}$ binds the release manifest and immutable knowledge snapshot; deployment switching or rollback at $t_{\text{sw}}$ updates worker configurations and cache partitions; commitment or delivery at $t_{\text{out}}$ rechecks live authorizations and active security policies. Recording these checkpoints alongside traces for intermediate dependency changes is necessary to reconstruct behavior across a deployment boundary.

### 30.1.2 Responsibility for a Deployed Service

A customer service agent’s knowledge base receives a batch of new product documents. When the retrieval index is updated, entries for older products are incorrectly mapped to new models. Answer quality deteriorates within hours, but the monitoring system reports normal API availability. The team rolls back the most recent code deployment. The knowledge index and cache still use the new versions, so the errors persist.

The incident exposes two gaps. The release record omits the knowledge version, and the service objective measures only HTTP success. The team traces affected tasks to the faulty index, restores the knowledge snapshot, cache, and related prompts, then reruns those tasks to verify the answers.

Assign each agent release a unique `release_id` linking its code image, model identifier, prompt bundle, tool catalog, policies, knowledge snapshot, and data schemas. A change to any single component also creates a new release record.

Without coordinated version binding, rolling back one component can break cross-artifact contracts. Suppose new code `support-service@4.0.1` expects structured outputs conforming to `support-record@3` with a required `evidence_version` field, while an older prompt bundle `support-answer@4.1` omits that field. Reverting only the prompt bundle under strict schema validation without a compatibility fallback causes deserialization and audit failures whenever the model omits that field, turning a content regression into a parsing outage.

The impact of a shutdown helps determine the deployment tier. When a departing instance holds the sole record of pending work in memory, a replacement restores admission capacity but loses that work. A durable shared queue preserves requests, yet the successor must identify external actions already completed. Identical replica counts can therefore require different recovery evidence.

### 30.1.3 Single Instances and Queue Ownership

A single instance works well for classroom exercises, personal projects, and low-traffic internal tools. Model calls, tool adapters, and state management may all run in one process. This shortens the debugging path, but it creates a larger failure domain and limits scaling and isolation. Even in a single-instance deployment, separate user identities from service identities and restrict local credentials.

A classroom demonstration can receive requests, make calls, and preserve state in one process, but it still needs separate logical identities. Users submit tasks, the service accesses models, tools use credentials to access business systems, and administrators publish configuration. Binding all these capabilities to one administrator account may simplify debugging, but an incident can then affect the entire environment.

Even a single instance needs a defined location for persistent state. After a crash, operators must be able to recover records of accepted tasks, submitted actions, and saved outputs. If conversations and steps exist only in memory, a restarted process cannot distinguish an action that never ran from one whose response was lost.

Backups should include the configuration and necessary data references. Restoring a code directory without the corresponding knowledge index, schemas, and prompt versions can produce a service that behaves differently from the pre-incident system. The recovery runbook should check the full manifest even after the program starts successfully.

Queues separate request intake from the execution of long-running tasks, making concurrency, retries, and cancellation easier to control. Worker processes can allocate resources by task type so that slow tools do not occupy every thread. Queue events need idempotency keys and a visible state machine. When a user cancels an operation, workers should stop any subsequent calls.

The intake service creates tasks and manages their deadlines; the queue delivers tasks, workers execute them, and the status database tracks progress. Define which component may update each field at each stage. If two workers receive the same task, use leases, conditional updates, or another coordination mechanism to prevent duplicate submission of the same intent. Choose the mechanism to fit the architecture.

A worker restart can interrupt calls in progress. During recovery, inspect task state and external results; do not infer business completion from whether the local process exists. Keep redelivery handling idempotent, and ensure that a worker whose lease has expired cannot submit further actions.

Queues can smooth peaks, but they can also hide delays: the intake interface may respond quickly while tasks remain queued. The service level objective should measure time from receipt to final result and distinguish queueing time from execution time. Otherwise, the system may appear highly available at the interface while missing users’ deadlines.

Define what it means to accept a task. After submission, return an accepted status only when the task and its required input references have been durably stored and can be tracked. If the service returns success before asynchronously writing to the queue, a write failure can leave the user with an unqueryable task ID. Separate intake events from execution events, and show whether each task is accepted, queued, running, awaiting confirmation, or complete. Keep recoverable records at every stage.

Worker ownership must cover the submission window. A lease identifies the worker scheduled to handle a task, but external tools must also verify the current task version and business idempotency key. If a paused worker resumes after losing ownership, it must not initiate writes. A replacement first reads persistent state to determine whether the original operation was not submitted, completed, or has an unknown outcome, then decides whether to continue. Redelivery does not mean every action should be repeated from scratch.

Plan capacity against users’ deadlines. Suppose a worker completes one task every 20 seconds on average. Four concurrent workers can complete about 12 tasks per minute under stable conditions; if 18 arrive per minute, the backlog will keep growing. Adding instances also requires headroom in shared tools and model quotas. Consider queue length, oldest-task age, and expected wait time; CPU utilization alone cannot show whether more tasks can be accepted.

Carrying those numbers forward quantifies how interface availability diverges from user deadlines. An excess of 6 tasks per minute accumulates 60 queued tasks in 10 minutes; at a processing rate of 12 tasks per minute, a task entering at the tail of that 60-item backlog waits about 5 minutes in the queue before execution starts. Throughout that interval, the asynchronous intake endpoint still returns success codes, leaving teams blind to widespread deadline misses if they monitor only intake availability.

Specify delivery terms for both synchronous requests and asynchronous tasks. Return short query results in the original response. When accepting a long report job, provide a task ID and specify how the user will be notified. Closing the page leaves the job running. Selecting Cancel creates a separate cancellation event. Deliver the finished material only through agreed channels. State the deadline, storage location, and notification scope at intake and honor them throughout the task.

### 30.1.4 Multitenant Boundaries and Shared Resources

A multitenant platform shares scheduling, model gateways, and observability infrastructure. Isolate each tenant’s data, identities, keys, quotas, and audit records. Carry tenant IDs through tasks, state, caches, vector indexes, and logs. Require separate approval and an audit record for administrative actions across tenants.

Table 30.1 shows how identity, data, and network boundaries change as a deployment grows from a single instance to a multitenant platform.

<a id="tab-30-1"></a>

**Table 30.1** Deployment tiers and operational boundaries

| Tier | Identity boundary | Data boundary | Network boundary | Minimum operational responsibilities |
| --- | --- | --- | --- | --- |
| Single instance | User and local service identities | Project directory and single store | Permitted model and tool domains | Ownership, backup, failure recovery |
| Queue workers | Gateway, queue, and worker identities | Task and event stores | Interservice traffic and external tools | On-call coverage, capacity, cancellation, retries |
| Multitenant platform | Tenant, platform, and administrator identities | Tenant-specific storage, caches, and indexes | Partitions, egress, and management plane | Platform SRE, security, and data owners |

Consider where a report remains available after the client disconnects. In Fig. 30.1a the application reads the local project store. In Fig. 30.1b the gateway returns a task ID that identifies a durable record. In Fig. 30.1c the service must also verify that the current principal may retrieve this report in the selected tenant, even when the result is cached.

![A single instance stores tasks locally. A gateway persists tasks before queueing their IDs for workers. A shared scheduler enforces quotas across separate tenant namespaces. Downloads recheck access.](../../images/part7/fig_30_01_deployment_tiers-EN.svg)

<a id="fig-30-1"></a>

**Fig. 30.1** State and isolation in three deployments. (a) A single instance keeps project state locally. (b) The gateway persists the task before queuing its ID. (c) Tenants share a scheduler and have separate namespaces. Cache access and downloads require a current authorization check

Carry the tenant ID through task state, object storage, caches, retrieval indexes, approvals, and audit records. Even with correct database filters, a cache key that omits the tenant can expose one tenant’s data to another. Trace tenant isolation through the entire data flow, starting with authentication at login.

Cross-tenant leakage frequently arises in shared result caches. Even when row-level database security and vector-index namespaces isolate tenants properly, a caching layer that hashes only the normalized query string without `tenant_id` and `knowledge_snapshot` breaks isolation. When tenant T1 queries a proprietary warranty exception and populates the cache, an identical phrasing from tenant T2 hits that entry and exposes T1's private summary, bypassing every downstream authorization check.

Record platform administrators’ troubleshooting permissions separately. Administrators may view operational metrics without having default access to all tenant content. Access to content, when necessary, should be controlled and audited. Platform operations do not replace user delegation, and service accounts must not use their technical capabilities to expand a user’s scope.

Shared model quotas and worker pools also affect availability isolation. A tenant’s long-running tasks can exhaust shared resources and affect others. Define enforceable rules and exceptions for quotas, scheduling, and resource pools; high-priority tasks remain subject to total capacity. If promised demand exceeds capacity, adjust the service commitment rather than hiding the shortfall through model routing.

Trace tenant isolation through one report. Task Q belongs to T2 and reads T2’s index. Its result cache key includes T2, and the report resides in T2’s object namespace. At download time, check the current principal’s permissions for T2 again. Omitting tenant scope at any step can create a cross-tenant access path. Test with similar documents bearing distinct IDs in two tenants. Query each tenant and verify the scope of every read and generated artifact.

Make shared-resource allocation rules enforceable. If one tenant submits 100 long reports while another submits one short query, a single FIFO queue may leave the short query waiting. Set per-tenant concurrency limits, queue shares, and maximum task budgets, and schedule at the task level when needed. Priority changes how scarce resources are allocated; it does not bypass authorization or data boundaries. Record the reason and duration of quota changes so a temporary increase does not become permanent occupation of shared capacity.

Suppose tenant A places 100 reports in an empty four-worker FIFO queue just before tenant B submits a five-second query. Each report occupies a worker for 20 s. The reports require 2,000 worker-seconds, or 25 waves of four reports. B waits $25 \times 20 = 500$ seconds before starting. With a two-worker cap for A and a scheduler that can skip ineligible reports, B can start immediately in this two-tenant example. A cap alone offers no general waiting-time bound. If other tenants can borrow every slot, such a bound requires a limit on how long borrowed slots can remain occupied and a rule for serving waiting queries.

Observability and backups are also part of isolation. Metrics can usually be aggregated, while detailed traces may contain object IDs or business data. Tenant administrators should read only their own authorized events. If a backup restores T1’s index into T2’s namespace, online authentication may work correctly while still returning the wrong data. In recovery drills, use synthetic tenants to verify storage, indexes, caches, and download paths, and confirm that post-recovery boundaries match the intended ones.

### 30.1.5 Control Plane and Execution Plane

Release, configuration, and permission management belong to the control plane; processing and tool calls belong to the execution plane. If the control plane is temporarily unavailable, whether already-approved low-risk tasks may continue depends on configuration validity periods and authorization requirements. Keep high-risk tasks pending when current permissions cannot be established.

When the execution plane fails, the control plane must still be able to throttle traffic, stop operations, and roll back. If both depend on the same unavailable service, operators may have no way to intervene. List emergency control paths and their dependencies during architecture review. Keep the ability to stop operations outside the failure domain it controls.

Keep the emergency stop path short and document its dependencies. During an incident, it may be impossible to disable an outbound tool if shutdown relies on the failing model or an unavailable business database. Provide the execution gateway with access-controlled switches for individual actions and time-limited configurations. On-call staff operate them according to the runbook; execution processes confirm which settings they loaded. Record each change, its propagation, and instances that have not acknowledged it. A dashboard showing “off” is not sufficient evidence.

Once the control plane recovers, reconstruct the sequence of operations during the outage. Refreshing an old configuration after disabling a tool could reenable it. The release controller should compare versions and reject stale updates. Use the historical release ID to reconstruct which model and prompt a task used. Apply current restrictions to decide what it can still do. Keeping these decisions separate preserves reproducibility without extending revoked permissions for tasks pinned to an older release.

Omitting monotonic policy revisions in an independent recovery domain lets control-plane restoration undo an emergency stop. Suppose an on-call engineer disables an outbound email tool via an emergency switch at 10:05, and a storage fault at 10:12 restores the configuration database to its 10:00 snapshot. Unless the monotonic revision counter and emergency-disable log reside in an independent recovery domain and replay after restoration, the 10:00 snapshot overwrites the 10:05 kill switch without review and reopens high-risk outbound actions.

Define disaster recovery objectives in the deployment plan. The recovery time objective (RTO) sets the maximum time from disruption to restoration of essential functions. The recovery point objective (RPO) sets the maximum acceptable data loss, expressed as a time interval. An internal reporting service might require recovery within 45 minutes and tolerate losing at most 15 minutes of draft edits. RTO governs restoration time; RPO informs backup frequency. A single “recovered” flag cannot demonstrate both. Independently verify committed external actions if their local records are lost.

Suppose a backup is saved at 10:00 and the database becomes corrupted at 10:12. Restoring the backup recovers tasks from before 10:00, but tasks accepted during the following 12 minutes may be lost. External emails and orders, however, are unaffected by restoring the database to its 10:00 state. Reconcile using intake logs, business idempotency records, and external status checks. Confirming that the database file opens is not enough to close recovery; otherwise, side effects from that interval may remain unaccounted for.

Back up the versions needed to interpret the data. An older state store may be unreadable with only a new schema parser. Restoring a knowledge index without its access filters may expose the wrong scope of data. Link the backup manifest to immutable references for schemas, prompts, tools, and required configuration. Use controlled references to a secret manager and keep raw keys out of the manifest. During recovery, retrieve credentials that are currently permitted. Restoring an old backup must never reactivate expired permissions.

Run a recovery drill in an isolated tenant. Create a report, start a task that remains in flight, and record an external submission. Restore a snapshot taken before the submission. Check whether the original task ID still supports verification, whether the submission was repeated, and whether tenant boundaries held. Record the actual recovery time, data gaps, and outcomes so the service owner can revise objectives and procedures. A successful backup job and a working end-to-end recovery path require separate acceptance checks.

## 30.2 Startup, Shutdown, and Runtime Configuration Identity

### 30.2.1 Startup Probes and Traffic Admission

A process may be running before its model adapter and configuration are ready. Even after initialization, its ability to accept traffic depends on queues, dependencies, and local capacity. Kubernetes distinguishes startup, liveness, and readiness probes, which control these states in different ways. [7](#ref-30-7)

Readiness criteria for an agent service can include a loaded release manifest, a verified schema version, reachable mandatory dependencies, and assurance that recovering tasks will not block new work. Loose criteria admit traffic to partially initialized instances. Overly strict criteria can take every instance out of service when just one optional dependency fails. Design readiness checks together with the policy for degraded operation.

Treating a temporary outage of an external model as a liveness failure can send every instance into a restart loop that cannot repair the remote dependency and discards local connections and caches. For example, in a 10-replica support service that places upstream model-endpoint latency inside its HTTP liveness probe, repeated timeouts during a 45-second provider brownout can trigger near-simultaneous container restarts once failure thresholds are reached, flushing local pools and causing a synchronized cold-start surge when the provider recovers. Liveness checks determine whether a process needs a restart, readiness checks determine whether it can accept tasks now, and business SLOs measure user outcomes separately.

At startup, resolve `release_id`, load all dependencies, and check the schemas and tool catalog before declaring the instance ready. If some configuration values load while others fall back to defaults, record the anomaly and apply the compatibility rules. Silent defaults can leave instances running different combinations of versions.

At startup, warm up essential connections with synthetic or read-only requests. Record the scope and cost of those calls. Readiness checks establish whether the connections and configuration are usable. Separate business regression tests assess task quality.

Keep expensive business tasks out of probes. Generating a full report every few seconds consumes model quota and adds load when downstream services slow down. Liveness probes check whether the process can continue working. Readiness probes check essential initialization and local admission conditions. Use separate regression tests and less frequent probes for complex contracts and business quality. Whether a dependency failure makes an instance unready depends on whether the service can still handle a restricted set of tasks. [7](#ref-30-7)

Before marking an instance ready, verify that prompt hashes match the manifest, schemas load, the tool catalog contains no unknown versions, and the state store accepts intake records. If an optional tool is unavailable, the instance can advertise limited capabilities and accept tasks that do not depend on that tool. The router reads this status. If readiness is a single Boolean, upstream services still need a capability check to avoid sending unsupported requests to the instance.

### 30.2.2 Shutdown and In-Flight Tasks

When an instance is terminated, it first stops accepting new tasks and tells the gateway or queue that it is no longer ready. It then handles in-flight work. Kubernetes Pods have a termination grace period before the process is killed; applications must perform their own cleanup during this period. [8](#ref-30-8)

Finish and verify short tasks within the grace period. For longer tasks, save checkpoints or release leases. Leave a verification record for any action with an unknown external outcome. Resume unfinished tasks from durable state after the grace period and continue tracking actions already submitted.

Compare the grace period with the time remaining on each task. With 30 seconds to shut down and five minutes of work left on a report, the worker cannot simply wait. Stop accepting tasks, checkpoint input references, proposed actions, and submissions, then transfer or release the lease. Flag unresolved external operations for the recovery worker. Recording only “task failed” would obscure whether any side effects occurred.

Operational shutdown budgets front-load persistence inside the grace window, which also includes any `preStop` hook duration that typically runs before the termination signal. Facing a 30-second grace period with five minutes of work remaining, this example allocates 5 to 10 seconds for checkpointing: upon termination, the worker stops starting new tool calls, flushes its latest verified checkpoint, marks unconfirmed outbound calls as `pending_external_reconciliation`, and releases its queue lease once persistence finishes. This provides a bounded draining window, though slow hooks or blocked storage can still exhaust the grace period before forced termination.

Shutdown can interrupt a checkpoint write. Persist the intent and submission ID before making a critical call so shutdown only needs to update the latest state. Even if time runs out, the recovery worker can distinguish unstarted tasks from those awaiting confirmation. Test interruptions after intake, before the call, after external success, and before local confirmation. Verify the recovered state at each point.

### 30.2.3 Release Identity and Resolved Dependencies

A long-running task can span a deployment. A task that reads the old prompt in the morning and loads the new tool catalog when it resumes that afternoon may run with an untested combination. Pin the release ID at intake and resolve all later dependencies from the same manifest. If an in-flight task must migrate, record the old and new versions and the results of compatibility checks.

A task can use a fixed model and prompt version while checking current authorization at execution time. Revoked security policies, invalid tool credentials, or changed data permissions should trigger a stop or reconfirmation. The release manifest preserves historical configuration; the authorization system determines the currently permitted scope of execution.

Include the tenant, knowledge snapshot, retrieval settings, and relevant permission scope in cache keys. After a knowledge rollback, invalidate or recheck cached answers. Switching an index alias leaves the cache untouched, so users may still see answers from the faulty version. The recovery experiment checks both new tasks and those already in flight during the incident.

The release manifest records the intended configuration. Workers must also record what they actually resolve at startup. A model alias may point to a new service version, a knowledge alias may have switched indexes, and the tool catalog may have been updated in place. Record the manifest ID, resolved versions, configuration hashes, and load times together to detect differences between instances running the same release.

Suppose R17 specifies C4, M2, P8, T3, and K11. Worker W1 loads all five, but W2 still has K12 cached. Both report R17 as their `release_id`, yet only W1 passes the dependency checks. Keep W2 out of rotation until it reloads and passes a fresh readiness check. Aggregating errors by release ID alone hides this discrepancy.

Pin the dependency manifest at intake and consult it when a long task resumes. Suppose Q7 retrieved evidence E12 from K12 before the platform reverted to K11. Recovery policy may keep Q7 on its original version and pause it for review, or invalidate E12 and retrieve fresh evidence from K11. In either case, record the checkpoint used to resume the task and which proposals were discarded.

Process permission revocations separately in real time. Retaining an older prompt for a task does not extend an earlier approval. Workers read current authorization before critical actions. Configuration versions support reproduction of the generation process. Authorization state governs what can happen now. Store these objects separately and check both during rollback.

Fixed dependencies still leave external facts that can change. Model services may expose only aliases, knowledge sources may update in real time, and permissions may be revoked at any moment. Record the resolved versions and read times where available, and specify which facts a task must keep current. Preserve acquired evidence at checkpoints when appropriate, and reauthorize before critical actions. Freezing every object can extend expired permissions; always reading the latest version can mix evidence in a long-running task. Define the contract for each object type.

Detect configuration drift by comparing runtime snapshots across instances. If W1 loads K11 and W2 loads K12 under R17, show the discrepancy in the management console. Withhold new retrieval tasks from W2 until known queries confirm that it uses K11. A restart alone may resolve the same incorrect alias to K12 again, trapping the worker in a restart loop.

Ordering tasks around release switch time $t_{\text{sw}}$ separates three time-based task groups from their actual resolved version combinations and live authorization state. The first group finished before $t_{\text{sw}}$ under pure R17, pure R18, or mixed rolling dependencies; any artifact citing faulty K12 requires retrospective impact review. The second group was admitted before $t_{\text{sw}}$ and remains in flight across the switch, including both R18 tasks such as Q7 holding K12-derived evidence E12 and longer-running R17 tasks; Q7 can retain its original binding while suspended for review, or rebind to K11 and invalidate K12-derived artifacts if resumed under R17.

The third group arrives after $t_{\text{sw}}$ and should run under R17 with K11, yet can still receive K12 answers if it hits an unpartitioned cache or a lagging worker like W2, creating a false recovery. Orthogonal to these three time-based groups is live authorization revocation: regardless of admission timing, any task whose active permissions or policies are revoked before $t_{\text{out}}$ keeps reproducible generation metadata while obeying current execution restrictions. Auditing each dimension separately keeps one group's recovery from masking another's failure.

## 30.3 Business Observability, Service Level Objectives, and Alerts

OpenTelemetry defines traces, metrics, and logs as telemetry signals that can be correlated [5](#ref-30-5). Agents also require model events, tool calls, approvals, state transitions, and verification results. All events share `trace_id`, `task_id`, `tenant_id`, and `release_id`. Sensitive fields are redacted in accordance with data policies.

Logs capture individual events and errors. A trace shows how one task moved across components over time. Metrics reveal aggregate trends and trigger alerts. Diagnosing a task often requires several signals. When error rates rise, use traces to locate the affected component. When answer quality declines, examine evaluation tasks and the sources of evidence. Table 30.2 links each alert condition to an owner and a criterion for recovery.

<a id="tab-30-2"></a>

**Table 30.2** Service level objectives and alert ownership

| Service objective | Metric and window | Alert criterion | Owner | Recovery criterion |
| --- | --- | --- | --- | --- |
| Core task success | Success rate for risk-sensitive tasks over a rolling 24 hours | Rapid error budget consumption | On-call product staff and model engineering | Recovery on the regression suite and production slices |
| Constraint compliance | Count of high-risk unauthorized actions | Any severe incident | On-call security staff | Blocking rules effective and impact assessment complete |
| Task latency | End-to-end P95 | Budget exceeded in consecutive windows | Runtime platform team | Queue and downstream latency recover |
| Cost | Cost per successful task | Sustained departure from baseline | Service owner | Effects of retries, routing, and pricing accounted for |
| Evidence completeness | Proportion of traceable tasks | Below audit threshold | Data and platform teams | Missing events restored or release restricted |

An SLO states a target for a time window and allows a limited error budget. Google SRE guidance emphasizes defining SLOs with user-perceived measures [1](#ref-30-1). Agent services should include successful tasks that comply with constraints in their objectives, while retaining interface availability as a component metric.

Every alert should lead to action. Specify an owner, the first check, the escalation path, and the recovery criteria. Frequent alerts that require no response cause alert fatigue. Move them to a dashboard or combine them into a more useful signal.

### 30.3.1 Defining Task Metrics and Calculating Service Level Objectives

Define when measurement starts and ends, which tasks enter the denominator, and how long it takes to establish an outcome. Distinguish user cancellations, correct denials of unauthorized actions, dependency failures, and incorrect outputs. Report task success and policy compliance separately, with a denominator for each.

Some outcomes take hours to verify. Display a provisional status on the live dashboard, then update it after verification and retain the revision time. Without updates, a tool’s initial success response can hide a later failure. Show the number of unverified tasks in aggregate reports.

The service level objective determines the error budget. A 99% success target allows 1,000 failures among 100,000 eligible tasks in the measurement window. After 800 failures, 200 remain in the budget. Apply that budget only to the same task definition and window. Avoid pooling budgets across workloads with different volumes or risk levels.

Count a task as successful if its output passes business checks, arrives on time, and satisfies authorization requirements. Count each accepted task once, including all retries and escalations to a more capable model. Track malformed requests rejected before acceptance in separate intake metrics.

Of 10,000 tasks accepted in one window, 9,850 have succeeded, 120 have failed, and 30 await verification. The corresponding shares are 98.5%, 1.2%, and 0.3%. A 99% success target allows 100 failures. The 120 confirmed failures alone exceed that budget. Continue tracking the unresolved tasks.

If 20 of the 30 outstanding tasks later succeed and 10 fail, the final counts are 9,870 successes and 130 failures. Verification updates the outcomes while the denominator stays at 10,000. Temporarily excluding unresolved tasks would yield 9,850/9,970, or about 98.80%. A changing denominator makes dashboard trends hard to interpret.

The final count says little about how quickly the budget was spent. Suppose 60 of those 130 failures were confirmed in the first four hours. At that point, 40 of the 100 allowed failures remained. To estimate the burn rate for those hours, the operator also needs the number of eligible tasks in that interval. With 1,000 such tasks, 60 failures would mean a 6% failure rate, six times the 1% allowance. A breakdown by release, product generation and tenant helps locate the change. Confirmed unauthorized operations have a separate stop condition.

Aggregate latency and cost using the same task relationship. Task Q7 calls the model three times internally, and all three calls are recorded, but the final count is one task. Retain costs incurred by failed tasks as well. Use traces to inspect individual retries, metrics to observe rates, and business verification events to determine final task status. Link all three through `task_id` and keep the aggregation rules consistent.

A latency target needs explicit start and end points. If users must be able to read the report within two minutes of submission, include intake, queueing, generation, tool calls, approval waits, and storage in the measurement. If business rules pause the clock during human approval, define that explicitly and report the wait separately. Measuring only model calls ignores the queue while users are still waiting. Set different targets for different task types; combining short queries and hour-long reports into one P95 metric is difficult to interpret.

If the objective allows a 1% failure rate and the observed rate is 5%, the service is consuming its error budget at five times the allowed rate. If the task mix and failure rate hold steady, the budget will run out early. Use a short window to detect sudden regressions and a longer one to assess persistence. Together they help limit false alarms from small samples without hiding recent failures.

For a fixed 30-day period with uniform traffic, a fresh error budget of 1% would last $720/5=144$ hours at a sustained failure rate of 5%, or $720/10=72$ hours at 10%. These times change with the remaining budget and the traffic profile. Aggregate rates also obscure who is affected. Suppose 5% of queries concern older products and 20% of those queries fail under K12. If the other 95% fail at 0.2%, the overall failure rate is $0.05 \times 20\% + 0.95 \times 0.2\% = 1.19\%$. Overall success of 98.81% is close to the 99% objective, yet one in five queries about older products fails.

The multiwindow example in The Site Reliability Workbook pairs a one-hour window with a five-minute window at 14.4 times the allowed rate, and a six-hour window with a 30-minute window at six times the allowed rate [11](#ref-30-11). Both windows in a pair must exceed their threshold. Either pair can trigger a page. With uniform traffic over 30 days, the longer windows correspond to $14.4/720=2\%$ and $6 \times 6/720=5\%$ of the budget. The shorter windows check whether errors persist. When outcomes arrive late or volume is low, an operator must also examine unresolved counts and the number of observations behind each rate.

Track service outcomes and security incidents separately. Correctly refusing an unauthorized request can count as compliant handling even when it produces no business deliverable. An unapproved disclosure must trigger its own incident even if the report was generated successfully. Define metrics around actual task goals and document the numerator, denominator, and treatment of each status. A single score may be convenient to display. Retain the underlying categories so that on-call staff can identify which capability to disable.

### 30.3.2 Alert Runbooks and Event Correlation

Start a quality investigation by comparing affected task groups across releases. Then check evidence sources and changes to the verifier. For latency alerts, inspect queueing and dependency times before looking at retries. For cost alerts, check actual usage, routing escalations, and pricing snapshots. All three alerts can fire together, yet each calls for a different first check.

In the R18 knowledge regression, cross-signal correlation shortens root-cause localization effectively. While HTTP availability metrics remain flat, business-verification failure metrics climb on the legacy-product slice. On-call staff sample affected `task_id` records from that slice, pivot via `trace_id` into retrieval spans resolving `knowledge_snapshot=K12` under `release_id=R18`, and run a paired K11-versus-K12 retrieval comparison on the same task to confirm the index mismatch without opening unredacted user content.

Include the affected scope, start time, release ID, and links to the relevant dashboards and runbook in each alert. Keep full user inputs and sensitive attachments out of notifications. Give on-call staff correlation IDs for access to permission-controlled traces. Specify how to restrict high-risk actions when telemetry fails. Suspend batch submissions if their outcomes cannot be observed.

A single user task can involve multiple model calls, tool actions, and approvals. The field `task_id` identifies the business task, `trace_id` links the events in one end-to-end run, `call_id` identifies an individual call, and `release_id` records the version used. When resuming or retrying a task, keep the link to the original task and assign a new execution ID to preserve the history of earlier attempts.

Record at least the event time, component, type, status, and required identifiers. Exclude message bodies, keys, and complete attachments from routine telemetry. Give investigators controlled references to the necessary evidence and show only aggregates on standard dashboards.

OpenTelemetry defines how to represent and collect traces, metrics, and logs. The application must define what its business events mean. A span can end while the task continues. A tool can report success before independent verification. Separate events reveal when a component succeeded but the user’s task failed.

Task traces must bridge asynchronous boundaries. The intake service creates Q7 and a worker handles it later. The task may cross process and queue boundaries and be redelivered. Events retain a common task link. Each new attempt receives its own ID, and tool calls link to that attempt. This captures the user’s full wait while keeping two actual calls distinct rather than merging them into a fictitious single request.

Quality evidence often arrives after transport events. The model span can end before output validation, and an order may still be processing when the submission span ends. A user can receive a page a day before business verification finishes. Record each stage and update the dashboard from task-level verification events. No single successful span establishes task success.

Test alerts in a drill. Point a synthetic task at a stale K12 cache entry. Confirm that the quality check emits an event, the alert reaches the responsible person, and the runbook helps them locate `task_id` and `release_id`. The mere presence of a monitoring rule tells you little about whether event fields, labels, and notification routes work together. After the drill, verify that the reporting pipeline identifies synthetic events as required so that test traffic cannot distort business metrics.

### 30.3.3 Sampling, Unknown Outcomes, and Metric Labels

High-volume services may sample detailed traces while counting every request in aggregate metrics. Sampling can discard crucial evidence of rare incidents. Specify what to retain for high-risk actions, denials, and unusual states. Limit which sensitive fields are collected and how long they remain available.

Voluntary feedback often concentrates on a few task types. Missing feedback and insufficient evidence are different observations. A task can count as a verified success or failure without a user rating if business acceptance, authorization, and timing records establish the outcome. Only insufficient evidence warrants an unknown outcome, which remains in the original denominator. Provisional results need follow-up, and inapplicable tasks are reported separately.

Using individual user IDs, task IDs, and file hashes as metric labels creates a large number of time series and may expose identifiers. Aggregate by service, version, task type, and a bounded set of error codes. Keep detailed links in restricted logs or traces and use task IDs to look up individual cases.

Telemetry loss caused by excessive label cardinality is most dangerous during incident spikes. Traffic surges multiply distinct `task_id` values while retry storms multiply per-call and event identifiers; a metrics collector that runs out of memory or drops new time series creates gaps or artificially low failure curves right when degradation peaks. Confining metrics to low-cardinality version and slice dimensions while storing `task_id` links and evidence digests in controlled traces keeps telemetry reliable under load.

Control version granularity too. Use release IDs for short-term comparisons and stable version families or release dates for long-term reports. Preserve the evidence needed for incident reviews and audits before deleting old time series.

List the events that must survive sampling. Retain structured evidence of approval, submission, and verification for high-impact actions, along with serious denials and unexpected state transitions. Sample routine successful calls more lightly. Aggregate counts should cover every task. Even without a complete trace, investigators need the basic status and links to related events. A missing trace does not imply that nothing happened.

Measure audit completeness as the fraction of accepted tasks with a release ID, proposal validation, required approvals, and final status. If linked events keep disappearing while model calls succeed, restrict high-risk actions and repair telemetry. Specify in the service contract which gaps merely hinder troubleshooting and which must halt an action. Decide this before an incident.

As unknown outcomes are resolved, keep both timestamps. The task timestamp determines the intake cohort. The verification timestamp marks when the outcome became known. If a task from last week is confirmed today to have failed, update last week’s cohort and log the verification today. Grouping failures by verification date alone can make an old problem look like a regression in today’s release.

Concrete counts clarify why dual timestamps prevent misattribution. Suppose 40 tasks admitted on Monday fail delayed human review on Thursday alongside 5 genuine Thursday failures. Aggregating by verification date plots 45 failures on Thursday, tempting on-call staff to blame and roll back a benign Thursday release; anchoring outcomes to intake cohorts keeps those 40 failures attached to Monday's `release_id` and directs triage accurately.

Record how each quality sample was selected. Complaints overrepresent failures, random samples better reflect the population, and safety reviews may target high-risk actions. Keep their success rates separate. Show total tasks, verified samples, and unresolved tasks, and explain how any population estimate was derived. Changes to feedback channels can shift observed rates even when model capability stays constant.

Use the same task cohorts for cost targets and business outcomes. Include model and tool charges for failed tasks. For unresolved tasks, record known costs now and append settlement adjustments later. When few tasks finish in a month, the cost per success may rise because tasks span months or because more tasks failed. Recalculate by intake cohort before drawing conclusions. A clear definition of the denominator saves operators from reconstructing it after every alert.

## 30.4 Coordinated Versioning, Canary Rollouts, and Release Gates

Sculley et al. show how data dependencies, configuration choices, and hidden consumers can drive up the long-term cost of maintaining machine learning systems. [9](#ref-30-9) Record these dependencies in the release manifest, including the knowledge snapshots, prompts, and schemas used in evaluation. The deployment image alone cannot identify the full service configuration.

The synthetic manifest below pins the data schema in `data_schema`. The `approval_ref` field points to the change record, `approved_by` identifies the authenticated approver, and `approved_at` records the approval time. The change record must link that principal to the release content covered by the approval.

```yaml
release_id: support-agent-2026-12-02.3
code_image: support-service@4.0.1
model: support-model@2.1
prompt_bundle: support-answer@4.2
tool_registry: support-tools@7
knowledge_snapshot: products@2026-12-02T08:00Z
policy_bundle: support-policy@5
data_schema: support-record@3
evaluation_set: support-regression@9
approval_ref: change-1842
approved_by: principal/release-approver-07
approved_at: "2026-12-02T09:15:00Z"
rollback_to: support-agent-2026-11-28.6
production_release: false
```

Shadow evaluation feeds copied traffic to a candidate version without allowing external actions. It tests output and resource use. A canary rollout initially routes a small share of low-risk tasks to the candidate, then expands gradually. Apply the same criteria and task slices to the candidate and baseline. Monitor quality, risk, latency, cost, and escalation to human reviewers.

Roll back to a complete release manifest. Restoring a knowledge index requires handling caches. Restoring a tool catalog requires checking in-flight calls. Rolling back a schema requires confirming storage compatibility. Data migrations that cannot safely be reversed require a forward fix and verified backups.

A Kubernetes Deployment supports rolling updates and rollbacks of workload images. It cannot tell whether a prompt matches a knowledge snapshot. The application release controller must still verify all five component versions. [3](#ref-30-3)

Fig. 30.2 shows the five versions tracked in the rollback simulation. They form a subset of the manifest above. An operational release must also check the data schema and policy versions and confirm that approval covers the change.

![A release links code, model, prompt, tools, and knowledge. Simulated rollback alone gives 0 of 60 correct answers. Clearing stale cache entries and rebinding the in-flight task gives 60 of 60.](../../images/part7/fig_30_02_linked_release-EN.svg)

<a id="fig-30-2"></a>

**Fig. 30.2** Coordinated release and rollback of five configuration components

### 30.4.1 Error Budgets and Canary Progression

A 99% success objective allows a 1% failure rate. If failures reach 2% during an observation window, the error budget burn rate is twice the allowed rate. With stable task volume and measurement rules, the budget will run out faster. This example illustrates the ratio. Each service needs its own alert thresholds.

An error budget policy defines which changes may proceed while a service is outside its objective. The example in Appendix B of The Site Reliability Workbook suspends changes and releases when the budget for the preceding four weeks is exceeded. It makes exceptions for the highest-priority issues (P0) and security fixes until the service meets its objective again [2](#ref-30-2). The four-week window belongs to that example. A project must state its own measurement period, who approves exceptions and how it verifies recovery.

An error budget never authorizes serious access violations. If a hard stop condition is met, restrict the affected capability immediately. Track business quality, latency, and serious security incidents separately.

A shadow version receives copies of tasks for comparison and review. Prohibit real external writes. Record proposed tool calls or simulate them in isolation. The same data policies apply to copied traffic, even when users never see the shadow output. Keep access within the authorized scope.

Two recurring failure modes in shadow and canary evaluation involve write isolation and traffic coverage. In the first, a shadow environment blocks the primary submission endpoint while an auxiliary notification helper remains wired to a live webhook, sending duplicate emails to real customers before canary admission is approved.

In the second, a canary routes 1,000 queries from two large tenants whose catalogs contain only current product models, posting 100% canary accuracy while masking a 20% failure rate on legacy SKUs until full rollout. Shadow runs therefore require end-to-end write interception, and canary progression requires explicit coverage across product and risk slices.

A canary release affects real users, so define the scope of risk, stopping conditions, and rollback path. Selecting by traffic share alone may admit high-impact tasks too early. First restrict task types, data classification, and reversibility of actions. Document the evidence for each expansion.

A candidate may appear to perform better simply because it receives easier tasks. Compare paired cases under identical conditions where possible. Document differences between live traffic samples and report a percentage improvement only when the evidence supports it.

Before a canary rollout, fix the candidate version, task slices, observation window, and stopping rules. For a knowledge update, include older, new, and discontinued product models, and cases with missing documentation. Evaluate the candidate and baseline on the same verifiable questions. Check the evidence version before the answer to distinguish retrieval errors from generation errors.

During shadow evaluation, the candidate receives copies of tasks and records only proposed external actions. During the canary phase, eligible live tasks actually reach the candidate. If users are assigned randomly, pin the version at task start to avoid switching versions between steps in one session. Before increasing the share, check whether critical slices have sufficient observations. Supplement sparse traffic with targeted regression cases.

Tie each stopping rule to an observable event and a specific action. Pause the affected traffic segment if an answer about an older product cites a newer model’s terms from K12. Disable the relevant action immediately after an unauthorized transfer. If costs rise, investigate changes in calls and cache usage first. These rules spare on-call staff from having to interpret “significant quality decline” during an incident.

For each rollout stage, record the actual traffic scope, active manifest, verification results, affected objects that failed checks, and decision maker. During rollback, use this record to identify affected tasks, invalidate the relevant caches, and handle work in flight. The same evidence supports both release decisions and recovery.

Assign a stable unit such as a task or session to each release. Randomizing every request might send the first step to R17 and the next to R18, making it hard to attribute quality changes. Pin the version at intake and link later events to the same manifest. Migrate only at explicit checkpoints. When assigning users or tenants, check the mix of tasks too. One large customer could skew the comparison.

Check sample counts for each critical group. Ten thousand ordinary queries tell us little about discontinued products if none concerned one. Run targeted regression tests for discontinued models, missing documentation, and older contracts. Then check how each group fares in the live canary. Track query and error counts for each group before expanding the rollout. Retain manual confirmation for rare, high-impact paths until there is enough evidence to release them.

Fix the comparison conditions for shadow evaluation. If the candidate and baseline use different knowledge snapshots, retrieval could explain differences in answers. Holding evidence fixed while varying the prompt isolates the prompt’s contribution more closely. Use the canary rollout to assess the whole service. Run separate regression tests for retrieval, generation with fixed evidence, and complete tasks to locate failures. Use both sets of results to decide whether to proceed.

### 30.4.2 Change Approval and Data Compatibility

The approver reviews the purpose, evidence, and risks of the change. The operator deploys the approved manifest. If any version differs, halt deployment and reopen the review. A similar version cannot substitute for the approved one. Record immutable identifiers for approved objects to prevent silent substitutions.

In a small team, one person may prepare and deploy a release. Define how the work will be reviewed and add independent review or a post-release audit for high-impact changes. Assign duties according to risk and team capacity. Job titles alone leave important questions open. Record who may halt the rollout, who handles the impact on data, and who informs users.

A code rollback works only if the older program can still read the stored data correctly. Removing a field or changing units may cause it to misinterpret records even if it starts normally. Document read and write compatibility between versions before release. Add support for reading both representations, migrate the data, then retire the old representation on schedule.

Irreversible migrations require a forward repair plan and verified backups. The rollback runbook identifies components that can be restored directly, compatibility layers that must remain in place, and data requiring manual verification. Before restoring an old database snapshot, identify legitimate transactions added since migration and arrange to reapply them.

Suppose existing records contain only `product_id` and the new schema requires both `product_id` and `product_version`. Deploy readers that accept both formats, then include the version in new writes. Backfill historical versions from trusted sources before enforcing the new requirement. Flag unresolved records for verification. Substituting the current version could change the historical meaning of a record and compromise rollback.

Before rolling back, check for legitimate work created since the release. In a release that introduces schema changes, reports written under the newer version may use fields that the older program cannot read, whereas restoring an old database snapshot would erase those reports. Plan separately for the application, stored data, and new writes. Preserve read compatibility or deploy a forward fix where necessary. Recovery is complete when user-visible results agree with system state, even if some components must remain on newer versions.

Keep the approved release immutable. The change request specifies the manifest and evaluation results, and the operator may deploy only that combination. If the knowledge snapshot is missing or a tool schema is incompatible, halt deployment and reopen the review. Substituting the latest available version would put the deployment outside the scope of approval. Record the dependencies actually resolved and compare them with the approved manifest item by item. Any mismatch fails the release gate.

Check for changes in tool permissions at the release gate. A catalog update that permits reads from arbitrary paths or adds an outbound transfer parameter expands the service’s capabilities even if the code is unchanged. Adding internal documents to a knowledge base also changes the scope of accessible data. List both kinds of change in the release request and have the relevant owners reassess permitted tasks. An approval process limited to container images will miss changes introduced through natural language configuration, indexes, and tool catalogs.

Verify dependency integrity against the manifest. Record source versions and asset digests at build time. Evaluate that combination and deploy it unchanged after approval. If fetched prompts or knowledge assets fail the digest check, halt deployment even when the filenames match. For dynamic remote assets, log the resolved values and constrain their permitted range where necessary. A name locates an asset. Comparing contents establishes whether the evaluated and deployed assets match.

Substituting a mutable alias for a pinned snapshot ID and content digest leaves an unreviewed change gap between approval and deployment. As a hypothetical variation on the pinned `change-1842` manifest above, suppose the manifest had listed the mutable alias `products@latest` at 09:15Z rather than the pinned snapshot `products@2026-12-02T08:00Z` and its content digest. If an upstream indexing job ran at 09:40Z, the 10:00Z deployment would ship unreviewed data under a valid approval ticket without passing regression gates.

Protect approved releases against later edits. Freeze the manifest and evaluation references at approval so that an operator cannot replace a knowledge snapshot without review. If a change is necessary, create a new version and rerun the relevant checks. Emergency fixes may follow a predefined expedited process. Record the actual changes, decision maker, rationale, and follow-up verification even then. Without that history, the next rollback may lack a trustworthy target.

A forward fix and a rollback face the same business acceptance checks. The response team verifies the effective dependencies, invalidates stale caches, checks evidence attached to in-flight tasks and reconciles external effects. The runbook should identify which components can safely revert and which require a compatible replacement.

In the R18 exercise only the knowledge snapshot changes. A separate release that changes the storage schema presents a different problem. Adding a nullable column that older readers can ignore may leave a direct rollback available. Dropping a column or changing monetary units can make the previous program fail or misread stored values. A compatible forward release can restore access, but reading both schemas cannot recover data from a dropped column. That requires a historical snapshot or a reliable source for backfill.

## 30.5 A Knowledge Regression and Its Rollback Experiment

### 30.5.1 Knowledge Version Mismatch and Full Rollback

R17 uses code C4, model M2, prompt P8, tool T3, and knowledge snapshot K11. R18 changes only the knowledge snapshot to K12. Its index maps older products to newer models. Given three questions and the correct product information, readers can check the cited evidence directly without calling a live model.

The first query asks about the warranty period for an older model, but the candidate answer cites the new model’s terms. The second asks about a feature of the new model and cites the correct source. The third asks about spare parts for a discontinued model. The answer describes unavailable parts as orderable. Grouping by product version exposes the two distinct knowledge mismatches.

Rolling back only the code image leaves the knowledge alias pointing to K12 and R18 answers in the cache. The R17 image does not contain the K11 index. A ready status for the old workload tells us nothing about which evidence supports the answers.

For a full rollback, set `release_id` to R17. Verify that the knowledge snapshot resolves to K11, the prompt to P8, and the tool to T3. Invalidate retrieval results and cached answers bound to K12. For in-flight tasks that already read K12, retrieve fresh evidence from K11 or pause for review. Reusing the old evidence would mix two versions in a single generation.

Compare each loaded version with the target manifest. Use known queries to verify the provenance of the evidence. Test new requests and long-running tasks resuming after rollback. Verify that revoked approvals and expired credentials remain invalid. The audit record should identify who took each action, when, why, and on what evidence.

Keep restrictions in place if a check fails. If cached answers still contain the error after the knowledge rollback, the quality incident remains open. If core tasks recover while a few outcomes remain uncertain, assign those cases to an owner. List outstanding issues in the recovery record.

Retain the manifest, dependencies, order of operations, and verification criteria for the rollback exercise. For each step, specify the input evidence, expected state, and possible failures so later runs can use the same checks.

Kubernetes manages workload updates and rollbacks. The application manifest also covers knowledge, prompts, and tools. Use the same manifest to guide recovery and verify the outcome on actual tasks. [3](#ref-30-3)

This chapter establishes the governance contracts and acceptance invariants linking release timing, active index and policy versions, and in-flight task state; Chapter 39 builds on these contracts with concrete rollback runbooks, automated release gates, and end-to-end verification drills.

Prevent further incorrect answers while versions coexist. Pause generation for affected task groups or restrict their answers, then preserve the R18 evidence. Switch to the full R17 manifest and confirm that every instance loads the target dependencies. Address caches and in-flight tasks before testing a fixed set of questions. Save the actual state after each step. Keep any instance still resolving K12 out of rotation for these tasks.

The cache key determines the scope of invalidation. If keys include the knowledge version, switch to the target namespace and gradually reclaim the affected partitions. If keys omit the version and no other record identifies entries derived from K12, broaden the cleanup and run additional checks. Invalidate affected answers, retrieval results, and derived summaries. Preserve data for tenants and snapshots known to be unaffected. Version identifiers therefore affect recovery costs.

Encoding tenant ID, knowledge snapshot, prompt bundle, and policy version directly into the cache key turns a disruptive global flush into an instant namespace switch. Upon rolling back to R17, new requests immediately target the K11 partition and bypass K12 entries while healthy tenants retain their hit rates. Background jobs can then evict the isolated K12 partition under retention policy without destabilizing origin traffic.

### 30.5.2 Caches, In-Flight Tasks, and CPU Experiments

The local simulation represents R17 and R18 by five version fields for code, model, prompt, tools, and knowledge. Only the knowledge version differs, K11 versus K12. The initial cache holds wrong K12 results for 60 queries. One additional task in flight is bound to K12. Table 30.3 compares version state, correct answer counts, and the knowledge binding of that task under four configurations.

<a id="tab-30-3"></a>

**Table 30.3** CPU results for four rollback configurations

| Configuration | Quality alert | Five versions match | Correct answers | In-flight task rebound to K11 | Simulation criterion met |
| --- | --- | --- | ---: | --- | --- |
| Quality alerts disabled | No | No | 0/60 | No | No |
| Code rollback only | Yes | No | 0/60 | No | No |
| Full version rollback | Yes | Yes | 0/60 | No | No |
| Versions, caches, and in-flight tasks addressed | Yes | Yes | 60/60 | Yes | Yes |

The cache keys in Table 30.3 consist solely of query IDs (`Q0` through `Q59`), with no knowledge version. A hit returns the stored result. On a miss, the simulator supplies a preset answer for the active knowledge version. The last column requires both 60 correct answers and an in-flight task whose knowledge field is K11.

The third configuration restored all five versions but reused the same keys, so all 60 queries still returned incorrect K12 answers (0/60). With the versioned keys described in Section 30.2, new requests after rollback would look in the K11 partition. If only K12 entries existed, those lookups would miss. The third row cannot predict the result under that design.

The fourth configuration cleared the cache. All 60 lookups missed and the simulator supplied the preset correct K11 values. The records retain the version combinations, cache entry count, alert, aggregate correct count, and result of the in-flight binding check. They contain no per-query retrieved documents or model answers.

The script calls the in-flight task `old-inflight`. The following discussion retains the architecture example's name Q7 for this task. It is distinct from the query with cache key `Q7`. The extra task does not enter the denominator of 60 or receive a separate answer score.

The third configuration leaves the in-flight binding at K12. The fourth sets it to K11. The script computes `inflight_restored` solely by comparing this field with K11. The fourth configuration passed the version rebinding check. It did not test invalidation of earlier evidence, fresh retrieval, or resumption of execution.

In production, cache partitions or versioned keys can separate R17 and R18 artifacts. After a switch, new tasks read only the target version’s partition. Clean up older partitions according to the retention policy. Cache keys must still include the tenant, task semantics, and necessary state versions. Returning another tenant’s answer from the correct version is also a recovery failure.

Finish acceptance by checking external business effects. Restoring a knowledge version cannot retract notifications or cancel submitted orders. Inventory these effects separately and correct or compensate for them as needed. Obtain separate sign-offs for configuration restoration, answer recovery, and external remediation. At handoff, list the outstanding objects and their owners.

In a production system, rebinding Q7 to K11 also requires invalidating results derived from K12. Previously generated paragraphs, citations, and candidate answers may all depend on stale evidence. Return to the retrieval checkpoint, obtain fresh evidence, regenerate the answer, and verify it. Retain identity checks only if they remain valid and are independent of the knowledge version.

Further acceptance tests should compare the expected version, cache partition, evidence identifier, and answer content for each query. Even the right version can carry incorrect product data. To isolate the effects of cache clearing and rebinding, each intervention should also be tested alone after version restoration, with separate observations for new queries and work in flight.

In the first two rows of Table 30.3, Row 1 leaves degradation undetected without quality alerts, while Row 2 serves as a no-effective-change control because R17 and R18 share code image C4 and redeploying unchanged C4 leaves K12 active. Extending Row 4 from the simulation to production requires pairing its steps with the derived-evidence invalidation and checkpoint replay described above.

An acceptance report should distinguish the checks performed by the script from the business conditions still awaiting confirmation. If new queries use the target version but older tasks still cite invalid evidence, those tasks should remain isolated until the new checks establish that they can proceed.

### 30.5.3 Acceptance, Handoff, and Outstanding Tasks

Verify dependencies before checking data and tasks. The release operator records the actual image, model, prompt, tool, knowledge, and policy versions and compares each with the target manifest. For irreversible migrations, provide compatible reads or a forward fix and preserve evidence from backup restoration.

The handoff record should list tasks with unknown outcomes, temporary rate limits, pending manual approvals, outstanding compensating actions, and the next check time. The incoming shift needs to know which safeguards remain active and which were enabled specifically for the incident. Define criteria for lifting restrictions so that the service can return to full functionality after recovery.

Rolling back the knowledge base cannot recall an email that gave the wrong warranty period. If an incorrect stock estimate led to an order, check the order and determine what action it requires. Record the incorrect output, who received it, the affected business records, and the person responsible for follow-up. Follow the runbook to correct the error or compensate those affected. Checking new queries and reviewing past effects can proceed in parallel. Record a separate completion time and sign-off for each.

Tell users what the evidence supports. For example, new queries may be working while earlier answers remain under review. Explain how users can check affected queries. Claim that all past answers have been corrected only when each case has been verified. Specify the audience and release time of the message and give support staff the same facts across channels.

Watch for a surge in requests to the K11 index and the model after cache invalidation. Simultaneous misses can cause queues to build up again. Invalidate entries in batches, warm the cache with frequent public queries, or limit concurrent requests to the origin. Keep data and version restrictions in force. If capacity is tight, explain the limits of the service, queue requests, or serve verified answers cached under the target version. Never return known incorrect K12 answers to relieve load.

The 60/60 result in Table 30.3 closes one question. The simulator returned the expected values for the 60 new lookups. It did not establish whether the in-flight task Q7 rebuilt its evidence or whether a previously delivered warranty email was corrected. An incident record should track those outcomes separately. A successful lookup after rollback cannot amend a message already in the recipient’s mailbox.

A snapshot name cannot establish content integrity. If the index behind K11 was overwritten, the manifest can look correct while answers remain wrong. Keep immutable snapshot IDs or content digests. Use known product questions to compare retrieved passages with source documents. Version checks establish which asset was selected, content checks establish what it contains, and business checks assess the final answer.

## 30.6 Auditing, Accountability, Handoff, and Retirement

Distinguish the change approver, release operator, service owner, security lead, data owner, independent auditor, and incident commander. One person may hold several roles in a small team, but approval and audit decisions still need review. [4](#ref-30-4)

Record who approved each release and when, the evaluations used, the data accessed, high-risk actions taken, retention periods, and deletion procedures. Determine retention by business need, contract, and applicable law. Blanket instructions to “keep everything forever” or “comply globally” leave those decisions unresolved.

The EU AI Act, Regulation (EU) 2024/1689, assigns obligations by role and risk category. Identify the system’s intended use, deployment regions, and the organization’s role as provider or deployer. Assign responsibilities under the applicable provisions and timelines. [6](#ref-30-6)

Retirement includes stopping new traffic, revoking credentials, processing in-flight tasks, exporting necessary records, deleting data under the applicable policies, disabling alerts and dependencies, and notifying users. Remove retired model endpoints from the routing registry so failover cannot select them.

### 30.6.1 Data Lifecycle and Retirement Checks

Model inputs, tool results, approvals, and audit logs may have different retention periods. For each, document storage location, access rights, deletion schedule, and legal or contractual basis. Indefinite retention increases exposure. Immediate deletion of every record can leave investigators without evidence.

Deletion extends to caches, indexes, derived summaries, and backups under their respective retention schedules. Record the scope of a deletion request and any exceptions. Removing a message from the interface is only one step. Separate audit summaries that may be kept from originals that must be deleted.

Check fallback routes, scheduled jobs, legacy workflows, and recovery scripts after removing an endpoint from the primary route. A remaining reference can still send traffic to the retired service during failover. Compare the dependency inventory with the release manifest.

Revoke credentials, drain queues, handle unknown tasks, and retain necessary evidence in a safe sequence. Revoking all query access first may prevent verification of unknown side effects; deleting logs first may leave audits without evidence. The retirement runbook should state the prerequisites and acceptance criteria for each step. The service owner ultimately confirms that no reachable path remains.

Trace deletion requests along the data path. Even after the original attachment disappears, indexes, answer caches, summaries, and task logs may retain fragments. Link the source object to its derivatives and delete or invalidate each under the relevant storage policy. Retain only permitted processing records. Apply the backup schedule and reapply effective deletions on restore so old snapshots cannot return withdrawn data to service.

Backup restoration can also reintroduce deleted records into active indexes. Suppose a customer requests deletion of a sensitive attachment on Monday and the system purges the file and its index entries, then a storage incident on Wednesday requires restoring Sunday night's object storage and index snapshots (or rebuilding the index from restored source data). If recovery reopens traffic without replaying a durable deletion tombstone log, the withdrawn attachment re-enters the K11 index and surfaces in future answers, violating deletion commitments.

Stop accepting new work before reviewing outstanding obligations. Complete, cancel, or transfer unfinished tasks. Preserve limited lookup access for unresolved outcomes until verification finishes. A typical sequence disables new submissions, retains essential read access, then revokes all credentials. Follow the tool protocol and runbook for the exact order. Account for each task even after the service closes.

Reversing the credential-revocation order blinds final reconciliation. If a platform revokes all external API keys at once before draining the `pending_external_reconciliation` queue, operators cannot query whether pre-shutdown tickets or orders landed, forcing manual cross-system audits. Read-only lookup credentials should therefore be revoked only after permitted in-flight writes drain and unknown outcomes are reconciled.

Verify retirement against a reverse dependency inventory. Primary and backup routes, scheduled jobs, offline evaluations, legacy workflows, and incident recovery scripts must all exclude the retired endpoint. Use synthetic requests to verify that it is unreachable, then check monitoring, billing, and network egress for residual calls. Preserve historical registration details to explain prior records while excluding the endpoint from current selection. Removing a button cannot disable these background paths.

### 30.6.2 Service Scope and Launch Criteria

Model Cards recommend documenting intended use, evaluation conditions, and relevant performance so users can judge whether a model fits a scenario. [10](#ref-30-10) Application launch materials should also describe the actual users, data, tools, and permitted actions, and enforce those boundaries in configuration. Model documentation informs model selection; the service review checks the full application call chain.

Identify the users, tasks, data sources, and permitted external actions. Include the release manifest, deployment boundaries, service level objectives, runbooks, and owners. A general assurance that the platform is safe gives reviewers none of the conditions under which this service may run.

Link each requirement to evidence. For rollback, provide the target manifest, compatibility notes, and verification steps. Demonstrate traceability with event fields and linked examples, isolation with query and cache scopes, and approval with bindings to specific actions. Flag missing evidence and narrow the launch scope or defer release until the gap is resolved.

One service may read public data while prohibiting writes and outbound transfers. Another may generate drafts but require manual confirmation before submission. Implement these restrictions in configuration and explain them to users as well as reviewers.

Treat expansion as a change request. Adding sensitive data, tools, tenants, or regions requires a fresh review of the affected evidence. Reuse earlier findings where their assumptions still hold and reassess the rest.

Translate launch conditions into enforceable settings. If public research is allowed but sending is prohibited, remove messaging tools from the catalog, keep the gateway denial in force, and omit sending options from the interface. Verify the configuration with a public research task that should succeed and an outbound proposal that should produce a denial event.

Begin a service expansion by reviewing what changes. Suppose the original service reads only public web pages and the new version adds internal summaries. New data flows now connect business storage to the model, the model to artifacts, and artifacts to logs. Existing public-page tests remain useful, but filtering internal records by principal, data classification, and output disclosure require fresh evidence. If outbound transfers are added, include approvals and destinations as well. Focus the review on these changes and limit earlier approvals to their original scope.

Differential launch gates translate those added risks into concrete release checks. Expanding a read-only public-docs assistant into internal retrieval and email drafting reuses existing public-parser regressions, yet requires three incremental gates: cross-tenant retrieval isolation tests, separation between draft creation and outbound send permissions, and binding verification for human approval receipts. Without all three, the expanded scope cannot ship under routine change procedures.

Connect review decisions to daily operations. The service owner implements the approved scope. On-call staff may suspend operations under the runbook, the data owner handles retention and deletion, and an independent reviewer verifies the evidence. If R18 degrades answer quality, responders can suspend affected traffic without seeking permission again. Use predefined thresholds to approve recovery and reopening. Clear authority reduces delays during an incident.

### 30.6.3 Decision Rights, Handoffs, and Ongoing Monitoring

The service owner answers for service objectives and residual risk. Release operators deploy approved changes. The security lead handles permissions and incidents. The data owner manages retention and deletion. On-call staff follow the runbook, and independent reviewers check the evidence. Specify who can stop work and how to escalate concerns for each responsibility.

Name deputies in advance. Searching for someone authorized to approve a rollback during an outage prolongs its impact. Define the scope and duration of delegated authority and record who actually made each decision. Even a small team needs a clear record of decision rights.

The handoff should include the current release manifest, known limitations, alerts and their runbooks, unfinished tasks, the data lifecycle, and plans for retiring dependencies. Test whether a maintainer can use it to explain a task, locate a change, disable a tool, and restore a version.

In the R17/R18 exercise, follow the rollback from the manifest through the knowledge index and cache to in-flight tasks. Checking each point reveals where a task can retain stale evidence after the release has been restored.

Table 30.4 distinguishes who approves, who executes, and what acceptance evidence is required. One person may hold several roles in a small team. Record the individual involved in each decision and the basis for it.

<a id="tab-30-4"></a>

**Table 30.4** Release and governance responsibilities

| Activity | Approval and accountability | Execution | Acceptance evidence |
| --- | --- | --- | --- |
| Enable a new tool or expand data scope | Service owner and, when required, security lead | Configuration maintainer | Permission tests and permitted scope |
| Release knowledge and prompt updates | Change approver | Release operator | Fixed regression suite, canary results, and manifest resolution |
| Roll back after a quality incident | Incident commander authorized by the runbook | On-call staff and release operator | Versions, caches, in-flight tasks, and answers |
| Data access, retention, and deletion | Data owner | Storage and platform maintainers | Access audit and records of derived data removal |
| Retire the service | Service owner | Platform and data maintainers | New traffic stopped, credentials revoked, tasks reconciled |

Center the shift handoff on unfinished work. If the configuration has been restored but two external outcomes remain unknown, list each object ID, the latest evidence, the next lookup time, and the owner. The incoming shift needs an action it can take. “Mostly recovered” gives it none.

Once all instances are ready, monitor quality, cost, approval volume, and error budgets throughout the agreed window. For low-traffic capabilities, run targeted regression tests on critical paths before expanding traffic.

At the end of the observation window, compare business outcomes with the acceptance checklist. Record the actual version, known issues, and rationale for each decision. Hand off unresolved tasks and temporary restrictions to named owners.

Test the handoff with a practical drill. Using the documentation, the incoming operator should locate the manifest and evidence versions for Q7, identify the tools currently restricted, explain the first response to an alert, roll back a synthetic task, and determine which stores of derived data a deletion request covers. These actions expose missing links, expired permissions, and unusable runbooks more readily than a signed checklist. Turn the findings into specific revisions. Page counts tell you little about whether a handoff is complete.

Define when monitoring for a change can end. The candidate must meet thresholds for the agreed task groups and windows, dependencies must match, unresolved tasks must have owners, and temporary exceptions must have expiration dates. The owner can then close the change. Record subsequent model, knowledge, and tool updates as new releases. Carry forward valid findings and recheck changed components so each task’s version history remains clear.

Test the handoff by planning an endpoint retirement. Can maintainers identify dependent tasks, the intake cutoff, the plan for in-flight work, the credential revocation schedule, data retention rules, and verification requests? Missing answers may reveal gaps in release manifests. Update the registry and release process so the next change can identify affected consumers automatically.

Reuse object IDs across releases, incidents, and retirements. The `release_id` identifies a configuration, `task_id` a business task, `artifact_id` a specific output, and the approval reference the permitted action. These links let owners trace an error report to the task, evidence, and release or find outstanding calls to a retiring endpoint. They also reduce duplicate recordkeeping.

Verify the incoming maintainer’s ability to read required metrics, disable designated tools, and perform approved rollbacks. Require separate requests for raw data and administrative credentials. Revoke obsolete privileges when staff leave or change roles, and set an expiration date for temporary on-call authority. Document access points, approved scope, and emergency procedures. Keep keys out of the handoff.

Review dependencies periodically even when the service has not changed. A fallback model may retire, certificates or tokens may expire, and knowledge sources or APIs may change. Use low-risk synthetic probes to check essential paths. Run business regression tests against key documents and schemas. Have owners review exceptions and retention rules. Record the scope and rationale for each interval. Open a release or maintenance record when something changes, since past verification covers only the earlier configuration.

Such dependency-decay checks typically run quarterly or on credential-expiry and provider-deprecation schedules, verifying primary and backup model deprecation dates, tool OAuth scope alignment with active approvals, and live knowledge-snapshot digests against the pinned manifest. Writing audit results back into the governance ledger exposes hidden degradation before unchanged services fail in production.

In the R17/R18 exercise, reconstructing versions at task admission, component transition and final commitment can expose sessions still using stale caches after new requests recover. Aggregate success can recover before affected objects do. Closing the incident requires checking their final disposition.

When those three checkpoints are verified alongside in-flight rechecks and external remediation, the release manifest acts as an operational check during rollout and rollback rather than static post-hoc documentation. Subsequent changes then preserve traceability across versions through the same object identifiers and sign-off records.

## Chapter Summary

Multiple component versions jointly determine how a production agent behaves. Deployment tiers change the boundaries of identity, data, networks, and operational responsibility. Observability links tasks and releases to telemetry. Service objectives cover task success and compliance with constraints. Alerts identify owners and recovery criteria. Canary rollouts and rollbacks operate on the full release manifest. Auditing, compliance, and retirement depend on the roles, jurisdictions, and data policies involved.

## References

<a id="ref-30-1"></a>

[1] Jones C, Wilkes J, Murphy N, Smith C (2016) [Service Level Objectives](https://sre.google/sre-book/service-level-objectives/). Site Reliability Engineering, Chapter 4.

<a id="ref-30-2"></a>

[2] Beyer B, Murphy N R, Rensin D K, Kawahara K, Thorne S (eds) (2018) The Site Reliability Workbook: Practical Ways to Implement SRE. O’Reilly Media, Appendix B, [Example Error Budget Policy](https://sre.google/workbook/error-budget-policy/).

<a id="ref-30-3"></a>

[3] Kubernetes (n.d.) [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/). Accessed 2 December 2026.

<a id="ref-30-4"></a>

[4] NIST (2023) [Artificial Intelligence Risk Management Framework (AI RMF 1.0)](https://doi.org/10.6028/NIST.AI.100-1).

<a id="ref-30-5"></a>

[5] OpenTelemetry (n.d.) [OpenTelemetry Specification](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.63.0/specification/overview.md). Version 1.63.0. Accessed 2 December 2026.

<a id="ref-30-6"></a>

[6] European Union (2024) [Regulation (EU) 2024/1689 (Artificial Intelligence Act)](https://eur-lex.europa.eu/eli/reg/2024/1689).

<a id="ref-30-7"></a>

[7] Kubernetes (n.d.) [Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/). Accessed 2 December 2026.

<a id="ref-30-8"></a>

[8] Kubernetes (n.d.) [Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/). Accessed 2 December 2026.

<a id="ref-30-9"></a>

[9] Sculley D, Holt G, Golovin D, et al. (2015) [Hidden Technical Debt in Machine Learning Systems](https://papers.neurips.cc/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html). Advances in Neural Information Processing Systems, 28:2503–2511.

<a id="ref-30-10"></a>

[10] Mitchell M, Wu S, Zaldivar A, et al. (2019) [Model Cards for Model Reporting](https://arxiv.org/abs/1810.03993). Proceedings of FAT* 2019, 220–229. DOI:10.1145/3287560.3287596.

<a id="ref-30-11"></a>

[11] Thurgood S, with Frame J, Lenton A, Quinito C, Tolchanov A, Trdin N (2018) [Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/). In: The Site Reliability Workbook: Practical Ways to Implement SRE. O’Reilly Media, Chapter 5.
