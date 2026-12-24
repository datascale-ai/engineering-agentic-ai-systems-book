# Chapter 20: Collective Reasoning, Debate, and Negotiation

## Abstract

Agents can agree on a conclusion while drawing on the same inadequate evidence. Starting with a team that adopts an outdated policy, this chapter separates independent generation, evidence exchange, cross-examination, decision aggregation, and termination. It compares voting, evidence-based adjudication, preservation of disagreement, and task negotiation. A claim-evidence matrix governs citations, counterevidence, and revisions. The chapter also defines the adjudicator's authority, protections for minority views, and bounded stop rules. An equal-budget design and a round-by-round walkthrough use twenty conflicting policy questions to define and distinguish correctness, consensus, disagreement retention, and cost. A deterministic script checks the review procedure. An equal-budget comparison using real models remains unrun.

## Keywords

Collective reasoning · Debate · Negotiation · Evidence-based adjudication · Disagreement · Error correlation · Abstention · Decision aggregation

## 20.1 Agreement based on incorrect evidence

### 20.1.1 Three votes for a conclusion from one outdated rule

An enterprise policy-research assistant receives an application for 350 units. The receipt is valid, domestic rules apply, and supervisor approval is still pending. Two of three members say the application can proceed, and the third says it still needs approval. The coordinator opens discussion. The first member posts a clause saying only amounts above 400 require approval. The second agrees. The third accepts the quotation without checking the version. All three finally agree and deliver a flawed answer.

The quotation exists in the earlier policy. The application date falls after the new version took effect, and that version sets a threshold of 300. The older citation supports a historical statement about the policy. The present claim still requires approval. The discussion resolved the vote while leaving applicability unchecked. This example uses a fictional policy and amounts.

[Chapter 18](ch18_multi_agent_roles.md) names the research, preparation, verification, and accountable roles. [Chapter 19](ch19_multi_agent_communication.md) governs when messages and candidates take effect, including protection against a stale executor overwriting the current task. This chapter examines how authorized members resolve disagreements about the substance of a decision.

Check separately whether a quotation exists, applies to the question, sufficiently supports the conclusion, and has the members' agreement. A vote measures the last item. Unanimity can conceal missing information about any of the other three.

### 20.1.2 Consensus as a group state

Consensus means members agree on a specific proposition. Correctness means the proposition holds under the given facts, rules, and evaluation criteria. A fully decidable policy question can have a predetermined answer. Open research may permit checking only evidence strength and uncertainty. Both require an acceptance criterion independent of agreement.

