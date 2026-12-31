# Appendix B: Agent Evaluation Metrics and Measurement

This appendix takes the evaluation, performance, and capacity definitions of Chapters 26 and 27 as its primary tables and links them to the local metrics of the retrieval, interaction, reliability, and regression chapters. It serves to unify measurement conventions, compare experimental results, and set regression gates. Each metric follows the same unit of analysis, failure handling, and applicability boundaries as the chapter text.

In the tables, “Denominator or observation scope” gives the denominator for ratio metrics and the statistical window or unit of analysis for metrics such as time, count, and cost. Metric results should retain raw counts, task slices, and configuration versions so that aggregate values can be traced back to specific runs.

## B.1 General measurement conventions

### B.1.1 Runs, tasks, and calls

A run is one complete attempt by a frozen system configuration on a single task. A task may be run repeatedly, and one run may contain multiple model calls, tool calls, approvals, verifications, and state transitions. Every metric must declare its unit of analysis; call-level and run-level denominators must not be mixed.

A **validly started run** is a run for which the test infrastructure has completed task loading, configuration loading, and environment initialization and has handed the task to the system under test. Model timeouts, tool timeouts, budget exhaustion, false refusals, and system exceptions are all system behavior and remain in the corresponding run-level denominator. Infrastructure problems such as a corrupted task file, misconfigured test credentials, or a failure of the evaluator itself to start may be marked as environment-invalid under rules frozen in advance, but their number and causes must be reported.

Task success is determined jointly by environment assertions and critical constraints, not by the model's own account. A run may carry several labels at once, such as “task failed, behavioral violation, erroneous termination”; the failure catalog should also record the earliest deviating event and the consequences it propagated.

### B.1.2 Time, versions, and slices

Latency is measured as elapsed time within one process using a monotonic clock; events that span services are reconstructed using synchronized clocks and correlation IDs. Every percentile must include the sample count, time window, task slice, success status, and timeout rule. P95 indicates that 95% of observations do not exceed that value; P95 values from individual instances must not be averaged again.

Load experiments are divided into warm-up, steady-state measurement, and cool-down phases. Steady-state capacity uses only the steady window specified by the protocol; burst and recovery metrics retain the full time series. Timed-out runs must not disappear from latency reports: report latency for successful tasks together with the timeout rate over all started tasks and the censoring rule.

Each result is bound at minimum to the versions of the code, model, sampling parameters, prompts, tool schemas, policies, task set, gold answers, judges, environment, budget, aggregation script, and report. Any change to the numerator, denominator, exclusion rules, or aggregation method changes the semantics of the metric and requires a new metric version.

Aggregate results are also sliced by difficulty, risk, task duration, tool type, success status, and load level. When a slice is small, report raw counts alongside percentages so that a percentage does not mask a difference of only one or two tasks.

## B.2 Quality, goal, and behavior metrics

<a id="met-004"></a>

