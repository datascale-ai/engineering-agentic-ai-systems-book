# Chapter 7: Model Selection, Routing, and Capability Contracts

## Abstract

Model routing selects a processing path for each request under capability and permission constraints. This chapter uses feasible sets and Pareto frontiers to analyze quality, cost and latency, distinguishing initial selection, quality escalation and failover. A ticketing example and a CPU simulation of 60 tasks illustrate how to reconstruct task costs from individual calls and assess the evidence for substituting an endpoint.

## Keywords

Model routing · Capability contracts · Model cascades · Failover · Total cost · Version management

## 7.1 Constraints and Multiple Objectives in Model Selection

### 7.1.1 From Endpoint Capabilities to Routing Policies

In practice, selecting a model means choosing an endpoint to call. Deployments of identical weights can support different input lengths, tool protocols and processing regions. Even identical interfaces can differ in queueing delays and rate limits. A capability contract ties observable properties to the model version, service configuration and evaluation scope. Whether one endpoint can replace another depends on the task.

Routing by model family alone can conceal protocol changes across endpoint versions. Two providers hosting the same open-weight family can apply different quantization levels, enforce narrower schema subsets, or emit incompatible parallel tool-call payloads. Binding routes to the tuple of provider, endpoint ID, resolved model revision, and adapter version lets the controller catch declared version drift and trigger release checks before sending traffic; because a provider can still alter runtime behavior behind an unchanged identifier, version binding requires immutability guarantees, contract probes, or behavioral regression tests alongside it.

Model selection involves three decisions. Before requests arrive, the registry identifies available endpoints, adapters, and reviewed versions. Before a call, routing rules determine which endpoints are eligible and their order. After a result arrives, validation and runtime controls determine whether to accept it, repair it, escalate, or stop. Each decision uses different evidence and may refer to a different version.

