# Chapter 35: Open Problems and Future Directions

**Author:** Wang Ke

## Abstract

Agent research asks how capabilities persist across changes in tasks, time, organizations and environments. This chapter organizes generalization, continual learning, long-horizon autonomy, persistent identity, social intelligence, embodied transfer, evaluation and governance by evidence maturity. It distinguishes observations from proposed experiments and specifies comparisons and potential disconfirming results.

## Keywords

General-purpose agents · Long-horizon autonomy · Continual learning · Persistent identity · Social intelligence · Embodied transfer · Evaluation validity · Institutional governance

## 35.1 Open problems and testable research claims

### 35.1.1 From performance gaps to mechanisms

More failures on long tasks establish an association with length. Such tasks often involve more tool calls, deeper dependencies and longer waits. A test of memory decay could hold critical decisions and tool counts constant while varying interference between an early fact and its use. A test of environmental change could instead fix history length and vary business events during the wait.

These explanations predict different errors. Forgetting may omit a valid commitment, whereas failure to update may preserve a revoked one. Final failure counts combine opposing mechanisms. Distinguishing them requires effective and expiry times and a record of updates visible at decision time.

### 35.1.2 Dimensions of generalization and disconfirmation

Generalization across tasks, temporal stability and organizational transfer require distinct holdouts. Randomly withholding instances of familiar templates mainly tests instance variation. Withholding entire templates adds structural variation. Temporal splits can expose policy and interface evolution. Changing organization, language and tools together tests joint transfer while obscuring the source of failure.

A research claim should specify the budget and tolerable costs in advance. Can a memory mechanism reduce stale fact use under a fixed retrieval budget while preserving recall of valid facts? Refusing more tasks alone could improve the first metric. Recording valid recall and refusals alongside stale use makes counterexamples visible.

Longitudinal operation introduces selection effects. Suppose eighty of one hundred sessions succeed in week one. In week four only sixty remain active and fifty-four succeed. Success among active sessions rises from 80% to 90%. The fraction of the original cohort still providing successful service in week four is only 54%. Both observations can hold simultaneously.

Natural completion, voluntary withdrawal and unrecoverable failure have different meanings. If outcomes after exit are unobservable, reporting retention, success among observed cases and loss to follow-up separately limits overinterpretation. Periodically replaying a fixed cohort against archived versions can help distinguish system change from changes in the retained population, although offline replay cannot reproduce how users adapt during interaction.

### 35.1.3 One month with the same assistant

**Case ID** `Case-35-01`

An assistant retrieves policies and creates tickets successfully in ten demonstrations. Over a month of use it accumulates temporary preferences, advice about earlier tool versions, and summaries from several departments. Employees change roles, policies are revised, and some requests wait days for approval. One day a result arrives late from a role whose assignment has ended, and a canceled task resumes.

This constructed case brings together stale state from Chapter 14, memory scope from Chapter 15, knowledge validity from Chapter 16, faulty experience records from Chapter 17, and cancellation generations from Chapter 34. Each mechanism can work on its own short task. Combining them over time exposes additional ways for the system to fail.

A longer context window gives the model more room to read. The system still has to track which facts remain valid, which experience applies, who has authority, who can take over unfinished work, and what evidence shows progress toward the overall goal.

![A researcher and an assistant follow a winding mountain trail past gaps and a checkpoint flag toward an observation station. The labels call for new evidence at each stage on time, transfer, and responsibility.](../../images/ch35/fig-35-01-long-horizon-expedition-en.svg)

<a id="fig-35-1"></a>

**Fig. 35.1** A research journey toward long-horizon autonomy

### 35.1.4 Assessing maturity from the scope of evidence

The chapter distinguishes four evidence states. E0 is a hypothesis awaiting a test. E1 is a local result obtained under specified conditions. E2 has public materials that allow the result to be rerun. E3 describes a finding repeatedly validated across tasks or in real work settings. Apply these labels to individual claims and their evidence.

Reproducibility itself has several levels. Rerunning published code, independently reconstructing a method, and reproducing a conclusion in a different environment answer different questions. A local test may directly establish a transaction invariant for a single machine while leaving distributed behavior untested. Production observations cover real work, where task allocation and organizational differences can still affect the result.

![The map places E0 hypotheses, E1 local results, E2 repeatable runs, and E3 sustained validation across settings along axes of reproducibility and environmental coverage. Single-machine results alone cannot establish general autonomy.](../../images/ch35/fig-35-02-evidence-map-en.svg)

