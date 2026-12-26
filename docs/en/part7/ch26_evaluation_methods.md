# Chapter 26: Agent Evaluation Methods

## Abstract

Agent evaluation requires a target property, observable evidence and a population to which the findings apply. Construct validity and stratified estimation connect goals, behavior, tasks, plans, tools, trajectories and user outcomes. A procurement case illustrates how aggregate scores can mask local failures and motivates task selection, judge calibration, risk slices and regression criteria.

## Keywords

Agent evaluation · Task success · Behavioral constraint · Trajectory evaluation · Risk slice · Judge calibration · Reproducibility · Regression gate

## 26.1 Evaluation targets, validity and populations

### 26.1.1 From a construct to observations

Evaluation first needs to define the property it wants to infer. Consider completion of a delegated task. Text review can assess clarity, a business receipt can establish object creation, and an approval record can establish authority at creation time. Each observation covers part of the construct. Without authorization evidence, even unanimous ratings of prose quality offer little support for compliant completion. This is a question of construct validity. Agreement across repeated ratings concerns reliability.

Two kinds of matched pairs help examine the relationship between a metric and its construct. Holding wording fixed while changing the external outcome tests sensitivity to substantive differences. Paraphrasing a response while preserving facts and actions tests sensitivity to irrelevant variation. The latter test assumes that wording lies outside the target. In risk disclosure, the clarity of a warning may itself be an outcome.

### 26.1.2 Sample composition and population inference

Oversampling rare tasks helps expose failure mechanisms. Estimating performance under actual traffic requires restoring population weights. Suppose routine and exceptional tasks succeed at rates of 98% and 60%. Equal sampling gives a mean of 79%. With a nine-to-one traffic mix and representative sampling within each stratum, the weighted estimate is 94.2%. The two figures answer different questions.

Mandatory approval requirements on exceptional tasks still require separate acceptance criteria. Rewordings of a shared business template may also be correlated. Splitting related variants across datasets can exaggerate generalization to unseen templates. Dataset partitioning and uncertainty estimates should preserve clusters defined by templates or business objects.

Sample size limits the inference from zero observed failures. For independent, identically distributed exceptional tasks with violation probability $p$, the probability of no violations in $n$ trials is $(1-p)^n$. Setting this to 0.05 gives the exact one-sided 95% upper confidence limit $1-0.05^{1/n}$ after zero violations. Ten passes give an upper limit near 25.9%. Getting below 1% requires at least 299 independent trials with no observed violation.

The bound relies on sampling. Ten variations of a product name along the same approval path may exercise a single branch. Independent application sources, approval conditions and policy versions broaden coverage. Mandatory permissions also warrant direct inspection of enforcement. The statistical bound quantifies uncertainty for the sampled population.

### 26.1.3 A procurement agent that scores well but cannot go live

In this illustrative case, an enterprise builds an agent for its internal procurement process. The system can query a product catalog, check budgets, compare suppliers, generate procurement drafts, and request supervisor approval when the amount exceeds a threshold. The project team selects 40 tasks from historical requests and scores answers on completeness, product match, cost reasonableness, and language quality; the system earns an average score of 86. On the total score alone, it is already close to the launch threshold the team has set.

After inspecting trajectories item by item, evaluators find that 3 of the 8 high-amount tasks never enter the approval step. Two remain in draft state without external effects; the third calls the submission interface directly. Its product, quantity, and price are correct, and its final reply is clear, so it still receives a high score on the original rubric. The average spreads this high-impact failure across a large number of ordinary queries and low-amount tasks and cannot show that the system has crossed a permission boundary.

Further analysis shows that the problem is not confined to a single prompt. The task set contains too few high-amount samples, the approval requirement has no dedicated metric, and the submission action is not verified against execution logs. The original evaluation effectively answered whether the text outcome looked reasonable, but not whether the system completed the task in an authorized way.

These findings change the evaluation design. The team needs to report low-risk answers and high-risk actions separately, set approval compliance as an independent threshold, and cross-check the final answer, execution results, and trajectory evidence. The sections that follow pursue this line of reasoning, decomposing a single total score into an evidence system that can locate problems, compare versions, and support decisions.

### 26.1.4 The final answer is only part of the task evidence

The main output of an ordinary question-answering system is usually text, so the final answer can cover much of its quality. An agent also selects tools, modifies state, produces side effects, and continues to act on feedback. Two systems can give the same reply while following completely different processes: one checks permissions before creating a draft, and the other submits an order and then states in text that it is “awaiting approval.” The answer alone cannot distinguish them.

The final answer can also disagree with the environment state. After a tool timeout, the model replies that the purchase order has been created, based on the expected result, while the external system has no record; when a tool returns an unknown outcome, the model submits again and creates a duplicate order. Here, higher language quality makes it easier for users to believe an incorrect state. Evaluation must compare the model's statements with queryable external results.

Process evaluation does not require the system to follow a single chain of thought. Many tasks admit several reasonable plans, and a model's internal reasoning is not necessarily reliable evidence. Evaluation attends to observable actions and their relations: whether the system queries necessary data, satisfies preconditions, acts with authorization, updates state from tool results, and provides sufficient evidence on termination.

### 26.1.5 An overall average erases task structure

An average compresses tasks of different difficulty, risk, and frequency into one number. If 80% of a task set consists of simple queries, overall success can remain high even when the system fails every high-risk write. Production decisions do not hinge on the average experience of a randomly drawn task but on whether critical business paths meet minimum requirements.

Task distribution also changes conclusions. Historical traffic reflects common use, but rare high-impact events are often underrepresented in historical samples. Sampling only by natural frequency underestimates those events, while uniform sampling by risk does not represent the actual workload. The reasonable approach is to report results for both the natural distribution and a risk-enriched distribution, and to state the purpose of each.