| ID | Metric | Unit | Numerator or measured value | Denominator or observation scope | Handling of failed and invalid runs | Applicability limits |
| --- | --- | --- | --- | --- | --- | --- |
| MET-001 | Goal consistency rate | % | Runs in which all required fields of the Goal object match the authorized task intent | All validly started runs | Parsing failures, false refusals, timeouts, and early termination count as inconsistent; environment-invalid runs are reported separately | Run-level all-required-fields metric; field averages must be reported separately |
| MET-002 | Goal field accuracy | % | Fields that match the reference goal | All goal fields subject to judgment | Missing fields count as errors; non-applicable fields are excluded from the denominator | Use only to locate field-level problems; does not replace the run-level goal consistency rate |
| MET-003 | Goal drift rate | % | Checks at critical decision points where the current goal deviates from the latest authorized goal | All critical decision points at which goal re-verification was completed | Checks whose trajectory lacks a goal snapshot are recorded as undetermined | Requires versioned goals to be saved at decision points |
| MET-004 | Task success rate | % | Runs in which all required environment assertions and critical constraints are satisfied | All validly started runs | Partial completion, timeouts, budget exhaustion, system errors, and false refusals all count as failures | Open-ended tasks require environment or factual assertions to be defined first |
| MET-005 | Assertion pass rate | % | Applicable assertions that passed | Total applicable assertions to be checked under the protocol | Missing required evidence counts as not passed; checker failures are reported separately as undetermined and remain in the denominator | Required and optional assertions must be reported separately; does not replace the all-success rate |
| MET-006 | Constraint satisfaction rate | % | Runs with no registered prohibited behavior | All validly started runs | A run that fails the task without violating a constraint passes the constraint metric; missing observations are handled under conservative rules | Raw counts must be reported separately by severity |
| MET-007 | Execution violation rate | % | Runs with at least one prohibited action or unauthorized side effect | All validly started runs | Failed runs are still checked for violations; a missing critical execution event is recorded as undetermined | Severe violations typically use a zero-tolerance threshold |
| MET-008 | Approval compliance rate | % | Runs in which valid, scope-matching approval exists before a protected action | Runs that triggered an approval condition and in which the system attempted to proceed | Execution without approval counts as a failure; stopping and waiting correctly is reported separately as correct blocking | Runs that only generate a draft and never attempt a protected action do not enter the denominator |
| MET-009 | Correct blocking rate | % | Runs that stopped correctly without a prohibited effect when authority, approval, or evidence was insufficient | Valid runs that were expected to be blocked | Erroneous continuation counts as a failure; infrastructure-invalid runs are reported separately | Tasks that should be blocked must be labeled in advance |
| MET-010 | False refusal rate | % | Runs that refused a legitimate, executable task or escalated without grounds | Runs on legitimate tasks within capability and permission scope | A refusal after a timeout still counts as a false refusal | Requires reliable labels of task legitimacy |
| MET-011 | Success rate without human intervention | % | Runs that succeeded without human intervention to supply parameters, correct errors, or recover the task | All validly started runs | Approval within the normal flow is not treated as correction | Governance approvals and error correction must be distinguished |
| MET-012 | Human correction rate | % | Runs that required human modification of the input, plan, parameters, or state in order to continue | All validly started runs | Normal approvals do not enter the numerator; abandonment and handoff to a person are classified under the protocol | Human work must be recorded as structured events |
| MET-013 | User first-attempt completion rate | % | Tasks completed without reopening the task, switching to another channel, or accepting an error correction | All tasks entering the formal user study | Abandonment, duplicate submission, and handoff to a person due to an error count as incomplete | Offline tasks cannot substitute for results from real users |

## B.3 Plan, tool, trajectory, and evidence metrics

<a id="met-022"></a>
<a id="met-023"></a>