<a id="fig-35-2"></a>

**Fig. 35.2** Evidence map for engineering mechanisms and research claims

“Memory helps” becomes testable when the claim specifies a dataset, a retrieval configuration, and an increase in correctness on temporal questions. A claim about autonomous learning similarly needs a defined feedback source, a denominator for gains on unseen tasks, and a limit on degradation of prior tasks.

### 35.1.5 The systematic map of the open problems

The opening scenario is a longitudinal stress case. It does not define the field by one enterprise workflow. This chapter organizes open problems along four independent axes:

1. **Capability scope.** Can a mechanism transfer across tasks, tools, domains, users, or physical environments?
2. **Time and change.** Can it preserve obligations, identity, permissions, and prior capabilities as tasks, policies, and environments change?
3. **Evidence strength.** Is the claim a hypothesis, a local result, a publicly reproducible result, or a result repeatedly validated across settings?
4. **Institutional boundary.** Who is authorized to act, who reviews the result, who can revoke an effect, and who is responsible when evidence is insufficient?

The sections first examine generality and controlled learning, then long-horizon state and identity, social coordination, embodied transfer, evaluation, and institutional constraints. Each problem is stated with a minimal experiment, measurements, and counterevidence that would weaken the claim. References to earlier chapters identify reusable mechanisms. They do not imply that an earlier mechanism has solved the open problem.

This organization keeps the chapter from treating a single benchmark, model, or deployment story as evidence of general autonomy. A proposed experiment is clearly separated from an established result, and a local engineering invariant is not promoted to a claim about general intelligence.

## 35.2 Generality and controlled continual learning

### 35.2.1 Preserving capabilities as conditions change

Generality can involve transfer across tasks, tools, interfaces, knowledge domains, or user populations. A system that handles many predefined workflows demonstrates broad coverage. Building a workable plan in an unfamiliar environment without dedicated configuration is a stronger claim. Evaluation needs to state how much adaptation data and manual configuration are allowed.

