# Chapter 8: Reasoning with Foundation Models

## Abstract

Foundation models can propose solutions, decompose problems, expand states and evaluate results. This chapter distinguishes candidate coverage, correct selection and final delivery. Shared errors, verifier mistakes and stopping rules determine how much additional inference helps. Scheduling and four-person assignment problems provide independently checkable constraints for locating failures in representation, search and verification.

## Keywords

Task decomposition · Candidate sampling · Search · Verifiers · Uncertainty · Calibration · Reasoning artifacts

## 8.1 Choosing a Solution Strategy from Task Constraints

### 8.1.1 Problem Representation, Candidate Generation and Judgment

We can study reasoning with a foundation model at two levels. The model generates tokens conditioned on its input. A solution procedure interprets the generated content as hypotheses, calculations, partial states or complete answers. Observable evidence includes the candidates proposed, the evidence supporting them and the controller’s reasons for continuing. A generated explanation alone cannot establish the internal causal process that produced an answer [9](#ref-8-9).

For a problem $x$, let $Y(x)$ denote the possible answers and $V(x,y)$ indicate whether answer $y$ meets the specification. Feasibility requires one answer with $V(x,y)=1$. Optimization also requires comparing objective values within the feasible set. Proving infeasibility requires excluding every permitted candidate or deriving a contradiction from the constraints. One failed generation has different implications for these three objectives. In open-ended writing, sources can support factual claims while the adequacy of an argument may require several reviewers. A precise binary test covering every criterion may be unavailable.

Two dimensions organize solution methods. The first is state representation. Direct generation produces a complete answer, decomposition produces interdependent partial results and search retains alternative states for expansion [4](#ref-8-4). The second is the allocation of computation. A fixed sampling policy sets the number of attempts before observing results. An adaptive policy uses new evidence to expand, backtrack or terminate. These dimensions combine naturally. A procedure may sample several candidates for one subproblem and advance only those partial states that meet its prerequisites.

### 8.1.2 Coverage and Selection Error

Let $G$ denote the event that a candidate pool contains at least one correct answer and $D$ the event that the controller selects and delivers a correct answer from that pool. If the selector can neither rewrite answers nor introduce answers from elsewhere, $D$ implies $G$. For $P(G)>0$, conditional probability gives

$$
P(D)=P(G)\,P(D\mid G).
\tag{8.1}
$$

This decomposition requires no independence among candidates. Suppose 80 of 100 problems have a correct candidate and the selector chooses correctly on 60 of those problems. Coverage is 80%, conditional selection accuracy is 75% and correct delivery is 60%. If larger pools raise coverage to 90 problems but correct deliveries remain at 60, conditional selection accuracy falls to about 66.7%. Totals alone cannot establish that additional candidates confused the selector. Testing that explanation requires holding the original candidates and judging rule fixed and comparing choices problem by problem before and after adding candidates.

Shared errors also change the returns to sampling. Suppose half the problems cannot be solved because an input is missing. On the other half, attempts succeed independently with probability 0.8. A single attempt on a randomly chosen problem succeeds with probability 0.4. Three attempts on the same problem yield at least one correct answer with probability $0.5(1-0.2^3)=0.496$. Substituting the population mean into an independence formula would give $1-0.6^3=0.784$. The attempts share the conditions of the chosen problem. Candidate coverage must therefore be computed within problems before averaging across the population.

### 8.1.3 Direct Generation, Decomposition and Sampling

The cost of an error also affects the choice of reasoning method. Direct generation may suffice for low-risk summaries. Decomposition or search suits problems with many constraints where early choices limit later options. When a deterministic checker is available, generate several candidates and verify them. Include every additional call in the budget.

Direct solving uses one call to produce the final answer, so it is usually faster and less expensive. For simple tasks with short outputs that are easy to verify, it provides a clear baseline. Without a baseline, teams cannot tell whether a more complex strategy is worth the extra work.

Wei et al.’s Chain-of-Thought Prompting study includes intermediate reasoning steps in examples and examines their effect on arithmetic, commonsense, and symbolic reasoning tasks [7](#ref-8-7). Engineering systems can use checkable intermediate objects; the final answer is still accepted according to the task criteria.

Decomposition turns a goal into checkable intermediate objects. A constraint solver can extract hard constraints, generate candidate solutions and then check them. Make dependencies between subproblems explicit; a later step must not assume success when an earlier one failed.

Decomposition can propagate errors. If extraction omits a mutual exclusion condition, a subsequent search may treat forbidden combinations as feasible. Each intermediate object needs its own validation and failure status. Chapter 9 covers task planning across tools; this chapter focuses on solution structures inside and outside a model call.

Sampling generates multiple candidates and selects among them by voting or verification. Self-Consistency improves performance on several reasoning benchmarks by aggregating answers from multiple reasoning paths. Voting is useful only when candidates’ errors vary; if the model repeats the same error, ten unanimous votes are still wrong [2](#ref-8-2).

With a fixed cost per generation, the cost of a fixed sample grows in proportion to its size. For a feasibility problem, the first candidate certified against the full specification can end the search. To estimate an answer distribution, stopping at the first satisfactory answer changes the sample distribution. The sampling and estimation procedures must be specified together.

### 8.1.4 Local and Global Constraints in Scheduling

Consider a scheduling problem involving four employees. A cannot work nights, B and C cannot share a shift, and everyone must have at least one full day off. The model produces eight paragraphs about fairness, continuity, and individual preferences, yet its final schedule assigns B and C to the same Wednesday shift. A reviewer focused on the completeness of the explanation might score it highly; a simple constraint checker rejects the schedule immediately.

Producing an explanation and meeting the constraints are separate achievements. Explanations may reveal the basis for a proposal, but they may also omit facts or rationalize a choice after the fact. Evaluate results using evidence suited to the task: recalculate arithmetic, test code, check scheduling constraints, and verify sources for factual claims. Where no external checker exists, calibrate human or model judgments and retain disagreements.

Splitting a scheduling task into “read the requirements,” “make a plan,” and “give an answer” leaves many decisions implicit. A more testable sequence extracts staff and shifts, records hard constraints, generates candidates, checks coverage and mutual exclusion, and returns a feasible schedule. Treating every word as a separate step creates needless coordination.

Choose the decomposition granularity based on what can be verified. Splitting helps when intermediate results can be checked independently and failures can be repaired locally. For example, compare each extracted constraint with the source and check candidate tables with deterministic rules. Steps such as “keep reasoning” are hard to use for fault diagnosis because they have no observable completion condition.

A subproblem’s output may be locally valid but fail when combined with others. Two half-week schedules can each meet local staffing requirements yet leave someone without a full day off when combined. Recheck cross-subproblem constraints at the merge step; local pass labels cannot simply be combined into a global pass. Decomposition reduces the complexity of each step but adds interface and global-consistency responsibilities.

Before choosing a solution structure, determine how the answer can be evaluated. A four-person assignment has clear sets of people, positions, and permitted relationships, so a program can check each condition. An open-ended research report has no single correct answer; reviewers must assess facts, arguments, and disclosure scope. Both tasks can generate multiple candidates, but they need different selection rules. The assignment accepts any result meeting all hard constraints; the report may need human judgment about evidence sufficiency and faithful explanation.

Cross-step constraints are easy to miss. Two departments may each ensure shift coverage but assign the same technical lead to both at once. Register shared resources in the parent task and have each subtask report its use, so the component merging schedules can detect conflicts. A bare “passed” from each subtask leaves the parent without enough information to check the whole schedule.

Decomposition can also change the task. The user asks for a feasible schedule, but the model silently adds “try to balance assignments.” It may then reject a feasible schedule and delay completion. Record hard constraints, optimization goals, and preferences separately: constraints determine acceptability, goals compare acceptable candidates, and preferences apply only when they do not conflict. Users or business rules must authorize goals; they cannot be introduced in the explanation.

A direct-solution baseline helps determine whether added complexity is worthwhile. If one candidate passes deterministic checks, continue searching only when optimization is needed. If the first attempt often misses the same constraint, fix the input representation and verification feedback before increasing samples. More candidates help only if the correct solution is reachable; they cannot recover a condition no candidate saw. Let failed cases guide engineering changes instead of making multiple calls the default.

## 8.2 Intermediate Representations and Tool Observations

### 8.2.1 Scheduling Constraints and Intermediate Representations

Suppose there are two days, each with a day and night shift, and four staff members: A, B, C, and D. Each shift needs at least one person; A cannot work nights; B and C cannot share a shift; and everyone needs at least one full day off. The candidates below were constructed by the authors for inspection; they are not recorded model outputs.

In C1, A works the day shift and B the night shift on day one; on day two, C works the day shift and D the night shift. All shifts are covered, A works no nights, B and C are separated, and everyone gets a day off, so C1 is feasible. C2 swaps day one’s shifts, putting A on a night shift and violating a hard constraint. C3 puts B and C together on the first night: coverage is complete, but mutual exclusion fails. In C4, B works both nights and gets no day off.

First represent staff, dates, shifts, and hard constraints as structured objects. Preserve the source location for each constraint; for example, `constraint-03` points to “B and C cannot be on the same shift.” Candidate tables may reference only registered staff and shifts. The verifier checks that staff exist, all shifts are covered, night restrictions and mutual exclusion hold, and rest days are provided. It returns the IDs of violated constraints.

This representation helps locate errors. If the model extracts a constraint incorrectly, the checker can only prove that a candidate satisfies the incorrect representation. Review the mapping from source text to constraints separately. Return a needs-clarification state for ambiguity, such as whether “at least one day off” means a calendar week or the current scheduling cycle. Further search cannot resolve a missing definition.

Version intermediate objects too. If clarification changes a constraint, old candidates’ validation results become invalid. Keep candidates for rechecking if useful, but do not reuse their old pass labels. Link each candidate ID to the constraint version, generation configuration, and verifier version so reviews do not mix results from different problems.

Represent the four-person assignment as a small constraint model. Define a binary variable $x_{ij}$ for each person i and position j; 1 means i is assigned to j. The variables sum to 1 across the four positions for each person, and to 1 across people for each position. Set $x_{ij}$ to 0 when j is not allowed for i. A candidate array is a compact form of this variable matrix: indices are positions and elements are people.

This representation separates two kinds of errors. The array [A2, A2, D2, C2] repeats A2 and omits B2, violating uniqueness. The array [A2, B2, C2, D2] contains all required people but violates the allowed positions for C2 and D2. The verifier checks length and the set of people first, then positional relationships. If it checks positions by name before detecting duplicates, it may validate only one A2 and miss the overall allocation error.

Check the conversion from natural language to formal constraints independently. “A may be only at 0 or 2” and “A may not be at 0 or 2” differ by a single negation but define opposite allowed sets. “A comes before B” is a relative order and cannot be represented by two independent allowed-position sets. The intermediate schema must support the required relationships; if it cannot, request clarification or use an extended schema. Forcing every condition into allowed positions may produce a complete form with weakened meaning.

Map each source statement to one or more constraint IDs. Each ID records the people involved, relationship, parameters, and source passage. Trace from text to constraints to find omissions, then from constraints back to text to find additions. An omitted night restriction can admit an invalid schedule; an invented week-long ban on night shifts can reject a valid one.

Check the scope of quantifiers carefully. “At least one person has each day off” and “Each person has at least one day off” define different constraints. The first counts people off duty per day; the second counts days off per person. If extraction reduces both to “ensure adequate rest,” downstream checks lose the distinction. Preserve the subject, time period, comparison operator, and threshold in the intermediate representation, with a link to the source for review.

Relative order and adjacency impose different constraints. If A must come before B, [A, C, D, B] satisfies the condition. If A must be immediately before B, it does not. Precedence requires $\operatorname{pos}(B)-\operatorname{pos}(A)>0$. Immediate precedence requires $\operatorname{pos}(B)-\operatorname{pos}(A)=1$. If the model preserves only “sequence relationship,” the condition may be weakened during conversion. Even a perfect candidate verifier then checks an altered problem.

Build representation tests from these distinctions: change “before” to “immediately before” in the source and update the relation; change only staff names and preserve the structure; replace “cannot” with “may only” and convert the domain according to the definition. Compare both structured objects and the sets of accepted candidates. For a small assignment, enumerate all 24 permutations in each version to see whether conversion adds or removes solutions.

### 8.2.2 Tool Observations and State Reuse

ReAct interleaves model-proposed steps with actions in the environment, using external observations to adjust subsequent reasoning (Yao et al., 2023, ref. 8-3). An application can first query actual inventory, then decide whether to generate allocation candidates. If the tool reports no stock, the model must revise its plan instead of relying on earlier assumptions.

Tool observations have a time and scope. Inventory may change after it is read, and retrieved results may come from different warehouses. The controller stores the tool ID, parameters, subject, time, and state version so later steps know which facts apply. If the model says “inventory is sufficient,” an auditor can locate the supporting observations; without them, retain the claim as an unverified hypothesis.

External actions can shrink or change the feasible space. After an item is reserved, other candidates cannot treat the same inventory as free; canceling the reservation may also fail. Search involving side effects requires a sandbox, reversible operations, or a clear submission stage. Real-world tools cannot be used as a scoring mechanism for unlimited trials.

Two descriptions can represent the same state. Reordering the names on a shift leaves the assignment unchanged, yet a search algorithm that deduplicates raw text may expand both candidates. Represent each assignment by date, shift, and a consistently sorted set of staff IDs to recognize equivalent candidates.

Reusing state also depends on the constraint version. An arrangement valid under old constraints may fail under new ones, so cached results need revalidation against the correct version. Deduplication keys should include at least the state content and constraint set. If tools depend on environment conditions, include the relevant environment version too. A text hash alone cannot capture changes in the operating environment.

### 8.2.3 Constraint Violations and a Feasible Solution for L02

In test case L02, the four positions are numbered 0, 1, 2, and 3. A2 and D2 may occupy only 0 or 2; B2 and C2 may occupy only 1 or 3. The direct answer is [A2, B2, C2, D2]. The explicit constraint summary lists the correct allowed sets but returns the same array. By index, A2 at 0 and B2 at 1 are valid; C2 at 2 and D2 at 3 both violate their constraints.

Start with the first violation. C2 may occupy 1 or 3, but B2 already occupies 1, so try 3. D2, currently at 3, may move to 2. Swapping them gives [A2, B2, D2, C2]. Each position has one person, the full set is present, and every placement is allowed. This is one feasible solution in the fixed reference set.

By the same reasoning, position 0 can take A2 or D2, with the remaining person assigned to position 2. Position 1 can take B2 or C2, with the other assigned to position 3. This gives 2 × 2 = 4 valid arrangements. An exhaustive checker over all 24 permutations accepts those four and rejects the other 20. The enumeration can be cross-checked against the manual derivation.

All three candidates generated for L02 are identical: [A2, B2, C2, D2]. The three calls add cost but no candidate coverage. A vote based on identical text would be unanimous. A position check finds the same two violations in every copy. Sampling must measure diversity among valid candidates, while verification must check task constraints. This case makes those responsibilities distinct.

L02 can also be described with sets. A2 and D2 occupy the even positions 0 and 2; B2 and C2 occupy the odd positions 1 and 3. Choose an order within each pair, yielding 2 × 2 = 4 solutions. A model that returns names in alphabetical order preserves name order but does not adjust positions to satisfy the constraints. If it keeps using this pattern, repeated sampling may keep producing the same candidate.

Verifier feedback can identify the smallest change to try: C2 at position 2 is allowed only at 1 or 3; D2 at position 3 is allowed only at 0 or 2; the other placements are currently valid. The model proposes swapping positions 2 and 3. Recheck the entire array afterward. Do not assume the swap is valid for a general task that may also include ordering or resource constraints. For L02, all four position constraints pass after the swap.

If the system can enumerate all 24 arrangements, it can return a valid one directly. The model is more useful for interpreting original requirements, asking about ambiguity, and explaining results. Experiments with model-generated candidates still have research value because they compare solution strategies on the same problems. In practice, prefer the simplest solution path that is verifiable and cost-effective. A task’s need for natural-language interaction does not mean combinatorial search must also use a language model.

## 8.3 Candidate Verification, Voting, and Errors

Verification can use rules, execution, retrieved evidence, people, or another model. Use deterministic rules for schemas, arithmetic, and constraints; run code and inspect the environment to check behavior and state; ask people to handle value judgments and high-impact exceptions. A model can assess semantic qualities that resist formalization, provided its judgments are calibrated against human ratings.

Verifiers can make two critical errors. False acceptance treats an incorrect candidate as correct and directly harms task quality. False rejection discards a correct candidate and increases retries and cost. Reporting only the final success rate hides both. Keep verification data separate from candidate-generation data and cover the boundaries where verifiers are likely to be confused.

A model verifier is less independent when it shares the generator’s biases. Use different prompts, another model family, executable assertions, or human spot checks. Even a stronger model must be measured on fixed samples.

<a id="tab-8-1"></a>

**Table 8.1** Budgets and verification methods by solution strategy

| Method | Main budget | Suitable tasks | Main failure mode | Required verification |
| --- | --- | --- | --- | --- |
| Direct solution | One call | Simple tasks with short outputs | Error on the sole path | Check the final result |
| Decomposition | Number of subproblems | Complex tasks with clear dependencies | Propagation of intermediate errors | Check each intermediate object |
| Candidate sampling | Number of samples | Verifiable tasks with multiple solutions | Consistent errors | Independent checks in addition to voting |
| Tree search | Expansions, evaluations and depth | Combinatorial tasks and backtracking | Incorrect pruning or runaway resource use | Check states and terminal outcomes |

### 8.3.1 Checking Results and Aggregating Candidates

Checks can be applied at different stages. Lightman et al. compare process supervision with outcome supervision on math tasks; process supervision labels intermediate steps [8](#ref-8-8). A learned scorer of this kind needs evaluation data. A scheduling program, by contrast, checks registered constraints deterministically. Account for the errors and costs of each method separately.

In the scheduling example, candidate C1 passes the final check and C2 fails. Explanations should include only what is needed to connect constraints, candidates, and evidence. Longer explanations may introduce more assumptions and take reviewers longer to read. Keep only the information needed to inspect the result.

Asking the model to list constraints first makes the intermediate representation easier to review, but the list must be checked against the source. If the model omits the exclusion between B and C, a verifier that uses the list will repeat the omission. An independent final check must use the original, frozen constraints.

Suppose five candidates arrive in this order: C2, C2, C3, C1, C2. A majority vote selects C2, the wrong result. A constraint checker rejects C2 and C3 and keeps C1. This fixed sequence illustrates the difference between voting and constraint checking.

Self-Consistency aggregates answers from multiple sampled reasoning paths; Tree of Thoughts organizes intermediate states for evaluation and backtracking [2](#ref-8-2) [4](#ref-8-4). When applying either method, define the unit being aggregated. Different text renderings of a schedule may represent the same solution; different staff orderings may merely express the same arrangement. Normalize candidates before measuring agreement so formatting changes are not counted as diversity.

Candidate coverage can be illustrated with a simplified model. Suppose each candidate independently has probability $p$ of being correct. After generating $k$ candidates, the probability that at least one is correct is $1-(1-p)^k$. When $p = 0.5$, one candidate gives a 50% chance; three give 87.5%; five give about 96.9%. This assumes a correct solution is reachable and candidates are independent. It says nothing about whether the selector can find the correct one or how correlated real candidates may be.

If three candidates are identical, the third adds no coverage to the solution space. That is what happens in L02. Record total candidates, distinct candidates, and acceptable candidates separately. “Three generated, one distinct, zero acceptable” is more informative than “three iterations.” Different wording for the same arrangement still counts as one candidate. If constraints differ by version, however, the candidates belong to different problems and cannot be combined.

Define what counts as the same answer before voting. “One half” and “0.5” may be equivalent in arithmetic; compare schedules by date and shift. Literal text matches rarely establish agreement between research-report conclusions. Set normalization rules before counting votes. Merging groups after seeing results can inflate agreement; set ambiguous candidates aside for review.

### 8.3.2 False Acceptance, False Rejection, and Cumulative Risk

Suppose each candidate has a 1% chance of being falsely accepted and the judgments are independent. Across 100 candidates, the chance of at least one false acceptance is $1-0.99^{100}$, or about 63.4%. Even a low per-candidate error rate can create substantial cumulative risk.

Repeated search until something passes can turn into a search for weaknesses in the verifier. Add independent final checks, cap attempts, and retain failed candidates as verifier-development cases. If the verifier shares the generator’s error pattern, changing the prompt does not provide independent evidence.

For high-impact results, combine rule checks with human review. Reviewers can focus on the final answer, constraints, conflicts, and key evidence instead of reading all generated text. Record which conditions passed and why exceptions were allowed; document length is not evidence of credibility.

Suppose 20 candidates have human labels: 10 are correct and 10 incorrect. The verifier accepts 8 correct and 2 incorrect candidates, while rejecting 2 correct and 8 incorrect ones. Its false-acceptance rate among incorrect candidates is 2/10; its false-rejection rate among correct candidates is also 2/10.

Of the 10 accepted candidates, 8 are correct, so precision is 8/10. Several metrics may be expressed as 20% or 80% but mean different things. Report each numerator with its denominator so readers do not have to infer verifier behavior from an accuracy percentage.

Changing the generator can change which errors reach the verifier. The original verifier may catch night-shift violations but miss conflicts involving weekly rest. A new candidate distribution changes the errors encountered. Even if the verifier code is unchanged, reliability must be measured over the new input range; one evaluation does not guarantee it will remain reliable.

A verifier’s precision also depends on how many candidates are wrong. Suppose 1,000 candidates include 100 correct and 900 incorrect. If the verifier accepts 90% of correct candidates and falsely accepts 1% of incorrect ones, it accepts 90 correct and 9 incorrect candidates. Thus, 90/99, or about 90.9%, of accepted candidates are correct. A 1% false-acceptance rate still leaves about 9.1% of accepted candidates wrong because incorrect candidates were much more common.

If generation improves so that 900 candidates are correct and 100 incorrect, the same verifier accepts an expected 810 correct and 1 incorrect candidate, for 99.88% precision. The verifier’s behavior is unchanged, but delivered quality differs. Preserve the candidate distribution when evaluating it, especially boundary cases that recur late in search. A balanced test set with equal numbers of correct and incorrect candidates can hide base-rate changes in production.

The checker can also be wrong. Test uniqueness, position constraints, and no-solution detection independently. For L02, manually enumerate the four valid solutions and compare them with the enumeration program’s accepted set. This is an inexpensive cross-check for a small problem, though program-generated samples alone cannot rule out systematic errors. Original requirements and manual reasoning provide an independent check.

## 8.4 Search, Pruning, and Stopping Criteria

### 8.4.1 State Expansion and Constraint Propagation

Tree of Thoughts organizes intermediate steps into expandable and reversible search states. Width sets the number of candidates retained at each level; depth limits the number of search steps. Pruning removes branches with low value. This suits problems with combinatorial choices where local decisions affect the overall result [4](#ref-8-4).

With $b$ successors per state and depth $d$ below the root, a full tree without pruning or state merging contains $1+b+\cdots+b^d$ nodes. For $b=4$ and $d=3$ this gives 85 nodes. Retaining only the two highest-scoring states at each level for further expansion generates 4, 8 and 8 successors at successive levels, requiring 20 candidate evaluations if each is scored individually. A model can return multiple successors per call, so call counts and candidate counts must be recorded separately.

Search quality depends on state representation and the verifier. A biased scoring function may prune the correct branch too early; increasing width can make exploration of wrong regions more expensive. Record every expansion, score, and backtrack in the budget ledger. When the budget is exhausted, return a budget-exhausted status with the best candidate found so far.

![Direct solution, task decomposition, candidate sampling, and tree search with their respective checks, merge validation, voting, pruning, and expansion steps.](../../images/part2/fig_08_01_reasoning_search-EN.svg)

<a id="fig-8-1"></a>

**Fig. 8.1** Where verification occurs in four solution strategies

A search can assign the first day shift, then the night shift, checking exclusion and rest constraints as it goes. Prune any branch that assigns A to a night shift or makes someone work both days. If a partial state cannot yet be judged, keep its status unknown; do not count it as correct.

If the goal is to find any feasible solution, the search can stop at C1. If the goal changes to minimizing total hours worked, compare additional candidates or use a lower bound on total hours to decide when to stop. If the budget expires first, return the best feasible solution found and list unexplored regions. If no solution is found, claim infeasibility only after ruling out every possible branch or providing proof of conflicting constraints.

Represent a search state as s = (assigned people, occupied positions, remaining positions for unassigned people). Start empty and assign A2. If A2 takes position 0, D2 has only position 2 left; assign B2 to position 1, leaving C2 position 3. This yields one complete solution. Assigning B2 to 3 and C2 to 1 yields another. Placing A2 at 2 yields two more.

Propagate constraints after each expansion to catch conflicts early. If a person has no available position, terminate that branch. If two people each have only one remaining position and it is the same position, terminate as well. Otherwise, continue expanding. The search log records excluded positions so maintainers can distinguish valid pruning from incorrect rejection.

L06 has a short proof of infeasibility: both A6 and B6 may occupy only position 0, but one position cannot hold two people. This conflict is enough to prove no assignment exists. The protocol requires `assignment=null`; the direct strategy returned `[null,null,null,null]`, an array of four null values. It contains no valid people and does not encode infeasibility in the required form.

In general, nonempty sets of remaining positions can still conflict when combined. During expansion, the controller calls the checker, determines whether a conflict justifies pruning, and uses scores to order exploration. Only complete candidates are eligible for final acceptance.

Available-position sets can reveal subtler conflicts. Suppose three people each have allowed positions {0,1}. Every set is nonempty, and each pair has two available positions, but the three people together have only two distinct positions. A one-to-one assignment is impossible. Checking people individually wastes work on infeasible branches; checking the union of positions for a group exposes the shortage earlier.

For four people, enumerate subsets to check these capacity constraints. At larger scales, use a matching algorithm. The model need not guess why no solution exists item by item. A program can construct the conflict and the model can explain that three people have only two available positions. Name the people and positions so readers can verify the claim. Cache the conflict and avoid exploring it again while the constraints remain unchanged.

To validate pruning, determine whether any valid completion remains. In L02, if A2 is assigned to position 0 and D2 is also assigned there, uniqueness is already violated and no later assignment can repair it; prune the branch. In a different partial assignment, B2 may still be unassigned with positions 1 and 3 available. Keep that branch open. Treating “not yet satisfied” as “already violated” would prune valid branches.

When B2 moves from position 1 to 3, update all derived state: C2’s remaining positions, occupied positions, and related scores. Changing only the main array while leaving “position 1 occupied” in the old state can create false conflicts later. Use immutable state objects or paired undo records. Test by recomputing derived state after multiple expansions and rollbacks and comparing it with the cache.

Feasibility and optimality can be analyzed along the L02 search path. Keep the original allowed positions and assign a hypothetical cost to each person-position pair: A2 costs 1 at position 0 and 4 at position 2; D2 costs 2 at position 0 and 1 at position 2; B2 costs 3 at position 1 and 1 at position 3; C2 costs 1 at position 1 and 2 at position 3. Total cost is the sum across the four assignments. The objective is now to minimize cost subject to the hard constraints. This objective does not change the four feasible arrangements.

The costs are: [A2, B2, D2, C2] = 1 + 3 + 1 + 2 = 7; [A2, C2, D2, B2] = 1 + 1 + 1 + 1 = 4; [D2, B2, A2, C2] = 2 + 3 + 4 + 2 = 11; and [D2, C2, A2, B2] = 2 + 1 + 4 + 1 = 8. The second arrangement is the cheapest. If the system finds a cost-7 solution and stops, it has completed feasibility search but not optimization.

This example also has a short optimality proof. Each person’s lowest possible assignment cost is 1, so any valid schedule costs at least 4. The second arrangement reaches 4, meeting the global lower bound. The search can stop without looking for a lower cost. This proof assumes individual costs only; if there is an additional cost when two people swap roles on the same day, recalculate the bound and the objective.

Calling one schedule “fairer” requires a measurable definition. Minimum cost guarantees neither equal hours nor universal satisfaction. Suppose the user requires a minimum rest period, then wants the lowest cost, with night shifts distributed as evenly as possible. Discard schedules that violate the hard constraints, including minimum rest. Choose the lowest-cost schedule and break ties by comparing the distribution of night shifts. The model cannot introduce a new objective simply by calling a schedule fairer.

Version constraints and objectives separately. If costs change but staff availability does not, rescore the four feasible candidates. If the user rules out an assignment, rerun feasibility checks. If both change, the old optimality proof no longer applies. Track dependencies so the search can reuse unaffected results and invalidate only what must be recomputed.

### 8.4.2 Search Budgets and Stopping Rules

If each state produces three successor states and the search reaches level four without pruning, it generates up to 3 + 9 + 27 + 81 non-root nodes. Each may require a generation and a scoring operation. Recording only candidates at the final level ignores the cost of earlier exploration. Log expansion, verification, pruning, and backtracking events, and deduct their costs from the total call budget.

A width limit caps how many states are retained. Generating many candidates at each level before discarding most can still consume substantial tokens. Limit branches per expansion, retained states per level, maximum depth, and total calls. At the deadline, stop expanding and cancel in-flight calls when supported.

Budgeting also depends on verification cost. A local rule checker can evaluate many candidates cheaply; a remote-model verifier may become a major expense. Report generation and verification costs separately to show whether savings came from generating fewer candidates or checking fewer of them.

Prune a branch once A is assigned to a prohibited night shift. If day two remains open, someone without a day off may still receive one. Distinguish confirmed violations, states that still admit a valid completion, and cases with insufficient information. Pruning too early loses feasible solutions; keeping too many branches increases search cost.

When semantic quality is hard to formalize, use model scores to order branches for exploration, then apply independent acceptance checks to the final result. Log scores, probability estimates, and pass status separately.

Suppose a schedule meets all hard constraints and the budget allows two more candidates. Stop if the user needs any feasible schedule. If the user also wants to minimize shift changes and the current schedule may be improved, continue searching within the deadline.

Continued search is useful only when there are comparable objectives. Without evaluation criteria, a model can produce new candidates that differ only in wording. The controller checks whether a new state appeared, whether a defined objective improved, and whether constraints remain unverified. Repeated candidates must not consume resources indefinitely.

Define termination reasons in advance: a feasible solution was found, objectives were met, no improvement appeared, the budget expired, or the user canceled. End users may not need every internal event, but audits need to explain why the process ended and whether the strategy behaved as intended.

Problem size shows how quickly search costs grow. Four people allow 24 permutations; eight allow 40,320; ten allow 3,628,800. Constraints reduce the number explored, but the worst-case space still grows rapidly. Direct enumeration works for small cases. Larger ones may need constraint propagation, heuristic ordering, or a dedicated solver. A longer explanation does not change the permutation count; state representation and pruning determine how much must be checked.

A heuristic score and a safe pruning rule have different roles. A model can suggest assigning the person with the fewest options first or estimate whether a partial assignment is promising. A low score may defer exploration but cannot prove infeasibility. If the budget allows only high-scoring branches, report that no solution was found in the explored region. Claim infeasibility only after covering the relevant search space or producing a verifiable conflict proof.

Optimization also needs a lower bound. Suppose shift changes have nonnegative cost and the best feasible schedule costs 8. If fixed assignments in one branch already cost 9, that branch cannot beat 8 and may be pruned. If later assignments can earn credits, derive a new bound. Record the objective and cost assumptions behind each rule so a feasibility check is not mistaken for proof of optimality.

Preserve termination events. If the controller finds a feasible solution and stops, recovery should not rerun the full search. Save final candidates, inspection results, termination reasons, and unsettled calls. On recovery, read the termination state first and finalize only what remains. Canceled parallel generations may still return and incur charges; record their usage, but do not change the selected candidates unless the protocol allows further comparison.

A canonical key lets search reuse checks for repeated states if it captures all relevant constraints and environment versions. Paths that produce the same assignments under the same constraint version can share deterministic checks. If a path reads updated inventory or working hours, recheck those dependencies. Link cache hits to the original check so reviewers can trace acceptance after deduplication.

## 8.5 Uncertainty and Calibration

### 8.5.1 Defining the Event of Interest and Measuring Sample Agreement

A model saying “I’m 90% confident” is making a verbal claim. If eight out of ten candidates give the same answer, that measures sample agreement. If roughly 90% of past predictions assigned a probability of 0.9 were correct, that is evidence of calibration at that score. The three signals can vary independently.

A calibration study groups predictions into bins and compares mean confidence in each bin with the observed fraction of correct answers. Small samples produce unstable estimates, so report sample counts and confidence intervals. A shift in the task distribution can invalidate old thresholds. Calibration for legal question answering cannot be applied directly to code repair.

Kadavath et al. (2022) studied models’ self-assessment of answer correctness; Jiang et al. (2021) analyzed calibration for question-answering systems. Their work offers testable signals and methods, but thresholds must be re-estimated for this system’s data, prompts, and model versions [1](#ref-8-1) [5](#ref-8-5).

A model assigns an answer a score of 0.8. Does that mean its facts are correct, its format is usable, the user will be satisfied, or merely that its tone is acceptable? Define the event being predicted. “All hard constraints are satisfied” and “the report is generally good” require different evaluation methods. Without a defined event, a calibration plot has no interpretable meaning.

Candidate agreement also needs a denominator. If five attempts yield the same answer three times, agreement is 0.6. If the other two attempts time out, calculating agreement only among the three valid answers gives 1. These answer different questions. Retain failed attempts and state whether agreement uses all attempts or only valid candidates.

### 8.5.2 Empirical Calibration and Scoring

Guo et al. compared classifier probabilities with observed outcomes and studied methods for calibrating them [10](#ref-8-10). To assess confidence from a language model, first define the predicted event and collect matching labels. Calibration methods for classifier probabilities must be adapted to the scores actually available.

Suppose ten questions each receive a score of 0.8 and eight are correct. This group has an empirical accuracy of 0.8. Calibration evaluation also needs more samples and analysis by task type and risk level to reveal whether predicted probabilities diverge from observed frequencies in particular groups.

If ten more items receive 0.5 and nine are correct, the model may be underconfident, or the group may simply contain easy cases. Inspect task composition, grouping, and the verifier. The studies by Jiang et al. (2021) and Kadavath et al. (2022) suggest interpreting confidence in the context of the task. Neither supplies a universal threshold.

Calibration and discrimination measure different properties. A system that assigns one probability to every task may match the overall success rate but cannot identify which requests need review. Effective triage requires knowing which tasks are high risk and how errors are distributed near the threshold.

For binary correctness, one scoring rule is the squared difference between predicted probability and the true label. An incorrect candidate assigned a 0.9 probability of being correct incurs squared error 0.81; an incorrect candidate assigned 0.2 incurs 0.04. A correct candidate assigned 0.8 also incurs 0.04.

This scoring rule penalizes overconfidence on incorrect answers. But individual scores do not replace an assessment of the overall system. Assigning low confidence to every task may reduce high-confidence errors while failing to meet automation requirements. Consider accuracy, triage efficiency, and task coverage together.

Scoring depends on the labels. When reviewers disagree about report quality, binary labels of 0 and 1 may be inadequate. Define the criteria and record disagreements before choosing metrics. Applying precise formulas to ambiguous labels only turns unresolved judgments into numbers.

Interpret calibration together with coverage. Suppose 40 of 100 tasks score 0.9 and 36 are correct; the other 60 score 0.6 and 36 are correct. Both groups are calibrated, with 72 correct overall. Automatically delivering only the first group gives 40% coverage and 90% accuracy among delivered answers; send the other 60 for verification or human review. Overall accuracy of 72% does not show how much work the system accepts at a chosen threshold.

Break down the high-scoring group by task type. Suppose all 20 field extraction tasks succeeded but only 16 of 20 constrained assignments were correct. Overall accuracy exactly matches the predicted 0.9, yet assignment accuracy is only 80%. If high-impact tasks cluster in that subgroup, aggregate calibration conceals an important discrepancy. Use categories that matter for service decisions. Report small group sizes and avoid estimating precise thresholds from just two or three examples.

Probability scores can compare two signals. Suppose the true labels are 1 and 0. System A predicts 0.5 for both, giving mean squared error 0.25. System B predicts 0.9 and 0.1, giving 0.01. B separates these labels better. If the second label were actually 1, B’s squared error on that example would be 0.81, heavily penalizing overconfidence. Score against frozen labels; do not change probabilities afterward to reinterpret results.

### 8.5.3 Thresholds and Controller Decisions

Confidence may trigger verification, escalation, or human review, but it cannot grant high-risk permissions. The controller also checks task risk, verification evidence, and remaining budget. Low-risk reversible tasks may use lower thresholds; high-impact actions require explicit authorization and environmental checks.

Match the calibration target to the decision. If the decision is whether to hand a task to a person, measure false acceptances and unnecessary escalations near the threshold. A model can have low overall calibration error yet perform poorly on a critical high-risk slice.

The threshold also changes resource requirements. Under the same assumptions of 40 automatically delivered cases and 60 reviewed cases, a capacity of only 30 manual reviews per day requires rate limiting, a longer service window, or a narrower scope. Lowering the threshold just to clear the queue is not sufficient. The threshold governs quality and coverage; capacity constrains execution. Together they determine the service that can be offered. Passing low-confidence results without review turns a queueing problem into user-facing errors.

A constraint change invalidates the previous confidence estimate. If a schedule scored 0.95 under the original requirements and the user adds “B cannot work on Wednesday,” the old score no longer applies. Version the candidate, constraint set, scoring method, and result together. Revalidation determines whether that candidate remains acceptable; recalibration requires a new sample population. Do not use one “reevaluated” label for both.

Choose the threshold on labeled validation data. Round percentages that the model frequently reports have no special standing. During development, compare several candidate thresholds by the number automatically delivered, errors among them, and cases handed off. After selecting a threshold, evaluate it on independent tasks. Raising it after each observed mistake until the development set is error-free risks overfitting; a sealed test checks whether the threshold generalizes.

Probability binning involves trade-offs. Wide bins combine values such as 0.51 and 0.89 and hide their differences; narrow bins may have too few samples and unstable frequencies. Show sample counts and mean predictions per bin, then analyze by task type. Reduce the number of bins when data is sparse, but retain original probabilities for recalculation. Calibration metrics describe the signal; they do not decide what error rate the business should accept.

If confidence comes from candidate voting, reevaluate it when the generation strategy changes. Temperature, prompt, and deduplication affect agreement. Agreement among three samples is not as precise as the same proportion among ten. Save generation settings and the agreement denominator so the controller can interpret 0.8. Scores from different strategies are not comparable simply because both fields are named `confidence`.

## 8.6 Comparing Three Solution Strategies by Test Case

### 8.6.1 Experimental Setup and Per-Case Results

The experiment used 30 four-person assignment problems. Each person had to occupy exactly one of positions 0–3, selected from their allowed set. Five problems were deliberately infeasible because two people were each restricted to the same single position. A CPU program enumerated all 24 permutations to establish ground truth. The model saw the people and allowed positions, not the solution list.

The experiment compared direct answers, explicit constraint summaries, and three candidates with verification. Direct answers used one call per problem. Explicit summaries asked the model to list constraints and then provide an assignment, also using one call. The third strategy generated three assignments per problem and used a CPU checker to select a valid one. All groups used the same model and sampling settings, with one run per problem and strategy: 30, 30, and 90 calls. The DeepSeek Chat Completions API [6](#ref-8-6) reported alias `deepseek-flash`; temperature was 0.7 and thinking was disabled. Tasks and simulated business data were synthetic. The service returned only an alias, so the underlying model build cannot be independently confirmed. These small-sample results support per-case analysis, not population-level significance or general claims about reasoning ability.

Direct answers and explicit constraint summaries allowed up to 384 output tokens per call. The three-candidate strategy allowed 128 per call, also totaling 384 per problem, but repeated input transmission increased its total usage. “Explicit constraint summary” means the response visibly lists constraints and an assignment.

<a id="tab-8-2"></a>

**Table 8.2** API results for three strategies

| Strategy | Correct tasks | Calls | Input tokens | Output tokens | Median sum of call durations per problem |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct answer | 20/30 | 30 | 3600 | 483 | 426 ms |
| Explicit constraint summary | 26/30 | 30 | 3720 | 2096 | 677 ms |
| Three candidates with exact verification | 26/30 | 90 | 10800 | 1469 | 1434 ms |

The table sums client-observed call durations within each problem. Explicit constraint summaries and three candidates with verification each solved 26 problems, using 30 and 90 calls respectively. They failed on different tasks; the raw responses show which constraints each missed.

For infeasible task L06, direct answering returned an array of four nulls, but the protocol required the entire `assignment` value to be null. The JSON parsed, but the answer was invalid. For L02, none of the three candidates was acceptable, so the verifier could not select a solution the model never generated. These failures concern output semantics and candidate coverage, respectively.

Coverage in Eq. (8.1) depends on the permitted answer type. For a feasible instance, one valid permutation suffices for coverage. For an infeasible instance, the correct answer is a protocol-compliant declaration of infeasibility, supported by enumeration or other independent evidence. Rejecting three permutations rules out only those three. If a solver separately enumerates the space and supplies an infeasibility decision, it has expanded the candidate pool. Evaluation should distinguish model coverage from answers supplied by the solver.

### 8.6.2 Exact Checks and Failure Correction

With only 24 permutations, the checker can solve the problem by enumeration. It verifies people and positions in each proposed assignment, and enumerates the full space to check claims of infeasibility. This exact program provides verification for the three-candidate strategy.

The 24 permutations provide a reference for two checks. Did the pool contain a valid answer, and did selection preserve it? L02 failed the first check. A different ranker would still face the same three invalid assignments. If a valid candidate were discarded, more sampling could mask a selection defect. Exhaustive search grows factorially with group size. Without a complete solver, budget exhaustion leaves feasibility unresolved.

An exact checker can detect duplicate people, disallowed positions, and false claims of infeasibility. For factual investigations, program repair, or long-term planning, verification design and cost depend on evidence, the test environment, and the deadline.

All three strategies produced parseable objects for all 30 tasks and answered 20, 26, and 26 correctly. Field rules can identify errors like L06; errors like L02 require checking all constraints. The records preserve every response, failed-task ID, and independent judgment.

For L02, constraint extraction was correct; the error came when applying constraints to the array. Asking the model to repeat the rules may not change the assignment. A more direct fix is to run a position checker, report C2 and D2’s violations, and generate a repair candidate. For L06, first clarify the output protocol for infeasibility, then validate the no-solution claim.

For a small four-person problem, an available exact solver can find the assignment while the model translates the user’s language into constraints and explains the result. The program’s input still needs validation: omitting an allowed position loses solutions, while adding one creates invalid solutions. Acceptance therefore covers two links: language to constraints, checked against the source; and constraints to assignments, checked by the exact solver.

If the user changes a constraint, save a new version before solving again. If A2’s allowed positions expand from {0,2} to {0,1,2}, invalidate dependent search caches and any old infeasibility proof. Changing only the final answer leaves stale intermediate objects. Constraint versions and evidence references identify which branches need recomputation.

In this run, explicit constraint summaries solved six more tasks than direct answers and used 2,096 − 483 = 1,613 additional output tokens. Three candidates also solved six more, but input usage rose from 3,600 to 10,800 tokens. Both reached 26/30, with summaries using fewer calls; their shared L02 failure shows that explicit constraint checking still matters. Use failure locations to add deterministic checks before increasing sample count.

Compare raw usage before applying changing prices. Direct answers used 3,600 input and 483 output tokens; explicit summaries used 3,720 and 2,096; three candidates used 10,800 and 1,469. If input and output prices differ, multiply each by its applicable rate and add them. Total-token comparisons hide the input/output mix; call counts alone hide the longer summaries.

Both methods solved 26 tasks but not necessarily the same ones. Record per-task overlap, unique successes, and shared failures, then decide whether a combination is worthwhile. If their unique successes are complementary, the system needs a pre-call strategy selector or a reliable post-call answer selector. Taking the best answer after seeing the labels is an oracle upper bound, not an implemented system result.

The three-candidate strategy depends on both generation and checking. The checker validates proposed assignments and enumerates the full space to judge whether `null` is valid; some no-solution cases therefore depend on solver correctness. Report checker implementation, task size, and call budget so readers can judge what transfers to larger scheduling problems. Exact checks are cheap for four people; larger scheduling and optimality proofs need a new cost estimate.

L06 shows why state types need testing. `assignment=null` means the problem was judged infeasible. An array of four nulls represents four positions without identifying anyone to fill them. Both parse, but the business dispatcher must reject the array. Defining separate structures for feasible assignments, infeasibility, and budget stops prevents the controller from guessing outcomes from prose.

Classify failures by where they occur: representation, generation, protocol, or selection. A representation error occurs when the allowed positions encoded for a person differ from those specified in the task. If the constraints are correct but the arrangement violates them, generation failed. Encoding “no solution” as an array of nulls misrepresents the result under the protocol. If the selector discards a feasible candidate, selection failed. A task can fail at several stages. Record the first error and each subsequent state. Tailor the repair to the stage that failed. A generic reminder to “check carefully” cannot address all four problems.

Test the exact program by enumerating all 24 permutations and checking the accepted set. Also test wrong lengths, duplicate or unknown people, and null values. For infeasible tasks, verify that no permutation is accepted; for feasible tasks, reject null values. Run parser and solver tests separately. Recheck repaired objects so that fixing JSON format is not mistaken for fixing the answer.

A bounded repair policy can send violated constraints back to the generator once, then rerun all checks. For L02, the validator reports errors at positions 2 and 3. A repair may swap the two people successfully or introduce a duplicate; the same validator checks either result. Record the before and after candidates and added usage to compare one repair with another independent sample. Untested strategies remain proposals and do not change Table 8.2 results.

Retain attempts that failed to generate a usable candidate. If one of three attempts times out and two return the same invalid array, coverage remains zero, but all three attempts still incur cost. Keeping only valid JSON would remove the timeout from latency and cost totals. Link task-level completion status to candidate-level parsing, constraint, and selection results so readers can recalculate different metrics.

Change one experimental factor at a time. To test verifier feedback, hold the original task, first candidate, and feedback rule fixed. To test more sampling, hold generation settings and selector fixed. To test constraint representation, keep the language requirement and acceptance rule fixed. Support improvements with new run records and leave the original table intact. This lets readers distinguish a proposed repair from a measured result.

## 8.7 Delivering and Reviewing Reasoning Results

Engineering logs should help reproduce actions without preserving the model’s full internal reasoning. Suitable records include shareable subproblems after decomposition, candidate IDs, tool calls and results, brief decision summaries, verifier inputs and outputs, termination reasons, and budget usage.

A shareable plan states a checkable next step, such as “check refund conditions after querying the order status.” It does not require the model to reveal token-by-token internal reasoning. A decision summary says which candidate was selected, which verification results supported it, and which candidates were discarded. Redact personal information, secrets, and protected business data by field, with retention controls.

![Subproblem and candidate IDs, tool events, decision summaries, and verification evidence feed into an audit record linked to the task, trace, versions, and retention policy.](../../images/part2/fig_08_02_reasoning_artifacts-EN.svg)

<a id="fig-8-2"></a>

**Fig. 8.2** How reasoning evidence enters the audit record

ReAct research interleaves reasoning with actions in the environment and uses external observations to update later steps. In engineering systems, tool events are observable records; model-generated interpretations must be read alongside the actual calls and environment results [3](#ref-8-3).

### 8.7.1 Shareable Artifacts and the Scope of the Evidence

Explanations can omit inputs that influenced an answer. Turpin et al. added biasing features to multiple-choice prompts; these features affected answers, but generated explanations did not faithfully disclose their influence [9](#ref-8-9). Retain the original input, candidates, and independent verification events to compare explanations with observed behavior.

In a separate scheduling example, a decision summary might read, “We selected C4. Constraint checker v2 confirmed coverage of every shift. C1 and C3 violated the mutual exclusion rule, and C2 left Sunday night uncovered. We ended the search with two calls left in the budget.” Each claim should link to a candidate or a check event.

If the checker covers only some constraints, list what remains unchecked. Distinguish finding a feasible solution, proving optimality, and failing to find a solution within budget. A passing schedule shows that a feasible candidate exists under the current constraints. Proving optimality usually needs more search or a formal method. A budget stop is not proof of infeasibility.

If a checker covers every registered hard constraint, report “meets the constraints in this task.” If it checks only some, state the scope. If factual evidence is missing, mark it pending verification. If the budget runs out before an acceptable candidate is found, say so. These states need distinct wording; not finding an error is not proof of correctness.

After a schedule passes constraint checks, the system may compare fairness or total cost. Define optimization measures such as hours worked and consecutive night shifts, then report candidate scores, search scope, and the basis for any optimality claim.

Users usually need the result, its applicable conditions, and key evidence. A scheduling report can list the four shifts, the three hard-constraint categories, and check results; irrelevant wording differences between candidates need not appear. Longer explanations are not necessarily easier to review. Each judgment should link to visible evidence.

A decision summary cannot replace source records. If it says a tool call was submitted successfully, auditors must be able to locate the tool event and confirmation from the environment. Model text alone remains unverified. Keep only necessary shareable artifacts, evidence, and state in logs; hidden model reasoning need not be disclosed.

A schedule should include the staff covered, date range, hard-constraint version, and check status. A factual analysis should include source dates and unverified items. A code candidate should identify the change scope and checks run. State limitations in terms of the relevant objects so readers can decide whether they apply.

A vague statement such as “there may be errors” does not identify a gap. If only coverage and mutual exclusion were checked, say that working-hour or legal-rest requirements remain unchecked. If a tool could not read data, identify the missing facts. A limited, specific conclusion helps the next person continue.

### 8.7.2 Handoff, Acceptance, and Final Review

If search finds no acceptable result, hand off the verified constraints, conflict list, and candidate-check results. A reviewer can then clarify requirements or repair the schedule without rereading everything. Remove irrelevant long explanations and retain facts needed for the next step.

The handoff record states why the task was transferred, what remains unresolved, and what has already been done. The receiving person authenticates and acts within their approval scope. Retain any out-of-scope candidate and gateway rejection events.

A foundation model can propose candidates, decompose problems, and adjust steps based on feedback. The system organizes these abilities through state, verification, and budget controls. Strong benchmark performance makes a model worth considering for those tasks and conditions; the application still needs defined objectives, evidence, feasibility checks, and stop conditions.

When reviewing reasoning papers, record generation, selection, and verification methods separately. A more complex generator can still produce wrong results if the verifier is flawed. Improving verification may change delivery without lengthening generation. Separating these components helps engineers locate what to change.

Reviewers should extract testable claims from the report. “The schedule covers every shift” requires checking each of the four shifts. “Everyone has a day off” requires at least one unscheduled day per person. “This is optimal” requires a defined objective and comparison basis. These claims sound similar but carry different proof obligations.

Next, check whether evidence is independent. The model’s statement “I checked each item” is still generated text. A checker report is useful only if the checker read the correct version. A human review should state its scope. The number of evidence types alone does not establish sufficiency.

Compare the original task with its intermediate representation. If the source says “A cannot work nights on Monday” but extraction says “A cannot work nights on any day,” the checker wrongly narrows the feasible set. If the source says “everyone needs at least one day off” but extraction checks only that “no one works two consecutive shifts,” it misses a different failure. Check for both tightened and weakened constraints.

Then check that candidate selection followed the rules. If the controller promises to verify first but delivers C2 because it returned sooner, the failure is in control flow. If every candidate was checked but the verifier missed mutual exclusion, the failure is in the verification specification. Distinguishing the location makes the repair concrete.

Budget records show how many opportunities each method used. One direct attempt, five samples, and multilevel tree search cannot be compared without accounting for these differences. Constructed examples can use stipulated call counts; real systems should record generation, scoring, tool, and cancellation costs. Measure tokens and valid candidates separately so long outputs are not mistaken for independent evidence.

At delivery, identify feasible solutions, unchecked items, and the point at which the budget ran out. List decisions requiring human judgment as specific questions so users can adopt the result, provide evidence, or revise the task.

A scheduling report gives the final table, constraint version, and results of the four checks, plus any working-hour or legal restrictions still awaiting verification. Keep search logs in the audit record so reviewers can trace why candidates were retained or discarded.

Separate the result from its supporting evidence. Store staff assignments in the schedule. Put constraint versions, individual check results, and relevant conflicts in the evidence record. Users can read the result and brief explanation; maintainers can follow references to check records. Generate explanations from verified objects rather than inventing reasons unrelated to the assignment. If an explanation says C2 is at position 3 while the result places it at position 2, the display layer should flag the mismatch.

A human handoff should preserve what is already known. For an ambiguous constraint, provide the original wording, both interpretations, and their consequences. For a budget stop, provide the current candidate and unexplored region. For verifier disagreement, provide the candidate and conflicting check results. Each case needs a different decision; a generic “please verify further” makes the reviewer repeat completed work.

A solution can be checked along three chains: source requirements to constraints, constraints to candidates, and candidates to the delivered explanation. The first catches changes to the problem, the second checks the assignment, and the third checks whether the explanation is faithful. The generator, verifier, and presentation layer handle these stages, producing inspectable artifacts. The reasoning method can vary; keep the links between all three chains clear.

The final report can use the cost example above. The solution [A2, C2, D2, B2] assigns one person to each position and satisfies all allowed-position rules, at total cost 4. Since each person’s minimum possible cost is 1, any full arrangement costs at least 4. Readers can check feasibility, arithmetic, and optimality separately without reading the entire search trace or relying on “I thought carefully” as evidence.

If the budget runs out after the search finds a cost-7 assignment, report “We found a feasible assignment costing 7, but the search for the minimum is incomplete.” Retain the unexplored branches. If the checker verified allowed positions but skipped uniqueness, report that gap before claiming success. The user can then authorize more computation, accept the current feasible assignment, or revise the objective.

The minimum evidence to retain depends on the problem. For a four-person task, save the allowed sets and candidates. For a large schedule, retain the constraint-file digest, solver version, result, and necessary proof references. For a research report, retain key sources and check conclusions. More generated text cannot replace missing source constraints. Ensure all three traceability chains are complete, then set the detail level under privacy and retention rules.

## Chapter Summary

Representation determines which constraints the solver sees. Sampling and search determine which candidates reach evaluation. Verification and selection determine which results reach the user. If no correct candidate appears, examine the specification and search space. If correct answers are routinely overlooked, inspect verification and selection. Task-level evaluation should report coverage, false acceptance, correct delivery and computational cost, distinguishing budget exhaustion from proven infeasibility.

## References

<a id="ref-8-1"></a>

[1] Kadavath S, Conerly T, Askell A, et al. (2022). [Language Models (Mostly) Know What They Know](https://arxiv.org/abs/2207.05221).

<a id="ref-8-2"></a>

[2] Wang X, Wei J, Schuurmans D, Le Q, Chi E, Narang S, Chowdhery A, Zhou D (2023). [Self-Consistency Improves Chain of Thought Reasoning in Language Models](https://arxiv.org/abs/2203.11171). ICLR 2023.

<a id="ref-8-3"></a>

[3] Yao S, Zhao J, Yu D, Du N, Shafran I, Narasimhan K, Cao Y (2023). [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629). ICLR 2023.

<a id="ref-8-4"></a>

[4] Yao S, Yu D, Zhao J, Shafran I, Griffiths T, Cao Y, Narasimhan K (2023). [Tree of Thoughts: Deliberate Problem Solving with Large Language Models](https://proceedings.neurips.cc/paper_files/paper/2023/hash/271db9922b8d1f4dd7aaef84ed5ac703-Abstract-Conference.html). Advances in Neural Information Processing Systems, 36.

<a id="ref-8-5"></a>

[5] Jiang Z, Araki J, Ding H, Neubig G (2021). [How Can We Know When Language Models Know? On the Calibration of Language Models for Question Answering](https://aclanthology.org/2021.tacl-1.57/). Transactions of the Association for Computational Linguistics, 9:962–977. DOI:10.1162/tacl_a_00407.

<a id="ref-8-6"></a>

[6] DeepSeek (n.d.). [Chat Completions API](https://api-docs.deepseek.com/api/create-chat-completion/). [2026-12-02].

<a id="ref-8-7"></a>

[7] Wei J, Wang X, Schuurmans D, et al. (2022). [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903). Advances in Neural Information Processing Systems, 35:24824–24837.

<a id="ref-8-8"></a>

[8] Lightman H, Kosaraju V, Burda Y, et al. (2023). [Let's Verify Step by Step](https://arxiv.org/abs/2305.20050). arXiv:2305.20050.

<a id="ref-8-9"></a>

[9] Turpin M, Michael J, Perez E, Bowman S R (2023). [Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting](https://arxiv.org/abs/2305.04388). Advances in Neural Information Processing Systems, 36.

<a id="ref-8-10"></a>

[10] Guo C, Pleiss G, Sun Y, Weinberger K Q (2017). [On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html). Proceedings of ICML 2017, PMLR 70:1321–1330.
