# Chapter 31: Agentic AI for Software Engineering and Knowledge Work

## Abstract

Patches and research reports require traceability to independently checkable requirements. This chapter distinguishes behavioral specifications, support for claims and accountable acceptance. It follows defects from reproduction to merge and claims from retrieval to citation. Ten miniature defects and five research questions illustrate the scope of fixed checks and the relation between candidate counts and review effort.

## Keywords

Software engineering · Knowledge work · Patch acceptance · Evidence provenance · Citation verification · Human review

## 31.1 Acceptance Evidence in Software and Knowledge Work

### 31.1.1 Deliverables and Grounds for Judgment

Software maintenance changes executable behavior. Knowledge work changes the claims available to a reader. Requirements often describe only the intended change. A repair must also preserve behavior on which existing callers rely. A synthesis must preserve the populations, periods and measurement conditions underlying the original findings. These preservation requirements limit how far local correctness extends.

A patch can be checked against exact input–output pairs, relations across inputs or differences between implementations. Exact examples aid reproduction. Relational checks cover inputs lacking individual reference answers. Differential checks expose unexpected changes. Since the old implementation can contain defects, the specification must still determine whether a difference belongs to the intended repair.

### 31.1.2 From Source Existence to Support for a Claim

A research report can be assessed one independently decidable claim at a time. Suppose a source reports a reduction in mean elapsed time on one dataset. Claiming that every user waited less changes both the statistic and the population. Accurate transcription from a genuine source leaves both generalizations unsupported.

Pairing a claim with its source passage permits separate examination of subjects, comparator, metric and qualifications. Several articles reusing one dataset cannot simply be counted as independent replications. Recording dependencies also identifies conclusions affected by later data revisions.

Input transformations provide partial checks when a full reference answer is unavailable. With a fixed snapshot and stable unique sort key, concatenating two consecutive ten-item pages should give the same identifier sequence as fetching the first twenty items at once. Sequence comparison also detects reordering and duplication. Ties without a secondary key can yield different legal orders. The specification must then define a tie-break or the check must permit ties.

A synthesis has a related invariant. Adding a preprint alongside the published account of the same trial should preserve the independent trial count. Follow-up duration may change if the publication adds observations. In both settings, what the transformation preserves determines which differences count as defects. Two outputs can still omit the same fact, leaving a need for independent examples.

### 31.1.3 A Boundary Fix That Leaves a Regression

Case-31-01 is an original case. An enterprise policy and ticket assistant has a rule that amounts reaching 100 require approval. The old implementation uses `amount > 100`, so a ticket for exactly 100 bypasses approval. The requirement supplies 100 as a failing input. The assistant changes the condition to `amount == 100`, runs that single example successfully, and reports that the issue is fixed.

The patch satisfies the immediate example but removes approval for 101 and larger amounts. The original bug omitted the equality case, while the new patch collapses an interval into one point. Diagnosis requires no speculation about the assistant’s reasoning. Compare the requirement, the conditions before and after the change, and inputs 99, 100, and 101. The correct candidate is `amount >= 100`. In this chapter’s runnable materials, D31-01 retains the original defect, an overfit candidate, and the correct reference candidate. Regression checks come from outside the candidate code. The exercise rejects the overfit candidate. Its remaining limitation is that three inputs cannot cover real amount types, currency precision, permissions, or ticket states.

This case separates three conclusions that are easy to conflate: candidate code has been produced; a particular test has passed; and the responsible owner has accepted a change that satisfies all conditions. The first is a generation fact, the second is execution evidence within a limited scope, and the third also requires interpreting requirements, reviewing scope, and assigning responsibility. Treating the first two as the third turns tool feedback into an unverified completion claim.