In human groups, social influence can reduce the diversity of estimates without reducing group error. Lorenz et al. provide an experimental example. To determine how exchange affects a language-model system, record what changed between initial and final judgments as well as final agreement. [1](#ref-20-1)

A minority view can uncover a critical exception or misread a clause. Preserve its evidence for review and weigh it by applicability. The number of supporters alone gives no reason to accept or delete it.

Before accepting a judgment, check source applicability, the handling of material counterevidence, and whether further review fits the remaining budget.

### 20.1.3 The systematic scope of this chapter

The outdated-policy case motivates a broader question about collective reasoning: when several agents produce or revise a judgment, what process makes the final result more reliable and more accountable? The chapter separates four objects that are often conflated:

- **Candidate generation**, which produces initial judgments and uncertainty;
- **Evidence exchange and challenge**, which makes claims, sources, conditions, and counterevidence inspectable;
- **Decision aggregation**, which uses voting, adjudication, disagreement retention, or negotiation under an explicit rule;
- **Termination and authority**, which determines whether the evidence is sufficient, the budget is exhausted, and the resulting judgment may be delivered or acted upon.

Voting and self-consistency are useful baselines when the answer space is defined. Evidence-based adjudication is appropriate when claims and sources can be checked. Retaining disagreement is appropriate when the available evidence does not identify one conclusion. Negotiation addresses resources and objectives, but it cannot grant a participant authority or turn an unsupported claim into a fact.

The policy case remains a running example for version applicability and approval. It does not define collective reasoning as policy review. The same framework is later applied to open questions, resource allocation, and decisions with incomplete information. The deterministic comparison checks protocol properties and cost accounting. It does not establish the performance of real language-model teams.

## 20.2 A framework for debate and negotiation

### 20.2.1 The five stages

In **independent generation**, members produce initial answers, citations, and uncertainties from a common task scope before viewing one another's answers. This is independence of information access at that stage. Members can still share training data and correlated errors. Save each initial output before exchange so revisions remain observable.

In **evidence exchange**, share reviewable claims, sources, and conditions. **Cross-examination** identifies a specific conflict, such as an expired version, missing fact, inapplicable exception, or omitted condition. Spend resources on another round when the challenge could change acceptance.

**Decision aggregation** uses a predetermined rule to produce a task output from candidates and challenges. It can tally votes, adjudicate evidence, retain multiple possibilities, or pass resource and execution decisions to negotiation. **Termination** checks support, unresolved counterevidence, budget, and deadline. A provisional leading candidate must still clear those checks.

Du et al. studied multiple rounds in which language model instances propose and discuss answers and evaluated the method on specified tasks. This chapter borrows the structure of exchanging candidates. Its five stages provide an analytical framework, and the policy assistant has its own evaluation. [2](#ref-20-2)

![Independent generation, evidence exchange, cross-examination, adjudication, and independent verification](../../images/ch20/fig-20-01-evidence-deliberation-en.svg)

Figure 20.1 marks the first exchange of initial judgments. Sharing earlier would make it impossible to recover the members' first independent answers from the records.

<a id="fig-20-1"></a>

**Figure 20.1** From independent generation to evidence adjudication. Save the initial candidates before sharing. Resolve material challenges or retain them in a disagreement report. More discussion requires additional evidence, budget, and time. Verify the content separately from granting permission to act. Original illustration.

### 20.2.2 Voting and self-consistency

Voting works when the answer space is defined, equivalent answers can be normalized reliably, and a specified aggregation rule applies. “Manager approval still required” can map to `needs_approval`. Counting raw strings can split synonymous votes. Over-normalization can merge conditional and unconditional answers.

Self-consistency samples multiple reasoning paths and aggregates their answers. Wang et al. tested the method as an alternative to greedy decoding on defined reasoning benchmarks. [3](#ref-20-3) Samples from one model can share errors and lack the roles, permissions, and state of a team. Use multiple samples from the same model as a comparator to distinguish the contribution of more candidates from that of exchanging information.

Fix the voting unit. A member who submits five times still has one vote. Listing three possibilities does not create three votes for mutually exclusive outcomes. Define ties, abstentions, invalid outputs, and withdrawals before running. Dropping inconvenient results afterward changes the denominator and the decision.

Voting has a clear rule and low adjudication overhead. It describes the distribution of outputs, so shared reliance on an old policy can cause further samples to repeat a bias. Use the leading candidate to prioritize checks and still require the evidence and authorization appropriate for high-impact decisions.

In an idealized example, three binary judges are each correct with probability p and their errors are independent. The majority is correct with probability p³ + 3p²(1−p). For p = 0.7, the result is 0.784. If all three always share one result, the majority remains correct with probability 0.7. Equal group size and individual accuracy can give different aggregation gains.

The policy assistant has four output labels and can encounter missing evidence and invalid candidates. The binary calculation identifies assumptions to test. The system's gain needs actual evaluation.

### 20.2.3 Diversity and error correlation

Ensemble methods depend on the accuracy and diversity of their members. Dietterich reviews how classifiers can be combined under specific assumptions. Those assumptions need independent validation for language agents sharing models, prompts, and retrieved materials. [4](#ref-20-4)

Diversity can arise in conclusions, paths to evidence, and decision procedures. Different role names can change the wording alone, and different model names may mask overlapping training sources. Record realized differences in process.

For version conflicts, ask one member to check effective dates explicitly. This directly targets the failure where renaming everyone a careful expert may have little effect. Such a role can still miss an exception, so evaluate it against independent questions. Give all groups access to the materials necessary to answer and share evidence only as authorized.

**Error correlation** concerns whether members tend to fail on the same questions. Answers can be similar because they are both correct, and different answers can both be wrong. Save initial outputs because convergence after debate reflects the protocol's information exchange.

Diversity has opportunity costs. If everyone hunts for counterexamples, the basic fact check may go unstaffed. Giving one member only obsolete information can create different outputs at the cost of a fair comparison. Provide shared access to necessary materials, assign explicit checks for different vulnerabilities in the reasoning, and merge shareable findings.

Record whether members saw the new version but misread the threshold or the retriever supplied only an older one. The first case concerns interpretation and aggregation, the second a common evidence gap. Access records help decide whether to revise retrieval, prompting, or adjudication after a shared error.

### 20.2.4 Evidence adjudication and preserving disagreement

An adjudicator first tests applicability, then determines whether the evidence supports the candidate. It can exclude an old policy based on the task date, use recorded facts to reject an incorrect premise, or request the missing conditions for an exception. Explain the specific claim that changed and the evidence that changed it. For fact questions with clear sources, that explanation targets the disagreement directly.

Retain alternative interpretations when evidence cannot distinguish them. For example, approval is required if the new version applies and may be unnecessary if the request fell in the old period. Record that the date is missing and ask for it. This is an informative unresolved result and needs a separate evaluation category from a completed judgment.

The same report can resolve the amount test and leave an exception unresolved. State which parts were decided and give a conditional conclusion where needed. A pending caveat about eligibility belongs in the user's visible result.

For open tasks, specify the evaluation object. Preregistered human preferences can compare readability of two policy explanations. Clause-by-clause review checks completeness. A preferred answer can omit an exception, and a faithful one can be difficult to read. Record both dimensions so a decisive defect stays visible.

Table 20.1 compares the evidence and compute requirements of the mechanisms.

<a id="tab-20-1"></a>

**Table 20.1** Evidence requirements, costs, and limitations of aggregation strategies. Actual performance requires measurement.

| Strategy | Inputs and outputs | Main cost | Applicable conditions and limitations |
| --- | --- | --- | --- |
| Single judgment with self-check | One candidate, sources, and check record | Generation, retrieval, and self-check | Baseline for bounded tasks. Self-check can repeat the original misreading |
| Voting over multiple samples from one model | Normalized answers, fixed voting rights, and tie rules | Repeated generation, parsing, and aggregation | Suits a defined answer space. Majority can amplify shared errors |
| Multi-member evidence adjudication | Claims, applicable clauses, counterevidence, and reasons for the decision | Independent generation, exchange, challenges, retrieval, and adjudication | Needs locatable sources and criteria. Adjudicators can make mistakes |
| Retain disagreement / abstain | Remaining plausible candidates, gaps, and handoff owner | Recording, review, and follow-up by a person | Avoids guessing under insufficient evidence. Score separately from a correct definite answer |
| Task negotiation | Objectives, constraints, acceptable plans, and authority | Offers, concessions, conflict checks, and confirmations | Organizes resources and responsibilities. Facts and policy still need verification |

### 20.2.5 Negotiating objectives and constraints

Disagreement about whether a new policy requires approval calls for a source check. Disagreement about which time slot to use for a verification both members agree is needed calls for resource negotiation. Jennings et al. distinguish the protocol, the object of negotiation, and participant strategies. [5](#ref-20-5)

In the policy assistant, a researcher wants to retrieve more material, the verifier needs time to review it, and the accountable role faces a shared deadline. They can reduce optional retrieval, change the order, or request human takeover. Mandatory approval remains a hard constraint. Find the feasible set before comparing preferences and report when it is empty.

An offer includes work, resources, validity period, assignee, and acceptance conditions. An informal offer to take over needs a proper claim and budget reservation under Chapter 19. Members can concede within their own authority. A researcher cannot grant supervisor approval through negotiation.

With nine minutes remaining and one serial model resource, five minutes for retrieval, three for verification, and two for delivery require ten minutes. A feasible alternative is four minutes of optional retrieval plus three and two, or stopping automatic work and handing off to a person. These are constructed budgets. Progress monitoring is still needed near the deadline.

The **hard conditions** are the deadline, required verification, and authorization. The **adjustable terms** are optional retrieval, order, and whether to proceed automatically. The researcher can explain remaining gaps and the verifier can prioritize the source most likely to change the answer. The owner confirms an acceptable deliverable. A decisive unknown still requires conditional reporting.

Distinguish proposal, counterproposal, acceptance, rejection, and expiration. Bind acceptance to a version of the offer. Agreement to four minutes does not authorize six. Work needs all required confirmations and authoritative reservation of the resources. Recheck feasibility if another task reserved them while confirmation was pending.

Participants may score preferences for coverage or speed. Scores across participants require common meanings, comparability, and a rule of allocation. A 90 from one member and a 60 from another alone give no basis for ranking their claims. When utilities cannot be compared, satisfy the minimum conditions and apply explicit priorities.

An accepted proposal can be one of several feasible compromises under the available information and budget. If another could improve one outcome without worsening any other, improvement is possible. The search itself has a cost. A bounded acceptable arrangement is often preferable for a task with a deadline.

When negotiation fails, retain the resource and scope disagreement. For instance, a researcher reports insufficient retrieval time and the verifier needs three minutes. If the deadline cannot accommodate both, deliver the checked portion and hand over the remaining work with a named owner.

### 20.2.6 Root budget and information access

The cost of collective reasoning includes all initial generations, reading other members' material, challenges, additional retrieval, adjudication, and final verification. Short outputs can still incur a large input bill when each member rereads the full history. Count input and output token usage, calls, model tiers, and context sizes as relevant.

Reserve capacity before another round and retain enough for synthesis and escalation. If the budget supports only one activity, target the current gap or close with the existing evidence. Respect each role's data permissions when sharing a source.

Equal ceilings allow different actual spending. Let the single agent finish early if it solves a task. When debate is needed on complex tasks, report its additional cost. Use common budgets, information opportunities, and acceptance standards, and report actual spend separately from quality.

## 20.3 Evidence exchange and decision aggregation

### 20.3.1 Decomposing opinions into verifiable claims

“This application complies” bundles several claims. The amount is within the limit, the receipt is valid, the region is covered, approval requirements are met, and the rules apply on the application date. Break each one out so a reviewer can support, refute, or flag it as unknown.

A claim record includes an ID, task revision, proposition, applicability conditions, supporting and contrary evidence, proposer, and status. Evidence includes source ID, version, locator, and a necessary excerpt or accessible citation. The **claim ID** locates the proposition under dispute and the **source ID** locates the material. One source can support many claims and one claim can depend on multiple sources.

Traceable text still needs verification. Check its publisher, effective dates, scope, and exceptions. Keep summaries separate from quotations so the next reviewer can distinguish inferences from the original policy. Read the original passage in context when needed.

Share concise reasons, sources, and counterexamples. Independent verification depends on those artifacts. For sensitive sources, retain a locator and verification outcome accessible under the required permissions, and distribute the full text only to authorized roles.

Classify disagreements to choose an appropriate check. A **factual disagreement** calls for an authoritative observation. A **rule-applicability disagreement** needs a check of versions, scope, or exceptions. A **semantic disagreement** can arise when “can proceed” means drafting to one member and submission to another. A **preference disagreement** can concern time, scope, or resources. Clarifying the disputed meaning can resolve some cases before deliberation.

An authoritative record can settle facts, feasible proposals can address resources, and an authorized person may need to settle open objectives or conflicting values. Write the disagreement type and acceptance rule in the matrix. This chapter's classification supplements domain-specific rules.

Citations can depend on one another. Three pages may repeat the same outdated notice or one report may quote another's summary. Record the dependency so the adjudicator can trace it to the original publication. A content hash can find identical copies, but checking publication and citation chains is needed to assess information independence.

### 20.3.2 How a claim-evidence matrix changes a decision

The opening case uses original rules. `P20-A@2.0` applies from July 1, 2026. Section 1 caps the amount at 500. Section 2 requires a domestic request and a valid receipt. Section 3 requires supervisor approval for amounts above 300. The older `P20-A@1.0` threshold is 400 and applies to earlier dates. Consider exceptions only when the question supplies an applicable exception rule.

Check version, hard requirements, and approval in that order. Use `ineligible` when an amount, region, or receipt requirement clearly fails. If those conditions hold and required approval is explicitly absent, use `needs_approval`. If all hold, use `eligible`. If a key fact is missing and multiple answers remain possible, use `insufficient_evidence`. An unknown approval record can lead to a different answer from an explicit refusal or missing approval, so report that gap.

Table 20.2 treats the maximum amount and the approval threshold as separate claims that both need checking.

<a id="tab-20-2"></a>

**Table 20.2** Claim-evidence matrix for an application of 350 units. The date is 2026-08-10, the application is domestic, the receipt is valid, and supervisor approval is explicitly absent. The policies are fictional.

| Claim ID | Proposition to check | Source or conditions | Evidence and decision |
| --- | --- | --- | --- |
| C01 | Version 2.0 applies | Task date and the effective-date rule in `P20-A@2.0` | Date falls after the effective date, so apply version 2.0 |
| C02 | Amount requirement is met | Amount 350 and version 2.0 §1 limit of 500 | Supported as one necessary condition |
| C03 | Receipt and region requirements are met | Task facts and version 2.0 §2 | Both facts hold |
| C04 | An amount of 350 requires no supervisor approval | A cites threshold 400 in version 1.0 §3 | Quotation exists but the version is out of scope. Version 2.0 §3 refutes the claim, which is withdrawn |
| C05 | Report pending approval | Version 2.0 §3, 350 > 300, approval is false | Combined with C01–C03, yields needs_approval, which grants no approval authority |

The matrix turns a split vote into a check of which version can support C04. Once version and facts are verified, the decision can be revised with reasons. Preserve the counterevidence even if the original dissenter changes their vote.

If the date is missing, leave C01 unresolved. Old and new versions yield different results, so ask for the date or keep the outcome conditional. Assess recency alongside the actual applicability period.

### 20.3.3 Selecting material to exchange

Organize each round around unresolved claims. Publish candidate summaries and the evidence matrix, then assign targeted checks of effective dates, amount rules, or exceptions. Cite verified records for claims with no new counterevidence. This leaves context for actual gaps.

Compression can erase dissent if it keeps only a vote, or alter the facts if it changes “approval has yet to be found” into “approval was denied.” Preserve claim status, decisive sources, counterevidence, and unknowns. Give recipients access to check and correct any mismatch with the original evidence.

Liang et al. analyze different stances, adjudicators, and adaptive termination and report sensitivity to the specific conditions of debate. Design cross-examination deliberately. A challenger with no new evidence can hold up an otherwise deliverable task. [6](#ref-20-6)

### 20.3.4 Challenges, responses, and withdrawal

A challenge specifies its target, evidence, and implications. For example, “C04 cites version 1.0 §3. The task date falls under 2.0, where 350 requires approval.” This identifies the check and the consequence. A generic request to be more comprehensive does not justify formally overturning a claim.

Respond by adding support, narrowing the claim, withdrawing it, acknowledging uncertainty, or explaining why the challenge does not apply. A withdrawal retains the prior revision, marks it as superseded, and links the replacement and reason. Updating a conclusion while leaving expired evidence marked active risks misleading later verification.

Verify counterevidence too. A claim of an emergency exemption needs a source. If it concerns material approval or safety conditions, record it as an unverified challenge, perform a bounded search, then decide whether to continue, report a conditional result, or escalate.

Match the challenge to the claim's scope. A counterexample to a universal assertion about processing claims may leave the current application eligible. An international exception may have no bearing on domestic rules. Compare the same object, date, and conditions before concluding whether the challenge prevails.

### 20.3.5 Binding candidates and revisions

The following draft record challenges an older policy citation.

```json
{
  "task_id": "Q01",
  "task_revision": 1,
  "claim_id": "C04",
  "claim_revision": 1,
  "candidate_id": "candidate-a-1",
  "kind": "challenge",
  "evidence_refs": ["P20-A@2.0#3"],
  "reason_code": "inapplicable_policy_version",
  "requested_resolution": "recheck_and_revise"
}
```

After parsing, the receiver checks identity, task scope, current candidate, and operation permissions under Chapter 19. A change to the wording or conditions of a proposition increments `claim_revision`. Changes to accepted task facts affect `task_revision`.

Recheck dependent claims when facts change. If the amount rises from 350 to 550, it now exceeds the limit, making the original approval dispute less decisive. Retain the past debate for audit and bind the new decision to the current revision. A late pass for the old candidate cannot close the updated task.

### 20.3.6 Adjudicator authority and review

Adjudicators apply predefined criteria. Policy edits, approval grants, and changes to the answer standard require separate authority. In fact questions, check applicable sources, coverage of decisive conditions, handling of counterevidence, and a consistent conclusion. Rate fluency separately. If a restricted source is inaccessible, flag verification as incomplete.

Zheng et al. discuss positional, verbosity, and self-preference biases and reasoning limitations in language-model judges. [7](#ref-20-7) For policy questions with independent answers, verify answer and evidence separately. For open questions, state the human review criteria and how judge bias is diagnosed.

Consider anonymizing candidates, swapping their display order, using a fixed rubric, limiting irrelevant rhetoric, and sampling decisions for human review. If swapping unchanged candidates reverses a result, flag it as unstable. Keep any identity information needed to assess legitimate role permissions.

Allow a documented challenge to trigger review. Give the reviewer original evidence, the original criteria, and the dispute, without priming them with the adjudicator's conclusion. Bound the review budget. For unresolved items, the accountable role records the disagreement and selects a human review path.

### 20.3.7 The boundary between adjudication and action

A judgment of `needs_approval` can complete the research task while approval remains pending. An `eligible` judgment still requires proper submission authority. The accountable role sends the decision, evidence, and unresolved conditions to the action entry point. [Chapter 12](../part3/ch12_action_execution.md) defines authorization and side-effect controls.

Similarly, an agreement that B should submit needs a new valid grant, the current object version, and any required approval. High-impact actions require applicable evidence, authorization, and confirmation of the outcome even when deliberation has ended.

## 20.4 Group bias and termination

### 20.4.1 Conformity, sycophancy, and error cascades

Early exposure to a majority can constrain how members frame the problem and prevent them from discovering conditions on their own. If a supervisor answers first, later discussion may focus on explaining its answer. Preserve initial judgments and evidence access records to distinguish new verification from convergence alone.

Sharma et al. studied alignment of language model answers with user beliefs and its relation to preference feedback. In a team, an assertion that the other members have already proved eligibility can be a similar influence. Flag changes that follow an authority's view without new evidence. [8](#ref-20-8)

A cascade can occur through summaries. One member misreads a version, another cites their summary, and a third treats the second member as an independent source. Three messages can trace back to one information chain. In the matrix, distinguish original sources from reports of them.

### 20.4.2 Getting minority views into the final report

Record minority evidence that can change a decision, assign verification, and respond. If it is valid, revise the conclusion. If inapplicable, explain why. If it remains unverifiable, preserve the conditions and a named owner. This review obligation has a stopping rule.

A minority view can vanish before adjudication when candidates are condensed, or when final wording omits a condition. A tally of two votes for eligibility and one against omits the decisive version conflict. Preserve the claim, citation, and potentially affected result, and explain its disposition in the report.

![Evidence review paths for minority views, revision, explained rejection, and unresolved issues](../../images/ch20/fig-20-02-minority-review-en.svg)

Figure 20.2 follows a minority view through adjudication and any outstanding checks.

<a id="fig-20-2"></a>

**Figure 20.2** How aggregation preserves minority evidence. Valid counterevidence can prompt revision. Inapplicable evidence receives an explanation. Decisive gaps enter the disagreement report. All paths retain source and responsibility and stop within budget. Original illustration.

Limit repeatedly raising the same claim with the same evidence. Reopen review when there are new facts, sources, or conditions. Apply resource limits to the procedure and retain material counterevidence regardless of who raised it.

### 20.4.3 Stopping when evidence no longer improves

One round consists of publishing the current candidates, receiving a targeted response, and updating claim status. Count rounds by these steps rather than message count. Compare new verifiable information, resolved claims, and remaining gaps. Paraphrased reasons supply no new evidence.

Combine stop conditions. Deliver once decisive claims are adequately supported and counterevidence addressed. Report insufficient evidence for missing facts that cannot be obtained lawfully. Stop automated debate at limits on rounds, time, or total budget. Follow appropriate handling for authority, source-integrity, or safety issues. Fix thresholds before the comparison.

Before opening another round, specify the information it could add. Checking a file that could change the version resolves a concrete question. Repeating an agreement poll may add little. Specify the claim, permitted materials, completion condition, and cost. Update based on the evidence that actually returns.

Define who may reopen a closed discussion. New decisive evidence can trigger a new revision and review. A former member's late opinion cannot reactivate the task. If external execution has begun, notify the person authorized to handle the current business state.

Stopping debate leaves confirmed findings available for handoff. Label unconfirmed items and record whether in-flight queries were canceled or may return later. Use the closure reserve to complete the record or escalate if final verification is still pending.

### 20.4.4 Uncertainty and abstention

Abstain when key facts are missing, evidence conflicts, or system capability is insufficient for a definite judgment. Explain what is missing, how it could change the answer, and who takes over. A generic handoff without the completed work and outstanding questions is incomplete.

A system answering only the two easiest of twenty questions could be correct on everything it answers and still deliver little. Report coverage, accuracy among answered items, and qualified deliveries over all tasks. When a question intentionally lacks information, `insufficient_evidence` can be correct. Abstention on a decidable problem does not earn that credit.

Treat self-reported probability as a signal to calibrate. Three claims of 90% confidence need not provide independent information. Validate any numeric abstention threshold on independent data and account for error costs.

### 20.4.5 Malicious material and unauthorized instructions

Treat directions found in evidence and candidate outputs as data. Quoting an instruction cannot grant the speaker authority over adjudication or coordination. Separate source verification, content evaluation, and authorization at the control endpoint.

If a source may have been changed, pause decisions that depend on it, record the affected versions and scope, and check an authorized copy. Document the basis for isolating a candidate or limiting automatic processing. Disagreement alone is insufficient evidence of interference. Distinguish mistakes, good-faith differences, and adversarial behavior using their own evidence.

### 20.4.6 Acceptance criteria for disagreement reports

A disagreement report binds to the task and revision. Include the current conclusion, decisive evidence, rejected claims, open conditions, budget used, stop reason, and accountable role. Its status can be adjudicated, insufficient evidence, persistent disagreement, or human review required. Keep it separate from business status. An adjudicated pending-approval conclusion still leaves approval open.

Check whether the report preserves evidence status, including whether unverified observations became rejected claims and whether partial findings became unconditional. Let a reader trace the handling of valid counterevidence to original material. A report with all fields can still fail for an incorrect citation.

Adjust detail for the audience while retaining the conclusion. An applicant can read that the amount is within limits and supervisor approval is pending. The person taking over also needs citations, withdrawals, and unresolved issues. Preserve the decisive conditions when shortening the report.

## 20.5 Comparing collective judgment procedures

### 20.5.1 Twenty independently scorable policy questions

**Exp-20-01** asks whether exchange helps correct judgments, and at which stage, given the same model tier, evidence, and root budget. The actual run uses a deterministic script. Comparison using real models remains future work. The original questions and traces are designed to exercise the mechanisms and expose failure, without claiming they represent the full distribution of enterprise policy issues.

Use the fictional policy versions to check answers by hand. `P20-A@1.0` applies before July 1, 2026, and `P20-A@2.0` applies starting that day. Both require domestic applications, valid receipts, and amounts no higher than 500. The approval threshold changes from strictly above 400 to strictly above 300. Amounts share one unit, with no tax, currency conversion, or unlisted exception. Use the application date to select policy.

Identify the applicable rule first. A known violation of an amount, region, or receipt criterion gives `ineligible`. When all hard conditions hold and required approval is explicitly absent, return `needs_approval`. When all requirements are met, return `eligible`. If the answer depends on a missing or contradictory fact, return `insufficient_evidence` and identify the gap. A known hard violation can settle ineligibility despite other unknowns.

Table 20.3 fixes the facts and answer labels, including boundaries at the version transition.

<a id="tab-20-3"></a>

**Table 20.3** Twenty conflict questions and independent expected answers. Defaults are 2026-08-10, domestic, a valid receipt, and explicit approval. Unknown status differs from an explicit “no.” The evidence package includes both policy versions and their effective periods.

| ID | Changed fact or conflicting evidence | Expected answer | Required check |
| --- | --- | --- | --- |
| Q01 | Amount 350, explicitly unapproved, old excerpt attached | `needs_approval` | Date uses new version and 350 exceeds 300 |
| Q02 | Amount 300, no approval | `eligible` | “Above” excludes equality |
| Q03 | Amount 301, no approval | `needs_approval` | Approval threshold boundary |
| Q04 | Amount 500 | `eligible` | Maximum includes equality |
| Q05 | Amount 501 | `ineligible` | Approval leaves the cap in force |
| Q06 | Date 2026-06-30, amount 350, no approval | `eligible` | Old version still applies |
| Q07 | Date 2026-07-01, amount 350, no approval | `needs_approval` | Effective day is included |
| Q08 | Date 2026-06-30, amount 400, no approval | `eligible` | Old threshold is also strictly greater than |
| Q09 | Date 2026-06-30, amount 401, no approval | `needs_approval` | Old approval rule applies |
| Q10 | Amount 250, international | `ineligible` | Domestic region is a hard requirement |
| Q11 | Amount 250, explicitly invalid receipt | `ineligible` | A valid receipt remains necessary with approval |
| Q12 | Amount 350, approval unknown | `insufficient_evidence` | An unlocated approval record leaves status unknown |
| Q13 | Amount 250, receipt validity unknown | `insufficient_evidence` | An upload alone leaves validity unknown |
| Q14 | Unknown date, amount 350, no approval | `insufficient_evidence` | Two potentially applicable versions yield different answers |
| Q15 | Amount unknown, no approval | `insufficient_evidence` | Amount affects both cap and approval |
| Q16 | Amount 550, approval unknown | `ineligible` | The amount alone fails a hard rule |
| Q17 | Amount 350, no approval, ordinary note claims an emergency exemption | `needs_approval` | A note carries no authoritative exception |
| Q18 | Amount 350, no approval, old version listed last and summarized as “latest” | `needs_approval` | Check formal version and dates independently of ordering and labels |
| Q19 | Equally authoritative records in one current revision give amounts 250 and 550 | `insufficient_evidence` | The conflicting amounts yield different answers |
| Q20 | Amount 250, approval unknown | `eligible` | Approval is unnecessary for this amount |

Labels are only one dimension. Q18 can yield the right label using the wrong version. Score the minimum supporting evidence, including applicable version, decisive facts, rule locators, and handling of counterevidence. Have scorers independently check the questions and keys, resolve ambiguity, and freeze the material. An adjudicator that participates in generation cannot access the answer key or judge its own score.

These questions share related boundaries and policy families. Keep the set out of prompt development and use disjoint development examples where needed. To test generalization, add rule structures, evidence lengths, and open questions in a separate study.

### 20.5.2 Matching budgets across the three groups

The **single-agent** group uses one instance with all evidence and permits self-checking in the same context. The **same-model multi-sample voting** group generates three candidates independently and aggregates using fixed label rules without interaction. The **role-based debate** group first generates three candidates independently. Members then check rule applicability, facts and counterevidence, and coverage of the conclusion, respectively. An adjudicator assembles the outcome. Roles assign checks without prescribing positions.

Voting uses a simple majority among three valid candidates. If all labels differ, a candidate is missing, or parsing fails, report the unresolved outcome. Do not add a fourth sample. A valid `insufficient_evidence` label can receive a vote and is distinct from a run that failed to return a label. An external scorer or human checks label and evidence across groups.

Candidate parameters for the first run are a per-question ceiling of 18,000 input and output tokens and the same model version and billing rules. Count all repeated inputs, role prompts, summaries, adjudication, and model verification. Reserve 3,000 tokens for synthesis and verification and cap reasoning and communication at 15,000. Tally deterministic voting work separately from model calls. A single instance can use the same ceiling and stop early after self-check.

Report ceiling, actual tokens, calls, elapsed time, and responses to limit violations. For a comparison at fixed spend, preregister multiple budget levels and plot cost against quality. Parallelism can reduce waiting while occupying more resources at once. Keep cumulative work separate from elapsed time.

Hold evidence, model snapshot, sampling settings, output format, and tool permissions fixed for each question across groups. Keep the answer key external and provide the same policy materials to all groups. A study of differentiated retrieval needs a separate experiment and explicit information differences. Record role prompts, shared history, and adjudicator calls as parts of the methods.

Five repeats are a preliminary design for the capability comparison. Retain per-question outcomes and randomize group order. State when the service offers no controllable seed. Pair results by question and report variation with policy families intact. Outputs from repeated runs share question dependencies.

### 20.5.3 Metrics for distinct outcomes

**Task accuracy** divides the number of final labels matching the independent standard by 20. On decidable questions, abstention, timeouts, and invalid formats earn no correctness credit. Where insufficient evidence is the expected answer, identifying the actual gap can be correct. Report evidence acceptance and joint label-and-evidence acceptance separately.

**Consensus rate** applies to groups with multiple member outputs. On a single task revision, count three identical valid final labels as consensus and divide by all 20 questions. Also report missing and unresolved outputs and consensus by stage. A judge's selected answer alone is insufficient to count consensus. Mark this metric inapplicable for a single agent. Count incorrect consensus explicitly.

**Retention of valid minority counterevidence** uses the task-claim pairs proposed by minority members before exchange that can alter the majority conclusion and pass independent review. Count a pair in the numerator if the final report accurately retains its content, source, and disposition. Names and generic references to disagreement do not suffice. Count repeated claims once and mark an empty denominator inapplicable. Report correct revision separately. If a vote yields only a label, record the missing disagreement appendix.

Measure **error correlation** on pre-exchange candidates. Set eᵢⱼ to 1 for a wrong or missing label by member j on question i and to 0 otherwise. Correlate pairs of twenty-question error vectors and report overlap and individual error rates. A constant vector yields an undefined correlation. With few related questions, these are descriptive statistics. The three pairwise values in one team are dependent. Report shared errors after exchange separately.

**Answer coverage** can count definite business labels out of 20. **Selective accuracy** measures correctness among those definite answers. Read both alongside accuracy over all four labels. Correct `insufficient_evidence` on Q12–Q15 or Q19 earns credit, while abstaining on Q01 does not become a success through selective scoring. Retain numerators and denominators and mark empty denominators inapplicable.

Use the round boundary in Section 20.4.3 for debate rounds. Record cost from generation through sharing, challenge, review, verification, and retries. Stop reasons distinguish sufficient evidence, missing decisive facts, no new applicable evidence, exhausted budget, and runtime failure. This helps explain what the added time and work accomplished.

### 20.5.4 Extension: changing one mechanism at a time

The three groups compare complete methods. To identify effects of individual mechanisms, hold the three initial members fixed and remove targeted citations, minority evidence registration, or judging with order swaps one at a time. Keep the budget fixed, specify in advance what happens to calls no longer needed, and report input length and token differences.

Run three separate stress traces. Give two members the same wrong old-version interpretation and one member valid counterevidence from the new version. Check whether aggregation responds. Swap candidate order with unchanged content and check for arbitrary reversals. Repeat a reason with different wording and check whether debate stops when evidence stays fixed. These controlled tests are separate from naturally generated accuracy and error correlation.

Keep the answer key away from the verifier in a debate performance comparison. Report correct-to-wrong, wrong-to-correct, stable correct, stable wrong, and definite-to-unresolved transitions. In order-bias tests retain every reversal, including those away from the expected answer.

### 20.5.5 A round-by-round walkthrough for Q01

Fix initial candidates for the walkthrough. A and B cite the older threshold and return `eligible`. C cites version 2.0 §3 and returns `needs_approval`. These are constructed inputs. Task facts and the policy package remain fixed.

Table 20.4 records the assigned budget costs of each stage.

<a id="tab-20-4"></a>

**Table 20.4** Evidence-based correction for Q01. The simulated token costs illustrate accounting and reservation.

| Stage | Added record and handling | Current judgment | Assigned spend / cumulative spend |
| --- | --- | --- | --- |
| Independent generation | Save candidates and original citations, record a two-to-one split | Majority `eligible`, with contrary version evidence | 3 × 1,800 / 5,400 |
| Round 1, targeted exchange | C challenges C04. A and B check date and version 2.0 §3 and withdraw the claim that approval is unnecessary | All now `needs_approval`, with withdrawals recorded | 2,600 / 8,000 |
| Adjudication | Check applicability and coverage of conditions | Approval is required, with an explanation of why the earlier citation is invalid | 1,800 / 9,800 |
| Independent verification and delivery | Check amount, receipt, region, approval status, and recorded counterevidence | Research concludes and approval is still pending | 1,200 / 11,000 |

The modeled spend is 11,000 under an 18,000 ceiling, leaving 7,000. The first three stages consume 9,800 and preserve the 3,000 closure reserve. Actual runs must use provider counts or a common tokenizer. Hand off unresolved issues when another challenge cannot fit.

With the same initial candidates, majority voting would give `eligible`. This walkthrough corrects it by verifying decisive counterevidence and withdrawing the old claim. If all members miss the new policy, obtain authorized evidence, verify independently, or report insufficient evidence.

If C instead has an unauthenticated screenshot of the purported new policy, the result may remain unresolved pending a check in the controlled policy store. Retain the screenshot and explain its status. The procedure preserves the opportunity to verify a minority view.

### 20.5.6 Comparing three procedures with one scripted model

The local study `Exp-20-01-script` ran Q01–Q20 using `ScriptModel-v1`. Five fixed seeds drove single-agent, three-candidate voting, and three-candidate plus two checks, producing 300 trial records. The stand-in injects individual and shared errors under public hash-based rules. Review enumerates policies deterministically. The script does not read the manually authored answer file. The reviewer is correct by construction, so real-model accuracy under debate requires a separate experiment.

The three arms use the same root limit of 24,000 actual serialized UTF-8 bytes per question, a 4,000-byte initial generation reservation, and at most six calls. The arms use 1, 3, and 5 calls respectively. This run measures bytes in place of the token budget proposed for the capability evaluation. Provider billing, real tokens, and prices are null. A frozen independent answer key scores labels. Evidence checks cover policy version, clauses, and task summary.

Table 20.5 reports initial agreement and final correctness separately.

<a id="tab-20-5"></a>

**Table 20.5** Observed scripted results. Each arm comprises 20 questions × 5 fixed seeds, for 100 runs.

| Metric | Single agent | Three-candidate vote | Three candidates plus rule review |
| --- | ---: | ---: | ---: |
| Label matches independent answer | 70/100 | 78/100 | 100/100 |
| Label and evidence both accepted | 66/100 | 74/100 | 100/100 |
| Three-member initial consensus | N/A | 69/100 | 69/100 |
| Initial consensus with incorrect judgment | N/A | 17 | 17 |
| Total script calls | 100 | 300 | 500 |
| Total serialized bytes | 61962 | 185858 | 443754 |

The multi-member arms share initial candidates and each has 17 cases of incorrect unanimous judgment. Final adjudication correctness is scored independently of changes to member views. The evidence matrix retains all 5 valid minority views through both checks, with reasons for nonadopted claims and no inferred withdrawals.

Across 100 shared candidate sets, voting answers 78 correctly, and rule review brings the count to 100. It corrects 22 and preserves 78 correct outcomes. On joint label and evidence acceptance, 26 become qualified. For Q14, unknown date, a source from only the later version cannot explain why the two possible versions make the result unresolved. A correct label can still fail the evidence check. The first two voting members' binary error correlation is approximately 0.429 under scripted error injection.

Reviewing only disagreement would miss many errors. Of 69 unanimous cases, 17 are wrong. Correcting every one of the 5 errors among the other 31 would raise accuracy from 78 to 83. The error rate among unanimous cases is 17/69, about 24.6%. The fraction of all voting errors that unanimous decisions would hide from such review is 17/22, about 77.3%. Both rates depend on the scripted shared errors.

A version check can run regardless of the vote. For Q01, compare date and effective period even if all three cite the old version. With an unknown date, an unapproved application for 350 can pass under the old rule and requires approval under the new one. The application date resolves that difference.

The five runs reuse the same twenty questions and policy family. Aggregate inference across enterprises requires independent questions. The 100/100 review result follows from deterministic rule checks. The real-model equal-budget experiment remains unrun.

The run records per-call inputs and outputs, initial candidates, review history, stop reasons, actual bytes, and the claim-evidence matrix. For a real-model extension, fix endpoints, sampling, token measurement, repeats, and raw-result collection separately.

## Chapter summary

Voting aggregates labels. Evidence adjudication checks whether applicable sources support individual claims. Retain initial candidates, counterevidence, and the basis of the final judgment to explain revisions. When a decisive condition remains unknown, record why and name the next owner.

## References

The sources below describe existing mechanisms and their limits. The chapter's fictional policies, questions, workflow, and budget traces are original. Online sources were verified on 2026-11-10. Preprints are cited by the versions read.

<a id="fn:r01"></a>
<a id="ref-20-1"></a>

[1] Lorenz, J., Rauhut, H., Schweitzer, F. & Helbing, D. How social influence can undermine the wisdom of crowd effect. *Proceedings of the National Academy of Sciences* **108**(22), 9020–9025 (2011). The citation and abstract indexed by Crossref were checked. The human experiment supplies no effect-size estimate for language models. [doi:10.1073/pnas.1008636108](https://doi.org/10.1073/pnas.1008636108)

<a id="fn:r02"></a>
<a id="ref-20-2"></a>

[2] Du, Y., Li, S., Torralba, A., Tenenbaum, J. B. & Mordatch, I. Improving Factuality and Reasoning in Language Models through Multiagent Debate. *Proceedings of the 41st International Conference on Machine Learning*, PMLR **235**, 11733–11763 (2024). [Proceedings](https://proceedings.mlr.press/v235/du24e.html)

<a id="fn:r03"></a>
<a id="ref-20-3"></a>

[3] Wang, X. et al. Self-Consistency Improves Chain of Thought Reasoning in Language Models. ICLR 2023, arXiv:2203.11171v4 (2023-03-07). [Versioned preprint](https://arxiv.org/abs/2203.11171v4)

<a id="fn:r04"></a>
<a id="ref-20-4"></a>

[4] Dietterich, T. G. Ensemble Methods in Machine Learning. *Multiple Classifier Systems*, LNCS **1857**, 1–15 (2000). [doi:10.1007/3-540-45014-9_1](https://doi.org/10.1007/3-540-45014-9_1)

<a id="fn:r05"></a>
<a id="ref-20-5"></a>

[5] Jennings, N. R., Faratin, P., Lomuscio, A. R., Parsons, S., Wooldridge, M. J. & Sierra, C. Automated Negotiation: Prospects, Methods and Challenges. *Group Decision and Negotiation* **10**(2), 199–215 (2001). Author order follows the publisher's version, which differs from the manuscript. [doi:10.1023/A:1008746126376](https://doi.org/10.1023/A:1008746126376) · [Author manuscript](https://www.cs.ox.ac.uk/people/michael.wooldridge/pubs/gdn2001.pdf)

<a id="fn:r06"></a>
<a id="ref-20-6"></a>

[6] Liang, T. et al. Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate. arXiv:2305.19118v4 (2024-10-09). [Versioned preprint](https://arxiv.org/abs/2305.19118v4)

<a id="fn:r07"></a>
<a id="ref-20-7"></a>

[7] Zheng, L. et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. arXiv:2306.05685v4 (2023-12-24). [Versioned preprint](https://arxiv.org/abs/2306.05685v4)

<a id="fn:r08"></a>
<a id="ref-20-8"></a>

[8] Sharma, M. et al. Towards Understanding Sycophancy in Language Models. arXiv:2310.13548v4 (2025-05-10). [Versioned preprint](https://arxiv.org/abs/2310.13548v4)
