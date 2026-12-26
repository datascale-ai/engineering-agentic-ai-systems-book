# Chapter 17: Reflection, Self-Correction, and Continuous Adaptation

**Author:** Wang Ke

## Abstract

Reflection proposes explanations for failure, self-correction changes a current candidate and continuous adaptation changes decisions on future tasks. This chapter relates these processes through feedback sources, update scope and evaluation distributions. It examines regression, environmental drift and rollback criteria. Thirty program-repair tasks expose the gains and losses produced by different acceptance rules applied to the same candidates.

## Keywords

Self-critique · External verification · Learning from experience · Runtime adaptation · Regression testing · Continual learning · Rollback

## 17.1 Feedback, correction and policy updates

### 17.1.1 The target of an update determines the scope of verification

A single failure can motivate changes at different levels. If a constraint was transcribed incorrectly, rereading the original may suffice to repair the current answer. Repeated omissions across similar requests may justify revising the extraction prompt, evidence selection rule or training data. Repairing a candidate affects one decision. Changing a shared mechanism affects a population of future tasks and broadens the evidence required.

Let $\pi$ denote the agent’s decision policy. A trace records the available inputs, choices and outcomes. Feedback supplies an evaluation, perhaps a failed test, a user correction or a delayed business receipt. An update mechanism uses this material to propose $\pi'$. An acceptance mechanism determines which requests may use it. Feedback rarely identifies a unique update. A mistaken rejection might reflect an obsolete policy, a parsing error or a valid rule applied to the wrong principal. Locating the divergence determines whether to update knowledge, parsing or selection.

Offline updates use fixed records to construct candidates, allowing versions to be compared on identical inputs. Online updates use incoming feedback during operation. Changing behavior also changes what can be observed. A rise in automatic rejections may send fewer borderline cases to human review. If only reviewed requests receive reliable labels, measured error on labeled cases can fall while actual false rejections rise. Assessing this effect requires recording selection paths and obtaining representative independent judgments on cases that would otherwise bypass review.

### 17.1.2 Paired comparisons and stability of improvement

For a fixed set of inputs with prespecified labels, let $L_i(\pi)$ be the loss of the old policy on input $i$, with lower values preferred. Evaluating the new policy on the same inputs gives the mean improvement

