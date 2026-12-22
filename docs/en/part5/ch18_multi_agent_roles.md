# Chapter 18: Multi-Agent Roles and Organizational Structures

## Abstract

The benefits of a multi-agent system depend on how work is divided, how permissions are assigned, and who is accountable for delivering the result. Starting from a coordination failure in an enterprise policy-research assistant, this chapter distinguishes organizational topology, role responsibilities, and task allocation. It compares the conditions that favor supervisor-led and peer-to-peer topologies, role-based specialization, and market-based allocation. It then uses role contracts to define inputs, permissions, outputs, acceptance, and exit conditions, along with bounded budgets, delegation depth, and escalation rules. A worked comparison across twelve original policy tasks examines the benefits of parallel work, coordination overhead, and the responsibility and budget boundaries that apply after a failure.

## Keywords

Role · Organizational structure · Delegation · Accountable role · Role contract · Task allocation · Coordination cost

## 18.1 When a larger team brings no benefit

### 18.1.1 A policy answer that never reached the applicant

An enterprise wants a policy-research and ticketing assistant. Employees submit expense facts. The assistant consults the specified policy version, explains eligibility, and prepares the draft ticket needed for further processing. The team initially assigns the work to one agent. It reads the task, retrieves policies, prepares an answer, checks the evidence, and delivers the result to the applicant. To improve reliability, the developers add research, preparation, and verification roles and let them discuss their work. This fictional case illustrates an organizational problem.

One expense claim is within the amount limit and has a receipt, but supervisor approval is still pending. The research role reads the amount clause and reports that the amount is eligible. The preparation role creates a draft marked ready to submit. The verifier notices the missing approval and asks for the approval rule. The researcher reads the amount clause again and repeats the original conclusion. The preparer considers its handoff complete, while the verifier defers judgment on approval status to another role. The conversation grows, and the applicant still has no final answer that cites the controlling clause and identifies the claim as pending approval.

Three problems contributed to the failure. First, the task left the scope of research incomplete. The members needed to check the amount, receipt, and approval together. Second, there were separate conditions for drafting and submitting a ticket. The preparer treated a finished draft as permission to submit. Third, the team had no designated role to coordinate verification, explain unresolved issues, and deliver a result when members disagreed. The extra members increased activity while the organizational rules remained incomplete.

Another expert might contribute more explanation, but acceptance still requires an owner. Organizational design begins with who accepts a task, which work they can delegate, who determines whether the evidence suffices, who can close the task, and who must arrange the next step after a failure. Resolve these questions before choosing role names, conversation limits, or model sizes.

### 18.1.2 Turning symptoms into checks

To diagnose this kind of failure, fix the task and policy version, then examine the trace. An independent verifier may reread the original clause to catch omissions in a summary. Count a repeated read as wasted work only if it addresses no new question, uses the same version, and yields no new verification record. Two members who cite different policy versions can sound consistent while failing to coordinate.

Four records locate the failures in this case. The task input omits part of the applicable policy set. The draft conflates the policy decision with submission permission. The verification note names neither a recipient nor their next obligation. The root task has no accountable role. Fix each record directly. Pin the inputs, define the draft status, require verification notes to specify actionable revisions, and make one role accountable for closing the research task. Once these boundaries are in place, consider whether the topology needs to change.

A suitable result after the repair is: “The amount and receipt meet the requirements. Supervisor approval is outstanding. The claim is pending approval. A draft has been prepared and is awaiting submission.” The policy research and preparation task can now close while the expense claim still awaits approval. Collapsing these two states into a single `done` field leaves different members free to interpret completion differently.