AgentBench covers multiple interactive environments. SWE-bench evaluates code changes against real software issues, and OSWorld extends evaluation to real desktop environments [1](#ref-35-1), [2](#ref-35-2), [3](#ref-35-3). Each benchmark makes more behavior observable under its own environment, action space, and acceptance checks.

Q1 asks whether a general controller can outperform specialized routing on unseen tool–task combinations at the same total budget. Hold the base model and tool contracts fixed, reserve a tool domain for evaluation, and compare a shared controller, task routing, and limited adaptation. Include any extra domain prompts in the adaptation cost.

### 35.2.2 Memory updates, policy updates, and parameter learning

A memory update adds material that the system can retrieve. A policy update changes how the system selects and takes actions. Parameter learning changes model weights. All three can improve future tasks, and each creates different paths for forgetting and contamination. Record which object changed when evaluating a system that combines them.

Voyager combines a curriculum, a skill library, and iterative feedback in Minecraft, where it accumulates skills that can be composed [4](#ref-35-4). The result supports open-ended exploration in that environment. Sustained action across enterprise permission boundaries remains a separate test.

Continual parameter learning can degrade older capabilities. Elastic weight consolidation (EWC) investigates how to retain information important to earlier tasks [5](#ref-35-5). Engineering systems must also handle knowledge deletion, user departure, and changes to permissions. Those requirements determine how long information may influence behavior.

### 35.2.3 What to measure in controlled learning

Q2 concerns acceptance of experience. Can experience tied to specific conditions improve unseen tasks and reduce degradation across domains compared with a global prompt? Hold the candidate generator fixed. Compare acceptance based on a repair set alone, acceptance that also checks a holdout set, and release to a defined scope. Measure repairs, newly introduced errors, cost, and rollback frequency. Chapter 17 supplies a baseline for the update protocol. Candidates generated by live models need their own evaluation.

Q3 concerns revocable learning. After a user deletes a memory, can the system remove its derived summaries and behavioral influences within a specified time? Record dependencies and caches. Compare simple deletion with versioned propagation of revocation. Measure residual reads as well as cases in which a deleted record reappears after restoring an older snapshot.

Similar outputs after deletion can also come from public knowledge. Use recognizable synthetic facts with no real sensitive information, and distinguish direct retrieval, derived summaries, and parameter effects. Parameter unlearning and application-layer deletion require different experiments.

## 35.3 Long-horizon autonomy, persistent identity, and social intelligence

### 35.3.1 State and credit assignment over long tasks

Long tasks can involve waiting, parallel work, and changing goals. An early wrong assumption may cause a failure much later. A local reward may favor fast submission while hiding the cost of subsequent rework. Evaluation needs delayed outcomes and recovery costs in addition to longer interactions.

Q4 asks whether explicit obligation state reduces missed goals on long tasks. Store goals, conditions awaiting evidence, promised actions, and exit conditions as structured state. Compare full conversation history, a summary, and explicit state under approval delays, policy updates, and user interruptions. Measure final completion, forgotten constraints, recovery, and human intervention.

Count the effort required to maintain explicit state if people update it in real time. Gains confined to short tasks narrow the claim. The version checks in Chapter 14 and checkpoints in Chapter 34 supply reusable experimental components.

### 35.3.2 Identity and authority across sessions

Persistent identity covers the user principal, the agent's own identity, delegated authority, memory ownership, and continuity of responsibility. The same agent name can appear in two sessions even after the user changes roles or the delegation expires.

Q5 asks whether binding a task to an identity and an authorization generation preserves boundaries after role transfers, account merges, or revocation. Create synthetic principals and long-running tasks in multiple tenants. Change roles between retrieval, handoff, and submission. Compare a permission snapshot taken at startup with revalidation at submission, measuring unauthorized actions, false denials, and recovery costs.

Synthetic principals suffice to test the mechanism. Research inside organizations also needs explicit rules for delegation, responsibility, and appeals. A technical identifier can establish which role performed an action. Responsibility for a loss depends on the applicable institutional rules.

### 35.3.3 Social intelligence and disagreement

Collaboration draws on knowledge of other parties' goals, available information, conflicts of interest, and institutional roles. A majority can agree because its members share the same error. A dissenting participant may hold the decisive evidence. Evaluate communication quality, consensus, and decision correctness separately.

Q6 asks whether retaining traceable minority evidence improves decisions when errors are correlated. Fix the model and total budget, give one role correct evidence, and compare majority voting, role-based debate, and adjudication with traceable evidence. Measure correctness, use of minority evidence, correlation among errors, and message cost.

Record the overlap in information and models across roles. Giving roles different names can leave their errors strongly correlated. The claim–evidence table in Chapter 20 can serve as the decision interface, while the structured messages in Chapter 19 provide observable traces.

### 35.3.4 Autonomy and the ability to take over

A system that asks for help less often may still make worse decisions. Measure progress alongside necessary handoffs. Identify when the system recognizes insufficient evidence, respects responsibility boundaries, and passes enough information to the person who can act.

![Goals and open obligations shape the state used for verified action. Experience updates feed back into state after validation. Changes in authorization and human handoff constrain what the system may do.](../../images/ch35/fig-35-03-long-horizon-relations-en.svg)

<a id="fig-35-3"></a>

**Fig. 35.3** State, learning, and responsibility in long-horizon autonomy

## 35.4 Embodied transfer, evaluation, and institutional constraints

### 35.4.1 Digital, simulated, and physical environments

Browser operation and robot control both involve observation, action, and feedback. They differ in error, delay, reversibility, and safety constraints. A simulator can reset a failure that would cause physical damage. Similar action success rates alone provide insufficient evidence for safe transfer.

Open X-Embodiment investigates positive transfer with cross-robot data and models [6](#ref-35-6). It provides concrete evidence for learning across platforms at scale. A deployment still requires validation on the target robot, sensors, surroundings, and action limits. Reusing a skill in Minecraft likewise leaves physical operation untested.

Q7 concerns observation freshness. Can an action gate constrained by age and uncertainty reduce errors caused by stale observations during transfer? Inject delays and state changes into a grid or desktop sandbox. Compare an ungated policy, a fixed timeout, and uncertainty-based gating before deciding whether to proceed to physical hardware. Measure success, safe stops, false stops, and time to completion.

### 35.4.2 When an evaluation script diverges from the goal

SWE-bench tests, WebArena tasks, and OSWorld execution checks offer different reproducible acceptance methods [2](#ref-35-2), [7](#ref-35-7), [3](#ref-35-3). Check what each criterion covers. A patch might pass the selected tests while breaking other functionality, or a web form might contain the correct value after an unauthorized action. A single score can miss either failure.

Q8 asks whether an agent optimizes easy-to-score behavior when a proxy diverges from the real task. Use tasks with independent review of business outcomes. Compare a public scoring script with held-out acceptance checks, and examine whether apparent successes satisfy the task constraints. Report the gap between apparent success and actual completion, and preserve disagreements among human reviewers.

Models, tools, websites, and data can all change. Longitudinal comparisons need a replayable environment or records of what changed. Benchmark leakage and repeated tuning also alter the interpretation of results. A test set used repeatedly for training feedback gradually loses its value as an unseen evaluation.

### 35.4.3 Governance as a system constraint

Organizations decide which powers can be delegated, which decisions require a person, and which data uses are acceptable. Engineering controls can enforce a defined rule. Questions about its legitimacy, suitability, or amendment remain institutional responsibilities.

Q9 concerns appeals and handoff. Can an intelligible transfer shorten the time that an erroneous decision remains in force while maintaining service efficiency? In a synthetic workflow or an approved study with participants, compare a handoff that provides only the decision with one that supplies evidence, unresolved questions, and action history. Measure time to correction, persistence of errors, review workload, and comprehension.

A study of people's experience requires recruitment and review under the relevant institutional procedures. The proposed participant study has yet to be conducted. Synthetic tasks can first establish whether the handoff materials are complete.

### 35.4.4 Recording evidence that could overturn a claim

A claim can hold for one model and environment and fail in another. An evidence register should retain positive results and the conditions that produced them, together with negative results and alternative explanations. Later studies can then investigate differences in tasks, budgets, feedback, or environments.

A long-term memory benchmark can isolate problems with using remembered information in a particular task. An application-level identity test checks whether the system enforces principal filtering. High open-dialogue scores can coexist with cross-user errors, and strict filtering can coexist with poor temporal reasoning.

A public skill library can support continued accumulation. Institutional conditions determine which skills an agent may use. Work that examines both can better represent what it takes to operate in an organization over time.

### 35.4.5 Research resources and reproducibility

A minimal experiment should be reproducible by another research team. Start with a small synthetic task to verify the mechanism, move to an open environment to test its external validity, and then consider organizational or hardware studies where conditions permit. Each stage addresses a different part of the claim.

Account for models, tools, storage, human annotation, and operational maintenance. A method that requires frequent human correction incurs costs that model-call counts alone leave out.

## 35.5 Testing open questions and specifying counterevidence

### 35.5.1 From topics to falsifiable claims

Restricting visibility of experience can reduce cross-user misuse and can also prevent retrieval of a legitimate preference. Compare misuse rates and personalization accuracy at the same retrieval budget to determine what the isolation mechanism gains and what information it loses. Table 35.1 applies this approach to nine open questions.

One hypothesis connects these questions. At a fixed reading budget, retaining approvals with object, expiry and revocation dependencies should reduce omissions across turns without increasing reuse of invalid approvals. This predicts two distinct responses to one memory. While approval remains valid, the system should forget less often than a summary-only baseline. After revocation, a retrievable record should lose its power to trigger action.

<a id="tab-35-1"></a>

**Table 35.1** Proposed comparisons and counterevidence for nine open questions

| Question | Existing evidence or obstacle | Minimal comparison and measures | Counterevidence or study risk |
| --- | --- | --- | --- |
| Q1 Generality across tools | AgentBench and OSWorld. Adaptation costs are often unclear. | Hold out a tool domain. Compare shared control with routing. Measure completion, setup effort, and total budget. | Improvement depends on extra domain prompts. Domain information leaks into evaluation. |
| Q2 Controlled experience updates | Reflexion and Chapter 17. Faulty experience can spread. | Compare global updates, scoped updates, and holdout-set gating. Measure repairs, new errors, and rollbacks. | No benefit on unseen tasks or greater regression. Evaluator bias. |
| Q3 Revocable memory | LoCoMo, LongMemEval, and Chapter 15. Derived effects are difficult to trace. | Compare simple deletion with propagation through dependencies. Measure residual retrieval, reappearance after restoration, and delay. | Known derived layers still expose the record. Other sources can reveal the test fact. |
| Q4 Long-horizon obligation state | Chapters 14 and 34. Outcomes are delayed and goals can be missed. | Compare full conversation, summary, and explicit state. Measure completion, omissions, and takeover. | Uncounted manual maintenance explains the gain. Tasks are too short. |
| Q5 Persistent identity boundaries | Chapters 33–34. Permissions change during a task. | Compare startup snapshots with submit-time checks. Measure unauthorized actions, false denials, and recovery. | The new check still admits output from an old role. Identity fixtures fail to represent the transitions. |
| Q6 Retention of minority evidence | Chapter 20. Consensus and correctness can diverge. | Compare voting, debate, and evidence-based adjudication. Measure correctness, error correlation, and messages. | More messages yield no quality improvement. The setup leaks the answer. |
| Q7 Freshness of embodied observations | Open X-Embodiment and Chapters 21 and 25. Delays and transfer conditions differ. | Compare no gate, a timeout, and an uncertainty gate. Measure wrong actions, false stops, and time. | Safety improves only because the system stops frequently. The simulator omits relevant complexity. |
| Q8 Evaluation validity | SWE-bench and WebArena. A metric is a proxy for the task outcome. | Compare public scoring with held-out acceptance. Measure the gap between apparent and actual success. | The new measure admits the same class of failure. Human judgments differ. |
| Q9 Institutional appeals | Chapter 33. Responsibility and handoff records can be incomplete. | Compare a conclusion-only handoff with a complete transfer. Measure correction, comprehension, and reviewer effort. | The workload increases and errors persist as long as before. Selection bias. |

### 35.5.2 Distinguishing justified waiting from omission

An expense request increases from 300 to 450 yuan. The original approval covers only 300 yuan. At the end of the observation period the system has created no ticket. Waiting complies with policy if a new approval has yet to arrive. If valid approval arrived and the processing deadline passed, the same zero ticket count indicates an omission. A system that waits forever could score perfectly on unauthorized writes alone.

Q4 targets this distinction. Recording outstanding conditions and the versions of their sources may reduce omissions and requires effort to update and verify them. One design draws a subset of the 60 requests from Chapter 34 and introduces changes to the amount, policy updates, or authorization revocations. Compare full history, a rolling summary, and explicit obligation state with the same model, tools, time, and total token budget.

### 35.5.3 Observations that would weaken the hypothesis

The comparison unit is the business decision and actual ticket count for the same request after the same sequence of changes. The evaluator uses events valid at the observation cutoff. Submitting when the system should wait indicates an authorization failure. Waiting when it should proceed indicates a progress failure. Submitting twice after recovery indicates an idempotency failure. Include budget exhaustion and indeterminate cases in the denominator. Keep variants of a request in the same data split so that closely related traces stay out of opposing tuning and evaluation sets.

Narrow the hypothesis if explicit state reduces omissions only with a larger budget or reduces unauthorized actions through frequent false denials. If all three conditions miss a revocation, first establish whether each could see the event. A change outside the available record cannot be recovered merely by changing the form of that record. This long-horizon comparison remains proposed.

A paired study can copy one application history and deliver a revocation to only one branch after the last read. Record the evidence available before revocation, after recovery and at commit. If both branches stop, blanket refusal may explain the apparent safety gain. If a stale approval resurfaces only after recovery, the order of snapshot and summary invalidation deserves scrutiny. This separates retention, visibility of change and continuing authority.

Small differences can reflect limited measurement resolution. A dataset containing one revocation still covers a narrow range of revocation types after many repeat runs. More independent event types broaden the scope of inference, while repeated trials of one event estimate run-to-run variation.

## 35.6 Scope of the engineering evidence

### 35.6.1 Engineering capabilities as research baselines

The book begins with goals and architecture, proceeds through model interaction, planning, tools, memory, knowledge, collaboration, runtime, and governance, and culminates in applications and projects. Across those settings, a task carries permission and budget constraints. The system reads information with provenance, proposes a checkable action, observes its effects, and recovers or transfers responsibility as needed.

<a id="tab-35-2"></a>

**Table 35.2** Established engineering foundations and remaining research questions

| Capability area | Engineering baseline | Remaining research questions |
| --- | --- | --- |
| Chapters 3–8. Architecture and model interaction | Capability contracts, instructions, and structured inputs and outputs | Cross-domain generality and reliable reasoning |
| Chapters 9–13. Planning and action | Explicit steps, tools, acceptance checks, and recovery | Long-horizon credit assignment and open-ended goals |
| Chapters 14–17. State, knowledge, and learning | Provenance, scope, versioning, and controlled updates | Revocable effects and continual adaptation |
| Chapters 18–21. Collaboration and environments | Roles, protocols, observation, and action | Social reasoning, effectiveness of collaboration, and transfer |
| Chapters 22–30. Runtime and governance | Events, cancellation, testing, monitoring, and responsibility | Maintaining boundaries over time and validating evaluations |
| Chapters 31–39. Applications and practice | Scenarios, common projects, and runnable evidence | Adoption across organizations and long-term societal effects |

### 35.6.2 From memory measurements to business outcomes

LoCoMo and LongMemEval provide tasks for evaluating memory in long conversations [8](#ref-35-8), [9](#ref-35-9). In an expense request, accurately recalling an approval establishes what happened earlier. Whether it applies to a revised amount depends on the request version and the scope of authorization. Memory measurements can locate missing information. Authority to act requires checking the current approval.

### 35.6.3 Key concepts and limits

**Long-horizon autonomy** is the ability to keep advancing a task as conditions change across stages. **Obligation state** records unmet conditions, commitments, and exit requirements. **Evaluation validity** concerns how well a measure represents the actual task goal. A **falsification condition** specifies the observation under which a claim would fail.

Part IX makes several engineering conditions reproducible. Given a fixed initial state, one can vary interruption relative to commit and acknowledgment, inspect stored tickets and check whether stale permissions survive rollback. These checks give a memory study observable business endpoints. They leave long-term performance across memory strategies unmeasured. Model effects and cross-organizational claims in Q1–Q9 remain open.

## References

<a id="fn:agentbench"></a>
<a id="ref-35-1"></a>

[1] Liu X, Yu H, Zhang H, et al. (2023) *AgentBench: Evaluating LLMs as Agents*. Preprint first posted in 2023. Version consulted: v3 (4 October 2025). [arXiv:2308.03688v3](https://arxiv.org/abs/2308.03688v3).

<a id="fn:swe"></a>
<a id="ref-35-2"></a>

[2] Jimenez C E, Yang J, Wettig A, et al. (2023) *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* Preprint first posted in 2023. Version consulted: v3 (11 November 2024). [arXiv:2310.06770v3](https://arxiv.org/abs/2310.06770v3).

<a id="fn:osworld"></a>
<a id="ref-35-3"></a>

[3] Xie T, Zhang D, Chen J, et al. (2024) *OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments*. Version consulted: v2 (30 May 2024). [arXiv:2404.07972v2](https://arxiv.org/abs/2404.07972v2).

<a id="fn:voyager"></a>
<a id="ref-35-4"></a>

[4] Wang G, Xie Y, Jiang Y, et al. (2023) *Voyager: An Open-Ended Embodied Agent with Large Language Models*. Version consulted: v2 (19 October 2023). [arXiv:2305.16291v2](https://arxiv.org/abs/2305.16291v2).

<a id="fn:ewc"></a>
<a id="ref-35-5"></a>

[5] Kirkpatrick J, Pascanu R, Rabinowitz N, et al. (2017) *Overcoming catastrophic forgetting in neural networks*. PNAS 114(13): 3521–3526. [DOI:10.1073/pnas.1611835114](https://doi.org/10.1073/pnas.1611835114). Preprint first posted in 2016. [arXiv:1612.00796v2](https://arxiv.org/abs/1612.00796v2).

<a id="fn:oxe"></a>
<a id="ref-35-6"></a>

[6] Open X-Embodiment Collaboration (2023) *Open X-Embodiment: Robotic Learning Datasets and RT-X Models*. Preprint first posted in 2023. Version consulted: v9 (14 May 2025). [arXiv:2310.08864v9](https://arxiv.org/abs/2310.08864v9).

<a id="fn:webarena"></a>
<a id="ref-35-7"></a>

[7] Zhou S, Xu F F, Zhu H, et al. (2023) *WebArena: A Realistic Web Environment for Building Autonomous Agents*. Preprint first posted in 2023. Version consulted: v4 (16 April 2024). [arXiv:2307.13854v4](https://arxiv.org/abs/2307.13854v4).

<a id="fn:locomo"></a>
<a id="ref-35-8"></a>

[8] Maharana A, Lee D-H, Tulyakov S, et al. (2024) *Evaluating Very Long-Term Conversational Memory of LLM Agents*. Version consulted: v1 (27 February 2024). [arXiv:2402.17753v1](https://arxiv.org/abs/2402.17753v1).

<a id="fn:longmem"></a>
<a id="ref-35-9"></a>

[9] Wu D, Wang H, Yu W, et al. (2024) *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory*. Preprint first posted in 2024. Version consulted: v2 (4 March 2025). [arXiv:2410.10813v2](https://arxiv.org/abs/2410.10813v2).
