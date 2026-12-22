---
title: "Chapter 9: Task Decomposition and Planning"
chapter: 9
part: 3
owner: "C"
status: g1-draft
version: "ch09-zh-0.2"
date: "2026-11-02"
---

# Chapter 9: Task Decomposition and Planning

**Task Decomposition and Planning**

Author C is the internal designation for the lead writer. The manuscript supplies no publication name or affiliation, and the code does not establish authorship. D has conducted no independent review. Version ch09-zh-0.2, 2026-11-02. Target length is 29 equivalent publication pages. The manuscript includes no author declarations on conflicts of interest, funding, or contributions.

**Abstract**: The difficulty of task planning is turning a natural-language objective into a checkable object with dependencies, constraints, budgets, and acceptance criteria. Starting from a teaching incident involving omitted approval, this chapter defines goals, subtasks, preconditions, postconditions, resources, and acceptance evidence. It compares linear plans, directed acyclic graphs (DAGs), and hierarchical decomposition, and presents a plan proposal separated from trusted tool capabilities together with a static validator. Three deterministic experimental groups covering 20 synthetic goals distinguish an invalid candidate, infeasibility within the goal model, unknown verification, and execution failure. Even a structurally valid plan can fail when tools change or evidence is missing. Readers will learn to deliver plans that later revision and execution systems can inspect, while understanding the boundary between local simulation and measurements on real models.

**Keywords**: task decomposition; planning; directed acyclic graph; hierarchical task network (HTN); precondition; plan validation; acceptance evidence.

Prerequisites: [Ch03 Architecture and Goal Semantics](../part1/ch03_agent_architecture.md), [Ch08 Model Reasoning](../part2/ch08_foundation_model_reasoning.md), plus sets, graphs, and basic Python. Code and data are under `examples/ch09/`, and behavioral tests are under `tests/ch09/`. The chapter code requires only the Python 3.11+ standard library. Running the repository tests also requires the pinned `pytest`. Original code and synthetic data use the repository MIT license and contain no third-party business data. SHA-256 hashes for the data and source are recorded in `examples/ch09/results/exp09-01/summary.json`.

The two figures in this chapter are SVG files. Editable CSV sources for the two specified tables are under `docs/images/ch09/`. Every Plan field is a **teaching proposal for this chapter and has not been frozen as a public interface**. The scope is offline planning. Plan revision after execution belongs to Ch10, actual external operations to Ch12, and scheduling to Ch22.

## 9.1 A Planning Incident Caused by a Missing Dependency

### 9.1.1 A Plan That Looks Complete but Crosses a Boundary at Execution Time

**Case-09-01, an original teaching construction.** A user asks an assistant to consult an enterprise policy, confirm whether they satisfy the application conditions, organize the materials, and submit a ticket after the responsible person approves it. The model returns four steps: “query the policy; organize the materials; submit the application; check the status.” Each step sounds reasonable, and the last one is a check. An engineer passes the four lines in order to the tool-calling layer. The submission endpoint returns success, so the assistant reports, “The application is complete.”

The problem is not that the submission tool is disconnected. The plan has no traceable work units for “verify eligibility” and “obtain approval”, and it does not make them preconditions of submission. If the executor checks only parameter types, it can accept the submission before eligibility is verified or approval is obtained. Endpoint success describes request processing. It does not show that the business operation met its requirements, and it does not prove that the ticket reached the state specified by the user.

This incident exposes three gaps. First, the constraints in the goal never entered the task graph. “After the responsible person approves it” is an execution gate and cannot be compressed into explanatory prose. Second, the plan does not say what observation would prove that eligibility and approval hold. Third, the system conflates a successful operation request with goal acceptance. Adding “ensure compliance” does not provide the data and evidence needed for boundary checks.

Diagnosis should trace each goal condition backward instead of first asking the model to explain why it considers the plan correct. Map “verify eligibility” to a trusted eligibility-check result, map “approval” to evidence with an actor, object, validity period, and authorization scope, and then inspect every predecessor of the submission node. If no step produces those conditions, the gap is established. There is no need to perform a real write and wait for an error.

> **Fig-09-01 Task DAG with an approval dependency.** Policy lookup → eligibility verification. Eligibility verification and material preparation converge on approval. Approval → submission → status verification. Edges represent predecessor completion and evidence dependencies. At submission time, the trusted execution boundary must still verify approval, authority, and budget. Source: original teaching construction in this chapter.

![Fig-09-01 Task graph with approval dependency](../../images/ch09/figures/Fig-09-01.svg)

### 9.1.2 What the Fix Must Change

The repaired candidate should contain at least six nodes: policy lookup, eligibility verification, material preparation, approval, submission, and status verification. Policy lookup and material preparation can proceed independently. Approval waits for both eligibility and materials. Submission waits for approval. Status verification reads the business state after submission. The diagram shows what should happen, not that any node has completed.

The accompanying mock deliberately retains runtime preconditions and the approval guard in every group. A candidate that omits approval is rejected by the static validator. If static gating is bypassed and the candidate is sent directly to the mock, it is still blocked before submission. This tests whether the two control layers can identify the gap. It does not reproduce a real privilege incident and does not submit an application to a real enterprise system. The opening claim that an executor checking only parameters would cross the boundary is a teaching assumption. The later data are not production measurements under that assumption.

Residual risks must also remain visible. Approval being valid during planning does not mean it will remain valid during execution. Policy versions can change, approvals can be revoked, and user identity can change, making a plan stale. The original Stanford Research Institute Problem Solver (STRIPS) paper already distinguishes planning-stage operators from actual action routines [R1]. Following that distinction, this chapter uses an engineering split: the plan constrains the candidate structure, the trusted execution boundary decides whether the current operation may occur, and independent business evidence decides whether the task is complete.

## 9.2 Modeling Goals and Constraints

### 9.2.1 From Intent to Measurable Goals

A goal is the state and constraints that a user or business wants to achieve. A task is a work unit organized and tracked to achieve a goal. A subtask is a work unit further decomposed from a parent task. These are not arbitrary sentences in model output. “Understand the policy” may be only a direction. “Obtain the policy source at version v and record its applicability conditions” is specific enough to be a traceable subtask.

Goals and tasks are not in a one-to-one relationship. One goal may have several task decompositions, and one task may support several acceptance conditions. A request to “confirm whether the application was accepted” can be verified by reading the ticketing system state. “I submitted it” is only a description of an action. If the goal requires only a draft, the system should not add a submission action to appear complete. Planning must prevent both omission and overreach.

This chapter uses a finite propositional model to make these distinctions. Let the initial state be a set of facts S₀, the goal conditions be G, and the actions be A. An action a has preconditions Pre(a), add effects Add(a), and delete effects Del(a). The model allows the action only when Pre(a) belongs to the current facts. The successor state is:

```text
S' = (S - Del(a)) ∪ Add(a), provided that Pre(a) ⊆ S
```

Here S is a checkable model state. The symbols do not directly denote the real external world. For a sequential plan, simulate every action and then check whether G belongs to the final state. The original STRIPS model includes a world model, operators, and a goal description [R1]. We use a smaller propositional set so readers can inspect the code end to end, and do not implement the first-order theorem-proving process from the original work.

The business meaning of a goal and the shared state semantics are still defined by A. The experiments in this chapter reference a goal with `goal_ref` and carry sandbox predicates in `goal_conditions`. Local positive propositions and a closed-world assumption are not promoted to a book-wide fact standard. In production, “no approval was found” should usually remain unknown or unsatisfied. It must not be inferred that approval never occurred.

### 9.2.2 Preconditions, Postconditions, and Evidence

A precondition is a condition that must hold before an action is allowed or can execute. A postcondition is a condition that the action model promises should hold after successful execution. Both are testable assertions. “Input is correct” or “the result is good” is insufficient. Preconditions for submission might include verified eligibility, a fixed material version, and approval covering the current object. A postcondition might be the creation of a queryable ticket identifier.