The chapter tests three questions on a fixed set of tasks. Which constraint does decomposition address? Who is accountable for the result? Do the benefits cover the cost of coordination? Research on multi-agent organizations offers several paradigms for analysis and design. Each still needs validation against the task at hand. [2](#ref-18-2) The comparison retains counterexamples in which a single agent is more economical.

For the pending claim, choose the organization first, then specify who can accept, verify, and close the task.

## 18.2 Roles and organizational structures

### 18.2.1 Distinguishing agents, roles, and organizations

An **agent** is an execution entity that owns a task, state, actions, and a feedback loop. A **role** defines a set of responsibilities and behavioral boundaries. An **organizational structure** governs how those entities allocate tasks, obtain authorization, exchange results, and assign accountability. The mapping is flexible. One agent can perform research and preparation in sequence, several isolated instances can fulfill the same research role, and instances of the same model can receive different tools and contexts.

Changing a prompt identity from “assistant” to “senior reviewer” leaves the underlying evidence, permissions, and failure domains as they were. A generator and verifier that share an incorrect summary may produce the same conclusion twice. If instances share write credentials, the runtime must enforce the intended read-only role through authorization. Encode each role in its inputs, tool permissions, and acceptance criteria, then enforce those constraints at runtime.

Classical multi-agent theory examines information, decisions, and interaction among autonomous entities. It provides a basis for analyzing distributed control and conflicting interests. [1](#ref-18-1) A single application often maintains multiple roles in an LLM-based system, so those roles can share economic interests. This chapter focuses on cooperative organizations and examines the limits of bids and incentives in its discussion of markets.

Organizational design has at least three connected dimensions. **Topology** determines through whom control and communication flow. **Responsibility** defines what each role delivers. **Allocation** selects a member for a particular task. Supervisor-led and peer-to-peer designs chiefly describe topology. Research, preparation, and verification describe responsibilities. Markets chiefly describe allocation. Figure 18.1 places them in four panels so their features can be compared and combined.

![Four panels showing topology, role responsibilities, and market allocation](../../images/ch18/fig-18-01-organization-en.svg)

<a id="fig-18-1"></a>

**Figure 18.1** Four views of organizational design: supervisor-led, peer-to-peer, role-based, and market-based. Panels A and B show topology, panel C shows the division of responsibilities, and panel D shows task allocation. A design can combine all three dimensions. The star in the peer-to-peer panel marks the accountable role for the task.

### 18.2.2 Starting with a single-agent baseline

A single agent can make several model calls, retrieve multiple sources, perform several tool operations, revise its answer, and close the task within one explicit execution loop. Give the baseline the same sources, tool access, and acceptance criteria as the team. Otherwise, the measured difference combines the advantages of information access and organization.

There are three testable reasons to use multiple execution instances. One is **parallelizable work**. The agents can read independent policies concurrently and combine their findings afterward. A second is **specialization in capabilities or permissions**. A researcher can have retrieval access, a preparer can write a structured draft, and a verifier can read original records with no permission to submit. A third is **context isolation**. Instances process separate materials, keep individual contexts bounded, and return versioned evidence when their results are combined. Each potential benefit requires a mechanism to deliver it.

For a simple amount lookup, a single agent can answer after one read, while assignment, reporting, and acceptance can account for most of a team's work. Adding instances offers little critical-path improvement when later steps must wait for a decision that cannot be parallelized. If every member needs the full history, context isolation can make repeated copying expensive. Meaningful separation of responsibilities requires enforceable permission boundaries.

State the constraint addressed by another member as a falsifiable hypothesis. For example, concurrent reads of three independent policy sources should reduce virtual completion latency for tasks that use those sources. The claim identifies what to compare and which aspect of the outcome should improve.

### 18.2.3 Supervisor-led topology for centralized assignment and closure

In a supervisor-led organization, a coordinator decomposes tasks, assigns subtasks, receives evidence, and decides whether to continue, request revisions, or deliver. All communication may go through the supervisor, or members may contact each other directly within limits. Control over the task and responsibility for integrating the final result are centralized. In the policy assistant, the supervisor can assign separate research into the amount and approval rules, then combine both sets of evidence in a single reply.

This structure makes responsibility easy to trace. Members know where to send their results. The supervisor can interpret the objective consistently, control the remaining budget, and prevent multiple members from submitting the same external action. The hierarchy can also isolate context. A researcher sees the material and question assigned to them, and the supervisor retains the root task and final acceptance criteria. Anthropic's engineering report on its research system describes one such implementation and discusses the practical effects of clear delegation and coordination overhead. It documents the experience of that particular system. [8](#ref-18-8)

Centralization can create a bottleneck. If the supervisor rewrites all of the members' work, integration can consume the time gained by parallel research. If it reads conclusions without preserving the evidence references, the consolidated result may distort what members found. If the supervisor is unavailable, completed subtasks may have nowhere to go. Limit the material it must process to task states, sourced conclusions, conflicts, and exceptions that require a decision.

Configure coordination authority and tool permissions independently. A supervisor can assign tasks without holding expense-submission credentials. A member can read a policy without permission to set the final task state. Section 18.3 distinguishes the root authorization scope, direct role permissions, and the authority to close a task.

### 18.2.4 Peer-to-peer topology with explicit task ownership

In a peer-to-peer organization, members exchange information directly and coordinate their local dependencies. A policy researcher can explain a clause to the preparer without waiting for a supervisor to relay it. Direct contact can shorten communication paths when members have complementary knowledge, handoffs are frequent, and dependencies can be resolved locally. A peer network can use sparse links and reserve broadcasts for specific events.

Task boundaries can become ambiguous. If A recommends an action to B, is B obliged to perform it? If C reports that verification passed, who delivers the answer to the applicant? If A and B both continue retrieving information, who determines whether the remaining budget can cover both? Peer collaboration still needs rules for task allocation, state management, and accountability.

A practical approach is to name one accountable role for each root task. The role can vary by task type, and a different member can take over when explicit handover conditions are met. The owner can leave local exchanges to the peers while tracking outstanding deliverables, conflicts that affect acceptance, and when work should stop. In this chapter's experiment, `peer_0` owns the root task while the other members exchange evidence directly. The findings apply to that particular peer-to-peer design with a designated task owner.

As members join, the number of possible links grows. Actual message volume depends on which links a given event uses. Define which events send a message, which information goes only to the owner, and which must be broadcast. Chapter 19 covers delivery and acknowledgment. This chapter counts the message stages defined for the comparison.

### 18.2.5 Role-based specialization through concrete deliverables

A role-based design organizes work into responsibilities such as research, preparation, verification, and accountability. A team can use those roles with either topology, and a single agent can carry them out in sequence. The benefits come from specifying the responsibilities, restricting permissions, and making each deliverable checkable.

The researcher delivers clause references, applicability conditions, and unresolved issues. The preparer produces a draft ticket based on accepted conclusions. The verifier records checks of the evidence and draft. A requirement to “analyze thoroughly” gives the recipient no way to judge completeness. Calling the verifier “the strictest expert” leaves the acceptance criteria undefined.

MetaGPT provides a research example of combining role responsibilities and intermediate deliverables by incorporating standard operating procedures and software-development roles into multi-agent collaboration. [6](#ref-18-6) AutoGen demonstrates how configurable agents and programmable interactions can structure an application. [5](#ref-18-5) Each is a feasible implementation approach. To choose one for a policy assistant, inspect how it handles evidence boundaries, limits on external operations, and failures. The basic experiment runs independently of either framework.

Consider how independent verification needs to be. Assigning generation and verification to different members keeps the generator from being the sole judge of its own success. Both roles can still reach the same wrong conclusion if they use the same erroneous input. Meaningful verification requires original sources, explicit checks, and acceptance conditions independent of generation.

### 18.2.6 Market-based allocation with explicit selection rules

A market-based mechanism announces a task, solicits bids, and selects a member according to a rule. A bid can express estimated cost, delivery time, available capabilities, or resource consumption without involving money. The Contract Net Protocol is a classic starting point for studying task announcements, responses, and award decisions. [3](#ref-18-3) A market makes it possible to explain why a particular member was selected.

A supervisor might announce a task to read the approval policy and return the clauses and an applicability judgment. Each candidate reports access to that version, estimated effort, and availability before the deadline. The allocation rule first excludes candidates without the required permissions or time, then ranks the remainder by a predetermined measure. This keeps an infeasible low bid from winning.

A member's claim to be the cheapest still needs measured cost evidence, and its claim to be the most capable needs verification. Participants with different interests may misreport, hoard assignments, or leave tasks unfinished. Inaccurate estimates can misallocate work even when everyone serves the same application. The overall design still needs separate checks for allocation quality and deliverable acceptance. Announcement, bidding, assignment, and confirmation add coordination work.

For a small set of fixed policy tasks, start with a simple deterministic allocation rule. Compare a market when member capabilities, loads, or task sizes vary enough to warrant it. Figure 18.1 uses the market panel to illustrate the allocation dimension. The baseline experiment evaluates other mechanisms.

<a id="tab-18-1"></a>

**Table 18.1** Organizational design choices by task characteristics, coordination cost, and failure impact. Validate performance against the actual task.

| Dimension | Single agent | Supervisor-led | Peer-to-peer | Evidence to check |
| --- | --- | --- | --- | --- |
| Parallelism | One execution loop can still run tools concurrently | Members can work in parallel, with the supervisor coordinating the join | Members can work directly in parallel and coordinate local dependencies | Which activities are independent? Which serial steps remain after the join? |
| Specialization and isolation | Fewer configurations, with role changes in one execution loop | Materials and tools are easy to restrict by subtask | Members can retain specialties, with authorization spread across the team | Do tool access, evidence boundaries, or context isolation actually differ? |
| Conflict resolution | One loop revises the result | The supervisor receives conflicts and resolves or escalates them | Name the role that can end a dispute | Does the conflict concern facts, interpretation, or authorization? |
| Communication cost | No handoffs between members | Assignment, reporting, and integration incur costs | Direct exchanges can shorten relay paths or add broadcast overhead | Count actual messages, payload sizes, and waiting paths |
| Accountability | One task loop holds it | Usually held by the supervisor | Specify an owner for every task | Can a single role be identified when delivery is missing? |
| Failure impact | A loop failure affects the whole task | Member failures can be localized, while supervisor failure affects integration | Local failures affect dependent work and can spread if ownership is unclear | Is completed evidence retained? Is takeover authorized? |
| Role and allocation extensions | Roles can be performed in sequence | Can add role contracts and market allocation | Can add role contracts and market allocation | Do the gains cover the additional coordination? |

Read Table 18.1 by identifying the task constraints first, then the candidate structures. Missing evidence, ambiguous authorization, and conflicting objectives can all make a task complex. Clarifying inputs, obtaining human approval, or changing the acceptance criteria may address those problems. A structure can address only the complexity covered by its mechanisms.

## 18.3 Delegation and accountability contracts

### 18.3.1 Specifying contracts for roles

A **role contract** specifies which inputs a role accepts, which permissions it can use, what it delivers, who accepts the result under which conditions, and when it must stop. It connects organizational design to execution. Responsibilities become fields in the contract, runtime checks enforce them, and traces and acceptance records provide evidence.

A prompt that asks the model to act as a policy research specialist can set the tone and describe the task. The contract must specify required materials, access to external sites, permission to create a ticket, and what to do when evidence is unavailable. Give the research role a task identifier, facts, applicable policy references and versions, the permitted retrieval scope, a return destination, and a budget alongside the question. These fields let downstream stages consume an otherwise plausible reply.

Define separate outputs for conclusions, their basis, and status. `decision` conveys the current judgment. `evidence` identifies retrievable materials. `reason_codes` explains which conditions are unmet. The exit status distinguishes a completed delivery, refusal to accept the work, and a stop due to a limit. The recipient can then decide what comes next without rereading the whole conversation.

<a id="tab-18-2"></a>

**Table 18.2** Role contracts for the policy assistant. Preparation produces a draft before execution. The baseline keeps tickets local.

| Role | Required input | Direct permissions | Required output | Acceptor and criteria | Stop conditions |
| --- | --- | --- | --- | --- | --- |
| Accountable role / supervisor | Root task, facts, policy versions, total budget, and acceptance criteria | Allocate and coordinate, propose an integrated judgment, and close owned tasks. Submission requires separate permission | A single terminal state, integrated response, unresolved items, and budget reconciliation | Close using verification records. A separate offline answer fixture checks the result | Reject invalid inputs. Stop and escalate on limit violations, evidentiary conflicts, or member failure |
| Research | Bounded question, specified policies and versions, subtask, and return destination | Read-only retrieval within the authorized scope | Clause references, applicable facts, candidate judgment, and missing evidence | Verifier checks original clauses, versions, and applicability | Scope mismatch, insufficient evidence, cancellation, or budget limit |
| Preparation / pre-execution | Accepted policy judgment, necessary facts, and output schema | Create a local ticket draft. Submission and approval are outside this role's permissions | Structured draft with a business status | Verifier checks fields, evidence, and status, preserving pending approval where applicable | Missing required facts, insufficient authorization, cancellation, or budget limit |
| Verification | Original policy references, candidate judgment, draft, and checks | Read evidence and record checks. Policy updates and root-task closure require separate authority | Pass, return for revision, or escalate, with reasons | Accountable role receives the record. Offline fixtures check final answers and accountability records | Unverifiable evidence, version conflict, cancellation, or budget limit |

The responsibilities in Table 18.2 can run in fewer than four processes. The supervisor-led experiment uses one supervisor and two members. Member 1 performs research and preparation, and member 2 performs research and verification. When an agent serves several roles, specify which permissions it uses at each stage. In the single-agent design, one executor performs every stage and checks its own output. Offline acceptance still operates separately from its decisions.

Task inputs must define both the question and the evidence boundary. Task `T09` supplies three facts: the amount is 450, a receipt is available, and a supervisor has approved it. It specifies the amount, receipt, and approval policies. Members are required to consider all three and use only the supplied facts. Mark an absent fact as missing and request it. When a policy is unavailable or has conflicting versions, halt the automated decision or follow the designated human review path.

An evidence reference should let another checker retrieve the source. Here, `P04@1.0:P04#1` identifies a specific clause in version 1.0 of policy P04. A deployed system can keep document versions, content digests, passage locators, and access records. A statement that “the policy says so” leaves too little to verify. If the conclusion depends on three rules, cite all three.

One output design includes a task identifier, judgment, reasons, evidence, and verifier. The fixtures use three judgments, `eligible`, `ineligible`, and `needs_approval`, for applications that meet the current requirements, fail them, or still require approval. Execution states for the research task include `closed` and `escalated`. A well-explained `needs_approval` judgment that matches the evidence and passes verification is a valid deliverable for a closed research task.

The chapter checks deliverable completeness against supplied answers and a reference format. Actual policies can add exceptions, precedence, effective dates, and regional conflicts. Add rules at the data and acceptance layers for these conditions. Default approval when conditions are unknown can make the organization appear to run smoothly while reducing the credibility of its decisions.

### 18.3.2 Execution, verification, and final accountability

Several executors can work on a subtask, for instance by researching different policies. A draft can receive several verification reports. Every accepted root task should still have exactly one accountable role. It must bring the task to an explainable terminal state by delivering the accepted result to the user or reporting why work stopped, what was completed, and who needs to act next.

Researchers are responsible for their references and scope, preparers for draft fields and permission boundaries, and verifiers for their checks. The accountable role confirms that these local deliverables suffice to close the root task. Assigning final accountability to the entire team often leaves everyone without a clear obligation when delivery is missing.

Delegation passes some work and its constraints to another member. Accountability for the root task requires an explicit transfer. A member's claim of completion leaves the recipient to check that the artifact belongs to the current task, uses the active version and scope, and satisfies acceptance conditions. Successful verification is one prerequisite for closure. The accountable role must still record delivery.

If accountability must change hands, record the takeover explicitly. Include the old and new owners, current task version, completed evidence, remaining work and budget, and the point at which takeover takes effect. Without an effective point, the old owner might close the task while the new one starts work. Chapter 19 and the runtime chapters describe rejecting stale results by assignment epoch and related fields. The baseline simulation keeps ownership fixed throughout the run.

Independent acceptance checks results against external facts, business state, or predetermined criteria. It can be implemented without another model. For a structured policy task, manually authored answer fixtures, original-clause reference checks, and a check for exactly one closure event are easy to verify.

There are three layers of checks. Schema validation checks required fields and reference formats. Content validation checks the judgment against the facts and policy clauses. Organizational and action checks confirm valid verification records, an authorized closer, a bounded budget, and zero unapproved writes. A result must satisfy each layer on its own.

Here, the answer file and evaluator were written separately. The offline checker never calls the evaluator, so it can detect edits to judgments, reasons, references, or closure events. The same writing process still maintains both the code and fixtures, which have yet to receive independent review by another team member. The answer criteria are available for outside inspection. Independent certification would require another party to check the questions, sources, and expected answers.

Frameworks can provide message routing, agent lifecycles, and interaction patterns. AutoGen's application-stack documentation distinguishes those runtime facilities from the behavior that the application defines and implements through messages. The application still decides who can close a business task. [9](#ref-18-9)

### 18.3.3 Accounting for the budget at the root task

A common delegation error is to promise the same balance to multiple members. For instance, a parent task has 40 units left and tells both A and B that each can spend up to 40. Both start. They could honor their individual limits and still overspend the root budget. A shared ledger must record reservations centrally.

Track consumed work, valid pending reservations, and a reserve for recovery. Before admitting routine work, the ledger checks the following inequality.

```text
consumed + valid reservations for concurrent work + recovery reserve <= root task limit
```

Reservations draw from the existing budget. A completed stage converts its reservation to consumption. Canceling before work starts can release unused capacity. For work that started and whose consumption is unknown, account conservatively according to policy or wait for reliable settlement. The simulation charges the full cost of each admitted stage, including in-flight stages that are later canceled. This avoids undercounting failure costs. Actual service billing by tokens, calls, or time is outside this model.

The recovery reserve pays for cancellation, logging, and escalation when routine capacity is exhausted. Letting ordinary work consume the full budget can leave the system unable to stop cleanly or report a failure. The simulation defaults to 80 logical work units, of which 76 are available for routine stages and 4 are reserved. One escalation costs 2 units. These values describe the configuration of the example.

A grant is bounded by the root balance, the subtask quota, the current stage limit, and the authorization's validity period. Use the feasible intersection of these constraints. When connecting a real model, record input and output tokens, tool charges, and actual wait times separately. Logical work units and virtual ticks are simulation units without a conversion to CNY or seconds.

![Accountability, budget reservations, permissions, and escalation along a delegation chain](../../images/ch18/fig-18-02-delegation-en.svg)

Delegated allowances still count against the root task. Figure 18.2 shows where allocation and limit enforcement occur.

<a id="fig-18-2"></a>

**Figure 18.2** Accountability and budgeting in a delegation chain. The parent maintains the overall budget, the accountable role owns closure, and the research, preparation, and verification roles accept bounded work. The 16, 32, 16, and 12 units illustrate one split of the 76-unit routine pool. The experiment reserves budget atomically at each stage. If a budget, timeout, or depth limit is exceeded, subsequent work stops and the original owner escalates. Original illustration.

A depth limit bounds the length of a delegation chain. If a member that gets stuck creates a more specialized assistant and each new assistant repeats the process, responsibility and budget can drift away from the root task. Define depth relative to the root and check it before creating a subtask. A prompt requesting bounded recursion needs enforcement at the creation interface.

Permission restrictions address a separate issue. Give a subtask only the authorization it needs. Specify **the scope the root task can delegate** and **the coordinator's own direct execution permissions** independently. A supervisor without a policy-reading tool can grant a researcher read-only access if that grant falls within the root task's authorized scope.

Record the delegable scope and each role's direct permissions separately in the contract. At creation, check depth and whether the requested authorization is a subset of what the root can delegate. At execution, require the direct permissions needed for the stage. The first check prevents an invalid grant. The second enforces the grant when the role acts. Production systems also enforce these permissions at tool and service boundaries.

Escalation needs a defined exit artifact. The member returns a failure reason, completed evidence, consumed and in-flight work, impact scope, and a proposed recipient. The accountable role then uses the contract to request missing inputs, reassign lawfully, wait for a person, or close the research attempt. The shared budget and retry limits still apply.

A timeout needs to identify what was awaited. The member may have finished and failed to send the result, may still be running, or may never have accepted the task. Each case calls for different recovery. The simulation exercises a read that starts but fails to return within the wait limit. It cancels downstream stages, charges admitted work conservatively, and leaves escalation to the accountable role. Actual process termination, cancellation acknowledgments, and network message recovery need separate runtime validation.

### 18.3.4 A contract excerpt for organizational design

The YAML excerpt illustrates the relationship between the root budget and accountable role.

```yaml
schema_version: ch18-teaching-contract-0.1
limits:
  total_work_units: 80
  recovery_reserve: 4
  max_delegation_depth: 2
  member_timeout_ticks: 20
  escalation_work_units: 2
roles:
  owner:
    input: shared.input
    permissions: [task.coordinate, decision.propose, task.close]
    output: final_result_or_escalation
    verifier: independent_research_verification
    exit: task_closed_or_escalated
```

Here, `shared.input` labels the input description. The actual contract must spell out task facts, evidence scope, and acceptance criteria. Numeric limits and role fields declare boundaries and ownership. Runtime checks establish whether those declarations take effect. Part IX covers the shared engineering baseline for schemas, configuration loading, and validation.

Reserve atomically before starting a stage, then convert the reservation to consumption at completion. If reservation fails, stop scheduling new work and use the recovery reserve to escalate. For example, 40 units consumed, 4 reserved for recovery, and outstanding reservations of 16 for A and 12 for B leave a balance of 8. When A finishes and charges its 16, the balance remains 8. Canceling B before it starts releases its 12 and increases the balance to 20. A new reservation of 10 can pass only after that release.

The comparison in Section 18.5 uses fixed stage dependencies and enforces role permissions. Ordinary delegation has depth one. Requests beyond the limit are rejected before new work starts. This model supports step-by-step checks of responsibility and overhead. Dynamic task trees and production orchestration require additional validation.

## 18.4 Organizational failure and coordination cost

### 18.4.1 Tracing conversation symptoms to the organization

Multi-agent failures often surface in conversation. Members repeat explanations, wait for one another, declare success early, or keep asking others to continue. Trace those symptoms back to tasks and roles. Repetition can come from overlapping assignments. Waiting can occur when two roles both expect the other to accept first. Early completion can follow from checking only a local deliverable. Repeated delegation can signal a missing stop rule.

The Multi-Agent System Failure Taxonomy (MAST) examines failure classes including system design, inconsistencies among agents, and task verification. It provides a research reference for these observations. The categories below are specific to the policy assistant's control logic. Inspect the task trace to establish which failure occurred when a reply appears repetitive. [7](#ref-18-7)

The same repeated message could result from retry or duplicate assignment. Table 18.3 identifies which records distinguish the causes.

<a id="tab-18-3"></a>

**Table 18.3** Signals, controls, and verification points for organizational failures.

| Failure | Observable signal | Organizational control | Verification in this chapter |
| --- | --- | --- | --- |
| Wasted repetition | A repeat read uses the same task, version, and purpose and yields no new evidence | Assign nonoverlapping scopes and specify required cross-checks | Counts completed repeated policy reads. Semantic repetition is outside the model |
| Role exceeds permission | Researcher attempts preparation, or preparer attempts approval or closure | Check direct role permissions at the tool boundary | Removes read permission and checks rejection using local simulated tools |
| Recursive delegation | Subtasks spawn deeper subtasks without root progress | Check depth, scope, and root budget before launch | Requests depth 3 under a limit of 2, then checks rejection and escalation |
| Member fails to return | Start record exists and no result arrives by the wait limit | Bound the wait, cancel downstream stages, retain evidence, and escalate | Injects a read that fails to return and simulates logical cancellation |
| Missing accountability | Deliverable exists without an authorized closer | Require one accountable role before task acceptance | Rejects before work starts and spends nothing |
| Supervisor bottleneck | Members finish and wait for centralized integration | Limit what must be consolidated and avoid unnecessary relay | Examines the centralized dependency path. Actual service queueing is outside the experiment |
| Incorrect consensus | Members agree on a conclusion that conflicts with the source | Keep the original evidence and use independent content acceptance | External fixture rejects altered judgments. Correlated model errors are outside the simulation |

### 18.4.2 Measuring total cost and the critical path separately

Total work measures the combined activity of all members. The critical path determines the earliest delivery time. Two members who work simultaneously for ten ticks each can finish twenty units of work in ten ticks. A team can therefore reduce latency while keeping or increasing resource use. Long serial integration and verification after the parallel stages can offset that gain.

Use the following categories to account for organizational cost.

```text
total cost = task work + communication and handoff + verification + coordination + recovery
```

The equation classifies work for accounting. Assign each activity once. A tool call during verification could fit more than one category, so choose the accounting rule before summing. Valuable checks and messages still consume resources. Include the actual checks and closure steps for both the team and the single-agent baseline.

Dependencies and resources constrain the critical path together. Three policy reads can run concurrently, while the final judgment waits for all required evidence. In this model, each member runs at most one stage at a time, and the accountable role may send assignments in sequence. Add the initial coordination, evidence join, draft, verification, and closure to the read path to compute latency.

Coordination research examines dependencies among activities, which helps explain the work created by shared resources, ordering constraints, and decomposition. For the policy assistant, the largest gain might come from transmitting less text, letting supervisors keep member summaries intact, or waiting for complete evidence before drafting. Use the actual dependencies and costs to select the change. [4](#ref-18-4)

### 18.4.3 Accountability after a member stops responding

First protect the task and budget boundaries. The accountable role stops scheduling dependent work, checks which evidence is still usable, and accounts for in-flight stages. If missing material is necessary for the final judgment, an absent result leaves the question open.

Recovery can involve waiting for one bounded retransmission, reassigning the subtask to an authorized member, or asking a person to intervene. Before reassigning, check whether the earlier result can arrive late, whether any external side effect has occurred, and whether the root budget can cover another attempt. A read-only policy task can be reassigned relatively simply. Ticket submission and payment also need the approval and idempotency controls from the action protocol.

Escalation can be the correct terminal state. Report which policies were read, which subtask is missing, why the judgment is incomplete, and which external operations have yet to occur. This completes the organization's bounded response to failure. The experiment excludes `escalated` tasks from the count of accepted answers.

### 18.4.4 Distinguishing duplicated work from necessary verification

A blanket prohibition on rereading clauses can compromise verification. Treating all repetition as a new perspective can hide waste. Record the object and purpose of each activity. A research read extracts applicable rules. A verification read checks a candidate result. Even when both read the same source, the trace should identify their different stages and outcomes.

The experiment uses a narrow duplication metric: extra successful research reads of the same policy within one task. Verification is a fixed check with its own cost and never increments the research count. The three baselines assign nonoverlapping research, so all score zero on this metric. Semantic duplication, similar summaries, and redundant reasoning require separate measures.

For real models, add content annotation criteria. Check whether two retrievals address the same unresolved question, whether the later read adds evidence, and whether it serves planned cross-verification. These distinctions are difficult to make using string similarity alone. Retain enough records of the task, evidence, and purpose to support review within the allowed data access boundaries.

### 18.4.5 Keeping comparisons fair across organizational structures

Asymmetric settings confound organizational comparisons. A team might receive three full budgets where the baseline receives one, have access to sources where the baseline sees only summaries, start its clock at success while the baseline starts at retrieval, or leave supervisor and verifier calls uncharged while counting self-checks for one agent. Each changes more than the organizational structure.

This comparison uses identical tasks, materials, rule evaluator, and per-task root budget, with every scheduling stage counted. The same ceiling permits different actual spend. Earlier completion and lower spending under that ceiling are outcomes to report.

Reporting only favorable tasks distorts the distribution. Four multisource tasks may benefit from parallelism while most small tasks run faster on a single agent. Dropping the small tasks narrows any conclusion to the remaining distribution. Report aggregate and per-group results and specify whether the mix was designed for the study or observed in actual use. The comparison includes all twelve tasks and the single-agent counterexample.

## 18.5 Comparing organizational structures

### 18.5.1 Experimental question and evidence boundary

Experiment card `Exp-18-01` compares one agent, a supervisor with two members, and a three-member peer-to-peer team. Given identical tasks, policies, rules, and root budgets, the study asks whether the chosen parallel schedules lower delivery latency, how much work handoffs add, and whether the budget and accountability remain bounded after failure. The original materials use fictional employees and policies and require no restricted database.

The worked example is a **deterministic discrete-event model** with fixed judgment rules, stage dependencies, and member resources. Check execution using tables and timelines. Logical work units and virtual ticks are model parameters. The example analyzes scheduling, roles, budgets, and acceptance under its assumptions. LLM reasoning accuracy, production throughput, and real team gains require separate measurements.

Every organization uses the same content evaluator to keep differences in evaluation capability from confounding the comparison. On the normal path, quality acceptance checks whether the team transmits and delivers the expected answer correctly. An experiment using real models also needs model versions, prompts, sampling settings, repeated trials, and independent annotations.

### 18.5.2 Materials, tasks, and answer criteria

The policy file contains six fictional rules at version 1.0. P01 caps category A amounts at 500 units. P02 caps category B at 200. P03 requires a receipt, P04 supervisor approval, P05 an eligible region, and P06 an eligible cost center. Amounts use fictional units. The six reads take 6, 8, 10, 12, 14, and 16 ticks respectively and cost the same numbers of logical work units. The different values model uneven workloads.

The twelve tasks form three groups of four using one, two, or three policies. Table 18.5 shows the required sets and expected labels. Scheduling needs only those sets and the read costs. If a hard requirement fails, the evaluator returns `ineligible`. If supervisor approval is the only missing condition, it returns `needs_approval`. If all conditions hold, it returns `eligible`. This priority is part of the fictional policy's rules.

Each task has a predetermined independent standard for its judgment, unmet condition codes, and versioned references. Acceptance checks those outputs along with draft status, the verification marker, one authorized closure event, and budget reconciliation. The answer standard is specified separately from the decision function. Table 18.5 gives the labels as inputs for checking acceptance. Use the rules and expected judgments to check how each organization carries the result through.

Each task has a limit of 80 units, for 960 available units across all twelve. Tasks cannot borrow from one another. Each organization receives the same per-task allowance, shared by all members, while its actual spending can vary. No cache spans tasks. Each starts with a fresh budget and state. The batch runs the twelve root tasks in sequence, with parallelism inside each root task. Its total time measures a sequential batch.

### 18.5.3 The three schedules

The single agent reads every required policy in sequence and then spends 4 ticks deciding, 3 preparing the draft, 4 checking, and 1 closing. The execution loop already has the required tools when it accepts the task. It needs no intermember messages or allocation stage. A different single-agent design could run tool reads in parallel.

The supervisor takes 2 ticks to organize the task. It assigns each policy by a separate message, alternating between the two members. Each member reports each completed read. Once the evidence is back, the supervisor forms a judgment, asks member 1 to draft, asks member 2 to check, and closes after receiving their results. Allocation, read reports, drafting requests and responses, and verification requests and responses all count toward message volume and work.

In the peer-to-peer plan, `peer_0` registers accountability and announces the task to both peers. Up to three policies are assigned in order to the three members. Each member shares its evidence with both others. The owner waits for the exchange before deciding. `peer_1` drafts, `peer_2` checks, and `peer_0` closes. Sharing with all peers makes communication overhead visible. Sparse sharing or shared storage could change the outcome.

Every simulated message costs its sender 1 tick and 1 work unit. The recipient sees it as soon as the send finishes. Each member handles one stage at a time. The scheduler starts a stage when dependencies are complete, the executor is free, its direct permissions allow the work, and the root budget can reserve the cost. It handles simultaneous events in a fixed stage order. The model uses that schedule and omits global scheduling optimization, packet loss, network jitter, and actual service queueing.

For `n` required policies and total read work `R`, normal work in the three designs is as follows.

```text
Single agent:       R + 12
Supervisor-led:    R + 12 + 2 + (2n + 4)
Peer-to-peer:       R + 12 + 2 + (2n + 6)
```

The 12 covers the common decision, preparation, checking, and closure work. The 2 covers team setup. The parentheses give the message work. These formulas describe work for the chosen schedules. Calculate latency along dependencies and resource usage.

The preparation stage creates a structured local record with the task, business status, references, and `external_submitted: false`. Simulated verification checks the reference set and draft consistency and records a marker. The offline fixture independently checks the policy judgment. The fixed check does not model human reading quality or use another model to evaluate meaning.

### 18.5.4 Worked results

Table 18.4 summarizes the twelve fixed cases from Table 18.5. Work sums all stages. Time follows dependencies and role occupancy.

<a id="tab-18-4"></a>

**Table 18.4** Normal-path results across twelve tasks. Quality reflects fixed answer and organizational acceptance criteria. Work and time are measured in simulated units.

| Design | Tasks passed | Repeated research reads | Total messages | Total work units | Mean latency (ticks) | Sequential batch (ticks) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Single agent | 12/12 | 0 | 0 | 390 | 32.50 | 390 |
| Supervisor plus two members | 12/12 | 0 | 96 | 510 | 34.83 | 418 |
| Three-member peer-to-peer | 12/12 | 0 | 120 | 534 | 33.17 | 398 |

All three designs passed fixed acceptance, so normal execution preserved the required judgments, references, and closure conditions. The same evaluator supplied decisions across the designs. The comparison measures differences in work, messages, and execution paths.

Both teams spent more work units and had higher average latency than the single agent. The supervisor-led design spent 120 more units, and the peer team spent 144 more. The peer team can use a third reader on three-policy tasks and then spends more on sharing evidence with both peers. Across this task mix, expanding the team yielded no overall time or work savings.

<a id="tab-18-5"></a>

**Table 18.5** Per-task results, expressed as work units / virtual ticks. Applicable policies and answers are fixed.

| Task | Policy set | Expected business judgment | Single agent | Supervisor plus two members | Peer-to-peer |
| --- | --- | --- | ---: | ---: | ---: |
| T01 | P01 | eligible | 18/18 | 26/26 | 28/28 |
| T02 | P02 | eligible | 20/20 | 28/28 | 30/30 |
| T03 | P03 | ineligible | 22/22 | 30/30 | 32/32 |
| T04 | P04 | needs_approval | 24/24 | 32/32 | 34/34 |
| T05 | P01, P03 | ineligible | 28/28 | 38/31 | 40/31 |
| T06 | P02, P03 | eligible | 30/30 | 40/31 | 42/31 |
| T07 | P01, P04 | needs_approval | 30/30 | 40/33 | 42/33 |
| T08 | P02, P04 | ineligible | 32/32 | 42/33 | 44/33 |
| T09 | P01, P03, P04 | eligible | 40/40 | 52/39 | 54/34 |
| T10 | P02, P03, P05 | eligible | 44/44 | 56/43 | 58/36 |
| T11 | P01, P05, P06 | ineligible | 48/48 | 60/43 | 62/38 |
| T12 | P04, P05, P06 | needs_approval | 54/54 | 66/49 | 68/38 |

### 18.5.5 When the single agent costs less

T01 checks whether 280 exceeds the P01 limit of 500. The single agent spends 6 units reading and 12 on the common tail, for 18 units of work and 18 ticks. The supervisor design adds setup, assignment, reporting, and two role handoffs, reaching 26. The peers announce the task to two members and share evidence, reaching 28. Only one read is available, so every added stage is overhead.

Here the single agent already has the required sources and permissions, and the task fits its context. Keep T01 in the comparison because it represents a task that favors the single agent. Adding policies would change the task being compared.

T12 illustrates a different trade-off. The reads take 12, 14, and 16 ticks, totaling 42 units of read work. The single agent finishes in 54 ticks. The supervisor overlaps work on two members and finishes in 49, at a cost of 66 units. Peer scheduling assigns one read per member and finishes in 38 at a cost of 68 units. For strict deadlines, 14 extra work units may be worth saving 16 ticks. Resource minimization favors the single agent.

The two-source group remains slower with teams under these schedules because setup and handoffs cost more time than parallel reads save. The three-source group benefits from parallel work under the chosen read durations, resource assignments, and sharing rules. These details determine where the trade-off changes.

For another single-agent schedule for T12, give the agent three independent read-only slots. All three reads start together and finish by tick 16. The serial tail adds 4 + 3 + 4 + 1 ticks, yielding delivery at tick 28 with the same 54 work units. A real system would also need to check tool quotas and integration cost. The team measurements correspond to the schedules in the table.

### 18.5.6 Injecting organizational faults

The fault study uses T12 with the supervisor-led design and introduces three faults in separate runs: a member that never returns, recursive delegation, and a missing accountable role. It checks rejection of invalid work, settlement of started work, and accountability for the root task.

Table 18.6 shows consumed work and elapsed time by the stage that rejected or stopped execution.

<a id="tab-18-6"></a>

**Table 18.6** Fault injection outcomes. Escalation is bounded failure handling and is excluded from normal task successes.

| Fault | Trigger and check | Terminal state | Work units / ticks | Accountability and budget evidence |
| --- | --- | --- | ---: | --- |
| Member fails to return | First nonsupervisor read starts and has no result within 20 ticks | escalated | 34/25 | Supervisor escalates. No closure event occurs. Every admitted stage is settled and outstanding reservations reach 0 |
| Recursive delegation | Request depth 3 under a limit of 2 | escalated | 2/2 | Invalid subtask never starts. Only escalation costs are incurred. The supervisor remains accountable |
| Missing closer | Root task has no accountable role | rejected | 0/0 | Rejected before work starts. Every admitted task still has an owner |

When a member fails to return, the program retains completed policy evidence and events, stops downstream judgment, drafting, and closure, and records `member_timeout`. Required evidence remains missing, so the program withholds a success answer. It charges the full admitted read cost and escalates using 2 units of the recovery reserve. The 34 units of work accumulate over parallel stages along a 25-tick elapsed path.

The recursive fault is rejected at subtask creation, before any new work can start. Missing accountability fails even earlier, at root-task admission. Checking ownership there prevents any role from starting work on an unowned task.

Each fault tests a separate boundary: stop dependent stages after a timeout, reject creation at excessive depth, and reject admission without an owner.

### 18.5.7 Concurrent resources and the benefit of specialization

Over the task order of Table 18.5, the peers take 40 extra ticks on the four single-source tasks, 8 extra on the two-source group, and 40 fewer on the three-source group. The last group's gain offsets the first group's overhead. The batch still takes 8 ticks longer than the serial single agent. Here, batch time adds the individual task latencies. Concurrent root tasks can contend for read slots and verifiers, so throughput would depend on arrival order and queue delays.

The three-slot schedule for T12 follows directly from the dependencies and is outside Table 18.4. If the roles have the same read permissions and the three reads share no rate limit, raising single-agent concurrency can eliminate this waiting. If the sources must be read in isolated permission domains, the three-slot design becomes infeasible. Compare only designs that satisfy the required isolation.

If read waiting is the bottleneck, compare single-agent and team concurrency first. If verification or material permissions are the bottleneck, revise the division of work. Keep inputs, budget ceilings, and acceptance criteria fixed across comparisons.

## Chapter summary

Roles assign deliverables, topology determines how tasks and evidence move, and allocation decides who accepts work. Start with a capable single agent, then test whether a team can address constraints on waiting, permissions, or context. Measure work and latency separately. Maintain a clearly identified closer for the root task even if one part of the work fails.

## References

The sources below support the concepts, organizational mechanisms, and implementations discussed in the chapter. The worked data come from an internal simulation of original tasks. Online sources were verified on 2026-11-04.

<a id="fn:r01"></a>
<a id="ref-18-1"></a>

[1] Shoham, Y. & Leyton-Brown, K. *Multiagent Systems: Algorithmic, Game-Theoretic, and Logical Foundations*. Cambridge University Press (2009). The authors' page links to an authorized electronic edition. [Book site](https://www.masfoundations.org/)

<a id="fn:r02"></a>
<a id="ref-18-2"></a>

[2] Horling, B. & Lesser, V. A survey of multi-agent organizational paradigms. *The Knowledge Engineering Review* **19**(4), 281–316 (2004 issue, published online in 2005). [doi:10.1017/S0269888905000317](https://doi.org/10.1017/S0269888905000317)

<a id="fn:r03"></a>
<a id="ref-18-3"></a>

[3] Smith, R. G. The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver. *IEEE Transactions on Computers* **C-29**(12), 1104–1113 (1980). [doi:10.1109/TC.1980.1675516](https://doi.org/10.1109/TC.1980.1675516)

<a id="fn:r04"></a>
<a id="ref-18-4"></a>

[4] Malone, T. W. & Crowston, K. The interdisciplinary study of coordination. *ACM Computing Surveys* **26**(1), 87–119 (1994). [doi:10.1145/174666.174668](https://doi.org/10.1145/174666.174668)

<a id="fn:r05"></a>
<a id="ref-18-5"></a>

[5] Wu, Q., Bansal, G., Zhang, J. et al. AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation. *arXiv* 2308.08155v2 (2023). The discussion refers to this version of the paper. [Original preprint](https://arxiv.org/abs/2308.08155v2)

<a id="fn:r06"></a>
<a id="ref-18-6"></a>

[6] Hong, S., Zhuge, M., Chen, J. et al. MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework. *International Conference on Learning Representations* (2024). [ICLR proceedings](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6507b115562bb0a305f1958ccc87355a-Abstract-Conference.html)

<a id="fn:r07"></a>
<a id="ref-18-7"></a>

[7] Cemri, M., Pan, M. Z., Yang, S. et al. Why Do Multi-Agent LLM Systems Fail? *Advances in Neural Information Processing Systems* **38**, Datasets and Benchmarks Track (2025). [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html)

<a id="fn:r08"></a>
<a id="ref-18-8"></a>

[8] Anthropic. How we built our multi-agent research system. Engineering report, 2025-06-13, describing one implementation and its results. [Official report](https://www.anthropic.com/research/multi-agent-research-system)

<a id="fn:r09"></a>
<a id="ref-18-9"></a>

[9] Microsoft. Application Stack. *AutoGen Core* development documentation. Accessed on 2026-11-04. This development page may change. The example does not need an AutoGen installation. [Official documentation](https://microsoft.github.io/autogen/dev/user-guide/core-user-guide/core-concepts/application-stack.html)
