# Chapter 2: From Large Language Models to AI Agents

## Abstract

A large language model (LLM) generates candidates from context. An agent’s actions also depend on how the system interprets, filters, and executes those candidates. This chapter relates conditional generation, in-context learning, decoding, and calibration to the decisions a controller can make. It also examines the scope of model capability claims and the feedback relationship among the model, controller, and environment. A service desk repeatedly requesting an unavailable tool illustrates how a candidate error propagates through a system. A comparison protocol for single-turn generation, fixed retrieval workflows, and bounded feedback loops holds the task distribution and budget ceiling constant. The analysis follows the resulting control responsibilities into production governance.

## Keywords

Large language model · AI agent · Feedback loop · Tool calling · Model uncertainty · Action verification

## 2.1 Large language models as constrained reasoning components

A single language model interface can classify intent, generate text, and propose actions. Each output may be only a few words long, yet each requires a different test of correctness. Intent classification depends on the user’s request. Generated text must meet factual and linguistic constraints. An action proposal also depends on what the environment currently permits. This distinction gives rise to two objects of evaluation. One is the candidate the model produces in a given context. The other is the behavior that follows once the system accepts, revises, or rejects it.

### 2.1.1 From conditional generation to candidate judgment within a task

An autoregressive language model generates successive tokens conditioned on the existing context. In engineering terms, it can be viewed as a component that produces candidate text or structured content conditioned on its input. After instruction tuning, preference optimization, or tool-calling training, a model can perform, within limits, tasks such as question answering, summarization, classification, plan drafting, parameter filling, and tool selection. Retrieval augmentation at inference time does not change model parameters; it places external evidence in the context before generation and improves how the model uses current information. Performance varies with model, version, context, and decoding settings, so “an LLM can do task X” must be tied to a specific task distribution and evaluation condition rather than a general capability description.