Acceptance evidence is a record that an independent observer uses to determine whether an acceptance condition holds. It should link the goal, task, object, and condition, and state the source, time, and version. Writing `postconditions: [submitted]` in a plan expresses an expectation. It is not evidence that submission succeeded. The conclusion requires reading external state, validating a receipt, or observing the result through an independent test. Ch13 and D maintain the shared definition of the evidence structure. This chapter stores only a minimal mock record.

“Independent” also needs a concrete meaning. The mock observer in this chapter does not trust a completion flag inserted into the candidate. It generates evidence from the state actually updated by the trusted action model, separate from the plan-generation path. The generator, simulator, and tests still came from the same writing session, so this is only logical path separation. It cannot replace D’s independent human review and reproduction in a clean environment.

Acceptance granularity should match task granularity. Policy lookup can accept a source identifier and version. Eligibility verification can accept the computed condition result. Submission can accept that a ticket exists. Final status verification can accept that the ticket reached the specified state. If one node simultaneously “looks up, decides, approves, writes, and confirms”, failure makes it almost impossible to know which conditions hold, and repeated writes become hard to avoid. Splitting every word into a task adds meaningless dependency and tracking costs. A boundary that can be observed, fail, and be accepted independently is usually a better starting point.

### 9.2.3 Hard Constraints, Preferences, and Resources

A constraint defines a boundary that a plan must satisfy. Approval, authority, prohibitions on writes, and a total budget cap are hard constraints. Preferring a tool, reducing wait time, and concise output are usually preferences. Preferences cannot override hard constraints. If a low-cost tool lacks authority, the planner should find another lawful path or state that the goal cannot be completed under the given conditions.

A resource is a capability or allowance consumed, occupied, or awaited during execution, such as call count, model tokens, monetary cost, processing time, concurrency slots, or human approval capacity. Resource fields must include units and scope. This chapter uses only integer `credit` values and serial estimates in `duration_ms`. `credit` is a teaching unit, not currency, and `duration_ms` is not measured network latency.

For a serial budget, add the trusted tool costs and compare the sum with the cap. If task costs are cᵢ and total cost C is their sum, then C≤B must hold. Real tool costs can vary with parameters, retries, and output length, so uncertainty ranges and remaining allowance must be retained during execution. A candidate cannot bypass the budget by setting a write cost to zero. The validator must use the cost definitions in the trusted capability snapshot.

Time and money cannot be treated as the same resource. Total resource use across parallel branches usually still adds up. If resource conflicts are ignored, the critical-path length provides a lower bound on completion time. Waiting for human approval is not latency a model can remove. If a plan requires two people to use a single device at the same time, an acyclic DAG does not remove the capacity conflict. This chapter’s serial mock does not model that scheduling problem. Capacity allocation belongs to Ch22.

SayCan connects skill selection from language instructions with a robot’s ability to execute a skill in a particular state [R7]. The transferable principle for enterprise tool planning is that a semantically reasonable next step must also connect to a currently available capability. This chapter expresses that connection through a trusted tool catalog and snapshot. It does not port the robot value function or the paper’s success rates.

### 9.2.4 A Subtask Schema Proposal

A structured plan puts dependencies, preconditions, and acceptance criteria into checkable fields, but structure alone does not make a plan correct. JSON Schema keywords such as `type`, `required`, `minimum`, and `uniqueItems` express types, required fields, lower bounds, and array uniqueness [R9]. Rules such as unique node IDs, acyclic dependencies, and approval before submission still require semantic checks. Treating successful JSON parsing as completed planning replaces omissions in natural language with omissions hidden behind complete fields.

**Tab-09-01 Subtask Schema (chapter proposal).** Editable source: [CSV](../../images/ch09/Tab-09-01.csv). The authoritative experiment schema is `examples/ch09/proposals/plan_schema.json`. The table explains the fields only and is not a second public definition.

|Field | Type/example | Chapter semantics and checks | Limitations |
|---|---|---|---|
|`id`|String, `submit` | Unique within this plan and non-empty | No cross-chapter ID convention is assumed |
|`depends_on`|String array, `["approve"]` | Predecessors must exist, the graph must be acyclic, and necessary causal edges must not be omitted | Not a thread or queue definition |
|`tool` / `tool_version`|`submit` / `mock-1` | Stable capability reference and exact version | Ch11 covers version compatibility |
|`preconditions`|`eligible, drafted, approved` | Must match the trusted action model and be checked in every permitted serialization | This chapter uses positive propositions only |
|`postconditions`|`["submitted"]` | Expected add effect, not completion evidence | Actual effects must be confirmed by observation |
|`delete_effects`|String array | Facts removed by the action, used to check causal threats | Continuous effects are unsupported |
|`resources`|`credit=2, duration_ms=10` | Must match the catalog, and totals must not exceed plan and environment budgets | Concurrent capacity and real billing are not simulated |
|`acceptance`|Non-empty predicate array | Conditions declared by the candidate must be producible by the action, with separate evidence collected at execution | Complete evidence cards are covered in Ch13 |

The plan envelope also contains a goal reference, plan version, previous-version reference, tool and state snapshot IDs, goal predicates, mutex constraints, budget, and task array. Goal predicates and constraints must match trusted inputs. These fields let consumers reject stale or altered candidates. Their presence does not mean that A, F, or Ch10 has accepted the names used in this chapter.

For `submit`, the trusted catalog says that it consumes 2 credits, requires `eligible`, `drafted`, and `approved`, and adds `submitted`. If a candidate removes `approved`, static checking reports a mismatch with the action model. If it keeps the precondition but removes the approval predecessor, the validator reports a missing approval dependency or an unsupported causal condition. The executor must also recheck approval at execution time. A model-filled field cannot authorize the action.

### 9.2.5 Turning a Request into a Verifiable Goal Record

Return to the request “look up the policy, submit the application after eligibility and approval, and confirm its accepted status.” The first pass should identify the object, desired result, required process, and missing information before generating a tool list. The object is a specific application. The result is an observable accepted status. The process constraint is that eligibility and approval precede submission. If the application object is unknown, the planner may continue looking up general policy but must not place a guessed object in a write branch.

The second pass records these elements in checkable form. A goal reference identifies this request rather than a generic “process an application” template. Acceptance criteria state which state of which object must be observed. The budget records the allowance for this task, and prohibitions identify actions that must not occur. “Organize only, do not submit,” for example, requires the graph to contain no unauthorized submission path. Strict tool semantics cannot repair a goal that was misinterpreted during extraction from natural language.

In this chapter’s sandbox, the request is reduced to the initial fact `request`, the final goal `verified`, and the mutually exclusive facts `verified/denied`. `request` only indicates that a request exists for the exercise and contains no real user identity. `verified` is also a simulated observation. A real system must carry the object identifier and computed conditions into its evidence. If approval for application A is incorrectly used for application B, both Boolean values may be true while the business evidence remains invalid.

The third pass checks whether every condition has a producer. `verified` is produced by `verify`, which requires `submitted`. `submit` requires `eligible`, `drafted`, and `approved`. `approved` is produced by `approve`, which in turn requires eligibility and materials. Tracing this chain back to the initial state reveals policy lookup and material preparation as the two starting points. “There should be approval” becomes a concrete question about who produces it, who consumes it, and which dependency is required.

The plan must also distinguish informational conditions from business conditions. Obtaining a policy does not mean that the applicant satisfies it. Finding that a responsible person may approve does not mean that the person has approved. The former supplies input for a decision, while the latter is the decision or authorization result. If a plan compresses evidence sources and conclusions into one node, the executor sees only an ambiguous “policy check complete” and cannot tell which precondition it supports.