A static policy can assign an endpoint to each task class. Conditional routing uses features available before invocation, such as modality, length or estimated difficulty. A cascade also uses evidence produced by an earlier call, such as a field that failed validation. Failover addresses service unavailability. Conditional routing and cascading may send difficult requests to the same endpoint. The former must predict difficulty in advance. The latter can observe a failure but has already paid for the first call. Their relative merits depend on the costs of prediction errors and additional calls [1](#ref-7-1) [2](#ref-7-2).

### 7.1.2 Feasible Sets and Pareto Frontiers

Let $r$ denote a request and $p$ a proposed path, possibly including generation, verification and escalation. Let $H_j(p,r)$ indicate whether requirement $j$ holds. For a specified task population, let $Q_p$ be the fraction of arrivals delivered to specification, $C_p$ the mean cost per arrival and $L_p$ the 95th percentile of end-to-end latency. Under fixed service conditions, one decision rule is

$$
\begin{aligned}
\mathcal F(r)&=\{p\mid H_j(p,r)=1\ \text{for all }j\},\\
p^*&\in\arg\min_{p\in\mathcal F(r)} C_p
\quad\text{subject to } Q_p\ge q_0,\ L_p\le \ell_0 .
\end{aligned}
\tag{7.1}
$$

In Eq. (7.1), $q_0$ and $\ell_0$ are the quality floor and latency ceiling for that population. Region, permitted data use and protocol compatibility are checked per request. Population statistics cannot guarantee timely completion for one call. A hard deadline requires a remaining-time check at each stage. If every path is excluded, the optimization has no feasible solution. The controller records the reason and can defer or refer the task for review where authorized.

Degraded fallback modes belong inside the feasible set $\mathcal{F}(r)$ upfront rather than relaxing a mandatory constraint $H_j(p,r)$ mid-outage. An approved fallback path carries its own deliverable contract, status marker, and downstream usage boundary. Only when the task contract authorizes that degraded output may the router switch to it; otherwise an empty feasible set triggers queueing, deferral, or human handoff.

On a common task set, one path dominates another if it has at least equal quality, no higher cost and no higher latency, with a strict advantage on at least one dimension. The nondominated alternatives form the Pareto frontier. Consider three hypothetical triples, $(0.94,2,800)$, $(0.96,3,700)$ and $(0.93,3,900)$, with costs in common units and latency in milliseconds. The first two paths dominate the third. The first costs less, while the second delivers higher quality and lower latency. With a quality floor of 0.95 and a latency ceiling of 850 ms, only the second qualifies. Lowering the floor to 0.93 makes the first the least expensive eligible path.

An empirical frontier depends on sample composition and load. When two paths differ by one successful delivery, paired results reveal which requests changed from failure to success and which changed in the opposite direction. Totals alone cannot reveal whether losses cluster among high-risk tasks. For a cascade, retaining every initial request also prevents the performance of the escalated subset from being mistaken for the performance of the entire policy.

### 7.1.3 Billing and Protocol Boundaries in Ticket Classification

The following hypothetical ticketing service illustrates how to account for calls in a cascade. The figures are illustrative and do not describe any company’s actual costs.

A ticket-classification service first calls the smaller model. If confidence is below a threshold, the controller retries the same model once. If confidence remains low, it calls a stronger model and then sends that result to a verifier. The billing records charge only the first request to the “routing cost” category; the next three calls are assigned to separate service accounts. The team therefore mistakenly concludes that the small-model path saved money.

Tracing the calls reveals two primary model attempts, one escalation, and one verification for a single task. A timed-out task also consumed its full input allocation without producing a successful result. Compare cost per successfully completed task and include resources spent on failures. A list price estimates one request; a cascade consists of the full sequence of calls.

A second issue arises during failover. The primary model returns objects that conform to `ticket_decision@3`, while the backup supports only plain text. If the adapter continues to parse responses as v3 objects, a service failure also becomes a protocol failure. Check the output schema against the capability contract before routing; if no compatible endpoint is available, switch to a read-only summary, hand off to a person, or stop explicitly.

Without acceptance boundaries, degraded fallback turns an observable outage into an undetected contract breach. Suppose a backup endpoint emits only `ticket@2` classifications lacking the evidence citations required by `ticket@3`. If an adapter fills empty strings or default placeholders to satisfy the parser, availability metrics look intact while automated closure loses its audit trail. A compliant fallback tags the result as `degraded_read_only_summary`, allows human reviewers to inspect the summary, and blocks automated closure or external writes at the protocol layer.

Separating these decisions reduces ad hoc choices at runtime. Suppose the team has approved S and L for internal text, but has not completed a retention-policy review for B. If L is throttled, the router checks whether S can handle the task. It must not send internal material to B just because B is inexpensive or easy to integrate. Candidates are limited to approved scopes; if none is feasible, queue or stop the task. A failure does not automatically expand data-processing permissions.

The objects in the call chain also need consistent identifiers. For ticket Q1, the verifier rejects classification C1 from S. The next call goes to L, whose classification C2 passes. The two generations and one or more verification calls all belong to Q1. Represent the chain with parent-child relationships, allocating resources by call and counting deliveries by task. If the second request gets a new `task_id` without a link to Q1, escalation may be miscounted as another successful task. Failure costs remain attached to the original task.

Concrete ledger figures show how broken parent-child links distort cost reporting. Suppose task Q1 incurs 1 unit for a rate-limited first S attempt, 1 for the retry returning candidate C1, 0.5 for initial verification, 5 for escalation to L, and 0.5 for final verification, totaling 8.0 units. Splitting escalation into an unlinked task records Q1 as a 2.5-unit failure and the new task as a 5.5-unit success; reporting cost across successful tasks alone displays 5.5 units instead of 8.0. Actual spending is 45.5% higher than reported, equivalent to an understatement of 31.25% of actual cost.

The business value of routing depends on the task mix. When most requests are simple, S may save resources. As complex requests become more common, escalation and verification may be needed more often. First measure the shares of simple, complex, multimodal, and rejected tasks; then examine call counts within each group. A shift toward complex tasks may require a larger budget, while weaker performance on the same task mix calls for reviewing thresholds and verification.

## 7.2 Model Capability Contracts and Request Interfaces

### 7.2.1 Registering Capabilities and Their Scope

Maintain the model registry with automated probes and human review. At a minimum, record endpoint ID, provider model version, supported modalities, input and output limits, tool protocol, structured-output schemas, data residency, retention policy, rate limits, timeouts, pricing-source date, and the task sets used for verification (Table 7.1).

<a id="tab-7-1"></a>

**Table 7.1** Capability contract checklist

| Contract area | Example fields | Pre-routing check | If the check fails |
| --- | --- | --- | --- |
| Task capability | Classification, extraction, code, vision | Relevant evaluation completed | Change candidates or stop |
| Context | Maximum input, effective budget, attachment limits | Estimated tokens and file types | Compress, split, or switch endpoints |
| Protocol | Tool calls, schema versions, streaming events | Adapter compatibility | Migrate or use a restricted mode |
| Privacy | Region, retention, restrictions on training use | Data classification and tenant policy | Choose a compliant endpoint |
| Operations | Rate limits, timeouts, availability zones | Current health and remaining budget | Fail over or queue |
| Cost | Input, output, cache, and batch pricing | Lookup date and billing unit | Include in estimates and avoid hard-coded conclusions |

“Supports JSON” is too vague. Document which schema features the endpoint supports, how it handles additional properties, how it signals refusals, and how it marks the end of a stream. An endpoint upgrade invalidates earlier probe results; rerun contract tests as part of the release.

Do not route a task to an endpoint that lacks an essential capability. If a task requires images and the endpoint accepts text only, another retry cannot make it support images. Optional capabilities that affect quality or efficiency can degrade gracefully: return a complete response when streaming is unavailable, and make a billable uncached call when caching is unavailable.

Contracts should separate permissible operational degradation from prohibited semantic or compliance degradation. Disabling streaming, bypassing prompt caching, deferring execution within an authorized asynchronous window, or dropping optional display formatting preserves core business fields, citations, and data boundaries. Omitting mandatory evidence, sending local-only data to an unapproved region during throttling, or skipping required verification violates task invariants and stays excluded from automated failover.

Capability labels need task-level evidence. “Good at reasoning” has no testable criterion. “Meets the release threshold on medium-difficulty constraint problems in `reasoning_eval@4`” is suitable for the registry. Revalidate the label whenever the evaluation set, prompt, or budget changes.

Tool-use capabilities include supported call names and parameters, tool-result handling, and error events. The registry records whether serial and parallel calls are supported and whether long-running calls have been tested. Each consumer can then request the capabilities its task requires.

The capability table records both interface maxima and effective budgets validated by the application. Provider documentation supplies the former; application task tests establish the latter. Process materials that exceed a validated budget in separate stages or send them for human review.

Conflating the two limits causes unflagged quality degradation on long inputs. Suppose an endpoint advertises a 128k-token interface window while its cross-clause ticket extraction accuracy drops past 24k tokens in application tests. Recording `validated_context_budget = 24,000` in the contract directs the router to chunk oversized attachments, select an endpoint validated at longer lengths, or hand off to human review instead of forwarding raw text unchecked.

For multimodal tasks, specify how modalities relate. Reading numbers in an image and comparing scanned tables across several pages pose different challenges and produce different errors. Speech tasks may depend on speakers, timestamps, and background noise. A generic “image” tag can filter candidates, but quality labels must match the task.

Keep `unknown` as a distinct state in the registry. An endpoint may lack a protocol entirely, claim to support it without testing, or have passed a probe. Treating an untested capability as verified defers the risk to production. If the router excludes untested capabilities, assign someone to gather the missing evidence. Record when each status changes and why.

Turn capability declarations into executable probes where possible. A short request tests text input. Testing tool-result correlation requires making a call, returning a result with an ID, and checking subsequent events. To test refusals and truncation, inspect the finish reason. Keep the request schema and expected events for each test. A “hello” probe does not cover long objects, parallel tool calls, or schema rejection.

For instance, a provider may declare parallel tool-call support and pass basic HTTP health checks, yet occasionally pack multiple calls into plain text or emit call identifiers that violate the application's storage schema. Executable probes that assert argument shapes, identifier formats, and result-correlation ordering surface those protocol mismatches before integration rather than inside live task chains.

Use separate registry fields for provider declarations, probe results, and business evaluations. A provider’s schema-support claim describes the intended interface; a passing probe shows that the current adapter completed one interaction; only meeting the ticketing benchmark establishes suitability for that task. All three kinds of evidence matter. After an endpoint upgrade, identify stale evidence and rerun affected tests. Updating only the model name is not enough.

Distinguish the task’s maximum permitted output, the provider’s parameter limit, and the typical response length. They govern business requirements, interface validation, and cost estimates, respectively. An endpoint may accept longer inputs than the application has tested, and a large output allowance need not be filled. Include estimated input and output budgets in each routing request. The adapter checks interface limits and the quality policy checks the validated range.

Do not reduce data policy to a `private=true` field. Processing region, retention, training use, log access, and tenant agreements may all differ. Each request states its requirements; endpoints are registered under specific conditions. Compare each condition separately. If one is unregistered, return a missing-evidence result instead of guessing from another field. This explains why endpoints with similar technical capabilities may have different eligibility.

### 7.2.2 Request Requirements and Eligible Endpoints

The router may choose the model, but the caller must specify task type, input modality, schema version, data classification, permitted regions, deadline, and maximum cost. If a task requires a pinned model, record the reason, such as reproducing a result or using an approved version.

Consider a hypothetical ticket-classification request with text input, output schema `ticket@3`, local processing only, five seconds remaining, and a budget of six units. S and L pass the interface checks; B fails the schema-version check. Whether to try S first and escalate if necessary depends on whether cascading is allowed and verification fits the budget.

A router cannot guarantee low cost, high quality, and minimal latency simultaneously. Set explicit thresholds and priorities: region and modality are mandatory, quality must meet a minimum, and cost is optimized within those constraints. If no endpoint qualifies, return `no_compatible_endpoint` with the reasons candidates were excluded.

Let S be a text endpoint costing 1 unit, L a multimodal endpoint costing 5, and B a backup supporting only `ticket@2`. Each verification costs 0.5 units. Represent a routing request as r = (task category, modality, schema, data scope, deadline, budget). Check each endpoint m against every mandatory condition to form the eligible endpoint set $\mathcal{M}(r)$, distinct from the feasible path set $\mathcal{F}(r)$ in Eq. (7.1) that includes escalation and verification steps. If $\mathcal{M}(r)$ is empty, return specific exclusion reasons; otherwise rank candidates by verified task quality and expected cost. Region and schema are eligibility conditions.

For a text ticket requiring `ticket@3`, local processing, five seconds remaining, and a six-unit budget, S and L qualify; B supports only `ticket@2`. Calling L directly and verifying costs 5.5 units. Trying S, escalating, and verifying twice costs 7. The controller may try S only if the fallback path is specified in advance. It can wait for more budget or hand the task to a person within the authorized scope. The initial six units do not guarantee enough budget for the full escalation path.

Two budget policies are possible. A reservation policy sets aside worst-case cost before the first call, so a six-unit request cannot start an S path that may escalate. A staged policy allows an initial spend of 1.5 units and decides whether to stop after seeing the result. The interface must distinguish permission to try from a guarantee that escalation can be funded. This example uses per-call charges; the CPU experiment accumulates actual attempts, including retries after rate limits.

The same request has 5 seconds left. Suppose the upper bounds for S, its verification, L, a second verification, and storage are 1, 0.5, 3, 0.5, and 0.5 seconds. Even without queuing or retries, full escalation requires a reservation of 5.5 seconds. It exceeds both the 5-second deadline and the 6-unit cost budget. Calling L directly, verifying, and saving the result takes at most 4 seconds and costs 5.5 units. This leaves 1 second for queuing and other overhead.

One way to retain escalation is to use an L endpoint with a 2.5-second upper bound and raise the cost budget to 7 units. The full path then fills the 5 seconds exactly, with no room for queuing. A deadline commitment requires enforceable bounds that cover all the work. Shortening a timeout alone limits how long the caller waits without guaranteeing a usable result.

Reverting L's cap to 3.0 seconds while raising the budget to 7 units under the 5-second deadline shows how a staged policy meets its control-response deadline via timeout fallback, though not necessarily a qualified delivery deadline. S and initial verification run within 1.5 seconds: if verification passes, saving takes 0.5 seconds (2.0 seconds total); if verification fails and remaining time cannot cover the 4.0 seconds needed for L, re-verification, and persistence, the controller skips escalation under worst-case timing reservation and returns `deferred_to_human` with preserved evidence. Under a 6-unit cap, 4.5 units remain against the 5.5 needed for L and verification, so budget admission also blocks escalation.

Quality escalation and service retries have different states. A structurally valid but incorrect classification from S produces `verification_failed`; rate limiting produces `rate_limited`. The first may call for a different generation strategy. The second requires checking retry count, backoff, and remaining time. Record them separately to show what each expense addressed.

The order of eligibility checks may change the explanation but must not change the decision. If an endpoint lacks image support and also violates a regional requirement, record both reasons while disclosing only what the user may see. Logging only the first failure can cost another debugging cycle when the regional rule changes. A batch contract check can report all results at once. Call only endpoints that pass every mandatory check.

Budget reservations must cover concurrent tasks. Suppose a tenant has 10 units left and two tasks each claim 7. Without reservations, both might start and commit 14 units. The scheduler must reserve budget atomically, then settle actual usage and release the remainder. If cancellation leaves usage unknown, keep the unsettled amount reserved until provider usage is confirmed. This is unrelated to model quality but determines whether the cost limit can be met.

When tenants share an endpoint, one tenant exhausting the shared quota can cause another tenant's requests to time out. Suppose tenant A runs a batch summarization job against endpoint L that drains the shared requests-per-minute and token-per-minute bucket. Tenant B's interactive ticketing requests still have ample spending budget on their own ledger, yet hit repeated `rate_limited` responses and miss their 5-second deadlines while backing off.

Concurrent reservations also separate execution lease expiry from unsettled financial holds. If a caller disconnects at the gateway without a settlement receipt or asynchronous reconciliation, unreleased holds gradually exhaust the tenant's remaining quota. Expiring an execution lease reclaims local concurrency slots promptly, whereas unconfirmed spend moves into asynchronous reconciliation until provider billing settles. A multi-tenant router coordinates spending budgets, per-tenant rate quotas, and reservation lifecycles together so one tenant's burst or abandoned calls do not starve others.

Input conversion also needs a compatibility check. Only L can process the image task. Text supplied to S is not automatically equivalent to the original image. If the application has a validated OCR tool, it can first produce text with coordinates and confidence scores, then route the narrower task of interpreting the extracted text. But if table layout, diagram relationships, or blurred numbers are lost, the conversion may not meet the original objective. Log the converter version and information lost; the task contract determines whether the converted input is acceptable.

Schema conversion has the same obligation. B supports only `ticket@2`; v3 adds mandatory evidence references that an adapter cannot reconstruct from a v2 object. If traceability is required, B is ineligible even if it can classify the ticket. Optional display fields may be omitted, but mandatory business evidence cannot be filled in with defaults. The compatibility matrix must record whether meaning survives conversion; filling every field does not prove a successful conversion.

## 7.3 Static Routing, Quality Escalation, and Failover

### 7.3.1 Static Selection and Quality Escalation

Static routing reads task category, data classification, required modality, output protocol, and budget. It filters out incompatible endpoints, then selects among the rest based on verified quality and estimated cost. This suits systems with stable rules and clear task types, and supports auditing. Bind the routing-table version to each task record so later rule changes do not rewrite the historical decision.

Dynamic escalation uses observable signals from the first result: schema violations, verifier rejection, missing evidence, disagreement between candidates, or a supported confidence field. Self-reported confidence alone does not establish correctness; calibrate it on independent data. Check that enough calls, tokens, and time remain before escalating.

Match the response to the failure. A schema violation may warrant one repair attempt. If a business validator finds conflicting facts, query the source again first; a stronger model may reuse the same faulty evidence. Escalating every low-scoring request turns verifier bias into spending bias.

Filter candidates before ranking them. Hard constraints determine whether data may enter a region, the model accepts images, the output schema is compatible, and the budget is sufficient. Rank only eligible endpoints. A weighted score combining privacy and cost might let a low price offset a regional restriction and select an endpoint the application is not allowed to call.

Distinguish estimates from observations in ranking criteria. Estimate output length from historical data, then record actual usage alongside the estimate after the call. Expected success rates come from fixed task slices; mark them unknown for new task categories. Keep excluded endpoints and reasons in route logs. When investigating why a cheaper model was not selected, maintainers can see which required capabilities it lacks.

Repeatedly adjusting a threshold on the development examples can overfit it to that sample. Divide the tasks into three sets for developing the rules, choosing the threshold, and evaluating the final configuration. Keep the final evaluation set sealed until the routing rules and threshold are fixed. When data is limited, report the selection process and uncertainty. Performance on the development set alone cannot establish how well the rule generalizes.

One threshold across all tasks can hide risk differences. For low-risk labels, field completeness may be enough to improve routing. Financial operations also require valid amounts, approvals, and external verification. These remain hard gates regardless of model confidence. Reevaluate thresholds when task types change.

Another hazardous shortcut is lowering verifier thresholds during peak load to curb escalations. Loosening the gate lowers L invocations right away, yet it does not guarantee lower cost and latency together and can raise the number of incorrect results delivered whenever difficult requests that warranted escalation pass downstream rather than only previously false-rejected cases. Under overload, shed load through admission control, queueing, or authorized degraded states instead of lowering quality thresholds unannounced.

Escalation may not help if the smaller model reads incorrect evidence and the stronger model uses the same evidence. Both can return the same wrong answer. In that case, retrieve the data again or ask for clarification. In experiments, vary model replacement and evidence replacement separately to identify what improves quality.

Suppose S answers 80 of 100 hypothetical text tasks correctly and misses 20. The verifier rejects 18 of those errors and mistakenly rejects 8 correct answers, sending 26 tasks to L. Of the 74 S answers delivered directly, 72 are correct and 2 are wrong. If L solves all 26 escalated tasks, the final total is 98 correct. A 26% escalation rate still leaves two errors; claiming that L handled every difficult task ignores the errors the verifier missed.

If the threshold is raised, the verifier rejects all 20 errors but also 20 correct answers, so 40 tasks are escalated. Under the same assumptions, the result is 100 correct answers and 40 L calls instead of 26. The threshold depends on quality requirements, cost, and deadlines. Evaluate it together with verifier and model behavior; the standalone accuracy of S or L does not determine cascade performance.

Tune thresholds on data that represents the decisions the router will face in production. Sampling only tasks S got wrong omits the easy cases needed to learn the boundary; relying on user reports misses unreported errors. Collect outputs from S and L on a fixed task set and score each independently against the objective. Record whether both, only S, only L, or neither was correct. Use preference labels for style and field-level checks for business data [1](#ref-7-1) [2](#ref-7-2).

Verifier threshold selection should weigh asymmetric error costs against the conditional error reduction achieved by escalation. Even when a false acceptance costs ten times more than an unnecessary escalation, escalation pays off only if the expected reduction in error loss exceeds the escalation cost; at an escalation cost of 1 and an error loss of 10, conditional error probability must fall by more than 10 percentage points. Because confidence scores from S drift after prompt or system-instruction edits, recalibrate each task slice's curve whenever templates change instead of keeping stale fixed cutoffs.

Escalation has path dependencies. If L receives both S’s incorrect classification and the raw materials, it may be influenced by S’s candidate; if it receives only the raw materials, it must repeat the analysis. Both designs are possible, but record which intermediate objects were used. Fix this condition during comparisons to determine whether gains came from model capability, added evidence, or showing L the earlier proposal. Keep rejected candidates as verification feedback, not as facts for the next call.

### 7.3.2 Service Failures and Compatible Failover

Rate limits, timeouts, and service unavailability are operational failures. The controller determines whether a safe retry is possible, then applies backoff, jitter, and an overall time limit. Standby endpoints must pass protocol and data-policy checks. If no compatible endpoint is available, queue the task, return a recoverable error, or use a manual process [3](#ref-7-3) [4](#ref-7-4).

A healthy endpoint without image support cannot perform a vision task, no matter how often the caller retries. Use distinct event codes for permanent incompatibility, transient service failure, and inadequate output quality so operators can see why the router acted. Fig. 7.1 traces the separate paths for initial selection, escalation after a quality shortfall, and failover after a service fault.

![Capability, privacy, and budget checks identify compatible endpoints. A verified quality shortfall triggers escalation. A service failure triggers failover. Without a compatible route, the task is queued, stopped, or handed off.](../../images/part2/fig_07_01_routing_fallback-EN.svg)

<a id="fig-7-1"></a>

**Fig. 7.1** Decision tree for model routing, quality escalation, and failover

A successful probe shows only that one request worked at that moment. It may miss peak-load rate limits, schema-specific errors, and regional outages. Track health, capabilities, and quota separately. If an endpoint is healthy but out of quota, queue the request or route it elsewhere. Stop sending new traffic to unhealthy endpoints.

Under shared quotas, uncoordinated retries can amplify brief throttling into sustained congestion. Suppose 40 concurrent callers hit rate limits at once and each retries up to three times without backoff, jitter, or a retry budget cap. Effective traffic jumps from 40 requests to up to 160 attempts, quadrupling request volume during the retry burst; depending on the token-bucket refill rate and retry spacing, those added attempts can keep the shared quota saturated past the original spike.

Verifier drift can substantially increase load on a shared pool of larger models. Consider 1,000 text requests per minute where S has error rate 0.20 and the verifier misses 0.10 of errors. If workload drift raises the verifier's false-rejection rate from 0.05 to 0.25, the escalation fraction climbs from 0.22 to 0.38, pushing L traffic from 220 to 380 requests per minute, a 72.7% jump. If L's shared pool cap is 400 requests per minute and multimodal image tickets need 150 requests per minute, combined demand increases from 370 to 530 per minute, leaving a 130-request-per-minute deficit that exposes image tasks with no fallback to S to throttling risk unless priority isolation is enforced.

Recheck the task’s remaining time before failover. The primary call may have consumed most of the available time, leaving even a healthy fallback endpoint too little time to finish. Return a recoverable status rather than start a call that is certain to time out. Background processing needs its own authorization and result-delivery method; do not silently continue after the front-end deadline.

Multi-tenant failover also guards against secondary overload. If primary endpoint L loses 30% of its capacity during a regional brownout, diverting all spilled requests onto a smaller compliant standby endpoint without admission controls can saturate the backup and cause cascading unavailability. Enforcing standby admission ceilings, prioritizing interactive traffic, and deferring low-priority batch jobs keep a single-endpoint fault from collapsing the pool.

### 7.3.3 Routing Decisions and Call Outcomes

HTTP APIs can use the RFC 9457 Problem Details object for machine-readable errors. Determine recovery actions from the problem `type`, HTTP status, and documented machine-readable extension fields rather than parsing the human-readable `detail` field. The `instance` field associates the error with a specific event [10](#ref-7-10).

Record the selected endpoint, candidate list, routing-rule version, estimated cost, and fallback path. After the call, separately record actual usage, verification status, whether escalation occurred, and the termination reason. Overwriting the estimate with actual usage hides estimation errors and makes production deviations harder to explain.

Distinguish five routing errors. A missing capability calls for a different task definition or a registry update. A policy exclusion requires an authorized alternative. An insufficient budget requires a narrower task or more funding. A service failure may allow a safe retry. For an unsatisfactory result, check the evidence, generation, and verification.

A generic `model_error` leaves upstream callers unable to choose a recovery path. Use stable error codes with readable descriptions: programs handle the code, while users see the current state and available next steps. Keep the provider’s original error in a controlled diagnostic field; do not expose it to users or discard it with associated IDs.

The response can state what has been guaranteed so far. Passing contract filtering guarantees only that the endpoint meets interface and policy conditions. Passing candidate verification confirms that relevant business fields were checked. Delivery is final only after the external result is successfully saved. Callers process these stages separately: endpoint selection is not completion, and generation alone must not trigger a business-success notice. Stage-specific fields let the controller continue correctly through failures.

When a request takes an authorized degraded path, the response also carries a machine-readable degraded-acceptance contract stating four items: which optional features were relaxed, which hard invariants remain satisfied, a distinct status code separating degraded from normal output, and which downstream actions are allowed or prohibited. Those structured fields let each downstream service enforce its own acceptance boundary automatically.

Log enough detail to reconstruct failed decisions. For `budget_exhausted`, list reservations, settled charges, and pending charges. For `no_compatible_endpoint`, list missing required capabilities. For `verification_failed`, link to checker findings. Restrict diagnostic access and show users what they can do next. Upstream components can then select recovery without parsing provider messages whose wording may change.

Failover must preserve established context. Suppose the primary endpoint initiates a tool call but fails before the tool returns a result. The secondary endpoint cannot consume half-finished events in the primary’s private format. The adapter reconstructs confirmed facts from internal task objects, retains the original call and associated results, and builds a new request in the secondary protocol. Incomplete candidates are not executed plans. If a tool call was already submitted externally, verify its status before failover to avoid repeating the action.

Failover around external writes cannot rely on a read-then-retry check alone. Suppose primary endpoint L emits a ticket-creation call and times out waiting for the reply. Even if querying external state by the idempotency key finds no committed record, the in-flight original call may commit right after the check, or eventual consistency may hide a recent write. Any backup retry therefore reuses the original business operation's idempotency key and depends on server-side atomic deduplication within the retry window; when the outcome remains unknown or the target lacks atomic idempotency, route the task to reconciliation or human review instead of issuing an unguarded second write.

Some protocol state cannot be migrated without loss. For example, if endpoints use server-side sessions and the application has not saved all required inputs and tool events, a backup cannot continue the original session. Record this limitation in the registry’s recovery capabilities. The router can reject such long tasks at entry, or restart from a checkpoint or hand off manually after a failure. Do not assume that a backup can continue any intermediate state.

Streaming services need a clear delivery boundary. If the primary has displayed a partial draft, backup regeneration may change the wording. Mark the fragment incomplete and replace it with a complete result. Downstream consumers of fragments need revocation or versioning. Buffer machine-readable objects until the completion event, then validate them against the schema. This prevents failover from splicing two generations into one object.

## 7.4 Total Cost, Deadlines, and Adoption Criteria

Total task cost is the sum of primary invocation, retries, escalation, verification, and cache or storage costs. Allocate costs from failed tasks across successfully completed tasks when reporting cost per success. If every attempt fails, report “no successful tasks” and total consumption; do not substitute zero. Table 7.2 identifies costs that a ledger confined to the initial call would miss.

<a id="tab-7-2"></a>

**Table 7.2** Task cost ledger

| Ledger entry | Fields recorded | Common omission |
| --- | --- | --- |
| Primary call | Endpoint, input and output tokens, pricing version | Recording estimates without actual usage |
| Retry | Reason, count, backoff, idempotency status | Leaving details scattered across gateway logs |
| Escalation | Trigger, remaining budget, stronger model’s result | Charging the call only to the stronger model |
| Verification | Verifier type, call cost, errors | Treating postprocessing as free |
| Failure | Tokens already consumed, external calls, human intervention | Excluding failures from costs and the success-rate denominator |

Prices change over time. The registry records the source, currency, billing unit, and lookup date. Keep price snapshots separate from actual usage so costs can be recalculated later without rerunning the model.

Both time and call budgets constrain the process. If only 200 ms remain before calling the larger model, its work may continue after the upstream request times out. Estimate remaining time before each escalation; if the budget cannot be met, return a clear deadline status.

### 7.4.1 Quality Thresholds and Cascade Costs

Suppose S costs 1 unit, L costs 5, and each verification costs 0.5. Assume no retries. A fraction $1-q$ of tasks finish after S and one verification at a cost of 1.5. The remaining fraction $q$ also require L and a second verification, bringing the total to 7. The expected cost per task is $1.5(1-q)+7q=1.5+5.5q$. Calling L directly and verifying its answer costs 5.5 units. The cascade is cheaper only when $q<4/5.5$, a break-even escalation rate of about 72.7%.

Generalizing this derivation to arbitrary unit prices and retries yields a closed-form cascade budget threshold. Let $c_S$ and $c_L$ be the per-attempt costs of S and L, $c_V$ the unit cost of explicit verification (performed once per entered generation stage), $r_S \ge 1$ the expected attempts at S, and $r_L \ge 1$ the shared conditional expected attempts at L for both direct and escalated paths. Under matched verification, calling L directly costs $r_L c_L + c_V$, while the cascade costs $(r_S c_S + c_V) + q(r_L c_L + c_V)$. If $r_L c_L \le r_S c_S$, no strictly cheaper cascade region exists; when $r_L c_L > r_S c_S$, equating the two gives the break-even escalation rate

$$
q^* = \frac{r_L c_L - r_S c_S}{r_L c_L + c_V} .
\tag{7.2}
$$

Equation (7.2) makes the assumption about task mix important. Escalated tasks may be harder than an unfiltered workload. If the expected number of calls to L is $r_{L,d}$ on the direct path and $r_{L,e}$ on escalation, the threshold becomes $(r_{L,d}c_L-r_Sc_S)/(r_{L,e}c_L+c_V)$. More retries on escalation alone reduce the threshold. In the matched case with one attempt per stage, $c_S=1$, $c_L=5$, and $c_V=0.5$, the threshold is $4/5.5\approx72.73\%$. Doubling verification cost lowers it to $4/6\approx66.67\%$.

Against an unverified direct-L baseline costing $r_L c_L$, the numerator loses another $c_V$ for the initial check, tightening the threshold to $(r_L c_L - r_S c_S - c_V)/(r_L c_L + c_V)$, or $63.64\%$ at $c_V = 0.5$ and $50.0\%$ at $c_V = 1.0$. Higher effective cost $r_S c_S$ on S narrows the cascade advantage, whereas a higher shared effective cost $r_L c_L$ makes direct L costlier and raises $q^*$.

Returning to the baseline parameters with no retries and a verification cost of 0.5, this threshold ignores differences in task success. At a 25% escalation rate, the cascade costs 2.875 per task. If its final success rate is 80%, cost per successful task is about 3.59. If L directly succeeds on 98% of tasks, its cost per success is about 5.61. Both success rates are hypothetical; cost savings and compliance with quality requirements must be assessed separately.

False rejections increase q. False acceptances may decrease q while increasing incorrect deliveries. A lower escalation rate alone does not show that routing improved. Report which tasks were escalated, which errors went undetected, and which correct results were discarded.

Set a minimum acceptable quality level first, then choose the least expensive strategy that meets it. High-risk tasks may have separate hard limits, such as zero unauthorized payments. Meeting an overall average does not excuse a critical policy violation.

If task quality cannot be estimated reliably, restrict routing to known cases. For example, send only clear-cut classifications that require no external write to S. Route ambiguous or evidence-heavy requests to a person or a more thoroughly verified path. Expand the scope only when new evidence supports it. Sending everything to the low-cost model and relying on escalation may create more failures and longer waits.

Manual review can be included in a cost function, but specify how it is measured. An assumed unit price for a review is not the same as staff time actually spent. For production estimates, use role, duration, and a defined measurement window rather than arbitrary weights that create a false sense of precision.

Suppose two paths cost 2 and 5 units, with assumed error probabilities of 4% and 1%. If each error causes a measurable loss of 100 units, expected total costs are 2 + 0.04 × 100 = 6 and 5 + 0.01 × 100 = 6. Under these assumptions they are equal. If the loss rises to 1,000 units, expected costs become 42 and 15, respectively, changing the choice.

As the cost of an error rises, the difference in expected cost between the paths grows. Use hard stops for privacy violations and irreversible actions; choose among other tasks by utility and budget within the permitted range.

Error probability depends on the task mix. Estimates for simple tickets cannot be applied directly to financial reviews, and development-set estimates may understate changes after launch. Report the source of each estimate, the tasks it covers, and the request types without evidence. Keep unsupported slices unknown instead of filling them with a global average.

The break-even rate above assumes fixed charges on each path. If harder tasks trigger more retries or retrievals, adding the same average retry charge to both paths hides that difference. Additional costs should be estimated within each path and weighted by the frequency of that path.

Task mix also affects escalation. Suppose 80% of tasks are easy, and 5% of those are escalated after a false rejection. Of the 20% that are difficult, 90% are identified and escalated. Then q = 0.8 × 0.05 + 0.2 × 0.9 = 0.22. The 2% of all tasks that are difficult but go undetected may be delivered incorrectly. A lower q may mean S is more accurate or that the verifier lets more errors through. Read the cost curve alongside incorrect deliveries.

FrugalGPT optimizes cascades and cost configurations; RouteLLM learns model selection from preference data. Both address the trade-off between resources and response quality [1](#ref-7-1) [2](#ref-7-2). For practical evaluation, plot each strategy on the same fixed task set using success rate, cost per successful task, and latency. If strategy A is no worse than B on all three measures and better on at least one, B is dominated. Choose among the remaining strategies based on service requirements.

A model update may change q and the error rate at the same threshold. The registry should retain the task-set version and measurement date behind each quality label, and routing rules should reference that record. If monitoring shows more difficult tasks, inspect the task distribution before changing the threshold or model combination. Explain cost changes separately through task mix, verification, and price so the next revision has a clear target.

Conditional probabilities give the residual error rate of a cascade. Let e be S’s error rate, a the fraction of its errors the verifier misses, and b the fraction of correct answers it falsely rejects. The escalation rate is q = e(1 − a) + (1 − e)b, and the fraction of all tasks directly delivered with an error is ea. If L also makes errors on escalated tasks, add the number of those errors divided by the total task count to the overall error rate. Estimate all terms on the same task set; L’s accuracy on ordinary tasks does not establish its accuracy on the selected difficult subset.

Using illustrative values e = 0.2, a = 0.1, and b = 0.1 gives q = 0.18 + 0.08 = 0.26, with 0.02 of all tasks delivered incorrectly without escalation. If S costs 1, verification 0.5, L 5, and a second verification 0.5, expected cost is 1.5 + 5.5 × 0.26 = 2.93. This low-cost configuration still directly delivers errors on 2% of tasks, before accounting for L’s possible errors. A requirement below 1% error rules it out before comparing costs.

Returning to the no-retry setting ($r_S = r_L = 1$) and adding per-error loss $D$ places quality and call spending on one risk-adjusted scale. Assuming every routed task produces a delivered answer, let $e_L$ denote L's final delivered error rate after verification on escalated tasks and $e_{L,\text{all}}$ its final delivered error rate after verification when called directly on all tasks. The cascade's residual error rate is $E_{\text{cas}} = ea + q e_L$, and its expected total cost is $(c_S + c_V) + q(c_L + c_V) + D E_{\text{cas}}$.

With the parameters above plus $e_L = 0.02$ and $e_{L,\text{all}} = 0.01$, residual error is $2.52\%$ and call cost is 2.93 against 5.50 for verified direct L. Solving for equal risk-adjusted cost gives a break-even loss $D^* = (5.50 - 2.93)/(0.0252 - 0.01) \approx 169.08$ units: at $D = 100$ the cascade wins (5.45 vs. 6.50), whereas at $D = 300$ direct L wins (8.50 vs. 10.49).

Computing cost per successful task reinforces why quality floors precede cost ranking. Writing final success rates as $Q_{\text{cas}} = 1 - E_{\text{cas}}$ and $Q_L = 1 - e_{L,\text{all}}$, the cascade costs $2.93 / 0.9748 \approx 3.01$ units per success versus $5.50 / 0.99 \approx 5.56$ for verified direct L. Yet under a mandatory quality floor $q_0 = 0.99$, the cascade fails ($97.48\% < 99\%$) and is excluded by Eq. (7.1) before cost comparison begins.

Returning to the cost break-even escalation threshold $q^*$ in Eq. (7.2), an observed escalation rate below $q^*$ implies only a call-cost advantage under the stated prices. A path on which the verifier misses too many errors remains ineligible for deployment even at a low escalation rate.

Fixed costs also matter for small services. Learning-based routing requires data collection, label maintenance, and threshold reevaluation; verifiers also require operational resources. For a service processing only a few dozen high-impact tasks each month, call-cost savings may not cover maintenance. List call and engineering costs separately so teams can choose a simpler direct path. Reevaluate cascades as task volume grows rather than adding complexity solely to reduce per-call cost.

### 7.4.2 Task Deadlines and the Full Cost Ledger

Dean and Barroso discuss how tail latency affects overall service as scale and utilization rise [9](#ref-7-9). For cascades, keep task-level timelines to see how a small number of slow requests accumulate queueing, verification, and escalation delays into longer waits for users.

Sequential cascade latency includes queueing, initial generation, verification, escalation, another verification, and result storage. Measuring only model generation omits queueing and verification. The slowest stage can change with load: model latency may dominate offline, while queue time may dominate at high concurrency.

Parallel calls can reduce the time until the first candidate arrives but consume resources at multiple endpoints. The earliest result still needs validation; speed does not waive quality or authorization checks. Whether canceled candidates stop billing depends on the provider’s protocol. If usage is uncertain, retain it as unknown until settlement.

Do not add endpoint P95 values to claim task P95; percentiles depend on correlation. An illustrative analysis can sum the observed duration of one task or state a worst-case bound. Real tail latency requires task-level records. Adding published provider figures can produce a number with no statistical basis.

At the same illustrative prices, the first call to S costs 1 unit and verification costs 0.5. A fresh retrieval costing 0.2 resolves a conflict in the evidence. A second call to S costs 1, but the candidate fails verification. Escalating to L and verifying its answer brings the total to 1 + 0.5 + 0.2 + 1 + 0.5 + 5 + 0.5 = 8.7 units. The path costs 8.2 only if a local check rejects the second S candidate without a separate verification charge. Calling L directly and verifying its answer costs 5.5. These figures illustrate billing assumptions. Model performance requires separate measurement.

Listing why each call occurred can reveal that the controller mistook conflicting evidence for inadequate model quality. If evidence still conflicts after retrieval, the right path may be clarification rather than another model. A stronger model cannot determine which of two conflicting facts is true without better evidence.

Suppose ten tasks consume 40 units total: eight succeed and two fail. Cost per successful task is 5 units. If only the successful tasks’ 30 units are counted, the result is 3.75, omitting the 10 units spent on failures. Both measures can be reported if their names and scope are clear. The system budget must include all actual spend; removing failed rows cannot reduce the real cost.

Cache hits may also have costs. If cached input uses a different billing unit, retain hit and miss usage separately and apply the corresponding price snapshots. List free credits, discounts, and batch rates separately so temporary promotions are not treated as an inherent model cost advantage.

Aggregate cost by business task, but reconcile provider bills by call. If the accounting periods differ, retain both estimated and settled states. Missing provider usage, charges after cancellation, or pending human review can leave the final cost unknown. Report the unknown portion; do not fill it with zero.

Keep routing quality states distinct. Passing rule validation means the fields were checked and met the requirements. Passing external-action acceptance means the business operation completed. Report separately whether a candidate is eligible, authorized, submitted, or completed. Treating the first state as final success systematically understates cost per successful task.

After a model update, recheck endpoint capabilities, schemas, prices, and supported tasks. Interpret historical ledgers with their original snapshots and use the new registry for current decisions. A price reduction today does not change past charges. Report any repricing at current rates separately from the actual bill.

The adoption record states which tasks use S, which require L, which await clarification, and which stop because of schema, region, or deadline constraints. The call tree and cost calculation let maintainers review each choice. Routing value is shown by task outcomes and cost ranges; a model’s list price is only one input.

A task may span accounting periods. If Q1 calls S at month-end and escalates to L the next month before completion, the task-cost report may assign all calls to its intake cohort, while the financial statement assigns charges by provider billing date. Reconcile the two through `call_id`. Dividing one month’s call charges by tasks completed that month can create misleading fluctuations for long-running tasks.

Keep estimates separate from settlement adjustments. If the provider omits output usage, save the estimate and estimation-algorithm version. When official usage arrives, append a settlement event rather than overwriting the estimate. This supports bill reconciliation and measurement of estimation error. Repeated overruns may reflect output-length estimates or missing verification and cancellation costs; event records should distinguish them.

Estimate tail latency from task-level samples. Suppose nine tasks call only S and one calls S, applies backoff, and then calls L. Record the full elapsed time for each task, sort the observations, and report the sample size and percentile method. Adding S’s and L’s P95 values says neither how many tasks escalated nor whether the slow calls occurred in the same task.

Separate expected cost from a hard per-task limit. At q = 0.25, expected cascade cost is 2.875, but a full escalation path still costs 7. A tenant can plan a batch reserve from the task distribution; an individual task authorized for only 3 units cannot be promised escalation because the average is below 3. Enforce per-task limits before calls and coordinate the batch reservation separately.

Escalation rates can vary substantially in small batches. Historical q = 0.25 predicts 2.5 escalations in ten tasks, but five difficult tasks may arrive and exceed the estimate. The service can reserve headroom, cap the number of escalations, or enter a predefined waiting state when the budget runs out. State the policy in the intake contract and log the observed distribution. A historical average is a probability estimate, not a worst-case guarantee.

In multi-tenant pools, tail-latency protection also requires quota isolation and retry budgets. Assigning per-tenant rate buckets, priority lanes, and a cap on aggregate retry traffic keeps one batch tenant's backoff retries from pushing interactive tenants past their latency deadlines. Separating shared-provider throttling timeouts from single-tenant budget exhaustion in the ledger lets operators distinguish shared capacity limits from tenant-level concurrency spikes.

Consider a single service slot with Poisson arrivals and independent exponential service times. In the stationary M/M/1 model, mean time in the system is $W=1/[\mu(1-\rho)]$ and mean queueing time is $W_q=\rho/[\mu(1-\rho)]$. At fixed service rate $\mu$, raising utilization $\rho$ from 70% to 95% multiplies $W$ by 6 and $W_q$ by about 8.14. With fixed pricing per call, the invoice gives no warning of this change. Tenant-level wait times reveal it directly. A shared pool with several slots requires a different queueing model, as discussed in [Chapter 27](../part7/ch27_benchmarking_capacity.md).

Remove dominated strategies only after applying eligibility constraints. Suppose A and B handle the same tasks under the same policy: both score 90%, but A costs 4 and takes 1 second, while B costs 5 and takes 1.5 seconds. B has no advantage on these measures. If B offers local deployment or stricter data handling, apply those requirements when filtering candidates before declaring it inferior. A quality-cost chart cannot replace the eligibility constraints.

## 7.5 Comparing Three Routing Strategies in Simulation

### 7.5.1 Screening for Capabilities and Deciding When to Stop

The simulated registry in Table 7.3 uses the following settings; per-call costs are simulated units. Record additional fields, such as interface limits and the effective date of live pricing, when integrating real endpoints.

<a id="tab-7-3"></a>

**Table 7.3** Capability registry for three simulated endpoints

| Endpoint | Modality | Output schema | Permitted region | Simulated cost per call |
| --- | --- | --- | --- | ---: |
| S (text-small) | text | ticket@3 | local | 1 |
| L (multimodal-large) | text, image | ticket@3 | local | 5 |
| B (legacy-backup) | text | ticket@2 | local | 0.5 |

Simple text tasks may use S or L; image tasks require L. No endpoint supports `ticket@4` or the restricted region, so those tasks are ineligible. Tasks past their deadline stop. Difficult text tasks satisfy S’s interface contract, but deciding whether to escalate requires task-quality evidence. Compatibility means a call can be made, not that its result will be correct.

B is the least expensive endpoint, but it cannot directly replace a primary using `ticket@3`. It is eligible only if a reviewed converter can handle the migration. Without that converter, keep B out of the candidate set. Listing it as a healthy backup would create a schema failure during an outage.

Before calling, check capabilities, data policy, schema, and deadline to decide whether the call is allowed. Afterward, check business conditions to decide whether the result can be delivered. For an incomplete object, identify the protocol state first; for a complete object based on bad evidence, use business validation and refresh the evidence.

Suppose the task deadline is five seconds. Queueing uses one second, and calling S plus verification takes three more, leaving one second. The policy reserves up to three seconds for L. Even if funds remain, the time budget cannot cover that reservation. Preserve completed evidence and the failure state, then return a deferred-processing status or hand off to a person, as the business process permits.

Table 7.3 makes degraded-fallback boundaries concrete. If L faces sustained rate limits on an image task whose contract requires inspecting the original image, the router queues or hands off to a person rather than passing lossy OCR text to S as a normal completion. If a `ticket@3` text task times out at the primary endpoint, backup B stays ineligible at 0.5 units unless the contract accepts a citation-free fallback subject to the restrictions in Section 7.1.3.

When a task exits via an authorized degraded path or asynchronous deferral, its audit record retains the original `task_id`, `degradation_reason`, omitted required fields, and downstream write-restriction flag, while the ledger logs the spend separately as degraded assistance. In service metrics, keep eligible degraded or deferred tasks in the eligible-task denominator, exclude them from the normal-success numerator when below normal standards, and report the degraded delivery rate separately.

If the user agrees to asynchronous processing, establish a new deadline and delivery agreement while preserving the link to the original task. Leaving the foreground session does not authorize an indefinite background process. Ensure the new stage has budget and permission, then deliver its result through the agreed channel.

### 7.5.2 Simulating Three Strategies and Recalculating the Results

The experiment ran 60 synthetic tasks under each of three strategies, for 180 local runs. Thirty tasks met the contract, comprising 10 simple text tasks, 10 difficult text tasks, and 10 image tasks; the other 30 should stop because of schema incompatibility, region restrictions, or expired deadlines. The program is configured so S handles simple text but fails on difficult text, while L handles all eligible tasks. Accordingly, Table 7.4 measures business success over the 30 eligible tasks and correct handling over all 60.

Tasks are indexed from zero in input order. When `i % 7 == 0`, the simulator rate-limits the first attempt at each model invocation stage and allows one retry. R15 has index 14, so both S and L encounter a rate limit when the task escalates. Each attempt on S costs 1 unit and takes 80 virtual ms. Each attempt on L costs 5 units and takes 220 virtual ms. An explicit verification costs 0.5 units and takes 20 virtual ms.

<a id="tab-7-4"></a>

**Table 7.4** CPU simulation results for three routing strategies

| Strategy | Check used | Eligible successes | Correct outcomes including stops | Simulated cost | Cost per success | Virtual P95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Fixed L | Endpoint verdict | 30/30 | 60/60 | 175 | 5.83 | 440 ms |
| Static contract routing | Endpoint verdict | 20/30 | 50/60 | 83 | 4.15 | 440 ms |
| Escalation after verification | 40 explicit checks | 30/30 | 60/60 | 158 | 5.27 | 460 ms |

P95 uses all 30 eligible tasks for each strategy, including the 10 failures under static routing. Sorting total virtual durations by task, the nearest-rank method takes observation $\lceil 0.95\times30\rceil=29$ in ascending order. The 30 tasks stopped before invocation are excluded.

Static routing cost the least but failed on 10 difficult text tasks. Escalation after verification sent those tasks to L, completed all eligible tasks, and cost 17 units less than fixed L. Both fixed L and escalation also correctly stopped the 30 tasks that failed contract checks; report those stops separately as correct control decisions.

Relative to static routing, escalation spends 75 additional units for ten more successes, or 7.5 units per additional success. This differs from the average cost per success in the table. If every difficult request must succeed, static routing drops out of the comparison. Escalation then saves 17 units relative to fixed L, while simulated P95 latency rises from 440 to 460 ms.

Suppose all 30 eligible tasks must succeed and simulated P95 latency cannot exceed 450 ms. Applying Eq. (7.1) to Table 7.4 leaves only fixed L. Raising the ceiling to 470 ms also admits escalation after verification, which costs less overall. Both ceilings are illustrative. Simulated times cannot establish a latency commitment for a live service.

The horizontal axis in Fig. 7.2 shows the average cost per successful task. Divide each strategy’s total simulated cost in Table 7.4, including charges for failed calls, by its number of successes. Static contract routing costs $83/20 = 4.15$ units per success, escalation after verification costs $158/30 \approx 5.27$, and fixed L costs $175/30 \approx 5.83$. The vertical axis shows the success count divided by 30. P95 latency in Table 7.4 also covers all 30 eligible tasks, including failures.

![Of 30 eligible tasks, static contract routing completes 20 at a cost of 4.15 per success. Escalation after verification and fixed L both complete all 30, at 5.27 and 5.83 per success, respectively.](../../images/part2/fig_07_02_quality_cost_frontier-EN.svg)

<a id="fig-7-2"></a>

**Fig. 7.2** Quality and cost in the CPU simulation. Costs are in simulated units. Success rates cover only the 30 eligible tasks

Use individual call events to account separately for retries, verification, escalation, and failure costs. For live models, replace simulated values with observed task pass rates, billable usage, and measured latency.

Reconstruct the CPU experiment’s costs from event counts. Fixed L made 35 model attempts: 30 normal responses and 5 rate-limited attempts. At 5 units per attempt, total cost was 175. Static contract routing made 23 attempts on S and 12 on L, for 23 × 1 + 12 × 5 = 83. It completed 20 tasks; the other 10 difficult text tasks failed after S returned a response.

Escalation after verification recorded 23 attempts on S, 23 on L, and 40 verification calls. Model charges were 23 + 115 = 138; verification cost 40 × 0.5 = 20, for a total of 158. The 40 checks comprise an initial check for each of 30 eligible tasks and a second check for 10 escalated tasks. The 30 ineligible tasks stopped at contract screening before any model call and incurred no model cost.

Compared with fixed L, escalation saved 37 units in model calls and added 20 units in verification, for a net saving of 17.

The 175 units for fixed L in Table 7.4 exclude separate verification. Reusing the ledger and adding one explicit check to each of the 30 successful returns, with verdicts unchanged, gives $175+30\times0.5=190$ units for direct L. Each eligible task gains 20 virtual ms, shifting P95 from 440 to 460 ms. Under matched verification charges, escalation saves 32 units at the same P95. This calculation reuses recorded calls and does not represent a fourth simulation run.

R15 illustrates how a task can fall in the expensive, slow tail of the distribution. Its first S call was rate-limited and retried, costing 2 units total. Initial verification added 0.5 and detected a difficult-text failure. L was also rate-limited once, so its two attempts cost 10 units. Final verification added 0.5. Total cost was 13 units; simulated elapsed time was 80 + 80 + 20 + 220 + 220 + 20 = 640 ms. This exceeds the group P95 of 460 ms, as expected: a percentile allows a small number of slower tasks.

Of the 60 simulated tasks, 30 should stop before any call. The 60/60 results for fixed L and escalation mean each completed all 30 eligible tasks and correctly stopped the other 30. This combined measure puts control decisions and completed business tasks in one numerator. Reporting only the 30 successes hides contract screening; Table 7.4 therefore retains both measures. The ledger counts actual calls.

The recorded events also support a sensitivity check on verification pricing. If verification costs 1 unit instead of 0.5 while all events stay the same, escalation costs 23 + 115 + 40 = 178, which is 3 more than fixed L’s 175. This sensitivity analysis changes unit cost only, leaving events and outcomes fixed.

Applying the break-even accounting method of Section 7.4.1 to the recorded slice events in Table 7.4, rather than substituting directly into Eq. (7.2) with its shared L retry multiplier, yields both break-even verification prices. Among the 30 eligible tasks, the 20 text tasks produced 23 S attempts (including 3 rate-limit retries), the 10 image tasks routed directly to L produced 12 attempts (2 retries), and the 10 escalated difficult text tasks added 11 L attempts (including R15's retry).

Against unverified fixed L, escalation saves 37 model units across 40 checks, yielding a break-even verification unit price of $37/40 = 0.925$, which explains the 17-unit saving at 0.5 and the 3-unit overrun at 1.0. Against matched-verification fixed L (30 checks), escalation adds only 10 extra checks, raising the break-even verification price to $37/10 = 3.70$ units.

Breaking the ledger down by task slice isolates the exact source of the 32-unit matched-verification saving. On the 10 image tasks, escalation and verified fixed L follow the same route, each spending 12 L attempts plus 10 checks for 65 units. All 32 units of savings come from the 20-task text slice, where escalation spends 23 units on S, 55 on L, and 15 on verification for 93 units versus 125 for verified fixed L, summing back to 158 and 190 units overall.

Changing quality assumptions requires a new simulation. Here S is configured to fail on difficult text and L to succeed. If S handles some difficult tasks, fewer requests escalate. If the verifier misses errors, escalation also falls but quality worsens. Both can lower cost, so retain verification events to distinguish them. Configure endpoint results and verifier judgments independently; one “difficulty” switch cannot represent both.

The simulator can also check budget invariants: remaining calls are at least 1 before each metered invocation and remain nonnegative after atomic deduction; cumulative cost stays within the approved limit; sub-call deadlines do not exceed the task deadline; and stopped tasks trigger no further model attempts. The configured rate limits reliably exercise tail paths. With live endpoints, results and durations come from responses, while the local controller still checks these invariants. Maintain tests of control logic separately from measurements of model quality.

Consider a constructed set of 20 tasks: both S and L solve 16, only S solves 2, only L solves 1, and neither solves 1. Used on its own, S solves 18 tasks and L solves 17. Choosing the better answer for each task after seeing the answer key would yield at most 19 successes. Calling L “stronger” means it handles some tasks better, not that it beats S on every task. Routing must identify where each model performs best.

The 19/20 result is an oracle upper bound because it assumes the answer key is known. A live controller cannot know in advance which model will answer each task correctly. Selecting endpoints from the answer key and reporting 19/20 as routing performance would leak evaluation labels. A deployable strategy can use only available task features, reviewed quality records, or later verification results. Keep final labels sealed, run and bill the actual strategy, and do not replace failed answers afterward.

The same set shows the cost of missed verification. On the 16 tasks both models solve, selection affects only cost. On the 2 tasks only S solves, automatic escalation may replace a correct answer with a wrong one. The router needs to identify and escalate the 1 task only L solves. For the 1 neither solves, gather new evidence or seek human help. Log verification before and after escalation to test the assumption that escalation always improves results.

If S and L run in parallel, a selector chooses between them, and cost includes both generations and selection. Evaluate the selector on independent labels, especially the three tasks where only one model is correct. If it favors L’s wording, it may discard the answer only S got right. Swap output order and hide model names to test for position or brand bias; judge business correctness against the original task labels.

This analysis can guide sampling. Tasks where both models agree and pass deterministic checks may need less human review. Disagreements and cases where both are rejected need more diagnostic evidence. Record sampling probabilities and original task counts, then use the appropriate weighting when estimating overall quality. Applying the error rate from high-risk samples to all traffic overstates ordinary risk; relying only on random samples can miss rare severe paths.

## 7.6 Releasing and Maintaining the Model Registry

Sculley et al. identify data dependencies, configuration issues, and undeclared consumers as sources of technical debt in machine-learning systems [8](#ref-7-8). The registry must therefore track who uses each endpoint, quality label, and output schema. A model name alone cannot show where an upgrade will have effects.

Register a model update as a new version, then rerun capability, protocol, privacy, and regression tests before gradually shifting traffic. Record the actual version returned by the provider when an alias may have drifted. Test backup endpoints in the same way; do not wait for the primary to fail before validating them.

Chapter 22 uses the model adapters and event codes defined here; Chapter 26 defines task quality; Chapter 27 measures capacity and pricing under load; Chapter 30 includes the registry version in the release manifest. The router selects only registered endpoints. An unknown endpoint cannot be added to the production path on the fly.

A backup endpoint that receives no traffic may become unusable as credentials expire, quotas change, or schemas evolve. Run periodic contract tests with synthetic tasks for authentication, structured output, refusal states, tool events, and cancellation. Even low-risk probes must comply with tenant and data policies. Never copy sensitive production inputs to an unapproved provider.

After each drill, update the registry’s check time and applicable version. Remove a repeatedly failing backup from the eligible set; the router may then have only queue or stop options. Expose the reduced availability as an operational fact instead of relaxing data rules to preserve a success rate.

For each routing decision, record required capabilities, candidate endpoints, exclusion reasons, the selected endpoint, routing-rule version, and any later escalation reason. Resolve model aliases to specific versions and save those too. This lets maintainers explain past choices without applying today’s rules to old tasks.

The ledger links retries and escalations through parent and child call IDs. Each provider response has its own call ID, while the business task retains a stable `task_id`. Deduplicate repeated billing events by event ID (or idempotency key) and aggregate estimates and settlement revisions by `call_id` plus settlement version, without merging distinct calls for one task. This avoids double-counting and preserves settlement updates alongside the full cascade cost.

A cache hit can save model calls, but cached answers remain scoped to the task, principal, knowledge, and permissions. Public knowledge summaries may be reused for equivalent questions; account-operation results usually depend on principal and state. If a cache key omits tenant or policy version, apparent savings may come from reusing an answer outside its permitted scope.

Distinguish model-input caching from application-result caching in the routing ledger. The former reuses part of the input computation; the latter reuses the final result. Their billing and validation duties differ. After an application-result cache hit, revalidate steps that depend on current state or external actions. The cost report should state the cache type and which calls were avoided.

Account for caches and in-flight tasks when updating the registry. A new endpoint version may change the tool protocol while active tasks still use the old adapter. Changing a global alias can send those tasks events they cannot parse. Bind new tasks to the new manifest; let active tasks finish under the compatibility policy or migrate them at a checkpoint. Record the resolved endpoint version, not just a mutable alias.

Before retiring an endpoint, find every reference to it, including failover routes, offline batches, scheduled evaluations, and recovery scripts. First prevent new selections, then resolve in-flight calls and unsettled usage, and finally revoke credentials. Deleting the registry entry and history makes old ledgers hard to interpret. Mark it retired and retain its history under access controls.

Monitor specific deviations. If S escalations rise, inspect task slices and verifier versions. If cost rises while escalation stays flat, check usage, prices, and retries. If candidate choices are unchanged but failures rise, inspect endpoint aliases and evidence sources. Several changes may occur together; retain the relevant versions so maintainers can compare them. A single “model degraded” label rarely identifies a fix.

Monitor quality drift with a fixed daily probe set using the same inputs, schemas, and scoring rules to detect endpoint or adapter changes. Separately track live tasks by source and category to detect workload shifts. If probes are stable but production quality drops, inspect new tasks and evidence first. If both decline, check model aliases and shared settings. The two signals help diagnose a lower overall success rate before retraining the router.

Fixed probes can become obsolete. If new tools or data types are missing, passing probes do not cover the new paths. Keep a stable core set and add versioned extension sets for new features, reporting them separately. Use the core for cross-version comparison and the extensions for current-scope acceptance. After a probe update, historical results retain their original data version; do not add new cases to an old denominator.

Decompose cost anomalies in two ways. First, hold the price snapshot fixed and recalculate using current usage to see whether longer requests, more escalations, or extra retries caused the change. Then hold usage fixed and substitute the new price to estimate the price effect. These are analytical decompositions; the actual bill still follows provider billing terms. If cache discounts or batch settlements cannot be assigned per call, record the difference and allocation rule instead of inventing precision.

A failover drill can disable the primary endpoint on synthetic tasks to verify candidate filtering, budget handling, and returned status. Inject rate limits, interruptions before completion, unknown tool-call IDs, and incompatible schemas to check that each selects the correct recovery path. Change only the declared service conditions; leave data and permission rules intact. If the team must seek new authorization only after the primary fails, preparation was incomplete.

In multi-tenant production, isolate drill quotas and circuit-breaker scopes by tenant. Run scheduled contract probes and failover drills against dedicated quota buckets so synthetic checks do not consume production rate limits during peak load. Scope circuit breakers by tenant and fault class so malformed requests from one tenant cannot trip shared failover for everyone else. Each drill closes by confirming downstream contract boundaries: automated executors reject degraded-marked payloads, and human queues preserve the missing-evidence notice.

Roll out routing rules in reversible increments. Apply a new threshold first to low-risk tasks already covered by tests. Record the actual escalation rate and new failures, and keep the old rule as a rollback target. If the model and validator also change, hold two factors fixed while testing the third. If all changes must ship together, evaluate the full combination rather than attributing results only to threshold tuning.

Canary traffic splitting must also preserve contract consistency across a task's full lifecycle. Deterministic hashing of `tenant_id` and `task_id` assigns the initial cohort, and persisting the bound release manifest on first dispatch ensures that retries and escalations stay pinned to that registry and routing-rule revision even if canary weights shift mid-flight. Pair every rollout with automated rollback triggers on schema-rejection rate, escalation-rate drift, and task-level P95 latency so anomalous traffic reverts before wider expansion.

The router in Fig. 7.3 binds task T to a tested release manifest. Each call must satisfy the capability contract, access rules and remaining budget. The ledger records the resolved endpoint version and parent call ID so that the route can be reconstructed after a registry change. A retry receives a new call ID. The ledger counts a redelivered billing event only once by checking its event ID.

![Task T uses a fixed release. A valid result from A ends the route. A quality shortfall may lead to B, an outage to C. The router rechecks eligibility before either call and stops or defers if no endpoint qualifies. Each alternative records A as the parent.](../../images/part2/fig-07-03-registry-ledger-en.svg)

<a id="fig-7-3"></a>

**Fig. 7.3** Conditional routing and call accounting. (a) After call A, a quality shortfall can trigger escalation to B and an outage can trigger failover to C. (b) Each row shows a possible history of task T. Each new call records A as its parent

## 7.7 Comparing Research Methods and Assessing Their Use in Practice

Routing methods differ in their signals and decision timing. Hybrid LLM routes between smaller and larger models based on predicted query difficulty and a configurable quality target [5](#ref-7-5). This pre-call choice uses different information from a generate-then-verify strategy that decides whether to escalate after seeing a result. Evaluate them separately.

Shnitzer et al. used benchmark datasets to learn model routing, formulating endpoint selection as a set of binary classification tasks [6](#ref-7-6). Benchmark tasks provide training labels, but new languages, tools, and data scopes in production need fresh coverage so the labels remain relevant.

FORC uses a meta-model to predict how candidate models will perform on an input, then selects models under cost and budget constraints [7](#ref-7-7). For a request batch, the objective may be to maximize overall performance within a fixed budget or minimize cost while completing all inputs. Before adoption, determine whether the constraint applies to the batch or each task and compare it with the application’s ledger.

When reviewing routing research, record the model combinations, task set, prompts, and billing assumptions first. Then examine the router’s signals and threshold selection. Re-measure quality and cost after replacing endpoints.

FrugalGPT examines cascades and cost configurations; RouteLLM learns model selection from preference data. The former helps analyze call order and stopping thresholds; the latter helps analyze training labels and routing quality. Both need reevaluation on application-specific data.

Quality labels may come from gold answers, human preferences, model judges, or execution outcomes. Use preference judgments for response style; evaluate tool actions against business constraints and external results. The router’s labels should match the service objective.

When a paper reports average quality, inspect task slices and failure examples. Many easy tasks can mask a few high-impact errors. Keep critical constraints as independent checks in production rather than collapsing everything into one score. Errors in the verifier can also shift the boundary learned by a router.

Learning-based routers require training data, threshold selection, and adaptation to changes in distribution. Early in a project, implement capability filtering, rule-based routing, and explicit stop paths. Train a quality selector only after enough task records have accumulated.

Document gaps in the published evidence. Check coverage of new languages, compatibility with new tool protocols, data policy requirements, and whether long tasks fall outside the tested range. If the evidence is missing, use a restricted path. A result reported in a paper does not verify the whole application.

Use the capability table to rule out incompatible calls, the call tree to calculate each path’s cost, and the deadline to decide whether another request can start. Record model quality and provider latency in separate measurement reports.

Compare three simple baselines first: a fixed approved endpoint, static routing by clear task categories, and a validated cascade. Use the same task set, delivery criteria, and complete cost accounting for all three. Learning-based routing is useful only if its gains over these baselines justify its maintenance costs. Simpler strategies also offer fewer paths, easier fault localization, and clear rollback targets, making them suitable for low-volume services or sparse quality labels.

Split data by business object. If near-duplicate tickets from one customer appear in both training and final evaluation, a router may memorize wording; changing only the order ID does not create a new condition. Group by source, time, or task family and evaluate each group’s model combinations. Until new tools or languages are tested, restrict routing scope. Make rollout decisions for specific task types so the scope can expand gradually.

Identify the kinds of tasks both models fail. If S and L use the same expired document, selecting between them cannot restore the right facts. Route such tasks to evidence retrieval, clarification, or human review rather than adding model switches. Routing allocates resources among approved endpoints. It cannot repair missing evidence or grant authorization. The review should identify which failures can be fixed by changing endpoints and which require changing the call chain.

The best strategy in a study is also limited by the information available at decision time. Before a call, routing sees input features; after a call, a cascade can use the first candidate and verifier feedback; retrospective analysis can use gold labels. Mark when each decision occurs. A strategy that uses post-call scores cannot count only the selected model’s cost: generating and evaluating those scores also costs resources.

For long tasks, local routing must coordinate with the global budget. A ten-step task may allow up to 7 units per step while the parent has only 30 units total; each step can be locally valid while the whole task is not. The parent allocates stage budgets based on remaining objectives, and child steps report actual usage and unfinished work. Recheck the global deadline and budget before each new step. Do not omit required high-risk verification to save resources for later generation; reduce scope or stop when resources are insufficient.

An adoption decision should be reconstructable as an execution path: what the request required, why B was excluded, why S was tried first, which check triggered L, where verification cost was charged, and why the task ended. Scoring functions can stay internal, while contracts, events, and costs remain explainable. After model combinations change, the same tasks and ledger can be used to revalidate the decision.

Online routing also changes which labels are observed. If rules send only the hardest tasks to L, L’s observed average accuracy may be lower than S’s, even though they saw different tasks. Offline paired evaluation runs both on the same synthetic tasks for a fairer comparison. Online, analyze by task slice and retain the routing conditions. Do not infer which endpoint is generally stronger from averages over differently selected traffic.

Offline counterfactual replay and live shadow or canary tests therefore fill complementary roles. Offline replay over frozen inputs and paired endpoint logs validates candidate filtering, cascade cost formulas, and threshold sensitivity at zero production risk, whereas controlled shadow and canary runs complement production telemetry and load tests for observing multi-tenant quota contention, live rate-limit retry rates, queueing variance, and cache hit ratios.

Review decisions near the threshold. For tasks just below and just above it, check whether actual quality, escalation cost, and latency differ as expected. If the model merely sounds more confident without becoming more accurate, the threshold may be sensitive to writing style. Human review of boundary cases and business labels can realign routing signals with the objective. Store score definitions and versions in the registry and reevaluate thresholds after updates.

A maintainable routing policy also defines stop conditions. Return distinct statuses when a new task type lacks quality evidence, all candidates are incompatible, resources are insufficient, or verification is inconclusive. Record stopping as an independent control outcome; charge calls already made, but do not count incomplete tasks as successful. If the business must continue, establish a new handling agreement through more evidence, approved budget, or human takeover while retaining the original task link.

Adoption reviews should also account for how pre-call routing and post-call cascades behave under multi-tenant load. Pre-call routing assigns each request once and does not amplify traffic into the stronger model tier when a verifier drifts, but it depends on predictive accuracy. Post-call cascades observe candidate outputs and verification signals, yet degradation in S or the verifier can spill overload into shared L pools. Before deployment, three checks belong together: failover respects mandatory constraints and selects only feasible paths, cascade cost and residual error stay within limits under observed retry rates, and automated downstream consumers reject unauthorized degraded outputs.

## Chapter Summary

Endpoint contracts determine where a request may go. Path comparisons allocate resources within those limits. Initial routing uses predictions, escalation uses observed quality signals and failover uses service state. A task ledger includes first attempts, failures, verification and retries, distinguishing cost per arrival from cost per successful delivery. Changes in task mix, load or contract version warrant a fresh assessment of feasibility and of the quality, cost and latency frontier.

## References

<a id="ref-7-1"></a>

[1] Chen L, Zaharia M, Zou J (2024) [FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance](https://openreview.net/forum?id=cSimKw5p6R). Transactions on Machine Learning Research.

<a id="ref-7-2"></a>

[2] Ong I, Almahairi A, Wu V, Chiang W L, Wu T, Gonzalez J E, Kadous M, Stoica I (2025) [RouteLLM: Learning to Route LLMs from Preference Data](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5503a7c69d48a2f86fc00b3dc09de686-Abstract-Conference.html). ICLR 2025.

<a id="ref-7-3"></a>

[3] Ulrich M (2016) [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/). Site Reliability Engineering, Chapter 22.

<a id="ref-7-4"></a>

[4] Brooker M (2019) [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/). Accessed 2 December 2026.

<a id="ref-7-5"></a>

[5] Ding D, Mallick A, Wang C, Sim R, Mukherjee S, Ruhle V, Lakshmanan L V S, Awadallah A H (2024) [Hybrid LLM: Cost-Efficient and Quality-Aware Query Routing](https://arxiv.org/abs/2404.14618). ICLR 2024. arXiv:2404.14618.

<a id="ref-7-6"></a>

[6] Shnitzer T, Ou A, Silva M, Soule K, Sun Y, Solomon J, Thompson N, Yurochkin M (2023) [Large Language Model Routing with Benchmark Datasets](https://arxiv.org/abs/2309.15789). arXiv:2309.15789.

<a id="ref-7-7"></a>

[7] Šakota M, Peyrard M, West R (2024) [Fly-Swat or Cannon? Cost-Effective Language Model Choice via Meta-Modeling](https://arxiv.org/abs/2308.06077). Proceedings of WSDM 2024. DOI:10.1145/3616855.3635825.

<a id="ref-7-8"></a>

[8] Sculley D, Holt G, Golovin D, et al. (2015) [Hidden Technical Debt in Machine Learning Systems](https://papers.neurips.cc/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html). Advances in Neural Information Processing Systems, 28:2503–2511.

<a id="ref-7-9"></a>

[9] Dean J, Barroso L A (2013) [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/). Communications of the ACM, 56(2):74–80. DOI:10.1145/2408776.2408794.

<a id="ref-7-10"></a>

[10] Nottingham M, Wilde E, Dalal S (2023) [Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457.html). RFC 9457. DOI:10.17487/RFC9457.
