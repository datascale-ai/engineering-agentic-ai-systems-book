---
title: "Chapter 10: Iterative Reasoning and Plan Revision"
chapter: 10
part: 3
owner: "C"
status: g1-draft
version: "zh-g1-0.3"
date: "2026-11-02"
---

# Chapter 10: Iterative Reasoning and Plan Revision

**Iterative Reasoning and Plan Revision**

Version zh-g1-0.3, 2026-11-02.

**Abstract** Long-horizon agent tasks often encounter changing goals, unavailable tools, or environmental shifts during execution. Revision must respond to new observations while protecting actions already taken. A procurement example in which an inventory change leads to duplicate payment motivates checkpoints that bind progress evidence, waiting states, consecutive checks without progress, and resource budgets. The chapter explains when to revise locally, replan globally, terminate, or escalate to a human. Version differences and dependency recomputation preserve established facts. A comparison of three strategies on ten deterministic eleven-node task chains tests the control mechanisms. It measures neither model capability nor production performance. The resulting design supports bounded, traceable revision without automatically replaying side effects.

**Keywords** Iterative planning, checkpoint, plan revision, progress evidence, plan stability, long-horizon execution, side-effect protection.

Prerequisites include task graphs, dependencies, and acceptance criteria from [Chapter 9: Task Decomposition and Planning](ch09_task_decomposition_planning.md), basic directed acyclic graphs (DAGs), topological sorting, and state machines. See [Ch12](ch12_action_execution.md) for controls on side effects, [Ch13](ch13_action_traces_recovery.md) for business acceptance and recovery evidence, and [Ch23](../part6/ch23_sessions_events_state.md) for persistent checkpoints. These are interfaces to integrate with. The chapter assumes no shared implementation is already available.

Code and data are in `examples/ch10/revision.py`, `run_experiment.py`, `task_chains.jsonl`, `checkpoint_policy.yaml`, and `plan_revision_log.jsonl`. Tests start at `tests/ch10/test_revision.py`. All examples are original instructional material under the MIT license. They require Python 3.11+ and PyYAML. The experimental output `environment.json` records versions and hashes. The environment is a deterministic simulation. The figures are Fig-10-01 and Fig-10-02, and the tables are Tab-10-01 and Tab-10-02.

## 10.1 Duplicate Payment After an Inventory Change

### Case-10-01 A New Plan Loses Track of a Prior Action

A procurement assistant receives a request to complete an office supply purchase. The initial plan reads the procurement policy, checks the approval limit, registers the order, pays, confirms inventory, arranges shipping, and finally verifies receipt. This deliberately fragile workflow rechecks stock only after payment to expose a revision problem. It is a constructed example, neither an actual corporate incident nor a recommended procurement process.

At the payment node, the system obtains a verifiable payment record for order `order-17`, with business side-effect key `order-17:payment`. The inventory service then reports that the original warehouse is out of stock but another can supply the same items. Interpreting the old plan as infeasible, the planner generates a new purchase plan from scratch. Its sequence reads smoothly, but payment appears again as an outstanding action. An executor that checks only the new node ID without looking up payment under the original business key may allow a second payment to take effect.

Two payment records are the visible symptom. Diagnosis must go further. The inventory change invalidated the shipping route without establishing that the first payment never occurred. Inspect the original plan version, payment request correlation, payment record, inventory observation time, and provenance of the new nodes separately. If the new plan fails to inherit the action ledger, changing a prompt sentence leaves the next replanning cycle vulnerable to the same loss of history.

A repair separates three kinds of information. **Execution facts** record that payment occurred. Replacing the graph cannot erase that fact. **Current validity** concerns whether the payment can still cover fulfillment from the new warehouse, a question for business rules and evidence. **Future intent** describes what the system proposes to do next and may change within authorization and budget. Historical facts persist, validity can change, and versioned intent can be replaced. A single Boolean for step completion cannot capture these differences when goals change.

In the recoverable branch, the supplier confirms that the order can switch warehouses and the payment remains valid for the new fulfillment arrangement. Revision retires only the unexecuted inventory and shipping nodes, adds verification of the alternative warehouse and a new shipping node, and preserves the payment key and evidence. Escalate to a human if the new warehouse requires another contract, payment status is uncertain, or refund authority is insufficient. Even authorized compensation is a new business action. It cannot erase the original payment and differs from a database transaction rollback. [Ch12](ch12_action_execution.md) handles this execution boundary. Here we specify only the protection revision requires.

This is the intended resolution of a constructed case. No live payment system was measured. The in-memory experiment below models a similar side effect through ticket registration and includes a deliberately unsafe ablation that loses history. Neither example establishes that any payment platform supports idempotency or remote exactly-once execution.

### From Generating a Plan to Maintaining It

One-shot planning asks how to accomplish a task given what is known now. Revision during execution asks which commitments remain valid in light of a new observation and what must change next. Plan-and-Solve studies prompts that decompose problems before solving them, primarily in mathematics, commonsense reasoning, and symbolic reasoning. It helps distinguish plan representation from stepwise solution but offers no direct basis for conclusions about recovering external side effects. [9] This chapter begins once external state has changed and focuses on maintaining an executable, verifiable plan for the remaining work.

More frequent revision is not necessarily better. Rephrasing a plan without new observations consumes budget, increases drift, and obscures which version governs execution. A practical loop must explain why a check is due, whether the observation is trustworthy, whether progress is real, whether changes are necessary, whether history survives, and when to stop. Its outputs include a new task graph, an auditable relationship between versions, and a reason for stopping.

## 10.2 Checkpoints and Progress Assessment

### A Checkpoint as a Decision Boundary

At a checkpoint, the system pauses advancement of future intent to reconcile the current plan with observations and budget. At minimum, it reads the active plan version, goal version, execution facts, progress and completion evidence, external waiting state, and resource ledger. It chooses to continue, wait, revise, terminate, escalate, or declare completion. A checkpoint need not invoke a model every time, and a prompt to reflect cannot implement it alone.

Receding-horizon control offers a design analogy. Solve a finite-horizon problem from the current state, apply the first control, then decide again from the new state. [2] A language agent can likewise keep distant plans coarse and commit only to verifiable near-term actions. Control-theoretic stability depends on assumptions about the system model, feasibility, and uncertainty. Taking one step and observing again does not establish agent convergence or safety. The analogy concerns feedback structure, without importing a stability theorem.

ReAct interleaves reasoning, action, and environmental observations, illustrating how agents can track progress, obtain information, and adjust actions. Its error analysis also includes cases of agents trapped in repeated steps. [3] The design therefore allows models to use observations while requiring controllers to bound unproductive loops. A model may propose changes, but its self-assessment cannot override budget and side-effect controls.

Three triggers are common. Events include goal version changes, explicit tool retirement, resource changes, and uncertain action outcomes. Milestones follow completion of a group of dependent business steps. Timers support long waits and observation refreshes. Cap the cost of scheduled checks to avoid rapid polling when a service has no new state. Coalesce simultaneous triggers into one check against the same state version instead of generating a plan for each event.

### Observations and Evidence

An observation describes what the system saw, such as zero inventory, a retired tool version, or an approval still in the queue. Evidence supports a specific assertion, such as approval of the ticket required by the current goal with terms matching its version. An observation may justify revision without proving node completion. A tool response may acknowledge only receipt of a request.