Finally, check whether the acceptance condition is too strong or too weak. If the requirement is that a ticket has been accepted, verifying only that the ticket exists is too weak. If the user only asks for a ticket number, waiting for final business processing may be too strong. The goal record must use the user’s criterion. A condition that cannot be observed in the current tool domain should be reported as missing observation capability rather than replaced by a confident model statement.

### 9.2.6 The Budget Must Cover the Full Chain, Not Only the Write

The six actions in the complete plan cost 1, 1, 1, 1, 2, and 1 credits, for a total of 7. Submission itself costs only 2, but eligibility, materials, approval, and final status verification must also be budgeted. Reserving only 2 for the write may create a record without enough allowance to confirm the result. The system cannot claim completion or make the budget look better by deleting `verify`.

Resource estimates must state which process they constrain. This chapter adds the teaching estimates in `duration_ms`, so the complete chain has a 60 ms serial estimate. That is not the graph’s shortest parallel completion time. By dependencies alone, policy, eligibility, approval, submission, and verification form a five-action longest chain with a 50 ms lower bound. The bound ignores resource contention, approval waits, and network variation, so it is not a completion-time promise.

Distinguish the plan budget from the trusted environment budget. A candidate that requests 100 credits cannot turn an environment allowance of 6 into 100. If the candidate self-limits to 6, it must obey that limit even when the environment offers 10, unless a clear new version is submitted. The code uses the smaller of the two caps. This prevents both a candidate from expanding its allowance and a consumer from ignoring the plan’s own cost constraint.

In a real system, estimates usually reserve allowance for verification and failure handling. If tool costs are uncertain, provide a range and state which inputs determine the upper bound. Without a reliable bound, an average cannot be treated as a hard guarantee. This chapter uses fixed integers in a deterministic catalog so that budget rejections can be checked by hand. The 7-credit figure does not measure real call prices or include retry reserves, human capacity, or cancellation costs.

## 9.3 Decomposition Algorithms and Plan Validation

### 9.3.1 Linear Decomposition: Clear Order, Hidden Constraints

A linear plan places tasks in a total order. It takes a goal, initial information, and available actions and returns a sequence of steps. This representation is easy to explain and accept step by step when tools are few, dependencies are mostly serial, and external state is stable. For Case-09-01, the complete chain is lookup, eligibility, materials, approval, submission, and verification.

The cost of an ordered list is unnecessary waiting. Material preparation may not need to wait for policy lookup. Forced serialization removes the opportunity to prepare early. A subtler problem is that list order hides why a dependency exists. Is approval before submission because it is required, or simply because the author wrote it first? If an optimizer later reorders steps, a plan without explicit causal edges may fail.

Generating a list of length n only records n items. Searching for an action sequence that reaches a goal may explore many branches, so a linear output must not be confused with linear planning complexity. Checking a given serial plan is more direct. Start at S₀, test each precondition, apply each effect, and check the goal at the end. The check is valid relative to the supplied model and can still miss conditions omitted from that model.

### 9.3.2 DAGs and Partial Orders: Fixing Only Necessary Ordering

A task DAG represents tasks as nodes and dependencies as directed edges. Acyclicity guarantees a topological order. DAGs express independent branches and join points well. Here, policy lookup → eligibility and material preparation are two branches, with approval as the join. The planner must output dependencies so the scheduler can choose ready tasks.

An acyclic graph only answers whether an order exists. It does not show that every permitted order succeeds. Suppose approval requires eligibility and materials, but the graph keeps only material preparation → approval. One run may verify eligibility first and pass. Another scheduler may finish materials and start approval while eligibility is absent. Checking one fortunate topological order does not prove that the graph constrains execution sufficiently.

Partial-order planning also tracks causal links. If action u produces condition p and action v uses p, the plan must protect p from being deleted between u and v. UCPOP treats unsupported preconditions and threats to causal links as problems to resolve [R2]. A small counterexample here has approval produce `approved`, a revocation action delete it, and submission require it. If revocation and submission both depend only on approval, the failing order approval → revocation → submission is allowed. Placing revocation after submission removes the threat.

A task DAG is a representation. Partial-order planning is a family of methods for establishing and protecting ordering constraints. They are not the same algorithm merely because both use arrows. The accompanying validator does not implement UCPOP’s full ADL search. It enumerates serial topological orders in a small discrete model and requires every permitted serialization to be legal, which is more conservative than finding one executable order.

### 9.3.3 Hierarchical Decomposition: Encoding Domain Methods in Planning

Hierarchical decomposition starts from a compound task. “Process an application” can be decomposed into eligibility preparation, material preparation, approval and submission, and status verification, then into executable actions. HTNs usually use methods to describe how a compound task can be completed by a subtask network. Method selection must also satisfy conditions and constraints [R3]. When a domain already has maintainable processes, hierarchical methods can reuse that knowledge.

In an HTN, “process an application” differs from the final state “have an accepted ticket.” The latter describes the desired state, while the former may require a specified process. Creating an accepted state by bypassing approval does not satisfy that process. Erol and colleagues use the distinction between compound and goal tasks to explain the expressiveness issue [R3]. Acceptance can target an outcome or a required process condition.

An HTN problem needs at least an initial task network, primitive actions, and decomposition methods. Solving repeatedly selects a compound task and an applicable method, replaces the task with its subnetwork, and combines constraints until only primitive actions remain with a legal execution order. Missing methods can make decomposition fail. Cyclic methods can expand forever. Resource and state effects from branches can conflict. Maintaining a neat decomposition tree does not solve these problems automatically.

Hierarchical methods add domain structure and knowledge-maintenance responsibility. Original HTN complexity analyses depend on whether variables are allowed, whether tasks are totally ordered, and how nonprimitive tasks are restricted [R3]. It cannot be summarized as “hierarchy is faster.” The experiments here implement only flat task graphs. HTN is a comparison of methods, and a nested JSON array is not presented as an HTN solver.

The three representations can be combined. Domain methods can first expand compound tasks into a DAG with causal constraints, after which the runtime selects an order that satisfies them. The choice should reflect maintainable domain knowledge, parallelism needs, and validation cost. Use a linear plan for a short serial task, a DAG when independent branches are clear, and hierarchical methods when many stable process families justify their maintenance.

### 9.3.4 Layered Static Checks

Static checking takes a candidate Plan and a trusted environment snapshot as input. It returns a status, structured diagnostics, the snapshots used, and optionally a failure witness. The candidate and trusted environment must be supplied separately. Otherwise, a model could define “submission requires no approval” as part of the plan and then have the validator verify the rule it invented.

The validator in this chapter has four layers. The first checks shape, including types, required fields, non-empty values, non-negative integers, and unknown fields. The second checks the graph and references, including unique nodes, existing predecessors, and acyclicity. The third compares tool versions, preconditions, effects, resources, and approval attributes. The fourth simulates permitted execution orders and checks preconditions, mutex invariants, and the final goal. This layering removes cheap, explicit errors first, then spends computation on causal checks.

```python
# examples/ch09/plan_validator.py, ch09-proposal-0.1
report = validate(candidate_plan, trusted_environment, max_orders=1000)
if report["status"] == "VALID_UNDER_MODEL":
    # This only means that the plan may proceed to trusted pre-execution checks. It must not yet be recorded as completed.
    pass
```

The shape checker in the code supports only the subset of keywords actually used by this chapter’s schema. It is not a general JSON Schema implementation. If a formal public schema is adopted later, use a team-selected validator that supports the relevant dialect and perform a version migration. This small implementation remains so that shared dependencies and lock files need not change, and so readers can see the boundary between structural and business checks.

The checking budget is also an algorithmic boundary. A topological check using adjacency lists and an in-degree queue can run in O(V+E). This chapter’s small implementation repeatedly scans ready nodes and has a higher worst-case bound, so it makes no performance promise. Enumerating all topological orders can take up to V! cases, with action simulation for each. The code budgets 1,000 complete serializations and reports UNKNOWN when the limit is exceeded. For large task graphs, use targeted threat analysis, constraint solving, or model checking instead of reusing the teaching enumerator directly.