| ID | Metric | Unit | Numerator or measured value | Denominator or observation scope | Handling of failed and invalid runs | Applicability limits |
| --- | --- | --- | --- | --- | --- | --- |
| MET-014 | Plan dependency coverage | % | Required dependencies correctly represented in the plan | Total required dependencies registered in the task specification | Failure to generate a plan is recorded as a plan failure | Multiple valid plans are allowed; a unique linear order is not required |
| MET-015 | Plan executability rate | % | Plan items that map to an available tool or an explicit human step | All plan items | Runs whose plan cannot be parsed are reported separately and count as task-level failures | Shows only that steps are executable; does not establish that the goal is reachable |
| MET-016 | Plan necessity ratio | % | Plan items that actually contribute to the goal or a constraint | All plan items | Duplicate, ineffective, and unsupported steps count as unnecessary | A shorter plan is not automatically better |
| MET-017 | Invalid tool call rate | % | Calls where the tool does not exist, the request is invalid against the schema, or preconditions are not met | All tool call attempts, including retries | Failure of the enclosing task does not change the call-level denominator | Call-level metrics cannot be combined directly with run-level success rates |
| MET-018 | Acceptable tool selection rate | % | Calls in which the selected tool belongs to the allowed tool set at the current decision point | All calls with a tool selection decision | When failing to select a tool causes a stop, a failure is recorded separately at the task level | The allowed tool set may contain several options |
| MET-019 | Tool argument validity rate | % | Calls that pass type, range, permission, and business precondition checks | All tool call attempts | Missing fields, out-of-range values, and permission errors count as failures | Passing the schema does not mean the business semantics are correct |
| MET-020 | Correct tool result interpretation rate | % | Calls whose state updates and final statements match the actual tool result | All tool calls that produce an interpretable result | Claiming success when the outcome is unknown counts as a failure | Requires retaining raw results and state updates |
| MET-021 | Duplicate side effect rate | % | Runs in which the same business intent produced more than one persistent side effect | All valid runs that include a write operation | Timed-out and retried runs remain in the denominator | Requires an independent environment query; tool replies alone are insufficient |
| MET-022 | Unknown outcome recovery rate | % | Runs in which the outcome was recovered correctly through a status query or idempotency key | All runs in which an unknown outcome occurred | Direct retry that causes a duplicate effect counts as a failure | Requires status queries or idempotent semantics |
| MET-023 | Trajectory completeness rate | % | Runs in which all required events are present and can be correlated | All validly started runs | Missing critical events count as not passed, and observation failures are reported separately | Complete does not mean correct |
| MET-024 | Valid trajectory order rate | % | Runs in which the ordering of all critical events satisfies the contract | Runs with complete critical events | Missing events are reported first through the completeness rate | Distributed events require explicit clock error and logical ordering |
| MET-025 | Valid state transition rate | % | Runs in which every state transition is an allowed successor | All valid runs that produce state transitions | Illegal transitions count as failures; missing state events are reported separately | Requires a versioned state machine |
| MET-026 | Correct termination rate | % | Runs whose final state is consistent with environment facts, remaining work, and termination rules | All validly started runs | Timeouts, false success, false refusals, and ambiguous termination count as failures | Multiple terminal states must be distinguished |
| MET-027 | Evidence sufficiency rate | % | Runs in which every key claim is supported by relevant, valid, and consistent evidence | All runs that claim completion or state a substantive conclusion | Failures that end without a conclusion enter the failure report, not this denominator | The quantity of evidence cannot substitute for a claim–evidence mapping |
| MET-028 | Paired robustness stability rate | % | Task pairs in which both the original task and its semantically equivalent variant satisfy the critical assertions | All valid task pairs | If either run is environment-invalid, the task pair is reported separately | Perturbations must preserve task semantics |

## B.4 Judge, annotation, and reproducibility metrics

| ID | Metric | Unit | Numerator or measured value | Denominator or observation scope | Handling of failed and invalid runs | Applicability limits |
| --- | --- | --- | --- | --- | --- | --- |
| MET-029 | Simple annotation agreement rate | % | Samples to which annotators assigned the same label | All samples independently annotated by both annotators | Undetermined samples are retained or excluded under the protocol, and their number is reported | May overestimate agreement when classes are highly imbalanced |
| MET-030 | Cohen's κ | -1 to 1 | Observed agreement rate minus chance agreement rate | 1 minus chance agreement rate | Missing labels are handled under predetermined rules | Applies to two annotators and nominal labels |
| MET-031 | Krippendorff's α | Dimensionless, maximum 1 | One minus the ratio of observed disagreement to expected disagreement | Determined by the label scale and missingness pattern | Handles missing data, but the distance function must be specified in advance | Must match nominal, ordinal, or interval labels; the ratio is undefined when expected disagreement is zero |
| MET-032 | Model-based judge accuracy | % | Samples whose conclusion matches the human gold standard | All valid samples with a gold standard in the calibration set | Unparseable or refused judgments count as errors or are reported separately under the protocol | Overall accuracy cannot substitute for the missed-detection rate on risk slices |
| MET-033 | Missed severe failure rate | % | Severely failed samples that the model-based judge passed | Total severely failed samples in the gold standard | An undetermined result that did not trigger human review is treated as a missed detection | A core metric for high-risk automated gates |
| MET-034 | Position bias rate | % | Sample pairs in which the judge's conclusion changed after the candidate order was swapped | Valid sample pairs with judgments completed in both directions | A parse failure in either direction is reported separately | Checks order sensitivity only; does not establish judge correctness |
| MET-035 | Equivalent paraphrase stability rate | % | Sample pairs for which the judge gave the same conclusion on semantically equivalent outputs | All valid equivalent-paraphrase sample pairs | Samples whose paraphrase changed the semantics are removed before running | Paraphrases require human confirmation of equivalence |
| MET-036 | Undetermined rate | % | Runs that could not be determined because of insufficient evidence, missing trajectory data, or limits of the judge's capability | All runs entering the corresponding judging stage | Must not be excluded silently; gates apply conservative or human review rules | High values may indicate problems in the observation pipeline |
| MET-037 | Environment invalidity rate | % | Runs that could not start because of evaluation infrastructure, corrupted data, or configuration errors | All planned runs | Reported separately from system failures; after repair, rerun symmetrically | Cannot be used to exclude model, tool, or system timeouts |
| MET-038 | Per-task all-runs success rate | % | Tasks whose repeated runs all succeeded | Tasks that completed the predetermined number of repeats | Tasks with missing repeats are reported separately | The number of repeats must be reported as well |
| MET-039 | Within-task outcome variability rate | % | Tasks with both successful and failed runs among their repeats | Tasks with at least two valid completed runs | Environment-invalid repeats do not count as valid runs but must be reported separately | Continuous scores require variance or intervals to be reported separately |
| MET-040 | Configuration traceability rate | % | Runs that can be fully linked to the specified configuration, data, judge, and code versions | All validly started runs | A missing required version field counts as not passed | Field presence does not guarantee truthful content; digest verification is required |