Let `v` denote a node, `g_t` the current goal version, and `E_t` the valid evidence set. Mark the node complete only when its acceptance predicate `A_v(E_t,g_t)` passes and no required external outcome remains unknown. Business rules define `A_v`. A planner cannot relax it after execution fails. HTTP success describes protocol behavior. Ticket existence, approval, and content correctness each require verification. Evidence must be traceable to its source, verifier, time, and applicable goal. Ch13 and related shared contracts specify the formal representation.

Inner Monologue distinguishes success detection, continuous scene descriptions, and actively solicited feedback, showing how multiple feedback channels enter closed-loop planning. Its limitations include false positives and negatives in success detection and failures introduced by assumptions about scene descriptions. [5] A message saying “success” thus needs interpretation in light of its source. When evidence conflicts, retain uncertainty and request verification. A model’s preference cannot justify overwriting another record.

Evidence also has scope. Yesterday’s inventory check at warehouse A cannot automatically justify switching to warehouse B today. Approval to buy 10 devices under an old goal may not authorize 20 under a new one. A payment record, however, still establishes that payment occurred. When goals change, reassess which current conditions each item of evidence supports instead of discarding everything. This distinction lets local revision preserve completed work.

### Waiting, Long Operations, and Stalls

Long intervals without a newly completed node need not indicate a lack of progress. Legitimate approval may take hours, and an import may increase the completion count only when batches commit. Use business-relevant signals such as verified document counts, acknowledged chunks, approval stages, or a reliable service progress cursor. Generated tokens and additional log lines alone say little.

Waiting here means that a known external condition is outstanding and the next check time or event source is clear. Record the object of the wait, start time, maximum duration, next checkpoint, and escalation owner. An “in progress” message without a new cursor, business stage, or trusted heartbeat cannot reset the no-progress counter indefinitely. Conversely, reliable new business progress warrants keeping the plan even when the node has yet to finish.

A consecutive counter expresses the policy. Let `p_t` indicate whether check `t` yields verified new business progress. Then `z_t=0` when `p_t` is true and otherwise `z_t=z_(t-1)+1`. Only fresh progress relevant to the current execution can reset the counter. Rereading the same event, the same “processing” message, or stale evidence does not qualify. Terminate or escalate at the limit instead of clearing the counter and replanning. This threshold is a chapter policy, with no claim of universal optimality in the literature.

A practical stall window must also account for elapsed time. Three checks a second apart have very different implications from three checks an hour apart. Configure the counter and deadline separately. The former limits idle iterations and the latter bounds total waiting time. The example uses logical ticks and demonstrates a cutoff at three consecutive checks without progress. It omits production leases, clock drift, and delayed-event coalescing.

### Matching Observations to the Correct Execution Snapshot

Message timestamps alone cannot establish freshness. The checkpoint must identify the goal, object, and action an observation describes. An approval result timestamped now may concern an earlier application and provide no support for completing the current one. A new inventory reply about the old warehouse likewise leaves the replacement plan uncertain. Temporal freshness and semantic applicability require separate checks.

The sample observation below illustrates which associations to retain. It defines no shared event format. The in-memory example uses fewer fields to demonstrate the control rules.

```yaml
observation_id: ticket-17-status-8
object_ref: ticket-17
goal_version: 2
observed_plan_version: 3
action_ref: submit-17
source: mock_ticket_status
source_cursor: 8
fact: approval_pending
progress_cursor: 4
evidence_ref: status-snapshot-8
```

Here `source_cursor` records how far the source has advanced through status events, while `progress_cursor` identifies the business stage. The two may move independently. A service can issue successive events without leaving the current approval stage. Treating a new sequence number as progress would reset the no-progress counter forever. Conversely, when a stage produces additional recognized partial results, a finer progress definition can capture them before the whole node finishes.

First scope each observation to a task and object, then assess its relevance to the active version. An older `observed_plan_version` does not justify discarding the message. It may report that an earlier action has just taken effect. Reconcile the fact with its action ledger before assessing whether it supports the current plan. Results from earlier versions can extend history but cannot directly dispatch successors in the new version. This also keeps late success messages from restarting suspended tasks.

For cancellation, deadlines, and permission changes, identify who may change future intent. Ordinary service text can describe failure but cannot redefine the user’s goal. An instruction of unknown origin to skip approval and submit provides no grounds for revision. Adapters must process trusted goal updates, business state, and tool data separately. Control authority must be distinguishable by source without relying on a model’s reading of tone.

The snapshot also limits a candidate’s lifetime. Suppose observations were read at plan version 3, but that version performed a write during candidate generation. The candidate’s view of unexecuted work may already be stale. Recheck protected actions and the active version before installation. Discard or recompute on mismatch. Although the single-threaded example avoids this race, the interface should accommodate an expected version and a place to check it from the outset. Adding a prompt after a duplicate operation is too late.

### Measuring Progress After Revision

Progress displays can obscure changes. An old plan has ten required nodes, five complete. Two new checks raise the denominator to twelve. Keeping the display at 50% hides the added work, while displaying about 42% may suggest that completed work has gone backward. Show completed items, required items, and newly added items for the current plan together, and retain historical statistics for earlier versions.

The ratio works only where equal weighting makes business sense. Reading a policy and obtaining approval can involve very different workloads. Counting each as one node measures node counts alone, with no implication for elapsed time or cost. Set workload weights before execution or in an explicitly versioned revision. Lowering the weights of difficult remaining tasks after failure can raise displayed progress without advancing the work.

The chapter therefore separates consecutive checks without progress from the displayed percentage. The former depends on fresh, verified events. The latter summarizes a particular plan version. Replacing six future nodes adds no completed items. Producing a more detailed plan likewise constitutes no execution progress. A testable hypothesis from reflection can count as diagnostic progress, but must remain distinct from completed business steps in the user’s task.

Guard against double-counting partial progress across versions. If a replacement node instance only references existing evidence and produces nothing new, counting both instances inflates the numerator. Use stable associations to business outcomes such as a particular application registration, verified document, or approval result. Node instances track execution arrangements. Outcomes establish what was actually accomplished. Their counts need not match.

### Budget as Part of State

The remaining budget must be more than a number suggested in a prompt. Charge the ledger for actions, state reads, checks after waits, candidate generation, and plan validation. A real system may track a vector of calls, tokens, time, fees, and revisions and stop or escalate at any hard limit. Unlike units cannot be added directly. For weighted costs, specify the business meaning of the weights and when they were updated.

The experiment uses a single synthetic cost unit. Each action costs 1 tick, each checkpoint 1 tick, and planning costs 1 tick per future node replaced. The initial budget is 40 ticks. At most 3 revised versions may be installed, and 3 consecutive checks without progress terminate the run. Reserve at least 2 ticks before acting to cover the action and checkpoint. Before installing a candidate, also ensure that at least one subsequent action and check remain affordable. These settings represent neither API prices nor service latency nor an optimal model configuration.

Let `b_t` be the remaining ticks and `c_t>0` the charge for an action, waiting check, or planning. Then `b_(t+1)=b_t-c_t`, with `c_t<=b_t` required before charging. If every continued iteration incurs positive cost and the budget is never replenished at exhaustion, the example has a finite step bound. This proves bounded termination without guaranteeing that the business task finishes first. A human budget increase requires a new authorization event with its own rationale and version.

### State Machine and Triggers