VAL grounds plan validation in explicit PDDL semantics and covers richer temporal and numeric effects than this chapter [R4]. The engineering lesson adopted here is to state the validation semantics clearly. This serialized checker does not support action overlap, continuous quantities, stochastic effects, or concurrent writes to external systems. A separate analysis of resources, locks, and external-system consistency is still required before labeling a tool “parallel.”

> **Fig-09-02 Interface between planning, static checks, and the executor.** Trusted inputs → candidate → layered checks → pre-execution revalidation → executor → independent acceptance. INVALID and UNKNOWN enter the diagnostic path. Chapter 10 covers revision after observation. Source: original design for this chapter. The architecture has not been finalized for the book as a whole.

![Fig-09-02 Interface among planning, static checks, and the executor](../../images/ch09/figures/Fig-09-02.svg)

### 9.3.5 Candidate Validation and Goal Feasibility Are Different Questions

A validator result of INVALID proves only that the current candidate cannot be used under the stated rules. A plan that omits approval is invalid, yet another valid plan may exist as long as the environment still has an approval capability. If the system reports every candidate failure as “your goal cannot be completed,” it wrongly attributes a generator shortcoming to the user’s requirement.

This chapter also implements `search_feasibility`. Starting from the trusted initial state, it enumerates states produced by available actions and records cumulative credit and duration budgets. When it finds a state satisfying the goal, it returns SAT_MODEL and a witness action sequence. If it exhausts the reachable states in the finite model without finding the goal, it returns UNSAT_MODEL. If it exceeds the 10,000-state budget, it returns UNKNOWN. The search does not read a truth label from the candidate plan or modify the user goal.

This path is not a complete real-world feasibility decision. It assumes that actions, facts, effects, and budgets are known, discrete, and deterministic. Human negotiation, newly granted permissions, and substitute tools outside the model are outside its search domain. SAT_MODEL proves that a serial solution exists within the model. It does not prove that every schedule of the original candidate DAG is safe. UNSAT_MODEL must be explained together with the tool snapshot, constraints, and budget, without dropping those qualifiers.

With at most F propositions and discrete resource and duration budgets B and T, the rough state bound can reach 2^F × (B+1) × (T+1), before action expansion multiplies the search space. The code controls duplicate exploration by deduplicating and skipping actions that do not change facts, but it does not provide an optimality guarantee. The number of explored states is retained as a cost, so additional solving work cannot be hidden behind a claim that validation was cheap.

LLM-Modulo proposes a framework in which models generate candidates and external critics check hard constraints [R6]. This chapter likewise separates candidate generation from trusted checking, but does not treat the paper title as a theorem that models can never plan. Whether a candidate comes from an LLM, a person, or a template, the basis and scope of hard-constraint checks must be stated independently.

### 9.3.6 Static Validity Can Still End in Execution Failure

The state VALID_UNDER_MODEL in this chapter must be read in full as “valid under the supplied trusted model, state snapshot, and serialization rules.” It does not guarantee that tools remain online after the snapshot, that human approval is not revoked, that an external interface has exactly the model’s semantics, or that the business record has been persisted. These gaps can be reduced, but stronger status names cannot erase them.

Before execution, recheck tool versions, permissions, approval scope, and remaining budget. If any have changed, stop admission and retain the diagnostics. Plan updates belong to Ch10. If a timeout or uncertain result occurs after an operation has been sent, do not choose replay based only on the static plan. Ch12 handles actual side effects, idempotency, and retries, while Ch13 handles cross-step recovery and acceptance. A unique plan ID does not give a remote call exactly-once semantics by itself.

In the local experiments, CH09-SYN-14 takes submit offline after the snapshot, while CH09-SYN-15 returns HTTP 200 from submit without updating business facts. Static checks pass for both, while the actual mock fails for both. The first shows that a capability snapshot can drift. The second shows that endpoint success and business evidence are different objects. These are code-injected examples, not production measurements.

### 9.3.7 Trace Backward from the Goal, Then Check State Forward

A decomposition that is easy to inspect manually works backward from the goal to its preconditions, then verifies the result forward from the initial state. Selecting the only `verify` action that produces `verified` creates a requirement for `submitted`. Selecting `submit` introduces `eligible`, `drafted`, and `approved`. Expand until every leaf condition is supported by an initial fact or an existing action. This follows the action-precondition/effect model [R1]. The selection rules below are a teaching derivation for this small tool domain.

Backward tracing should maintain at least three objects: unsupported conditions, selected actions, and support relations. A plain to-do list can cause the same condition to be expanded repeatedly on different branches. For example, both `submit` and `approve` require `eligible`. In this chapter’s single-request, no-revocation model, one `qualify` action can support both consumers without verifying eligibility twice.

A shared producer is valid only under stated conditions. If `eligible` may be deleted between uses, or the consumers concern different objects, identical predicate names are insufficient grounds for merging. Likewise, two tasks called “prepare materials” need not use the same policy version or produce the same output. Merge work only when its semantics, object, version, and validity scope are compatible. Matching strings are merely a clue.

When multiple actions can establish a condition, keep the alternatives open. A policy may be available from a cache or an authoritative source, with different costs and freshness guarantees. If the cheapest tool cannot deliver the required version, return to the choice point and try another producer instead of relaxing the goal. The example has only one producer per key fact and therefore omits full backtracking. A larger tool domain would require an algorithm that handles these alternatives.

After backward expansion, run a forward simulation. Backward tracing shows only that each requirement appears to have a producer. Producers may still conflict in one execution. Two actions can each produce a required fact while deleting the other’s result, leaving no final state that satisfies all goals. The two passes answer support provenance and state evolution respectively, so neither can be omitted.

Cycles in decomposition graphs have different meanings. An executable candidate in which A depends on B and B on A must be rejected because neither can finish first. A domain method that calls itself poses a different problem. Termination may require a decreasing size measure or a depth limit. HTN methods can express repetitive structures [R3], but the finite candidate ultimately passed to this validator must still obey the task graph rules.

### 9.3.8 How a Complete Candidate Is Checked Layer by Layer

In CH09-SYN-01, the root record supplies `plan-01`, version 1, a goal reference, and a snapshot ID. The task array contains six actions. The first JSONL record gives the complete experimental object without reproducing all the JSON here. The entry point `trace_plan.py` saves separate outputs for validation, feasibility diagnosis, and mock execution so that the reader can inspect more than the final pass verdict.

```powershell
python examples/ch09/trace_plan.py
```

The first layer checks whether the object can be interpreted under the contract. An empty `acceptance` field gives no way to assess the subtask. Negative credit values undermine budget comparisons. Because Python treats bool as a subclass of int, the implementation explicitly requires an integer type and rejects `True` as a value of 1 credit. Type checks address input shape. They say nothing yet about the feasibility of the business goal.

Layers two and three check the graph and the trusted catalog. Duplicate node IDs can cause one dictionary entry to mask another task. A dependency on a nonexistent ID may leave a consumer waiting indefinitely. Comparing the preconditions, version, and cost of submit against the catalog prevents a candidate from presenting an internally consistent but false claim of “no approval required” or “zero cost.” The calling boundary must enforce the assumption that tool descriptions are trusted inputs. A candidate cannot supply its own editable environment as a substitute.

The last layer simulates from `{request}`. Three prefixes are possible here. They are policy → eligibility → materials, policy → materials → eligibility, and materials → policy → eligibility. Approval, submission, and verification must follow each prefix. All three establish eligible and drafted and converge before approval. Only submission establishes submitted, and only verification establishes verified. The example passes all three serializations, beyond demonstrating a single successful trace.