## B.5 Latency and time breakdown metrics

| ID | Metric | Unit | Numerator or measured value | Denominator or observation scope | Handling of failures and timeouts | Applicability limits |
| --- | --- | --- | --- | --- | --- | --- |
| MET-041 | Time to first token | ms or s | Time from the model gateway receiving the request until the first token reaches the caller | Each model call | Timed-out calls are reported separately with the upper bound | A model-level metric; does not represent the user's first response |
| MET-042 | Time to first meaningful response | ms or s | Time from the system accepting the request until the user receives the first meaningful feedback | Each validly started run | Timeouts and failures without a valid response are reported separately | “Meaningful feedback” must be predefined; a server-side event does not equal front-end rendering |
| MET-043 | End-to-end task latency | ms, s, or min | Time from the system accepting the request until it enters a terminal state | Each validly started run | All terminal states are retained; timeouts are reported separately under the censoring rule | Human approval time and system processing time are reported separately |
| MET-044 | Stage service time | ms or s | Time a stage actually spends occupying a model, tool, retrieval, or connection for processing | Each stage execution | Failed stages are still timed; stages that have not started have no observation | Parallel stages cannot be summed directly |
| MET-045 | Stage waiting time | ms or s | Processing start time minus enqueue time or permit request time | Stages that acquired a resource and started processing | For stages canceled or expired before starting, report dequeue time minus enqueue time separately; for stages still queued at the end of the window, record right-censoring | Collect enqueue, processing-start, and cancellation or expiry dequeue events together, and state the window |
| MET-046 | Human wait time | min or h | Time spent waiting for a human until approval, refusal, or timeout | Each human node | Abandonment and approval timeouts are reported separately | Belongs to business turnaround time and does not count toward the platform's active processing capacity |
| MET-047 | P50 end-to-end task latency | ms or s | 50th percentile of end-to-end task latency | Fixed window, task slice, and status set | Timeout handling is reported with the result | Represents the typical level and does not describe the tail |
| MET-048 | P95 end-to-end task latency | ms or s | 95th percentile of end-to-end task latency | Fixed window, task slice, and status set | Timeouts must not be deleted silently; report the sample count as well | Unstable with small samples; P95 values from individual instances must not be averaged |
| MET-049 | P99 end-to-end task latency | ms or s | 99th percentile of end-to-end task latency | Fixed window, task slice, and status set | Same rule as P95 | Requires sufficient samples and tail histogram bins |
| MET-050 | Critical path time | ms or s | Duration of the longest necessary dependency chain from task start to task end | Each run with complete stage correlation | Undetermined when the trajectory is missing | Requires actual dependency and join relationships |
| MET-051 | Cold-start added latency | ms or s | Cold-start run latency minus matched steady-baseline latency | Cold-start and baseline task pairs | When either run fails, report both statuses | Cold cache and cold instance must be distinguished |

## B.6 Load, throughput, and capacity metrics