**Fig-10-01 Checkpoint and replanning state machine.** Bilingual labels appear in `docs/images/ch10/labels.tsv`. Execution leads to a checkpoint, then continuation or bounded waiting, revision, completion, or termination/escalation. Unknown side effects take priority for escalation and verification. Budget exhaustion leads to a terminal state. Completion requires external acceptance.

![Fig-10-01 Checkpoint and plan revision state machine](../../images/ch10/figures/Fig-10-01.svg)

**Tab-10-01 Revision triggers, evidence, actions, and limits**

| Trigger | Minimum observations and evidence | Checkpoint action | Limits and responsibilities |
|---|---|---|---|
| Human goal change | New goal version from an authorized source and scope of change | Freeze future dispatch, reassess evidence, revise locally or globally | Models cannot expand authority. At most 3 installations in the experiment |
| Confirmed tool failure | Capability version and availability changes, effect of prior requests | Use an authorized substitute or escalate if no equivalent exists | Ch11 covers tools and Ch12 covers side effects |
| Environmental change | External observation of resource versions or invalid constraints or preconditions | Compute the affected closure and recalculate dependencies and budget | Preserve historical facts and verify the replacement |
| Legitimate long wait | Object, next observation source, deadline | Bound and charge for the wait | A new heartbeat need not signal business progress |
| Consecutive checks without progress | Repeated checks yield no verifiable progress | Terminate or escalate to a human | Example threshold of 3. Replanning cannot reset the count |
| Unknown external outcome | Request sent, outcome unconfirmed | Verify state or escalate if verification is impossible | Never automatically replay actions with actual or possible side effects |
| Budget exhaustion | Traceable ledger reaches a hard limit | Terminate or escalate, preserving evidence and cursors | No negative balance or automatic increase |

A goal change and tool failure can coincide. Avoid automatically revising twice. Establish the authoritative goal, query execution facts, and then propose a version satisfying the new conditions. When conditions fluctuate, pausing dispatch until observations stabilize generally makes auditing easier. Business deadlines and permissions still govern whether to combine triggers and how long to wait.

## 10.3 Local and Global Plan Revision

### Constructing the Remaining Problem from Current Facts

Let the active plan be a directed acyclic graph `P_v=(V,E)`, where `v` denotes its version. Nodes specify dependencies, preconditions, postconditions, required capabilities, budgets, and acceptance criteria. The execution ledger records actions taken. The evidence ledger records which business assertions those actions support. Revision reads the current goal, new observations, and both ledgers. Future intentions from an earlier plan are not environmental facts, and model memory cannot substitute for an execution ledger.

Fox and colleagues characterize dynamic planning in terms of the original state and goals, the original plan, and the changed state and goals. They examine plan stability when planning from scratch versus adapting an existing plan. Their formulation explicitly begins with the current state and remaining unexecuted plan because prior execution cannot be withdrawn. [1] Global replanning can discard the old future structure while retaining execution history. Local revision additionally seeks to preserve future structure that remains valid.

The original study measures stability through differences between actions in plans and acknowledges the simplification. Engineering systems must also account for dependency changes, approval commitments, and business side effects. Changing the same number of nodes carries different risks for read-only retrieval and irreversible payments. The logs therefore capture nodes added or retired and edges added or removed, beyond counting changes in wording. These logs are a chapter proposal. No book-wide trace format has been finalized here.

### Reflection as a Verifiable Proposal

Reflection can explain deviations and propose revisions given explicit inputs and outputs. Inputs comprise the current goal version, failure observations, relevant evidence, active graph, protected history, and budget. Outputs should specify an error category, invalidated assumption, smallest affected scope, alternatives, evidence requirements, and stopping conditions. A natural language rationale can summarize the proposal but cannot authorize execution. There is no need to retain lengthy hidden reasoning.

For example, a tool explicitly reports that its old version has been retired. A proposal might read, “The capability required by `n6` is unavailable. Use the registered fallback. Replace `n6` and unexecuted successors that depend on its result. Preserve `n1—n5` and the ticket registration key. Escalate if the fallback cannot supply equivalent acceptance evidence.” Each clause can be checked. “Try a better plan” lacks an observation, change scope, and exit condition and cannot serve as an audit record.

Reflexion separates actor, evaluator, and verbal reflection components, converting feedback into textual experience for later trials. The paper discusses local optima and testing limitations involving complex APIs, impure functions, and concurrency. [4] This chapter adopts only the idea of using feedback to propose improvements. Replacing a graph within a task differs from learning long-term experience. [Ch17](../part4/ch17_reflection_adaptation.md) covers how to distill, retain, and invalidate that experience. Persuasive reflection cannot justify success without adequate independent business evidence.

### Inputs, Outputs, and Invariants of Local Revision

The minimal algorithm takes a valid DAG, completed nodes, a fresh unconsumed observation, invalidated roots, protected side effects, and a budget. It returns a new version and a change ledger or explicitly rejects revision. The completed set must be closed under dependencies. Each required predecessor of a completed node must have an explainable completion record. The example rejects inconsistencies outright because it does not support bypassing dependencies and reconciling them later.

Four invariants hold. Completed nodes retain their IDs, definitions, and existing evidence references. Actions that may already have produced side effects but have yet to pass acceptance stay outside automatic replacement. The candidate contains no cycles, duplicate IDs, or dangling references to retired nodes. Rejection leaves the active graph and installed revision count unchanged. A failed candidate generated by a real model still costs money, so production systems must account for the generation budget consumed. This model-free example only validates in-memory candidates on rejection. It makes no claim that real inference is free.

Preserving completion facts does not guarantee that completion remains applicable to a new goal. If the user changes “register an equipment repair ticket” to “withdraw the repair request,” registration remains a fact but ceases to be the endpoint. Plan newly authorized actions from the current facts and record whether withdrawal is allowed. If the graph can appear feasible only by modifying a completed node, the state semantics exceed this conservative reviser’s capabilities. Escalate for verification.

### From Invalidated Roots to the Affected Closure

The local algorithm first identifies the set `R` of unexecuted nodes whose preconditions a new observation directly contradicts. It follows outgoing dependency edges to all unexecuted successors, forming the affected closure `S`. This conservative rule rebuilds anything that depends on an invalidated result. It can cause extra revision but prevents reuse of successors without proof of output compatibility.

If traversal encounters a completed successor, simply retiring it would hide a conflict between the observation and execution history or a problem with evidence applicability. The example rejects and escalates while retaining the completion record. A more precise system could represent “executed” and “evidence revoked” separately and then plan remediation. That extension would require coordination among A, Ch12, and Ch13.

Create a new stable instance ID for each outstanding node in `S` and retire its old ID. Remap dependencies to other replaced nodes using their new IDs and preserve references to retained nodes. Then topologically sort the entire active graph again and recompute in-degrees and the ready set. Merely changing a tool name in an array can leave successors pointing to old IDs or overlook a new unmet precondition.

A substitute tool with fully equivalent results could in principle preserve more successors. Equivalence requires evidence of compatible input and output semantics, versions, permissions, business scope, and acceptance criteria. Similar tool names cannot justify skipping impact analysis. This algorithm deliberately computes a conservative closure without attempting an automatic proof of equivalence.

### Graph Differences and Dependency Recomputation

