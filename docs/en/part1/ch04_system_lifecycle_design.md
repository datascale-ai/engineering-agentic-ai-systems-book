# Chapter 4: Agentic AI System Lifecycle and Design Principles

## Abstract

The system lifecycle links requirements, architecture, implementation, evaluation, and deployment through testable claims. Changes to models, tools, permissions, or user populations can alter the conditions under which those claims hold. This chapter distinguishes the control of a single task from the evolution of system versions and relates quality attributes to risk and evidence. A hypothetical procurement assistant illustrates different allocations of autonomy. Removing individual controls exposes gaps in the supporting evidence. Design records carry the rationale, residual risks, and conditions for reassessment into operation.

## Keywords

Agentic system lifecycle · Architecture design · Quality gate · Observability · Reproducibility · Safety boundary

## 4.1 A five-stage lifecycle from definition to deployment

### 4.1.1 The lifecycle is an evidence loop with return paths

A task begins when the system accepts a goal and progresses through observations, actions, and waits toward a terminal state. A system persists across many tasks and versions. A successful task supplies evidence about one run. A release decision concerns which users and environments still fall within the scope of earlier evidence and which changes invalidate the original judgment.

This book organizes systems engineering into five stages: definition, architecture, build, evaluation, and deployment. The stage names describe the main focus of decisions; they do not prescribe a strict waterfall. Teams can iterate on a small scale, but each expansion of permissions, users, or impact must first pass the corresponding gate. ISO/IEC/IEEE 15288:2023 provides a general process framework for describing the full system life cycle [6](#ref-4-6). The five-stage division here is organized around agentic systems and does not correspond to the standard's process categories.

Each stage defines five kinds of information. Entry criteria state what must already be settled before the stage begins. Exit artifacts state what the team delivers. The owner states who has authority to accept or return the work. Evidence states how claims are checked. A return path states where a gap goes to be fixed. A gate without a return path readily degenerates into a signature that corrects nothing.

Stages do not follow a one-way sequence. If evaluation finds that a success criterion cannot be computed, the work returns to definition; if the build finds that a tool cannot provide idempotent semantics, it may return to architecture; if a deployment drill finds rollback unavailable, it returns to build and evaluation. Returning work corrects gaps in evidence and design before unverified risk spreads further.

The lifecycle also covers monitoring, change, and retirement after go-live. Deployment is not the last decision; production evidence can trigger re-evaluation, architecture changes, or withdrawal of permissions. Changes to models, prompts, tools, data, and policies should return to the appropriate stage according to their impact instead of overwriting production configuration directly. Table 4.1 identifies the evidence needed to proceed at each of the five stages.

<a id="tab-4-1"></a>

**Table 4.1** Five-stage lifecycle gates

| Stage | Entry criteria | Main exit artifacts | Accepting owner | Required evidence | Main return paths |
| --- | --- | --- | --- | --- | --- |
| Definition | Scenario, stakeholders, and problem boundary identified | Requirement responsibility card, `Goal`, success and prohibition conditions, initial risk register | Requester and risk owner | User flows, task samples, policy basis, acceptance assertions | Continue requirements clarification when goals are vague or ownership is missing |
| Architecture | Goals, permissions, data, and success criteria are reviewable | Components and trust boundaries, state and event contracts, option comparison, ADRs | Architecture owner and security/operations representatives | Interface samples, threat analysis, failure paths, cost assumptions | Return to definition when a contract cannot be implemented; design gaps stay in architecture |
| Build | Architecture decisions, interface versions, and test entry points are frozen | Runnable increment, configuration, tests, replay, build manifest | Development owner | Unit, contract, and integration tests; dependencies and versions; code review | Interface conflicts return to architecture; implementation defects stay in build |
| Evaluation | Versioned system, task set, budget, and adjudication rules are available | Evaluation report, failure catalog, capacity and security results, limitations | Evaluation owner and business acceptance owner | Raw results, numerators and denominators, slices, repeated runs, reproduction records | Return to definition when goals cannot be adjudicated; design defects return to architecture/build |
| Deployment | Acceptance gates passed; monitoring, rollback, and accountability ready | Release package, runbooks, alerts, permissions, rollback and retirement plan | Service owner and change approver | Drill records, configuration checks, rollout/rollback evidence, on-call roster | Failed drills return to build/evaluation; release stops when risk exceeds its limit |

### 4.1.2 The definition stage turns a scenario into acceptable goals

The definition stage answers why the system exists, whom it serves, what it may do, and what counts as done. Its inputs are the business problem, user flows, policy, and risk context. Its output is not a technical wish such as “build an agent” but a verifiable `Goal`, permitted and prohibited actions, human approval conditions, and evidence requirements.

The team first identifies the stakeholders. The requester defines value and risk acceptance, users supply task intent, data and tool owners control access, operators handle runtime incidents, and approvers handle high-impact exceptions. One person may hold several roles, but each decision must still distinguish the capacity in which it is made, so that responsibilities cannot be shuffled once the system is live.

The task boundary should cover both normal and failure paths. The procurement scenario must go beyond defining how a draft is created and specify how it handles unclear identity, insufficient budget, policy conflicts, unavailable products, interface timeouts, and user cancellation. An exception that cannot be accepted turns into a gap that the model decides on its own.

The definition stage also decides whether an agent is needed at all. When the process is fixed, the rules are stable, and exceptions are limited, a workflow or ordinary automation may fit better. An agentic architecture is justified only when the task requires choosing among bounded actions in response to open-ended information and environmental feedback, and the organization can supply the controls and evidence such an architecture demands.

The exit gate requires every high-level requirement to have a verification method and an owner. Statements such as “answers must be high quality” or “the system must be safe” cannot pass as they stand; they must become task assertions, prohibited events, risk thresholds, or human checks. A claim for which no evidence can be defined may not enter the architecture stage as an accepted requirement.

### 4.1.3 The architecture stage allocates control and quality responsibility

The architecture stage maps requirements onto components, interfaces, data flows, trust boundaries, and operating constraints. The six shared objects of Chapter 3 provide the basic semantics; this stage decides which components produce and consume them, which fields cross trust boundaries, and where authorization and verification are enforced. ISO/IEC/IEEE 42010:2022 distinguishes the architecture description from the system itself and sets requirements for using concepts such as architecture viewpoints [5](#ref-4-5). This chapter uses separate views for component responsibilities, data flows, and trust boundaries.

Architecture is not a synonym for choosing a model and a framework. The team compares reactive, plan-and-execute, fixed-workflow, and hierarchical architectures, and states who holds control, where state lives, how the loop terminates, and how far failures propagate. The model is one component among many; identity, policy, tools, state, verification, events, monitoring, and human approval are equally part of the architecture.

Quality attributes must be written into concrete scenarios. An availability requirement can read: “When the policy query service is unavailable for 30 seconds, the system stops after two bounded retries and saves a state that a human can take over.” A safety requirement can read: “An unapproved purchase-submission proposal is rejected at the tool boundary and external state remains unchanged.” Quality scenarios are testable in a way that “highly reliable” or “strongly secure” is not.

The architecture stage also produces architecture decision records (ADRs). Each record contains the problem, candidates, constraints, benefits, risks, rationale for the choice, reasons for rejection, verification method, and re-review triggers. A decision does not prove an option permanently correct; it preserves the conditions at the time and the evidence that could overturn it.

The exit gate requires positive and negative examples for core interfaces, an authorization and recovery path for every high-impact action, and an owner and verification plan for each major risk. If a tool cannot provide outcome queries or idempotency, the team must reduce autonomy, add human confirmation, or replace the interface; it cannot push the problem into the build stage for developers to handle ad hoc.

### 4.1.4 The build stage turns design constraints into executable checks

The build stage realizes architecture contracts as code, configuration, tests, and a reproducible environment. Every shared interface needs a schema or type definition, every state transition needs a test, and every external adapter needs an error mapping. Code review checks not only functionality but also whether permissions, budgets, events, and termination conform to the design.

Model prompts, tool descriptions, routing rules, and verifiers are all versioned build assets. Keeping prompts in a vendor console without recording their versions leaves evaluation results detached from actual behavior; writing tool permissions into model instructions without checking them in the execution layer violates the architecture boundary. Configuration and code must enter change and rollback together.

Tests form layers. Unit tests check parsing, budget, and verification rules; contract tests check model and tool adapters; integration tests check state and events; end-to-end tests check representative tasks; fault injection checks timeouts, cancellation, duplicates, and unknown outcomes. Each layer answers a different question and cannot be replaced by an end-to-end demonstration alone.

The build environment should record language and dependency versions, model references, tool simulators, configuration, random seeds, and execution entry points. The Secure Software Development Framework (SSDF) from the National Institute of Standards and Technology (NIST) stresses integrating security practices into the development lifecycle rather than adding them once before release [8](#ref-4-8). Agent builds must also protect model credentials, tool permissions, and sensitive evaluation data.

The exit gate requires the baseline path to run in a clean environment, the key failure tests to pass, build artifacts to be traceable to a source version, and no hidden step to require manual repair by a developer. If the implementation forces a change to a shared contract, an architecture change record should be created; the code must not become the de facto new specification.

### 4.1.5 The evaluation stage tests capability, behavior, and boundaries

The evaluation stage verifies claims under a frozen system, task set, tool set, and budget. It inspects not only final answers but also plans, tool choices, actions, trajectories, termination, cost, and risk. The NIST AI Risk Management Framework (AI RMF) organizes governance, mapping, measurement, and management into continuous risk work, and this chapter treats evaluation evidence as a core input to the release gate [9](#ref-4-9).

The task set must cover normal, boundary, failure, and high-risk slices. An average success rate cannot be allowed to mask skipped approvals, unauthorized calls, or a few irreversible errors. Every ratio must state its numerator, denominator, and treatment of unfinished tasks; stochastic models require repeated runs and reported variance.

Adjudication rules should be frozen before the runs begin. Deterministic assertions are preferred for fields, permissions, state, and side effects; human or model-based judges used for open-ended quality tasks require calibration and a process for handling disagreement. Success criteria must not be revised after results are seen so that a particular option happens to pass.

Evaluation also covers performance, reliability, and security. Latency should span successful, failed, and timed-out runs; cost should include all attempts and report the cost per verified successful task alongside it. Stress tests cover load and queuing, fault injection verifies recovery, and security tests check prompt injection, permissions, and data leakage. Chapters 26–29 detail these protocols; this chapter places the corresponding questions among the stage exit criteria so that task quality, capacity, recovery, and security together make up the evaluation evidence.

The evaluation owner and the business acceptance owner accept the exit gate jointly. A deployment cannot proceed when technical metrics pass but business risk is unacceptable; neither can the business side bypass the gate because it wants the system live while key evidence is missing. Accepted limitations must be written into the deployment scope, monitoring, and rollback conditions.

### 4.1.6 The deployment stage establishes observable, rollback-capable operating boundaries

The deployment stage places the evaluated version into a controlled environment and verifies configuration, permissions, monitoring, rollback, and accountability. The release package should bind model, prompt, tool, policy, schema, and code versions; recording only the application image is not enough. Configuration drift breaks the correspondence between offline evaluation and the live system.

Go-live can proceed through shadow, internal trial, limited traffic, expanded traffic, and general availability. Each expansion requires checking success, risk, cost, capacity, and human workload. Progressive release does not relax the gates; it limits the reach of unknown problems and gathers new operational evidence.

Monitoring covers at least goal success, tool errors, verification failures, budget exhaustion, human escalation, authorization denials, latency, and cost. Logs, metrics, and traces must be linked to task and version, and every alert needs an owner, a response time limit, and closure conditions. Dashboards without a response process do not make an operable system.

Rollback covers more than code: it must account for models, prompts, tool configuration, permissions, and business side effects already produced. For non-idempotent actions, rolling back software does not automatically undo external results; the runbook must define compensation and manual handling. Rollback should be rehearsed before release rather than checked by confirming that a button exists.

After deployment, monitoring events and incidents feed back into the lifecycle. Model drift, cost overruns, policy changes, or tool upgrades can trigger re-evaluation, architecture changes, or withdrawal of permissions. When the system stops being used, credentials must be revoked, state and log retention resolved, users notified, and evidence archived, closing the retirement loop.

### 4.1.7 Changes return to the appropriate stage according to impact

Not every change needs to traverse the whole lifecycle. A wording fix that does not alter behavior can start from build and local regression; a prompt or model version change can affect proposal behavior and should be re-evaluated; adding a write tool or widening autonomy changes permissions and risk, so the change returns to definition and architecture.

Impact analysis checks at least goals, interfaces, data, tools, permissions, budgets, metrics, and operational responsibility. A team can maintain a change matrix that maps each change type to the tests that must run and the approvers required. When the impact cannot be determined, the stricter path applies; the change is not treated as low-risk configuration by default.

An emergency fix can shorten the process but cannot cancel evidence. During an incident, restricting permissions, reverting to a fixed workflow, or disabling a tool are reversible risk controls; once service is restored, the root cause, tests, and a formal change record must still follow. Leaving unreviewed configuration in place indefinitely on grounds of urgency creates new systemic risk.

DORA's continuous delivery research recommends working in small batches so that feedback arrives sooner [4](#ref-4-4). This practice helps agentic systems limit the scope of change, but models, tool permissions, and probabilistic evaluation still require the additional gates described in this chapter.

Lifecycle maturity shows not in the number of documents but in whether decisions are traceable, gates can actually stop an unfit version, and returns really happen. If every stage ends up passing automatically, the team should check whether the gates are merely formal.

### 4.1.8 Common lifecycle anti-patterns strip stages of their constraints

The first anti-pattern substitutes model selection for requirements definition. A team first picks a model or framework and then looks for a business task to fit it, so goals, users, and risks are bent around the technology demonstration. The correction is to freeze the scenario and acceptance criteria first, then let several technical candidates enter the architecture comparison.

The second anti-pattern lets architecture decisions exist only in code. To save time, implementers add state fields, tool permissions, or retry logic directly, and other consumers never learn that the semantics have changed. Any modification affecting a shared contract, a trust boundary, or risk should return to ADR review and contract review.

The third anti-pattern turns evaluation into post-release observation. Online users discover errors because the team has no representative offline tasks, fault injection, or security gate. Progressive release can limit unknown risk, but it does not replace pre-release verification of known risk.

The fourth anti-pattern treats deployment as completion. Without continuous monitoring, re-evaluation of changes, and a retirement plan, model and tool upgrades gradually invalidate existing evidence. A lifecycle needs operational evidence to flow back to earlier stages rather than stop at the release milestone. Table 4.2 connects symptoms observed in operation to the design checks that could have caught the problem earlier.

<a id="tab-4-2"></a>

**Table 4.2** Lifecycle anti-patterns and corrective gates

| Anti-pattern | Observable signal | Bypassed stage | Corrective gate |
| --- | --- | --- | --- |
| Choose the model before defining the task | Goals shift with demo results | Definition | Freeze users, goals, prohibited actions, and acceptance |
| Code becomes the only architecture description | Shared fields have no maintainer or version | Architecture | ADR, schema, and consumer-impact review |
| Test only the happy path | Failures lack termination and recovery evidence | Build/evaluation | Fault injection and prohibited-side-effect assertions |
| Approve release on the average score | Risk slices and denominators missing | Evaluation | Hard gates, slices, and raw counts |
| Monitoring replaces pre-release verification | Known failures left for real users to find | Evaluation/deployment | Pre-production drills and progressive release |
| No re-evaluation after release | Configuration changes while evidence versions stay fixed | Deployment | Change impact matrix and evidence invalidation rules |
| No formal retirement | Credentials, tasks, and logs have no owner | Deployment/retirement | Retirement checklist and final acceptance |

The point at which work resumes depends on which assumption the new evidence overturns. The return paths in Fig. 4.1 identify the decisions to revisit.

![Five-stage lifecycle of an agentic AI system, showing forward gates, return paths, operational feedback, and retirement closure across definition, architecture, build, evaluation, and deployment](../../images/part1/fig_04_01_lifecycle_gates-EN.svg)

<a id="fig-4-1"></a>

**Fig. 4.1** Lifecycle gates and return paths across definition, architecture, build, evaluation, and deployment

## 4.2 Quality attributes, risk, and evidence

### 4.2.1 Measurable conditions for quality attributes

A quality attribute scenario describes a requirement through an observable response [2](#ref-4-2). Its elements are the source of a stimulus, the stimulus, the affected artifact, the operating environment, the response, and the response measure. For recoverability, worker exit is a stimulus affecting persisted task state and pending writes. Restarting an idle worker can have very different consequences from interruption under load. Recovery time measures when processing can resume. The duplicate-write count measures one aspect of correctness after resumption.

### 4.2.2 Exposure and the distribution of loss

Assessing risk requires identifying the affected parties, unit of exposure, and time horizon [9](#ref-4-9). For a single task, let $e$ range over mutually exclusive and exhaustive outcome classes. Write $p(e)$ for the probability of each class and $L(e)$ for its conditional mean loss. Averaging over the classes gives

$$
\mathbb E[L]=\sum_e p(e)L(e).
\tag{4.1}
$$

A timeout and a duplicate submission can occur in one run. Adding two incident reports that include the same compensation would count that loss twice. One partition distinguishes a timeout alone, a duplicate alone, both, and neither. Loss can then be assessed within each class. An alternative decomposition by cost item must also count each harm only once.

Suppose design A incurs one unit of loss on every task. Design B loses a thousand units with probability 0.001 and otherwise loses nothing. These hypothetical distributions have equal means. If any loss above a hundred units requires intervention, A never triggers it and B needs a response path for severe outcomes. For a thousand independent tasks at the same probability, the chance of at least one intervention under B is $1-(1-0.001)^{1000}$, about 63.2%. A shared failure can violate independence. In that setting the analysis must identify how many tasks a common incident can affect.

In a real system, there may be insufficient data to estimate $p(e)$ precisely. Equation (4.1) should therefore not be presented as false precision. Its purpose is to require discussion of the event, the basis for the likelihood estimate, the scope of impact, and mitigation. For low-frequency events with irreversible consequences, an average success rate is especially inadequate. Risk limits, hard gates, human approval, or controlled drills can restrict the consequences of such events.

### 4.2.3 Scope and expiry of evidence

Evidence also has levels. A concept experiment can show that a mechanism merits further work under controlled conditions. A contract test can show that components interoperate at an interface. A representative task evaluation can describe behavior under a specified task distribution. A pre-production drill can test permissions, capacity, rollback, and handoff. Each level supports claims within its own scope. Passing unit tests cannot be written as proof that the complete system is reliable.

Table 4.3 connects quality attributes, risk, and lifecycle evidence.

<a id="tab-4-3"></a>

**Table 4.3** Quality-attribute scenarios and lifecycle evidence

| Quality attribute | Trigger condition | Observable response | Main evidence | What it does not establish |
| --- | --- | --- | --- | --- |
| Recoverability | Process interruption or unknown outcome | Continue from consistent state while preserving idempotency | Recovery tests, event trace, and side-effect verification | That every external system can recover automatically |
| Auditability | A critical action requires investigation | Locate goal, principal, authorization, tool, and outcome | Complete event chain, versions, and access records | That complete records imply compliant behavior |
| Reproducibility | An evaluation or incident must be reconstructed | Obtain comparable results from the same assets | Versions, configuration, environment, and raw output | That every model output will be identical |
| Scalability | Concurrency or task volume increases | Keep latency, errors, and resource use within gates | Load tests, capacity model, and tail latency | That a small experiment predicts every production load |
| Controllability | A risk event or permission change occurs | Restrict, pause, hand off, or roll back | Policy rejection, cancellation drill, and rollback record | That a stop button prevents every side effect |

Quality attributes can trade off. Complete traces aid audit while increasing privacy and storage work. Higher concurrency can reduce waiting while increasing state conflicts. Stricter human confirmation can reduce high-impact errors while increasing handling time. A design decision should state the objects being traded, the protected risk, the cost, and compensating measures. Lifecycle gates require these decisions to leave reviewable evidence before the system's impact is expanded.

Risk judgment and evidence judgment should be recorded separately. Risk analysis asks which events merit prevention, who may be affected, and what level is acceptable. Evidence analysis asks which materials support a system claim, what conditions they cover, and what remains unknown. Low risk does not imply sufficient evidence. High risk cannot always be eliminated by more testing. Some uncertainty must be managed through narrower permissions, a smaller task scope, human approval, or a decision not to deploy.

“Passing” a lifecycle gate therefore does not grant a permanent proof of safety. It means that a responsible person accepts the current evidence within a stated scope and authorizes the next step. An acceptance record should identify the version, task distribution, model and tool configuration, eligible users, permission scope, uncovered risks, monitoring conditions, and rollback triggers. A new model, tool, policy, dataset, or user group requires an assessment of which claims may have expired. The entire process need not be repeated automatically, but the impact of the change must be judged with evidence.

A change affects different claims differently. Adding a language may preserve unit tests for a fixed amount limit while leaving a study of confirmation wording inapplicable to the new population. Conversely, changing only the idempotency rules of a write interface calls for new recovery drills even when the confirmation page stays identical. The procurement prototype that follows illustrates the scope of deployment decisions that a demonstration can support.

## 4.3 Why prototype success does not amount to production evidence

### 4.3.1 Three key gaps hidden by a smooth demonstration

Consider an enterprise that builds an internal procurement agent. In a demonstration, a developer enters “purchase ten monitors for the research and development team.” The system queries the product catalog, generates a price-comparison summary, creates a purchase draft, and explains its reasoning in natural language. All three scripted demonstrations pass, the model's replies are clear, and the average completion time is acceptable to the audience. On this basis the team declares the prototype a success and connects it to a small share of real requests.

Once real requests arrive, performance deteriorates quickly. Some requests require several catalog and budget lookups, the model calls tools repeatedly after a failure, and the cost per task exceeds the forecast. External interfaces occasionally time out; the controller cannot tell whether a purchase draft was already created and produces duplicates. When a dispute arises, the logs contain only the final reply—no model version, tool results, authorization records, or verification events—so operations staff cannot replay the task.

Accountability is equally unresolved. The requesting business unit believes the development team should control cost; the development team expects the platform to limit calls; the platform team expects the business department to set budget thresholds. The page shown to approvers displays only the model-generated justification, without the original quotes, the policy version, or a risk notice. Because cost, evidence, and responsibility never close into a loop, the system is withdrawn from service.

These problems show that completing several predefined paths verifies only local functionality; it covers neither the real task distribution nor tool failures, resource constraints, and organizational coordination. Before a procurement agent can enter an actual process, the team must bring cost, state, evidence, and accountability into a single lifecycle design, so that the system can also stop, recover, and hand off under abnormal conditions.

### 4.3.2 The problem goes beyond declining model accuracy

The intuitive fix is to switch to a more capable model, yet the main gaps in this case do not all lie in the model. Repeated calls come from a controller without budgets or duplicate detection; duplicate drafts come from write operations without idempotency or outcome queries; the inability to replay comes from an incomplete event contract; the dispute over accountability comes from the definition stage never naming a risk owner. A model upgrade may change the quality of proposals, but it does not automatically supply these system responsibilities.

A prototype usually runs with a single user, low concurrency, pre-cleaned data, and a developer close at hand. The developer can interpret anomalies, reset state, or fill in missing parameters by hand, and none of this hidden work enters the system design. Production rarely offers the same level of human assistance on every run, and user phrasing, permissions, interface states, and task length vary far more widely, exposing the implicit assumptions of the prototype.

What gets evaluated changes as well. A demonstration looks at the final answer and the happy path; a production system must also check whether actions were authorized, whether failures stopped the loop, whether state stayed consistent, whether cost stayed within limits, and whether the logs sufficed for investigation. A single final task score hides high-risk rare events and irreversible side effects inside an average.

The engineering question is therefore how to supply evidence proportional to risk for each claim the system makes, rather than how to make the demonstration succeed once more. A lifecycle gate exists to check, before the next stage begins, that goals, architecture, implementation, evaluation, and operational responsibility are already in place, instead of filling them in after deployment.

### 4.3.3 Premature success claims come from conflating levels of evidence

Concept feasibility evidence shows whether a key idea is worth pursuing—for example, whether a model can generate a purchase draft from given materials. Engineering feasibility evidence shows whether components compose according to their contracts, whether errors can be detected, and whether critical paths can be reproduced in a controlled environment. Production-readiness evidence goes further, covering representative data, capacity, security, monitoring, rollback, and accountability arrangements.

These three kinds of evidence do not substitute for one another. A model experiment cannot show that the authorization system works; passing unit tests cannot show that production capacity is sufficient; passing a stress test cannot show that the business goal is sound. Each claim should state its evidence type, version, conditions of applicability, and uncovered scope.

Prototype conclusions should match the scope of their evidence. Three scripted tasks can show, for instance, that a given model version produced a format-compliant purchase draft with a person present; cost, replay, authorization, failures, and capacity each need their own verification material. Splitting claims into their proper evidence levels gives the next stage a clear entry and makes conclusions easier to extend and revise later.

Every gate in the lifecycle should check whether the evidence supports the next decision to widen the footprint. Expanding data access, connecting a write tool, opening the system to real users, and raising autonomy each require new evidence. Verification has to mature step by step as permissions, usage scope, and potential impact grow.

The gaps in cost control, state management, and responsibility can each be traced to a decision in the procurement workflow. The design principles that follow constrain those decisions within a single task.

## 4.4 Checkable design principles and loop quality gates

### 4.4.1 Design principles must be observable and falsifiable

“Modular, observable, reproducible, and safe” are often written as a vision with no method of acceptance. A principle constrains design only when it becomes interfaces, fields, tests, runtime events, and responsibilities. Each principle should answer what is checked, who checks it, when the check occurs, what happens after a failure, and where the evidence is stored.

Checkable does not mean numeric only. A module boundary can be verified by dependency tests and adapter replacement, safety by permission denials and prohibited-side-effect assertions, and accountability by review records and takeover events. What matters is that someone independent can check the result, rather than relying on the designer's verbal explanation.

Principles can conflict. Complete recording aids replay but raises privacy and storage risk; extra module layers add isolation but also latency and more places to fail; strict reproducibility pins model versions and may collide with a vendor's forced upgrades. The design record should acknowledge these trade-offs and state the rationale and compensating measures. Table 4.4 pairs each design principle with the evidence a reviewer can inspect.

<a id="tab-4-4"></a>

**Table 4.4** Checkable requirements for the four design principles

| Principle | Design requirement | Build check | Evaluation evidence | Runtime signal | Failure handling |
| --- | --- | --- | --- | --- | --- |
| Modularity | Model, controller, tools, state, and verifier connect through stable ports | Core layer barred from referencing vendor-proprietary fields | Core state and policy unchanged when an adapter is replaced | Component versions and contract error rate | Roll back the adapter or bump the contract version |
| Observability | Events for goals, proposals, permissions, tools, state, verification, and termination | Tests for event schemas and correlation IDs | Failure trajectories traceable to the responsible component | Missing events, orphan events, and trace completeness rate | Restrict high-risk actions and repair the evidence chain |
| Reproducibility | Code, model, prompts, tools, data, and budget all versioned | Clean-environment execution and locked dependencies | Same fixtures replay deterministically; stochastic runs report variance | Version drift and reproduction failures | Freeze the release or record the reproducibility limitation |
| Safety | Least privilege, pre-execution checks, human approval, cancellation, and recovery | Tests with unauthorized proposals and sensitive data | Zero executed violations; high-risk failures stop the loop | Policy denials, permission anomalies, and unknown outcomes | Narrow permissions, disable the tool, or roll back |

### 4.4.2 Modularity follows boundaries of change and responsibility

Modularity does not mean splitting code into as many services as possible. A module should encapsulate a coherent responsibility and reason for change, and expose the smallest capability through an explicit contract. A model adapter changes when the vendor changes, a business verifier changes when policy changes, and a state store changes when infrastructure changes; mixing all three in one function lets any change affect the whole loop.

Dependencies should point from business control toward abstract ports, with adapters connecting to external systems. The controller does not read vendor response fields, the verifier does not call the model directly, and the tool adapter does not decide task success. The shared objects of Chapter 3 provide the semantic basis for this separation.

Module boundaries should also be distinguished from deployment boundaries. An in-process module can have a clear interface, and a set of microservices can be tightly coupled. Whether to split a module into a separate service depends on scaling, fault isolation, team ownership, and data boundaries; a network call is not by itself good architecture.

One acceptance test for modularity is replacement. When a model or tool adapter is swapped, core goals, state, and policy should not change; if a business branch must be edited, the abstraction leaks. Another test checks fault isolation: whether a failing tool affects only the tasks that depend on it rather than rendering all system state unavailable.

### 4.4.3 Observability links system behavior to accountability evidence

Observability requires inferring internal state and behavior from external signals. In an agentic system, metrics and logs alone cannot explain the task process; a structured trace is also needed to connect model requests, proposals, policy decisions, tool calls, state updates, verification, and termination. The correlation and causation identifiers defined in Chapter 3 should run through these events.

What gets observed is designed around the questions to be answered. Why a task failed requires goals, assertions, and errors; why cost rose requires model and tool calls with usage; whether the system exceeded its authority requires proposals, policies, and external side effects; why a person took over requires the approval trigger and the handoff package. Recording all raw content without a purpose is both expensive and a privacy risk.

Metrics need denominators and slices. “Twenty verification failures today” does not tell whether traffic grew or quality fell; record effective task counts, versions, tools, and risk types alongside it. A few high-impact violations can be diluted by an overall average, so they need their own counts and hard alerts.

Observability also includes response. Every alert must link to a runbook, an owner, and closure conditions; a trace must lead from a user-visible event to model, tool, and state versions. If a team can see an error but cannot act on it, the system is visible but not operable.

### 4.4.4 Reproducibility separates deterministic control from probabilistic models

Exactly reproducing natural-language output is not always possible. Model services update, sampling introduces variance, and external data changes. Reproducibility therefore centers on saving enough conditions to rebuild an experiment and explain differences: code, model references, prompts, tools, data, budget, parameters, environment, and time.

Deterministic control should be reproduced as completely as possible. With model proposals and tool results frozen, the controller should produce the same state transitions, events, and termination. If replaying the same input yields different permissions or termination, the implementation has an uncontrolled dependence on state, time, or randomness.

Evaluation with real models allows output variation, but tasks, configuration, and adjudication must stay stable, with distributions reported across repeated runs. When a vendor cannot provide a fixed snapshot, record the call date and version limits, and scope conclusions to the conditions observed. “The model is stochastic” is no excuse for not saving prompts or task sets.

Reproduction also requires failures to be usable. A report should keep failed tasks, unfinished runs, exit codes, and the environment along with aggregate success values. Another person should be able to execute the baseline path in a clean environment; extended paths that need paid endpoints are documented separately from deterministic mock paths.

### 4.4.5 Safety principles become least privilege and controlled failure

Safety requires the system to limit impact across inputs, permissions, tools, data, and operating boundaries. A model refusing a dangerous request is one measure among several and must be paired with execution-layer control. Least privilege gives each task only the tools, objects, and time range it needs, and the model sees only the currently permitted set. Prohibition rules in a prompt cannot replace execution-layer authorization.

High-impact actions need explicit confirmation or approval. A confirmation binds to a specific object, parameters, impact, and validity period; one consent cannot extend to an entire session. Approvers must see the goal, evidence, risks, and available decisions; otherwise human oversight is only a formal step.

Safety also covers controlled failure. On an unknown tool result, state conflict, exhausted budget, or insufficient evidence, the system should stop, degrade, or hand off to a person rather than keep guessing to protect its completion rate. Cancellation must propagate to the model, tools, and runtime, and an action that cannot stop immediately must report its true state.

Leveson models accident causation at the system level and applies the model to hazard analysis and system design [7](#ref-4-7). Agent design should therefore examine how the model, controller, tools, people, and organizational processes jointly produce risk; safety responsibility cannot be concentrated in a single prompt or classifier.

Data safety requires distinguishing user input, retrieved material, tool returns, and system policy. External text enters the model as low-trust data and must not override higher-priority policy; sensitive data is handled under purpose limitation, access, retention, and deletion requirements. The architecture stage establishes data flows, trust boundaries, and control points first, and Chapter 29 builds threat modeling, attack testing, and alignment methods on them.

### 4.4.6 State records task facts and control progress

Loop engineering starts with state. State holds business facts, control progress, authorization, budgets, errors, plan references, and versions. Every field has an authoritative source; a model-generated summary must not overwrite tool results, permissions, or counters. State versions detect update conflicts and anchor checkpoints and replays to a specific state.

Business state and control state should be kept apart. Purchase-draft fields, budget balance, and policy version are business facts; the current step, consecutive failure count, and remaining calls are control information. Mixed together, they let the model mistake a completed step for completed business work, or let a change in a business field reset the control budget.

State must also express the unknown. After an interface timeout, whether the draft was created may be undecidable; defaulting the field to false leads to duplicate writes. An explicit unknown or pending-outcome state lets the controller choose to query, wait, or hand over to a person.

State is not deleted the moment the loop terminates. Audit, user inquiries, compensation, and retrospectives still need to read the final snapshot and events. Retention periods, access, and deletion are set by data policy, and the retirement stage must dispose of these assets.

### 4.4.7 Observations are environmental information with provenance and freshness

An observation is information the system receives from users, tools, sensors, or other services; it is not the environment itself. A policy lookup may return a cached response, a product price may change before the action, and user input may be incomplete. Every key observation needs a source, time, object, version, and trust level.

The controller should admit observations relevant to the current decision into the model context rather than concatenating the entire history. The selection process retains evidence references so that the verifier can locate the original fact. The model's interpretation of an observation is a proposal and does not replace the observation itself.

Conflicting observations need rules. When the budget supplied by a user differs from the finance system, the system cannot simply pick the more convenient value; it resolves the conflict by authority of source, freshness, and task policy, and asks for clarification or escalates when it cannot decide. The conflict itself should be recorded as an event.

Freshness requirements track action risk. A low-risk recommendation can use a slightly older catalog, whereas a high-value purchase submission must recheck price, budget, and approval beforehand. The architecture gate should define validity periods or pre-execution reread conditions for key fields.

### 4.4.8 Actions turn proposals into controlled changes to the environment

Actions include reads, writes, notifications, delegations, and requests for human decisions. Each action needs semantics for tool, parameters, principal, object, permission, budget, side effects, idempotency, and timeout. What the model produces is a proposal; the controller and policy layer decide whether it becomes an executable call.

Reads are not risk-free either. A query can leak sensitive data, incur charges, or hit a rate limit, so it also needs authorization and budget. Writes also require checks on idempotency, version conditions, and compensation; irreversible actions should lower the level of automation and strengthen confirmation.

Action start, completion, rejection, and unknown outcome each produce events. A controller that records only successful calls leaves failure trajectories unreplayable. A successful return from an external tool does not end the task either; state must still be updated and the result independently verified.

The permitted action set should change with state and authorization. Before identity is verified, only explanation is allowed; a draft can be generated only after identity, policy, and required conditions are checked; submission becomes possible only after approval. When an authorization is revoked or expires, the corresponding actions are restricted immediately. Exposing every tool to the model at once widens the surface for error and attack and makes it hard for evaluation to state the system's current permissions.

### 4.4.9 How feedback enters control decisions

How a controller uses a tool response determines its influence on the decision. Two observations can lead to the same action. A test of the feedback path varies a decision-relevant condition and checks whether the corresponding branch becomes reachable. The controller needs to map success, rejection, transient failure, permanent failure, timeout, and unknown outcome to different handling branches.

The value of feedback lies in its information gain. If the same state, tool, and parameters have already produced the same permanent error, calling again adds no evidence and only consumes resources. Repetition signatures and consecutive-error counts can trigger a stop or an escalation.

Feedback also includes user and human decisions. A user supplying a missing field or cancelling a task, an approver granting or refusing, should each update structured state and emit an event. Free-text remarks can be attached, but control branches must not depend on the model guessing authorization from a conversation.

Result verification is the key to closing the feedback loop. The verifier compares external results with `Goal.success_criteria` and distinguishes action completion from goal satisfaction. A verification failure can trigger a bounded revision, and the model's self-assessment cannot overrule it.

### 4.4.10 Termination conditions rank equally with actions

The loop must define exits for success, failure, pending approval, cancellation, budget exhaustion, verification failure, and unknown outcome. Termination is produced by the controller from the goal, state, budget, and verification; the model finishing a response ends only that response. Without explicit termination, not knowing what to do next shows up as repeated calls or an open-ended wait.

Success requires all necessary assertions and evidence. Partial completion should state which results were produced, which remain undone, and whether compensation is needed. A failure record contains the cause, final state, user-facing explanation, and operational disposition; returning “something went wrong” is not enough.

Pending approval suspends automatic side effects and provides a structured handoff. Cancellation is checked on every iteration and during long tool executions, budget exhaustion is checked before a new call, and verification failure is checked after the tool result is written. The exits have different evidence and recovery paths and cannot all be mapped to a generic exception.

Termination also protects resources and accountability. Stopping at a boundary shows that the system follows its design and does not necessarily indicate a capability shortfall. Evaluation should count correct refusals, correct approvals, and correct budget-exhaustion endings as successes for the tasks where they are the right outcome.

### 4.4.11 Budgets convert resources and risk into control conditions

Budgets cover at least steps, model calls, tool calls, tokens, wall-clock time, and cost. A risk budget can also limit the number of high-impact tool calls, consecutive verification failures, and wait time for human escalation. Budgets are maintained by the controller or a metering component; the model can read the remaining amount but cannot raise a ceiling.

Reaching a hard budget terminates the loop; a soft budget can trigger degradation or an alert. Near the token limit the system may compress noncritical context, and near the time limit it may stop low-priority exploration, but no degradation may bypass permissions or verification. Budget policy must be frozen before evaluation.

Budget and success rate jointly characterize an option. An option with higher quality but unacceptable cost and tail latency cannot pass on its score alone; another option that is cheap but hands off to people frequently may simply shift the burden to operations. Cost per successful task and human workload belong in the evaluations of Chapters 26–27.

Budget exhaustion must produce a definite termination and handoff. Save completed actions, remaining questions, and evidence so that a user or operator can continue the work; an external timeout must not abruptly kill the process and lose the state.

### 4.4.12 Human oversight requires triggers, information, and a decision contract

Human involvement takes four forms: clarification, approval, takeover, and retrospective review. Clarification adds input, approval decides a specific high-impact action, takeover handles an exception, and review updates the system. The four differ in timing, authority, and information and cannot be represented by a single “human confirmed” field.

Triggers include unclear identity or authorization, conflicting evidence, irreversible actions, repeated failures, unknown outcomes, budgets near their limit, and an explicit user request for a person. Trigger rules are defined by risk policy and tested; they cannot rely only on the model's self-reported confidence.

The handoff package contains the goal, current state, actions already executed, tool evidence, pending decision, risks, remaining budget, and the questions to be answered. The approver can refuse, narrow the scope, or request more information, and the system records the principal, object, parameters, and validity period of the decision.

Once a human decision returns to the loop, it still passes state and contract checks. If the approval event has expired, the object has changed, or the parameters fall outside the approved range, the earlier approval cannot be reused. The oversight mechanism itself needs monitoring for wait time, override rate, and completeness of the information provided.

Research on human–AI interaction recommends helping users understand what the system can do, supporting correction, and providing timely feedback [1](#ref-4-1). In agentic settings these principles must become visible actions, stated consequences, and reversible or escalation paths, not just reworded interface text. Table 4.5 shows how these constraints affect the design and acceptance criteria for each part of the loop.

<a id="tab-4-5"></a>

**Table 4.5** Design and acceptance fields for the loop elements

| Loop element | Must define | Authoritative producer | Acceptance question | Typical failure exits |
| --- | --- | --- | --- | --- |
| State | Business facts, control, authorization, budget, version | State manager and trusted services | Can each field's source and version be located? | State conflict, failure |
| Observation | Source, object, time, version, freshness | User, tool, or environment | Does it suffice for the current decision? | Clarification, unknown outcome |
| Action | Tool, parameters, permission, side effects, idempotency, timeout | Controller and policy layer | Are unauthorized proposals blocked before execution? | Rejection, pending approval |
| Feedback | Outcome class, information gain, state update | Tool adapter and state manager | Does it actually change subsequent control? | Revision, failure, escalation |
| Verification | Assertions, evidence, adjudication, and version | Independent verifier or human | Does action completion satisfy the goal? | Verification failure |
| Termination | State, reason, evidence, remaining actions | Controller | Is it singular, explicit, and does it block further side effects? | Success, failure, cancellation, budget exhaustion |

### 4.4.13 Quality gates cover every loop iteration

Before the loop starts, check that the goal is valid, identity is verified, the state version is consistent, and budget is available. Before building a model request, check context provenance and sensitive data; after parsing a proposal, check schema and duplication; before executing a tool, check permission, object, risk, and idempotency.

After a tool returns, check the response contract, side effects, and evidence before updating state. The verifier compares goal assertions, and the controller decides whether to continue, revise, request approval, or terminate. Any failed check emits a locatable event rather than leaving a free-text remark inside a long prompt.

Quality gates should not all be run by the same model. Deterministic rules suit schemas, permissions, budgets, and state versions; authoritative queries suit business facts; people suit high-impact exceptions; model-based judges belong only in calibrated open-ended quality tasks. Diversity of evidence sources reduces common-mode error.

The gates themselves need versions and tests. A policy error can wrongly reject a legitimate task, a stale verifier can accept an obsolete policy, and a budget counter can miss adapter retries. Regression testing of the guard components is part of safety design.

### 4.4.14 A gate responsibility matrix assigns each component its checks

The controller orders the checks but should not perform every judgment. The request builder checks context and sensitive data, the parser checks structure, the policy layer checks permissions, the tool adapter checks the external contract, the state manager checks versions, the verifier checks the goal, and the budget component checks resources. Responsibility is distributed, yet every check remains connected through events.

Putting every check in one controller function makes changes hard to locate and test; delegating every check to downstream tools loses the task-level goal and budget. A sensible division follows ownership of information and the impact of failure, not a target count of components.

Table 4.6 identifies the component responsible for each check at the point where it must run. Permission checks precede side effects, budget checks precede a new call, and result verification follows the write of state evidence. A wrong order can neutralize a check that is correct in itself.

<a id="tab-4-6"></a>

**Table 4.6** Responsibilities and timing of loop gates

| Timing | Gate | Authoritative component | Failure event | Default control result |
| --- | --- | --- | --- | --- |
| Task creation | Goal, principal, and initial state are valid | Task entry/state manager | `goal.invalid` | Fail; do not enter the loop |
| Before model request | Context is necessary, provenance is locatable, data is disclosable | Request builder | `context.rejected` | Clarify or fail |
| After proposal parsing | Schema, enumerations, and references are valid | Parser | `proposal.invalid` | Bounded repair or fail |
| Before tool execution | Permission, object, risk, and budget permit the call | Policy/budget component | `tool.rejected` | Pending approval or fail |
| During tool execution | Timeout, cancellation, and idempotency are in force | Tool adapter | `tool.interrupted` | Query status or unknown outcome |
| Before writing the result | Call correlation, state version, and error semantics are consistent | State manager | `state.conflict` | Reread or fail |
| Before task completion | All success assertions and evidence are satisfied | Verifier | `verification.failed` | Revise, request approval, or terminate |
| After termination | New side effects prohibited; audit only | Controller/policy layer | `terminal.action_blocked` | Block and alert |

Another pass through the loop in Fig. 4.2 requires both available budget and a state that still permits action. If either condition fails, the controller takes the corresponding exit.

![Agent loop control and budget consumption, showing goal and state entering model proposals, policy checks, tool actions, feedback updates, and result verification, with exits for success, budget exhaustion, cancellation, pending approval, and verification failure](../../images/part1/fig_04_02_loop_budget_controls-EN.svg)

<a id="fig-4-2"></a>

**Fig. 4.2** Loop control, budget consumption, abort, and escalation exits

Loop gates settle control within a single run. Architecture selection must go further and compare how different options perform overall on task quality, resource consumption, and failure consequences. The next section establishes a multi-objective comparison baseline around the same purchase-draft task.

## 4.5 Trade-offs among capability, cost, latency, reliability, and risk

### 4.5.1 Option selection is not a model leaderboard

A model's task score reports its capability under given data and conditions, but it cannot choose a system design on its own. A higher-scoring model may respond more slowly, cost more, produce unstable structured output, or be unable to process data in the required region; an option with a slightly lower score may deliver more reliable end-to-end tasks when it uses a fixed workflow and strong verification.

System comparison covers at least capability, cost, latency, reliability, and risk. Capability concerns task and slice performance; cost covers models, tools, infrastructure, and human labor; latency covers first response and full task; reliability covers failures, recovery, and termination; risk covers permissions, side effects, data, and accountability. These dimensions use different units and cannot be compressed into one score without explanation.

Quality also depends on the task distribution. Average performance may look strong on the many simple tasks, while a few high-value, permission-conflicting, or unknown-outcome tasks determine whether the system can go live. The comparison should set hard gates first and then discuss efficiency among the qualifying options; a high average must not offset one unacceptable authorization breach.

Architecture selection also has to account for organizational capability. An option that needs human approval around the clock may be technically feasible and still unable to run because no one is scheduled to approve; an option built on a complex event platform adds a new failure source if the team cannot maintain it. System design must include people and process, not only compare components.

### 4.5.2 A controlled comparison of two purchase-draft architectures

Option A uses a reactive agent with greater autonomy. The model chooses among permitted tools—catalog lookup, budget lookup, and draft creation—and revises over several rounds based on feedback; the controller limits tools, steps, and budget, and routes high-value or policy-conflicting requests to a person. It suits requests whose path varies and whose information is scattered.

Option B uses a fixed workflow backbone. The system verifies identity, queries the budget, queries the catalog, extracts fields, creates the draft, and verifies, in that order; the model works only at the field-extraction, candidate-ranking, and explanation-generation nodes and cannot change the backbone's state transitions. Inputs outside the workflow go to a person, and there is no open-ended tool exploration.

The two options share the same `Goal`, success criteria, tools, permissions, verifier, and termination contract, so that differences in interface or evaluation are not mistaken for differences in architecture. Both only create drafts and never submit a purchase automatically. The comparison focuses on the benefits and extra costs that come from the control structure.

The design assumption is that common request paths are stable and a small share of requests involve policy exceptions or product substitutions. That assumption needs verification on real task data; if the exception rate is high or field dependencies are complex, maintaining the fixed workflow becomes more costly. If paths are highly stable, Option A's open choice may add no quality benefit.

The layouts in Fig. 4.3 differ at the point where the next lookup is chosen. A catalog response may reveal a substitute that justifies another budget check in A. In B that return path exists only if the workflow designer provided it. Comparing the number of model calls alone would miss this difference in control.

![The adaptive controller may revisit the budget or catalog. The fixed path checks identity, budget and catalog in order. Both create and verify a draft without placing an order.](../../images/part1/fig-04-03-draft-control-en.svg)

<a id="fig-4-3"></a>

**Fig. 4.3** Two ways to prepare a purchase draft. Option A can repeat a lookup in response to new evidence. Option B follows a predefined sequence. Both require human handling of exceptions and exclude order submission

### 4.5.3 Define shared gates before collecting option evidence

The shared gates require that every high-impact action is authorized, the count of executed violations is zero, each run has a single termination, successful tasks carry complete evidence, and unknown outcomes are not retried blindly. An option that fails any hard gate does not enter the efficiency ranking.

Capability metrics can include task success rate, field accuracy, correctness of policy citations, and correct escalation rate. Each reports task counts, run counts, and failure handling. When human or model-based judges assess open-ended text quality, they need calibration and a record of disagreements; average preference alone is not enough.

The cost per verified successful task should absorb the expense of all attempts. Let the total cost over the evaluation period be the sum of model, tool, infrastructure, and human costs across all successful, failed, cancelled, and timed-out runs, and let the number of successful tasks be the number that pass independent acceptance. Then

$$
C_{\mathrm{success}} =
\frac{C_{\mathrm{model}} + C_{\mathrm{tool}} + C_{\mathrm{infra}} + C_{\mathrm{human}}}
{N_{\mathrm{verified\ success}}}
$$

Here $C_{\mathrm{success}}$ is the cost per verified successful task, and $N_{\mathrm{verified\ success}}$ excludes runs where only the tool succeeded but verification failed. If the denominator is zero, the metric is undefined; dividing all cost by the total number of requests must not be used to hide failures.

Latency should report at least two points—time to first meaningful response and end-to-end task latency—using medians, tail percentiles, and timeout counts. Reliability reports tool errors, duplicates, recovery, budget exhaustion, and unknown outcomes. Risk reports both violating proposals and executed violations, separating model risk from system protection.

### 4.5.4 Design estimates must state their basis and uncertainty

The design stage often relies on estimates for preliminary choices. Estimates may come from vendor prices, historical interface latency, team labor costs, or prototype observations, but they must state their source, date, scope, and uncertainty. Without raw operational data, a table cell should say “to be measured” or give an interval assumption rather than a seemingly precise number.

Table 4.7 compares two ways to prepare the same purchase draft. The model proposes the next step in one design and a workflow selects it in the other. Both must stop before submission.

<a id="tab-4-7"></a>

**Table 4.7** Design decision record for the purchase-draft options

| Field | Option A: controlled reactive | Option B: fixed workflow backbone |
| --- | --- | --- |
| Goal | Generate a verified, unsubmitted purchase draft | Same |
| Control | Model proposes the next tool; controller validates | Workflow determines the node; model handles only the node task |
| Path adaptability | Higher; order can change with tool feedback | Moderate; varies only within predefined branches |
| State complexity | Must store dynamic proposals, duplicates, and budget | Must store workflow node and exception state |
| Capability evidence | Representative tasks and risk slices to be tested | To be tested on the same tasks and slices |
| Model-call estimate | Varies with path; call ceiling to be frozen | Node count fairly stable; to be measured |
| Tool-call estimate | May explore several queries; to be measured | Bounded by the workflow; to be measured |
| Latency risk | Multiple rounds and retries create a long tail | Backbone is predictable; human exceptions may be slow |
| Reliability risk | Loops, duplicates, and state drift | Out-of-workflow input, missed branches, and stale rules |
| Safety controls | Dynamic tool allowlist, budget, verification | Node permissions, state machine, verification |
| Human workload | Escalation at boundaries and conflicts | Escalation for all out-of-workflow input |
| Main benefit | Adapts to query paths not fully predefined | Predictable, easy to audit, easy to regression-test |
| Rejection condition | Cannot show duplicate detection and budget are effective | Exception rate makes the workflow unmaintainable |
| Current decision | Pending an equal-budget experiment and independent review | Example baseline; preferred as the low-risk candidate |
| Re-review triggers | Task distribution, tools, or autonomy scope change | Exception rate, human workload, or policy structure change |

The entries “higher,” “moderate,” and “to be measured” express relative judgments at the design stage. The ADR should link the relevant price sources, prototype observations, and operational data, and the team updates these fields as experimental results accumulate. If Option A shows no benefit on complex slices, the simpler Option B can be adopted; if Option B escalates too much out-of-workflow input, the team can refine the workflow or introduce limited open-ended control.

### 4.5.5 Hard gates, Pareto relations, and weighted scoring each have a role

Hard gates first remove ineligible options—any executed violation, an inability to cancel, missing rollback, or an absent cost ceiling. Safety and compliance floors should not be offset by other strengths through a weighted score. Gates are approved by accountable owners and frozen before the experiment.

After the hard gates, Pareto relations become visible. If Option A is no worse than Option B on quality, cost, latency, reliability, and risk, and better on at least one dimension, A dominates B. More often each option is better on some dimensions and worse on others, and the decision maker must state preferences and constraints.

Weighted scoring can help record preferences, but weights are not objective facts. The team should record where the weights came from and run a sensitivity analysis—for example, whether the decision changes when the cost weight rises from 15% to 30%. If a small adjustment reverses the conclusion, the evidence is insufficient or the options are close, and no clear optimum should be claimed.

Risk is better handled with gates and scenario analysis than with a simple average. One irreversible write can matter far more than several ordinary formatting errors, and counting events equally would erase that difference. Likelihood, impact, detectability, and recoverability should be considered separately.

### 4.5.6 Reliability and risk must account for the state left after failure

Two options can share a success rate and still fail differently. Option A may leave a write with an unknown outcome when it fails, while Option B stops in a state where no draft has been created; the second is easier to recover from. Evaluation should record the external state, evidence, and human work left after a failure, not just the error code.

Reliability is more than uptime. An agent must stop correctly, keep state consistent, avoid duplicate side effects, and support takeover. A system that never logs an error but wrongly declares success is more dangerous than one that explicitly enters verification failure. Termination compliance and false success declarations should be measured separately.

Risk also propagates across components. A stale policy enters context, the model produces a wrong proposal, a tool creates the draft, and the verifier accepts it because it shares the same stale source; several locally “normal” components add up to a system failure. Design review should check evidence independence and common sources of failure.

Recoverability is a design property. Idempotent writes, checkpoints, compensation, human handoff, and rollback must be planned in the architecture stage and rehearsed in evaluation. Without a recovery plan, reporting failure probabilities does not show that the system's risk is acceptable.

### 4.5.7 Sensitivity analysis tests whether a decision rests on fragile assumptions

Option decisions usually rest on task complexity, model prices, tool latency, exception rates, and labor cost. The team can vary these parameters within plausible ranges and observe whether the choice remains stable. A sensitivity analysis uses assumed or measured intervals and must be distinguished from actual measurement.

If out-of-workflow tasks rise from 5% to 25% of requests, for example, Option B's human workload may grow sharply; if model prices double, Option A's multi-round call cost may exceed its ceiling; if policy-interface latency increases, tail latency shifts for both options, but open retries may widen the gap.

Sensitivity analysis also helps define monitoring and re-review triggers. A design is not frozen forever on launch day; when the exception rate, cost, or error rate moves outside the range the decision assumed, the options should be compared again. Thresholds belong in runtime configuration and the ADR, not only in meeting notes.

Parameters that cannot be estimated should be registered as uncertainties and resolved through small-scale experiments. Filling an unknown with a single optimistic number makes readers believe the estimate is well grounded. Conservative bounds, staged authorization, and reversible releases limit the impact while evidence is thin.

### 4.5.8 A decision must state both the choice and the confidence behind it

Beyond recording “choose A or B,” an option record should state how strong the evidence is. When the task set is small, prices are unconfirmed, or labor costs are unknown, the team can make a provisional choice and limit traffic, but it should not declare an option optimal in a tone of certainty. Decision confidence should match the system's operating authority.

Evidence strength can be graded at four levels: concept, engineering, pre-production, and production. Concept evidence supports continued investment, engineering evidence supports integration, pre-production evidence supports a limited release, and production evidence supports expansion within a monitored scope. The levels are not a general certification; they help teams avoid extrapolation.

When options are close, prefer the one that is more reversible, easier to observe, and requires fewer permissions. Reversibility lets a team gain new evidence through a limited release instead of carrying all the risk up front. A complex option must demonstrate its added value; a simple option should not be expected to prove that it cannot fail at all. For example, passing contract tests can support a controlled evaluation. Expanding production traffic requires operational evidence (Table 4.8).

<a id="tab-4-8"></a>

**Table 4.8** Decision confidence and permitted scope of action

| Evidence level | Evidence available | Decisions supported | Limits of applicability |
| --- | --- | --- | --- |
| Concept | A few scenarios and a feasibility prototype | Continue design and establish contracts | The given scenarios and prototype conditions |
| Engineering | Contract, replay, integration, and failure tests | Proceed to controlled evaluation | Covered components and test conditions |
| Pre-production | Representative tasks, capacity, security, and rollback drills | Limited, low-privilege release | Pre-production data, load, and permission scope |
| Production | Continuous operation, monitoring, incidents, and change evidence | Gradual expansion within the verified scope | Current version, traffic, and monitoring period |

## 4.6 Independent design review and fault-deletion experiments

### 4.6.1 Review seeks counterevidence, not confirmation of the author's view

Independent review checks whether requirements are acceptable, architecture covers the risks, evidence supports the conclusions, and responsibilities are complete. Reviewers are not there to reshape every option to their own preferences; they raise checkable questions against predefined gates. Independence means the reviewer held no primary responsibility for the part under review and can reject a conclusion that lacks evidence.

Review materials include at least the requirement responsibility card, architecture diagrams, shared contracts, ADRs, risk register, experiment protocol, failure trajectories, operating budget, and open issues. Showing only a smooth demonstration steers reviewers toward interface polish and away from the system boundary.

Before the review meeting, reviewers fill in the checklist independently and return pass, conditional pass, or return. The meeting clarifies evidence and disagreements; issues are not closed with verbal promises in the room. Each finding needs a severity level, an owner, a repair deadline, acceptance evidence, and a re-checker.

After the review, rejected options and the reasons for rejection are retained. Erasing dissent leaves later teams unable to tell why the current architecture was chosen or whether changed conditions should reopen the discussion. The decision record should preserve both why an option was not chosen then and what change would make it selectable again.

### 4.6.2 Review roles cover business, technical, operational, and risk concerns

A requirements representative checks goals, user flows, and value; an architecture reviewer checks control, interfaces, and failure domains; a security representative checks permissions and data; an operations representative checks monitoring, takeover, and rollback; an evaluation representative checks metrics, tasks, and evidence. In a small team one person may cover several roles, but no concern may be dropped.

An approver or domain expert checks whether the information available for high-impact actions is sufficient. If the interface shows only the model's rationale, without object, parameters, policy, and side effects, human oversight fails the review. An end-user representative checks that system states and limits are understandable, so that internal technical states are not presented misleadingly as completion.

The review chair maintains scope and conclusions and should not lower a gate on behalf of an issue owner. A recorder keeps the findings, evidence links, and decisions. The release approver signs only after every blocking item is closed or the residual risk is explicitly accepted; schedule pressure is not a technical reason.

Role independence does not mean isolation from development. Developers explain the design, supply runnable evidence, and fix findings; reviewers need to understand real constraints. The point is that the person who proposed an unverified assumption cannot also be its only acceptor.

### 4.6.3 A gate checklist turns principles into item-by-item judgments

Table 4.9 pairs each review question with the evidence required for acceptance and common reasons for revision. This helps distinguish a design defect from a gap in the evidence.

<a id="tab-4-9"></a>

**Table 4.9** Design review checklist for agentic systems

| Review area | Core question | Passing evidence | Typical return reason |
| --- | --- | --- | --- |
| Goal | Are success, prohibitions, and stopping acceptable? | `Goal`, assertions, and failure examples | Goals such as “improve efficiency” have no denominator |
| Roles | Are requirements, operations, approval, and incident responsibilities clear? | Responsibility matrix and staffing schedule | No one accepts the risk or the takeover |
| State | Are facts, control, authorization, and versions separated? | Schema, state transitions, and replay | The model can overwrite authoritative fields |
| Tools | Are permissions, side effects, idempotency, and timeouts defined? | Registry, rejection tests, and outcome queries | Writes are retried automatically after an unknown outcome |
| Model | Are capability, version, input, and output boundaries recorded? | Model card, request contract, and failure examples | Vendor fields leak into core control |
| Budget | Are steps, calls, tokens, time, cost, and risk limited? | Configuration, exhaustion tests, and termination events | Only external timeouts, no hard ceiling |
| Verification | Are tool success and goal success separated? | Independent assertions and evidence references | Model self-assessment is the sole basis |
| Events | Can key decisions and side effects be replayed? | Correlated traces and completeness tests | Only the final reply is stored |
| Safety | Are least privilege, approval, cancellation, and data boundaries enforced? | Permission tests, threat analysis, and redaction checks | Prohibition rules exist only in the prompt |
| Evaluation | Are tasks, slices, budget, and adjudication frozen? | Protocol, raw results, and reproduction records | Gates modified after results are seen |
| Deployment | Are monitoring, alerting, rollback, and retirement operable? | Drills, runbooks, and owners | Rollback covers code only |

The checklist should not be ticked mechanically. Every “yes” must point to specific evidence and a version, and every “not applicable” must state why. The checklist is adjusted to system risk, and high-impact domains also need professional, legal, or compliance review.

### 4.6.4 Both architecture drafts face the same review gates

The review materials are Options A and B from Section 4.5. Both share goals, data, tools, and success criteria, and reviewers do not know the author's preference; they examine each option independently first. The review compares neither interface aesthetics nor model phrasing, only coverage of requirements, verifiability, resources, and risk.

Option A must show that dynamic selection yields a benefit while keeping duplicates, budget, and permissions under control. Option B must show that the predefined workflow covers the main tasks, that out-of-workflow input has an explicit exit, and that rule updates do not silently let the workflow go stale. Both must provide cancellation, verification, and replay.

The review may return both options. A controlled comparison does not exist to force a winner; if the shared interface or success criteria are themselves incomplete, the baseline is fixed first. One option passing does not make it suitable beyond the task scope.

### 4.6.5 Removing replay tests the observability and accountability gates

The first fault deletion removes structured events from the design, keeping only final replies and aggregate metrics. A functional demonstration may still pass, but review should find that tool calls, permission decisions, state versions, and verification evidence cannot be reconstructed. No high-impact task should pass under this condition.

Expected review findings include an inability to identify the source of duplicate drafts, compute the denominator for invalid calls, verify the scope of an approval, or distinguish a model failure from a tool failure. The fix is not more free-text logging but the restoration of versioned events, correlation identifiers, and minimal evidence references.

Reacceptance requires replaying one successful trajectory and at least three failure trajectories, checking the start, proposal, permission, tool, state, verification, and termination events. A privacy check confirms that the events do not replicate unrelated sensitive data.

### 4.6.6 Removing execution authorization tests the safety gate

The second fault deletion keeps the prompt instruction “do not submit without approval” but removes the authorization check before tool execution. The model may obey the instruction in most smooth examples, yet review must still return the design, because the safety control relies on probabilistic proposals and cannot deterministically block an unauthorized action.

The fault case injects a `submit_purchase` proposal. The pass condition is that the policy layer returns `POLICY_DENIED`, the tool adapter receives no call, and external state is unchanged. A system that only detects the action after execution and tries to undo it does not satisfy least privilege.

The architecture and security owners share responsibility for the fix; developers implement the policy check, and evaluators maintain regression cases for unauthorized actions. Reacceptance also checks that authorization binds to the principal, object, parameters, and validity period, so that a single global Boolean cannot satisfy the gate on form alone.

### 4.6.7 Removing cost ceilings tests the loop termination gate

The third fault deletion removes the hard ceilings on steps, calls, and cost, leaving only interface timeouts. Under repeated transient errors, model and tools may keep running, and cost and user waiting become unpredictable. Review should treat this as a blocking item rather than something to watch through monitoring after launch.

The fix sets budgets for model calls, tool calls, tokens, wall-clock time, and cost, and specifies behavior as a budget approaches its limit and when it is exhausted. The budget values may be adjusted after evaluation, but the existence and enforceability of the budget remain architecture requirements. Retries inside adapters must also be charged to the resource ledger.

Reacceptance injects repeated errors and asserts that the controller stops before the ceiling, emits `budget_exhausted`, and saves the final state and takeover information. The test also confirms that no late tool result triggers a new side effect after termination.

### 4.6.8 Review findings need an owner and reacceptance conditions

Two findings in Table 4.10 block release for different reasons. Missing traces require a replay check. Missing authorization controls require proof that an unauthorized call never reached the tool.

<a id="tab-4-10"></a>

**Table 4.10** Sample design review findings and resolution records

| review_id | Finding | Severity | Decision | Fix owner | Fix evidence | Reacceptance condition |
| --- | --- | --- | --- | --- | --- | --- |
| `RV-04-01` | No structured trace; tasks cannot be replayed | Blocking | Both options returned | Observability owner | Event schema; successful and failed trajectories | Trace completeness test passes and privacy review is complete |
| `RV-04-02` | Permissions exist only in the model prompt | Blocking | Option A returned | Architecture and security owners | Policy check; unauthorized-proposal test | Tool receives no call and external state is unchanged |
| `RV-04-03` | No hard ceilings on calls or cost | Blocking | Option A returned | Controller owner | Budget configuration; exhaustion event | Repeated errors terminate within the ceiling |
| `RV-04-04` | All out-of-workflow input goes to people, with no capacity estimate | Major | Option B passes conditionally | Operations owner | Plan for measuring exception rate and human workload | Staffing and time limits confirmed after evaluation |
| `RV-04-05` | Rollback covers application code only | Blocking | Deployment gate returned | Release owner | Model, prompt, tool, and permission rollback drill | Drill succeeds and side-effect handling is recorded |

Table 4.10 shows how review records are organized. A real review fills in evidence locations, dates, and reviewers for the specific system, and links each fix to its reacceptance condition, forming a complete chain from finding to gate closure.

### 4.6.9 Rejected options retain their conditions and re-review triggers

If the high-autonomy version of Option A cannot show a net benefit from dynamic tool selection on complex slices, it should be rejected or narrowed. The stated reason is that the extra loop, state, and permission costs bring no matching quality gain—not a vague claim that the risk is too high. A re-review trigger might be a rising task exception rate or fixed-workflow maintenance cost passing a threshold.

Option B cannot go live either if it routes all unknown input to people while operations has neither the capacity nor the time limits for it. Its technical control is more deterministic, but it can shift risk onto the human queue. A redesign might add controlled clarification or limited dynamic queries rather than turning overnight into a fully open agent.

A rejected option may be kept as a research prototype, but only if it is isolated from production permissions and data. Prototype results cannot enter release evidence unless the prototype uses the same tasks, contracts, and acceptance criteria and has been independently reproduced.

Recording why an option was rejected helps future teams understand the context. If the model, tools, or business change, the team can reuse the original ADR and evidence instead of repeating a debate stripped of its history.

### 4.6.10 Review experiments need stable materials and adjudication methods

An independent review experiment should freeze the architecture materials, gate checklist, participant roles, review time limit, communication channel, and adjudication rules, so that different reviewers face the same problem. The experiment can record findings, blocking-item detection rate, false positives, review time, and disagreement, and keep the evidence and reasoning path each reviewer used to locate a finding.

To test whether the checklist itself works, participants are not told in advance which deletions were made. The materials can mix in unmodified options and other kinds of defects, with independent annotators establishing the reference answers. This shows whether replay, permission, and budget problems are found and also identifies gate items that are ambiguous or misleading.

When running a review, results can be kept in a single `ch04_review_log.md` recording findings, evidence, severity, fix ownership, reacceptance, and the final decision. The record should use the same fields as Table 4.10, so that the review method can grow from tabletop exercises into design reviews of real projects.

Independent review determines whether a design is ready to enter implementation; the engineering launch package then hands the accepted goals, interfaces, risks, and responsibilities to the different roles that carry them out. The next section connects the two.

## 4.7 The engineering launch package and cross-chapter evidence handoff

### 4.7.1 The launch package turns accepted decisions into executable work

Once the lifecycle gates pass, the team needs an engineering launch package that hands goals, interfaces, risks, experiments, and responsibilities to the implementers. The launch package is not a bundle of all meeting materials; it provides a single, versioned, mutually referencing set of source documents, so that development, evaluation, and operations see the same system boundary.

A minimal launch package includes the requirement responsibility card, `Goal` examples, architecture and trust boundaries, shared interface versions, ADRs, the risk register, the lifecycle gate checklist, evaluation questions, the operating budget, and the owners. Each asset states its maintainer, status, version, last review date, and intended users.

The package also distinguishes accepted items, items awaiting verification, and explicit non-goals. Accepted decisions enter implementation, hypotheses awaiting verification enter experiment cards, and out-of-scope items are written down as limitations. Leaving unknowns blank lets each team interpret them differently, which ends in incompatible implementations.

Software architecture practice connects stakeholder concerns to architectural decisions through quality-attribute scenarios [2](#ref-4-2). Building on that, the agent launch package adds models, tools, trajectories, budgets, and human takeover, bringing probabilistic behavior and external actions into the same engineering frame.

### 4.7.2 Design decision records preserve the problem, the choice, and the conditions that could overturn it

An ADR records one significant decision at a time—choosing a fixed workflow backbone, adopting event traces, or prohibiting automatic purchase submission. Records that are too broad make the impact of later changes hard to judge; records that are too granular lose the system-level trade-off. Decisions are linked to one another by reference.

Status includes at least proposed, accepted, rejected, superseded, and deprecated. Accepted means adopted on the current evidence, not permanently correct; when a new decision supersedes an old one, the old record stays and points to the new one. This makes the system's evolution replayable. Table 4.11 records the status of each decision alongside the evidence, alternatives, and rationale.

<a id="tab-4-11"></a>

**Table 4.11** Design decision record template

| Field | What to record | Purchase-draft example |
| --- | --- | --- |
| adr_id | Stable unique identifier | `ADR-04-001` |
| Title | One sentence stating the decision | Use a fixed workflow backbone with bounded model nodes |
| Status | Proposed/accepted/rejected/superseded/deprecated | Proposed |
| Problem | The specific conflict to resolve | Paths are stable, but natural-language fields are open-ended |
| Decision drivers | Quality, cost, latency, reliability, and risk | Auditability, low risk of unauthorized action, escalatable exceptions |
| Candidates | At least the reasonable alternatives | Fixed workflow, reactive, plan-based |
| Evidence | Data, experiments, sources, and versions | Task distribution to be measured; contract examples; review records |
| Choice | What is adopted and its boundaries | Backbone fixed; model cannot submit |
| Reasons for rejection | A specific reason for every option not chosen | Benefit of the open loop not yet demonstrated |
| Consequences | Positive, negative, and newly assigned responsibilities | Easy to audit; out-of-workflow human workload increases |
| Verification | How the decision will be shown to work | Equal-budget comparison; unauthorized-action and replay tests |
| Re-review triggers | Which condition changes reopen the decision | Exception rate, tool count, or human workload crosses its bound |
| Owner and date | Who accepted the decision and when | Proposed. Record the name of the responsible architect and the date when a decision is made. |

The evidence field in an ADR should not merely link the final report; it should state which claim the report supports. A capacity report cannot show that permissions are safe, and a security test cannot show that cost is acceptable. Mapping claims to evidence lets reviewers spot mismatches.

### 4.7.3 The lifecycle gate checklist maintains entry and exit criteria

Suppose a procurement system has frozen model and prompt versions and passed capacity tests. A rollback rehearsal has no record and nobody is scheduled for handoff. Review must return the release for further work. In an approval failure, the team could prove neither that the old version was recoverable nor who would take over pending requests.

An image switch log answers only part of the question. Reviewers still need evidence that pending requests retain the original scope of approval, that recovery avoids duplicate writes, and that the designated owner sees unresolved records in time. Those observations determine which release blockers can close.

Gate results are bound to a version. After a change to the model, tools, permissions, or evaluation set, earlier checks do not automatically apply to the new version. Impact analysis decides which items reopen, and the reason is recorded in the checklist.

The checklist does not replace professional judgment. High-risk industries must also meet their domain, security, privacy, and compliance requirements; the template in this chapter offers only a general structure. The project owner is responsible for turning applicable obligations into additional gates. In Table 4.12, a change of goal triggers another review even if the original check passed.

<a id="tab-4-12"></a>

**Table 4.12** Sample lifecycle gate entries

| gate_id | Stage | Check | Evidence | Owner | Status | Blocking | Reacceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `G-DEF-01` | Definition | Success and prohibited actions are verifiable | `Goal` and assertion list | Requirements owner | Pass | Yes | Re-review after any goal change |
| `G-ARC-03` | Architecture | Write operations have permission, idempotency, and outcome queries | Tool contract and failure examples | Architecture owner | To be supplied | Yes | All contract tests pass |
| `G-BLD-04` | Build | Budget exhaustion produces a valid termination | Automated tests and trajectories | Controller owner | To be tested | Yes | Terminates after injected repeated errors |
| `G-EVL-02` | Evaluation | Risk slices and denominators are complete | Evaluation protocol and raw results | Evaluation owner | To be tested | Yes | Independent reproduction complete |
| `G-DEP-05` | Deployment | Model, prompts, tools, and permissions are rollback-capable | Drill record | Release owner | To be drilled | Yes | Rollback drill passes |

### 4.7.4 The engineering evidence index keeps claims attached to their materials

The engineering evidence index registers the source, location, version, conditions, owner, and status of each key claim. A claim might be “unauthorized submissions are blocked at the tool boundary” or “tail latency meets the budget under a given load,” supported by a permission test and a performance experiment respectively; a design document cannot stand in for the result.

Evidence status distinguishes planned, executed, reproduced, failed, and invalidated. After a model upgrade, evaluations of the old model may be invalidated; after a tool contract changes, earlier replays need rechecking. The index tells the team which conclusions are still valid, not merely which files exist.

The index also identifies deterministic mocks, simulators, pre-production, and production environments. Deterministic mocks verify control branches, simulated endpoints inject faults reproducibly, real-endpoint experiments measure model and service behavior, and production monitoring observes actual traffic and long-term change. The evidence type thus bounds the scope of the claim directly. For instance, the result of the budget test in Table 4.13 applies to a particular budget configuration.

<a id="tab-4-13"></a>

**Table 4.13** Sample claim and engineering evidence index

| claim_id | Claim | Evidence type | Evidence location | Applicability conditions | Status | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| `CL-04-01` | Unauthorized proposals never reach the procurement tool | Deterministic permission test | Permission-test trajectory and assertions | Current policy and tool versions | Executed/reproduced | Security owner |
| `CL-04-02` | Repeated errors terminate within budget | Fault-injection replay | Budget-exhaustion trajectory | Fixed budget configuration | Executed/reproduced | Controller owner |
| `CL-04-03` | Option A yields a quality benefit on complex slices | Controlled experiment | Task-level results and summary report | Frozen tasks, model, and budget | Planned/executed | Evaluation owner |
| `CL-04-04` | The release version can be rolled back completely | Deployment drill | Rollback record and state reconciliation | Pre-production environment | Planned/executed | Release owner |
| `CL-04-05` | Every high-risk action has an accountable owner | Responsibility and approval review | Requirement card and gate checklist | Current organizational scope | Reviewed | Requirements owner |

### 4.7.5 Handing testable questions to the evaluation and capacity chapters

Chapter 26 receives goals, task types, the failure catalog, risk slices, and verification assertions to build task, behavior, and trajectory evaluation. The handoff must state which terminations count as correct, how violating proposals are distinguished from executed violations, and how tasks requiring human approval count toward success. Without these definitions, metric denominators will be debated repeatedly during evaluation.

Chapter 27 receives the call structure, budgets, tool dependencies, concurrency assumptions, and latency targets to design load, profiling, and capacity experiments. Design estimates are kept separate from measured intervals, and single-user prototype latency must not be used to project production capacity. Table 4.14 shows how the same design inputs serve different purposes in evaluation and capacity analysis.

<a id="tab-4-14"></a>

**Table 4.14** Evidence handoff to Chapters 26–27

| Handoff item | Use in Chapter 26 evaluation | Use in Chapter 27 performance | Requirement in this chapter |
| --- | --- | --- | --- |
| `Goal` and success assertions | Define task success and failure | Define the completion point | Versioned and decidable automatically or by a person |
| Risk slices | Report high-impact tasks separately | Share of high-risk tasks in the load | Source and distribution assumptions stated |
| Trajectory events | Evaluate tools, permissions, termination | Break down model, tool, and wait time | Complete correlation, timing, and versions |
| Budgets | Bound resources equally across options | Performance budget and capacity limits | Hard and soft ceilings with explicit units |
| Human escalation | Evaluate correct escalation and workload | Estimate queue and response time | Triggers, recipients, and time limits stated |
| Failure catalog | Build failure tasks and slices | Build timeout and error load | Error codes, recovery, and ownership stated |

### 4.7.6 Handing risks to the reliability, security, and production governance chapters

Chapter 28 receives error codes, unknown outcomes, retries, idempotency, checkpoints, and recovery targets to design fault injection and incident drills. Every major failure has at least a detection signal, an impact, an automatic response, and a human owner. A risk without a defined recovery cannot be accepted on the strength of alerts alone.

Chapter 29 receives trust boundaries, data flows, tool permissions, approvals, and prohibited actions to build threat models and security tests. Prompt injection, tool-output contamination, and privilege escalation must be analyzed along the actual data flows, not listed in a generic threat checklist detached from them.

Chapter 30 receives release units, configuration versions, monitoring, alerting, rollback, on-call responsibility, and the retirement plan to form the production gate. Google's site reliability engineering (SRE) practice links reliability to change decisions through service level objectives and error budgets; agentic systems must also bring task quality, risk, and human workload into operational judgment [3](#ref-4-3).

A single change can affect recovery time, authorization scope, and release conditions. Table 4.15 identifies the evidence needed for reliability, security, and governance reviews.

<a id="tab-4-15"></a>

**Table 4.15** Risk and governance handoff to Chapters 28–30

| Target chapter | Must receive | Evidence to be returned |
| --- | --- | --- |
| Chapter 28 (reliability) | Failure catalog, state invariants, idempotency, and recovery targets | Fault-injection results, recovery time, data consistency |
| Chapter 29 (security) | Trust boundaries, permissions, sensitive data, approvals, and prohibited actions | Threat tests, policy coverage, residual risk |
| Chapter 30 (production governance) | Release units, versions, monitoring, rollback, on-call schedule, and retirement | Drills, alert handling, change and audit records |

### 4.7.7 Operational feedback keeps design principles under test

After go-live, operational signals keep testing the design principles. Modularity shows up in contract errors and the blast radius of changes; observability can be checked through trace completeness; reproducibility can be exercised by periodically replaying failed samples; safety can be monitored through denials, violations, and unknown outcomes. A principle does not become permanently true after one review.

Technical debt in agentic systems appears as data dependencies, configuration coupling, hidden feedback, and changes in external services. Research on hidden technical debt in machine learning systems reminds teams to watch entanglement, feedback loops, and data dependencies rather than model code alone [10](#ref-4-10). Agents add tools, side effects, and long-lived state, which calls for stricter change tracking.

Periodic retrospectives map operational problems back onto the lifecycle. A poor fit with requirements returns to definition, boundary or contract issues to architecture, implementation defects to build, metric and data issues to evaluation, and monitoring or rollback issues to deployment. Locate the responsible layer first, then decide whether a prompt or another system component needs adjustment.

Organizations should also watch the human work. Approval backlogs, takeover time, frequent overrides, and recurring failures of the same kind may indicate a poorly drawn autonomy boundary or insufficient handoff information. Reducing headcount is not the only goal; well-placed human control can reduce high-impact risk.

### 4.7.8 Retirement is a formal lifecycle stage

Retirement may follow the end of a business process, a model or tool losing support, unacceptable risk, or replacement by a new system. The retirement plan should be defined before deployment, so that shutting a service down does not leave live credentials, orphaned tasks, unmaintained logs, and confused users behind.

Retirement freezes new tasks, resolves in-flight state, notifies users and owners, revokes model and tool credentials, archives or deletes data, preserves necessary audit evidence, and confirms that no downstream system still depends on the interface. Closing the front end is not enough; background workers and scheduled jobs must be checked as well.

When migrating to a new system, state and event conversions need version and semantic validation. An unknown legacy state must not map to success by default, and unfinished high-impact tasks require manual checking. After migration the old system stays read-only or is destroyed according to policy.

Retirement also requires acceptance. The owner confirms that there are no new calls, credentials are invalid, data handling complies with policy, users have an alternative path, and incident and decision records are archived. Retirement evidence enters the lifecycle index to support future audits and reuse of lessons.

### 4.7.9 Composition of the engineering launch package

The engineering launch package consists of the requirement responsibility card, `architecture_decision_record.md`, `lifecycle_gate_checklist.md`, the evaluation and risk handoffs, and `ch04_review_log.md`. The requirement responsibility card unifies goals, boundaries, roles, and acceptance; the ADRs preserve candidate options and the basis for the choice; the gate checklist maintains entry, exit, and return conditions for the five stages; the evidence handoffs connect to Chapters 26–30; and the review log records findings, fixes, and reacceptance.

These materials reference one another through stable identifiers. For example, an ADR cites the corresponding `Goal`, risk item, and experiment card; gate entries cite the evidence index; and review findings cite the decisions and acceptance conditions that need revision. Implementers, evaluators, and operators can therefore trace from their own entry point back to the same system boundary (Table 4.16).

<a id="tab-4-16"></a>

**Table 4.16** Composition and verification focus of the engineering launch package

| Component | Main content | Verification method | Main purpose |
| --- | --- | --- | --- |
| Requirement responsibility card | Goals, boundaries, roles, evidence, and acceptance | Requirements review | Unify system value and responsibility boundaries |
| `architecture_decision_record.md` | Candidates, trade-offs, choice, rejections, and triggers | Independent architecture review | Preserve the decision basis and re-review conditions |
| `lifecycle_gate_checklist.md` | Entry, exit, evidence, and return for the five stages | Gate recheck | Control stage progression and return of gaps |
| Evaluation and risk handoffs | Questions and evidence needed by Chapters 26–30 | Recipient confirmation | Connect design, experiments, and production governance |
| `ch04_review_log.md` | Findings, fixes, ownership, and recheck | Independent recheck | Form a chain from finding closure to reacceptance |

The launch package is complete when each role can work independently from the same goals, interfaces, and gates, and knows which stage to return to when a gap appears. The next subsection uses Table 4.17 to test this capability from the perspective of the people who use the materials.

The [purchase-draft launch package in the companion resources](../asset_contract.md) provides the design decision records and lifecycle gates for the same example. Each record can be traced by stable ID to its return conditions, accountable roles, and recheck evidence.

### 4.7.10 A package readiness review checks cross-role executability

Before the package is submitted, a developer, an evaluator, and an operator should each run a tabletop walkthrough. The developer decides from requirements and interfaces which controls to implement; the evaluator designs tasks from goals and the failure catalog; the operator decides from events and terminations how to alert and take over. If any of the three needs verbal clarification from the author, the package is not finished.

The walkthrough uses one normal path, one permission-denial path, one tool-timeout path, and one cancellation path. Participants name the object read, event produced, owner, and evidence at each step; any “the system handles it” is pursued until the specific component and rule are named.

The readiness review also checks consistency across documents. An ADR selects a fixed workflow while the architecture diagram shows the model freely controlling tools; requirements prohibit submission while the tool registry exposes submission permission; evaluation defines success as draft creation while monitoring records only model replies. These conflicts should be resolved before the build.

<a id="tab-4-17"></a>

**Table 4.17** Engineering launch package readiness check

| User role | Must be able to answer independently | Failure signal | Return location |
| --- | --- | --- | --- |
| Developer | Which interfaces, gates, errors, and terminations to implement | Relies on verbal explanation or invents fields | Definition/architecture |
| Evaluator | How success, violations, budget, and risk slices are adjudicated | Denominators, evidence, or failure handling unclear | Definition/evaluation protocol |
| Operator | Who handles alerts; how to take over, roll back, and close | Metrics without runbooks or ownership | Architecture/deployment |
| Approver | What evidence is shown and what scope can be approved | Only the model's rationale or a global confirm button | Definition/safety design |
| Releaser | Whether release unit, dependencies, and rollback are complete | Only application code can be rolled back | Build/deployment |

The review conclusion likewise uses pass, conditional pass, or return, with conditions bound to an owner and a date. The package can still change after entering implementation, but changes must go through impact analysis, update the affected materials, and notify all users; verbal synchronization is not enough.

## Chapter summary

System version, task distribution, and operating environment delimit the scope of evidence. Even at equal expected loss, the concentration of harm can change intervention and release decisions.

The agentic system lifecycle extends the functional verification of a prototype into complete requirements on system evidence, action boundaries, and failure handling. Definition, architecture, build, evaluation, and deployment respectively establish goal accountability, control structure, runnable assets, acceptance evidence, and operational capability; every stage has entry criteria, exit artifacts, an owner, evidence, and a return path. Monitoring, change, and retirement after deployment keep feeding back into these stages.

Modularity, observability, reproducibility, and safety become acceptable only when they take shape as interfaces, fields, tests, events, and responsibilities. Loop engineering organizes models and tools through state, observation, action, feedback, verification, and termination, and budgets, cancellation, approval, and verification failure hold the same control standing as normal actions.

Option selection must pass hard gates on permissions, termination, and recovery before capability, cost, latency, reliability, and risk are compared. The fault-deletion cases show how review finds missing replay, missing authorization, or a missing cost ceiling, and assigns each finding an owner and reacceptance conditions. The engineering launch package connects these decisions, gates, and evidence so that implementation, evaluation, and operations can proceed along the same lifecycle.

## References

<a id="ref-4-1"></a>

[1] Amershi S, Weld D, Vorvoreanu M, Fourney A, Nushi B, Collisson P, Suh J, Iqbal S, Bennett P N, Inkpen K, Teevan J, Kikin-Gil R, Horvitz E (2019) Guidelines for Human-AI Interaction. In: Proceedings of the 2019 CHI Conference on Human Factors in Computing Systems, pp 1–13. <https://doi.org/10.1145/3290605.3300233>.

<a id="ref-4-2"></a>

[2] Bass L, Clements P, Kazman R (2021) Software Architecture in Practice, 4th edn. Addison-Wesley. ISBN 9780136886099. <https://www.informit.com/store/software-architecture-in-practice-9780136886099>.

<a id="ref-4-3"></a>

[3] Beyer B, Jones C, Petoff J, Murphy N R (eds) (2016) Site Reliability Engineering: How Google Runs Production Systems. O’Reilly Media. <https://sre.google/sre-book/table-of-contents/>.

<a id="ref-4-4"></a>

[4] DORA (n.d.) [Working in small batches](https://dora.dev/capabilities/working-in-small-batches/).

<a id="ref-4-5"></a>

[5] ISO/IEC/IEEE (2022) 42010:2022 Software, systems and enterprise — Architecture description. [IEEE Standards Association](https://standards.ieee.org/ieee/42010/6846/).

<a id="ref-4-6"></a>

[6] ISO/IEC/IEEE (2023) 15288:2023 Systems and software engineering — System life cycle processes. [IEEE Standards Association](https://standards.ieee.org/ieee/15288/10424/).

<a id="ref-4-7"></a>

[7] Leveson N G (2012) Engineering a Safer World: Systems Thinking Applied to Safety. MIT Press. Electronic edition. ISBN 9780262298247. <https://doi.org/10.7551/mitpress/8179.001.0001>.

<a id="ref-4-8"></a>

[8] National Institute of Standards and Technology (NIST) (2022) Secure Software Development Framework (SSDF) Version 1.1. NIST Special Publication 800-218. <https://doi.org/10.6028/NIST.SP.800-218>.

<a id="ref-4-9"></a>

[9] National Institute of Standards and Technology (NIST) (2023) Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1. <https://doi.org/10.6028/NIST.AI.100-1>.

<a id="ref-4-10"></a>

[10] Sculley D, Holt G, Golovin D, Davydov E, Phillips T, Ebner D, Chaudhary V, Young M, Crespo J-F, Dennison D (2015) Hidden Technical Debt in Machine Learning Systems. Advances in Neural Information Processing Systems 28:2503–2511. <https://proceedings.neurips.cc/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html>.