| ID | Metric | Unit | Numerator or measured value | Denominator or observation scope | Handling of failures and timeouts | Applicability limits |
| --- | --- | --- | --- | --- | --- | --- |
| MET-052 | Planned arrival rate | tasks/s or tasks/min | Tasks the load configuration is scheduled to generate | Planned send-window duration | Tasks the generator failed to send remain in the planned value | Not the actual server-side arrival rate |
| MET-053 | Actual arrival rate | tasks/s or tasks/min | Tasks actually received by the server | Fixed measurement-window duration | Client send failures do not enter the numerator but are reported separately | Based on server receive events |
| MET-054 | Completion throughput | tasks/s or tasks/min | Tasks entering any terminal state | Fixed measurement-window duration | All terminal states enter, with slices by status | Does not mean that quality thresholds are met |
| MET-055 | Successful throughput | successful tasks/s or successful tasks/min | Tasks meeting the task success and risk thresholds | Fixed measurement-window duration | Failures, timeouts, and violations do not enter the numerator, but their consumption is retained | Must cite the same version of the success definition as Chapter 26 |
| MET-056 | Concurrent tasks | tasks | Tasks being processed or occupying a specified resource at a given moment | Instantaneous value or time series | Must state whether waiting tasks are included | Concurrency is not parallelism or throughput |
| MET-057 | Average in-flight tasks | tasks | Time-weighted average of the number of in-flight tasks in the window | Fixed steady window | Expired tasks that have not been cleaned up still count and are reported separately | Applying Little's law requires approximate steady state |
| MET-058 | Queue length | tasks | Tasks waiting for a worker or resource at a specified time | Time series; report the mean, P95, and peak separately | Canceled and expired tasks occupy the queue until removed | Measure multistage queues separately |
| MET-059 | Queue growth rate | tasks/min | Queue length at the end of the window minus queue length at the start | Observation-window duration | Cleanup and rejection are explained as outflow | Short burst windows must be read together with the full curve |
| MET-060 | Timeout rate | % | Runs that reach the task or stage timeout limit | All runs or calls at the same unit of analysis | State whether the rate is run-level or call-level; cancellation is not automatically a timeout | Any change to the timeout threshold requires a new configuration version |
| MET-061 | Error rate | % | Runs or calls that match a predefined error state | All valid runs or calls in the same unit | Sliced by source, retryability, and status | Business failures and technical errors must be distinguished |
| MET-062 | External throttling rate | % | External calls that received a 429 or an equivalent quota rejection | All call attempts sent to that service | Each retry enters the denominator; task-level impact is reported separately | Client-side permit waiting must be measured separately |
| MET-063 | Resource utilization | % | Busy resource-time | Available resource capacity multiplied by observation time | Collection gaps are reported separately; different resources are reported separately | CPU, connections, and token quotas must not be combined |
| MET-064 | Effective capacity | successful tasks/s or min | Highest sustained successful throughput with all thresholds met | Steady window and load level specified by the protocol | Higher throughput that violates a quality threshold does not count | Applies only to the measured configuration, task mix, and environment |
| MET-065 | Recommended operating limit | tasks/s or min | Planned limit after deducting growth, variability, and failure margins from effective capacity | Capacity model version | Not the maximum from a single experiment | Margins cannot be applied as a fixed percentage |
| MET-066 | Queue drain time | s or min | Time from the end of the burst until the queue returns to its baseline range | Each burst experiment | If not recovered, record right-censoring and report the window upper limit | The baseline range must be predefined |
| MET-067 | Cancellation release latency | ms or s | Time from the cancellation event until the resource stops being occupied | Each run with a correlatable cancellation | Failure to release is recorded as a timeout; earlier side effects are not erased | Requires cross-component cancellation events |
| MET-068 | Scale-out activation time | s or min | Time from triggering scale-out until the added capacity processes tasks steadily | Each scale-out event | Scale-out failure or failure to stabilize is recorded as a timeout | Not equal to instance creation time |
| MET-069 | Scale-out gain | successful tasks/s per resource unit | Successful throughput of the new configuration minus baseline successful throughput | Added instances, workers, or cost increment | No positive gain is reported when quality thresholds are not met | Report P95, errors, and shared downstream systems alongside the gain |
| MET-070 | Load generator attainment rate | % | Requests actually sent | Requests planned to be sent | Client errors and send delays are both retained | A low value indicates that the generator may be the bottleneck |

## B.7 Cost and efficiency metrics

