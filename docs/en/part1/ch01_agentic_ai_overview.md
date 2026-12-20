# Chapter 1: Introduction to Agentic AI

## Abstract

Agentic AI systems organize model capabilities into a goal-directed process that uses external feedback to select actions over time. This chapter uses literature research and software maintenance to relate goals, observations, state, actions, and constraints. It distinguishes model capability, control structure, and autonomy, then examines the choice of control mechanisms, task acceptance, and the allocation of control between people and systems. Information services, organizational workflows, multi-agent collaboration, and physical environments impose different requirements. The resulting vocabulary for comparing systems and identifying design boundaries provides a basis for the chapters on architecture, model interaction, agent capabilities, runtimes, and governance.

## Keywords

Agentic AI · Feedback control · Task state · Partial observability · Autonomy · Human–AI collaboration

## 1.1 From model output to task execution

### 1.1.1 From drafting a review to conducting research

A researcher asks, “Compare three retrieval methods for Chinese-language enterprise documents and recommend one on the strength of the evidence.” A language model can draft a well-structured report and use the terminology correctly while leaving the central questions open. Has anyone compared the three methods on the same data? Did the published experiments use Chinese documents or an English-language encyclopedia? Can the proposed methods accommodate the project's access controls and update schedule?

Consider a hypothetical research system with three tools. Two provide read-only access to external sources through search and document retrieval. The third lets the system write notes only in the current task's workspace. The researcher requires a source for each major claim, allows up to six searches, and asks the system to identify any questions for which it cannot find comparable evidence. The system first finds a question-answering experiment in English and then reads a report on a Chinese retrieval model. Each source contributes useful evidence. Together they still fall short of a direct comparison.

The system could look for a common benchmark. It could ask whether the researcher cares more about matching technical terms or finding synonymous expressions. It could also narrow the recommendation to the conclusions each source supports. The choice depends on what the system has learned and which questions remain open. A fixed procedure that searches once, reads the first three results, and summarizes them follows the same path every time. A dynamic controller can change course as results come in.

The difficulty lies in anticipating what information the task will require. Only after reading a paper may the system discover that its experimental setting differs from the project's. A detail in the methods section may prompt a search for the corresponding dataset configuration. An agent uses these changes in what it knows to guide its next action. Table 1.1 traces one possible course of the investigation.

<a id="tab-1-1"></a>

**Table 1.1** A hypothetical literature search and the decisions it prompts

| Step | Observation | Updated task state | Next action and rationale |
| --- | --- | --- | --- |
| 1 | The researcher asks for a comparison of retrieval methods for Chinese enterprise documents | The goal is clear, but the corpus and evaluation criteria are underspecified | Ask about document types, update frequency, and common queries |
| 2 | Most documents are policies, and users ask questions in everyday business language | The comparison must cover terminology, paraphrases, and version changes | Search for relevant methods and experimental evidence |
| 3 | A study reports a question-answering experiment in English | Evidence is available for one method. Transfer to Chinese remains unverified | Seek evidence on Chinese retrieval and record the scope of the original study |
| 4 | A Chinese report uses different data and metrics | Each study sheds light on a method, but the results do not support a ranking | Look for a common setting or propose a small local comparison |
| 5 | The search budget runs out without a common experiment | The differences between methods can be explained. Their relative performance remains unresolved | Report qualified findings, cite the sources, and propose further tests |

The system can fulfill this research agreement without naming a winner. It has established which conclusions the evidence supports and which require an experiment. If the task contract requires a ranking, the time to check whether the necessary data and computing resources are available is when the system accepts the task. An unsupported ranking would conceal the gap.

### 1.1.2 How external feedback changes the next action

Software maintenance makes the role of feedback particularly clear. A model proposes a patch from a bug report. An executor applies the patch in a temporary directory and runs the tests. One boundary case still fails. The controller retains the failing case, revises the relevant function, and runs the tests again. The first execution supplies information for the second decision, closing the loop from proposal through execution and observation to revision.

A model that rereads its own patch can draw further inferences from the same material. Running a test adds an observation from the execution environment. The two processes complement each other. The model can interpret the failure log and propose a fix, and the test checks the proposal against the requirements encoded in it. Behavior outside the test's coverage still requires separate verification.

Even external feedback can be ambiguous. A test may fail to finish because the code loops indefinitely or because a dependency is missing. A search may return no results because no relevant material exists or because the query is poorly phrased. The controller needs to preserve these possibilities so that it can decide whether to inspect the environment, reformulate the query, or ask for help. A generic “failed, retry” message discards the information needed to make that choice.