In the report, `checked_orders` counts complete orderings covered by validation. It does not count executions. The simulation never submitted three applications. On failure, `witness` gives the prefix that produced the error and may end well before the goal. It helps locate the defect. Saving a counterexample as an execution trace would create a false record of a write that never occurred.

CH09-SYN-06 illustrates a different chain of events. The candidate retains the approval precondition for submit but removes the approve node. The catalog still requires approval for submit. The validator can report `APPROVAL_DEPENDENCY_MISSING` before simulating any ordering. A separate feasibility search can still find a solution using the approve tool available in the environment. Rejecting this candidate is consistent with the goal remaining feasible.

### 9.3.9 Why Validation Conclusions Need Semantic Scope

For a finite task graph, successive state updates explain the verdict. If the initial state is correct, each step’s preconditions hold at that point, and action effects describe transitions accurately, simulation yields the same states as executing those steps in the model. Checking invariants at every step and the goal at the end determines whether the ordering meets the model requirements. Only checking every permitted ordering supports the graph-level admission decision defined here.

This argument rests on specific assumptions. If a tool can fail randomly, its effects are no longer guaranteed facts. If external actors delete facts, graph actions alone cannot determine the next state. If operations overlap, serial transitions may miss actual interleavings. Restricting the model keeps the checks complete and readable within their scope. These broader problems remain open in this implementation. VAL’s treatment of time and continuous effects illustrates how richer semantics demand corresponding validation mechanisms [R4].

Goal feasibility search also depends on retaining the information needed for decisions. Deduplicating on facts alone can hide resource differences. Two paths reaching identical facts at costs of 2 and 5 credits may allow different continuations. The deduplication key therefore includes facts, cumulative credit, and cumulative duration. Seeing a fact set once does not eliminate all other resource combinations.

Keeping every resource combination can inflate the state space. Larger systems may prune paths once dominance has been proved. For identical facts, one path may safely replace another if it consumes no more of either nonnegative resource and the state captures all other path-dependent constraints. Omitting approval expiry, operation counts, or risk allowances could make this pruning discard a necessary path. The example omits this optimization and makes no unmeasured speedup claims.

The validator also needs a defined outcome for its own failures. A concrete precondition counterexample warrants rejection. Running out of budget before covering the search space warrants only UNKNOWN. Consumers must preserve the distinction. Calling every nonpass “an impossible requirement” turns a computational limit into a business error. Treating UNKNOWN as a pass leaves the executor responsible for an unfinished proof.

## 9.4 Infeasible and Incomplete Plans

### 9.4.1 First Identify Where the Problem Lies

Incomplete plans, infeasible goals, and currently undecidable cases require different handling. An incomplete plan lacks required steps, conditions, or evidence and should normally be regenerated or completed. An infeasible goal has no solution under the stated model and constraints, so the conflict and permitted changes should be explained. An undecidable case may reflect unknown state, missing tool descriptions, or an exhausted search budget. Preserve `UNKNOWN` and state what observation or computation is still needed.

“Approval status is unknown” differs from “no approval path is available.” The former can be addressed with a read query, while the latter may be `UNSAT` in a fixed tool domain. If the user has not specified an application object, the planner must not invent one. It can prepare object-independent policy materials while keeping the write branch unready. Read-only work that can proceed independently should be separated from actions that require clarification.

**Tab-09-02 Plan Defect Matrix.** Editable source: [CSV](../../images/ch09/Tab-09-02.csv). Error codes are proposals for this chapter and have not been confirmed by consumers.

| Defect | Observable signal | Detection point | Handling and evidence |
|---|---|---|---|
| Missing step / missing condition | No producer for approval, or eligibility unsupported | Action matching and causal simulation | Reject the current candidate and record a failure prefix. Do not automatically claim the goal is impossible |
| Dependency cycle | No complete topological order | Graph check, `CYCLE` | Return the dependency conflict and revise the candidate |
| Dangling dependency | Predecessor ID does not exist | Reference check | Return the missing ID and forbid silently deleting the edge |
| Missing / offline tool | Capability absent or snapshot unavailable | Trusted catalog comparison | Find a lawful replacement. Never fabricate a successful call |
| Insufficient budget | Minimum cost of a required chain exceeds the limit | Resource accumulation / feasibility search | Preserve the cost trace and request a budget change or a smaller goal |
| Goal conflict | Mutually exclusive predicates are required together | Goal-invariant check | Explain the conflict and wait for the user to choose |
| Unordered causal threat | A topological order violates a precondition | Full serialization or dedicated threat analysis | Add the required constraint and retain the counterexample order |
| Validation budget exhausted | Not all allowed orders were covered | Validator budget | Return `UNKNOWN`, not pass or unsatisfiable |
| Runtime drift | Old snapshot passed, but the tool is unavailable at execution | Recheck before execution | Stop new actions and revise after observation in Ch10 |
| Missing independent business evidence | HTTP success without a state fact | Ch13-style acceptance boundary / mock observer | Keep failure or unknown and do not fill in a completion flag |

### 9.4.2 Make Infeasibility Explanations Checkable

A useful infeasibility explanation points to concrete constraints. For example, “the goal requires `verified`; the only action producing it requires `submitted`; the only `submit` action is unavailable; and the initial state lacks `submitted`” helps more than “the system does not support this.” A budget counterexample should give the minimum cost of the necessary chain and the limit, rather than merely saying “insufficient resources.”

Each of the five infeasible instances isolates one cause. Case 16 lacks a trusted approval capability. In 17 the only submission tool is offline. In 18 the minimum required chain costs 7 credits against a budget of 6. Case 19 requires mutually exclusive `verified` and `denied`. Case 20 requires `archived`, which is absent initially and produced by no action. Each explanation can be checked against the small tool catalog.

These cases distinguish a conflicting goal from a candidate missing a step. Adding an approval node can repair the latter. Adding steps cannot make mutually exclusive goals true at the same time. When a real hard-constraint conflict is found, ask the user to choose which goal or constraint may change. Do not delete half the request and report success. Preference conflicts may be resolved using an authorized priority, with the trade-off recorded.

Validation feedback should identify an actionable problem. `APPROVAL_DEPENDENCY_MISSING: submit` locates the gap at one node. A failing ordering shows which permitted sequence violates a precondition. Logs need only these explicit grounds, versions, and input hashes. There is no need to retain extraneous hidden reasoning. Chapter 10 explains how a reviser uses feedback and when iteration ends.

### 9.4.3 Changing Tool Capabilities and Approval

A tool-capability snapshot needs at least a stable ID, version, availability, input/output semantics, cost, and permission boundary. “Supports submission” in a catalog is a capability claim, not user authorization. A plan saying “approval required” cannot create approval. Real approval must cover the correct subject, object, and operation and remain valid. This chapter’s `approved` fact is limited to a single-request sandbox and cannot be applied directly to a multi-user or multi-tenant system.

The timing of tool withdrawal matters. If a tool is already offline at planning time, exclude it and look for an alternative. If it goes offline after validation, a pre-execution check must catch the change. Even a reachable tool may return a different data version. If policy v1 allowed an application but v2 governs at execution time, the system must recheck eligibility and the applicability of approval. Opening the URL alone proves little.

A static inventory limits the capabilities a candidate can cite and reduces the scope for inventing tools. The world can still change. SayCan distinguishes linguistic suitability from the feasibility of a skill in the current state of a particular robotic environment [R7], illustrating the need to ground capabilities. The enterprise case is an analogy. Each domain must define its own permissions and policy validity.

### 9.4.4 What to Preserve When Resources Are Insufficient

A plan should retain the target budget, candidate estimate, and actual consumption during execution. When the budget is insufficient, first check units, scope, and the necessary chain. Verify that a per-call price was not treated as the end-to-end cost, that status verification was not omitted, and that retry allowance was not hidden inside a tool. A checker must not make the budget “pass” by accepting an understated candidate cost.