**Fig-10-02 Differences between task graphs, showing completed nodes and invalidated dependencies.** Two four-node chains depict `v1: A→B→C→D` and `v2: A→B→C2→D2` one above the other. Completed nodes A/B remain. Unexecuted C/D are retired and C2/D2 added. Edges B→C and C→D disappear, replaced by B→C2 and C2→D2. Bilingual labels are maintained separately.

![Fig-10-02 Task graphs before and after revision](../../images/ch10/figures/Fig-10-02.svg)

The new version still contains more than two nodes. A and B remain in the active graph as evidence-backed historical prerequisites. C and D remain in the retirement record and never reenter the ready queue. Removing A/B from the active graph would leave C2’s reference to B dangling. Marking B unexecuted to resolve that reference would recreate the duplicate side effect from the opening example.

More complex graphs require attention to fan-out and joins. Suppose B branches into resource checks C→D and an independent read-only summary I. When only C’s resource changes, the conservative local closure includes C/D and preserves I. Global replanning rebuilds C/D/I. Any eventual join is also a successor of C and requires rechecking. A branching test fixture verifies that I survives. It contributes no additional performance sample to the ten-chain experiment.

### Case-10-05 Two Revisions at a Branch Join

The four-node graph illustrates version changes but cannot show preservation of unrelated branches. This case starts with eleven nodes. The confirmed prefix `r→p→w` reads, checks conditions, and registers an application. The branch `w→a→b` handles resources and evidence, while `w→i→j` independently summarizes policy through read-only operations. The branches join at `m`, followed by `q→v→z` for approval, verification, and archiving. Both future branches depend on the established registration at `w`, which carries a stable business key.

The confirmed prefix is already in place and 40 ticks remain at the checkpoint. Costs here start at that checkpoint and cannot be compared directly with the 40 ticks available at task initiation in Exp-10-01. The case stipulates that the resource change invalidates only the precondition of `a`, leaving registration and the policy summary valid. The reviser computes scope from these business conditions without guessing whether the policy branch is unrelated.

Successor traversal gives six unexecuted nodes in the local scope, `a, b, m, q, v, z`. Nodes `i, j` have no dependency on the resource branch and can remain. Global revision covers all eight unfinished nodes. Each strategy spends 1 tick checking the first observation. Replacing six nodes locally leaves 33 ticks, while replacing eight globally leaves 31. Both protect completed `r, p, w`. They differ in the future structure they retain, with neither permitting replay.

In local version 2, `a@v2` still depends on `w`, `b@v2` depends on `a@v2`, and the join `m@v2` depends on both `b@v2` and the original `j`. Preserving the independent branch does not license removing necessary cross-branch dependencies. Dropping `j` from the join could leave a valid DAG while violating the requirement for both kinds of evidence. A topological check alone would miss this omission.

Deterministic read-only results then complete `a@v2, b@v2, i, j` in order. Each action and check costs 1 tick apiece, leaving 31, 29, 27, and 25 ticks respectively. The second observation changes the goal version for subsequent approval. The resource evidence and policy summary remain usable. The invalidated root is therefore the unexecuted `m@v2`. The four completed read-only nodes retain their status.

The second check costs 1 tick, leaving 24. Replacing the join and its three successors costs another 4, leaving 20 and advancing the plan to version 3. The new join ID in code is `m@v2@v3`, still with predecessors `b@v2` and `j`. Nested suffixes are an instructional convention. What matters is traceability from new instances to old ones and resolution of every active dependency. A production system could use compact instance IDs and separate provenance fields.

Run `examples/ch10/branch_revision.py` for output in `branch_results/`. It executes two graph revisions and four read-only mock actions, checking preservation of the completed prefix and independent branch objects, rewiring of join edges, the balance, and observation deduplication. Resubmitting the second observation is rejected without changing the budget or installation count. The no-progress counter remains at 1 after the second revision. Changing graphs did not reset it.

The case leaves the future suffix of version 3 unexecuted, explicitly retaining `business_task_accepted=false`. It shows that local scope can be smaller than the remaining scope and that successive revisions can preserve completed facts. It establishes no completed ticket and contributes nothing to the denominator of ten tasks in Exp-10-01. Replacing two fewer nodes in the first round saves precisely two synthetic ticks. It cannot establish any percentage reduction in model calls or actual business costs.

### Comparing Candidates

Node counts miss several key dimensions. First check goal coverage, including all current required acceptance criteria and any unauthorized objectives. Then examine historical consistency, identifying actions reused, facts still unknown, and remedies requiring new permissions. Only then compare structural stability and cost, including retained future work and resource sufficiency under the new constraints. Reversing this order can favor a cheap candidate that quietly drops acceptance steps.

In the branch example, deleting the entire approval suffix saves replacement cost but loses goal coverage. Repeating registration makes the workflow look orderly but violates history protection. Keeping `i, j` while disconnecting the join can preserve structural validity while losing an evidence requirement. None of these candidates qualifies for installation merely by passing a topological sort. Structural checks identify unschedulable graphs. Semantic checks establish whether the graph still accomplishes the user’s task.

Review can proceed by elimination. First reject candidates that violate goal, permission, unknown side-effect, or hard budget constraints. Compare evidence needs, scope of revision, and estimated cost among the survivors. When several candidates are feasible, business priorities determine how much stability matters. The model should not invent an aggregate score. Explicit categories and human decisions often make risks without reliable numerical models easier to review than a deceptively precise decimal.

Distinguish reasons for failure. Rephrasing within the same permission scope cannot supply missing tool permissions. A genuinely unavailable resource requires an alternative route or goal adjustment. A dependency cycle is first a graph construction error. Sending every failure back for regeneration spends budget without adding information. Another proposal has a new basis only when inputs, understanding of constraints, or available evidence changes.

The example charges no model fees for rejected in-memory candidates because it invokes no model. With a real generator, the ledger must retain token and query costs incurred before rejection. Track installed revisions, candidate attempts, and generation costs separately. Otherwise a system can generate invalid candidates indefinitely while claiming the revision limit has yet to be reached.

### When Global Replanning Is Necessary

Global replanning solves for all unfinished goals from the current verifiable state without using the old future structure as the default solution. It can be clearer than continued patching when goal structure changes substantially, core constraints shift, local candidates repeatedly fail, or no valid fragment remains. The execution ledger and protected side effects remain binding even when replanning globally.

Plan stability is not an absolute objective. Fundamental environmental changes can turn enforced preservation into a commitment to a poor or infeasible path. Fox and colleagues consider dynamic environments without extreme volatility and provide no guarantee that local revision is universally faster. [1] Compare the value of retaining structure with the cost of validating it and specify which changes invalidate old commitments.

The global and local groups share the acceptance mechanism and side-effect protection. They differ only in how much unexecuted structure they preserve. The separate `unsafe_full` ablation deliberately clears the completed set and disables simulated deduplication to demonstrate the risk of losing history. It is an instructional counterexample. Its failure establishes neither a standard implementation of global replanning nor a general safety verdict on global methods.

### Output Compatibility and Conservative Closure

A conservative closure rebuilds all future work that depends on invalidated results. The rule is easy to explain but may cause unnecessary revision. A more selective approach could check whether a replacement preserves the original output contract. For example, a backup read-only query might return an inventory snapshot with equivalent semantics, while successors consume only available quantity and no supplier-specific fields. Verified compatibility might permit rechecking some successors without creating new instances.