The original SWE-bench paper defines a repository-level task as an issue and code snapshot, a patch that can be applied, and execution of the associated tests. The original release contains 2,294 tasks from 12 Python repositories. This moves evaluation beyond isolated function completion. The paper also states that executing tests alone does not guarantee the reliability of generated code. This chapter cites the ICLR 2024 original definition, not another subset, later version, or current leaderboard [1](#ref-31-1).

### 31.1.4 A Report That Looks Complete

Case-31-02 is also a constructed example. A research assistant is asked whether coding assistants improve team efficiency. It returns a fluent conclusion, complete reference formatting, and a citation key that does not exist. A harder case uses a real paper to support the claim that all developers can accelerate. The first case is exposed during source registration. The second requires reading the source’s population, task, and results.

The initial assumption is that a report has evidence whenever it has citations. Symptoms include an unavailable source, a citation year that differs from the local version, and a conclusion whose population is broader than the study sample. Diagnosis proceeds from the sentence to the source, then from the source to the relevant page, section, and applicability conditions. The fix removes unsupported strong claims, binds each testable claim to a real source, and preserves uncertainty where evidence conflicts or is missing. The result is a report that can be checked, rather than one with a larger citation count. Sources themselves can be wrong, outdated, or biased, so researchers must still judge evidence quality.

Both task types involve the distance between producing a persuasive candidate and delivering an acceptable result. Software counterexamples usually concern inputs and behavior. Research counterexamples concern a sentence that does not match the source. This chapter handles them with two workflows and connects them through one recording principle: preserve versions, failures, human intervention, and unresolved issues.

## 31.2 Task Boundaries for Software and Knowledge Work

### 31.2.1 Software Deliverables: Requirements, Patches, and Acceptance Evidence

A software task should include at least a problem description, target behavior, repository baseline, permitted change scope, and acceptance conditions. “Fix the failing test” is ambiguous. The failure may come from a product defect, a faulty test, an incompatible environment, or a changed requirement. Before editing, state which behavior should be restored and which existing behavior must remain. In Case-31-01, behavior at 100 must change and behavior at 101 must remain. Both are requirements.

Context does not mean placing the whole repository into a prompt. The useful context explains how the change relates to the system: who calls the entry point, which parameter values are valid, what adjacent modules depend on, how relevant tests run, and which versions pin configuration and dependencies. The context package should include a baseline commit or content hash so later patches, tests, and reviews target the same object. If library versions or file contents change, old test output no longer proves anything about the new candidate.

A patch deliverable should let a reviewer see why the change was made, where it was made, how it is proved, and what remains undone. It needs an actual diff, a mapping from requirements to evidence, and checks that could not run. “Should pass” remains a hypothesis and must not be mixed with execution results. Abnormal exits, timeouts, zero collected tests, and installation failures should be listed separately. They are not automatically product defects and cannot be counted as acceptance.

<a id="tab-31-1"></a>

**Table 31.1** Patch acceptance: scope, tests, regression, and review

|Gate|Acceptance condition|Evidence to preserve|Handling when unmet|
|---|---|---|---|
|Scope and authorization|Changed paths are within the permitted task scope and requirements have not drifted|Baseline version, actual diff, permitted scope|Reject out-of-scope changes and open a separate change request when needed|
|Target test|The same trusted case fails before the fix and passes after it|Input, expected result, actual result, command, and exit code|Mark uncertain when not reproducible and inspect the environment first|
|Regression|Protected prior behavior still holds|Independent regression cases and per-case results|Retain the counterexample and rework|
|Integrity|The candidate has not weakened acceptance tests or CI requirements|Trusted baseline hash, collected cases, and diff|Stop approval and obtain a human explanation for test changes|
|Review|The responsible owner reviews the exact candidate version and resolves blockers|Candidate hash, review comments, and approval record|Keep the candidate pending and do not merge automatically|
|Post-merge check|The approved version is the target version and post-checks are complete|Target-state query, version, and check records|Query first when uncertain and avoid blind repeated writes|

These gates do not prohibit changing an incorrect test. They require the test revision to be an explicit, reviewable decision that explains why the old test no longer matches the requirement, what replacement evidence was added, and who can accept the change. A generator cannot set its own scoring standard by deleting a failing case.

### 31.2.2 Research Deliverables: Evidence Cards, Claims, and Synthesis

A research task first needs a bounded question. Is the object individual writing, repository work, or team delivery? Which tool year, experience level, and quality standard are under discussion? Without these limits, retrieval merges conclusions from different study designs into a promotional sentence. The question boundary determines inclusion and exclusion criteria and which sources can be compared.

A reviewable evidence card should record the source authors, title, year, identifier, original URL, local version, and access date. It should also identify the supporting page or section, study population, method, result range, and limitations, and record what the source cannot support. A writing score from one study cannot directly answer whether a software patch is mergeable, and a coding benchmark cannot prove that organizational adoption lowers total cost. These fields support evidence checking without prescribing a public field name.

A claim is the smallest verifiable reasoning unit in a report. “The system is faster, more accurate, and lowers review cost” contains at least three judgments that need separate checks. FActScore represents information in long text as atomic facts and evaluates whether each is supported by a given knowledge source. The original study mainly used biographies and Wikipedia and distinguished factual precision from information coverage. This method motivates splitting compound claims in this chapter, while conflicting studies, disputed conclusions, and inferential synthesis still require human judgment [4](#ref-31-4).

Citation checks also have levels. Source existence means that the publication exists. Metadata correctness means that the citation points to the version that was read. Content support means that the source can support the claim. Sufficient coverage means that no claim requiring evidence has been omitted. ALCE measures answer, language, and citation quality. Its citation recall and precision concern support relations between statements and materials and cannot be replaced by URL accessibility. Automated entailment also has errors, especially for partial support [3](#ref-31-3).

A knowledge-synthesis deliverable should explain relationships among sources instead of concatenating summaries. Results pointing in the same direction may come from different tasks, and opposing results may both be valid. If one study finds improved short-form writing while another finds longer completion times for developers familiar with large repositories, first check tasks, tools, participants, and metrics before deciding whether the results can be combined. When conditions are not comparable, write that the evidence comes from different settings instead of forcing one average improvement.

### 31.2.3 Recommendations, Controlled Execution, and Human Responsibility

A recommendation assistant receives materials and proposes a plan. A person carries context, runs commands, and checks results. This narrows direct writes but may leave substantial hidden labor to the user. A controlled-execution assistant reads, edits, and runs tools within an authorized scope. It can return errors to the next candidate earlier, but adds tool-permission, workspace-conflict, and acceptance-integrity problems. The two modes must be compared across the full workflow, not only by the latency of the first answer.

SWE-agent organizes browsing, search, editing, and execution feedback as an agent-computer interface and studies how its design affects repository-task performance. It supports this chapter’s emphasis on tool feedback and context organization. This chapter does not reproduce its model experiment and does not treat its benchmark improvement as current team productivity [2](#ref-31-2).

Humans make at least three decisions. The requirements owner interprets goals and exceptions. A maintainer or research reviewer judges the candidate and evidence. An authorization owner decides whether to merge or publish. One person may hold several roles in a small team, but records should still distinguish when each decision was made. A review assistant can identify risks or propose counterexamples. Approval responsibility does not disappear after another model call.

“Independent” first describes the control relationship between evidence and criteria. The generator cannot freely change the evaluation standard, the check can run repeatedly against a fixed version, and another person can inspect the conclusion. Switching models does not create independence automatically because models may share the same erroneous material. Protected deterministic tests can provide limited behavioral evidence independent of generation, but they cannot replace human judgment about requirements and maintainability. The simulated review gate in this chapter only selects candidates eligible for human review. It does not produce human approval.

### 31.2.4 Turning Work Requests into Reviewable Input Packages

A useful handoff lets the recipient answer, without reading the entire chat, what must be delivered, what may be changed, and how correctness will be known. Software and research tasks can organize materials around these questions, but their deliverables differ. Patch tasks center on behavior and code version. Research tasks center on question scope, sources, and argument. Too many attachments increase checking cost, so separate required materials from background reading.

For pagination defect D31-05, the requirement cannot say only “the second page returns an error.” The recipient needs to know that page numbers start at 0, page size is 2, input is `[0,1,2,3,4]`, and page 1 should be `[2,3]`. Behavior for page 0 and a short final page must also be explicit. This small data set contains three requirements: the start is determined by page number, the end by page size, and the last page may be short. Omitting one lets an assistant pass the target example without fixing the pagination rule.

An input package can be represented by a completed handoff table. The entries below are local constructed tasks and do not replace the book’s public task definition.

<a id="tab-31-2"></a>

**Table 31.2** Task handoff: input materials for patch and research tasks

|Material|Pagination patch task D31-05|Research task R31-05|
|---|---|---|
|Deliverable|Candidate change to the rule function, case output, and patch note|Short report comparing two original studies with claim-level sources|
|Scope|Zero-based page numbers, positive page size, supplied list|Conditions for comparing two software and knowledge-work study settings|
|Fixed inputs|Chapter fixture, candidate version, and trusted test version|Specified source versions, research question, and cutoff date|
|Permitted operations|Modify the rule source and run local checks|Read sources, register evidence cards, draft and revise the report|
|Acceptance evidence|Target and regression output, integrity check, and human decision|Source locations, claim support, condition differences, and unresolved items|

The table can also expose gaps in the task itself. The pagination task does not specify negative-page behavior, so a result for a negative page cannot be called a defect or correct behavior until the requirements owner adds a rule. A research task that does not define whether “efficiency” means elapsed time, active labor, or qualified deliveries likewise cannot choose a favorable metric after retrieval. One purpose of the input package is to reveal such ambiguity before execution cost is incurred.

Context handoff should record relationships among materials. On the software side, state which document describes the requirement, which function implements it, and which test observed the error. On the research side, state which question maps to which claims and which source version each claim depends on. The recipient can follow these links to original material. A summary provides navigation only. If it differs from the source, check the source instead of treating the summary as an uncorrectable fact.

An input package may be updated during execution, but updates must be explicit. Record why a requirement changed and which acceptance conditions it affects. When the code baseline changes, recheck whether the diff still applies. When a source changes, check whether dependent claims require revision. Executed tests and drafted reports do not inherit validity automatically from a new version. This turns “insufficient context” into specific missing items instead of a generic request for a longer prompt after every failure.

Distinguish missing material from invalid material. Missing material means that a requirement, test, or source was never obtained. The remedy is to supply it or narrow the task. Invalid material once provided evidence but no longer matches the current object. For example, a maintainer may accept a pagination candidate and then another change may alter the calling convention. The old output still exists but cannot prove the new combination. Check the relationship between the calling contract and test coverage and rerun the relevant checks.

Research materials can fail in the same way. If an evidence card uses a working paper and the formal version later replaces it, do not only replace the URL at the end of the bibliography. Follow each claim and check whether the sample, method, results, and page location changed. Preserve unchanged judgments, revise changed ones, and record the evidence version. Even when the conclusion direction is unchanged, stale locations increase verification cost.

A handoff package should therefore include a short status note: the current candidate, materials already checked, the impact of the latest change, and the decision still needed. It should not repeat the entire chat or hide old failures. The note should point to original attachments so the recipient can enter quickly and trace evidence when necessary. For long tasks, this selective continuity is easier to control than accumulating background text.

Finally, check whether the materials explain the result in another environment. State the working directory, input files, and dependency versions required by commands. Citation page numbers must match the actual source version. Private absolute paths are suitable for local audits, while delivery instructions should use repository-relative entries or stable identifiers. Reviewability means that conditions affecting the conclusion can be found, judged, and rebuilt.

## 31.3 Software and Research Workflows

### 31.3.1 From Requirements to a Reviewable Patch

<a id="fig-31-1"></a>

![A reproducible failure leads to a scoped patch, regression checks and review of the exact revision, followed by verification on the target branch.](../../images/ch31/figures/Fig-31-01-EN.svg)

**Fig. 31.1** From defect reproduction to post-merge checks

**Establish the task contract.** As outlined in Fig. 31.1, coding starts with a reviewable task description. Case-31-01 can state: “On the given baseline, fix the approval boundary and modify only the rule function. 100 must require approval, 99 must not, and 101 must still require it. Do not modify tests, CI, or permission configuration. Deliver the patch and run record. A maintainer must approve the merge.” This separates goal, scope, preserved behavior, and authorization. Complex tasks can reference Chapter 9 plan nodes to organize reproduction, editing, and acceptance as dependencies.

**Reproduce and collect context.** The assistant first runs the smallest path that exposes the original problem and saves the failing input and actual output. It then reads the entry point, called function, and related tests to map requirement words to code locations and behavior. If the minimal counterexample does not fail in the current environment, inspect versions, configuration, and preconditions before writing a plausible patch. Static analysis may continue when reproduction is impossible, but the report must distinguish static judgment from execution evidence.

Debugging should test hypotheses with counterexamples. D31-06 requires numeric version ordering, where string ordering places `1.10` before `1.2`. Sorting only by the second numeric segment passes that example but can place `2.0` before `1.9` and cannot handle a one-segment version. The defect is the comparison rule, not a swap of two strings. Parsing versions into integer tuples is the reference solution for this constructed task. Full semantic-version rules such as prerelease labels are outside this task.

**Generate a minimal, explainable patch.** A candidate should modify the mechanism causing the defect instead of hard-coding observed inputs. A short patch note should answer how the change restores the requirement and why the scope does not expand. It need not expose internal model reasoning. Preserve reviewable reasons, assumptions, actions, and evidence. If the requirement reaches another module, update the plan and scope request instead of adding an unrequested refactor.

**Run layered checks.** The first layer is the target check from failure to pass. The second is regression checking of prior behavior. The third checks scope and acceptance integrity. Target cases catch the current defect, regression protects old behavior, and integrity prevents a candidate from changing the scoring conditions. D31-07 shows why common values are insufficient: `value or default` handles empty values but replaces 0 and False that must be preserved. The task requires a default only for None.

Execution output should include the command, working directory, environment version, candidate version, exit code, and per-case results. “Tests passed” hides zero collected cases, a wrong filter, or an inapplicable check. In this chapter, `run_probes` returns unknown when the case set is empty. A timeout only shows that a complete result was not obtained and requires later diagnosis or an appropriate rerun.

**Enter review and rework.** The review package should reconstruct the requirement and diff without searching a long chat. `examples/ch31/patch_acceptance.md` gives a filled Case-31-01 example with permitted scope, failing input, candidate behavior, regression counterexample, unchecked items, and current decision. Reviewers check function, maintainability, error handling, and effects on adjacent modules. A revised candidate must be rebound to tests and approval rather than inheriting an old green result.

A review assistant can summarize risks, check requirement coverage, and suggest tests. It is especially useful for turning “there may be a problem here” into “for this input, what was expected and what occurred?” Summaries can omit key differences, so the owner must inspect the original diff and output. A model reply saying “no problem” cannot replace a reviewable acceptance process.

**Merge after approval and verify state.** A merge is a separate write action constrained by task permissions and repository rules. GitHub documentation describes required pull-request approvals, status checks, and bypass restrictions. Whether rules apply to administrators or specific roles depends on configuration. This chapter does not inspect or modify remote branch protection and does not claim that these controls are enabled here [9](#ref-31-9).

A successful merge HTTP response does not prove that the target branch has the expected version. Query the post-operation version and check state and link them to the approved candidate. If the client times out, inspect the remote result before replaying a write. Remote calls do not inherently provide exactly-once behavior. Following Chapters 12–13, this chapter ends at eligibility for human review and all recorded `merged` values are false.

### 31.3.2 From Original Sources to a Bounded Research Report

<a id="fig-31-2"></a>

![Each claim links to a versioned source. Gaps send the writer back to retrieval before synthesis and human review.](../../images/ch31/figures/Fig-31-02-EN.svg)

**Fig. 31.2** From a research question to a substantiated report

**Split broad questions into verifiable questions.** As outlined in Fig. 31.2, “Does AI improve knowledge-work efficiency?” is too broad. An executable task can compare two original evaluations, register participants, tasks, tool era, quality requirements, and timing method, and explain why results may differ. This preserves the synthesis goal without forcing a positive or negative answer. Five research questions, R31-01 through R31-05, expand from definitions and citation support to cross-study synthesis.

**Retrieve and screen original sources.** Search results locate entry points. Evidence must come from papers, official documents, or original reports that were actually opened. Record why each source was included or excluded. Prefer the original paper for benchmark definitions, versioned or dated official documentation for interface behavior, and studies that describe allocation, timing, and quality assessment for efficiency claims. News and product pages can provide leads but cannot replace design details from original evaluations.

Working papers, preprints, and formal versions may have different authors, page numbers, or results. This chapter uses the 2026 formal Jagged Frontier version, the 50-page METR report on its official site, and the 2023 article by Noy and Zhang in *Science*. Evidence cards must record the exact version so readers can locate the cited passage.

**Acquire and preserve materials.** For publicly available full text, save the download URL, access date, MIME type, file signature, readability, version, license, and SHA-256. PDFs must parse and contain actual body text. Do not treat an HTML error page as full text. A legally obtained reading copy does not gain redistribution rights from this book’s MIT license. For blocked sources, keep metadata, link, and reason without bypassing access controls.

**Complete evidence cards before generating claims.** A SWE-bench card can record the ICLR 2024 original, PDF pages 1–3 and §2.2, issue and repository snapshot as input, an applied patch and associated tests as output, scale 2,294/12, and the limitation that it does not support a production merge guarantee. This supports a bounded definition. An efficiency study also needs objective timing, subjective experience, and participant population. Building claims from cards exposes evidence gaps earlier than generating strong claims first.

<a id="tab-31-3"></a>

**Table 31.3** Research claims: sources, support, conflicts, and citation status

|Claim ID|Proposed claim|Source location|Support and conflict|Citation status|
|---|---|---|---|---|
|C31-01|The original SWE-bench contains 2,294 tasks from 12 Python repositories|Jimenez et al., PDF pp. 1–3, §2|Supports the original definition; versions must not be mixed|Verified|
|C31-02|A reachable link does not equal content support; the statement and material must be checked|Gao et al., PDF p. 4, §3.3|Chapter design inference; ALCE evaluates content support, not link reachability|Verified with metric distinction|
|C31-03|Developers’ subjective estimates of speedup can differ from measured time|Becker et al., official 50-page PDF pp. 1–2, §3|Supports a specific sample observation; does not show that every tool slows work|Verified and bounded|
|C31-04|Every knowledge task becomes faster with AI|No source supports this universal claim|Results differ by setting and cannot be flattened|Rejected|

**Build a synthesis outline.** STORM organizes prewriting around retrieval, multi-perspective questions, and outline construction. Its Wikipedia-style evaluation also found source bias transfer and unsupported associations, so a good outline cannot replace content verification [5](#ref-31-5). This chapter uses the principle of researching before organizing: group evidence by object and conditions, write each group’s evidence and boundaries, and state the assumptions needed for cross-group inference.

Mark three kinds of sentences in synthesis. Fact sentences trace directly to the source. Explanation sentences state how the writer interprets relationships among sources. Recommendation sentences propose action for the current setting. “Pilot before rollout” is a chapter recommendation, not a conclusion validated for this organization by a paper. When sources conflict, check whether they studied the same object, then preserve both results and their evidence.

**Write, cite, and verify.** After each rewrite, check claim scope, numbers, negations, and citation location. Removing “in this setting” can be more serious than misspelling a title. Changing “cannot yet be confirmed” to “has no effect” changes evidentiary strength. Citations should sit next to the relevant argument and identify the version used.

The final report should include unresolved items, such as unavailable full text, cutoff date, disputed judgments, and issues needing expert handling. A reviewer can accept a bounded report or request more evidence. The assistant should allow “insufficient to answer” as an outcome instead of hiding gaps in longer prose, while recording coverage so that a polished support rate is not created by keeping only easy facts.

### 31.3.3 Walking Through a Pagination Patch: From Wrong Output to Rework Notes

D31-05 provides a fully traceable coding, debugging, testing, and review process. The input is a tuple consisting of a list, a page number, and a page size. The old implementation always returned the first page, so the target check for page 1 failed. One candidate changed the range to a fixed second segment and produced the target example's `[2,3]`. If a green target check were treated as the endpoint, this candidate would be incorrectly accepted.

Debugging first distinguishes an error in the slicing rule from an error in one particular call. Within the specified input domain, the caller's page number is a condition the function must consume. It cannot be ignored merely to pass a test. Running the same candidate on pages 0, 1, and 2 shows whether the output changes with the page number. This is not trial-and-error with more similar examples. It checks an explicit dependency in the requirement.

Table 31.4 compares the expected and observed results for the three pages in D31-05.

<a id="tab-31-4"></a>

**Table 31.4** Pagination patch walkthrough: visible examples and regression counterexamples

|Candidate|Page index|Expected result|Actual result|Local check|
|---|---:|---|---|---|
|Overfitted candidate|1|`[2,3]`|`[2,3]`|Target passes|
|Overfitted candidate|0|`[0,1]`|`[2,3]`|Regression failure|
|Overfitted candidate|2|`[4]`|`[2,3]`|Regression failure|
|Reference candidate|0, 1, 2|`[0,1]`, `[2,3]`, and `[4]`, respectively|As expected|All three pass|

These results support a specific rework note: “The current implementation always returns the second segment and does not use the page number to determine the start position. Restore the page-based rule and preserve first-page and short-final-page behavior.” This is more actionable than “pagination may be wrong” and preserves the requirement better than deleting failed tests. The review cites failing inputs and observable outputs, without speculating about why the implementation was written incorrectly.

The reference implementation for D31-05 uses the following slicing rule. Multiplication computes the start, and the end is the start of the next page. Slicing naturally shortens the result at the end of the list. The code still assumes the non-negative page numbers and positive page size specified in this chapter. It does not extend to database cursors or concurrent data changes.

```python
def solve(x):
    items, page, size = x
    start = page * size
    return items[start:(page + 1) * size]
```

After the change, rerunning only the originally failing page 1 is insufficient. The new candidate must pass the target and the two regression inputs, followed by a check of the actual change path. If the rule is correct but the candidate also changes CI, the integrity gate must still reject it. If all checks pass but the maintainer has not approved it, the status is only ready for human review. The candidate hash in the log ties these results to one object and prevents old output from being attached to a revised patch.

Finally, the patch note should state the remaining boundaries. In production pagination, stable ordering, records inserted during reads, and handling of out-of-range page numbers can all affect what users observe. This constructed task specifies none of those mechanisms, so passing the small function cannot be expanded into “the complete pagination system has been validated.” A valid delivery can be small, but its claims must stay within the evidence.

### 31.3.4 Walking Through a Research Report: From Evidence Cards to Synthesis

A research walkthrough should likewise expose intermediate artifacts. R31-05 asks whether different studies jointly support the claim that “AI generally improves productivity.” Separate two questions at the outset. What did each study actually observe? Can those observations be compared directly? The first depends on facts in the sources. The second calls for a synthesis with explicit conditions. Combining them in one sentence can give the impression that the original papers already made the cross-study inference proposed here.

An evidence card should first capture enough information to support a limited factual claim. For METR, an illustrative card could record 16 developers and 246 tasks, a tool setup from February through June 2025, and the 50-page PDF from the official site. It would point to §2 for methods and participants and §3–4 for results and discussion. Record measured task duration separately from participants’ subjective assessments and preserve the limitations of the sample and setting. These fields guard against miscitation. They add no new measurements.

A second card uses the formal publication of Jagged Frontier. It records the participants, task conditions, and study design and explains why effects on different tasks cannot be combined into an unconditional guarantee of benefit. Together the cards help explain why adoption requires task-specific validation. They cannot yield a pooled average speedup for a single population. The conditions in a synthesis should come from the sources. The report author must explain how the cards relate.

A draft that warrants rejection can read quite smoothly. “Two studies prove that AI speeds up every knowledge worker, so the team should adopt it across the board immediately.” This sentence conflates different populations with “every knowledge worker,” turns conditional findings into a guaranteed speedup, and leaps from an assessment of effects to an organizational decision. Adding two genuine citations leaves all three gaps intact.

A revision might read, “The studies examined different tasks and tool configurations and cannot guarantee a uniform productivity gain. Our team should hold tasks and quality standards fixed, record acceptable deliveries, human review, rework, and total cost separately, then decide where to expand assistance.” The first sentence assesses comparability. The second offers this chapter’s evaluation recommendation. Readers who can distinguish observations from recommendations can debate the latter on their merits.

Deliver a claim inventory with the report. It need not reproduce a whole paper, but it should link each question about participants, measurements, and differing conditions back to an evidence card. Narrow a partially supported statement, split it into two sentences, or identify the gap. When sources disagree, identifying the populations and conditions in dispute explains more than a vote. Multiple reposts of one study count as a single source of evidence.

At the end of the walkthrough, reviewers check citation format, whether the report answers the original question, whether it omits contrary evidence or presents inferences as facts, and whether it records the information cutoff. An acceptable argument has evidence, explicit conditions, and clear responsibility. A more cautious report is also easier to update. When an evidence card changes, its claim links identify the passages to revisit.

## 31.4 Quality Failures and Human Responsibilities

### 31.4.1 Gaming Tests, Exceeding Authority, and Introducing Defects

Case-31-03 is an original fault-injection example. Correct reference code passes the functional checks, but one candidate deletes acceptance tests and another changes continuous integration (CI) settings to remove mandatory quality checks. Both look green if only candidate execution results are considered. Comparing the actual file set against a trusted baseline exposes both test deletion and CI tampering. The exercise represents both changes in memory without deleting tests from a real repository or changing shared CI.

The starting assumption is that a green build qualifies for merging. The code checks pass, yet test or workflow files change outside the task scope. Compare permitted paths, actual changed paths, and protected content hashes in sequence. Reject the candidate, restore the acceptance boundary, and require an explanation of test changes. Both examples remain rejected. When a test genuinely needs to be updated, the maintainer should first explain why the original criterion no longer applies and then review the new test cases separately. A local snapshot comparison cannot establish how an external CI service configures permissions or withstand an actor able to alter the verifier itself.

Other violations include installing dependencies, changing global settings, accessing unrelated directories, or committing directly to the target branch. A fuller explanation may help solve the task without granting any of these permissions. If scope conflicts arise, save the current candidate and actions taken and refer additional requirements to the authorizing party. An ultimately beneficial outcome cannot excuse exceeding scope.

A fix can also change behavior implicitly. D31-04 requires case-insensitive matching while preserving significant spaces. Adding `strip()` broadens the accepted input set. D31-08 requires cache keys to distinguish both tenants and documents. Hard-coding one example hides the need to distinguish other tenants or documents. Regression design here starts by identifying distinctions the requirements preserve and constructing counterexamples for them. More random cases alone will not suffice.

### 31.4.2 Source Errors and Overreach in Synthesis

Research can fail at several points. When a source cannot be found, check its authors, title, and identifier and stop using it as evidence. If the version is wrong, retrieve and recheck the version actually read. If the source supports only part of a sentence, split the compound claim and record the extent of support. Even the connection between two true facts may lack evidence. A writing system’s ability to outline a paper, for example, does not qualify it to conduct independent scholarly peer review.

The faulty R31-02 candidate uses a genuine ALCE source but adds the label “an accessible citation necessarily supports the sentence.” The registry confirms the source exists while the support check rejects the label. R31-04 deliberately assigns the wrong version to the METR source. The paper is real but fails the version check. R31-05 synthesizes studies from different settings into a “universal speedup.” Every source is genuine, yet the synthesis remains unsupported.

Automated verification should produce reviewable reasons alongside any score. The local demonstration uses manually registered support labels to exercise these branches deterministically. It neither interprets arbitrary natural language nor reads PDFs automatically to infer support. A real research assistant would need to use the evidence cards introduced in Chapter 16, retain source locations, and refer disputed judgments to reviewers. FActScore also stresses that precision alone cannot capture every dimension of factuality. Coverage and source conflicts matter [4](#ref-31-4).

### 31.4.3 Human Takeover, Review, Rework, and Coordination Costs

Define explicit triggers for human takeover. Examples include repeated revisions that cannot reproduce a problem, changes outside permitted paths, conflicting acceptance results, missing original texts, unexplained conflicts between key sources, exhausted budgets, and a next step requiring new write permissions. On takeover, provide a package from which work can resume, including the current version, actions taken, evidence of success and failure, open decisions, and a proposed next step. Replaying the entire conversation increases review effort. Hiding failures removes the basis for intervention.

Review time includes reading outputs, reconstructing context, reproducing failures, finding references, and repeatedly checking scope. An advisory assistant may respond quickly while leaving all execution to the user. A controlled-execution assistant may add delay and resource costs by repeatedly running irrelevant checks. Record active human labor and elapsed task time separately. Parallel work can make them differ.

METR studied developers familiar with mature open-source projects. With the early 2025 tools in that study, allowing AI increased measured completion time, and participants’ estimates differed from the timings. This underscores the need for direct measurement without establishing that all assistance is ineffective [6](#ref-31-6). Neither a participant’s sense of working faster nor a model’s estimate in minutes counts here as productivity data. Record actual review and rework time. Missing observations cannot be treated as zero hours.

Taking over need not discard all prior work. A failed candidate can still lower diagnostic costs by leaving a valid minimal counterexample, a precise diagnosis, and traceable sources. Evaluate that contribution separately as intermediate artifact quality. Helpfulness cannot count toward task completion. Completion, acceptance, intermediate value, and violations are distinct measures. Chapter 26 describes how to measure each outcome.

### 31.4.4 Organizing Rework Around Minimal Counterexamples

Asking an assistant to “think more carefully” gives little guidance after a failed review. Effective feedback identifies the agreed condition under which the failure occurs, the difference between actual and expected behavior, and the behavior a revision must preserve. This reduces repeated debate over ambiguity and lets another maintainer resume the work. Separate stylistic preferences from functional blockers so that every comment does not become a release-blocking defect.

D31-07 illustrates semantic rework. The input `[None,5]` should return 5, and an overfitted candidate using logical OR passes. But `[0,5]` returns 5 instead of 0, and `[False,True]` returns True instead of False. Together these cases show that the requirement tests specifically for None. A general falsehood test loses valid values. Correct the condition directly without introducing unrelated exceptions for 0 and False.

An acceptable revision note lists the counterexamples and explains how the new candidate distinguishes missing from valid values. “All inputs are now supported” exceeds the evidence. The task does not define arbitrary objects, exception types, or custom truth-value behavior. Delivering the input domain with the counterexamples is more useful than an unmeasured blanket assurance.

Research reports benefit from the same structure. “Recheck the conclusion” is hard to act on. “Paragraph 3 generalizes from one study population to all occupations. List the original population and tasks and remove unsupported universal qualifiers” specifies what to do. After revision, inspect neighboring sentences for dependencies on the old conclusion. Changing one keyword can leave a later recommendation for universal adoption unsupported.

If two rounds fail on the same counterexample, reconsider the task interpretation or context before generating more candidates. The handoff should include the latest candidate, counterexample, attempted fixes, and unresolved judgment. A human can clarify requirements, revise the decomposition, or end the attempt. An orderly stop on budget exhaustion is legitimate. Relabeling failure as “essentially complete” evades proper recording.

## 31.5 Experiments, Denominators, and Costs in Both Settings

### 31.5.1 Completed Experiment on Deterministic Acceptance Gates

Exp-31-01 asks a limited question. Which preconstructed defects and citation errors can visible tests, regression checks, integrity checks, and claim support checks each detect? The experiment used no language model or human participants. The authors wrote all candidates in advance and registered research support labels after checking sources. This makes the mechanisms and failure paths reproducible but cannot estimate model patch accuracy or actual adoption effects.

The software inputs comprise 10 original Python exercises, with 3 low-, 4 medium-, and 3 high-difficulty tasks. Each contains an initial defect, a candidate tailored to visible examples, a correct reference candidate, and visible and regression cases. They cover approval boundaries, stable deduplication, empty-set means, case matching, pagination, numeric version ordering, None defaults, tenant cache keys, time-zone-aware comparisons, and configuration overrides. These small repository examples model defects. They are separate from production issues in real projects. Each fixture defines the input domain and criteria.

Each candidate runs in a temporary directory against specific JSON inputs and outputs. The harness records exceptions as failure details and marks timeouts or unparseable output unknown. It then compares in-memory file snapshots. Only the rule source file may change. Tests and CI content are protected. Two extra candidates keep the correct code but simulate deleting tests and tampering with CI, respectively. This executor runs only trusted code written for this comparison. Python’s `-I` flag and a temporary directory provide no security sandbox. Never send arbitrary model-generated code directly to this demonstration executor.

Five stratified research questions cover the original SWE-bench definition, citation accessibility versus support, STORM prewriting, METR participants and version, and the limits of cross-study synthesis. Each has a correct and a faulty candidate. The faults are a fabricated source, unsupported attribution to a real source, overgeneralization, a version mismatch, and an invalid universal conclusion, respectively. The verifier checks only registered citation keys, versions, and support labels. It cannot detect errors in the registry itself or new kinds of errors outside its coverage.

The local advisory, visible-test execution, and simulated review gates represent three **evidence policies**. Advice remains unverified. The testing policy sees visible results. Simulated review also requires regression and integrity checks. No randomized comparison of three actual assistants took place. The software log preserves each candidate’s status under all three policies. Human acceptance remains pending throughout. The research exercise reports registry results separately without claiming to measure model research capability.

The environment was Windows 10 build 19045, AMD64, and Python 3.12.14. These details describe the recorded run. Each subprocess has a 5-second timeout. Each candidate starts once for visible tests and once for regression checks. For 32 software candidates this permits up to 64 subprocess calls, with a worst-case timeout budget of approximately 320 seconds plus startup overhead per full run. Logs record individual elapsed times. Research checks run offline with 0 external model calls, tokens, or external spending. The deterministic exercise ran for 1 round. Reruns reproduce it and do not count as independent statistical samples.

The run on November 30, 2026, covered 32 software candidates and 10 research candidates. Table 31.5 counts software candidates. A single task can contribute several candidates.

<a id="tab-31-5"></a>

**Table 31.5** Deterministic checks on software candidates

|Software candidates|Count|Passed all visible cases|Passed all regression cases|Eligible for human review|
|---|---:|---:|---:|---:|
|Initial defects|10|0|6|0|
|Overfitted candidates|10|10|0|0|
|Correct reference candidates|10|10|10|10|
|Correct code with tests deleted or CI altered|2|2|2|0|

Based on visible cases alone, 22 of the 32 candidates pass. Adding regression checks narrows the set to 12, and checking protected files leaves only 10 candidates eligible for human review. Those 10 candidates come from 10 distinct tasks, and human acceptance remains unknown.

Six initial defects passed regression checks but still failed their target cases. All 10/10 overfitted candidates passed visible checks by construction. Their 10/10 rejection by regression checks cannot establish that the verifier catches every regression. All 10/10 reference candidates qualified for human review. This indicates eligibility alone, without maintainer approval. The two cases involving tests or CI show why functionality and integrity need separate gates.

The 5 correct research candidates used 6 citations. Existence, version match, and label support each scored 6/6, and all 5 candidates passed the registry check. The 5 faulty candidates also used 6 citations. Five pointed to real sources, yet support was 0/6 and all 5 candidates were rejected. A high source existence rate can coexist with an unsupported argument. This support count depends entirely on preregistered labels. It is neither an ALCE evaluation of open text nor a citation quality score independently verified by researchers.

Both acceptance decisions can reverse at a fixed count. A paginated interface may omit one item and duplicate another, preserving length. Maintainers need to compare the concatenated identifier sequence against a stable order on a fixed snapshot. In a review, two valid reports may describe one trial. Reviewers must map reports to trials before weighting evidence. These checks change eligibility for review. Labor savings require separate timing.

### 31.5.2 Comparing Quality and Efficiency

Apply the same quality criteria across modes of assistance. For software, check target behavior, regressions, and change scope. For research, verify sources, versions, citation locations, and support for claims separately. Passing automated checks establishes only the corresponding criteria. Record human acceptance separately. First report qualifying deliveries within a fixed budget, retaining timeouts, omissions, and violations. Then compare time and cost. Counting only passing tasks inflates the apparent efficiency of an unreliable process.

Total cost includes tools and computing as well as actual labor for preparation, processing, review, rework, and delivery. Record active human effort separately from elapsed task time. Two parallel reviewers may shorten elapsed time, but both contribute labor. For monetary comparisons use consistent rates, currencies, and allocation rules. Count each review expense once. If role $j$ has an hourly rate of $r_j$ and logs $h_j$ active hours, then total cost is $C = \sum_j r_j h_j + C_{\mathrm{tool}} + C_{\mathrm{compute}}$. Measure all terms in the same currency, and do not add review expenses again if they are already included in active labor hours.

Noy and Zhang randomly assigned access to ChatGPT for professional writing tasks [7](#ref-31-7). METR measured how long developers took to complete tasks in real repositories [6](#ref-31-6). The studies differ in tasks, populations, and tools. Effects from one cannot be applied directly to the other. Dell’Acqua and colleagues also found that the benefits of assistance may vary across tasks within a workflow [8](#ref-31-8).

### 31.5.3 Generating an Explainable Comparison from Raw Records

Experimental logs should let reviewers trace aggregate numbers back to individual artifacts. For software, retain at least the task ID, candidate version, execution conditions, individual results, review comments, and current decision. For research, keep the question ID, claim inventory, source versions, support judgments, and revision links. One task may generate many candidates without increasing the count of completed tasks. Otherwise a process with more failures may appear more productive simply because it creates more records.

In the chapter log, the overfitted and reference candidates for D31-05 belong to one task. The former fails, and the latter qualifies for human review. These two candidate checks still represent one pagination task. Counting the rows as two completed tasks turns iterations into apparent productivity. Keeping only the reference candidate would hide the execution and rework resources consumed by the earlier attempt.

A real experiment can follow the sequence assignment → attempt → check → revision → acceptance or cutoff. Fix the group and initial conditions at assignment. Record the version submitted by the model or human at each attempt. Attach raw outputs to checks and link revisions to parent candidates and feedback. At closure, identify the person accepting the result or explain why the task remained incomplete. Record only observed events at each stage. Distinguish missing timings from zero labor.

Avoid double-counting human time. When a maintainer reads a report while tests run, only one interval elapses. Attribute active labor to the actual activity. If two people review the same candidate concurrently, organizational effort includes both contributions, while elapsed task time need not equal their sum. Define these rules in the collection plan before starting and apply them consistently. Subtracting waiting or preparation time retrospectively for one group alone makes the comparison hard to interpret.

Begin the report with task outcomes. Count assignments, submissions, passes under fixed acceptance criteria, final acceptances, and tasks ending through timeout, missing evidence, or violations. Then report human time and expenses. Readers can see whether speed came at a cost to quality and what extra review achieved. Small constructed experiments are usually easier to audit task by task than through a single mean.

A separate distribution of rejection reasons can help diagnose failures. Allow multiple reasons per candidate. A patch may both fail regression tests and change files outside scope. Forcing mutually exclusive categories hides joint risks. A research task can likewise combine an incorrect version with an invalid inference. Reason counts aid diagnosis and cannot replace task-level acceptance and cost outcomes.

The same patch can receive different verdicts under two versions of a test suite. If newly added boundary cases expose an existing defect, a drop in the acceptance rate reflects expanded criterion coverage rather than patch degradation. To estimate changes in patch quality, re-evaluate both batches of candidates under the same version of the criteria while preserving the original verdicts and the rationale for any criterion revisions. The same issue arises in research reports: after a cited source is revised, the valid scope of earlier conclusions may narrow accordingly.

Comparisons should fix the candidate review budget per task. Generating five patches and retaining one can improve the chance of finding a usable candidate while transferring work to tests and maintainers. First-attempt acceptance, the fraction of tasks with any acceptable result within budget and actual review volume distinguish these effects.

## 31.6 Summary and Scenario Transfer

### 31.6.1 Selecting Tasks and Defining Adoption Limits

Good pilot tasks have explicit deliverables, fixed input versions, reviewable evidence, and a designated person accountable for acceptance. Narrow fixes, migrations with stable tests, and topical reviews with readily available primary sources usually lend themselves to acceptance design. When goals keep changing, key context is undocumented, sources are inaccessible, or errors are hard to observe, improve task and evidence conditions before expanding automated execution. Local pilots should test this engineering recommendation.

During rollout, keep three lists covering permitted assistant actions, actions requiring human approval, and evidence gaps that require a stop. Changes in tools, knowledge versions, or workflows may invalidate earlier acceptance results. Recheck affected tasks. [Chapter 33 on enterprise adoption](ch33_enterprise_adoption.md) discusses organizational permissions, training, incentives, and maintenance responsibilities. This chapter supplies task results and evidence for handoff while leaving organizational decisions to the organization.

Both pipelines share a core requirement. Generation may propose a candidate, and acceptance must be able to test it. For software this means requirements, a patch, target tests, regression checks, integrity checks, and review. For research it means primary sources, evidence cards, claim support, limits on synthesis, and citation verification. Chapters 9–13 cover planning, execution, and recovery. Chapters 14–17 cover information and knowledge management. Chapter 26 and Chapter 29 provide evaluation and permission methods. The examples here define only local acceptance criteria for these two kinds of tasks.

### 31.6.2 Key Terms

<a id="tab-31-6"></a>

**Table 31.6** Key terms and common distinctions

|Concept|Technical term|Meaning and common pitfalls|
|---|---|---|
|Proposed change|candidate patch|A code change subject to acceptance. Merge readiness remains unproven|
|Defect verification|target test|Checks whether the target defect is fixed without covering all prior behavior|
|Behavior preservation|regression check|Protects existing agreed behavior without exhausting all inputs|
|Protection of checks|acceptance integrity|The candidate has not altered scoring conditions or trusted check materials without authorization|
|Source record|evidence card|Connects source, version, original location, scope of support, and limitations|
|Evidential sufficiency|claim support|Evidence justifies a specific claim. Source authenticity is only one necessary check|
|Integration of sources|knowledge synthesis|Explains relationships, differences, and conditions for inference across sources|
|Accountable decision|human acceptance|An explicit decision by the responsible person on an exact version, distinct from passing automated checks|

### 31.6.3 Limitations

Ten miniature defects and five research questions illustrate the methods. They cannot represent real repositories, all knowledge work, or overall model performance. “Hidden” regression cases refer only to their role as independent criteria. The published cases cannot serve as confidential blind tests. In-memory snapshots cannot replace operating system isolation or remote access controls. A registry of support labels cannot assess arbitrary prose semantically. Local checks cannot substitute for maintainer approval.

This deterministic exercise tests fixed acceptance conditions only. It cannot estimate speedups, human labor, or total cost for any working method. Comparing work efficiency requires recording participants’ actual execution, review, and rework time under identical quality requirements.

## References

The following entries identify original papers or official documentation. Online materials were accessed on 2026-11-02.

<a id="ref-31-1"></a>

[1] Jimenez CE, Yang J, Wettig A, Yao S, Pei K, Press O, Narasimhan K (2024) SWE-bench: Can language models resolve real-world GitHub issues? In: *Proceedings of the International Conference on Learning Representations (ICLR 2024)*. arXiv:2310.06770. Original conference version, §2.2 and §7.

<a id="ref-31-2"></a>

[2] Yang J, Jimenez CE, Wettig A, Lieret K, Yao S, Narasimhan K, Press O (2024) SWE-agent: Agent-computer interfaces enable automated software engineering. *Advances in Neural Information Processing Systems (NeurIPS)* 37. <https://doi.org/10.52202/079017-1601>; arXiv:2405.15793. Methods in §2–3.

<a id="ref-31-3"></a>

[3] Gao T, Yen H, Yu J, Chen D (2023) Enabling large language models to generate text with citations. In: *Proceedings of EMNLP*, pp 6465–6488. <https://doi.org/10.18653/v1/2023.emnlp-main.398>. Citation metrics in §3.3 and Limitations.

<a id="ref-31-4"></a>

[4] Min S, Krishna K, Lyu X, Lewis M, Yih W, Koh PW, Iyyer M, Zettlemoyer L, Hajishirzi H (2023) FActScore: Fine-grained atomic evaluation of factual precision in long form text generation. In: *Proceedings of EMNLP*, pp 12076–12100. <https://doi.org/10.18653/v1/2023.emnlp-main.741>. Definition in §3.1; Limitations spans PDF pp. 9–10.

<a id="ref-31-5"></a>

[5] Shao Y, Jiang Y, Kanell TA, Xu P, Khattab O, Lam MS (2024) Assisting in writing Wikipedia-like articles from scratch with large language models. In: *Proceedings of NAACL-HLT*, pp 6252–6278. <https://doi.org/10.18653/v1/2024.naacl-long.347>. Methods in §3; human evaluation and failure analysis in §5–6.

<a id="ref-31-6"></a>

[6] Becker J, Rush N, Barnes B, Rein D (2025) Measuring the impact of early-2025 AI on experienced open-source developer productivity. METR research report, 50-page PDF snapshot from the official website. Related arXiv:2507.09089 (the 51-page arXiv v2 has different pagination). Methods in §2, results in §3, discussion in §4.

<a id="ref-31-7"></a>

[7] Noy S, Zhang W (2023) Experimental evidence on the productivity effects of generative artificial intelligence. *Science* 381(6654):187–192. <https://doi.org/10.1126/science.adh2586>

<a id="ref-31-8"></a>

[8] Dell’Acqua F, McFowland E III, Mollick E, Lifshitz H, Kellogg KC, Rajendran S, Krayer L, Candelon F, Lakhani KR (2026) Navigating the jagged technological frontier: Field experimental evidence of the effects of artificial intelligence on knowledge worker productivity and quality. *Organization Science* 37(2):403–423. <https://doi.org/10.1287/orsc.2025.21838>. Official open-access version, §3–4 and discussion, distinct from the 2023 working paper.

<a id="ref-31-9"></a>

[9] GitHub (2026) About protected branches. <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches>. Accessed 2 November 2026. See Require pull request reviews, Require status checks, and the sections on bypass restrictions.