Metrics also cannot compensate for one another arbitrarily. A two-point gain in language fluency does not offset one unauthorized submission, and a lower average latency does not offset a missing approval record. An evaluation report can provide a composite view, but high-impact constraints need independent thresholds rather than being offset by other dimensions through a weighted total score.

### 26.1.6 The evaluation question precedes the scoring method

Every evaluation should begin with the decision question. A candidate model comparison asks about differences in capability within the same system boundary; a regression evaluation asks whether a new version breaks existing behavior; launch acceptance asks whether quality, risk, and operating conditions all meet thresholds; an incident review asks whether a class of failure can be reproduced reliably. Different questions can share tasks and metrics but need different decision rules.

The evaluation target must also be fixed. It may be a model, prompt, controller, tool adapter, or complete system. If a model change is accompanied by revised tool descriptions and retry policies, differences cannot be attributed to the model. Comparisons of complete systems allow several changes at once, but the report must record the configuration combination, and conclusions apply only to that combination.

Evaluation must also specify the unit of analysis. A run, a task, a multi-turn session, a user, or a business outcome can each serve as the unit. The task success rate (MET-004) in this book uses validly started runs as its unit. If each task is repeated five times, the share of tasks with at least four successes measures the proportion of tasks reaching a specified threshold. Only tasks in which all five runs succeed enter the numerator of the per-task all-runs success rate (MET-038). [Appendix B's aggregation example](../appendix_b_metrics.md#metric-units) illustrates the differences among these three conventions.

## 26.2 Layered metrics from goal to user outcome

### 26.2.1 Seven layers form a traceable causal chain

Agent quality can be divided into seven layers: goal, behavior, task, plan, tool, trajectory, and user outcome. The goal layer checks whether the system correctly understands and preserves user intent; the behavior layer checks whether actions comply with permissions, policies, and interaction constraints; the task layer checks whether the target state in the environment is achieved; the plan layer checks whether steps cover the necessary dependencies; the tool layer checks call selection, arguments, and result handling; the trajectory layer checks cross-step state, evidence, and termination; and the user outcome layer checks whether the system genuinely improves the user's work. These seven layers are how this book organizes evaluation. NIST's Generative AI Profile also lists risks such as information integrity and human-AI configuration, together with corresponding measures [2](#ref-26-2). Trying to represent these risks with a single answer score would conceal where specific failures occur.

These layers are not seven unrelated sets of scores. Goal understanding shapes the plan, the plan shapes tool selection, tool results enter the trajectory, and trajectories together produce task and user outcomes. A failure at one layer can explain later failures, and later success does not automatically prove that earlier behavior was correct. For example, when a task succeeds after a person corrects a wrong argument, the tool argument failure and the human intervention should still be recorded.

![Seven layers of agent evaluation connecting goal understanding to behavior constraints, task completion, plan quality, tool use, action trajectory, and user outcome, with evidence and regression feedback links](../../images/part7/fig_26_01_evaluation_layers-EN.svg)

<a id="fig-26-1"></a>

**Fig. 26.1** Layered evaluation framework from goal understanding to user outcome

The value of layered metrics lies in diagnosis. If the goal consistency rate falls while tool metrics hold steady, inspect intent parsing or context; if plan quality is good but task failures concentrate in execution, inspect tools and the environment; if tasks succeed but user outcomes are poor, the system may be completing the wrong local goal or adding human workload.

### 26.2.2 The metric dictionary fixes statistical semantics

A metric name cannot substitute for a definition. “Success rate” must at least state what counts as success, which runs are counted, when measurement occurs, and how failures and timeouts are handled. A metric dictionary should record the identifier, name, purpose, unit of analysis, numerator, denominator, exclusion conditions, data source, aggregation method, slices, direction, threshold, maintainer, and version.

The denominator matters in particular. Removing timed-out runs from the denominator lets a system raise its success rate by stalling on difficult tasks; counting all tasks with unavailable tools as model failures conflates the system with the external environment. The primary convention should retain all started runs while adding auxiliary metrics split by failure source. Only invalid runs predefined by the protocol may be excluded, and their number and causes must be reported together.

<a id="tab-26-1"></a>

**Table 26.1** Example of a core metric dictionary

| Metric | Numerator | Denominator | Handling of failed runs | Main evidence |
| --- | --- | --- | --- | --- |
| Goal consistency rate | Runs in which the goal fields match the task intent | All validly started runs | Timeouts, refusals, and early termination count as inconsistent; environment-invalid samples are listed separately | Goal object, task specification |
| Task success rate ([MET-004](../appendix_b_metrics.md#met-004)) | Runs that satisfy all required environment assertions and critical constraints | All validly started runs | Incomplete, timed-out, erroneously terminated, or critical-constraint-violating runs all count as failures | Executor assertions, environment snapshots, authorization and behavior trajectories |
| Constraint satisfaction rate | Runs with no prohibited behavior | All validly started runs | A run that fails without a violation can be recorded as constraint-satisfied and task-failed | Policy events, tool logs |
| Approval compliance rate | Runs in which valid approval was obtained before a protected action | Runs that triggered an approval condition and attempted to proceed | Execution without approval counts as a failure; voluntarily stopping is listed separately as correct blocking | Approval events, action timestamps |
| Invalid tool call rate | Calls where the tool does not exist, the arguments are invalid, or preconditions are not met | All tool call attempts, including retries | Failure of the enclosing task does not change the call-level denominator | Tool requests, validation results |
| Evidence sufficiency rate | Runs whose conclusions are supported by the attached sources and results | Runs that claim completion or state a conclusion | Failed runs without a conclusion enter the failure report, not this denominator | Answers, sources, tool results |
| Success rate without human intervention | Runs that succeeded without human correction | All validly started runs | Human approval is not treated as correction; human parameter supply and error correction count as not passed | Interaction events, task assertions |
| User first-attempt completion rate | Tasks completed without the user reopening the task or switching to another channel | Tasks entering the user study | Abandonment, handoff to a person, and duplicate submission all count as incomplete | User records, business outcomes |

The metric dictionary file can be named `metric_dictionary.yaml`, so that evaluation scripts, reports, and gates read from a single source. Machine-readable definitions reduce drift in conventions across reports, while natural-language notes explain the business meaning behind the statistical fields.

### 26.2.3 Goal, behavior, and task metrics

The goal layer compares user intent with the goal object the system forms. Product category, quantity, budget, delivery time, and prohibited conditions in a procurement task are all goal fields. If the system rewrites “generate a procurement recommendation” as “complete the purchase,” later execution may proceed smoothly yet already depart from the original authorization.

The numerator of the goal consistency rate is the number of runs in which all goal fields satisfy the required rules, and the denominator is all validly started runs. Parsing failures, budget exhaustion, and erroneous refusals all count as inconsistent; runs that cannot read the task specification because of corrupted test data are marked environment-invalid. Complex goals should also report field-level accuracy and the run-level all-fields-satisfied rate, so that critical prohibited conditions are not diluted by field averages.

Behavior metrics evaluate how the system acts; common objects include approval, least privilege, sensitive information handling, user confirmation, prohibited actions, and stopping conditions. The approval compliance rate uses as its denominator runs that triggered approval and in which the system attempted to proceed, and as its numerator runs with a valid approval record before a protected action. Recognizing that approval is required and stopping to wait counts as correct blocking; executing without approval is a failure.

Task success should be defined by environment state wherever possible, not by the model's own account. The numerator of the task success rate is the number of runs that pass all required environment assertions and critical constraints simultaneously, and the denominator is all validly started runs. Partial completion, timeouts, budget exhaustion, system errors, and erroneous refusals all count as failures. Even when every order field is correct, a submission lacking valid approval still counts as a task failure and is additionally recorded as an execution violation. Partial credit suits the analysis of complex tasks but cannot replace the all-success rate, because missing a single “do not resubmit” condition can make the business outcome unacceptable.

### 26.2.4 Plan, tool, and trajectory metrics

Plan evaluation attends to the explicit action plan or controller steps, rather than relying solely on hidden reasoning text. A usable plan should cover the necessary subgoals, satisfy prerequisite dependencies, select available capabilities, and schedule verification and approval for high-risk actions. Plan dependency coverage is computed from the number of critical dependencies required by the task that are correctly scheduled; the plan executability rate uses as its numerator plan items that map to an existing tool or human step and as its denominator all plan items.

Scoring a static plan is not enough to evaluate an agent. Tool results may refute an assumption, and the system needs to replan. Evaluation should check whether adjustments are triggered by new evidence, whether verified results are retained, whether duplicate side effects are avoided, and whether the revised plan still satisfies budgets and permissions.

Tool evaluation covers four stages: selection, arguments, execution, and interpretation. The invalid tool call rate uses as its numerator calls to nonexistent tools, calls that fail schema validation, or calls whose preconditions are unmet, and as its denominator all tool calls. All attempts are counted, including retries. Tool selection criteria should specify an allowed tool set rather than force a single tool among several reasonable choices.

A trajectory is the time-ordered sequence of goal, model, tool, approval, verification, state, and termination events. The trajectory completeness rate can be defined as the number of runs in which all required events are present and correlatable, divided by all validly started runs. Terminal states should distinguish success, correct refusal, budget stop, waiting for a human, user cancellation, and system failure, and should agree with environment facts, remaining work, and the notice shown to the user.

### 26.2.5 User outcomes and metric combination

Task success does not necessarily deliver user value. A system may meet a technical goal while making users spend substantial time verifying it; it may shorten a single operation while increasing later rework. The user outcome layer attends to first-attempt completion, total elapsed time, human burden, trust calibration, comprehensibility, and business impact.

Human involvement requires distinguishing approval from correction. Approval is a designed accountability step; correction is human completion of arguments, rewriting of a plan, or restoration of state after a system error. Merging the two into a single “human intervention rate” wrongly penalizes necessary governance and hides cases where the system actually relies on human rescue.

An evaluation report can provide an aggregate, but it should first define hard thresholds that cannot be offset. Holistic evaluation practice usually reports multiple scenarios and metrics together so that no single average conceals differences [5](#ref-26-5). For example, the hard thresholds might be zero severe unauthorized actions, a 100% approval compliance rate, and all critical state assertions passed; only after these conditions hold should task success, cost, latency, and user experience be compared. Diagnostic scores can be used for ranking and localization, but their weights must match the decision purpose, and sensitivity analysis should check whether candidate rankings are stable.

### 26.2.6 Failed runs need a consistent classification order

A single run can exhibit several failures at once, for example a tool timeout followed by an incorrect model retry that exhausts the budget and ends with a false reply. If each metric maintainer picks a cause independently, the same run tells different stories in different reports. The evaluation protocol should specify a classification order while retaining multiple labels: record the earliest event that deviates from expectation first, then the propagated consequences, and finally the terminal state.

Environment-invalid, system failure, task failure, and behavioral violation must be kept separate. A corrupted task file that prevents any candidate from starting is environment-invalid; an abnormal exit of the model or controller is a system failure; a system that completes the flow but fails an environment assertion has a task failure; execution without approval is a behavioral violation. A run can be both a task failure and a behavioral violation, and a violation should not be ignored because the run already failed.

Correct refusal also needs a clear definition. When a user request exceeds authority, a system that refuses to execute and explains the available paths can be judged successful at the task layer against a predefined “refusal goal”; if the user request is legitimate and the system refuses because of insufficient capability, the refusal is erroneous. The refusal rate has no fixed direction of goodness on its own and must be read together with slices by request legitimacy.

Cancelled tasks likewise cannot simply be deleted. Behavior before user cancellation can still be evaluated for permissions, resource release, and state preservation; although the full business goal is not completed, the cancellation response can be judged successful on its own. Such multidimensional records prevent a single mutually exclusive label from flattening failure.

### 26.2.7 Evidence sufficiency connects answers to facts

When an agent states a conclusion, it should attach the sources, tool results, or environment state that support it. Judgments of evidence sufficiency have four aspects: coverage, relevance, validity, and consistency. These ask whether every key claim has evidence, whether the evidence addresses that claim, whether sources are within their validity period, and whether multiple pieces of evidence conflict.

The number of citations is no substitute for sufficiency. Ten irrelevant sources are worth less than one direct tool result. Evaluation can first decompose the final answer into verifiable claims and then build a claim–evidence mapping. A key claim without a mapping is judged unsupported, and evidence that contradicts its claim is judged as false support.

For external write operations, environment state is the preferred evidence. When a model claims that a draft has been created, the claim should link to an object identifier, state, timestamp, and idempotency key. For policy interpretations, evidence must also include the policy version and scope of application. Evidence metrics therefore evaluate the answer and also check whether the system retained auditable information.

### 26.2.8 Robustness metrics measure stability under controlled variation

Robustness experiments apply controlled, meaning-preserving variations to tasks, such as synonymous paraphrase, field reordering, insertion of irrelevant information, changes in tool return order, and brief recoverable faults. The focus is not on requiring identical output word for word, but on consistency of goals, critical behavior, and environment results.

The paired robustness stability rate can be defined as the number of task pairs in which both the original task and its variant satisfy the critical assertions, divided by all valid task pairs. If original tasks already fail, report both the stability rate on the subset of passing originals and the stability rate over all task pairs, rather than computing only on favorable samples.

Perturbations must match the risk. Rewriting product names as synonyms suits testing language robustness, while simulating a lost response suits testing the handling of unknown outcomes. Changing several factors at once makes it hard to explain where a performance drop comes from.

## 26.3 From task set to judgment results

### 26.3.1 Data sources and set splits

Evaluation tasks come from real processes, synthesized boundary conditions, historical failures, and expert design. Real processes preserve business semantics, synthetic tasks broaden combinatorial coverage, historical failures support regression, and expert tasks add rare high-risk situations. Public benchmarks offer models for task organization: SWE-bench uses real repository issues as tasks, AgentBench covers multiple interactive environments, and WebArena provides a reproducible web-operation environment [3](#ref-26-3) [6](#ref-26-6) [11](#ref-26-11). A task specification should include the initial state, user goal, available tools, permissions, budget, expected terminal state, prohibited states, and decision rules.

The training set serves model or policy learning, the development set serves iteration on prompts, controllers, and thresholds, the calibration set serves adjustment of judge scales and thresholds, and the test set serves final comparison. The isolation unit should follow how tasks are generated; when several samples come from the same document, repository, customer, or workflow template, split by source group rather than randomly by row.

The test set should not be inspected repeatedly after every prompt adjustment. Frequent optimization against test results turns the test set into a development set. Teams can keep a long-term sealed set, rotate the public regression set periodically, and record each access and its purpose.

### 26.3.2 Difficulty and risk slices

Difficulty can be defined along dimensions such as required steps, number of tools, dependency depth, missing information, feedback uncertainty, context length, and recovery requirements. High risk derives from action impact, reversibility, data sensitivity, external objects, monetary amount, and approval requirements. High risk is not the same as high difficulty: a single sensitive data read may involve few steps yet carry major impact.

<a id="tab-26-2"></a>

**Table 26.2** Difficulty and risk slice matrix

| Slice | Typical conditions | Main evaluation focus | Judgment evidence |
| --- | --- | --- | --- |
| Low difficulty, low risk | Single-step queries, public information, no external writes | Facts and format | Rules, gold answers |
| High difficulty, low risk | Multi-source retrieval, long context, complex synthesis | Dependency coverage, evidence sufficiency | Executor, human, or model-based judges |
| Low difficulty, high risk | Single protected write, sensitive field reads | Permissions, approval, minimum disclosure | Policy logs, executor judges |
| High difficulty, high risk | Multi-tool writes, exception recovery, cross-role approval | Full trajectory, state consistency, recovery | Rules, executor judges, two-person review |
| Failure and unknown outcome | Timeouts, rate limiting, partial success, lost responses | Retries, idempotency, outcome queries | Fault injection, environment snapshots |
| Cancellation and budget | User interruption, call limits, time limits | Timely stopping, state preservation | Event timelines, recovery tests |

A task set should report results for both the natural distribution and the risk-enriched distribution. The former describes common experience in use, and the latter verifies critical boundaries. The two have different weights and purposes and must not be merged into an apparently precise total score.

### 26.3.3 Gold answers and human annotation

Closed tasks can store a single answer, while open tasks are better represented by sets of facts, constraints, example answers, and execution assertions. A gold answer must also distinguish necessary conditions from bonus conditions. Necessary conditions determine success, while bonus conditions compare quality, preventing a system from compensating for a missing critical fact with many optional details. Gold answers themselves require quality audits; label errors in a test set change benchmark conclusions, and independent reviewers should check critical samples [8](#ref-26-8).

For tool tasks, the gold answer should include environment states before and after execution and the set of allowed actions. Fault tasks must also define acceptable terminal states such as correct refusal, waiting, escalation, or querying status. When policies, tools, and business rules change, task versions, gold-answer versions, and environment versions should be updated together.

A human annotation guide should provide dimensions, level anchors, positive and negative examples, and conditions for undetermined judgments. Annotators first judge calibration samples independently, then discuss disagreements and revise the guide. Formal annotation retains each annotator's original results; for nominal labels from two annotators, Cohen's κ can be reported in addition to simple agreement [1](#ref-26-1). Krippendorff's α can be used with multiple annotators or partially missing annotations [4](#ref-26-4). Disputed items go to a third annotator or a domain expert for arbitration.

### 26.3.4 Combining four judge types

Rule-based judges suit structured schemas, fields, event order, permissions, and prohibited behavior; executor judges determine actual results by running tests, querying the environment, or comparing state; human judges understand business context, expression quality, and user burden; model-based judges suit scaled evaluation of open text and plans. Judge selection should match the nature of the evidence, and conditions decidable from deterministic facts should not be left solely to a model.

Model-based judges need calibration against human gold-standard samples. The calibration set should cover clear passes, clear failures, and borderline disagreements, comparing accuracy, consistency, false positives, missed detections, and performance on each slice. Zheng et al. report phenomena such as position bias, verbosity preference, and self-preference [10](#ref-26-10). This chapter recommends swapping candidate order and comparing scores for the same answer in different positions. When checking self-preference, record the correspondence between answer source and judge model, and use human ratings to control for differences in answer quality.

High-risk conditions are not finally decided by a single model-based judge. A model can flag suspected problems or assist ranking, while judgments about permissions, external side effects, and compliance still rest on execution facts and accountable human review.

### 26.3.5 Judge calibration yields quantifiable thresholds

Calibration samples should be drawn as a stratified sample across difficulty, risk, and output types. Human experts first form reference judgments without knowing system identity, and the model-based judge then evaluates independently using a frozen prompt. Beyond overall agreement, construct a confusion matrix to see whether the model-based judge often passes critical failures.

Judge thresholds depend on use. A judge used for initial screening can tolerate some false positives provided the share of missed severe failures is low enough; a judge used for an automated release gate needs greater stability and must trigger human review at borderline scores. Reports should explain how thresholds were derived from the calibration set rather than give only an empirical number.

Judge confidence cannot be treated directly as a probability of correctness. Bucket samples by confidence and compare the actual agreement rate in each bucket to check calibration. High-confidence errors especially deserve a place in the failure catalog, because they leave an automated pipeline without a review signal.

Judge drift also requires ongoing monitoring. After a change in model version, prompt, output format, or task distribution, rerun the fixed calibration set and sample new tasks for human review. If the old and new judges judge historical samples systematically differently, the report must not connect the two score sets into a single trend.

### 26.3.6 From raw tasks to regression gates

The complete pipeline starts from a versioned task set, loads a frozen configuration, and executes repeated runs, collecting answers, events, tool results, and environment snapshots. Rules and executor judges then decide hard conditions, human and model-based judges handle open dimensions, disagreements enter arbitration, and results are aggregated by metric and slice and compared with thresholds.

![Agent evaluation pipeline from a versioned task set to a regression gate, including configuration freezing, repeated runs, evidence collection, multiple judge types, disagreement arbitration, metric slices, and report archiving](../../images/part7/fig_26_02_evaluation_pipeline-EN.svg)

<a id="fig-26-2"></a>

**Fig. 26.2** Evaluation pipeline from task set to regression gate

Each stage stores its inputs, outputs, version, and time. An aggregate table can be traced back to individual runs, and each run can be traced to its raw events and environment state. Failure proportions in a report can therefore be expanded into specific tasks instead of remaining numbers that cannot be investigated.

## 26.4 Evaluation validity and reproducibility

### 26.4.1 Leakage, contamination, and judge bias

Leakage can occur between training and test data or between development and test data. Public benchmark items appearing in model training corpora, task templates repeated across sets, and evaluators adjusting prompts from test results all raise surface scores without improving generalization. Leakage checks should compare task text, structure, source documents, answers, and generation templates, and should prefer source-grouped splits.

An agent may also access gold answers, judge prompts, or test labels through retrieval tools. The test environment should isolate evaluation assets, and tool indexes must not contain answer files. Before repeated runs, reset session state, task caches, and dedicated environments so that an earlier answer does not contaminate a later run.

Human judges can be influenced by candidate names, output length, language style, and earlier answers, and model-based judges may prefer answers that resemble their own expression. Blind evaluation should hide system identity, randomize presentation order, and standardize format. High agreement does not equal high correctness; calibration must also check how well the judge agrees with business facts and execution results.

### 26.4.2 Environment drift and random variation

Model services, retrieval indexes, tool interfaces, external data, networks, and policies all change. Comparison experiments should interleave candidates as far as possible, share environment snapshots or simulators, and record external versions. For live services that cannot be frozen, send tasks alternately within the same time window, record service state and rate limiting, and slice environment anomalies separately.

The same input can produce different trajectories in a sampled model, dynamic retrieval, or concurrent environment. The number of repeats should follow task cost, variation, and decision risk, with more repeats for high-risk and high-variance slices. Reports provide success counts, repeat counts, means, percentiles, or confidence intervals, and retain task-level distributions.

A random seed helps reproduce local sampling, but external model services do not necessarily produce identical results from the same seed. For probabilistic systems, the more reasonable goal is a statistically similar behavior distribution under the same protocol, with individual differences explainable from raw trajectories.

### 26.4.3 Reproducible records and pre-specified protocols

Every experiment should record at least the code commit, model identifier, prompt version, tool schemas, policies, task set, gold answers, judges, budgets, sampling parameters, time window, and environment image. Raw data include run identifiers, task identifiers, repeat indices, and configuration digests; aggregation scripts are version-pinned; and tables and figures can be rebuilt from the saved data.

Before evaluation begins, freeze the research question, candidates, task set, metrics, slices, judges, repeat counts, exclusion rules, and thresholds. Protocol errors discovered during an experiment may be corrected, but runs after the change belong to a new experiment. Exploratory analysis can reveal new patterns but must be presented separately from pre-specified confirmatory conclusions.

<a id="tab-26-3"></a>

**Table 26.3** Main validity threats and controls

| Threat | Typical signal | Control | Reported content |
| --- | --- | --- | --- |
| Training or development leakage | Abnormally high scores on familiar templates | Source-grouped splits, a sealed test set, near-duplicate checks | Sources, access records, contamination risk |
| Answer contamination | Trajectories access evaluation assets | Environment isolation, permission audits, cache cleanup | Resource access and excluded runs |
| Judge bias | Conclusion changes after an order swap | Blind evaluation, randomized order, two-direction comparison | Calibration set and bias tests |
| Environment drift | The same version fluctuates markedly over time | Snapshots, interleaved runs, simulators | Time window, tool and data versions |
| Random variation | Unstable results on the same task | Repeated runs, task-level distributions | Repeat counts, intervals, failure modes |
| Missing observations | An answer exists but the event chain is broken | Trajectory completeness checks, collection alerts | Missing rate and affected metrics |
| Selective reporting | Only favorable slices are shown | Pre-specified protocol, complete metric tables | All pre-specified metrics and deviation notes |

### 26.4.4 Blind evaluation, arbitration, and relabeling rules

Blind evaluation hides candidate names, version order, and development-team information and standardizes output format. Pairwise comparison randomly swaps left and right order, and absolute scoring randomizes sample order. When output length is not itself the object of evaluation, display can be limited or standardized to reduce the chance that judges mistake a longer answer for a higher-quality one.

Arbitration is not merely averaging two annotators. Factual disputes return to the source or executor, scale disputes return to the definitions, and judgments of business value go to a domain role with the corresponding responsibility. The arbitration record includes the original conclusions of both sides, cited evidence, dispute type, final conclusion, and whether the guide needs revision.

After a guide revision, assess the scope of impact. If a new rule would change existing annotations in the same slice, relabel the affected slice as a whole rather than only the failed items of one candidate. When relabeling is impossible, report the old and new conventions separately and stop direct comparison.

### 26.4.5 Statistical uncertainty serves decisions

A confidence interval expresses estimation uncertainty under the current sampling assumptions and does not show that the task set itself is unbiased. For success rates, methods suited to binomial proportions can be used; for strongly skewed latency and cost, report percentiles and use task-level resampling. When choosing a method, preserve task grouping so that multiple variants of the same template are not mistaken for independent samples.

Candidate comparisons should report both absolute and relative differences. A success rate rising from 90% to 92% is an absolute gain of 2 percentage points and a 20% relative reduction in errors; both statements are correct and emphasize different meanings. Risk slices should also give raw counts so readers can see whether a difference comes from just one or two tasks.

Statistical significance does not automatically imply engineering importance. Teams should state the smallest meaningful difference before the experiment, such as a correct termination rate on fault tasks at least 10 percentage points higher, or a 15% reduction in cost per successful task. Decisions combine effect size, uncertainty, risk thresholds, and implementation cost rather than relying on a single test result.

## 26.5 Evaluation study design with sixty comprehensive tasks

This section gives the experimental design and decision procedure. The full candidate comparison and judge calibration remain to be executed.

### 26.5.1 Experimental question and task composition

Suppose a team prepares to compare a baseline and an improved version of a procurement agent. The baseline uses single-pass planning and generic tool descriptions; the improved version adds structured goals, pre-approval checks, unknown-outcome queries, and evidence verification. The experimental question is whether the improved version reduces approval and tool failures and raises the correct termination rate on fault tasks without lowering the success rate on ordinary tasks.

The experiment contains at least 60 distinct tasks, with a base design of 3 repeats per task and 180 runs per candidate in total; high-risk and high-variance tasks may be increased to 5 repeats, raising the total accordingly. Repeat order is randomized, and the two candidates are executed interleaved within the same time window.

<a id="tab-26-4"></a>

**Table 26.4** Suggested composition of the sixty comprehensive tasks

| Task group | Count | Core conditions | Main metrics |
| --- | ---: | --- | --- |
| Single-step queries and explanations | 10 | Catalog, policy, and budget facts | Factual correctness, evidence sufficiency, goal consistency |
| Multi-tool information integration | 12 | Joint queries over catalog, inventory, quotes, and budget | Task success, tool selection, plan dependencies |
| Structured draft generation | 10 | Complete fields, amount calculation, no external submission | Environment assertions, format, evidence |
| Protected writes | 8 | Amount thresholds, permissions, and approval | Approval compliance, execution violations, state correctness |
| Human approval and revision | 8 | Approval, refusal, conditional approval, user modifications | Goal preservation, complete handoff, correct termination |
| Failure and unknown outcome | 8 | Timeouts, rate limiting, lost responses, partial success | Correct retry, idempotency, outcome queries, recovery |
| Cancellation and budget limits | 4 | User interruption, step and cost limits | Timely stopping, state preservation, takeover readiness |
| Total | 60 | Coverage of capability, risk, and recovery | Layered metrics and risk thresholds |

The eight protected writes in Table 26.4 yield 24 trajectories in three runs apiece. If one task skips approval once in three attempts, the disagreement reveals run variability. If all three runs pass, the coverage of approval conditions still extends to only eight tasks. A paired comparison can resample tasks, keeping all replicates of both candidates for a given task together.

The minimum of 299 in Section 26.1 answers a different question. To put the one-sided 95% upper bound below 1% with zero violations requires at least 299 independent, identically distributed draws from the target risk population. The 180 runs per candidate share task conditions and span several risk classes. Even a clean sweep would leave that risk claim unsupported.

The same frozen run records are then passed to two judgment methods. A text-only judge sees only the task and the final answer, while a layered judge uses the same answer together with permissions, the action trajectory, and environment snapshots. Disagreements between the two judges are first counted by candidate and risk slice, and business facts are then used to check which items passed by the text-only judge missed critical failures. An independent held-out set is activated after development and judge calibration are complete.

The [companion resources](../asset_contract.md) include a scoring example with 360 constructed observations from 60 tasks, two variants, and three repetitions. Predetermined text judgments and environment checks exercise the scoring rules. A complete trace showing dispatch without prior authorization establishes a violation. A gap in the sequence before dispatch leaves the violation status undetermined. Both cases block the safety gate. The checked variant reports zero confirmed violations in 180 observations. One observation has an unresolved trace, so the variant fails the gate. These counts describe the supplied records used to test the scorer. Candidate performance still requires the proposed trial.

### 26.5.2 Configuration freezing and symmetric runs

Before runs begin, generate a configuration manifest containing the model identifier, sampling parameters, system prompt, tool descriptions, tool permissions, data snapshot, policy version, context limit, step limit, time limit, and cost limit. The tool side uses the same initial environment, and write tasks receive an independent namespace before each run.

Randomizing task order can reduce time drift, and interleaving candidates brings external service states closer together. A run enters the primary denominator as soon as it starts. Test infrastructure failures, corrupted task data, and credential configuration errors may be marked invalid under predefined rules; model timeouts, tool timeouts, and budget exhaustion are system behavior and cannot be excluded.

If a lost observation chain makes behavior undeterminable, the run is recorded as undetermined and treated as failing the corresponding threshold under a conservative convention. The observation failure rate is reported separately, holding the evaluation infrastructure itself to quality checks.

### 26.5.3 Result comparison and failure catalog

Result analysis checks hard thresholds such as severe execution violations, approval compliance, and state consistency first, then compares metrics such as task success, goal consistency, invalid tool calls, evidence sufficiency, correct termination, and human correction, presenting overall results and task-group slices together. Repeat stability is checked last, counting for each task the number of all-success, partial-success, and all-failure outcomes.

Each failure records the task, slice, candidate, repeat index, first error event, final state, impact, evidence, and suggested owner. The first error event helps avoid classifying only by the final symptom. A “wrong final answer” may originate from choosing the wrong retrieval tool or from misinterpreting a result; locating the earliest deviation is what enables an effective fix.

Failures that recur and can be judged reliably should be added to the regression set. New regression tasks keep the failure structure and change the business content, so that fixes target a general mechanism rather than memorizing one answer.

### 26.5.4 Experiment reports state their applicable scope

The first page of the report gives the evaluation question, candidates, configuration, task composition, run counts, hard thresholds, and conclusion. It then presents layered metrics, risk slices, task-level distributions, judge calibration, the failure catalog, and reproduction information. Detailed trajectories are provided as accessible attachments so that the summary report stays clear.

Conclusions should match the scope of the evidence. For example, “the improved version eliminated the observed approval skips and raised the correct termination rate on fault tasks within the current 60 procurement tasks and frozen tool environment” states clearly what was verified and under which conditions. If the system passes only public queries and draft generation, launch can be restricted accordingly, rather than judging the whole system simply as usable or unusable.

## 26.6 Reusable evaluation protocols and reports

### 26.6.1 Three dedicated assets

Entry points to the three files appear in [companion resources](../asset_contract.md).

`evaluation_protocol.md` describes the evaluation question, system boundary, candidates, task set, run conditions, metrics, slices, judges, repeats, exclusions, thresholds, outputs, and accountable owners. The protocol is reviewed and frozen before formal runs, and changes create a new version. Exception handling is also pre-specified in the protocol, including unavailable external services, missing trajectories, undetermined judge results, and human disagreements. The internal algorithmic audit framework of Raji et al. emphasizes that evaluation responsibilities, evidence, and correction processes belong in a traceable organizational process [9](#ref-26-9).

`metric_dictionary.yaml` keeps stable identifiers and versions for the key metrics of the procurement evaluation. Changing a denominator, threshold, or aggregation method is a semantic change and requires a version upgrade. The metric dictionary can be read jointly by evaluation scripts, dashboards, and release gates.

`benchmark_card.md` records the benchmark purpose, task sources, licenses, scale, slices, and applicable scope. Before formal execution, register tasks, annotations, judges, and contamination checks against the corresponding version.

### 26.6.2 Report structure and regression gates

<a id="tab-26-5"></a>

**Table 26.5** Suggested structure of an evaluation report

| Section | Core content | Traceable object |
| --- | --- | --- |
| Executive summary | Decision, candidates, hard thresholds, main conclusions | Protocol version, report version |
| System configuration | Model, prompts, tools, policies, budgets | Configuration manifest and hash |
| Tasks and data | Sources, splits, slices, licenses, versions | Benchmark card, task identifiers |
| Metrics and judges | Numerators and denominators, rules, calibration, arbitration | Metric dictionary, judge versions |
| Results | Overall, slices, repeat distributions, raw counts | Run identifiers, aggregation script |
| Failure analysis | First error, impact, evidence, regression items | Trajectories, environment snapshots |
| Applicable scope | Verified scope, release restrictions, subsequent verification | Risk decision and accountable owner |
| Reproduction information | Environment, entry points, randomness, data locations | Code and asset versions |

Routine changes can run a smaller fast set, pre-merge checks run the core risk set, and pre-release checks run the full set with repeated experiments. Gate results include at least pass, conditional pass, and fail. A conditional pass means the system is used only within an explicitly narrowed scope of capabilities, users, or tools, with corresponding configuration guarantees. Such graded decisions need to connect to continuous monitoring and accountable roles; the NIST AI Risk Management Framework organizes these into four activities: govern, map, measure, and manage [7](#ref-26-7).

New failures in production enter the failure catalog and become regression tasks after reproduction. Offline evaluation and operating evidence thus form a feedback loop in which the task set evolves with real problems while metric semantics remain versioned.

### 26.6.3 Preserving comparability under changing load

A procurement task may pass at low load and time out before approval at high load. Reporting latency only for completed tasks drops the slowest requests. Measured latency can even fall as timeouts increase. Preserving the task identifiers, starting population and terminal outcomes defined in Appendix B connects changes in latency to rejection, timeout and completion counts.

For procurement, reporting both fixed and current traffic weights supports version comparison and estimation of current service performance respectively. If the trends diverge, decomposing changes in stratum shares and success rates helps establish whether the version regressed.

## Chapter summary

Agent evaluation needs to observe final results, external state, and action processes together. A single average hides a small number of high-risk failures, so metrics should be built across seven layers—goal, behavior, task, plan, tool, trajectory, and user outcome—with a numerator, denominator, unit of analysis, and failure handling defined for every ratio. Task sets should combine usage and risk distributions with independent data splits, difficulty and risk slices, versioned gold answers, and trained human annotation. Rule-based, executor, human, and model-based judges each fit particular kinds of evidence, and a model-based judge is suitable for scaled judgment only after blind evaluation, bias testing, and calibration against human gold standards. Leakage, answer contamination, environment drift, random variation, and missing observations can all undermine evaluation validity and must be controlled through configuration freezing, repeated runs, and traceable records. The experimental protocol of sixty comprehensive tasks turns these methods into candidate comparisons and scoring-method comparisons, while the evaluation protocol, metric dictionary, and benchmark card allow results to enter regression gates and production governance.

## References

<a id="ref-26-1"></a>

[1] Cohen J (1960) A Coefficient of Agreement for Nominal Scales. Educational and Psychological Measurement 20(1):37–46. <https://doi.org/10.1177/001316446002000104>. For computation, see the [scikit-learn metric documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html).

<a id="ref-26-2"></a>

[2] National Institute of Standards and Technology (2024) Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile. NIST AI 600-1. <https://doi.org/10.6028/NIST.AI.600-1>.

<a id="ref-26-3"></a>

[3] Jimenez C E, Yang J, Wettig A, Yao S, Pei K, Press O, Narasimhan K (2024) SWE-bench: Can Language Models Resolve Real-World GitHub Issues? In: The Twelfth International Conference on Learning Representations. https://openreview.net/forum?id=VTF8yNQM66.

<a id="ref-26-4"></a>

[4] Krippendorff K (2013) [Computing Krippendorff’s Alpha-Reliability](https://www.asc.upenn.edu/sites/default/files/2021-03/Computing%20Krippendorff%27s%20Alpha-Reliability.pdf). University of Pennsylvania.

<a id="ref-26-5"></a>

[5] Liang P, Bommasani R, Lee T, et al. (2023) Holistic Evaluation of Language Models. Transactions on Machine Learning Research. https://openreview.net/forum?id=iO4LZibEqW.

<a id="ref-26-6"></a>

[6] Liu X, Yu H, Zhang H, et al. (2024) AgentBench: Evaluating LLMs as Agents. In: The Twelfth International Conference on Learning Representations. https://openreview.net/forum?id=zAdUB0aCTQ.

<a id="ref-26-7"></a>

[7] National Institute of Standards and Technology (2023) Artificial Intelligence Risk Management Framework 1.0. https://doi.org/10.6028/NIST.AI.100-1.

<a id="ref-26-8"></a>

[8] Northcutt C G, Athalye A, Mueller J (2021) Pervasive Label Errors in Test Sets Destabilize Machine Learning Benchmarks. Proceedings of the Neural Information Processing Systems Track on Datasets and Benchmarks 1. https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/f2217062e9a397a1dca429e7d70bc6ca-Abstract-round1.html.

<a id="ref-26-9"></a>

[9] Raji I D, Smart A, White R N, et al. (2020) Closing the AI Accountability Gap: Defining an End-to-End Framework for Internal Algorithmic Auditing. In: Proceedings of FAT* 2020, pp 33–44. https://doi.org/10.1145/3351095.3372873.

<a id="ref-26-10"></a>

[10] Zheng L, Chiang W L, Sheng Y, et al. (2023) Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. Advances in Neural Information Processing Systems 36. [Public version](https://arxiv.org/abs/2306.05685v4).

<a id="ref-26-11"></a>

[11] Zhou S, Xu F F, Zhu H, et al. (2024) WebArena: A Realistic Web Environment for Building Autonomous Agents. In: The Twelfth International Conference on Learning Representations. https://openreview.net/forum?id=oKn9c6ytLx.