First define the scope of equivalent meaning. Identical JSON field names establish nothing about units, time windows, warehouses, or permission scopes. An endpoint reporting current availability and one reporting expected arrivals cannot support the same shipping precondition even if both fields are named `quantity`. Check the business fact the successor consumes, beyond verifying that both values are integers.

A change of source may also affect acceptance. A report may allow an internal cache for estimates but require the original policy for a formal application. A replacement retriever can return similar passages with insufficient provenance. Preserving successors when format stays constant but evidence quality falls may defer discovery until final acceptance. Add the new evidence requirement explicitly to the remaining graph during revision instead of hiding it in a vague final check.

The implementation chooses conservative closure to keep this trade-off visible. It does not implement the compatibility optimization. An extension should add compatibility inputs, fallback rules restoring conservative scope on failure, and counterexample tests. Report graph processing cost separately from the query cost of proving compatibility. Replacing fewer nodes may still cost more overall if verification costs more than rebuilding the suffix.

### Minimal Implementation and Cost

The excerpt corresponds to `revise` in `examples/ch10/revision.py`, omitting preliminary validation and difference serialization. The version label `ch10-proposal-v0` identifies a local proposal rather than a shared Plan definition.

```python
local_scope = affected_nodes(plan, roots, completed)
scope = local_scope if mode == 'local' else active_ids - completed
if scope & protected:
    raise ValueError('Reconcile applied side effects first')
rename = {k: f'{k}@v{plan.version + 1}' for k in scope}
# Replace nodes in scope, reconnect dependencies via rename, and retain original objects elsewhere.
candidate = build_candidate(plan, scope, rename, observation)
validate(candidate)  # Check the entire graph for cycles and dangling dependencies.
```

The explanatory pseudocode uses `build_candidate`. The runnable file constructs each node with `dataclasses.replace` directly inside `revise` and exposes no public function of that name. The excerpt illustrates the call sequence and is not standalone code. The implementation validates budget and observations, builds a candidate, then deducts the synthetic planning charge, increments the installation count, and marks the observation consumed. Rejection tests verify that neither graph nor ledger was partially modified.

Affected-closure traversal, topological validation, and edge-set differences can each take `O(|V|+|E|)` time, with space of the same order for mappings and logs. Sorting nodes and edges for deterministic log order adds `O(|V| log |V| + |E| log |E|)` to serialization. The full implementation therefore exceeds linear time. Model generation, formal solving, semantic equivalence proofs, and remote evidence queries would each incur additional costs. Both global and local strategies use deterministic replacement templates without running an optimal planner.

LLM+P translates natural language problems into the Planning Domain Definition Language (PDDL) for a classical planner. It assumes an expert supplies a correct domain description. Omitting preconditions from the problem file can still cause failure. [7] Graph validation here establishes structural consistency only. It cannot guarantee complete business semantics. ProgPrompt expresses situational constraints and recovery branches through actions, objects, and assertions. Generated assertions may miss failures, and feedback conditions differ between physical experiments and simulation. [8] Structural validation must therefore be followed by safeguards before execution and acceptance checks afterward.

Installing a version at runtime requires an additional condition omitted here. The checkpoint’s version must still be current, since another executor may have advanced the state. Production integration requires an expected-version comparison, atomic checkpoints, and dispatch fencing under the Ch23/F runtime contracts. Validation followed by assignment in a single-threaded in-memory example provides no atomic commit guarantee under concurrency.

## 10.4 Stalls, Drift, and Recovery

### Classifying Failures Before Selecting a Recovery Action

Retry when preconditions remain valid, reissuing the request is safe, and the failure is transient. Wait for a known external condition that has yet to arrive. Revise when tool, goal, or environmental assumptions change. Pause to block further dispatch when permissions, evidence, or state remain unclear. Termination ends automatic progress under current authorization and budget. Escalation transfers the state and its evidence to a human or another responsible party. These are distinct control choices, not grades of success.

Timeouts are especially easy to misclassify. The request may never have arrived, or the service may have applied the side effect and lost the response. Repeating the operation through another tool leaves the original uncertainty intact. Query business state first or rely on verified deduplication semantics. Escalate if the outcome remains unknown. Ch12 governs retries, compensation, and where authorization is enforced. A new plan grants no additional authority.

SayCan combines an action’s relevance to a goal with the feasibility of the skill in the current state. Linguistic suitability and present feasibility both matter. [6] Service tools likewise require capability and precondition checks. A robot’s value function supplies neither service credentials nor ticket approval evidence. Alternatives must specify which semantics they preserve, which additional evidence they require, and which unknown outcomes they cannot resolve.

### Case-10-02 A Human Changes the Goal

The task is to complete a policy ticket. Under initial goal version 0, the system has read the policy, checked conditions, and registered one application at step 5. An authorized instruction changes only the subsequent verification goal and explicitly retains registration. The example stipulates this recoverable condition. Other goal changes may preclude reuse. The experimental task is `ch10-local-01`, with 02 and 03 in the same category.

Before step 6, the authoritative goal version advances from 0 to 1. Diagnosis confirms that the facts and authorization for steps 1–5 remain intact. Only the goal associations of later steps have become invalid. A fixed plan attempting step 6 under the old version encounters rejection from the simulation. The safe repair binds observation `ch10-local-01:obs-1` at the checkpoint, preserves `n1—n5`, retires unexecuted `n6—n11`, and creates a suffix under the new goal version.

The local trace begins with 40 ticks. Five actions and their checkpoints consume 10, leaving 30. Reading the change costs 1, leaving 29. Installing six replacements costs 6, leaving 23. The remaining six actions and checkpoints cost 12, leaving 11. The environment then verifies the required outcomes for goal version 1 and exactly one registration effect, entering `ACCEPT`. Graph version 2 has parent version 1. See `results/traces.jsonl` for all events and `plan_revision_log.jsonl` for graph differences.

This is a deterministic mock result. If a different business goal makes the step 5 application inappropriate, the example cannot support direct reuse. Record the application as an established fact and handle withdrawal or a new application according to authorization. Marking the old application unexecuted cannot resolve the semantic conflict.

### Case-10-03 Tool Failure

In task `ch10-local-04`, the goal remains unchanged. The primary tool was initially available and the first five steps are complete. Before step 6, an explicit retirement observation requires a preauthorized fallback. The original tool can no longer provide valid results for later steps. There is no outstanding write of uncertain effect here. Diagnosis checks the registered application’s business key, then the scope of retirement and the fallback’s preconditions and postconditions.

Version 2 uses the `backup` capability for steps 6–11, keeping goal version 0 and resource `original`. The five completed nodes retain their IDs and business keys. The budget again follows 40→30→29→23→11. Acceptance succeeds after one revision with 0 duplicate side effects. Tasks 05 and 06 have separate IDs and registration keys. Repeating the fault structure serves only to exercise the mechanism.

This case measures no fallback selection accuracy. The input supplies the fallback directly. The code checks only whether revision follows the observation and protects history. A tool requiring new permissions or producing different output semantics cannot follow this success path. Stop before invocation until authorization and acceptance conditions are established.

### Case-10-04 Environmental Change

Task `ch10-local-07` simulates changed resources. The goal and tool remain unchanged, but after five steps the resource version switches from `original` to `substitute`. Subsequent resource checks must use the replacement. The tool is callable while the original resource precondition no longer holds. Diagnose the resource observation and business constraints instead of blaming model reasoning or blindly retrying the old resource.