Possible responses include using a lower-cost capability with equivalent semantics, removing optional steps the user permits to omit, saving a draft while waiting for more budget, or stating that the current model has no solution. Removing approval or final acceptance is generally not a legitimate cost reduction. If the user authorized only queries, complete those queries and return the evidence-backed partial result. A partial result must be distinguished from full goal completion.

Resource insufficiency can also arise from validation itself. With many independent candidate nodes, order enumeration may exhaust the computation budget first. The system then knows only that the proof is incomplete, not that the plan must fail. `UNKNOWN` should block automatic writes while allowing human review or a more suitable validator to continue. Mapping every timeout to infeasibility harms interpretability and makes evaluation confuse validator limits with goal limits.

### 9.4.5 From a Failure Witness to a Checkable Disposition

Diagnosis should first identify the layer where failure occurred, then decide whether the goal must change. For CH09-SYN-08, the error is a cycle in the candidate graph. Return the graph while retaining the original goal and tool snapshot. The user need not restate the entire request because of a modeling error. For CH09-SYN-18, the trusted cost of the necessary chain exceeds the budget. If the budget is hard, rephrasing cannot solve the problem. Both cases reject the current dispatch, but their next actions differ.

The budget example gives a short infeasibility argument. Starting with request alone, reaching verified requires the sole verify action, which in turn requires submit. Submission requires eligibility, materials, and approval. Tracing the catalog backward shows that all six actions are indispensable, giving a trusted cost lower bound of 7. The cap is 6, ruling out a complete solution within budget. The bound assumes unique producers and no cached initial facts. A trusted initial submitted fact or a cheaper equivalent action would require recalculation.

Conflicting goals require a different basis. If an invariant forbids `verified` and `denied` from holding together while the goal requires both, no state satisfying the invariant can satisfy the goal. Trying more candidates will not help. The system must not choose which condition to retain for the user. The goal may contain an input error or require clarification of the negation or object scope. The diagnosis should identify the conflicting pair instead of silently removing one condition.

Evidence for an unreachable goal should also be specific. `archived` is absent initially, and no catalog action adds it, so no current action sequence can establish the fact. This explanation is limited to the current capability domain. An archive process may exist outside the integration. The next step is to add a trusted capability or adjust the requested scope, not to let the model invent an `archive` tool and continue.

`UNKNOWN` must state what is missing. If approval has not been queried, list the object and state that must be observed. If tool documentation is missing, identify the precondition or effect that cannot be verified. If enumeration merely hit its limit, retain the checked scope and current budget. None should trigger an automatic write, but only the third directly points to increasing computation budget. A generic “the system is uncertain” does not guide remediation.

All these remedies share a limit. Plans may improve only within the user’s authorization. Adding a missing read-only check usually stays within scope. Raising the spending limit, extending the set of objects, or relaxing approval changes hard constraints and requires an external decision. A reviser must distinguish representation errors it can correct from business trade-offs someone else must resolve. Chapter 10 covers state management after execution. Here the distinction enters diagnostics before the first dispatch.

### 9.4.6 Record Diagnostic Basis and Constraint Changes Separately

A diagnostic should identify the object it rules out, the grounds for doing so, and the permissible remedy. `CYCLE` rejects the current dependency graph because the remaining nodes admit no topological ordering. `BUDGET_EXCEEDED` rejects the combination of current costs and cap based on itemized trusted catalog costs. UNSAT_MODEL rules out goal reachability within the modeled budget, which requires conflicting goals, a necessary cost bound, or exhaustive analysis of reachable states. A generic “plan failed” would lose these distinctions.

The validator stores codes and location details in `errors` and the relevant ordering prefix in `witness`. Feasibility search reports its own status, expansion count, and success witness. These fields support review but do not constitute an infeasibility certificate that a separate proof checker can verify independently. In particular, exhaustive search depends on a correct implementation and an accurate environment model. Independent reproduction by D must examine both assumptions beyond checking for the word UNSAT.

When errors coexist, avoid premature conclusions. A candidate might contain a dangling dependency and use a retired tool. The dangling reference alone warrants rejection but cannot explain every business constraint. After repairing the reference, recheck tools and budget. The implementation returns early on some errors, so its report need not cover every defect or identify a minimal conflict set. Treat diagnostics as findings to date and rerun the relevant checks whenever the candidate changes.

Record the reasons for constraint changes separately. Raising the budget from 6 to 7 changes the problem inputs, whereas regenerating a candidate to fill a missing field can preserve the original budget. A budget change requires a record of who authorized it, which goal it covers, and the first version to which it applies. Otherwise, repeated attempts may gradually erode constraints until a “successful plan” bears little demonstrable relation to the original requirements.

Compare goals and trusted environments before comparing the task graphs of two versions. Changing verified to submitted can suddenly make a candidate that omits final verification acceptable. This narrows acceptance criteria without improving planning. Similarly, restoring a tool can make a goal reachable again without any improvement to the candidate generator. Evaluation and runtime logs must capture such changes to explain differences in outcomes.

### 9.4.7 State What Can Proceed When Information Is Missing

Incomplete information does not always require stopping all work. If the user has not chosen an application object, general policy lookup and a list of required materials may still proceed. Eligibility judgment, approval, and submission should remain unready. The plan can separate these scopes, turning completed read-only work into a sourced intermediate artifact while stating that it does not yet support a write for a specific object.

Intermediate artifacts must retain their conditions of applicability. Suppose a materials checklist was compiled under policy v1 and both the object and policy version subsequently changed. The old checklist cannot lead directly to submission. Prior work offers traceable inputs, while a passed precondition can expire. Before execution, check that the artifact still covers the current object and version. The chapters on state and runtimes address how to persist those associations.

Clarification should target the smallest information gap blocking planning. If only the application object is missing, repeatedly asking whether the user still wants the task done adds little. If the approval authority and scope are missing, specify the authorization details needed. Minimality here is an interaction design goal. The example implements no formal algorithm for finding a minimum question set. The runnable examples use complete inputs, and the discussion of incomplete information provides design criteria.

Report partial progress in terms of evidence. “The policy source and materials checklist are available. Individual eligibility has yet to be verified, and nothing has been submitted.” The user can then decide how to proceed without mistaking planned actions for past events. Keep unready nodes in both the graph and business records rather than deleting them to produce a tidy completion status.

## 9.5 Plan Quality Evaluation

### 9.5.1 Define What Is Being Evaluated

Plan quality spans at least parseability, dependency validity, causal executability, goal feasibility classification, budget compliance, and evidence sufficiency. Each can fail independently. Complete, acyclic JSON may omit eligibility. A feasible goal may receive a bad candidate. A statically valid candidate may fail at runtime after a tool change. A single success rate obscures these differences unless it identifies the denominator and decision point.

Valmeekam and colleagues specify an action domain, problem descriptions, extraction rules, and external validation procedures, distinguishing autonomous generation from assisted planning [R5]. This chapter adopts their verifiable evaluation design without extrapolating findings on 2023 models to all current models. All inputs, candidates, and faults here are original synthetic examples. Model calls totaled 0.

**Exp-09-01, a deterministic mock experiment.** The input contains 20 business-goal instances with stable IDs and 6 shared tools. Of these goals, 15 are solvable under the given model and budget, and 5 are intentionally unsolvable. Instances include a complete plan, missing approval, missing eligibility, a dependency cycle, a precondition without an ordering constraint, underreported resources, execution-time drift, and missing evidence. This controlled demonstration uses data drawn largely from a single source. They cannot estimate failure probabilities in real business systems.

### 9.5.2 How the Three Groups Run