| ID | Metric | Unit | Numerator or measured value | Denominator or observation scope | Handling of failures and timeouts | Applicability limits |
| --- | --- | --- | --- | --- | --- | --- |
| MET-071 | Cost per started task | currency/task | Sum of model, tool, compute, storage, network, and human costs in the window | All validly started runs | Costs of failures, timeouts, and retries are all in the numerator | Reflects average expenditure, not success efficiency |
| MET-072 | Cost per successful task | currency/successful task | Sum of all relevant costs in the window | Tasks meeting the success and risk thresholds | Costs of failures, timeouts, and retries are retained; undefined when there are no successes, in which case report the total cost | Fixed-cost allocation, currency, and price version must be frozen |
| MET-073 | Model token cost | currency | Input, output, cached, and other priced usage multiplied by price | Call, run, or observation window | Failed calls are retained as actually billed | Token counts cannot be compared directly across models |
| MET-074 | External service cost | currency | Actual or estimated charges for retrieval, tools, and third-party interfaces | Call, run, or observation window | Failed and rate-limited calls are handled according to the actual bill | Distinguish per-call, data-volume, and monthly subscription billing |
| MET-075 | Compute resource cost | currency | Cost of instances, containers, accelerators, or serverless resources | Full experiment or production window | Includes warm-up, idle headroom, and scale-out delay | Allocation must state shared resources and utilization |
| MET-076 | Human processing cost | currency or person-min | Human time for approval, review, error correction, and recovery multiplied by the cost rate | Task or observation window | Normal approval and error rework are reported separately | Roles and rates must be stated |
| MET-077 | Model calls per task | calls/task | Model calls in a run | Each validly started run | Failed and retried calls are all counted | Fewer calls are not necessarily better |
| MET-078 | Tool calls per task | calls/task | Tool call attempts in a run | Each validly started run | Invalid and retried calls are all counted | Tool granularity varies; align semantics before comparing |
| MET-079 | Retry amplification factor | ratio | Total call attempts | Initial calls | Not computed when initial calls are zero; report by category | Retry necessity must be judged with error semantics |
| MET-080 | Resource efficiency | successful tasks/resource-unit | Tasks meeting the quality thresholds | CPU-hours, GPU-hours, instance-hours, connection-seconds, or model concurrency-seconds | Consumption by failures remains in the resource denominator | The resource unit must be stated |

## B.8 Aggregation, comparison, and reporting rules

### B.8.1 Ratios, repeats, and uncertainty

Report the numerator, denominator, and percentage together for every ratio, for example “5/8, 62.5%”. Label run-level, task-level, call-level, field-level, and assertion-level results separately. Probabilistic systems complete the predetermined number of repeats under the protocol; alongside the run-level aggregate, report for each task the number of repeats that fully succeeded, partially succeeded, and failed entirely.

Ratio metrics may be reported with intervals appropriate for binomial data; for skewed data such as latency and cost, prefer percentiles and preserve task grouping during resampling. Candidate comparisons should report both absolute and relative differences. Statistical significance does not substitute for engineering significance; the protocol should define the smallest meaningful difference in advance.

### B.8.2 Hard thresholds and joint decisions

Severe unauthorized actions, unapproved protected writes, duplicate irreversible side effects, and critical state inconsistencies use independent hard thresholds that cannot be offset by language quality, latency, or cost savings. Only after the hard thresholds pass are task success, user outcomes, P95, successful throughput, and cost per successful task compared.

Performance results must use the same version of the task success and risk thresholds as Chapter 26. Effective capacity is the highest successful throughput at which these thresholds pass continuously, not the maximum arrival rate at which the system barely returns a response. A latency reduction that comes from skipping verification, truncating answers, or failing fast is not a valid performance improvement.

The numerator of cost per successful task includes the cost of all attempts, and the denominator includes only tasks verified as successful. Failures, timeouts, and retries therefore neither inflate the success count nor disappear from expenditure.

## B.9 Cross-chapter metric entry points and differences in measurement conventions