The repair retains ticket registration, binds the unexecuted suffix to the substitute, recomputes dependencies, and records version differences. The budget again follows 40→30→29→23→11. Acceptance confirms that steps 6–11 used the current resource, with 0 duplicate side effects. Task 08 is a separate input of the same kind. Procurement Case-10-01 illustrates a similar change. A simulated ticket trace cannot establish that a warehouse switch after payment is authorized in an actual enterprise.

If no substitute meets the original constraints, return infeasibility or escalate. Silently relaxing acceptance requirements to keep execution moving would assume that a change of environment also changed the user’s goal and authorization.

### Terminating Stalls and Escalating to a Human

Task 09 uses a service that never progresses. Five steps consume 10 ticks. The change check sets the no-progress counter to 1. Two failed actions with follow-up checks raise it to 2 and 3. At tick 15 the system enters `STOP_NO_PROGRESS` with 25 ticks left, avoiding further idle work or installation of an identical plan. The independent no-progress limit can stop execution before the budget runs out.

Task 10 reports an unknown external outcome. After a 1-tick checkpoint, the system enters `ESCALATE` at tick 11 with 29 ticks left. The example simulates the signal and control choice alone. It sends no remote write and performs no automatic background verification. A handoff should include the task ID, current goal and plan versions, last confirmed execution facts, correlation for the unknown action, known evidence, and remaining budget. Escalation does not establish completed human intervention and earns no business success in the experiment.

Plan drift can appear as repeated reinterpretation of the goal, introduction of irrelevant steps, or continual version changes under one observation. Revision caps, goal version binding, and observation deduplication limit these behaviors but cannot replace semantic review. Only verified new business progress resets the consecutive no-progress counter. Changing versions leaves it intact. If observations fluctuate too much to find a stable feasible candidate, pause and escalate within budget.

The code includes rejection tests for reused observations, stale evidence, exhausted revision and no-progress limits, potentially effective actions without acceptance, cycles, and dangling dependencies. They exercise boundary branches in this implementation. Correct observation ordering, restart recovery, and permission distribution over real networks require renewed validation after runtime and executor integration.

### Selecting Recovery Actions from Evidence

Three questions guide diagnosis. Is the goal still valid? Is the failed action’s external outcome known? Can the original preconditions still hold? Establishing outcome certainty first avoids treating an effective write as unexecuted. Checking the goal avoids repairing an obsolete task, and checking preconditions determines whether retrying makes sense. One set of observations may answer all three questions, but records should preserve separate conclusions.

If the goal is unchanged, the operation is known to have had no effect, and preconditions hold, bounded retry may be appropriate. Respect executor limits on idempotency, authorization, and attempt count. A retry repeats the same business intent without changing the graph. Associate the new attempt ID with the same operation so that changing IDs cannot bypass deduplication. An unknown outcome calls for read-only verification before entering this confirmed-no-effect branch.

With an unchanged goal, a confirmed failure, and invalidated preconditions, repeating the original action usually repeats the failure. Include resource or capability substitution and dependency changes in the revision. Specify which observation invalidated which precondition, then check the replacement for additional permissions or side effects. Only after those checks can trying another tool become a dispatchable proposal.

If the goal changes, reassess the need for future actions, especially queued writes that have yet to start. Canceling future dispatch requires the runtime to block new actions under the old version. Reversing an effective operation requires an authorized business remedy. When an old write is still in flight, generating a new plan cannot erase that intent from the environment. Protect the outstanding action and verify its outcome before proceeding.

Conflicting sources must not trigger concurrent external recovery actions. Suppose one query says the application is absent while a receipt records registration. Collect bounded additional read-only evidence or hand the conflict to a human with timestamps and object associations. Do not resubmit while independently starting cancellation in the hope that one succeeds. Parallel information gathering and parallel opposing side effects require different controls.

This diagnostic process need not recover every failure. Permanent stalls leave automatic action without grounds for progress. Budget exhaustion ends the current resource authorization. Insufficient permissions limit execution scope. Each can justify stopping. Assess whether recoverable tasks finished, whether unrecoverable tasks stopped correctly, and whether duplicate or unauthorized effects occurred before stopping. The final success label alone cannot answer those questions.

### Preserving a Resumable State After Stopping

A reliable terminal record tells the next operator what was last confirmed. “Task failed” alone is insufficient. At minimum, reconstruct the current goal, active plan, last completed prefix, unknown actions and their associations, evidence triggering the stop, and spent and remaining budget. For an expired wait, retain the object and last actual progress. For insufficient permissions, record the missing business scope without logging credentials or sensitive data.

A handoff should identify actions that cannot be repeated immediately. Confirmed application registration, an unknown approval submission outcome, and an unfinished read-only summary require different treatment. The next operator may repeat the read-only summary, should reuse the confirmed registration, and must query the unknown submission first. Node states in the revision log and business facts in the execution ledger together determine a safe entry point. A freshly generated task list alone cannot supply one.

Recovery requires a new starting boundary. Once a human authorizes continuation, reference the stop record, check for late results, goal changes, and continued applicability of permissions, then allocate a new budget. A process restart alone must not restore initial counters and costs after a no-progress stop. Record any additional budget or threshold change as an explicit control event. Otherwise, restarts could extend execution indefinitely.

Resumability does not require restarting at the last node. If verification reveals stale evidence, a changed external object, or a fundamentally different goal, reconstruct the remaining problem. Preserve historical facts even when their relevance changes. If an old application no longer meets the new requirements, the system can plan an authorized amendment without pretending the application never existed and creating another one.

In retrospective analysis, record the reason for stopping, new evidence obtained later, and authority to resume separately. This distinguishes an overly aggressive policy, insufficient observations, tool failure, and an infeasible goal. It also prevents attributing completion after human takeover to automatic recovery. Comparisons should specify how metrics include human waiting time, human actions, and automated steps. The deterministic experiment simulates no human intervention, so escalations never count as business successes.

## 10.5 Fault Injection in Long-Horizon Tasks

### Exp-10-01 Strategies and Inputs

The experiment tests whether the revision controller can manage the remaining plan after a change, avoid duplicate side effects, enforce stopping conditions, and track recovery costs. The deterministic in-memory environment calls no model, network, or live business service. The ten original eleven-node chains have IDs `ch10-local-01—10`. Their data are independent of other experiments in the book.

Each chain receives a goal, reads policy, checks conditions, prepares an application, registers it, checks resources, organizes evidence, submits for approval, reads status, verifies the goal, and archives the result. The first five steps form a confirmed prefix with one registration effect at step 5. Changes occur before step 6. Cases 01–03 change the goal, 04–06 retire a tool, 07–08 change resources, 09 stalls permanently, and 10 has an unknown external outcome. Inputs with the same fault differ only in task ID and business key. They introduce no randomized difficulty. The chains exercise mechanisms without representing ten classes of production work.

The three main strategies share inputs, action costs, checkpoint rules, acceptance checks, and side-effect protection. The fixed plan installs no new version. It keeps trying original nodes after a change until the no-progress limit. Global replanning rebuilds all unfinished work while preserving completed history. Local revision replaces only the conservative closure of invalidated roots and unexecuted successors. The permanent stall has no designed repair path, and changing graphs cannot settle an unknown outcome. Both revision strategies should reach the corresponding terminal states.