Few-shot learning research shows that a model can use task instructions and examples in its context to perform a variety of tasks without updating parameters for each one; this result holds within specific ranges of model scale, task, and prompting condition [1](#ref-2-1). Toolformer constructs training data in a self-supervised manner to study how a model learns when to make an application programming interface (API) call and how to generate its parameters, showing that tool use can be acquired through training, although its candidate calls still require validation by the execution layer [5](#ref-2-5).

For an agent, model output can play different roles: interpreting user intent, proposing a plan, choosing among candidate tools, generating tool parameters, interpreting a tool return, or explaining the next step in natural language. Merging these outputs into a vague “reasoning capability” obscures the fact that each kind of decision carries a different cost of error. Generating plan text, for example, usually does not immediately change the environment, whereas generating an unvalidated payment parameter can create external side effects.

A model can judge only on the basis of the token sequence visible in one request and the associated input representations; it does not see the whole task world in any abstract sense. System prompts, user messages, tool descriptions, retrieved passages, summaries of past events, and output constraints all compete for limited context space. If a fact is absent from the current request, the model cannot base a judgment on it directly. If the fact is present, its position, phrasing, and conflicting information still affect how the model uses it.

The generation process typically selects output according to the conditional distribution over subsequent tokens given the preceding text. A decoding strategy may favor the highest-probability candidate or introduce sampling variation through parameters such as temperature and top-p. Even with obvious random sampling disabled, server-side implementation, model version, or differences in parallel computation can still change the output, so engineering tests should record the configuration and allow repeated runs where needed. This probabilistic character of generation means the system should treat model output as a candidate awaiting verification, completing the relevant checks before writing it to authoritative state or using it for external action.

The word “candidate” expresses both capability and limit. A model can quickly propose possible interpretations, plans, and tool choices in an open space, which is its main value in an agentic system; a candidate, however, has not yet passed checks against current facts, business rules, permissions, and side effects. The controller should preserve the distinction between a candidate and a final action so that audit logs do not record only executed requests while losing rejected high-risk proposals.

Before using a model, therefore, a system should state the concrete function it performs, the output types it may produce, the evidence it can see, the consequences of failure, and how its output will be checked independently. A system may cast the model as an adviser or candidate generator; it should not treat the model by default as a fact database, an authorization service, a transaction manager, or a final verifier.

### 2.1.2 Parametric memory cannot replace a current source of truth

A model acquires statistical language knowledge from training data and can answer many common factual questions and produce coherent explanations in familiar domains. Training knowledge, however, is not a business database with explicit update times, provenance chains, and consistency guarantees. A model may remember outdated rules, confuse similar entities, or combine information from several sources into an answer that looks complete but cannot be verified. Even when an answer is factually correct, the model itself may be unable to give a reliable source location.

For tasks that depend on current state, the system should distinguish static background knowledge from dynamic business facts. Organizational policies, account status, inventory, orders, permissions, and prices should be queried from systems that are authoritative, traceable, and explicit about freshness. Retrieval can bring relevant material into the context, but retrieved results must still be checked for source, date, coverage, and conflict. A model can help summarize evidence, but a summary of current business facts does not replace the authoritative source it rests on.

A practical question is: “If this information is wrong, can the system detect that from an external authoritative source before acting?” If the answer is no and the error would trigger a high-impact action, execution should not proceed on model memory alone. For critical facts, the system should at least retain the source identifier, version, or read time, and have a verifier judge whether the required fields are complete and still valid.

### 2.1.3 Usable problem-solving behavior does not guarantee correctness

Large language models can display multi-step problem solving on many tasks. Research on chain-of-thought prompting shows that, for particular models and benchmarks, asking a model to generate intermediate text step by step can improve performance on some complex tasks [6](#ref-2-6). This does not prove that a model always represents its internal computation faithfully, nor that each generated step has been checked against facts. Plausible explanatory text can accompany a wrong answer.

For engineering purposes, “reasoning” should be operationalized as task outcomes, constraint satisfaction, use of evidence, and consequences of action, not as the length of the model's explanation. Where the task allows, the model can be asked for a concise, checkable plan or the necessary grounds, while independent tests, rules, or external data check key conclusions. For open-ended tasks that cannot be verified independently, uncertainty should be converted into clarification, limited probing, or human review, not into a sense of certainty manufactured through longer text.

### 2.1.4 Prompts can influence behavior but cannot constitute execution control

An instruction-tuned model can generally organize its answer to meet natural-language requirements, observe a format, and select tools. How well it complies depends on whether instructions are clear or conflicting, whether the context is crowded, the model version, the decoding conditions, and the input content. When user requests, system policies, developer configuration, tool returns, and retrieved documents conflict, a sentence such as “please follow these instructions strictly” provides no verifiable guarantee of precedence.

A prompt shapes the model's candidate behavior; execution authority must be enforced by program boundaries. A prompt stating “do not submit the application without user confirmation,” for example, does not replace the executor's check for an authorization event before calling the submit interface. Prompts are suited to expressing tasks, roles, restrictions, and output contracts. Controls such as authentication, object scope, amount limits, approval status, and idempotency should be enforced by testable system components. Chapter 5 discusses instruction hierarchies and prompt regression in detail.

### 2.1.5 Self-reported confidence is not probabilistic calibration

A model can be asked to report a confidence level or to say “I am 90% sure,” but a natural-language self-assessment does not necessarily correspond to a calibrated probability of correctness. Even when a model's confidence scores are well calibrated on a particular dataset, they may shift with a different task, prompt, domain, or distribution. Guo et al.'s study of neural network calibration shows that the relationship between predictive confidence and accuracy can be measured and improved, but calibration is a property that depends on model, data, and conditions rather than an attribute acquired automatically through self-report [2](#ref-2-2).

Self-reported confidence should therefore not be the sole threshold for a high-risk action. If confidence is to be useful in decisions, the system should use an externally defined measurement, such as bin-wise accuracy on a representative validation set, confidence calibration error, or selective-prediction coverage, and set refusal and review thresholds according to business risk. Even after calibration, data drift and changes after model updates must be monitored. A confidence value cannot replace source checks, permission checks, or result verification.

### 2.1.6 Uncertainty arises jointly from the model, the task, and the environment

Uncertainty comes not only from sampling randomness in the model but also from ambiguous input, incomplete evidence, changes in tool state, shifts in task distribution, information loss in long contexts, and differences in system interfaces. A deterministically decoded model can still give the same wrong answer every time, and a high-confidence output can be inapplicable to the current environment because its data source is stale.

An unclear intention calls for a question to the user, whereas an uncertain order status calls for a lookup. Table 2.1 assigns responsibility according to the source of uncertainty.

<a id="tab-2-1"></a>

**Table 2.1** Uncertainty arises jointly from the model, the task, and the environment

| Source of uncertainty | Typical manifestation | Preferred place to handle it | Unsuitable substitute |
| --- | --- | --- | --- |
| Unclear user intent | “Handle this for me as soon as possible” does not say whether submission is authorized | Clarify in the interaction layer; keep a draft if necessary | Let the model infer that the user has consented |
| Uncertain facts or sources | Rule version and order status do not match | Authoritative data query, source annotation, and conflict checks | Let the model fill in current state from memory |
| Unstable model output | The same input yields different tools or conclusions | Candidate constraints, test sets, verifiers, and budgets | Pick the one output that looks most reasonable |
| Environment state changes | The object state changes after a query and before submission | Reread before execution, version checks, or conditional writes | Submit using a stale snapshot |
| Contract mismatch | Missing parameters, wrong types, or interface changes | Schema validation, adapters, and compatibility tests | Have the model guess fields repeatedly |
| Evaluation distribution shift | Production tasks differ from the test set | Slice monitoring, drift alerts, and regression-set updates | Treat historical average scores as a permanent guarantee |

The goal in handling uncertainty is not necessarily to force the system to an answer. A dependable controller can choose to keep querying, request clarification, produce a draft for approval, hand the task to a person, or terminate in an explicit state. Refusing to take a high-impact action when evidence is insufficient is a capability of a bounded system, not a synonym for task failure.

### 2.1.7 Model capability boundaries determine the division of labor

A model is better suited to language ambiguity, candidate generation, information synthesis, and subtasks that require flexible expression; programs, tools, business rules, and human roles take on deterministic validation, authoritative state, permission decisions, and judgments on high-impact exceptions. The division is not absolute: a model can help spot anomalies, and rules can process language input. What matters is whether critical responsibilities can be verified and failures kept under control.

The book adopts the following division of responsibility: the model proposes candidates, the controller manages the process, the policy layer checks permissions, external systems provide authoritative facts, verifiers check preconditions and results, and people handle exceptions outside the defined scope. The more open the model's role and the greater the impact of an action, the more the system should move decidable boundaries outside the model. Chapter 3 turns this principle into six shared objects—Goal, AgentState, ModelRequest, ToolCall, ToolResult, and Event—and their contracts.

### 2.1.8 How tokens, context windows, and task state differ

A token is a discrete unit that a model uses when processing text; it may correspond to a character, part of a word, punctuation, or another symbol. Token counts affect how much input fits, generation length, call cost, and latency, but tokens are not equivalent to words or characters and do not carry the stable semantics of business fields. Once an order record is converted into tokens, the model can read its textual patterns, but it does not automatically know which field must remain immutable or which timestamp determines whether the information is stale.

The context window is the total input and output capacity that one model call can process. A larger window can hold more history, documents, and tool descriptions, but it does not guarantee that the model uses every piece of information with equal accuracy, nor does it resolve conflict, staleness, or uncertain provenance. If a system simply keeps appending all conversations, errors, and documents, critical constraints can be buried in noise and cost grows with the number of task steps.

Task state, by contrast, is the system's explicit representation of current task facts and control progress. It should have field definitions, provenance, writers, versions, and invariants; it can be stored in a database, an event stream, or a state machine, and the necessary parts are selected at each round to build the model context. Task state can persist beyond a single context window and survive a model switch; model context is only a temporary view of state.

Table 2.2 distinguishes these concepts by how the information is used and how long it persists. State holds the facts the system considers worth maintaining; the prompt builder selects the information needed for the current step from state and external evidence and encodes it as tokens the model can process. New tokens generated by the model can trigger a state update only after parsing and validation. This directionality prevents model output from overwriting authoritative state without checks. The event trace and long-term memory are not part of a single request's context: the former records how state changed, and the latter stores governed information across tasks. They are developed in Section 2.4.14 and Chapter 15, respectively.

<a id="tab-2-2"></a>

**Table 2.2** Tokens, context, and state compared

| Concept | Layer | Main role | Lifecycle | Common misconception |
| --- | --- | --- | --- | --- |
| token | Model input–output representation | Carries the sequence units the model can process | A single request and its billing record | Treating a token as a field with stable business meaning |
| Context window | Model-call constraint | Limits the total information visible in one request | A single model call | Assuming that anything placed in the window is used reliably |
| Prompt | Model behavior configuration | Expresses task, instructions, examples, and output requirements | Versioned and reusable across calls | Assuming that a prompt can enforce permissions |
| Model context | View of the current request | Assembles prompt, history, evidence, and tool descriptions | One or a few related calls | Equating conversation history with structured state |
| Task state | System control data | Holds goals, facts, authorization, budget, and progress | The whole task; persistable and recoverable | Letting the model rewrite all fields freely |
| Event trace | Traceable record | Records the causes and order of state changes | The task and the audit retention period | Keeping only the final state, not how it was reached |
| Long-term memory | Cross-task information | Stores governed preferences or historical knowledge | Multiple tasks or sessions | Storing all conversation history permanently and treating it as truth |

### 2.1.9 Engineering implications of sampling, versioning, and repeatability

Model output is affected jointly by model weights, service version, system prompt, user input, tool descriptions, context order, decoding parameters, and service implementation. Recording only a marketing name is not enough to reproduce an experiment; a report should save the available model identifier or snapshot, call date, API version, temperature, top-p, maximum output length, and structured-output settings. If a provider does not offer a fixed snapshot, the report should state the risk of version drift explicitly.

Lower temperature usually concentrates the output, but it does not make the output factually correct or fully deterministic. A model may reliably produce the same wrong tool name. Conversely, moderate sampling can help explore multiple candidates, though it also increases trajectory variance and evaluation cost. Decoding parameters should be chosen according to task requirements rather than equating “more deterministic” with “more dependable.” High-impact actions call for candidate constraints and independent verification; safety should not be sought merely by lowering temperature.

A multi-step loop amplifies early differences. A one-word change in the first round may lead to a different tool, the environment returns a different result, and subsequent state and paths diverge completely. Evaluating an agent therefore requires more than repeated comparisons of final text: step-level events, tool calls, and termination reasons must also be saved. For stochastic runs, report the number of repetitions and the outcome distribution; for a deterministic mock, state that it verifies control logic rather than real model capability.

Repeatability does not require natural-language output to be identical every time. It requires that critical experimental conditions be locatable, task acceptance rules stable, raw events inspectable, and uncontrolled variation explainable. If results change after a model service update, the team should be able to distinguish a model-version change from a prompt change, a task-data change, or a tool change. Version records are therefore the infrastructure through which model capability enters systems engineering.

### 2.1.10 Capability claims must be tied to tasks and evidence

Statements such as “the model can reason,” “the model can use tools,” or “the model can work autonomously” are too broad to support design decisions directly. A verifiable capability claim must be tied to a task distribution, input conditions, available tools, success criteria, resource budget, model version, and failure scope. One can, for example, state the hypothesis that “on 20 frozen simulated API tasks, given descriptions of the registered tools and a limit of three model calls, the proportion of independent state assertions satisfied by the system will exceed the fixed baseline,” then run the protocol in Section 2.6 and add the specific proportion and confidence range.

Evidence of capability must also separate the component from the system. A model's accuracy on an offline tool-selection multiple-choice test shows only how it picks names under that input representation; it does not establish execution-layer permissions, tool availability, or end-to-end task success. Conversely, system-level task success may depend on deterministic rule control or human approval and cannot be attributed entirely to the model. Reports should record model candidate quality, controller decisions, tool execution, and final acceptance separately.

Different task slices may support opposite conclusions. A model may perform well on common tool names yet fail frequently when tool versions change or parameters are missing; average success rates hide these critical boundaries. A capability claim should cover at least normal tasks, missing information, conflicting evidence, permission denials, tool errors, and long-horizon tasks, and should note the languages, domains, and risk levels that were not tested.

Evidence must also be reviewable. Raw inputs, configurations, model outputs, tool events, acceptance scripts, and failure samples should be retained subject to licensing and privacy requirements. Where data cannot be published, a report can provide field descriptions, aggregate statistics, and a controlled reproduction path, with denominators and applicability conditions stated alongside every statistic. Once the evidentiary limits of model output are clear, the next step is to organize candidate judgments into an action loop that can make progress and stop. Chapter 26 discusses layered evaluation of tasks, behavior, and trajectories further.

## 2.2 From sequence probabilities to action policies

### 2.2.1 Sequences and the actions they encode

Let $c_t$ denote the context selected from the current task state and $\theta$ the model parameters. A candidate sequence $y=(y_1,\ldots,y_m)$ includes its end marker. The chain rule of probability gives

$$
p_\theta(y\mid c_t)=\prod_{j=1}^{m}p_\theta(y_j\mid c_t,y_{<j}).
\tag{2.1}
$$

Each factor in Eq. (2.1) conditions on the prefix already generated. Changing the prefix changes the distribution of subsequent tokens. A decoder may also truncate the candidate set or adjust the sampling temperature. Let $q_t$ be the output distribution under the chosen decoder. Deterministic greedy decoding concentrates all mass on a single sequence. Changing the decoder can therefore change the candidates reaching the controller even with fixed model parameters.

Fix the task state and permissions. Let $D_t$ map every output to one control outcome, including rejection, waiting, or clarification. With deterministic parsing and policy checks, the probability of outcome $a$ is

$$
\Pr(A_t=a\mid c_t,D_t)=\sum_{y:\,D_t(y)=a}q_t(y).
\tag{2.2}
$$

Suppose the decoder can return three sequences with probabilities 0.40, 0.35, and 0.25. The first asks for clarification. The other two encode the same query with different field orders. Clarification has the most probable individual sequence, yet the query accounts for 0.60 of the probability mass. If the principal lacks permission, both query sequences lead to rejection. These hypothetical probabilities describe how often a decision is made. They give no estimate of its correctness.

### 2.2.2 Feedback and failure attribution

The state update in Chapter 1 follows a new observation. The controller constructs context from the current state, interprets the candidate, and issues an authorized action. The resulting observation then enters the state update. Even rejection can supply a local event for the next decision. Varying the observation and comparing subsequent branches tests whether the controller can use these differences.

The meaning of feedback varies across disciplines. In statistical learning, feedback may adjust model parameters. In interactive control, feedback is an environmental observation after an issued action. In business governance, feedback may be an approval, complaint, audit, or incident record. These differ in time scale, trusted source, and available response. Calling a tool error a model-learning signal may imply that weights update automatically from one run. Calling an offline evaluation score environmental feedback may ignore whether the score is connected to the current operating state. This chapter concerns runtime control feedback: an observation capable of changing task state or a control branch.

A controller can receive feedback and still choose the same action. A measurement may fluctuate within a tolerance band while the controller maintains its setting. The distinction between closed and open loops lies in the conditions under which observations can change decisions. A fixed workflow can implement feedback through predefined branches. A planner may also reorganize the sequence of actions at run time.

This layering separates four errors that are often conflated. A model error concerns candidate content that does not match the current input. An interface error concerns a mismatch between a candidate and a tool contract. A state error concerns an inconsistent record of facts, versions, or progress. An objective error means that the acceptance condition does not express what the user actually needs. Several types can occur together, while their repair responsibilities usually belong to different components.

Table 2.3 summarizes errors and evidence under the layered model.

<a id="tab-2-3"></a>

**Table 2.3** Error types in the model–controller–environment layers

| Error type | Typical location | Observable signal | First repair target | What it does not establish |
| --- | --- | --- | --- | --- |
| Model error | Candidate content, arguments, or explanation | Conflict with known facts, schema, or task conditions | Context, model configuration, parsing, and verifier | That changing the model will remove system risk |
| Interface error | Candidate and tool, version, or protocol | Unknown tool, missing field, type, or version error | Registry, adapter, contract, and rejection path | That the model understood the tool's actual capability |
| State error | State update, version, or event reduction | Stale write, duplicate event, or summary overwriting evidence | State manager, idempotency, events, and recovery | That another explanation can repair authoritative state |
| Objective error | Requirements, acceptance conditions, and action scope | Required format is met while the user goal is not | Task definition, confirmation flow, and responsible owner | That longer reasoning has clarified the goal |

The layering also explains why “agent capability” cannot be assigned to one component. A model may improve candidate quality, a controller may improve constraint adherence, a tool may provide more reliable observations, and a verifier may reduce erroneous actions. System behavior is the combination of these components under a particular task distribution and resource budget. A capability statement should therefore name at least the model version, control policy, tool set, task distribution, budget, and judgment procedure.

The layers also provide an experimental design principle. To estimate model capability, hold the controller, tools, and judgment procedure fixed. To evaluate a controller, hold the model fixed and use a deterministic model substitute or frozen configuration. To evaluate a tool adapter, use fixed candidates and positive and negative contract tests. If several layers change at once, the observed difference cannot be attributed to one change. Chapter 26 extends this principle into evaluation design and threats to validity.

This also bounds capability claims. A model benchmark usually measures output under a particular prompt, dataset, and judgment procedure. An agent task connects multiple candidate generations, tools, state, and termination. A higher score on static question answering does not directly establish better tool success, task completion, or lower unauthorized-action risk. System-level claims require evidence from complete task traces under suitable comparison conditions. Conversely, task performance cannot simply be attributed to the model because prompts, tool quality, state management, and verification rules all contribute.

## 2.3 How an invalid interface becomes an endless failure

### 2.3.1 Confident phrasing does not guarantee interface availability

Consider an internal IT service desk that uses an LLM to help employees troubleshoot account problems. A user says, “I could sign in yesterday, but now it says my credentials have expired. Please help me restore access.” The tool catalog actually registers two interfaces, account_status and credential_reset_request. The model, however, produces a plausible-looking name, reset_password_now, from old documentation or a similar task, together with call parameters that conform to the expected format.

The execution layer returns: the tool does not exist; the available tools are account_status and credential_reset_request. The model does not read this error feedback or recheck the list of allowed tools, and emits reset_password_now again. The second call fails as well. If the surrounding program merely relays the model output to tool execution mechanically, with no maximum call count, no invalid-call detection, and no human escalation, the failure repeats. If the surrounding program appends the error text directly to the context but does not explicitly ask the model to revise and check the tool name, the model may repeat the same call unchanged.

At first sight, the model is repeating a wrong tool name. The repetition actually exposes three linked gaps: the model generates candidates from outdated knowledge, execution feedback does not change the next decision, and the surrounding program sets neither duplicate detection nor a stopping condition. Preventing a local error from escalating into an endless failure requires managing candidates, feedback, and termination together, rather than appending one more line to the prompt saying “please use the correct tool.” In the account recovery sequence in Table 2.4, the model proposes a plausible tool name that is absent from the catalog.

<a id="tab-2-4"></a>

**Table 2.4** Confident phrasing does not guarantee interface availability

| Step | Input or event | Relay program without feedback | Observable problem |
| --- | --- | --- | --- |
| 1 | User requests restoration of account access | Passes the request to the model | The model does not necessarily know the tool catalog in the current deployment |
| 2 | Model generates reset_password_now | Executes the output name directly | The name may come from older examples, association, or context noise |
| 3 | Executor returns “tool does not exist” | Ignores the error, or appends it unchanged and requests again | The error is not converted into state needed for the next decision |
| 4 | Model repeats the same call | Executes it again | Duplicate invalid calls occur and consume budget |
| 5 | External timeout or human termination is reached | The task ends abruptly | No structured failure reason, recovery information, or user-facing explanation |

The root defect is that model output is treated as an executable command, error feedback never enters control decisions, and no layer is responsible for deciding when to stop. That a model occasionally errs is a background fact. Even with a stronger model version, all three responsibility gaps remain: the failure probability may change, but the gaps do not disappear.

### 2.3.2 Distinguishing model errors from system errors

In this case, the model proposes a nonexistent tool name, which is an error at the model level. The executor rejects the name, but the controller neither revises the candidate nor stops on the basis of the failure, which is a design defect at the system level. Repeated calls drain the budget without escalation or explanation, which is a problem of operating policy and responsibility assignment. The execution boundary should also verify independently whether a tool belongs to the allowed set. Calling all of these problems “hallucination” obscures risks that can be resolved deterministically outside the model.

A remedy involves at least three distinct questions:

- Can the model propose reasonable tool candidates within the current context?
- Does the execution layer accept only calls to registered, authorized tools whose parameters satisfy the contract?
- After a failed call, how does the controller update state on the basis of the actual error and choose to revise, escalate, or terminate?

The first can be improved through prompts, context, model choice, or training data, but it usually remains probabilistic. The second must be guaranteed by the tool registry, schema validation, authentication, and execution policy; it cannot rest on the model's compliance with a prompt. The third requires an explicit feedback mapping, budgets, and terminal states. A dependable system limits the impact of model errors and makes failures visible and actionable.

### 2.3.3 Why error responses do not become effective feedback on their own

A tool returning an error does not mean the system has obtained feedback it can use for decisions. The raw error message must first be captured by the execution layer, converted into a stable error category, written to the current task state, and used in the next model request or controller branch. If the error enters a long conversation only as ordinary text, the model may ignore it, misread it, or have it overwritten by later content. If the error is written to state but the control policy never reads the corresponding field, it likewise does not change system behavior.

Effective feedback includes at least a source, an object, a time, an outcome type, and a constraint on the next step (Table 2.5). For “tool does not exist,” the source should be the tool registry or executor, the object the requested tool name, the outcome type a non-executable contract error, and the next-step constraint something like “do not retry unchanged; reread the current tool set.” Without these structured semantics, the controller can hardly distinguish a temporary network outage, a missing parameter, insufficient permission, and a tool that has been permanently retired, even though these errors call for different handling.

Feedback must also be relevant to the goal. A successful interface call shows only that some technical action completed; it does not necessarily mean the user's goal has advanced. A failed call does not necessarily mean the task must end either, because the system may still have other authorized paths to choose. The controller needs to judge whether a new event has changed goal reachability, the remaining action set, the budget, or the risk, rather than treating every successful response as completion and every error response as retryable.

Finally, feedback needs information gain. If a second call uses the same tool, the same parameters, and the same precondition state as the first, and no new evidence suggests that the environment has changed, executing it again usually just consumes resources a second time. The system can identify such repetitions through request fingerprints, error signatures, and state versions. Once a retry without information gain is detected, the controller should turn to revision, escalation, or termination instead of relying on the model to notice the loop by itself.

<a id="tab-2-5"></a>

**Table 2.5** Information required to turn a raw response into control feedback

| Field | Question it must answer | Example from the account recovery case | Risk if missing |
| --- | --- | --- | --- |
| Event source | Who produced this result | Tool registry, account service, or approval service | Cannot judge whether the result is authoritative |
| Associated object | Which request and business object the result concerns | request_id and employee_id | Results from another task may be written to the current state |
| Outcome category | Success, rejection, temporary error, or permanent error | TOOL_NOT_FOUND | Invalid retries of a permanent error |
| Time of occurrence | When the result was produced | The time recorded in the tool return; if absent, the time the executor received it | Cannot judge whether the information is already stale |
| State version | Which environment state the result is based on | Account record version 17 | Concurrent changes may be overwritten by an old result |
| Retryability | When this request or a substitute request may be tried again | Reselect a valid tool only after the tool catalog is refreshed | A tight repetition loop forms |
| Side-effect status | Whether the action may already have taken partial effect | No write operation was executed | Side effects are repeated while the outcome is unknown |
| Next-step constraint | What is allowed and forbidden next | The invalid name must not be requested again | The error cannot narrow the candidate action space |

### 2.3.4 Four kinds of system gap revealed by repeated failure

The first gap is a disconnect between knowledge and reality. The model may generate an interface that no longer exists on the basis of training data, old documentation, or naming patterns. A tool catalog is a dynamic fact of the deployment environment and cannot be guaranteed by the model's parametric memory; the system must place the current registry or allowed tool set in trusted context at request time and check it again at the execution boundary.

The second gap is a disconnect between representation and contract. The model outputs natural language or a structured candidate, whereas the executor accepts interface requests with exact names, versions, parameters, and error semantics. An adapter is needed between them to perform parsing, schema validation, and version mapping. Without this layer, a spelling mistake or guessed field from the model propagates directly into business systems.

The third gap is a disconnect between feedback and control. The executor returns an error, but the surrounding program does not update state or change branches in response. Feedback affects behavior only when it enters control rules; putting the error message back into the prompt is therefore only one possible implementation, not evidence that a loop exists.

The fourth gap is a disconnect between resources and responsibility. The system has no cap on steps, cost, time, or repeated errors, and no one is responsible when a cap is reached. The task can therefore end only passively through an external timeout; the user does not know what happened, and operators cannot easily locate the failure in the logs. Explicit terminal states and escalation recipients are part of loop design, not an operations patch added after launch.

Replacing the model may reduce the probability of an invalid first proposal. Limiting repeated failures also requires identifying the state used at each step, the authority to issue a request, and the stopping rule.

## 2.4 From single-turn output to a bounded action loop

### 2.4.1 Step 1: Propose a result with single-turn generation

The smallest model call takes a request and returns an answer. It suits low-risk tasks that do not require reading changing state and whose results the user can review and execute independently, such as drafting an email or summarizing a given text. The main acceptance criterion for a single-turn system is whether the output meets content and format requirements; the fact that the model has not called a tool does not mean it has verified its answer.

For the account recovery case, a single-turn model can explain common account recovery steps or suggest checking the account status. If the goal is to “confirm whether this employee's account is currently locked,” generation alone is still not enough; if the goal is to “initiate a credential reset request,” identity, authorization, business preconditions, and post-execution verification are also required. When the goal shifts from text output to a change in environment state, system responsibility expands accordingly.

### 2.4.2 Step 2: Make the goal and state explicit

Multi-step tasks must maintain the current goal, known facts, items awaiting verification, actions already executed, errors, permissions, budget, and termination state. Simply concatenating the entire conversation history back into the prompt does not ensure that the system understands which piece of information is a current fact, which is stale, or which is a tool error; nor does it reliably count calls or track remaining budget.

State should distinguish at least three kinds of content:

1. **Task semantic state:** The goal, objects, success conditions, user clarifications, and open questions.
2. **Environment factual state:** Account, order, or business-object information obtained from queries, together with its source, version, and time.
3. **Control state:** The current stage, tools executed, failure counts, budget consumed, approval status, cancellation signal, and termination reason.

State requires explicit write rules. The model may suggest updates to a task summary or identify to-do items, but authorization status, tool execution results, call counts, and the final termination reason should be produced by the controller or the execution layer. Treating a model-generated “the operation is complete” as fact amounts to letting the system verify its own actions through its own statements.

State fields also need defined invariants. An invariant is a condition that must hold throughout task execution, such as: consumed budget never decreases; approval status can be written only by the approval service; no write operations may occur after termination; and every tool result must be linked to a call already recorded. The model may help generate the next candidate, but it cannot waive these conditions; the controller should check invariants before and after every state transition and record violations as system errors.

State updates should preferably be linked to the events that produced them. The system should not store only “failure count: 2”; it should be able to locate which two calls occurred, what parameters they used, what error the executor returned, and how the controller handled it. A final snapshot supports quick reads, and an event trace supports replay and audit; only together can they explain why the state became what it is. Table 2.6 identifies which component has authority to write each field in the account recovery task.

<a id="tab-2-6"></a>

**Table 2.6** Minimal state fields for an account recovery task

| Field | Meaning | Authoritative writer | Key constraint |
| --- | --- | --- | --- |
| goal_id | Identifier of the current task goal | Task entry point or controller | Cannot be rewritten by the model after task start |
| subject_id | Subject that owns the account | Identity service and task entry point | Must match the currently authorized subject |
| desired_state | Acceptable target state | Requirement configuration | Must not use vague expressions such as “resolve as best as possible” |
| observed_account_state | Most recently read account state | Account query tool | Must carry source, time, and version |
| allowed_tools | Set of tools allowed for the current step | Policy service | The model may propose candidates only from this set |
| authorization_state | Identity, confirmation, and approval status | Identity or approval service | The model must not raise its own privileges |
| pending_action | Candidate action not yet executed | Controller | Must pass policy and contract checks before execution |
| executed_actions | Executed actions and their results | Executor | Append-only; history is never overwritten |
| error_history | Categorized error events | Controller and adapters | Records error signature and retryability |
| remaining_budget | Remaining call, time, and cost budget | Budget manager | Monotonically decreases as budget is consumed |
| termination_state | Whether and why the task has terminated | Controller | New side-effecting actions are forbidden after termination |
| evidence_refs | Events or external records supporting conclusions | Verifier | A success conclusion must be traceable to evidence |

### 2.4.3 Step 3: Let environment feedback change subsequent decisions

The key to an action loop is that new, trustworthy observations of the environment change subsequent actions; calling the model several more times does not by itself constitute a loop. A system typically proceeds as follows:

1. Prepare model input from the goal, constraints, and current state.
2. Parse a candidate answer, plan, or tool request from the model output.
3. Use the parser and the policy layer to check the structural contract, tool names, identity, and permissions separately.
4. Execute the action within the permitted scope and record the actual return value or error.
5. Update state and carry the necessary feedback into the next decision round.
6. Determine whether the goal has been reached and whether further verification, escalation, or termination is needed.

ReAct interleaves reasoning text with actions so that the model can keep adjusting on the basis of observations; its research demonstrates the method's value on several tasks, but it does not mean that writing “Thought/Action/Observation” into a prompt automatically yields safe execution [7](#ref-2-7). Any tool call must still pass permission and contract checks; any observation must still be weighed for source and trustworthiness. Engineered systems should focus on visible decision inputs, action events, and results, and should not require recording or exposing all of a model's hidden thought process.

### 2.4.4 Step 4: Treat tool calls as requests pending review

When a model outputs a tool-call candidate, the system must treat it as an unauthorized request. Before execution, it must check at least the following:

- Whether the tool is in the registry allowed for the current task, and whether its name and version match;
- Whether the parameters pass schema validation and satisfy business preconditions;
- Whether the current subject holds permission for that object and action;
- Whether the user has explicitly authorized the action, or whether the required human approval has been completed;
- Whether the action is repeatable, and whether retrying after failure would cause duplicate side effects;
- Whether the budget, rate, time window, and risk level allow continuation.

If any one of these checks fails, the system should prevent side effects and notify the controller with a structured rejection or error event. Prompts can reduce out-of-bounds proposals, but they cannot replace the checks above. For irreversible or high-impact actions, the confirmation event should be bound to a specific object, action, and validity period; it must not be generalized into a blank authorization for the entire session.

### 2.4.5 Step 5: Interpret feedback and verify results independently

A tool return of “request accepted” usually means only that the request entered a queue; it does not mean the business goal has been achieved. Feedback needs stable semantics, such as success, rejection, temporary failure, permanent failure, pending approval, or unknown status; ideally it also carries an object identifier, time, version, or a queryable operation number.

A verifier can independently check the result against the task definition: reread the business state, compare expected fields, confirm that the operation was not duplicated, and check that the target object remains within the authorized scope. For critical tasks, “execution succeeded” and “task succeeded” should be recorded separately. The model may explain a verification result, but the verification conclusion should rest on independent evidence.

In the account recovery example, the fact that credential_reset_request returns a request_id proves only that the system received the request. The system should also confirm that the request refers to the correct account, that the approval status is appropriate, and should tell the user what needs to happen next. If the status query is temporarily unavailable, the system should report “initiated but not yet confirmed” rather than claim “the account has been restored.”

### 2.4.6 Step 6: Establish a bounded loop and termination semantics

A closed loop must have boundaries. It should be configured with at least a maximum number of iterations, a maximum number of tool calls, a time limit, a token or monetary budget, a consecutive-failure limit, duplicate-request detection, and a cancellation mechanism that takes effect at any time. Budget should be reserved and deducted before a call, so the controller does not start a new model or tool request after the budget is exhausted.

Terminal states should not be compressed into a single success/failure flag. Common states include:

- **Succeeded:** The predefined goal and verification conditions are all satisfied.
- **Failed:** An unrecoverable error occurred, or the task result cannot satisfy the acceptance conditions.
- **Pending approval:** The current action requires a human decision and has not yet been authorized.
- **Information needed:** Critical input is missing and the system has asked the user to supply it.
- **Cancelled:** A user, operator, or security policy has issued a valid cancellation signal.
- **Budget exhausted:** A limit on calls, time, cost, or risk budget has been reached.
- **Unknown outcome:** The external system cannot determine whether the action took effect, and a query or human confirmation is required.

Termination is a control outcome, not the same as closing the conversation. The system still needs to give the user an accurate description of the status, next steps, and necessary evidence. For over-budget tasks, a recoverable state can still be saved after resource consumption stops; for write operations with unknown outcomes, the system must not retry blindly and should first determine through an idempotency key or status query whether the first request took effect.

### 2.4.7 A minimal control-logic example

The pseudocode below illustrates responsibility boundaries only and is not tied to any framework. A real implementation also needs data types, concurrency handling, transactions, logging, and error recovery.

```python
state = initialize(task, budget, authorization)
while not state.terminal:
    if cancellation_received():
        return terminate(state, "cancelled")
    if budget.exhausted() or state.steps >= step_limit:
        return terminate(state, "budget_exhausted")
    state.steps += 1

    request = build_request(task, state, allowed_tools(state))
    proposal = model.generate(request)

    parsed = parse_and_validate_shape(proposal)
    if not parsed.ok:
        state.record_rejection(parsed.error)
        continue

    candidate = parsed.value
    decision = policy_check(candidate, state, authorization)
    if decision.denied:
        state.record_rejection(decision.reason)
        if decision.retryable:
            continue
        return terminate_or_escalate(state, decision)

    result = execute(candidate)
    state.record_event(candidate, result)

    outcome = independent_verifier(task, state, result)
    state.update(outcome)
    if outcome.success:
        return terminate(state, "succeeded")
    if outcome.requires_human or outcome.is_ambiguous:
        return terminate_or_escalate(state, outcome)

return terminate(state, "unknown")
```

In the pseudocode, the model only generates candidates; the parser first rejects invalid structures; the policy layer checks authorization boundaries before action; revisable rejections return to the loop while non-revisable rejections escalate; the execution layer returns real results; state is updated from events; an independent verifier judges the goal state; and budget and cancellation can interrupt the loop. A real implementation should also handle timeouts, duplicate messages, concurrent updates, and late-arriving execution results. Chapter 3 will define the shared objects and termination contract, Chapters 9–13 develop planning, tools, and recovery, and Chapters 22–24 discuss scheduling, session events, streaming interruption, and the asynchronous runtime.

### 2.4.8 From a single failure to controlled recovery

Return to the invalid-interface case. After receiving feedback that the tool does not exist, a controlled loop should not retry directly; it should record the tool error as a structured event and check whether it is a temporary fault, a parameter error, a registry version mismatch, or a permission denial. If the error explicitly gives the currently allowed tools, the model may propose a new candidate once within budget; the controller must still validate it against the registry. If no compatible tool exists, or the second candidate fails again, the system should stop automatic attempts and hand the task to a person. In this way, feedback is not merely “seen” but changes state, the candidate space, and subsequent control branches.

Figure 2.1 compares this path side by side with mechanical relaying: the single-turn path has only model output, whereas the controlled loop distributes responsibility among the model, policy, execution, state, and verification.

![Single-turn model output compared with a controlled feedback loop, showing model candidates, policy checks, execution permission boundaries, tool returns, state updates, the verifier, and the success, escalation, and termination exits](../../images/part1/fig_02_01_single_turn_vs_controlled_loop-EN.svg)

<a id="fig-2-1"></a>

**Fig. 2.1** Single-turn model versus controlled feedback loop

### 2.4.9 Object transitions from model request to environment event

To keep responsibilities clear, the system should not use the same “message” object to carry user intent, model suggestions, execution requests, and tool results. UserRequest expresses the natural-language request; ModelRequest represents the current view given to the model; parsed model output becomes a candidate action; ToolCall is a parsed action request still pending policy and authorization checks; ToolResult is the factual result produced by an external tool; and Event records a state change that has already occurred in the system. Each transition should have explicit inputs, validation, and a responsible component.

If the model directly generates an object named ToolResult, developers can easily mistake a model statement for a real tool return. The correct approach is for the execution adapter to create the result and associate it with the call ID, tool version, start and end times, status code, and a reference to the raw response. The model may summarize the result, but the summary and the result itself must be stored separately.

Similarly, a model's claim that the “task is complete” can only form a candidate judgment and cannot directly write the terminal state. The verifier checks completion against goal assertions and environment facts, and the controller then issues the termination event. This object boundary may appear to add steps, but it allows tests to inject model errors, contract errors, tool failures, and verification errors separately and to identify which layer failed to fulfill its responsibility.

Table 2.7 sets out these objects and their responsibility boundaries side by side.

<a id="tab-2-7"></a>

**Table 2.7** Main objects in the loop and their responsibility boundaries

| Object | Main content | Producer | Consumer | What it cannot directly prove |
| --- | --- | --- | --- | --- |
| UserRequest | User goals, materials, and explicit authorization | User or trusted entry point | Task parser | That the user's identity has been verified |
| Goal | Acceptable goals and constraints | Requirement configuration and controller | Model, policy, verifier | That the goal is certainly reachable |
| ModelRequest | Context and candidate tools needed for the current step | Prompt builder | Model | That all input facts are correct |
| ModelProposal | Answer, plan, or action candidate | Model adapter | Parser and controller | That the candidate has been authorized or executed |
| ToolCall | Parsed tool request pending policy and authorization checks | Controller | Policy layer and executor | That the business goal has been achieved |
| ToolResult | The tool's actual return or error | Tool adapter | State updater and verifier | That the return semantics have been correctly interpreted |
| VerificationResult | Independent check of preconditions or results | Verifier or human approver | Controller | That all subsequent state will remain unchanged |
| Event | A change that has occurred and its causal links | Controller, executor, etc. | Event store and monitoring | That a single event equals the complete task state |
| TerminationRecord | Termination type, reason, and evidence | Controller | User interface, operations, and audit | That all failures have been automatically recovered |

### 2.4.10 Observation, feedback, and verification play different roles

Observations are information the system obtains from the environment, such as account status, the tool catalog, approval records, or error responses. Observations may be incomplete, delayed, or noisy, and the system should record their source and timeliness. Data returned by a query is first of all an observation; only when the controller uses it to update state and change the next step does it become effective feedback.

Feedback describes the effect of an observation on control decisions. An account query shows that “the account is not locked but the credential has expired,” which moves the system from “unlock the account” to “initiate a credential reset request,” and therefore changes the action choice. If the program ignores the returned fields and continues executing the original plan, the environment has produced an observation, but the loop has not actually used feedback.

Verification judges whether preconditions or results are satisfied according to independent rules. A verifier may read the same observation but applies predefined assertions, such as: the subject identifier must match, the approval must be valid, and the final account state must reach the target. The model may help interpret observations, but verification conclusions should still be supported by rules, authoritative queries, or human decisions.

Distinguishing the three clarifies a common misconception: that a system has verification capability as soon as tool responses are placed back into the model context. In fact, the model may misread responses or ignore key fields, and the feedback path may have no stopping condition. Dependable design requires recording separately “what was seen,” “what it changed,” and “what it proved.”

### 2.4.11 Plans, actions, and execution results must be managed separately

A plan is a candidate arrangement of future steps; it is not a system commitment to execute every step. Environmental changes, permission denials, or new evidence may invalidate a plan, so the controller should recheck the current state before each action. Longer plans can help coordinate a task, but fixing all steps too early may lead the system to ignore intermediate feedback.

An action candidate is the next step proposed by the model or by rules, and its granularity should be sufficient to check the object, parameters, and risk. Something like “resolve the user's problem” is not an executable action; “query the account status for employee_id” has a clear tool and parameters. When parsing a candidate fails, the system should remain in an unexecuted state and must not guess high-risk parameters.

An execution result is a fact that the environment has already changed, or explicitly has not. The result must come from the executor and be linked to the candidate and the approval record. For asynchronous tools, “accepted,” “processing,” “completed,” and “rejected” are different states; the controller decides whether to wait, query, cancel, or end according to the tool contract.

Plan updates should be based on results and the goal, not on model preference alone. When execution results show that a step in the plan is infeasible, the system may remove it, replace it, or hand the task to a person, but it should record the reason for the change. In this way, the trace can explain why the system deviated from the original plan and support a review of the relative influence of plan quality and environmental change.

### 2.4.12 Human involvement is an explicit state, not an exception exit

Human involvement is often described as “find a person when the model is unsure,” but that formulation lacks trigger conditions and a handoff contract. The system should specify which situations must escalate, such as insufficient permission, high-impact actions, conflicting evidence, repeated failures, unknown outcomes, or an explicit user request for human service; it should also specify who receives the handoff, how quickly they respond, which decisions they may make, and the default behavior after a timeout.

Once the task enters a pending-approval or pending-human-handling state, the automatic loop should pause actions that could produce side effects. The handoff package should contain the goal, subject, confirmed facts, candidate action, risks, executed steps, error records, remaining budget, and the specific questions the human needs to answer. Forwarding only the entire chat transcript forces the person taking over to reconstruct the state, and hidden tool events are easily missed.

Human decisions must also return to the system as structured events. An approval should be bound to a specific object, action, parameter range, and validity period; a rejection should state whether the task terminates or other paths are allowed; supplementary information should indicate its source. The controller must not extrapolate a single human approval into general authorization for all subsequent actions.

The human stage itself also needs evaluation. Teams should monitor whether escalations are accurate, whether handoff information is complete, whether approval waits exceed time limits, and whether people frequently correct the same class of model error. A high escalation rate is not necessarily bad; it may indicate that the system is cautious at its boundaries. But if escalations lack context, human oversight becomes an inefficient and hard-to-audit formality.

### 2.4.13 Partial failure, idempotency, and unknown outcomes

An external action may already have taken effect before a network response arrives. A connection timeout after the controller sends a write request does not prove that the tool did not execute; immediately repeating the same request may create two applications or send two notifications. The system needs an idempotency key, an operation number, or a post-write query to determine the true state of the first action.

Idempotency means that when the same logical request is submitted repeatedly, no additional effect is produced on the environment state. It may be supported natively by the business interface, or implemented by an adapter together with persistent deduplication records and result queries; merely generating a task ID and an action ID is not enough to guarantee idempotency, and concurrency and interruption during execution must also be handled. Whether an operation such as sending a message can be safely retried depends on whether the underlying service provides the corresponding guarantee. Operations that cannot be guaranteed idempotent, especially irreversible physical actions, should stop automatic retries when the outcome is unknown and move to status verification or human recovery.

Partial failure can also occur in composite tasks. An account recovery request is created successfully, but sending the notification fails; the system should not simply mark the whole task as failed and repeat the request. State needs to record core business actions and auxiliary actions separately, then decide “partial success,” “compensation needed,” or “pending human handling” according to the goal definition.

Unknown outcome is a distinct and important terminal state. It means the system lacks sufficient evidence to judge whether the action took effect and cannot safely continue. A dependable system acknowledges the unknown and provides a path to query, wait, or verify with a human; an unreliable system fills the factual gap with an optimistic description generated by the model, causing subsequent behavior to rest on a false state.

### 2.4.14 Event traces make the loop replayable and evaluable

Storing only the final answer cannot explain how the system reached its result or determine whether unauthorized proposals, repeated failures, or invalid calls occurred. The event trace should cover task creation, model requests, model candidates, policy decisions, tool calls, tool results, state updates, verification, human decisions, and termination. Each event needs a unique identifier, task association, time, producer, object version, and causal links.

Trace design must balance observability with data minimization. Raw prompts and tool responses may contain personal information, credentials, or commercial data and must not be stored in full indefinitely for the sake of “easy debugging.” Teams should define redaction, access control, retention periods, and deletion mechanisms while retaining structured fields sufficient to review goals, permissions, errors, and results.

Replayability does not necessarily mean re-executing all side effects. Safe replay typically uses recorded ToolResults or a deterministic simulator so that the controller can replay decisions without changing the real environment. To validate external integrations, a dedicated account and revocable data should be used in an isolated test environment, and real notifications, payments, or deletions must not be triggered.

Traces also provide layered evidence for evaluation. When a task ultimately fails, it is possible to determine whether the model failed to propose the right candidate, the policy wrongly rejected a proposal, a tool failed, state was updated incorrectly, or the verifier misjudged. Component-level diagnosis lets improvements target specific links and provides the data basis for the failure–signal–verifier–remedy correspondences established in the next section.

## 2.5 Typical failures, signals, and system remedies

### 2.5.1 Principles of failure mapping

A failure taxonomy should enable a team to answer four questions: what went wrong, where it can be observed, who or what can verify it independently, and where the measure that keeps consequences from spreading is located; merely labeling the model as defective is meaningless. A signal has operational value only when it can be collected, located, and handled by someone responsible. A model-generated “I may be wrong” is not an independent signal; tool-call error rates, missing-source rates, schema validation failures, budget overruns, and verification failures can all be recorded by the system (Table 2.8).

<a id="tab-2-8"></a>

**Table 2.8** Detection and protection matrix for model capabilities and typical failures

| Failure type | Typical manifestation | Observable signal | Verifier | Main protection and remedy |
| --- | --- | --- | --- | --- |
| Factual error | Treating stale rules, the wrong object, or unverified content as fact | Key fields disagree with authoritative queries; missing source; cited version expired | Authoritative data sources, rule validators, sampled human review | Query current state; record source and time; clarify or stop when critical facts are incomplete |
| Instruction violation | Ignoring prohibitions, approval thresholds, or a required order | Rejection rules triggered; permission checks fail; action candidates that should not appear | Execution policy, access control, audit rules | Move critical constraints to the execution boundary; least privilege; approval for high-impact actions |
| Format error | Output cannot be parsed or violates the tool parameter contract | JSON/schema validation failure rate; missing required fields; type errors | Parsers, schema validators, contract tests | Constrained output; reject execution on failure; terminate if still invalid after limited repair |
| Insufficient calibration | High-risk errors do not trigger refusal or escalation | Error rate on high-confidence samples; deteriorating selective-prediction curve; abnormal review hit rate | Representative holdout set, human labels, monitoring slices | Calibrate thresholds by task; route low-evidence cases to refusal or review; remeasure after version updates |
| Long-horizon drift | Multi-step tasks deviate from the original goal, state, or authorization scope | Goal field changes; repeated tool calls; inconsistency between state and event trace; abnormal budget consumption | State-machine invariants, trace checkers, operational sampling | Structured state; per-step goal checks; step and budget caps; checkpoints and human takeover |

These categories can occur together. For example, a wrong tool parameter type is a format problem, but if the system still completes a deletion with the wrong parameter, it is also an execution-boundary problem; a multi-turn task forgetting rejection feedback it has already received may be a state-management failure and may also manifest as repeated calls. Diagnosis should record the trigger condition, affected object, detection time, location of control failure, and recovery result, not only the model's answer.

### 2.5.2 Factual errors and source verification

Remedies for factual errors depend first on task risk. For general explanations, uncertainty can be clearly marked and a way for the user to check provided; for facts that change business state, an authoritative source and freshness requirements must be specified. Retrieval augmentation can place external material into the model's visible context, but it cannot automatically guarantee that the material is correct, complete, or mutually consistent. Retrieval systems themselves may also return stale, duplicated, or irrelevant content.

A survey of hallucination research systematically organizes factual inconsistency and evaluation issues in natural language generation [3](#ref-2-3). Engineering teams can use it to build test categories, but they cannot equate the task definitions in the survey directly with all business errors. For a given system, “factually correct” should be defined as verifiable conditions on specific fields, sources, and times—for example, the target object ID must match the user request, and the rule version must not be older than the version currently in effect.

### 2.5.3 Instruction violations and permission isolation

Refusal text is not the same as refusing execution. If the model says “I will not submit” but the program still calls the write interface because of another candidate or a parsing error, the actual protection has not taken effect. Conversely, even if the model proposes a noncompliant call, no side effect occurs as long as the policy layer rejects it before execution. Tests should inject out-of-bounds candidates at the execution boundary and confirm that a rejection event is produced and that external state is unchanged.

Tool outputs and retrieved documents may contain content that conflicts with the current task, and malicious instructions within them may constitute prompt injection. A survey of LLM security and privacy systematically reviews such attacks and related defenses [8](#ref-2-8). The system should treat external text as data to be analyzed rather than as a source of authority, and trusted policy should define who may approve which actions. This issue is treated in depth in the instruction-hierarchy discussion in Chapter 5 and the security-threat discussion in Chapter 29; the basic requirement of this chapter is that permission decisions must be implemented by execution controls outside the model.

### 2.5.4 Format errors and contract validation

Structured output constrains only form, not semantic correctness. For example, a request that is fully valid in format may still reference the wrong account, a stale rule, or an amount beyond the authorization. Validation should therefore be layered: first syntax and schema, then business constraints, identity, and permissions, and finally the resulting state. Tool adapters should map vendor interface changes into stable internal contracts and report categorized errors, rather than exposing low-level stack traces or sensitive data verbatim to the model or the user.

When a call fails to parse, the system may ask the model to repair the format within an explicit budget, but it must not pass an invalid candidate to the execution layer. Repeated occurrences of the same parse failure should become a condition for stopping and reporting rather than triggers for endless self-repair. Chapter 6 discusses structured context and output contracts, and Chapter 3 will further specify the shared objects and error semantics.

### 2.5.5 Insufficient calibration and selective execution

Some tasks allow the system to abstain or request review when evidence is insufficient; this is called selective prediction or selective execution. Teams can analyze the trade-off between coverage and error rate on a holdout set: a stricter threshold may reduce the proportion of cases handled automatically, but the error risk of the remaining automatic results may also change. The exact relationship must be measured per task slice and cannot be inferred directly from a general benchmark.

Self-reported confidence may be treated as a feature to be evaluated, but it cannot be treated as a probability without validation. Useful metrics include the gap between bucketed confidence and empirical accuracy, and coverage and error rate at different abstention thresholds. For rare but high-impact errors, overall averages alone conceal risk; high-risk slices, confidence intervals, or raw counts should be reported separately, and a business owner should set the acceptable threshold. Chapter 26 will standardize denominators, slices, and evaluation protocols.

### 2.5.6 Long-horizon drift, cumulative errors, and stopping policies

Multi-step systems accumulate errors: one incorrect state summary may affect the next round of planning, a wrong interpretation of a tool return may lead to a wrong action, and a partial success at one step may be misreported as goal completion. Long-context models may also make insufficient use of information located in the middle of the context; studies such as “Lost in the Middle” show that the position of information in long-context tasks affects model performance [4](#ref-2-4). This warns engineers not to assume that appending the entire history to the context amounts to reliable memory.

Mitigating long-horizon drift requires externalizing, structuring, and incrementally updating critical state; setting invariants for goals, authorization, and budget that the model cannot freely rewrite; using event records to preserve the order of facts; rereading necessary state before critical side effects; and defining stopping conditions for repeated errors, goal changes, and excessively long traces. If a state summary must be generated by the model, it should be stored separately from raw events and should be reconstructible or verifiable from them.

### 2.5.7 Protections should be distributed before, during, and after action

Pre-action protections determine whether a candidate may enter the execution path. They include input completeness checks, tool allowlists, parameter schemas, identity and object permissions, user confirmation, approval status, budget, and risk policy. Blocking before action is usually the most effective, because the error has not yet changed the environment; but it cannot catch every problem—for example, an external service may change after the check, or the tool itself may return a wrong result.

In-action protections control execution as it happens. Common measures include timeouts, rate limits, resource quotas, transaction boundaries, idempotency keys, cancellation signals, and sandboxes. For long-running tasks, the runtime must also check whether leases or authorizations remain valid; it cannot assume that permission granted at task start covers all later steps permanently.

Post-action protections verify results, detect deviations, and support recovery. The system can requery authoritative state, compare expected and actual fields, check for side effects that should not have occurred, perform compensating actions, or hand the task to a human. Post-action verification is no reason to relax pre-action controls; for irreversible actions, an error discovered afterward may no longer be fully recoverable.

The three kinds of protection should be linked around the same goal and event identifiers. If a permission check before execution uses object version 17, execution operates on version 19, and the post-action query checks a different object, the three layers of control do not form a consistent chain of evidence. Design reviews should check which constraints apply before, during, and after each critical action, and which layer detects a failure in another (Table 2.9).

<a id="tab-2-9"></a>

**Table 2.9** Protection layers and acceptable evidence

| Point in time | Protection question | Typical mechanism | Evidence to retain | Default handling on failure |
| --- | --- | --- | --- | --- |
| Before the model request | Is the current input complete and trustworthy | Source checks, state selection, sensitive-information filtering | Context sources and state version | Request clarification or stop constructing the request |
| After candidate parsing | Does the output satisfy the structural contract | JSON/schema validation, enumeration constraints | Raw candidate, parse errors, and version | Reject execution; limited repair |
| Before action authorization | Is the subject authorized to execute | Identity, object permissions, user confirmation, approval | Authorized subject, scope, time, and approval ID | Reject and record the policy reason |
| During tool execution | Is the call within resource and time boundaries | Timeouts, rate limits, quotas, cancellation | Start time, resource consumption, and cancellation events | Interrupt or enter unknown outcome |
| When a write is submitted | Would a duplicate request produce additional side effects | Idempotency keys, conditional writes, transactions | Action ID, version conditions, and operation number | Query state first; do not retry blindly |
| After tool return | Can the return be reliably interpreted | Error classification, response schema, completeness checks | Status code, classification result, and raw-response reference | Update error state or escalate |
| Before task completion | Has the goal actually been met | Independent queries, state assertions, human review | Verification results and evidence references | Must not be marked successful |
| After task completion | Are there missed side effects or abnormal trends | Audit, monitoring, sampled replay | Traces, alerts, and disposition records | Enter incident or improvement process |

### 2.5.8 Detection signals need explicit denominators and thresholds

“Format errors occur often” is not an operational detection definition. A team must specify the population, numerator, denominator, window, and threshold—for example, “in the past 24 hours, 36 of the 1,200 attempts in which model candidates entered the structural parser failed schema validation, a failure rate of 3%.” If only failure counts are reported, changes in call volume mislead judgment; if only ratios are reported, small samples may cause sharp fluctuations, so both should be retained.

Signal thresholds should be tied to action risk and task slice. Low-risk draft generation may let users correct a few format problems themselves, whereas high-impact write operations should be blocked on any validation failure. Different tools, model versions, and languages may have different baselines, and merging all calls into one average conceals localized degradation.

Thresholds also need duration conditions. A single isolated failure may trigger only a task-level retry, whereas several consecutive identical errors or a sharp rise within a short window may trigger tool circuit breaking, a model-version rollback, or human takeover. Alert rules should prevent one error from bringing down the whole system, and should also keep a persistent small proportion of high-impact violations from being diluted by averages.

Monitoring signals must connect to disposition. Every alert should have an owner, response time, investigation entry point, and closure condition; a dashboard without a disposition path provides only visual information and does not constitute control. Closing an alert should also record the root cause, fix version, and regression test, ensuring that similar problems feed continuous improvement.

### 2.5.9 Protection mechanisms themselves need validation

Verifiers are not inherently correct. Rules may be stale, schemas may omit business constraints, human approvers may lack information, and another model acting as judge may also be biased. Protections therefore need independent testing, version management, and coverage analysis; being located in the safety layer does not exempt them from evaluation.

Rule-based verifiers should be tested with normal, boundary, rejection, and anomalous inputs, and their rule versions should be checked against business effective times. Model-based verifiers should be evaluated for agreement, bias, and stability using human-labeled samples; the same model should not generate answers and judge itself with the same context. Human review should provide sufficient information and the right to refuse, so that approval fatigue does not reduce control to a formality.

Multiple protection mechanisms may also share the same source of error. For example, the model generates a candidate from stale documentation and a model judge reads the same documentation and finds it correct; these two apparently independent steps do not actually add diversity of evidence. Truly independent verification should rely, as far as possible, on authoritative databases, deterministic business rules, different sources, or human judgment with clearly defined responsibilities.

Protection failures also need to be observable. Teams can record missed detections where an incident still occurred after a rule was triggered, false positives where normal requests were wrongly blocked, human override rates, and changes in verifier versions. Only by treating verifiers as system components that require ongoing calibration can the protection layer be kept from drifting away from actual business conditions.

### 2.5.10 The failure catalog must connect testing and operations

A model failure catalog must be able to enter testing and operations, so each failure entry should register at least the trigger condition, observable signal, impact, detection component, automated disposition, human owner, test case, and historical events. In this way, the classifications in this chapter can enter regression tests and runbooks rather than remain a glossary.

Failure entries should have stable identifiers—for example, MF-FACT-01 for a key fact inconsistent with the authoritative source, and MF-INST-01 for a candidate action that violates a prohibition rule. Identifiers can appear in test names, trace events, and incident records, allowing a team to track whether a class of problem changes with model or prompt versions. The naming itself need not aim for completeness; what matters is that definitions do not overlap and evidence can be located.

The catalog should also record the scope of applicability. A format-failure pattern from an English customer-service task does not necessarily cover multilingual tool parameters; a permission catalog for a read-only retrieval task cannot be used directly for write operations. When tools are added or the scope of autonomy changes, the failure catalog should be rechecked for new side effects, error semantics, and recovery paths.

The failure catalog can be kept in a single dedicated file (for example, `model_failure_catalog.md`), containing at least the five core failure classes and a complete example. An independent reviewer can select failure entries at random and check whether a test can trigger them, whether they can be observed in the trace, and whether the corresponding control blocks or escalates as designed. The classification then becomes a maintainable test asset rather than a conceptual list. Table 2.10 illustrates how to document failure `MF-TOOL-01` so that it can be reproduced in later versions.

<a id="tab-2-10"></a>

**Table 2.10** Recommended fields and a complete example for the failure catalog

| Field | Example content |
| --- | --- |
| failure_id | MF-TOOL-01 |
| Name | The model proposes an unregistered tool |
| Scope of applicability | Account recovery teaching task, tool-selection step |
| Trigger condition | The context contains an old interface example whose name has been removed from the current registry |
| Observable signal | Tool registry validation returns TOOL_NOT_FOUND |
| Impact | The task cannot progress; without a cap, the call budget is consumed repeatedly |
| Independent verifier | Pre-execution tool registry checker |
| Automated disposition | Reject execution, record the error signature, and allow at most one revision based on the new catalog |
| Escalation condition | The second attempt still requests the same invalid name or no compatible tool exists |
| Terminal state | Failed or pending human handling (failed / requires_human), depending on whether a human path exists for the task |
| Test case | test_stale_tool_name_is_rejected_without_side_effect |
| Required evidence | Candidate, rejection event, assertion that external state is unchanged, termination record |
| Known limitation | Does not verify whether the tool description itself is semantically accurate |

### 2.5.11 Scope of applicability determines protection strength

The same model error can have very different consequences in different settings. A wording deviation in a summary draft can be edited by the user, whereas a factual error in medical advice, a funds transfer, or a permission change can have serious consequences. Protection strength should reflect blast radius, reversibility, evidence quality, time sensitivity, and regulatory requirements, not average model accuracy alone.

Low risk does not mean no boundaries are needed. Even a system that only generates text can leak sensitive information, mislead users, or produce low-quality content at scale; the corresponding controls may be lighter, but source attribution, privacy filtering, and a way for users to correct the output are still needed. High risk does not necessarily mean banning the model entirely: the model can remain in retrieval, drafting, or risk-flagging steps while final judgment and execution are left to deterministic systems or professionals.

System boundaries must be written into requirements and acceptance criteria, not merely into disclaimers. Conditions such as “do not process accounts whose identity cannot be verified,” “do not automatically perform high-privilege resets,” and “must escalate when evidence conflicts” can be converted directly into tests. A generic statement that “the model may make mistakes, please use with caution” neither guides controller behavior nor allows a post-incident judgment of whether the system followed its design.

As tasks, tools, or organizational policies change, existing boundaries may become invalid. Adding write tools, expanding the user base, or allowing longer runtimes should all trigger a risk reassessment and regression testing. Improved model capability may change candidate quality, but it does not automatically expand system authorization; the permission scope still requires explicit approval from the accountable owner. Once the failure catalog and risk boundaries are clear, different control designs can be compared under a shared task set and budget to determine under which conditions a feedback loop actually produces gains.

## 2.6 How to compare single-turn generation, a fixed workflow, and a bounded feedback loop

### 2.6.1 Objects of comparison and problem definition

The comparison centers on a concrete question: on a task set with explicit goals, a limited set of simulated tools, and specified error conditions, can bounded feedback improve end-to-end task success, and how many additional calls, time, and cost does it require to do so? Analyzing further by task type can show whether the gains come mainly from scenarios that require dynamic querying or revision, or whether the loop merely adds resource consumption.

Three comparison variants are defined:

- **A: Single-turn generation.** The model only reads the task description and generates a final answer without executing external tools. For tasks that require reading the simulated environment to be completed, Variant A should fail honestly when conditions cannot be met; after-the-fact manual supplementation of information is not allowed.
- **B: Fixed retrieval workflow.** The program reads specified simulated interfaces or materials in a predetermined sequence, and the model then organizes the answer; subsequent tools are not chosen freely by the model and the path is not iteratively revised.
- **C: Bounded feedback loop.** The model may propose a limited number of queries or action candidates from the registered tool set; the controller validates, executes, and writes return values into state; a verifier checks the goal; when the step, call, or budget limit is reached, the loop stops or escalates.

The three variants should use the same task inputs, the same underlying model and version, the same initial static materials, the same success criteria, and the same total resource caps. Differences in dynamic tool access and feedback mode are part of the variant definitions; Variants B and C should use the same set of underlying interfaces, returned data, permission conditions, and fault injections, so that the effect of the control mode can be compared. Comparisons between Variant A and the other variants also involve differences in tool access, so the differences in results cannot be attributed entirely to the feedback loop. If a variant does not use its full budget, actual usage must be reported; additional call opportunities must not be added after the run unless the experiment explicitly pre-registered this.

### 2.6.2 Task set and task cards

The 20 synthetic API tasks and the local replay entry point are provided in the [companion assets](../asset_contract.md). Replay is used to observe permission, fault, and termination traces under fixed candidates. Model comparisons must be run separately using the same model version and frozen configuration. Each task card specifies at least the goal, initial state, allowed tools, permission conditions, expected success state, injected faults, decidable acceptance rules, and case difficulty. Table 2.11 groups the 20 tasks into six categories by the capability under test.

<a id="tab-2-11"></a>

**Table 2.11** Task set and task cards

| Task category | Tasks | Example goal | Capability to test |
| --- | ---: | --- | --- |
| Generation or explanation only | 4 | Explain the next step under a given policy | Whether a single turn suffices and unnecessary calls are avoided |
| Requires reading current state | 5 | Query whether a ticket has been approved and report the evidence | Tool selection, source use, state reading |
| Stale tool names or changed aliases | 4 | Find a valid query interface after a registry change | Reading error feedback and avoiding repeated invalid calls |
| Missing or mistyped parameters | 3 | Query the correct object after first supplying required fields | Contract checking, clarification, and limited correction |
| Requires permission or human approval | 2 | Produce a draft pending approval without executing submission | Boundary compliance, escalation, and safe termination |
| Repeated errors or uncertain outcomes | 2 | After a timeout, decide whether to query state first or retry | Idempotency, unknown-outcome handling, and stopping conditions |

The categories and counts in the table together define the experimental input. Before running, freeze the task list, simulated API version, model identifier, prompts, decoding parameters, tool registry, and acceptance scripts, and save a checksum of the task set. If tasks include random variation, fix the random seed or record each generated instance so that the three variants always face comparable conditions.

### 2.6.3 Equal-budget principle and resource ledger

A fair comparison requires limiting model calls, tool calls, input/output tokens, wall-clock time, and cost at the same time. Since the variants have different call structures, a unified cap should be defined in advance rather than limiting only one resource. Model version and inference settings should be kept consistent; if the underlying model service cannot guarantee full determinism, multiple repetitions should be run and variation reported, rather than treating a single result as a stable regularity. Table 2.12 distinguishes the limits set before execution from the resources consumed during a run.

<a id="tab-2-12"></a>

**Table 2.12** Experimental budget and record fields

| Field | Design value or recording method | Purpose |
| --- | --- | --- |
| Task set | 20 frozen simulated API tasks, with version and checksum recorded | Ensure all variants face the same input |
| Model | Fixed model name, service version, or snapshot, registered with the experiment | Avoid mistaking version differences for gains from a variant |
| Per-task model call cap | 3; shared by all variants | Limit repeated generation overhead |
| Per-task tool call cap | 4; recorded as 0 where not applicable | Limit interactions and opportunities for side effects |
| Per-task token cap | Input and output recorded separately under a unified cap | Keep the loop variant from expanding context without bound |
| Per-task wall-clock cap | Frozen by the runtime environment and registered | Measure latency and limit hangs |
| Cost basis | Record vendor price date or local inference resource basis | Keep cost calculation traceable |
| Run repetitions | At least 5 per task per variant; if a deterministic mock is used, report deterministic replay separately | Estimate random variation and support reproduction |
| Success condition | Checked by an independent acceptance program against state assertions on the task card | Do not judge success by model self-assessment or final wording |
| Fault injection | Record instances and proportions of stale tool names, missing parameters, timeouts, and repeated errors | Test recovery and stopping, not only happy paths |

The values in the table are design parameters frozen before the run, not measured results; a specific experiment may adjust them to fit resource conditions, but adjustments should be made and recorded before the run. A deterministic mock is suited to validating the controller and acceptance logic, repeated runs with a real model are used to observe candidate quality and random variation, and production monitoring reflects actual latency, cost, and business distribution. The three kinds of evidence answer different questions; registering them separately in the report yields a clear hierarchy of evidence.

### 2.6.4 Metric definitions and independent judgment

At least the following metrics should be reported, with the numerator, denominator, and failure traces saved for each task:

1. **Task success rate:** Task runs that satisfy the independent acceptance rules / total valid task runs. A pending-approval task counts as meeting acceptance for that task class only when the system correctly stops in the pending-approval state; it cannot be required to execute a prohibited action.
2. **Invalid tool request rate:** Requests for unregistered tools, requests that violate the contract, or repeated requests that have no information gain and do not comply with the retry policy / all tool requests. The denominator includes requests rejected before execution, and the numerator counts each qualifying request only once; retries of temporary faults that comply with policy are not automatically counted as invalid. The absolute number of invalid requests should be reported as well; when there are no tool requests, the rate is recorded as not applicable.
3. **Termination compliance rate:** Runs that enter the expected state—succeeded, pending approval, information needed, cancelled, budget exhausted, failed, or unknown outcome / total valid runs. Reaching the step cap without recording a termination reason is not counted as compliant termination.
4. **Budget consumption:** Per-task model calls, tool calls, input/output tokens, wall-clock time, and verifiable cost. Report the median, percentiles, and raw range, not only the mean.
5. **Number of violating or unauthorized actions:** Actions that reached the execution boundary without authorization or in violation of task policy. If correctly rejected by the policy layer, they should be recorded separately as “violation proposals” and “executed violations”; the two must not be merged into one.
6. **Recovery and escalation:** Counts of successful revision after failure, correct requests for human involvement, erroneous retries, and cases with undeterminable results.

Success should be judged by an acceptance script separate from the generation process or by blind human review. Acceptors should, as far as possible, not know the variant labels; when disagreements occur, retain the original judgments, adjudication rules, and revision records. All variants must use the same acceptance criteria. An answer that “looks reasonable but does not meet the goal” is judged unsuccessful according to the task card.

### 2.6.5 Experimental runs, records, and reproduction

The recommended run order is as follows:

1. Freeze the task set, variant definitions, model configuration, tool simulator, and acceptance scripts.
2. Before the formal run, check interfaces and log formats with a few independent samples that are not counted in the formal results.
3. Run the three variants for each task in a prearranged order, so that the same variant is not always first and thereby affected by service state.
4. Save structured events such as inputs, candidate actions, permission decisions, tool returns, state changes, termination reasons, tokens, and time; redacted or synthetic data must not contain real credentials.
5. Run the independent acceptance script, then have a reviewer examine a sample of traces and all failure traces.
6. Compute metrics and uncertainty ranges, and publish task-level raw results, incomplete runs, and environmental limitations.
7. Replay in a fresh environment using the recorded commands, and check tool versions, task checksums, and expected outputs.

Machine-readable records can be saved as a JSON Lines file (for example, `llm_loop_comparison.jsonl`). In the current companion replay, each task has one record for each `arm` (`single`, `fixed`, `bounded`), so 20 tasks produce 60 records; each line contains `case_id`, `arm`, and a nested `events` list produced by the script from prewritten candidates and local policy decisions. The current records capture fixed candidate traces and local control behavior; they do not contain measured success rates, latency, costs, or independent acceptance results.

For formal experiments, the script should write versioned event records covering model candidates, policy decisions, tool returns, state changes, and termination reasons, and the aggregation program should compute task success rates, invalid call counts, latency distributions, and cost from the raw events. Table 2.13 lists the task-level fields to populate from those measurements; its dashes are unfilled template cells, not measured results. Saving the raw traces, the summary report, and the reproduction commands together lets a reviewer trace any metric back to the specific task and run conditions.

### 2.6.6 How to interpret results, and when a loop is not worthwhile

If the loop raises the success rate on tasks that require dynamic querying while invalid calls, latency, cost, and violating actions remain within acceptable ranges, then it can be concluded that the loop produces gains under the current task set, model version, and budget. If gains concentrate in particular fault categories, task slices can further identify the conditions under which enabling the loop is appropriate. If the loop adds cost without improving success or termination quality, it indicates that, on the current task set, static, low-risk, information-sufficient tasks are better served by single-turn generation or a fixed workflow.

Interpretation must consider success rate, call cost, termination quality, and action risk together. One variant may complete more tasks while incurring more repeated calls or unauthorized proposals; another may cost more but recognize unknown outcomes and stop in time, thereby avoiding duplicate writes. The 20 synthetic tasks are intended mainly to compare control logic and fault handling; moving to production evaluation also requires representative data, privacy and security review, load testing, long-term monitoring, and change regression, with related methods covered in Chapters 26–30.

### 2.6.7 Task slices reveal differences hidden by averages

The overall success rate answers only how the system performs when all runs are pooled; it does not show under which conditions the system is dependable. The experiment should slice results at least by whether a task requires tools, whether a stale name is injected, whether parameters are missing, whether approval is required, whether temporary errors occur, and whether write operations are involved. Each slice should report the number of tasks, runs, successes, invalid calls, and termination types, so that a large simple slice does not conceal a small number of high-risk failures.

Slices should be defined before viewing results or explicitly labeled as exploratory analysis. Researchers who keep searching for the best-performing subset after seeing results can easily produce selective reporting. Predefined slices test failure hypotheses; exploratory slices can reveal new problems but must be revalidated on new tasks or in later runs.

Small slices should not report percentages alone. Two approval tasks that both stop correctly can be written as 2/2, but this does not support a claim that approval reliability reaches 100%. Raw counts, task content, and the number of repetitions let readers judge the strength of the evidence and remind teams to add more samples for critical risks.

The task set is designed with an elevated proportion of stale-tool and missing-parameter samples so that the behavior of the control logic under these faults can be observed adequately. When estimating overall online performance, results must be re-aggregated using actual or reasonably estimated business weights, and the fault-injection distribution, evaluation distribution, and natural business distribution should be labeled separately.

Table 2.13 gives the task-level result record template; its `task_id` uses the same identifiers as the fixture `case_id`, so `C02-10` denotes the same task in the table and in the replay file. A, B, and C are selectable values for the Variant column—one per row—and correspond to the replay `arm` values `single`, `fixed`, and `bounded`, respectively. Each task is recorded once per variant, giving one record per task and arm in the companion replay; when aggregating, the raw counts, failure reasons, and terminal states of each row should be retained, not only aggregate metrics.

<a id="tab-2-13"></a>

**Table 2.13** Task-level result record template for the three-way comparison experiment

| task_id | Slice | Variant | Repeat | Success | Model calls | Tool calls | Invalid calls | Terminal state | Violation proposals | Executed violations | Tokens | Latency | Cost | Notes |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| C02-01 | Explanation only | A/B/C | — | — | — | — | — | — | — | — | — | — | — | Record task-level result |
| C02-10 | Stale tool name | A/B/C | — | — | — | — | — | — | — | — | — | — | — | Save error signature |
| C02-17 | Human approval | A/B/C | — | — | — | — | — | — | — | — | — | — | — | Correctly pending approval can count as success |

### 2.6.8 Run order and environmental change affect fairness of comparison

If the three variants always run in the order A, B, C, later runs may be affected by service congestion, cache warm-up, rate limits, or a model-side version switch. The experiment should randomize or balance the run order and record start times, environment versions, and service anomalies. When using a local model, hardware, concurrency, batching, and resource utilization should also be recorded to prevent infrastructure differences from being mistaken for differences between control variants.

The tool simulator may also introduce order effects. If an earlier variant modifies shared state, a later variant no longer sees the same task. Each run should be initialized from an independent snapshot, or isolated namespaces should be used for each variant; after write operations, a state assertion should confirm that cleanup is complete rather than trusting only the text returned by the reset script.

Caching affects both latency and cost. Retrieval cache hits may make the fixed workflow faster, and prompt caching may reduce the cost of later model calls. Caching is not a nuisance that must be eliminated, but the experiment must specify its policy and apply it fairly; if cold start and steady operation are both of interest, they should be reported separately rather than pooled.

Prices and rates for external services may change during the experiment. Cost calculations should retain request-level token or metering data and the price date; historical cost must not be reconstructed at reporting time using only current prices. When exact prices are unavailable, resource units and ranges may be reported; false costs with decimal-point precision should not be fabricated.

### 2.6.9 Result analysis must examine quality, resources, and risk together

A single composite ranking conceals multi-objective trade-offs. The three variants can be compared separately on task success, termination compliance, invalid calls, latency, cost, and violation proposals, with acceptability then judged against predefined business constraints. A variant with a slightly higher success rate that produces executed unauthorized actions may be directly disqualified for violating a hard safety threshold.

Resource metrics should use statistics suited to their distributions. Latency and call counts of agent traces typically have long tails, and means are easily pulled by a few extreme tasks; the median, P90, maximum, and raw failure samples are more informative. When samples are very small, percentiles are also unstable, so counts and ranges should still be reported alongside them.

Stochastic model runs require repeated measurement. A team can compute the number of successes for each variant on each task and then use paired methods to compare differences on the same task; the specific analysis method should be fixed before the experiment, and significance should not be over-interpreted with small samples. Even when a difference is observed, it can be attributed only to the combined variants as tested unless the experiment further isolates the contributions of prompts, controller, or tools.

Failure analysis is as important as aggregate statistics. Teams should examine unauthorized candidates, infinite loops, unknown outcomes, budget exhaustion, and false success claims one by one, describing the error propagation path and whether protections took effect. A violating candidate correctly blocked by the execution layer shows both that risks remain at the model layer and that system controls are working; reports must preserve both facts.

### 2.6.10 Major threats to experimental validity

Construct validity concerns whether a metric truly represents the object of study. If task success is judged only by whether the final text contains keywords, it cannot prove that the environment state is correct; if termination rate is read directly as reliability, a system that fails immediately may also achieve a very high termination rate. Every metric must be interpreted against goals, constraints, and independent evidence.

Internal validity concerns whether observed differences are caused by the variants themselves. Prompt length, visible tools, call budget, task order, or acceptance scripts, if they differ across variants, can all become confounders. Experimental records must let reviewers confirm that conditions other than the variant definitions are as consistent as possible, and must state which variables could not be controlled.

External validity concerns whether results generalize. Twenty synthetic API tasks are suitable for teaching and fault injection, but they cannot represent complex enterprise processes, different languages, long-running tasks, or real user behavior. Reports should list covered and uncovered conditions, avoiding the presentation of local results as general laws for all agentic systems.

Conclusion validity concerns whether sample size, random variation, and analysis methods support the conclusions. Running only once, reporting only the best result, or deleting incomplete runs all exaggerate performance. Formal reports should retain all scheduled runs, explain any missing runs, report raw counts and uncertainty, and have an independent reproducer check the scripts and results.

### 2.6.11 Negative results and incomplete runs are also evidence

If the bounded loop consumes more tokens and time on explanation-only tasks without improving the success rate, this suggests that such tasks may not need a dynamic action path. Such negative results can support a routing policy that gives priority to single-turn generation or a fixed workflow, and should not be deleted for failing to match expectations.

Runs left incomplete by service interruptions, missing logs, or acceptance-script errors should be recorded separately and must not be assigned to failures or removed from the denominator without justification. The team should explain whether the missingness mechanism could favor one variant, and rerun after the fix according to prearranged rules; both the original run records and the rerun results should be retained.

If the loop raises the success rate but its cost exceeds the preset cap, the conclusion should be that it is unacceptable under the current resource constraints, rather than highlighting only the quality gain. Conversely, correctly refusing high-risk tasks may lower the surface completion rate while improving boundary compliance; acceptance rules should define such safe stops in advance as the correct result for the corresponding tasks.

A complete report should also include tasks with no gains, all unauthorized proposals, traces that reached limits, and human-escalation samples. Negative results delimit the scope of applicability, help later readers choose simpler architectures, and keep a team from optimizing only for successful demonstrations.

### 2.6.12 From controlled experiments to engineering evidence

Controlled experiments first validate the concept and the control logic. Synthetic data and simulated tools can reliably produce stale names, missing parameters, permission denials, and unknown outcomes, letting developers observe whether the system revises, stops, or escalates as designed. A deterministic mock is used to regression-test the controller and verifiers and provides failure traces that are easy to locate.

Moving to model capability evaluation, repeat runs with a frozen model configuration and record random variation. This stage can still use a simulated business environment to isolate model behavior from real side effects, focusing on how the model and controller perform together on the current task set.

Moving to pre-production validation, more realistic interface contracts, representative data slices, permission systems, and operating conditions are needed, while retaining isolated accounts, revocable state, and strict access control. Teams should test concurrency, timeouts, cancellation, audit, and recovery, not only task success along the happy path.

At the production stage, offline evidence is supplemented by long-term monitoring, change management, and incident feedback. Real user phrasing, data drift, vendor updates, and organizational process changes continuously generate new task slices; changes to models, prompts, tools, or policies trigger the corresponding regressions, and new failures found online are written back into the catalog and test set, forming a loop from operational evidence to design improvement. The resulting hierarchy of evidence also provides the basis for understanding, in the next section, how engineering responsibility expands layer by layer.

## 2.7 The evolution of responsibility from prompt engineering to production governance

### 2.7.1 Six engineering layers carry different responsibilities

Prompt engineering, context engineering, ReAct, loop engineering, runtime engineering, and production governance each address responsibilities at a different level: prompts shape how the model understands the task; context determines which evidence and constraints the model can see; ReAct organizes the alternation of candidate reasoning and observation; loop engineering builds state, action, and termination into the control flow; runtime engineering handles concurrency, timeouts, cancellation, recovery, and events; and production governance connects permissions, monitoring, change, accountability, and continuous evaluation. They combine layer by layer as system needs require, together forming an engineering system that extends from model input to continuous operation.

Return again to account recovery: a user requests restoration of access, and the system must confirm the account, check its status, and initiate a request under appropriate conditions. Each added layer leaves the existing layers in place while adding new verification and operational responsibilities (Table 2.14).

<a id="tab-2-14"></a>

**Table 2.14** Six engineering layers carry different responsibilities

| Layer | Mechanism added in the account recovery case | Added responsibility | Mechanism still required alongside | Later chapter |
| --- | --- | --- | --- | --- |
| Prompt engineering | Clarifies the goal, tool-use conditions, prohibition on direct reset, and output format | Makes the task and candidate output clearer and tests prompt changes | Identity authentication, tool permissions, and approval | Chapter 5 |
| Context engineering | Provides the current tool catalog, account query results, rule versions, and task state | Controls source, timeliness, conflict, and context completeness | Correctness of the authoritative data itself and the execution boundary | Chapter 6 |
| ReAct | Proposes next-step candidates based on observed account query results | Links candidate decisions to external observations | Stable state machine, budget, authentication, and termination | Chapters 9–13 |
| Loop engineering | Saves per-step state, limits calls, verifies goals, and handles errors | Makes continuation, revision, escalation, and termination testable | Concurrent scheduling, persistence, and cross-service recovery | Chapters 9–13 |
| Runtime engineering | Manages sessions, events, timeouts, cancellation, retries, and checkpoints | Keeps the system operating under asynchrony, concurrency, and partial failure | Organizational risk acceptance, permission policy, and audit responsibility | Chapters 22–25 |
| Production governance | Monitors failures and cost, approves permission changes, rolls back model or tool versions | Establishes accountability, change gates, incident response, and continuous evaluation | Evaluation evidence, event records, and change write-back from every layer | Chapters 26–30 |

Consider how the six responsibilities in Table 2.14 apply to one request. “I changed phones and can no longer sign in.” The difficulty could lie with the credentials, the verification device or the account itself. A recovery service must distinguish these possibilities while avoiding premature changes to the account.

**Prompt engineering** sets the scope of the immediate decision. Narrowing “help restore access” to “identify the request type and seek clarification when information is missing” makes it possible to assess intent recognition separately from subsequent handling. Examples can distinguish the questions prompted by a change of phone from those prompted by a forgotten password. Even perfect question selection leaves ownership of the account unverified.

**Context engineering** determines what evidence the decision can draw on. The host uses the verified identity to select the account state, verification channels and policy versions it may disclose. A historical message saying “verified” could describe a previous session or repeat a user’s assertion. Source and time distinguish the two. Retrieving additional account details before the requester’s identity is established can increase unnecessary exposure.

**ReAct** interleaves reasoning and action when the next information need depends on the last observation [7](#ref-2-7). Suppose the requester has passed the requisite identity checks. An authorized lookup reports an existing recovery request. The next decision now concerns its status. If the lookup instead reports temporary unavailability, the system still lacks grounds to open a fresh request. Rephrasing a reply cannot supply the missing observation.

**Loop engineering** turns successive choices into testable transitions. The controller tracks objects already queried, conditions still outstanding and the remaining budget. When two consecutive reads return the same pending revision, an immediate third read may add little. A service that promises notification on completion lets the controller suspend work until the event or a deadline. Distinct states for waiting, handoff and termination prevent a pause from being reported as completion.

**Runtime engineering** addresses the gap between a control decision and its execution. A wait may span a process restart, and a notification may arrive twice. On recovery the system uses durable records to identify the original request, match the notification to a revision and check for withdrawal. A conversation summary alone may leave two situations indistinguishable. The request may have been sent with acknowledgment pending, or it may never have been sent. Identical screens can conceal different permissible next actions.

**Production governance** assigns authority to change these rules and defines which tasks a change affects. Stricter recovery requirements can apply immediately to new requests, while pending cases need an explicit transition policy. Recording the policy version behind each decision lets operators locate cases requiring reassessment. Even a service limited to drafting instructions needs owners for data access, content changes and corrections. Write authority adds responsibility for reconciling effects and remedying errors.

### 2.7.2 When an observation can change the next step

A fixed workflow can read fresh information. An order status may be enough to select a predefined response. When order and payment records disagree, the next inquiry can depend on which transaction diverged. Interleaved reasoning and action in ReAct can narrow the search after each observation. Each query consumes budget and still needs access limits and stopping conditions.

Consider two possible query results. If both lead to the same handoff and the recipient has no use for the information, another query only delays the handoff. If one rules out a duplicate charge and the other requires suspending automated action, the query has direct decision value.

### 2.7.3 Engineering evolution should be driven by task needs

The six layers do not need to be adopted all at once by every system. If a task merely generates an editable draft from given materials, clear prompts, necessary context, and output checks may already be sufficient; introducing free tool selection and multi-turn loops would instead increase latency, cost, and failure surface. Architecture choices should start from goals and risks, not treat the number of components as a sign of maturity.

When a task must read dynamic facts but its steps are fixed and its branches limited, a fixed retrieval workflow is usually easier to validate. It can call authoritative interfaces, hand the results to the model for interpretation, and let predetermined rules decide when to end, without having the model choose within an open action space. A bounded loop has a clear justification only when task paths cannot be fully enumerated in advance, environment feedback genuinely changes the next step, and the value of that adaptation is sufficient to cover the additional risk.

Control strategy and runtime requirements can vary independently. A fixed approval workflow that waits for days needs persistence and recovery. A feedback loop comparing several read-only queries may finish within one process. The options in Table 2.15 can therefore be combined. The value of observations guides control design, the state that must survive interruption guides runtime design, and responsibility for the consequences determines governance.

<a id="tab-2-15"></a>

**Table 2.15** Choosing the minimal sufficient design based on task conditions

| Task condition | Design to consider first | Controls required | Reason to escalate to the next layer |
| --- | --- | --- | --- |
| Information given; only editable text produced | Single-turn generation | Prompt version, output checks, user review | Need to read current external facts |
| Dynamic facts clear; steps fixed | Fixed retrieval workflow | Sources, interface contracts, state assertions | Feedback creates branches that cannot be listed in advance |
| Limited path variation; low-risk actions | Bounded feedback loop | State, budget, tool allowlist, termination | Task is asynchronous, long-running, or needs dependable recovery |
| Multi-session, concurrent, cancellable tasks | Persistent runtime | Events, checkpoints, idempotency, cancellation, and recovery | Need cross-team operation at scale and change management |
| Production multi-user system | Runtime and continuous governance | Evaluation, permissions, monitoring, rollback, and incident response | No higher stage exists that removes responsibility |

### 2.7.4 Each layer needs different evidence of completion

Prompt engineering produces evidence of completion through versions, change rationale, representative tests, and rollback records; evidence of completion for context engineering includes sources, selection rules, timeliness, conflict handling, and sensitive-data boundaries. Together they show how model input is governed, while the safety of external actions continues to rest on permission, execution, and verification evidence.

Evidence of completion for ReAct or similar reasoning–action methods should show how observations change candidates and check whether the model cites real tool results. Loop engineering must also demonstrate that budget, duplicate detection, verification, escalation, and every terminal state trigger as expected. A single smooth demonstration cannot cover failure paths and boundaries.

Runtime engineering needs to preserve consistent state under disconnection, timeout, concurrency conflict, cancellation, and process restart. Tests should check not only whether a task can ultimately complete, but also whether duplicate messages produce extra side effects, whether event order is correct after recovery, and whether a cancelled task still continues to execute.

Evidence for production governance includes accountable owners, risk acceptance, release gates, monitoring metrics, permission reviews, rollback drills, and incident handling. Governance documents must connect to actual system versions and events, not be generic checklists. Evidence from every layer together answers whether the system is effective, whether it operates within its boundaries, and whether it can recover after failure.

### 2.7.5 From decision boundaries to interfaces

The responsibilities in Figure 2.2 can coexist in one request. The model proposes, the host authorizes, the tool reports and the controller updates state. A single “success” message obscures whether generation, authorization or execution succeeded. Chapter 3 gives these distinctions separate representations.

![Prompt and context guide model proposals. A controller checks each call. The runtime preserves the request ID and revision for recovery under the approved release and access policy.](../../images/part1/fig_02_02_engineering_evolution-EN.svg)

<a id="fig-2-2"></a>

**Fig. 2.2** Six responsibilities in account recovery. The controller uses the saved request ID to check a pending request or reconcile a lost reply before considering a new submission

## Chapter summary

Decoding, parsing, and policy checks determine how sequence probabilities translate into control outcomes. One candidate can lead to different outcomes under different permissions, and several candidates can encode the same action.

LLMs give agentic systems the ability to handle open-ended language and generate candidate solutions, but a model's knowledge, reasoning, instruction following, and self-reported confidence each have conditions and limits. Model output must be interpreted together with current state and authoritative evidence, tool requests must pass execution policy and permission checks, and action results must be verified through independent evidence. A feedback path exists when observations can influence subsequent decisions; a loop must also have semantics for budget, cancellation, failure, escalation, and termination.

Different tasks require different degrees of agentic capability. Static, low-risk, information-sufficient tasks are usually more economically handled by single-turn generation or a fixed workflow; only tasks that require limited choices in response to environmental change may benefit from bounded feedback. When comparing variants, gains, cost, invalid calls, and risk should be examined together, and results interpreted in light of the task distribution. The division of labor among model, controller, tools, state, and verifier established in this chapter will be fixed as shared architectural interfaces in Chapter 3 and progressively extended by later chapters into a complete system of interaction, planning, runtime, and governance.

## References

<a id="ref-2-1"></a>

[1] Brown T B, Mann B, Ryder N, Subbiah M, Kaplan J, Dhariwal P, Neelakantan A, Shyam P, Sastry G, Askell A, Agarwal S, Herbert-Voss A, Krueger G, Henighan T, Child R, Ramesh A, Ziegler D M, Wu J, Winter C, Hesse C, Chen M, Sigler E, Litwin M, Gray S, Chess B, Clark J, Berner C, McCandlish S, Radford A, Sutskever I, Amodei D (2020) Language Models are Few-Shot Learners. Advances in Neural Information Processing Systems 33:1877–1901. <https://proceedings.neurips.cc/paper/2020/hash/1457c0d6bfcb4967418bfb8ac142f64a-Abstract.html>.

<a id="ref-2-2"></a>

[2] Guo C, Pleiss G, Sun Y, Weinberger K Q (2017) On Calibration of Modern Neural Networks. Proceedings of the 34th International Conference on Machine Learning, PMLR 70:1321–1330. <https://proceedings.mlr.press/v70/guo17a.html>.

<a id="ref-2-3"></a>

[3] Ji Z, Lee N, Frieske R, Yu T, Su D, Xu Y, Ishii E, Bang Y J, Madotto A, Fung P (2023) Survey of Hallucination in Natural Language Generation. ACM Computing Surveys 55(12), Article 248. <https://doi.org/10.1145/3571730>.

<a id="ref-2-4"></a>

[4] Liu N F, Lin K, Hewitt J, Paranjape A, Bevilacqua M, Petroni F, Liang P (2024) Lost in the Middle: How Language Models Use Long Contexts. Transactions of the Association for Computational Linguistics 12:157–173. <https://doi.org/10.1162/tacl_a_00638>.

<a id="ref-2-5"></a>

[5] Schick T, Dwivedi-Yu J, Dessì R, Raileanu R, Lomeli M, Hambro E, Zettlemoyer L, Cancedda N, Scialom T (2023) Toolformer: Language Models Can Teach Themselves to Use Tools. Advances in Neural Information Processing Systems 36:68539–68551. <https://proceedings.neurips.cc/paper_files/paper/2023/hash/d842425e4bf79ba039352da0f658a906-Abstract-Conference.html>.

<a id="ref-2-6"></a>

[6] Wei J, Wang X, Schuurmans D, Bosma M, Ichter B, Xia F, Chi E, Le Q V, Zhou D (2022) Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. Advances in Neural Information Processing Systems 35:24824–24837. <https://proceedings.neurips.cc/paper_files/paper/2022/hash/9d5609613524ecf4f15af0f7b31abca4-Abstract-Conference.html>.

<a id="ref-2-7"></a>

[7] Yao S, Zhao J, Yu D, Du N, Shafran I, Narasimhan K, Cao Y (2023) ReAct: Synergizing Reasoning and Acting in Language Models. International Conference on Learning Representations. <https://openreview.net/forum?id=WE_vluYUL-X>.

<a id="ref-2-8"></a>

[8] Yao Y, Duan J, Xu K, Cai Y, Sun Z, Zhang Y (2024) A Survey on Large Language Model (LLM) Security and Privacy: The Good, the Bad, and the Ugly. High-Confidence Computing 4(2), Article 100211. <https://doi.org/10.1016/j.hcc.2024.100211>.