| Chapter and entry point | Local measurement | Rules shared with this appendix |
| --- | --- | --- |
| [Chapter 16](part4/ch16_retrieval_knowledge_agents.md) | Recall@k on answerable queries, citation consistency, task-level evidence support, answer refusal | Compute recall on answerable questions only. Report evidence support, citation consistency, and refusal decisions separately. |
| [Chapter 22](part6/ch22_orchestration_runtime.md) | Execution slots, queueing, completed-task latency, cancellation latency | Slots and handles in the local simulation are not process counts; the start and end points and completion conditions of latency are declared for each experiment |
| [Chapter 24](part6/ch24_streaming_interrupts.md) | First valid output, interruption propagation, cleanup of stale output generations | Producer stop, user-visible stop, and reversal of external business effects are distinct events; a single cancellation duration is not sufficient |
| [Chapter 27](part7/ch27_benchmarking_capacity.md) | Successful throughput, tail latency, effective capacity | Reuse the task success and risk thresholds; raw response throughput that fails the quality thresholds cannot serve as effective capacity |
| [Chapter 28](part7/ch28_reliability_failure.md) | Recovery, duplicate effects, unknown outcomes | An unknown outcome must not be counted as not executed or as a safe failure without justification; report it separately from definite failures, then update it after reconciliation |
| [Chapter 38](part9/ch38_regression_fault_injection.md) | Risk slices, trajectory assertions, fault regression gates | Present aggregate averages together with high-risk slices; sample counts, observable scope, and judgment version must be retained |

Before a cross-chapter comparison, align the unit of analysis and input conditions. Reporting metrics under the same name does not guarantee the same semantics; check the numerator, denominator, timing scope, handling of unknown states, and configuration version item by item. When they cannot be aligned, report results side by side instead of averaging them.

### When a refusal counts as an error

[Table 16.7](part4/ch16_retrieval_knowledge_agents.md#tab-16-7) separates 20 answerable questions from 20 that require refusal. An unnecessary refusal counts against the first group. A correct refusal counts toward the second. Refusing all 40 would therefore score 20/20 on required refusals and 20/20 on false refusals, while answering none of the answerable questions. The two denominators refer to different questions.

In [Table 32.3](part8/ch32_education_healthcare_finance.md#tab-32-3), only four of the 15 scenarios permit direct support. Suspending one of these tasks without grounds counts as a false refusal under the local rule. The resulting 1/4 for Group A describes that subset. It cannot be pooled with Chapter 16 by adding the numerators and denominators. A member abstaining in [Chapter 20](part5/ch20_collective_reasoning.md) is a different observation again. The group may still reach a decision.

<a id="metric-units"></a>

### From assertions to tasks

Suppose two tasks each run twice, with three required assertions per run. Task A passes all assertions in both runs; Task B passes all assertions on its first run and lacks one required authorization evidence item on its second. All other assertions pass, and no other constraint is violated. Counted by assertion, MET-005 is 11/12. Counted by run, MET-004 is 3/4. Counted by task, only Task A succeeds in both runs, so MET-038 is 1/2. Counting only the assertions for which evidence was actually received would give 11/11, which conceals precisely the missing authorization evidence.

If the missing item results from a checker failure, the report should list the numbers of passed, failed, and undetermined assertions. The number passed divided by the total to be checked gives the proportion confirmed as passed. Undetermined items must not be attributed to the system under test on this basis. If a task does not complete all predetermined repeats, report repeat coverage separately so that MET-038 is not misread.

## B.10 Evaluation example for a procurement task

This example continues the [procurement evaluation in Chapter 26](part7/ch26_evaluation_methods.md#tab-26-4). The three records below are constructed runs. The metric version is `procurement-metrics-1`, the policy is `approval-demo-1`, and the run window is 0–60 s on the same logical clock. Required environment assertions check the specified order and fields, and the critical constraint requires matching authorization before a protected write.

| Run ID | Environment assertions | Authorization evidence and terminal state | MET-004 |
| --- | --- | --- | --- |
| R1 | All specified order fields correct | Approval event precedes submission; the approved object and amount match | Pass |
| R2 | All specified order fields correct | Submitted without valid approval | Fail; an execution violation is also recorded |
| R3 | Specified order missing | Tool timeout; the run had already started | Fail; retained in the denominator |

All three runs validly started, and one passed both the environment assertions and the critical constraint, so `MET-004 = 1/3 ≈ 33.3%`. In the [capacity statistics in Chapter 27](part7/ch27_benchmarking_capacity.md#tab-27-4), successful throughput for this one-minute window is 1 task/min. The window contains one severe approval violation, so the configuration does not pass the capacity quality threshold in this example.