A separate `unsafe_full` counterexample deliberately clears the completed set, regenerates all eleven nodes from scratch, and disables deduplication in the simulated executor. This in-memory ablation illustrates the consequences of losing the ledger. It is excluded from recommendations and comparisons of the three regular strategies.

### Acceptance Checks and Metrics

The planner maintains completed nodes. The environment’s acceptance checker reads its own results and side-effect ledger directly. Acceptance requires all eleven outcomes, steps 6–11 bound to the current goal, capability, and resource, and exactly one effect for the registration key. Marking a node complete in the planner cannot change the checker’s ground truth. Independence here means that the software components use different data sources. It provides neither independent personnel review nor an external audit of real business outcomes.

The primary denominator is all ten runs per strategy. Success requires entering `ACCEPT` within budget and passing environmental acceptance. A separate conditional denominator covers the eight cases designed for recovery, keeping both cases beyond automatic recovery in the overall total. Correct termination and escalation are still distinct from business success.

Duplicate side effects count additional effects after the first for the same business key. Record duplicate requests blocked by the executor separately from repeated effects. Revision counts include only successful installations, excluding observation reads. Recovery cost measures logical ticks from the last confirmed checkpoint before injection to the terminal state, including actual costs of failures and escalations. It differs from time to successful recovery. Read the remaining budget directly from the terminal ledger instead of inferring it from success rates.

Each cell runs once, giving 30 main comparisons and 10 counterexamples for 40 runs. With no stochastic model or environment, repetitions test reproducibility alone. They provide no additional statistical samples or basis for model confidence intervals. The environment used Windows 10, Python 3.11.11, and PyYAML 6.0.2. The runner records the platform and SHA-256 hashes of source and inputs. Process wall_seconds helps diagnose environmental overhead and is excluded from planning speed comparisons.

### Recorded Outputs and Recovery Ledger

**Tab-10-02 Recovery ledger (deterministic mock, local run on 2026-11-02)**

<style>
@media screen {
  .ch10-recovery-table table:not(.highlight) { font-size: .68rem; }
  .ch10-recovery-table th, .ch10-recovery-table td { min-width: 0 !important; padding: .6em .7em !important; }
}
</style>

<div class="ch10-recovery-table" markdown="1">

| Strategy | Completed / all tasks | Completed / designated recoverable tasks | Total duplicate effects | Total revisions installed | Mean ticks from injection to termination | Mean ticks remaining |
|---|---:|---:|---:|---:|---:|---:|
| Fixed plan (fixed) | 0/10 | 0/8 | 0 | 0 | 4.6 | 25.4 |
| History-preserving global replanning (global) | 8/10 | 8/8 | 0 | 8 | 15.8 | 14.2 |
| Conservative local revision (local) | 8/10 | 8/8 | 0 | 8 | 15.8 | 14.2 |
| History-loss counterexample (unsafe_full) | 0/10 | 0/8 | 8 | 8 | 24.6 | 5.4 |

</div>

Raw results appear in `examples/ch10/results/runs.jsonl` and `summary.json`, complete traces in `traces.jsonl`, and table data in `Tab-10-02.tsv`. Safe global and local revision each yield 8 completions, 1 stall termination, and 1 escalation for an unknown outcome. The fixed group has 9 stall terminations and 1 escalation. The unsafe counterexample has 8 budget terminations, 1 stall termination, and 1 escalation. All failures remain in the denominator of ten.

The input structure explains the identical global and local results. On a serial chain the conservative affected closure at step 6 is the entire remaining suffix, steps 6–11. No unrelated future nodes remain for local revision to preserve. Discounting its cost to improve the table would be unjustified. The branching test establishes that local revision can retain an unaffected future branch, a behavioral assertion that cannot quantify average savings in the long-horizon experiment.

The fixed group reaches terminal states earlier and retains more budget on average because it stops early after failures. It does not complete tasks more cheaply. On each of the eight recoverable chains, safe revision costs 19 post-injection ticks and leaves 11. The stall costs only 5 ticks after injection and the unknown outcome costs 1, giving 15.8 across all cases. Without terminal states and denominators, averages can make fast failure look like efficient recovery.

In eight unsafe runs the registration took effect one extra time before restarting from scratch exhausted the budget. The duplicate remains part of the side-effect count even when the task ultimately fails. This supports the claim that losing the ledger and replaying without deduplication can produce duplicate effects. It establishes neither inevitable duplication under global planning nor semantic guarantees for any real remote system.

### Reproduction and Failure Diagnosis

Run the following from the repository root.

```powershell
uv sync --extra test
uv run python examples/ch10/run_experiment.py --out examples/ch10/results
uv run pytest tests/ch10 -q -o cache_dir=editorial/author-c/Ch10/pytest-cache
```

The experiment should exit with code 0 and print four summaries. The 40 records comprise 30 main runs and 10 unsafe counterexamples. The file `plan_revision_log.jsonl` records 16 installations by the two regular revision strategies. Unsafe restarts appear only in the trace as `unsafe_restart` and never masquerade as safe revisions. Tests cover closure and dependency recomputation, rejection without partial state changes, budget and count limits, bounded waiting, evidence freshness, and environmental acceptance.

If results change, verify input and source hashes first, then check the strategy, injection point, synthetic costs, and versions. Any change to reported numbers must explain changes in the inputs or algorithm. If the expected stall termination is absent, check whether each checkpoint incorrectly counts the same message as progress. For duplicated effects, inspect the business key, completion history, and executor protections before rerunning the task.

To verify determinism, write a second run to a separate directory and compare `runs.jsonl`, `traces.jsonl`, `summary.json`, and the revision log file by file. Exclude process duration in the environment record from byte-for-byte comparisons.

## 10.6 Summary and Revision Logs

### What Each Revision Must Record

An auditable revision records at least the task and goal association, previous and new plan versions, triggering observation, retained completed nodes, retired unexecuted nodes, new nodes, edge differences, planning cost, and remaining budget. A full trace should also record node execution, business side effects, and reasons for stopping. This chapter retains state changes and concise rationales without requiring hidden reasoning or unnecessary sensitive source text.

Consider a condensed reading of a local revision for task 01. The raw JSONL is authoritative. Plan version 1 advances to 2 after an observation changes the goal to version 1. The revision retains `n1—n5`, retires `n6—n11`, adds corresponding `@v2` nodes, and replaces edges to the old suffix with new suffix edges. Planning costs 6 ticks and leaves 23 after installation. The logged 23 at revision and the terminal 11 after completion are balances at different times and must remain separate metrics.

Local JSONL provides no atomic persistent checkpoint. A crash may leave the log, executor facts, and current version persisted at different stages. The example establishes no safe restart guarantee. Integration with Ch23 must coordinate event deduplication, commit order, the active version, and the recovery cursor. Preserve upstream goal associations and node provenance from Ch09. Reference valid evidence from Ch13 without creating a separate source of acceptance truth.

New observations justify revision, current facts supply its starting point, remaining goals define its scope, and budgets and permissions set its limits. Continuation, waiting, local revision, global replanning, termination, and escalation each have distinct conditions. A clear explanation of why the system stopped and what failed matters as much as a plan capable of finishing.

### Key Terms