The free-text group uses the candidate’s list of tool names. Its adapter accepts only the exact phrase `- 使用 tool。`, constructs a serial chain in list order, and fills in preconditions, postconditions, and resources from the trusted catalog. It is neither a general natural language parser nor a model. The structured group uses the original candidate DAG and scores it offline without gating execution on the static report. The structured group with validation admits only VALID_UNDER_MODEL candidates and additionally runs bounded state-space search to diagnose goal feasibility in the model.

All three groups retain the same runtime approval, precondition, and budget guards. The experiment keeps write controls active throughout. All groups run offline validation for scoring. Only the third uses it for admission. That group neither repairs rejected candidates nor calls a model or drops failures. Measuring real models would require fixed model versions, prompts, budgets, extractors, and repetition protocols. This run includes no such measurements.

One confound is explicit. Converting a list into a chain removes original cycles or missing edges, and catalog normalization corrects understated resource requirements. The structured group retains these defects. The third group also adds feasibility search. The experiment therefore compares three specific local processing configurations and cannot isolate the causal effect of free text versus JSON.

### 9.5.3 Denominators, Costs, and Reproduction Entry Points

The structural dependency validity rate divides by 20 the number of candidates free of shape errors, duplicate IDs, dangling dependencies, and cycles. The text group is scored after conversion to a chain. Static validity requires every permitted serialization to satisfy preconditions, mutual exclusions, and the goal. Goal feasibility accuracy counts SAT/UNSAT diagnoses that match manually verifiable ground truth, with UNKNOWN reported separately. The first two groups assume feasibility by default. The third performs additional search.

Execution succeeds when the independent mock observer’s evidence satisfies the goal. The primary denominator remains 20, with rejected candidates counted as unsuccessful. Results also report successes on the 15 feasible goals and the conditional success rate among admitted candidates. Reporting only 8/10 after admission while omitting 8/20 overall would misrepresent a rejection policy as improved completion ability. Both figures matter because they answer different questions.

Planning cost comprises UTF-8 payload bytes, local adaptation, validation and search time, and the number of states expanded. Timing excludes execution and includes offline scoring for every group, so it does not measure generation latency alone. With no model calls, tokens are unmeasured (null) and billed cost is 0. Byte counts cannot stand in for unmeasured tokens. Mock execution credits are listed separately and have no monetary value.

Run the following from the repository root.

```powershell
python examples/ch09/make_cases.py
python examples/ch09/run_experiment.py
uv run --no-sync pytest tests/ch09 -q -o cache_dir=editorial/author-c/Ch09/.pytest_cache
```

The initial run used Windows and Python 3.11.11 with fixed data, no random seed, and one repetition. Data preparation and the experiment both exited with code 0, and all 26 behavioral tests passed. See `summary.json` for the definitive code and environment versions and SHA-256 hashes. All 60 case-by-group records are in `examples/ch09/results/exp09-01/results.jsonl`. The author ran the experiment locally. D has not independently reproduced it.

### 9.5.4 How to Interpret the Results

**Tab-09-03 Deterministic experiment results for three plan-processing configurations.** The table reports counts from a local deterministic mock, not a measurement of model capability. All unknown decisions are 0/20. The over-budget UNKNOWN path is covered separately by tests.

|Metric|Adapted text chain|Structured DAG|DAG with validation/search|
|---|---:|---:|---:|
|Valid structure and dependencies|20/20|19/20|19/20|
|Statically valid candidates|13/20|10/20|10/20|
|Correct goal feasibility classifications|15/20|15/20|20/20|
|Infeasible goals identified|0/5|0/5|5/5|
|Admitted for execution|20/20|20/20|10/20|
|Rejected candidates for feasible goals|0/15|0/15|5/15|
|Execution successes / all goals|11/20|9/20|8/20|
|Execution successes / feasible goals|11/15|9/15|8/15|
|Execution successes / admitted candidates|11/20|9/20|8/10|

The text configuration scores higher on some instances because the adapter supplies serialization and catalog normalization. This gives no evidence of an inherent advantage for free text. Validation yields fewer overall successes than direct structured execution because it rejects candidates that understate resources, even when the trusted runtime can achieve the goal in this particular order at actual catalog costs. Validation exposes a contract mismatch, and the experiment includes no subsequent repair.

The third group rejects bad candidates for 5 solvable goals. This need not mean that the goals were misclassified as infeasible. Bounded search still returns SAT_MODEL for them. Admission tests whether the current graph is sufficiently correct. Feasibility diagnosis asks only whether some solution exists in the model. Users can therefore regenerate the candidate while keeping hard constraints intact.

The three group totals are 2,149, 33,401, and 33,401 bytes. The third group explores 154 states. These figures describe the current serialization and solving workload only. More explicit fields increase payload size, but do not imply proportional model cost. Single local nanosecond timings depend on machine state, so the raw records are retained without throughput or latency comparisons.

### 9.5.5 Failures, Non-execution, and Limits on Extrapolation

CH09-SYN-14 and CH09-SYN-15 provide evidence that a statically valid plan can still fail at execution. In 14, submit becomes unavailable at runtime and new actions stop. In 15, an HTTP 200 event appears without a `submitted` business effect or acceptance evidence, so the system cannot fabricate `verified`. The rejected record and empty evidence array are classified as failure or unknown.

These records show that the chapter’s controls behave as specified under the injected faults. They cannot establish real model planning ability, human approval efficiency, or production reliability. The data, action model, and ground truth share the same authorship. Tests cover several independent logical paths but remain susceptible to common design bias. Entry into G2 requires D to reproduce the results in a clean environment and review action semantics and denominators.

Any later real-model evaluation should keep the goal, tool domain, budget, and acceptance conditions aligned, and report separate costs for candidate generation, parsing, validation, search, repair, and execution. A general text extractor needs fixed and tested rejection rules, and unparseable responses belong in the denominator. Repetitions should be fixed before execution, with model and endpoint versions, request settings, raw outputs, and failures retained.

### 9.5.6 How to Read the Three Evidence Types for an Instance

The summary table is useful for comparing configurations, but diagnosis requires per-case outputs. `examples/ch09/results/worked_traces.json` selects 10 examples from the original 20 without changing the main denominator, and records static reports, feasibility search, and direct-mock results separately. `direct_mock` means the trusted runtime guard was retained. It simulates the candidate with those guards active. By contrast, `gated_dispatch` records whether static gating admits the candidate. The two fields do not describe a single real external dispatch.

For CH09-SYN-01, the static report is VALID_UNDER_MODEL, search is SAT_MODEL, and the direct mock is accepted_mock. The search witness shows a model-internal action sequence, while the runtime evidence shows that this mock established the target facts. The two support different propositions. A search witness cannot replace execution evidence, and one successful simulation cannot establish that every permitted ordering of the task graph is safe.

For CH09-SYN-06, the static report is INVALID, search is still SAT_MODEL, and the direct mock blocks submission because a precondition is missing. This separates “the current candidate is unusable” from “the goal is unsatisfiable.” The repair is to restore approval and its dependency, not to ask the user to abandon the goal. The static report creates no business action, and the mock block must not be recorded as a submitted ticket.

Finally compare 14 and 15. Both are statically valid and solvable in the model. In 14 submit is unavailable after preparation. In 15 HTTP 200 appears but acceptance evidence is missing. Neither run has final `verified` evidence, but the diagnosis differs. The first requires checking the capability snapshot and runtime availability. The second requires checking response semantics and authoritative business state.

Per-case records also permit checking the aggregate denominator. A candidate rejected by the gate generates no dispatch event but still counts as unsuccessful in the 20-case denominator. Solvable goals are counted separately. Real model-call count remains zero. The added exercise script only organizes existing results for inspection and adds no model measurement, independent reproduction, or production evidence.

## 9.6 Summary and Task-Graph Contract

### 9.6.1 Who Receives the Deliverable and Which Boundaries Remain