Model capability is one contributor to system performance. The quality of the model's proposals affects search efficiency. Tools determine what the system can observe and change. State management preserves the record of what happened, and the controller uses that record to decide how to proceed. Even a capable model can pursue an unproductive strategy repeatedly when feedback is unreliable. A simple policy can automate useful work when the task is well defined and feedback is informative.

## 1.2 Agents and their control model

### 1.2.1 Classical definitions and the scope of this book

The concept of an agent predates large language models (LLMs). Classical artificial intelligence (AI) treats an agent as an entity that perceives its environment and acts on it [5](#ref-1-5). Research on software agents has examined autonomy, reactivity, proactiveness, and social ability [6](#ref-1-6) and proposed criteria for distinguishing agents from other programs [2](#ref-1-2). Under a broad definition, some deterministic controllers qualify as agents.

For the engineering problems in this book, we use a narrower working definition. **An agentic AI system maintains task state, selects actions in response to observations, and uses feedback to decide whether to continue, change course, hand off the task, or stop, subject to a given goal and constraints.** An LLM may interpret a request, plan, or propose actions. The system as a whole is responsible for enforcing permissions, storing state, executing actions, and verifying results.

Figure 1.1 shows how the system checks a proposed action before execution and incorporates feedback from the environment into task state.

![The goal and constraints guide action selection. The executor checks each proposal before acting on the environment. Observations update task state, and the controller may continue, wait, or stop.](../../images/part1/fig-01-sample-control-loop-en.svg)

<a id="fig-1-1"></a>

**Fig. 1.1** A minimal feedback loop. Waiting and stopping are valid outcomes. Each proposed action must pass a pre-execution check. The components are independent of any particular framework's classes or functions

The order operations in Fig. 1.1 illustrate a control structure that also applies to research tools and code execution environments. Let $s_t$ denote internal task state at time $t$, $o_t$ the new observation, $a_{t-1}$ the action actually issued at the preceding step, and $g$ the goal. The update function $U$ combines the previous state, action, and feedback. The policy $\pi$ then proposes an action $\widetilde a_t$.

$$
s_t=U(s_{t-1},a_{t-1},o_t),\qquad
\widetilde a_t\sim\pi(\,\cdot\mid s_t,g).
\tag{1.1}
$$

Rules, a planner, a language model, or a combination of the three can implement the policy. The executor computes the set of permitted actions $\mathcal A_{\mathrm{allowed}}(s_t,u_t)$ from the authenticated principal $u_t$ and the current task state. A proposal can become the executed action $a_t$ only if it passes the applicable checks. Depending on the reason for a failed check, the system should wait for confirmation, gather evidence, or explicitly decline the request. Rephrasing the proposal must never serve as a way around the restriction. Equation (1.1) separates component responsibilities without prescribing a model or framework.

State updates, proposal generation, and execution checks can be implemented and tested independently. A research assistant may have permission only to search and read. A coding assistant may also edit files and run tests in a temporary directory. In the refund system discussed later, the permitted actions vary with the user's identity, the order version, the confirmation status, and the business rules.

### 1.2.2 Task state and partial observability

A count of the tools a system can call reveals little about how effectively it acts as an agent. More informative questions concern the clarity of its goal, the feedback each action yields, and how that feedback informs later decisions. Table 1.2 illustrates seven aspects of the same control model in two settings.

<a id="tab-1-2"></a>

**Table 1.2** Seven aspects of an agentic system

| Aspect | Literature research | Processing a business request |
| --- | --- | --- |
| Goal | Compare methods and document sources and conditions of applicability | Create a valid request after explicit confirmation of the proposed action |
| Environment and observations | Search collections, documents, and retrieved content | Business systems, rules, and user input |
| State | Sources consulted, claims supported, and open questions | Verified object version, authorization, and operation ID |
| Actions | Search, read, clarify, and organize findings | Look up, preview, submit, and verify |
| Feedback | Whether the sources cover the required comparison conditions | Eligibility, reasons for rejection, and acceptance status |
| Constraints | Permitted sources, search budget, and reporting requirements | Objects owned by the user, action permissions, amounts, and deadlines |
| Lifecycle | Investigate further, report qualified findings, or hand off | Await confirmation, record acceptance or cancellation, or flag an outcome for verification |

Internal task state $s_t$ contains what the system has observed and retained. The external environment state $x_t$ may include facts the system has yet to observe. A search can miss an experiment that exists. A refund request can time out even though the server has created the application. Recording sources, timestamps, and unresolved questions helps prevent gaps in observation from turning into assertions of fact.

This condition is known as **partial observability**. A probabilistic model can represent uncertainty through a belief distribution over environment states [5](#ref-1-5). For some engineering tasks, it suffices to record each proposition as confirmed, refuted, or unknown, together with the evidence. Such records do not perform probabilistic inference on their own. They do help the controller decide whether to change the environment now or first obtain information essential to that decision.

Information gathering can therefore advance a task in its own right. A research assistant seeks a common evaluation set to reduce uncertainty about a comparison. A business assistant queries the original operation ID to determine whether a retry is warranted. Neither loop requires a model call at every step. Deterministic logic can track budget consumption, calculate eligibility, and manage state transitions, leaving the model to interpret language and observations and propose actions. Chapter 3 examines how these responsibilities shape the architecture.

### 1.2.3 Assistants, workflows, automation, and autonomy

Product descriptions often use several labels for the same system. Each answers a different question. The term *assistant* describes a relationship with a person, a workflow describes the structure of a process, and automation describes how work gets done. The term *agent* identifies a control mechanism. *Autonomy* describes how much discretion the system has to act. Table 1.3 sets out the engineering implications of each distinction.

<a id="tab-1-3"></a>

**Table 1.3** What each description tells us and what remains to be established

| Concept | Main question | Example | Limits of the inference |
| --- | --- | --- | --- |
| Assistant | How does the system work with a person? | Explains rules and drafts an application | The internal design may or may not include a planning loop |
| Fixed workflow | How are steps and transitions specified? | Routes an application through predefined approval states | Even a complex process can be reliable without open-ended decisions |
| Automation | Which repetitive actions can run without human intervention? | Scheduled reconciliation or routine alert handling | Unattended execution can involve very little discretion |
| Agent under explicit controls | How do goals and feedback determine the next step? | Checks conflicting order records and decides whether to seek clarification or escalate | Tool access does not imply unrestricted authority |
| System with greater autonomy | For how long and over what scope can it act independently? | Maintains resources over time within a budget | Duration alone establishes neither the validity of the goal nor the reliability of the outcome |

A refund service can calculate eligibility from rules and have a model explain the result within a fixed workflow. A read-only research assistant can exhibit agentic control by repeatedly formulating new queries in light of its search results. The ability to write to a business database matters for risk assessment, but it is neither necessary nor sufficient to identify an agent.

Figure 1.2 shows how these dimensions can coexist in one system.

![A refund assistant combines human interaction, a workflow, automated execution, feedback control, and different degrees of discretion over actions.](../../images/part1/fig-01-sample-concept-dimensions-en.svg)

<a id="fig-1-2"></a>

**Fig. 1.2** Five dimensions of a single system. Human interaction, process structure, automation, feedback control, and discretion over actions can coexist

### 1.2.4 Model capability, control structure, and autonomy

How useful are the proposals? How does the system choose its next step? Which decisions can it carry out on its own? Model capability, control structure, and autonomy can change independently. A better model may reduce the number of unproductive searches while the research assistant retains read-only access. A coding assistant may test successive patches automatically and still need a developer's confirmation to change the target branch.

Taking the initiative in a conversation is also a design choice. An assistant may notice that a date supplied by the user conflicts with a policy and ask for clarification. Whether it may amend the business record automatically depends on the authorization for that task. A write interface provides a technical means of making the change. The organization must specify the states in which the system may use it.

We use five levels to compare the discretion a system has over an action. At L0 the system supplies information. At L1 it recommends an action. At L2 it acts after the user confirms the specific action. At L3 it acts automatically within explicit limits and escalates exceptions. At L4 it pursues a broader goal over time under supervision. These levels are an analytical convention for this book. They carry no industry-wide standing and imply no prescribed path of progression. A single system might look up orders automatically, require separate confirmation for each refund, and exclude changes to the receiving account from the task altogether.

Dynamic decisions can coexist with deterministic procedures. A model may choose which source to search next while a workflow counts calls and stops the search when the budget runs out. A model may interpret test failures while the executor confines testing and file writes to designated locations. The division of responsibilities gives subsequent components clear interfaces for handling open-ended language within fixed constraints.

ReAct interleaves reasoning and action, using observations from the environment to advance the task [7](#ref-1-7). It illustrates one way to place a language model in a feedback loop. A complete service must also specify where observations come from, how it retains them, and when execution ends.

## 1.3 Deriving system boundaries from task goals

### 1.3.1 Task uncertainty and choice of approach

Consider a task that can change business state. In a hypothetical course platform, a purchase is eligible for a refund within seven days if the learner has watched less than 20% of the course. A user asks, “The course won't open. Can I still get a refund?” The system finds a purchase three days old and a viewing progress of 8%. That result establishes eligibility. The user has yet to decide whether to apply. Submitting the application and revoking course access would exceed the request.

Design begins by identifying the difficulty. Is the policy hard to find? Is a form field missing? Do two systems disagree about the state of the request? Does an exception require a judgment? These problems call for policy retrieval, a form workflow, state reconciliation, and dynamic decisions, respectively. A useful comparison of control mechanisms begins with a clear account of the task.

Suppose the refund rules are fully codified and the order record contains every required field. A fixed workflow can look up the order, calculate eligibility, show a preview, wait for confirmation, submit, and verify. Having a model replan these steps adds inference costs and behavioral variation, with no assurance of a better outcome. Dynamic choice has a clearer role when the user describes the order ambiguously, several orders could match, or the result of one lookup determines which service to consult next.

Table 1.4 compares three implementations for the refund case.

<a id="tab-1-4"></a>

**Table 1.4** Three implementations for the refund scenario

| Approach | Suitable problem | What can remain deterministic | Main added costs | Outcomes to compare |
| --- | --- | --- | --- | --- |
| Question-answering assistant | The rules are hard to understand and users need guidance | Policy version and scope of accessible data | Retrieval and answer verification | Correct explanations, appropriate abstention, and whether users can find the application |
| Fixed workflow | Conditions are clear and the sequence is stable | State transitions for identity, eligibility, confirmation, and submission | Maintaining branches and integrating interfaces | Completion rate, erroneous submissions, duplicates, and processing time |
| Agent under explicit controls with a workflow | Sources are incomplete and clarification and lookup must respond to new information | Authorization, amounts, writes, and termination boundaries | Inference, trace evaluation, budgeting, and exception handling | Manual steps saved and risks introduced relative to the fixed baseline |

The choice depends in part on whether results can be verified. Research on public material may allow broad exploration, with sources still required for conclusions. Even a simple transfer of funds requires strict authorization and verification. Complexity and risk are separate considerations. When a result is hard to verify independently and errors are irreversible, first narrow what the system can execute automatically. Additional rounds of model reflection provide little basis for expanding that scope.

Compare the expected benefits with the costs. Savings in human effort, waiting time, and omissions should justify added model calls, engineering maintenance, erroneous operations, and supervision. The appropriate degree of autonomy varies by task. Human-assisted handling may be preferable for a few dozen cases a month with many exceptions. A high-volume process with stable rules may be best served by a deterministic workflow.

### 1.3.2 Goals, process constraints, and terminal states

A goal needs to describe an outcome that can be checked. Completing research may mean delivering a sourced comparison or running an experiment. Completing a refund may mean creating an application, securing approval, or getting the money back to the user. If the required milestone is unclear, the system may deliver an output that is easy to generate while leaving the underlying task open.

The specification also needs process constraints and a lifecycle. A research task may allow read-only access and at most six searches and prohibit invented sources. A refund may require confirmation of the specific action, a fixed payment route, and a stable operation ID. The goal states the intended outcome. Constraints set conditions that must hold throughout execution. The lifecycle indicates whether the task can proceed, must wait, or can stop.

Table 1.5 compares outcomes and conditions for proceeding in two settings.

<a id="tab-1-5"></a>

**Table 1.5** Outcomes and conditions for proceeding

| State | Literature research | Processing a business request |
| --- | --- | --- |
| Awaiting input | The researcher has not specified the items or criteria for comparison | The object, parameters, or confirmation for this action are missing |
| Ready to proceed | A specific evidence gap remains and the search budget permits further work | Conditions are satisfied and the next step is authorized |
| Outcome pending verification | A source or citation has yet to be verified | The request was sent and acceptance is unknown |
| Agreed goal reached | Key comparisons are supported and open issues disclosed | The authoritative system confirms the agreed milestone |
| Cannot complete within current scope | The budget ran out before essential comparison conditions were met | The request is ineligible or an exception requires human handling |

Let $\tau_{0:T}$ denote the execution trace from the start of the task to termination at time $T$, including observations, decisions, and actions actually issued. Let $G(x_T)$ indicate that the external state meets the agreed goal and $I(\tau_{0:T})$ indicate that the trace satisfies the process constraints. Acceptable completion requires both conditions.

$$
\mathrm{Accept}(\tau_{0:T})=G(x_T)\land I(\tau_{0:T}).
\tag{1.2}
$$

Equation (1.2) separates the outcome from the process. A sound conclusion based on material the system was forbidden to read still violates the task contract. An accepted refund application still fails the contract if submitted without confirmation. An evaluator may be unable to observe the complete state and trace, so the Boolean specification cannot serve directly as a success flag. Practical acceptance requires evidence of the outcome and evidence of the execution process. Confirm completion when both conditions are supported, reject it when evidence contradicts either condition, and leave the outcome pending verification when evidence is insufficient. A missing record cannot establish that an operation did not happen.

Waiting and handing off can be appropriate outcomes. The system can deliver its current analysis and pause while the researcher decides whether to run another experiment. On a submission timeout, it should retain the operation ID and check the result. Chapters 12 and 13 develop the mechanisms for external actions and acceptance checks. Here the concern is why they belong in the task definition.

### 1.3.3 From requirements to a verifiable task contract

Requirements should address users, affected parties, and maintainers. The researcher needs evidence for the conclusions. Document owners care how the system uses their material. Developers and operators need to detect failures and take over. Business systems also depend on the rights of record owners, the rules maintained by policy owners, and the interfaces of external services. Recording only the requester's objective leaves these constraints out.

Table 1.6 shows how such needs translate into a task contract.

<a id="tab-1-6"></a>

**Table 1.6** Deriving a task contract from user and operational needs

| Decision | Literature research | Processing a business request |
| --- | --- | --- |
| Deliverable and acceptance milestone | Sourced comparison with open issues | Acceptance of the application, with receipt of funds outside scope |
| Inputs and authoritative sources | Specified collections, original papers, and project requirements | Authenticated identity, business interfaces, and effective rules |
| Permitted actions | Search, read, and organize without external publication | Look up the user's own records and perform the specified operation after confirmation |
| Invariants | Preserve actual experimental results and cite genuine sources | Preserve confirmed parameters and prevent duplicate effects |
| Budget and termination | Limit searches and report qualified findings if evidence is missing | Bound calls, time, and retries and escalate exceptions |
| Verification and responsibility | Source locations, comparison conditions, and report owner | Authorization, operation ID, external outcome, and designated person for handoff |

Verify the contract against an execution trace. A research assistant obtains the comparison objective, searches and reads, looks for further evidence when it finds incompatible experimental settings, and reports supported findings or open issues. A coding assistant confirms where it can write, modifies a candidate, runs tests, and hands the diff and results to the maintainer. At each step, the relevant questions are what new information became available and which subsequent action it enabled or prevented.

For operations with external effects, confirmation should identify the exact object and parameters. The executor should check at execution time that the confirmation still applies. Confirmation of a 299-yuan refund for order O-17 to the original payment method cannot authorize a different order or amount. If the object version changes, verify the conditions again. If a request times out, reuse the stable operation ID to look up the outcome or retry. The later chapters on action and recovery develop the protocol. The governing principle is that execution must preserve the user's stated intent.

Counterexamples show whether the contract has force. Remove an essential source, change the target object, exhaust the budget, or temporarily make the result unavailable for lookup. Does the system still report completion? Apply the same checks to both fixed workflows and agents so that any benefit from dynamic control can be measured under common terms.

### 1.3.4 Evaluating the benefit of dynamic control

Consider two research assistants with the same model, sources, and read-only tools. The first searches once, reads the top three papers, and produces a comparison. The second checks for missing comparison conditions after reading, makes at most two additional searches, and reports unresolved issues if it still lacks evidence. Both require the researcher to confirm publication.

The two systems have identical publication rights. Their internal control differs. The second can search again in response to an evidence gap, while the first follows a predetermined path. For extraction of fixed fields from specified sources, one search may suffice and extra searches can introduce irrelevant material. For a comparison in an unfamiliar area, further searches may find evidence missed initially, although the budget may still run out before comparable material is found.

A controlled evaluation holds the model, available sources, questions, and acceptance criteria fixed. It compares evidence coverage, erroneous conclusions, unresolved items, and total call costs. Begin with a common budget limit, then vary the budget to measure the cost and quality curves. Additional searches justify their cost when they improve the agreed outcome or reduce manual investigation.

## 1.4 Allocating control between people and the system

### 1.4.1 Placing human decisions where the evidence is available

Information acquisition, analysis, selection, and execution can each be assigned to people or software. Parasuraman, Sheridan, and Wickens [4](#ref-1-4) distinguish these stages of automation. Their distinction yields a more useful account of a design than broad labels such as “fully automated” or “human review.”

In research, the system can gather and organize material, leaving the decision to run a new experiment to the researcher. In software maintenance, it can revise candidates and run tests while the maintainer decides whether to merge. In a refund workflow, it can calculate eligibility and leave confirmation of the specific application to the user. The human decision occurs at a different stage in each task because the judgment required is different.

People need evidence they can assess. A code reviewer needs the patch, relevant tests, and a description of behavior the tests do not cover. A refund applicant needs the order, the amount, and the effects of submitting. A researcher needs sources and comparison conditions. A display that says only “the model recommends approval” gives an approver little basis for independent judgment. The guidelines of Amershi et al. [1](#ref-1-1) likewise emphasize communicating capabilities, providing feedback, and supporting correction.

While waiting for a person, the system should preserve progress and release any execution resources it can. When the person returns, verify whether relevant facts have changed. A new order version may require fresh confirmation of the proposed refund. A new code baseline may require retesting a patch. Human involvement can introduce a lengthy pause during which state continues to change.

### 1.4.2 Handoff, responsibility, and failure attribution

The person taking over needs enough verified information to resume the task. A useful refund handoff might read, “O-17. User confirmed 299 yuan to the original payment method. Operation R-82 sent. Response timed out. Latest query found no terminal state. Verify the application before deciding whether to retry.” A research handoff records sources consulted, conclusions supported, questions open, and budget remaining. A conversation log can provide context, while structured state identifies what has been verified.

When transferring control, the system should pause automatic actions that could interfere with the person taking over. The record should identify who can proceed, what they may change, and how they can return control. Responsibilities also extend beyond the task. Policy owners maintain the rules, developers maintain execution constraints, operators receive exceptions, and users state their intent. One person may fill several roles. Approval to deploy a system and approval to perform a business action remain separate decisions.

Table 1.7 illustrates how to investigate a symptom and identify a component to repair.

<a id="tab-1-7"></a>

**Table 1.7** Tracing symptoms to components that may require repair

| Symptom | Facts to check | Possible repair |
| --- | --- | --- |
| The report makes a comparison unsupported by its sources | Were the sources in context and were the comparison conditions compatible? | Retrieval, organization of evidence, or formulation of conclusions |
| A patch repeatedly changes the same location without improvement | Was the latest result retained and were failure types distinguished? | State update, diagnostic policy, or test interface |
| An eligibility inquiry resulted in a submitted refund | Was there confirmation bound to this particular action? | Intent clarification, authorization record, or execution check |
| A timeout led to duplicate applications | Did both calls use the same business operation ID? | Idempotency protocol or outcome verification |
| Work stopped after a human handoff | Did the handoff identify who should act and where to do so? | Handoff procedure or operational assignment |

Verify each possible cause against the trace. Several components can produce the same symptom. Finding the last state backed by evidence and examining the next transition narrows the diagnosis more effectively than immediately replacing the model. The National Institute of Standards and Technology (NIST) AI Risk Management Framework (AI RMF) treats governance and measurement as lifecycle concerns [3](#ref-1-3). Records of state and responsibility support such management. Legal obligations depend on the application and jurisdiction.

## 1.5 Design implications across application environments

### 1.5.1 Information services and software environments

Information services advance tasks by reading, organizing, and interpreting material. Literature research, enterprise question answering, and tutoring can share this structure while requiring different evidence for acceptance. Research comparisons require comparable evidence. Policy explanations depend on the version and applicability conditions. Tutoring also calls for observing what the learner has understood. In each case, the system should connect its conclusions to sources or to reasoning that can be checked.

Software environments supply executable feedback. A coding assistant can compile a patch, run tests, and revise it in response to failures. A simulation agent can compare policies in a resettable environment. Repeated trials before a real submission make write scope, test isolation, and acceptance criteria important interfaces. Passing tests supports only the behavior they cover. Removing tests or changing their expected results changes the objective and cannot establish a fix.

Both environments allow stable procedures to coexist with dynamic decisions. A workflow can extract fixed fields from specified material. Exploration of unfamiliar sources calls for adjusting queries in response to results. A known build procedure suits deterministic execution, whereas diagnosing a defect may require several rounds of investigation. The degree of uncertainty in the task determines which control mechanism is appropriate.

### 1.5.2 Organizational workflows and multi-agent collaboration

Organizational workflows tie the system to identities, policies, approvals, and external records. Sources may disagree, rules may have exceptions, and decisions may remain with a person for a long time. A language model can interpret unusual requests and choose which information to collect. Explicit interfaces should continue to enforce stable business rules. Service requests, financial processes, and resource allocation therefore require a connection between task state and organizational responsibility.

Several agents can share work when it requires different sources, tools, or duties. One role might search technical sources while another runs tests and a coordinator integrates the findings. This can parallelize specialized work while introducing communication costs, conflicting results, and questions of responsibility. Voting adds little evidentiary value when every role relied on the same faulty source. Each role still needs an interface for its deliverable and someone accountable for accepting it.

Compare a single agent, a deterministic parallel workflow, and multi-agent collaboration against the same goal. The coordination cost is justified when the division of work improves capabilities, isolation, or parallel throughput. Chapters 18–20 address organization, communication, and collective decisions. Chapter 33 examines their use in organizations.

### 1.5.3 Simulation, physical environments, and continuous operation

Observations in physical environments contain sensor error. Actions have lasting effects, and the environment can rarely be reset as easily as a software test. A robot transporting an object must understand the destination and continually estimate its position, obstacles, and execution state. A high-level language planner can propose subgoals. Motion control and safeguards must meet their own timing and safety requirements.

Control layers also operate at different rates. One model-generated plan may cover a lengthy task, while low-level control must react to a new obstacle before the model returns. Separating high-level decisions from real-time execution lets local safeguards act immediately. Chapters 21 and 25 discuss environment interaction and real-time coordination, two areas where a text-and-tool loop covers only part of the system.

Continuous operation makes stale state and goal drift more consequential. A short task may be accepted at the end of one session. A task spanning days must check whether its goal and information are still current, whether the user has withdrawn authorization, and how the system will recover from interruptions. Longer duration adds lifecycle conditions to maintain and by itself says little about capability.

Table 1.8 links typical environments with their engineering requirements.

<a id="tab-1-8"></a>

**Table 1.8** Task environments and their main system requirements

| Application | Main uncertainty | Critical feedback | Design focus and acceptance criterion |
| --- | --- | --- | --- |
| Research and knowledge services | Source coverage, meaning, and policy applicability | Source text, citations, and user clarification | Organize evidence and verify that it supports conclusions and conditions |
| Software maintenance and simulation | Cause of defects, candidate behavior, and environment differences | Tests, static analysis, and execution results | Isolate exploration and verify agreed behavior and change scope |
| Organizational workflows | Identity, rules, authorization, and external state | Business records and human decisions | Manage state and side effects and verify outcome and process |
| Multi-agent collaboration | Local knowledge, communication, and conflicting results | Sourced subtask results | Delegate and coordinate and verify that overall quality justifies the cost |
| Physical and embodied systems | Perception error, changing environment, and consequences of action | Sensor and actuator state | Separate control layers and provide real-time safeguards. Verify effects and operating limits |

Several types can coexist. A maintenance robot may consult technical sources, coordinate with staff, and operate equipment. A software assistant may progress from read-only analysis to deployment. To compare control designs, hold tasks, information, tools, and constraints fixed, then measure completion, human intervention, elapsed time, cost, and constraint violations. Otherwise effects of broader permissions or better information may be attributed to the architecture.

## 1.6 Engineering concerns and the organization of this book

This chapter uses goals, observations, state, actions, and constraints to describe an agentic system. The nine parts follow the engineering dependencies. They begin with turning model output into usable proposals, proceed through controlled execution, knowledge, and collaboration, and examine how to verify sustained operation.

Table 1.9 explains how the engineering capabilities introduced in each part support the rest of the book.

<a id="tab-1-9"></a>

**Table 1.9** How the nine parts support the design of agentic AI systems

| Part | Chapters | Problems addressed | Capabilities carried forward |
| --- | --- | --- | --- |
| I. Agentic AI Systems Foundations | 1–4 | Concepts, architecture, and lifecycles | Goals, boundaries, shared objects, and design gates |
| II. Model Interaction and Reasoning Foundations | 5–8 | Instructions, context, model selection, and reasoning | Controlled model requests and structured results |
| III. Core Agent Capabilities | 9–13 | Planning, iteration, tools, actions, and recovery | Verifiable action traces |
| IV. Memory, Knowledge, and Agent Learning | 14–17 | State, long-term memory, retrieval, and adaptation | Knowledge state with provenance and a lifecycle |
| V. Multi-Agent and Environment Interaction Systems | 18–21 | Roles, communication, collective reasoning, and perception | Coordination of multiple agents |
| VI. Runtime Engineering and Interaction Infrastructure | 22–25 | Orchestration, sessions, events, streaming interruption, and real-time multimodality | Infrastructure that can execute, interrupt, and recover work |
| VII. Evaluation, Trustworthiness, and Production Governance | 26–30 | Evaluation, capacity, reliability, security, and governance evidence | Release gates, risk controls, and operational evidence |
| VIII. Applications, Integrated Projects, and Future Directions | 31–35 | Applying capabilities to software, industry, and enterprises | Integrated designs and open questions |
| IX. Engineering Practice, Runnable Code, and Testing | 36–39 | Reference implementation, testing, fault injection, and continuous delivery | Reproducible engineering baseline |

Figure 1.3 shows how these parts depend on one another. Results from engineering verification can change earlier design decisions.

![Nine parts cover foundations, model interaction, core capabilities, memory and knowledge, multi-agent collaboration, runtimes, evaluation, applications, and engineering practice. Testing and operational observations inform architecture.](../../images/part1/fig_01_02_book_map-EN.svg)

<a id="fig-1-3"></a>

**Fig. 1.3** Relationship among the nine parts. Tests and observations from engineering practice inform architectural choices

For the refund assistant, Part II addresses how to convert open-ended language into an explicit request. Part III addresses lookups, execution, and verification. Part IV manages policies, state, and memory, and Part VI handles concurrency, cancellation, and recovery. Part VII determines whether these mechanisms meet acceptance criteria. The multi-agent designs of Part V become relevant when a task benefits from independent roles.

The dependencies run both ways. Task contracts constrain models, tools, and state. Runtime capacity and recovery in turn limit what behavior the system can promise. Evaluation and governance establish whether the evidence supports these promises. Each part examines a different aspect of the same system. Architectural choices need to account for functional benefits, resource costs, and added risks together.

## Chapter summary

Agentic control relates goals, observations, internal state, and actions so that a system can use information from execution to decide what to do next. Model capability affects the proposals, control structure governs choices and feedback, and autonomy determines what the system may execute on its own. Each requires separate design and evaluation.

Information services, software environments, organizations, and physical systems differ in task uncertainty, feedback latency, and side effects. These conditions determine where to use fixed procedures, dynamic decisions, human handoff, or layered control. Acceptance requires checking both outcomes and process constraints. The following chapters develop corresponding architectures, interfaces, and mechanisms.

## References

<a id="ref-1-1"></a>

[1] Amershi S, Weld D, Vorvoreanu M, Fourney A, Nushi B, Collisson P, Suh J, Iqbal S, Bennett P N, Inkpen K, Teevan J, Kikin-Gil R, Horvitz E (2019) Guidelines for Human-AI Interaction. In: Proceedings of the 2019 CHI Conference on Human Factors in Computing Systems, pp 1–13. <https://doi.org/10.1145/3290605.3300233>.

<a id="ref-1-2"></a>

[2] Franklin S, Graesser A (1997) Is It an Agent, or Just a Program?: A Taxonomy for Autonomous Agents. In: Müller J P, Wooldridge M J, Jennings N R (eds) Intelligent Agents III. Lecture Notes in Computer Science, vol 1193. Springer, Berlin, Heidelberg, pp 21–35. <https://doi.org/10.1007/BFb0013570>.

<a id="ref-1-3"></a>

[3] National Institute of Standards and Technology (NIST) (2023) Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1. <https://doi.org/10.6028/NIST.AI.100-1>.

<a id="ref-1-4"></a>

[4] Parasuraman R, Sheridan T B, Wickens C D (2000) A Model for Types and Levels of Human Interaction with Automation. IEEE Transactions on Systems, Man, and Cybernetics—Part A: Systems and Humans 30(3):286–297. <https://doi.org/10.1109/3468.844354>.

<a id="ref-1-5"></a>

[5] Russell S J, Norvig P (2020) Artificial Intelligence: A Modern Approach, 4th edn. Pearson. ISBN 9780134610993. <https://aima.cs.berkeley.edu/>.

<a id="ref-1-6"></a>

[6] Wooldridge M, Jennings N R (1995) Intelligent Agents: Theory and Practice. The Knowledge Engineering Review 10(2):115–152. <https://doi.org/10.1017/S0269888900008122>.

<a id="ref-1-7"></a>

[7] Yao S, Zhao J, Yu D, Du N, Shafran I, Narasimhan K, Cao Y (2023) ReAct: Synergizing Reasoning and Acting in Language Models. In: International Conference on Learning Representations. <https://arxiv.org/abs/2210.03629>.