| Concept | English term | Usage and distinctions |
|---|---|---|
| Decision point | checkpoint | Reconciles goal, plan, observations, execution facts, and budget. Persistence is a separate capability |
| Evidence of advancement | progress evidence | Observations supporting business progress. A growing log alone is insufficient |
| Evidence of completion | completion evidence | Supports the current acceptance predicate independently of model self-assessment |
| External dependency | waiting | A bounded wait for a specified object and source, without indefinite polling |
| Lack of advancement | no progress | Consecutive checks yield no fresh, verified business progress |
| Local revision | local plan repair | Preserves history and unrelated future structure while modifying affected unexecuted work |
| Replanning all remaining work | global replanning | Rebuilds every unfinished part from current facts while protecting history |
| Continuity across revisions | plan stability | Extent to which structure or actions survive revision. It proves no execution safety guarantee |
| Superseded instance | retired node | An old instance removed from future execution but still traceable |
| Side-effect identity | business effect key | Stable identifier for one business operation. Changing node IDs does not change the operation |

### Review Questions

1. An approval node has remained open for two hours, but the service reports a new approval stage. Is this a long operation or a stall? What additional evidence is needed?
2. How does local revision scope differ between a serial chain and a DAG with independent branches? Why do the global and local groups have identical results here?
3. After a payment request times out, a replanner proposes paying again through another provider. What state information is missing, and what should the checkpoint safely do?
4. The fixed group terminates after an average of 4.6 ticks following injection, versus 15.8 for local revision. Does this establish more efficient recovery for the fixed group? Explain the roles of denominators and terminal states.
5. What inputs or protections are needed to integrate this implementation with Ch09, Ch12, Ch13, and Ch23? Why can model reflection alone never replace these interfaces?

### Practical Exercise: A Second Change in a Branching Task

Start with the ten task chains, strategy configuration, and source code. In a separate directory for this chapter, copy and modify one input to branch after step 5. One branch checks resources and seeks approval. The other compiles a read-only policy summary. Rejoin for final verification. Add a second fresh observation invalidating an unexecuted node in the resource branch. Use no live payment or remote write service.

Deliver the extended input, the association between the second observation and the new version, retained, retired, and added nodes, edge differences, reproducible commands, normal and rejected cases, and results using consistent denominators. Demonstrate that local revision preserves the independent read-only branch, avoids replaying the registered effect, leaves the no-progress counter intact on the second revision, and stops at the budget limit. Recompute dependencies for any downstream node relying on the affected branch. Never delete an edge merely to shrink revision scope.

The 100-point rubric awards 20 for input and goal semantics, 25 for affected closure and dependency recomputation, 25 for history and side-effect protection, 15 for budget and termination, and 15 for raw logs, commands, and limitations. Other points cannot offset missing side-effect protection, fabricated outputs, or bypassed core acceptance checks. An optional extension adds out-of-order observations and competition between two candidate versions. Specify runtime contract needs first, then implement a separate adapter. The extension carries no status as an approved shared interface.

### Reference Answers and Assessment Criteria

1. A new approval stage can count as progress when the service state is trusted, current, and correctly associated. Duration alone cannot establish a stall. Check actual advancement, duplicate events, the deadline, and the object of approval. A heartbeat alone need not indicate business progress. Weight the conceptual distinction and evidence conditions equally.
2. Conservative local closure includes every unexecuted successor of the invalidated root. It spans all remaining nodes in a pure chain but can preserve unrelated nodes in independent branches. The key limitation is that these samples establish no average time or cost savings for local revision.
3. Missing information includes the first request’s effect, the business key, the state verification method, and authority to use the alternative service. Pause new payments and verify. Escalate if the outcome remains unknown, without automatic replay. Classifying a timeout directly as payment failure is a fundamental error.
4. No. The fixed group completes 0/10 and mostly stops early through safe failure. The local group completes 8/10. Its mean terminal cost of 15.8 includes a stall and an escalation, while each recoverable success costs 19 ticks. Average consumption alone cannot rank strategies with different outcomes.
5. Ch09 supplies goal associations and plan structure. Ch12 handles authorization, idempotency, and unknown side effects. Ch13 supplies business acceptance evidence. Ch23 coordinates versions, events, and checkpoints. A model may propose changes but cannot create external facts, grant permissions, or guarantee atomic storage. Credit depends on distinguishing each responsibility and its limits.

A reference implementation preserves branch I and the completed prefix, replacing the invalidated root and its successors, including affected joins. A normal trace should demonstrate that the second observation is consumed once. Cases with insufficient budget, reused observations, or unknown side effects should demonstrate rejection without partial installation. Alternative valid node names and graph constructions are acceptable if the source data, dependencies, metrics, and invariants can be checked. Exact line-by-line agreement with the example code is unnecessary.

### Limitations

All ten experimental chains reuse an eleven-node skeleton with a disturbance at one fixed point. The study measures no real models, tool selection, network latency, sustained repeated disturbances, or production scale. The author supplied fallback capabilities and recoverability conditions, so the results cannot estimate real-world success probabilities. Conservative closure can replace excessive amounts of future work and does not solve for an optimal plan under arbitrary business semantics.

Side-effect protection relies on an in-memory ledger. Unknown outcomes trigger escalation alone, without simulating full remote verification. The example omits concurrent commits, atomic persistence, crash recovery, real authorization, and compensation execution. Integration with live systems requires executor and runtime adapters for these functions.

## References

1. Fox, M., Gerevini, A., Long, D., & Serina, I. (2006). **Plan Stability: Replanning versus Plan Repair**. ICAPS, 193–202.

2. Rawlings, J. B., Mayne, D. Q., & Diehl, M. M. (2017). **Model Predictive Control: Theory, Computation, and Design**, 2nd ed., first printing; electronic download 2018. Nob Hill Publishing. ISBN 978-0-9759377-3-0.

3. Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). **ReAct: Synergizing Reasoning and Acting in Language Models**. ICLR 2023. arXiv:2210.03629v3 (first draft 2022). DOI: 10.48550/arXiv.2210.03629.

4. Shinn, N., Cassano, F., Berman, E., Gopinath, A., Narasimhan, K., & Yao, S. (2023). **Reflexion: Language Agents with Verbal Reinforcement Learning**. arXiv:2303.11366v4. DOI: 10.48550/arXiv.2303.11366.

5. Huang, W., Xia, F., Xiao, T., et al. (2022). **Inner Monologue: Embodied Reasoning through Planning with Language Models**. arXiv:2207.05608v1. DOI: 10.48550/arXiv.2207.05608.

6. Ahn, M., Brohan, A., Brown, N., et al. (2022). **Do As I Can, Not As I Say: Grounding Language in Robotic Affordances**. arXiv:2204.01691v2. DOI: 10.48550/arXiv.2204.01691.

7. Liu, B., Jiang, Y., Zhang, X., Liu, Q., Zhang, S., Biswas, J., & Stone, P. (2023). **LLM+P: Empowering Large Language Models with Optimal Planning Proficiency**. arXiv:2304.11477v3. DOI: 10.48550/arXiv.2304.11477.

8. Singh, I., Blukis, V., Mousavian, A., Goyal, A., Xu, D., Tremblay, J., Fox, D., Thomason, J., & Garg, A. (2022). **ProgPrompt: Generating Situated Robot Task Plans using Large Language Models**. arXiv:2209.11302v1. DOI: 10.48550/arXiv.2209.11302.

9. Wang, L., Xu, W., Lan, Y., Hu, Z., Lan, Y., Lee, R. K.-W., & Lim, E.-P. (2023). **Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models**. arXiv:2305.04091v3. DOI: 10.48550/arXiv.2305.04091.