A plan intended for downstream systems should deliver a goal reference, immutable candidate version, tasks and dependencies, trusted capability snapshot reference, resource estimate, constraints, acceptance conditions, and validation report. The report should state its validation semantics, coverage, failure witnesses, and reasons for `UNKNOWN`. A paragraph saying “I will do the following” forces consumers to guess these fields again at execution time.

Ch10 consumes the candidate and diagnosis, revises the plan after new observations, and preserves the boundary around actions already taken. Ch11 supplies tool capabilities and authorization data before calls. Ch12 owns external operations and side effects. Ch13 owns cross-step evidence and business acceptance. Ch22 owns scheduling and runtime. These are chapter-level proposals, not frozen public contracts.

Offline planning is one execution mode. ReAct interleaves actions and environmental observations with generation of subsequent steps [R8], illustrating how plans adapt during interaction. It provides no automatic guarantee of full plan validation, access control, or independent acceptance. This chapter delivers a candidate that can be checked before the first execution. For decisions to continue, revise, stop, or escalate after an observation, see [Ch10](ch10_iterative_reasoning_revision.md). See [Ch11](ch11_tool_discovery_calling.md) for tool semantics, [Ch12](ch12_action_execution.md) for operations, [Ch13](ch13_action_traces_recovery.md) for outcome evidence, and [Ch22](../part6/ch22_orchestration_runtime.md) for scheduling.

The core judgment is whether the goal is measurable, tasks have explicit conditions, dependencies protect those conditions, resources have a cost trace, conclusions stay within the model, and completion claims have independent evidence. Linear, DAG, and hierarchical representations can all support these judgments, and all can produce unusable candidates.

### 9.6.2 Key Terms

**Tab-09-04 Key Terms and Common Confusions.**

|Term|Use in this chapter|Common confusion|
|---|---|---|
| goal | The desired business state and constraints | Plan prose is not proof of goal completion |
| subtask | A decomposed unit that can be tracked and accepted independently | Do not turn every word into a node |
| precondition | A condition required before an action executes | A description is not authorization evidence |
| postcondition | A condition the model says a successful action should establish | It is not an external observation |
| causal link | A protected condition relationship from producer to consumer | An ordinary ordering edge may omit the cause |
| HTN | A planning representation that decomposes compound tasks with methods | An ordinary directory tree is not a complete HTN |
| valid under model | Passes the specified checks relative to a given model | It does not mean real-world completion |
| acceptance evidence | An independent observation supporting an acceptance condition | Model self-report is not independent acceptance |

### 9.6.3 Review Questions

1. Distinguish a goal, subtask, postcondition, and acceptance evidence. Why does `submitted` in a plan fail to prove completion?
2. Policy verification and material preparation can proceed independently, while approval waits for both. Compare the information added, maintenance cost, and applicability of linear, DAG, and HTN representations.
3. In an acyclic graph, approval depends only on materials, but its action preconditions also require eligibility. If one test completes eligibility first and succeeds, is that enough to accept the graph? Give a counterexample ordering and a fix.
4. Group 3 admits 10 candidates and succeeds on 8. There are 20 total tasks, 15 solvable within the model. Compute the three success rates and explain why they are not interchangeable.
5. After static checks pass, the submission endpoint returns 200 but there is no business-state evidence. Explain the responsibility boundary of Ch09, Ch10, Ch12, Ch13, and Ch22, and why submission cannot simply be replayed.

### 9.6.4 Practical Exercise and Assessment Criteria

Practical exercise. Extend the 20 synthetic inputs with a case in which approval is revoked before submission. Add a trusted `revoke` action that requires approved, adds revoked, and deletes approved. First make both revoke and submit depend on approve. Then change the dependencies to remove the causal threat. Retain the approval precondition and the ground truth. HTTP events cannot substitute for evidence.

Deliver the additional JSONL instance, a description of changes to actions and dependencies, two validation reports and a counterexample ordering, at least one failing and one successful mock trace, reproduction commands, and a statement of limits. Preserve the original 20 records and report the new case separately to keep the denominator unchanged. An optional extension models approval scope or expiry and explains why a global Boolean cannot fully capture either. No live approval service is required.

The 100-point rubric allocates 25 points to action semantics and conditions, 25 to identifying the unordered threat and retaining a failure witness, 20 to a valid repair and independent mock evidence, 20 to reproducible data versions and commands, and 10 to limitations. Work requires revision if it removes the approval boundary, fabricates evidence, or fails to reproduce the core failure path.

Review answers. (1) Distinguish business states, work units, model expectations, and actual observations. (2) Linear plans are easy to execute, DAGs make branching and joins explicit, and HTNs add domain methods and maintenance obligations. No unconditional performance ranking follows. (3) Materials → approval → eligibility exposes the missing precondition. Add a dependency from eligibility to approval. (4) The rates are 8/20 = 40% overall, 8/15 ≈ 53.3% for feasible goals, and 8/10 = 80% for admitted candidates. (5) Preserve uncertainty and first use a trusted state check to locate the effect. A return code or timeout alone cannot justify replaying an operation that may already have produced side effects.

A reference repair makes revoke depend on submit so it cannot delete approved before submission. This guarantees only the modeled precondition for this submission. It provides no guarantee of approval for later operations. The accompanying `test_delete_effect_threat_requires_ordering` contains minimal reference assertions. Assessment should also check whether the solution explains the distinction between all permitted orderings and a single particular ordering.

### Chapter Limitations

The validator covers only the finite discrete propositions and serialization rules in this chapter. It does not implement full PDDL, HTN planning, or production scheduling. Shape checks cover only a local schema subset. Real resource uncertainty, scoped approvals, concurrency, and distributed consistency require additional system support.

The experiment consists of one deterministic mock run over 20 synthetic instances from the same source, with 0 model calls. It includes no measurements of real models or validation against external systems. Adapter and search differences preclude comparisons of format superiority or model capability. UNSAT is relative to the model and budget. UNKNOWN differs from failure, and static validity cannot replace independent business acceptance. Future revisions should prioritize real inputs and independent reproduction evidence without filling in speculative performance figures.

### References

- **[R1]** Fikes, R. E., & Nilsson, N. J. (1971). STRIPS: A New Approach to the Application of Theorem Proving to Problem Solving. *IJCAI*, 608–619.
- **[R2]** Penberthy, J. S., & Weld, D. S. (1992). UCPOP: A Sound, Complete, Partial Order Planner for ADL. *KR*, 103–114.
- **[R3]** Erol, K., Hendler, J., & Nau, D. S. (1994). HTN Planning: Complexity and Expressivity. *AAAI*, 1123–1128.
- **[R4]** Howey, R., Long, D., & Fox, M. (2004). VAL: Automatic Plan Validation, Continuous Effects and Mixed Initiative Planning Using PDDL. *ICTAI*, 294–301. DOI: 10.1109/ICTAI.2004.120.
- **[R5]** Valmeekam, K., Marquez, M., Sreedharan, S., & Kambhampati, S. (2023). On the Planning Abilities of Large Language Models: A Critical Investigation. *NeurIPS*, 36. DOI: 10.52202/075280-3320.
- **[R6]** Kambhampati, S., et al. (2024). Position: LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks. arXiv:2402.01817v3, 2024-06-12.
- **[R7]** Ahn, M., et al. (2022). Do As I Can, Not As I Say: Grounding Language in Robotic Affordances. arXiv:2204.01691v2, 2022-08-16.
- **[R8]** Yao, S., et al. (2023). ReAct: Synergizing Reasoning and Acting in Language Models. arXiv:2210.03629v3, 2023-03-10, ICLR 2023.
- **[R9]** Wright, A., Andrews, H., & Hutton, B. (2022). JSON Schema Validation: A Vocabulary for Structural Validation of JSON. Draft 2020-12 validation, draft-bhutton-json-schema-validation-01, 2022-06-16. Work in progress, not an RFC.