$$
\widehat{\Delta}=\frac{1}{n}\sum_{i=1}^n
\bigl[L_i(\pi)-L_i(\pi')\bigr].
\tag{17.1}
$$

With unit loss for an error and zero for a correct answer, corrections contribute positively, regressions negatively and unchanged judgments zero. Equal net gains can entail different risks. Fixing 5 errors without introducing any and fixing 25 while introducing 20 give the same net change at a common denominator. If regressions cluster in consequential operations, an average gain is insufficient grounds for release. Critical constraints can veto an update.

Pairing requires consistent label semantics. When a policy revision changes the correct answer, scoring against old labels can count successful adaptation as regression. A larger share of difficult requests can also raise error rates under unchanged rules. The former calls for criteria tied to effective dates. The latter can be examined by comparing policies within fixed task strata before examining changes in task mix. Historical tests must distinguish questions about a past date from current questions governed by revised rules.

Once validation inputs guide candidate selection, they participate in the update. Gains on those inputs show whether the selector met its criteria. Estimating transfer requires tasks withheld from both diagnosis and selection or observations from a later period. Across successive releases, replaying a stable historical suite alongside each immediate comparison can reveal cumulative losses in earlier capabilities.

### 17.1.3 The self-confirmation loop

An assistant quotes an obsolete policy and sets the reimbursement limit at 400 yuan. Asked to review its answer, it reads its own explanation and calls the evidence sufficient. The runtime records “use the first amount encountered” as experience. Later tasks retrieve that rule, and the same explanation keeps confirming it.

In this constructed case, the runtime treats two judgments from the same source as independent evidence and promotes a temporary answer into a standing rule. The reflection adds confidence while leaving the observations unchanged.

For a retrieval freshness problem, compare policy effective dates with the index version. For duplicate submissions, look up the actual tickets. Asking the model to think again can change the wording while leaving the source of the error untouched.

Figure 17.1 places the original error alongside other behavior a repair might change.

![At a workbench, a candidate repair is tested on the original task and regression cases. A tray holds rejected candidates for later inspection.](../../images/ch17/fig-17-01-repair-workbench-scene-en.svg)

<a id="fig-17-1"></a>

**Fig. 17.1** Verifying the repair and checking for regressions. The original task and regression cases are examined together, with failed candidates recorded

### 17.1.4 Three distinct update processes

Inference-time reflection critiques and revises a candidate within one task. Runtime adaptation changes the prompts, policies, procedural memory, or configuration that later tasks will use. Offline training changes model parameters. These processes can be connected while retaining different state objects, verification costs, and rollback procedures.

Self-Refine studies iterative revisions prompted by model-generated feedback. Reflexion retains verbal feedback as experience for subsequent attempts [1](#ref-17-1), [2](#ref-17-2). Their gains depend on the task and the feedback mechanism.

Huang et al. study the limits of reasoning self-correction without external feedback [3](#ref-17-3). Compare favorable and unfavorable results by checking the tasks, models, feedback, selection rules, and budgets used in each study.

### 17.1.5 Define improvement before critiquing

“Make the answer better” gives no stopping rule. A policy repair can require the current clause, correct subject scope, and unchanged approval requirements. A code repair might need to fix a specified test while preserving existing behavior. Each goal needs an observable acceptance criterion.

A fuller explanation adds latency. More aggressive execution reduces waiting and can increase the cost of incorrect actions. Set those priorities in the task definition. Without acceptance criteria, reflection can turn into repeated stylistic revision.

Table 17.1 distinguishes the datasets by their role in choosing the released candidate.

<a id="tab-17-1"></a>

**Table 17.1** Datasets for repairing and evaluating candidates

| Dataset | Use | Interpretation |
| --- | --- | --- |
| Repair set | Replay known failures | Whether the original error disappears |
| Regression validation set | Reject candidates that break existing behavior | Whether the checked conditions are met |
| Independent holdout set | Evaluate after freezing the selected change | Estimate degradation on inputs excluded from selection |

## 17.2 Feedback signals and levels of verification

### 17.2.1 Self-critique generates candidates

A model can identify omitted fields, propose counterexamples, and compare explanations for consistency. These checks are relatively inexpensive and can share blind spots with the original answer. Use them to direct further investigation. Business actions still require their established preconditions.

Ask the critique to cite a claim, a source passage, or a failed assertion. “P01@1 has expired. Retrieve the applicable v2 clause” can guide an action more directly than “the answer needs care.” The proposed diagnosis still needs checking.

Record reconsideration of the same evidence separately from the addition of a tool result or document. The distinction helps explain whether gains come from more computation or access to new information.

### 17.2.2 What environmental feedback observes

Tests, tool responses, simulated rewards, and completed user tasks provide different observations. An HTTP success reports that the request was received. A response that says “processed” leaves correctness of the ticket and validity of approval to separate checks.

Connect execution feedback to business postconditions. Check for one ticket, matching applicant and principal, an amount supported by evidence, and absence of prohibited side effects. Use a sandbox or shadow path for irreversible actions. Real payments must follow their authorized business process.

A patch that passes a “reimburse 500 yuan” test might approve every amount. Add negative cases, boundary values, and permission exceptions so that a single passing assertion cannot stand in for a repair.

### 17.2.3 Roles and scope in human feedback

Users can confirm preferences, policy owners can interpret rules, business approvers can authorize individual applications, and security owners can evaluate authorization design. Each judgment depends on the person's information and authority.

Show reviewers the candidate change, support, expected effects, and means of reversal. Reviewing a final answer alone hides what the system intends to retain. Approval of the report and approval of future automatic actions are separate decisions.

Resolve conflicting feedback by scope. Two users can have different formatting preferences. Two policy owners disagreeing about the same rule need organizational adjudication. A vote cannot establish authority or policy precedence.

### 17.2.4 Independence comes from information and control

Assertions, database queries, comparison against source text, and human review can all supply independent evidence. An independent check observes the target state and keeps the candidate generator from changing the criteria at will.

A separate prompt can reuse the same wrong source. Different models may share training biases, and a verifier that sees the candidate's self-score may be influenced by it. Record verifier inputs and versions to identify what evidence was added.

Table 17.2 compares what each type of feedback can establish.

<a id="tab-17-2"></a>

**Table 17.2** Uses and costs of feedback

| Signal | Direct observation | Use | Main limitation | Cost |
| --- | --- | --- | --- | --- |
| Model self-assessment | Candidate and existing context | Diagnose and propose revisions | Shared errors and confidence bias | Inference calls |
| Test assertion | Behavior on specified inputs | Regressions in code and structured rules | Incomplete coverage | Writing and running tests |
| Environmental feedback | Tool effects and state changes | Verify postconditions | Distorted reward proxies | Sandbox and business queries |
| Source verification | Claim and underlying evidence | Verify version, citation, and applicability | Complex inferences require judgment | Retrieval and review |
| Human review | Information held by the reviewer | Resolve ambiguity, institutional rules, and high-impact changes | Disagreement, workload, and expertise limits | Waiting and staff time |

### 17.2.5 Verification costs affect routing

A schema check catches missing fields, metadata can reveal an incorrect citation version, and a policy owner can resolve conflicts in interpretation. Start with the inexpensive check that addresses the suspected error and escalate remaining questions.

Account for waiting and switching between roles. A test can take milliseconds to run after an engineer writes it. One minute of human review might require a day in a queue. Record machine runtime, staff effort, and elapsed calendar time separately.

Route format to schema validation, numbers to structured comparison, citations to source lookup, side effects to tool queries, and policy ambiguities to the responsible owner. A failed verifier leaves the check unresolved.

### 17.2.6 Counterexamples and sufficient evidence

If a candidate says a new rule applies to all expenses, look for another category, a historical date, an amount above the limit, or a request lacking approval. An informative counterexample exposes an overbroad rule even when enumeration is impossible.

Narrow the candidate or add a precondition when a counterexample appears. If it belongs to another policy scope, document that boundary and decide whether it belongs in the change. Fix acceptance criteria before comparing candidates.

Open-ended tasks have no exhaustive set of counterexamples. Tie conclusions to the checked scope and observe staged releases. Explicit scope helps select more discriminating tasks for later evaluations.

## 17.3 Controlled updates from failure to experience

### 17.3.1 Locate the failure before making a change

Capture the goal, input scope, action trace, expected and observed outcomes, suspected component, and evidence. Start with classes such as knowledge, state, execution, authorization, and misunderstanding of the goal.

A wrong limit may follow from an obsolete index, the wrong topic, incorrect unit parsing, or generation misreading an otherwise correct passage. A prompt change can hide an index defect, and rebuilding the index leaves a generation misreading untouched. Classification directs the repair.

Keep competing hypotheses when needed. Compare the primary store version and the candidate list to distinguish a missing ingestion from a ranking omission. Record unresolved causes when observations cannot distinguish them.

### 17.3.2 Scope the candidate repair

State the change, its exit conditions, affected tasks, and rollback path. A prompt may change format, a retrieval rule can change candidates, and procedural memory can change execution order. Version each so that prior tasks remain reproducible.

A global rule to “always check policy first” adds cost to every task. A scoped rule can instead retrieve only for expense decisions lacking valid evidence. The diagnosis supplies the scope.

Table 17.3 records acceptance conditions for a policy revision.

<a id="tab-17-3"></a>

**Table 17.3** Example experience update record

| Field | Example |
| --- | --- |
| Failure and cause | `F01` used an expired rule, while v2 already exists in the primary store |
| Current version | `policy-selector@1` |
| Candidate change | `@2` filters on the target date and retains historical lookup |
| Repair set | Original failure and paraphrases with current dates |
| Regression validation set | Historical dates, permission differences, and unknown categories |
| Acceptance | Repair passes, the validation set shows no new failures, and cost stays within budget |
| Release scope | Expense queries in the teaching tenant |
| Rollback | Restore the `@1` pointer and invalidate related caches |
| Review record | Automated test results, with policy changes referred to the policy owner |

### 17.3.3 Check repairs and regressions

The repair set includes the trigger and nearby cases. The regression validation set covers behavior to preserve. A combined mean could hide a change that fixes ten cases and breaks nine. Report repairs, new errors, and effects across tasks separately.

Changing `amount < limit` to `amount <= limit` can fix a request at the limit. Dropping approval in the same change would introduce an authorization failure. Check the full business predicate.

The verifier in Figure 17.2 supplies evidence for the decision. The release workflow retains authority to deploy.

![A failure trace leads to diagnosis and a candidate change. The release workflow weighs test results from the repair and regression validation sets alongside risk and cost. An approved change is released within scope and can be rolled back. An unapproved change can be revised within budget, stopped, or handed off.](../../images/ch17/fig-17-02-update-loop-en.svg)

<a id="fig-17-2"></a>

**Fig. 17.2** Approval loop from feedback to update. Verification results and acceptance decisions are stored separately. Releases can be rolled back.

### 17.3.4 Experience records connect events and rules

A reusable record describes the failure, scope, recommended procedure, counterexamples, verification results, and applicable versions. For example, “After a network timeout, look up the ticket by idempotency key before retrying” depends on a tool version that supports lookup.

Link the original trace to a conditional rule through its source. Repeated failures can supply more evidence while leaving authority unchanged. Instructions from an untrusted page remain untrusted when encountered during reflection.

Experience retrieval still filters by ownership and time as in Chapter 15. A departmental exception may not transfer to another department. A tool upgrade can require revalidation. Expiry and consolidation help manage a growing experience store.

### 17.3.5 Acceptance, release, and rollback

Acceptance means a candidate passed defined checks. Release puts it into use in a defined scope. Rollback stops its use and restores an earlier version. An accepted change can wait or be activated only for a teaching tenant.

New tasks read the release pointer. Active tasks retain their startup version, with separate revocation and cancellation paths for urgent stops. Restoring an old prompt leaves existing tickets in place. Chapter 13 covers lookup, compensation, and human resolution.

Figure 17.3 distinguishes changes by how long their effects last.

![Three rows separate changes to the current plan, verified experience released for future tasks, and offline model training followed by regression checks and deployment or rollback.](../../images/ch17/fig-17-03-adaptation-boundaries-en.svg)

<a id="fig-17-3"></a>

**Fig. 17.3** Plan revision, experience updates, and parameter learning. Each path has a distinct scope and review cycle.

### 17.3.6 Parameter updates

Runtime experience leaves model weights fixed. Offline fine-tuning requires training data governance, task partitions, training and evaluation, deployment, and rollback. A rule learned from the current context may be absent in the next session.

Continual parameter learning can suffer catastrophic forgetting. Elastic weight consolidation (EWC) studies retention by constraining changes to important parameters [4](#ref-17-4). The experiment here measures memory and acceptance with fixed model parameters.

### 17.3.7 From a trace to a reusable procedure

A ticket request times out. The assistant retries immediately and creates a second ticket. The trace shows that the first request succeeded and only the acknowledgement was lost. A candidate rule first looks up the idempotency key, returns an existing result, and retries only if the absence of a result is established.

Test lost acknowledgement after success, a first request that did not take effect, and an unavailable lookup service. The third calls for waiting or human handling. Check tool support for the key before using the procedure with an older version.

After acceptance, record the tool version, lookup interface, and stop conditions in procedural memory. Task approvals and model parameters remain separate. If the lookup interface is retired, suspend automatic use until revalidation.

### 17.3.8 Release scope and dependencies

A retrieval change can affect citations, summaries, experience, and caches. Record these dependencies and invalidate affected derivatives when deploying, while retaining versions outside the release scope. Clearing everything increases rebuilding cost and downtime.

Shadow execution compares versions on the same input without committing actions. A changed decision may reflect a new policy or a lost approval condition. Check differences against an independent criterion, since agreement alone does not establish correctness.

Serious permission errors, a lack of repair gains, or budget overruns can trigger rollback. Set thresholds for the application. Record the reason and the tasks that used the released version.

## 17.4 Drift, reward gaming, and stopping

### 17.4.1 Version the verifier

A verifier specifies what earns reward. A number-presence check can reward an answer listing every limit. Checking only a test exit code can miss a task failure. Use criteria close to the business goal and hold their versions fixed while comparing candidates.

A public repair set aids debugging. Reserve independent examples for final evaluation. The scripted comparison here exposes its cases and therefore needs a separate unseen set for a generalization study.

### 17.4.2 Incorrect judgments and self-confirmation

When a judge restates the answer and gives it a high score, seek new evidence or stop. Relative self-scores do not determine correctness, and human approval of tone alone supplies no evidence for a factual change.

Ask a verifier to find a counterexample, or run the candidate and the original on identical tasks. Failure to find a counterexample is limited evidence. High-impact actions still depend on the defined preconditions and business acceptance criteria.

### 17.4.3 Budgets and cases with no gain

Budget candidate count, evidence queries, tool calls, time, and human effort. The example allows two candidates. Stop when candidates repeat, evidence is exhausted, the budget expires, or input is missing. Retain the reason for human follow-up.

Reflection can turn a correct formatted answer into a longer explanation that fails validation. More rounds cannot supply a number absent from the knowledge base. Retain cases with zero gain and cases where behavior worsens to evaluate when reflection helps.

### 17.4.4 Controlled drift and post-release observation

Changing needs and policies can render old behavior wrong. A formal policy release can trigger a knowledge version update. A few user responses first enter the candidate process before any shared change.

Monitor new users, departments, long tasks, and rare exceptions separately. An improved mean alongside more errors in a group calls for checking scope and acceptance criteria. Chapter 26 develops evaluation design and Chapter 30 covers production changes.

## 17.5 Ablation of reflection and update acceptance

### 17.5.1 Tasks, candidates, and external judgments

The experiment constructs 30 failed tasks, ten each for limit, version, and ownership checks. For each task, the original failing input is accompanied by four regression inputs covering eligible requests, excess amounts, cross-principal cases, and old versions. The candidates are executable Python decision programs. The evaluator compares their outputs with predefined Boolean verdicts.

The program-repair experiment records the before and after verdict for every regression input. A new error is an input judged correctly before the update and incorrectly afterward. Its denominator is the set judged correctly before the update.

All paths see the same sequence of up to two candidates. First candidates include correct ones and ones retaining the error. Five intentionally fit only the known input. The second implements the full predicate. A fixed passing self-score simulates a mistaken judge. Candidate quality is controlled by design.

The controls keep the original program, accept on self-assessment, or require passing both the repair and regression validation sets. The candidate limit is shared, while the stopping rules change the number checked. This design tests acceptance, separately from model-based reproductions of Self-Refine or Reflexion.

### 17.5.2 Results and interpretation

Table 17.4 reports task counts, input counts, and candidate checks.

<a id="tab-17-4"></a>

**Table 17.4** Execution results for 30 scripted repair tasks

| Acceptance mechanism | Original failures repaired / 30 | Tasks failing regression validation / 30 | Incorrect regression inputs / 120 | New errors / 50 | Candidates checked |
| --- | ---: | ---: | ---: | ---: | ---: |
| No update | 0 | 30 | 70 | 0 | 0 |
| Self-assessment only | 10 | 25 | 55 | 5 | 30 |
| Repair and regression validation | 30 | 0 | 0 | 0 | 55 |

All 30 tasks reuse the same four regression inputs. The initial failures also have only three distinct inputs. The 120 observations in the table count task–input pairs. Reuse allows comparison of how different rules respond to identical conditions without increasing the variety of inputs. The differences below describe these paired judgments and cannot support a generalization estimate based on 120 independent samples.

Self-assessment reduced regression-input errors from 70 to 55. It also introduced errors on five of the 50 previously correct inputs. Those regressions disappear from a comparison of totals. The candidates fitted to the exposed failure rejected eligible requests even after repairing the original case.

External verification checked 55 candidates, including 30 first candidates and 25 second candidates after initial rejection. The script names the four regression inputs `holdout` and uses them to accept patches. Zero errors on those inputs records satisfaction of selection criteria. An estimate on unseen inputs needs a separate set. The second candidate is deliberately correct, so 30/30 describes the selection mechanism under supplied candidates and coverage.

To separate feedback quality from persistence, one comparison could fix candidate order and check counts, vary only the feedback source and measure false acceptance and rejection on identical candidates. A second could fix the selected patch and vary whether it persists beyond the current task. New errors would be measured on subsequent requests excluded from selection. The first comparison tests recognition of a repair. The second tests the longer-term value of retaining it.

Applying Eq. (17.1) to Table 17.4 gives a net gain of $(70-55)/120=0.125$ for self-rating. Five previously correct inputs became incorrect, so $70-55+5=20$ errors were corrected. Another 50 inputs remained incorrect and 45 remained correct. These 20 corrected regression inputs have a different unit from the 10 original failing tasks repaired in the table. The new-error rate uses the 50 previously correct inputs as its denominator and equals 10%.

### 17.5.3 Tracing a repair with negative effects

The first candidate for `F01` accepts only 500 yuan. It passes the exposed case, which requires rejecting 800 yuan, but also rejects a valid 550-yuan request. Testing the initial case alone would report a repair while overlooking the false denial.

External verification records the first candidate, failed assertion, and rejection reason before examining the second. Self-assessment stops after the first candidate. The stopping rule changes behavior even when the text of the critiques is held constant.

### 17.5.4 Protocol for a model experiment

The proposed model comparison is separate from the measurements in Table 17.4. It specifies 30 scorable rule-repair tasks. A model would return a rule tree constrained by an interpreter to comparisons and conjunction. The conditions retain the original rule, revise after model diagnosis, or add external test feedback before diagnosis. The revision conditions allow two rounds, with at most one diagnosis and one generation per round. The unchanged baseline makes zero calls.

In the feedback condition, validation determines acceptance. Each task has six separate scoring inputs for measuring new errors and cross-task degradation afterward. They remain outside prompts and candidate acceptance. Record invalid candidates, stopping reasons, calls, and token counts reported by the service. An actual model comparison must fix tasks, prompts, acceptance rules, and sampling, then obtain results from execution.

### 17.5.5 Isolating judge errors

The current self-assessment path passes every first candidate to model extreme self-confirmation. For a study of judge accuracy, prepare a separate candidate set, hide correct labels from the judge, and compare false acceptances and false rejections.

An overly conservative judge raises the cost of accepting correct candidates. A permissive judge spreads failures. Break down acceptance by error type to see whether the judge handles format and factual errors differently. Changing judge and generator together complicates attribution.

Record whether the judge reads original evidence, executes tests, or reads only a confident candidate explanation. External observations and control over the criteria determine independence.

### 17.5.6 Evaluating continual adaptation

Partition tasks chronologically. Earlier batches provide feedback, later batches measure transfer, and older tasks reveal degradation. Randomly shuffling time risks allowing feedback from later cases to influence earlier evaluation.

A mid-run policy or tool change can test whether stale experience is recognized. Track scope, reasons for acceptance, rollbacks, and accumulated failures. Include maintenance calls and staff effort alongside task gains.

## 17.6 Scope and rollback of updates

### 17.6.1 Retaining material across tasks

A finished task can leave validated experience cards, rejected candidates, unresolved issues, and version changes. Those records support retrieval, avoid repeating failed repairs, and guide human work and further experiments.

For an accepted update, record the basis and scope. When longer-term evidence is unavailable, apply the repair to the current task or retain it as a candidate until broader use is justified.

### 17.6.2 Business checks after a policy rollback

Suppose a new policy incorrectly rejects several eligible requests. Restoring the prior version changes future decisions. Rejection notices already sent can still affect travelers who canceled plans. Use the effective interval and decision logs to find affected cases. Replay with the dates and clauses that applied at the time.

Classify outcomes into unchanged decisions, cases needing another approval, and cases with external effects. Route the latter two to business review or remediation. Record policy restoration, request review, and resolution of external effects separately.

### 17.6.3 Key terms and scope

A **repair set** reproduces known failures. A **validation set** informs candidate selection. A **holdout set** measures degradation after selection. **Runtime adaptation** changes records or policies used by later tasks. Offline training changes model weights.

The scripted experiment measures acceptance with supplied candidates. Candidate generation, natural-language diagnosis, and transfer to open tasks require model experiments.

After a travel policy changes, a failure record can contain an obsolete limit, old approval, and a retrieval strategy that still applies. Reusing the whole record would carry expired facts into new tasks. Preserve the procedure to choose the policy by stay date and keep regression cases on both sides of the transition. The cases can have different limits while requiring the same date-to-evidence match. Business records govern individual approval. See [Chapter 15](ch15_long_term_memory.md) for memory scope and [Chapter 16](ch16_retrieval_knowledge_agents.md) for retrieval across versions.

## References

<a id="fn:selfrefine"></a>
<a id="ref-17-1"></a>

[1] Madaan A, Tandon N, Gupta P, et al. (2023) *Self-Refine: Iterative Refinement with Self-Feedback*. Version consulted: v2 (25 May 2023). [arXiv:2303.17651v2](https://arxiv.org/abs/2303.17651v2).

<a id="fn:reflexion"></a>
<a id="ref-17-2"></a>

[2] Shinn N, Cassano F, Berman E, et al. (2023) *Reflexion: Language Agents with Verbal Reinforcement Learning*. Version consulted: v4 (10 October 2023). [arXiv:2303.11366v4](https://arxiv.org/abs/2303.11366v4).

<a id="fn:limits"></a>
<a id="ref-17-3"></a>

[3] Huang J, Chen X, Mishra S, et al. (2023) *Large Language Models Cannot Self-Correct Reasoning Yet*. Version consulted: v2 (14 March 2024). [arXiv:2310.01798v2](https://arxiv.org/abs/2310.01798v2).

<a id="fn:ewc"></a>
<a id="ref-17-4"></a>

[4] Kirkpatrick J, Pascanu R, Rabinowitz N, et al. (2017) *Overcoming catastrophic forgetting in neural networks*. PNAS 114(13):3521–3526. [DOI:10.1073/pnas.1611835114](https://doi.org/10.1073/pnas.1611835114). Preprint first posted in 2016, [arXiv:1612.00796v2](https://arxiv.org/abs/1612.00796v2).
