# Chapter 3: Foundations of Agent Architectures

## Abstract

An agent architecture assigns the authority to propose actions, change state, and confirm outcomes. A transition model relates reactive control, planning and execution, fixed workflows, and layered control. It distinguishes safety invariants from conditions for progress. A ticketing system illustrates how compatible formats can conceal conflicting semantics. Six shared objects express the contracts between producers and consumers. A synchronous loop, adapter substitution, and deterministic replay expose the implications of these architectural choices for errors, termination, and verification.

## Keywords

Agent architecture · Shared contract · State management · Tool call · Event trace · Adapter

## 3.1 Control structures and state transitions

### 3.1.1 Action selection and permitted transitions

Three relationships connect perception to action. Information flow determines which facts a policy can observe. Control flow determines which component can initiate the next step. Trust boundaries determine whose reports can update authoritative state. All three can meet at one interface. A model can read a tool description and propose a call, while an executor retains the authority to issue it and evidence from the external service establishes the outcome.

Let $S$ denote the task states, $A$ the actions, $A(s)$ the actions permitted in state $s$, and $O$ the observations. The relation $T\subseteq S\times A\times O\times S$ specifies the permitted steps. The policy selects an admissible action. The observation that actually arrives further constrains the successor state.

$$
(s_t,a_t,o_{t+1},s_{t+1})\in T,\qquad a_t\in A(s_t).
\tag{3.1}
$$

The transition-system model is related to a finite-state machine, but the two should not be equated. A finite-state machine is useful for discrete, finite business processes with explicit transition conditions. Agent task state may also contain dynamic facts, external evidence, plan versions, resource counters, and uncertain outcomes. A system can represent critical control phases as a state machine while storing richer task state in a separate object. The state machine constrains legal phase changes. The state object retains data needed for decisions. Versions and events connect the two.

### 3.1.2 Safety and progress

Let $I\subseteq S$ contain the states satisfying a specified condition. To establish that all reachable states belong to $I$, first show that every permitted initial state belongs to $I$. Then show that each permitted step preserves membership.

$$
s_t\in I\quad\land\quad(s_t,a_t,o_{t+1},s_{t+1})\in T\quad\Longrightarrow\quad s_{t+1}\in I.
\tag{3.2}
$$

Consider a requirement that every write be authorized. If state records only current permissions, a later expiry obscures whether an earlier write was authorized. A guard on the dispatch transition can check permission and retain evidence tied to the object, arguments, and time of execution. Once cancellation takes effect, the controller can bar new business writes from being dispatched. A previously dispatched request may still commit remotely. Merging the two events into a blanket prohibition on writes after cancellation would require the local controller to guarantee an outcome it cannot independently control.

Safety rules out forbidden behavior. Even if every step preserves Eq. (3.2), a controller may alternate forever between two legal states. Suppose each nonterminal iteration consumes at least one unit of a finite, nonrenewable integer budget and every step returns or times out in finite time. The initial budget then bounds the number of iterations. If a wait for human input consumes no steps and has no deadline, the argument bounds only active computation. Neither timely completion nor goal attainment follows.

Architectural invariants can be classified by what they protect. Safety invariants constrain relations among principals, resources, and actions, such as preventing an unauthorized principal from submitting a write. Consistency invariants constrain versions, event order, and side effects, such as preventing one logical request from creating duplicate records. Task invariants preserve the user goal and process conditions, such as preventing a pending-verification state from being marked successful. Resource invariants limit steps, time, and cost. Each invariant needs an explicit checking point and failure response. Keeping all invariants in prompt text makes them difficult to test independently and does not ensure that an executor will enforce them.

### 3.1.3 Decision horizon and allocation of control

A reactive policy chooses the next step from current state. A planner represents dependencies and anticipated effects across several steps. A workflow constrains the paths available, while layering assigns decisions to different levels. Two systems can share the same authorized transition relation yet search for future paths very differently. Comparing them requires distinguishing shared constraints from private policy state.

Table 3.1 maps the patterns to variables in the transition model.

<a id="tab-3-1"></a>

**Table 3.1** Control structures in the transition-system model

| Control structure | Main state variables added | Who proposes the transition | How feedback takes effect | Typical invariant |
| --- | --- | --- | --- | --- |
| Reactive | Current facts, counters, and unresolved items | Current controller with a candidate | Directly changes the next candidate set | Repetition stays within the specified limit |
| Planning–execution | Plan, dependencies, step status, and revision version | Planner proposes, executor accepts step by step | Marks step results and triggers revision | Each step still satisfies current authorization |
| Fixed workflow | Nodes, transition conditions, and node data | Workflow defines legal successors | Enters only defined branches | Cannot skip approval or required nodes |
| Layered | Per-layer state, goal summaries, and resource leases | Each layer within its boundary | Lower-layer results are summarized by contract | Lower layer cannot rewrite the higher-level goal |

This representation also explains the costs of architecture choices. Adding more information to state helps replay and global judgment while increasing the burden of versioning, privacy, and consistency. Making transitions more open helps adaptation while expanding the test space and termination risk. Distributing control across layers can isolate responsibility while adding interfaces, latency, and coordination cost. An architecture review should state which capability is enlarged and which new proof burden is introduced.

The value of a shared contract is established jointly by its producers and consumers. Producers provide objects with valid semantics and sources. Consumers verify versions, constraints, and invariants. Contract upgrades must account for old consumers, event replay, and historical data, not only whether the current model request parses. A field can keep its name while changing meaning. Syntax tests may pass even though business behavior has changed. A field registry should therefore record semantics, authoritative writer, privacy level, compatibility rules, and failure consequences.

## 3.2 How interface disagreements keep runnable modules from merging

### 3.2.1 Six implementations that each work but cannot run together

Imagine six developers implementing a ticket agent in parallel. The task is to look up organizational policy, generate a ticket draft from the user's description, and request approval when a high-privilege operation is needed. Each developer's demo works on its own, yet merging them produces systematic conflicts. One developer names the tool parameter `ticket_id`, another uses `caseId`; one returns the string `"ok"`, another returns the Boolean `true`, and a third returns an object containing `status`, `data`, and `error`.

Error semantics are even more confused. Model adapter A uses an empty string to mean no content, adapter B throws an exception, and adapter C returns `finish_reason="error"`. The policy lookup tool marks a network timeout as retryable, while the draft tool interprets the same timeout as an unknown execution outcome. The controller cannot tell whether a write has already occurred, so it can only retry blindly or fail the whole task.

State fields have no shared definition either. One implementation uses `done=true` to mean that the model has finished generating, while another reads it as the business goal being complete; one stores approval status in the conversation history, and another keeps it in an enumerated field. After merging, the controller may declare a ticket created as soon as the model stops generating, or keep calling tools on a task that has already been cancelled.

These differences strip independently runnable modules of shared semantics once they are integrated: fields no longer pass between components reliably, errors cannot be handled uniformly, and state cannot be advanced with confidence. For multiple components to work together, interface agreement cannot stop at field names and serialization formats. It must also specify semantic ownership, state invariants, and cross-component processing rules.

### 3.2.2 Surface format problems conceal semantic ownership problems

Batch-renaming `caseId` to `ticket_id` fixes only some of the syntactic conflicts. The team must also answer who generates this identifier, whether it is globally unique, whether it may be empty, whether it contains personal information, whether it stays the same across retries, and whether an identifier returned by a tool may overwrite the one in state. Without these constraints, identical field names can still express different concepts.

Return formats cannot be judged only by whether "everything converts to JSON." `status="success"` may mean that the HTTP request succeeded, that the tool accepted the request, that the business action completed, or that verification passed; these four meanings imply entirely different next steps. A shared contract must separate transport success, execution success, and task success so that the controller can update state on stable semantics.

An error is not free text appended to a normal result. Errors need a category, a source, retryability, side-effect state, and evidence. A network timeout on a read-only query is usually handled acceptably with a bounded retry; on a non-idempotent write, the action status should be queried first. Unifying only error message wording without unifying handling semantics leaves each caller to guess the risk.

Field ownership is the most critical issue. A model can propose tool arguments, but it cannot write "authorization approved"; a tool can report an external result, but it cannot decide that the whole task succeeded; a verifier can judge goal conditions, but it cannot expand the budget on its own authority. Every field needs a unique or controlled authoritative producer, and other components may only propose candidates or request changes through events.

### 3.2.3 Shared contracts connect components, tests, and organizational responsibility

A shared contract is a testable agreement among components covering object structure, field semantics, invariants, versions, errors, and extension rules. It is not a class in a particular programming language, nor a direct mirror of any one model provider's API. Python data classes, TypeScript types, and JSON Schema can each implement the same contract, provided they keep the same semantics and pass the same examples.

Contracts first reduce integration cost. The controller depends only on a stable `ModelRequest` and a model adapter port, with no need to understand each provider's message roles; the tool executor accepts only `ToolCall` objects that have passed policy checks and never reads raw model text. When a component is replaced, the change stays confined to an adapter or an explicit contract version.

Contracts also provide a test boundary. A team can construct missing fields, illegal state transitions, unknown error codes, and out-of-order events to check whether the system rejects nonconforming objects. Compared with testing a single smooth conversation, contract tests make it easier to locate whether a problem lies in parsing, policy, execution, state update, or verification.

Finally, contracts link technical fields to responsibility. Privacy level determines whether logs may store original values, authorization fields determine who may write, and termination records determine who takes over a failed task. An architecture is not a collection of component boxes but an arrangement of how control and evidence flow between components.

Six shared objects separate these responsibilities. The following sections first establish their semantics and writers, then examine how different control structures can use them on the same task.

## 3.3 Six shared objects and their field semantics

### 3.3.1 Contract design starts from semantics, not a field list

A reusable object must state at least its purpose, producer, consumers, required fields, invariants, sensitivity, version, and failure modes. A list of field names and types alone cannot show where values come from or when they are valid, nor can it stop a component from writing facts that do not belong to it. A shared object should define semantics first and only then choose a concrete representation such as JSON, a database table, or a language type.

Required does not mean that any value is valid. Even though `goal_id` is a string, it cannot be blank; time fields need a uniform time zone and format; and an enumeration that encounters an unknown value should reject it or enter a compatibility branch rather than automatically mapping it to the nearest status. JSON Schema Draft 2020-12 provides structural validation and vocabulary mechanisms, but business invariants still have to be expressed in the application layer [6](#ref-3-6).

Objects must also distinguish core fields from extension fields. Core fields (Table 3.2) are shared across chapters, and changing their semantics requires a major version bump; extension fields let a specific application add information, but they may not override core fields or alter default safety behavior. Consumers must ignore unknown extensions that are explicitly permitted while rejecting unknown core enum values or versions, avoiding silent misinterpretation.

Privacy level is part of the contract. This chapter uses a four-level example classification—public, internal, confidential, and restricted—and real projects should map it to organizational policy. Logs and events store identifier references rather than sensitive originals by default; before restricted data enters a model request, the team must confirm that the model endpoint, region, retention policy, and purpose are all authorized.

<a id="tab-3-2"></a>

**Table 3.2** Responsibilities and core fields of the six shared objects

| Object | Primary responsibility | Authoritative producer | Primary consumers | Core fields | Key invariants | Default privacy level |
| --- | --- | --- | --- | --- | --- | --- |
| `Goal` | Fixes the task objective, success criteria, and boundaries | Task entry and requirements configuration | Controller, model request builder, verifier | `goal_id`, `objective`, `success_criteria`, `constraints`, `priority`, `termination_policy` | Cannot be silently rewritten by the model once the goal has started | Internal, raised according to goal content |
| `AgentState` | Stores business facts, control progress, and recovery information | State manager | Controller, verifier, prompt builder | `state_id`, `goal_id`, `facts`, `control`, `authorization`, `version`, `checkpoint_ref` | Version increases monotonically; new side effects are forbidden after termination | Confidential, raised according to fact content |
| `ModelRequest` | Constructs one constrained model request | Model request builder | Model adapter | `request_id`, `messages`, `capabilities`, `allowed_tools`, `output_schema`, `budget`, `model_ref` | Exposes only the information needed for the current step | Confidential or restricted |
| `ToolCall` | Expresses a tool request that has not yet been executed | Controller | Policy layer, tool adapter | `call_id`, `tool_name`, `arguments`, `authorization_ref`, `idempotency_key`, `timeout_ms` | Must not execute without passing policy and schema validation | Confidential |
| `ToolResult` | Records the tool's actual return and side-effect state | Tool adapter | State manager, verifier, controller | `call_id`, `outcome`, `data_ref`, `error`, `side_effect`, `retry`, `evidence` | Must correspond to a recorded call and cannot be fabricated by the model | Confidential or restricted |
| `Event` | Records what has changed and its causal relationships | Authoritative components | Event store, monitoring, replayer | `event_id`, `event_type`, `occurred_at`, `producer`, `correlation_id`, `causation_id`, `payload_version` | Cannot be rewritten in place after appending | Highest level of its payload |

### 3.3.2 Goal fixes the objective and acceptance boundary

`Goal` describes the observable result the system must reach, not a broad wish. The ticket task can be stated as "generate an unsubmitted ticket draft from current policy and the information the user provides, and finish once the draft fields pass verification"; the success criteria include a valid policy source, complete required fields, the ticket remaining in draft state, and no unauthorized submission action.

`objective` expresses the purpose in a way both people and systems understand, `success_criteria` lists assertions a verifier can check, `constraints` records prohibited actions, permitted data sources, and business boundaries, `priority` orders goals when several goals conflict, and `termination_policy` defines the success, failure, approval, cancellation, and budget exits. The goal object should also store a version and creation source so that an unreviewed new definition cannot be read during a run.

The invariant of a goal is that the model cannot expand it on its own. The model may raise clarifying questions or suggest decompositions, but changing "generate a draft" into "submit the ticket" requires a new user authorization or a higher-level goal event. If requirements genuinely allow goal revision, the controller should create a new version and record the reviser, the reason, and the affected success criteria rather than overwriting the original value.

A goal also should not be tied too tightly to implementation steps. Requiring a call to a particular vendor's interface is plan or workflow configuration, not the business goal itself. Separating goal from implementation lets a team compare different architectures and adapters without changing the meaning of acceptance.

### 3.3.3 AgentState connects business facts and control progress

`AgentState` is the explicit state of the current task and is not the same as conversation history. It contains at least business facts, control status, authorization status, budget, error summaries, the current plan reference, and a version. Business facts come from authoritative tools or confirmed user input, control state comes from the controller, and authorization state comes from identity or approval services; the model may not write these fields freely.

State updates follow the sequence of reading a version, validating events, and writing a new version. `version` increases monotonically after each valid change, and an update declares the old version it is based on; if a concurrent update has already produced a new version, the stale write should be rejected and the state read again. Even though the minimal loop in this chapter is synchronous, the version field preserves consistent semantics for later concurrency and recovery.

`checkpoint_ref` points to a recoverable snapshot or event position, but this chapter does not prescribe persistence technology. In-memory objects, relational databases, and event stores can all implement the same contract. What matters is which goal, state version, and last event a checkpoint corresponds to, and which actions are safe to replay after recovery.

State summaries must be kept apart from raw evidence. A task summary generated by a model can help construct context, but it cannot overwrite tool results, authorization events, or budget counts. If a summary conflicts with events, the system follows authoritative events and business queries and records the summary inconsistency as an observable error.

### 3.3.4 ModelRequest isolates model provider differences

`ModelRequest` expresses one constrained cognitive task that the controller wants the model to perform. `messages` contains the system policy, user input, and evidence view needed for the current step; `capabilities` states whether text generation, structured output, or tool proposals are required; `allowed_tools` exposes only the tools permitted by the current state; `output_schema` specifies the proposal structure; `budget` limits tokens, calls, or time; and `model_ref` points to a logical model configuration and available version information.

The object does not directly copy all request fields of a particular provider. The model adapter maps shared messages, tools, and output schemas to a concrete API and reports unsupported capabilities explicitly to the controller. If an endpoint does not support strict structured output, the adapter must not silently ignore the requirement; it should report that the capability is not met or use an approved parsing path.

Request construction follows the principle of minimal disclosure. The controller selects from state and events the information the current step needs and does not hand the full history, secrets, or irrelevant personal data to the model. Every external fact that enters a request should retain a source reference so that later verification can distinguish generated content from authoritative evidence.

A model response is not one of the six shared fact objects; it is a proposal result produced by the adapter. Tool proposals are parsed and structurally validated to form a `ToolCall` awaiting review, which can execute only after passing policy checks; answer proposals also need the corresponding factual and output checks before display. This prevents provider-specific response structures from leaking into the controller and business state.

### 3.3.5 ToolCall expresses an action request not yet finally executed

`ToolCall` expresses an action request the controller is preparing to hand to the policy layer for review. `tool_name` must come from a versioned registry, `arguments` must pass the tool's input schema, `authorization_ref` points to authorization evidence for the current principal and action scope, and `timeout_ms` specifies the execution window. Write operations should also carry an `idempotency_key` to identify duplicate submissions of the same logical action.

The tool call object is separate from the model proposal. The model may suggest tools and arguments, while the controller generates a stable `call_id`, associates the goal and state version, and adds permission and budget information the model cannot decide. The policy layer checks the tool, object, arguments, authorization, budget, and risk before execution; any denial produces an event rather than only a natural-language message.

Arguments need to distinguish whether they come from the user, a tool query, the system, or model inference. A high-risk field that comes from model inference should require confirmation or an authoritative query. For example, a model can extract a ticket category from text as a proposal, but it cannot guess an employee's permission group from a name. Field-level provenance lets the verifier apply different trust policies to different evidence.

The model should not set timeouts at will. The tool registry supplies defaults and upper bounds, the controller may choose within the permitted range, and the adapter must report a timeout result together with side-effect state. For non-idempotent writes, a timeout usually enters unknown outcome rather than automatic retry.

### 3.3.6 ToolResult records environmental facts and retry semantics

`ToolResult` can be produced only by the adapter that executed the tool or by a trusted simulator, and it must reference an existing `call_id`. `outcome` distinguishes success, rejection, temporary failure, permanent failure, timeout, and unknown outcome; `data_ref` points to a normalized result or controlled storage; `error` uses the shared error object; `side_effect` describes whether no side effect occurred, a side effect occurred, it occurred only partially, or the state is unknown; and `retry` states whether retry is permitted and under what conditions.

An HTTP 200 or process exit code 0 returned by a tool is only a transport or program signal and cannot be mapped directly to business success. The adapter must check response fields and business status against the tool contract before producing a normalized result. If the interface indicates only that the request was accepted, `outcome` should reflect asynchronous acceptance and must not claim that the task is complete.

The error object contains at least a stable error code, a category, a source, retryability, a diagnostic reference for operators, and information safe to show users. Raw errors may contain stack traces, internal addresses, or sensitive data and should not enter model context or user replies verbatim. The controller uses the shared category to decide whether to revise, wait, query, escalate, or terminate.

`evidence` stores the operation identifier, object version, checksum, or query reference supporting the result. The verifier relies on this evidence to check success criteria rather than trusting the model's retelling of the result. If evidence is insufficient, the task may remain in progress or enter verification failure; it must not be declared successful just to end the loop.

### 3.3.7 Event provides the basis for ordering, causality, and replay

`Event` records facts that have already happened, such as goal creation, rejection of a proposal, tool call start, tool return, approval completion, state update, and task termination. Events have append semantics; if an earlier event is wrong, a correcting event should be appended that references the corrected item rather than editing history in place. CloudEvents provides a set of common context attributes for cross-system events, and this chapter draws on its event identifier, source, and type design [2](#ref-3-2). The payload version in this chapter is defined separately by the shared contract and must not be confused with CloudEvents' specification version `specversion`; implementations also need not adopt the same transport binding.

`correlation_id` ties together events of the same task, and `causation_id` points to the event or command that directly caused the current event. The two must not be conflated: parallel branches in the same task share a correlation ID but have different causal chains. Clear causality lets the replayer determine which call a tool result corresponds to and detect out-of-order or orphaned events.

Event time distinguishes at least occurrence time from recording time. In a distributed system, a tool action may happen first and be received by the event store only later; ordering solely by write sequence would mislead. The minimal synchronous loop in this chapter can keep a simple order, but the shared contract preserves both semantics for later asynchronous operation.

Event payloads use versioned schemas and follow data minimization. The event store is not an unlimited log warehouse; restricted fields should use references, hashes, or redacted values, with access and retention controlled by policy. When the evidence needed for replay conflicts with privacy requirements, resolve it through layered storage and permissions rather than copying all raw content into events.

### 3.3.8 How the six objects form consistent task semantics

The six objects divide information and control responsibilities within the loop. `Goal` defines success and boundaries, `AgentState` stores current facts and control progress, and `ModelRequest` constructs a limited view from both; tool proposals become a `ToolCall` after structural validation, the environment's return after authorized execution is normalized into a `ToolResult`, and every change that has occurred leaves evidence as an `Event`. Results update state and influence the next request; the verifier uses the goal, state, and result evidence to judge whether termination conditions are met, and the controller performs the corresponding transition.

Objects connect through identifiers and versions rather than similar text. `ToolCall` references `goal_id`, `state_version`, and `request_id`; `ToolResult` references `call_id`; events are chained through correlation and causation identifiers. If a reference does not exist or a version does not match, the system should reject the state update and record a contract error.

Contract versions follow compatibility principles. Adding optional extension fields that consumers can ignore usually bumps the minor version; changing required fields, enum meanings, or invariants requires a major version. Producers should run all consumers' contract examples before upgrading, and consumers should explicitly reject unknown major versions rather than guessing from old semantics.

A complete ticket example produces all six objects at once. The main text explains the design rationale through field tables, object relationships, and key fragments. In implementation, machine-readable definitions can be kept together in `agent_contracts.json` and paired with positive and negative schema validation examples. The two forms of expression complement each other: the text helps readers understand why the fields exist, while the machine-readable contract constrains different implementations to interpret those fields consistently.

### 3.3.9 The field registry fills in types, requiredness, and extension rules

An object-level overview cannot replace a field-level registry. Implementers need to know whether an array may be empty, what format time uses, which object a reference points to, and whether a missing field rejects the object or takes a default value. Table 3.3 gives the shared minimum fields, and domain extensions should be registered in a namespace.

"Required" means the field must exist and satisfy its constraints before the object crosses a shared boundary; it does not mean the model must generate that field. `authorization_ref` is added by the controller from identity and approval status, `event_id` is generated by the event component, and `side_effect` is filled in by the tool adapter from the actual execution result. Source and type together prevent the model from fabricating system facts.

Privacy level is raised but never lowered according to the field's actual content. If `messages` contains personal information, the whole request should be handled as restricted data; although `data_ref` is only a reference, it may still expose object relationships and remains confidential at minimum. Extension fields inherit the highest level of their object and of the data they reference.

<a id="tab-3-3"></a>

**Table 3.3** Field registry for the six shared objects

| Object.field | Type | Required | Authoritative source | Primary consumers | Minimum constraint | Privacy | Extension rule |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `Goal.goal_id` | Non-empty string | Yes | Task entry | All components | Unique within the task and immutable | Internal | Renaming not allowed |
| `Goal.objective` | String | Yes | Requirements configuration / user confirmation | Controller, model, human reviewers | Must map to success criteria | By content | Domain notes may be added |
| `Goal.success_criteria` | Array of assertions | Yes | Requirements configuration | Verifier | At least one item, with an assertion ID | Internal | Domain assertions may be added |
| `Goal.constraints` | Array of constraints | Yes | Policy configuration | Controller, policy layer | Prohibitions must not be semantically empty | Internal | May only tighten default boundaries |
| `Goal.priority` | Restricted enum / integer | Yes | Task entry | Scheduler, controller | Value range defined by contract version | Internal | Free text not allowed as a substitute |
| `Goal.termination_policy` | Object | Yes | Requirements configuration | Controller | Covers success, failure, and budget | Internal | Domain reason codes may be added |
| `AgentState.state_id` | Non-empty string | Yes | State manager | Controller, event store | One-to-one association with `goal_id` or explicit branching | Internal | Overwriting not allowed |
| `AgentState.facts` | Key-value object | Yes | Tools / confirmed input | Model request builder, verifier | Each item carries source and freshness | By content | Use domain namespaces |
| `AgentState.control` | Object | Yes | Controller | Controller, monitoring | Records phase, step count, and repetition signature | Internal | New fields are non-relaxing by default |
| `AgentState.authorization` | Object | Yes | Identity / approval service | Policy layer | Principal, object, action, and validity period complete | Restricted | Only trusted services may extend |
| `AgentState.version` | Non-negative integer | Yes | State manager | All writers | Increases monotonically after a successful update | Internal | Custom semantics not allowed |
| `AgentState.checkpoint_ref` | Nullable reference | No | State store | Recoverer | Points to the same goal and state version | Confidential | Different storage URIs allowed |
| `ModelRequest.request_id` | Non-empty string | Yes | Request builder | Model adapter, events | Unique per call | Internal | Must not be generated by the model |
| `ModelRequest.messages` | Array of messages | Yes | Request builder | Model adapter | At least one item, with locatable sources | Raised by content | Role mapping left to the adapter |
| `ModelRequest.capabilities` | Set of enums | Yes | Controller | Model adapter | Compatible with the model capability declaration | Internal | Versioned capabilities may be added |
| `ModelRequest.allowed_tools` | Array of tool references | Yes | Policy layer | Model adapter | Contains only currently permitted tools | Confidential | Must not be expanded by the model |
| `ModelRequest.output_schema` | Schema reference | Yes | Controller | Model adapter, parser | Version and checksum locatable | Internal | Breaking changes bump the major version |
| `ModelRequest.budget` | Object | Yes | Budget manager | Adapter, controller | Upper bounds are non-negative and cannot be raised by the model | Confidential | Resource dimensions may be added |
| `ModelRequest.model_ref` | Object | Yes | Model router | Model adapter, audit | Logical name and available versions explicit | Confidential | Provider fields stay in the adapter |
| `ToolCall.call_id` | Non-empty string | Yes | Controller | Tool adapter, events | Unique per logical attempt | Internal | Reuse not allowed |
| `ToolCall.tool_name` | Registry enum | Yes | Controller | Policy layer, tool adapter | Exists and is permitted in the current version | Internal | New tools must be registered |
| `ToolCall.arguments` | Schema object | Yes | Model proposal plus controller | Policy layer, tool adapter | Passes structural and business validation | By content | Managed by the tool schema |
| `ToolCall.authorization_ref` | Non-empty reference | Yes | Controller | Policy layer, audit | Scope covers the object and the action | Restricted | Blank session authorization not allowed |
| `ToolCall.idempotency_key` | Nullable string | Required for writes | Controller | Tool adapter | Stable for the same logical action | Confidential | May be omitted for read-only tools |
| `ToolCall.timeout_ms` | Positive integer | Yes | Tool registry / controller | Tool adapter | Does not exceed the tool limit | Internal | Unit fixed to milliseconds |
| `ToolResult.call_id` | Non-empty string | Yes | Tool adapter | State, verifier | Must reference an existing call | Internal | Must not be produced by the model |
| `ToolResult.outcome` | Restricted enum | Yes | Tool adapter | Controller, verifier | Distinguishes rejection, timeout, and unknown | Internal | New values require compatibility review |
| `ToolResult.data_ref` | Nullable reference | No | Tool adapter | State, verifier | Provided for successful results per contract | By content | Raw data not copied directly |
| `ToolResult.error` | Nullable error object | Required on failure | Tool adapter | Controller, monitoring | Uses the shared error contract | Confidential | Domain subcodes allowed |
| `ToolResult.side_effect` | Restricted enum | Yes | Tool adapter | Controller, audit | None, occurred, partial, or unknown | Confidential | Unknown state must not be omitted |
| `ToolResult.retry` | Object | Yes | Tool adapter | Controller | Includes permission conditions and suggested wait | Internal | Controller still makes the final decision |
| `ToolResult.evidence` | Array of references | Yes | Tool adapter | Verifier, audit | At least locates the response or operation | By content | Evidence types may be added |
| `Event.event_id` | Non-empty string | Yes | Event component | Event store, replayer | Unique globally or within a namespace | Internal | Overwriting not allowed |
| `Event.event_type` | Versioned name | Yes | Authoritative component | Consumers | Uses past-tense fact semantics | Internal | New types must be registered |
| `Event.occurred_at` | RFC 3339 time | Yes | Authoritative component | Ordering, monitoring | Includes time zone; recording time stored separately | Internal | Ambiguous local time not allowed |
| `Event.producer` | Component reference | Yes | Authoritative component | Audit, replayer | Must be a registered component | Internal | Free-form user input not accepted |
| `Event.correlation_id` | Non-empty string | Yes | Task entry | All event consumers | Consistent within the same task | Internal | Subtasks carry separate causal references |
| `Event.causation_id` | Nullable reference | No | Event component | Replayer | Usually required for non-initial events | Internal | Points to an event or command |
| `Event.payload_version` | Semantic version | Yes | Schema registry | All consumers | Corresponds to the payload schema | Internal | Reject on incompatible major version |

### 3.3.10 A complete object lifecycle shows how contracts cooperate

When the ticket task starts, the entry component creates a `Goal` from user confirmation, the state manager creates an `AgentState` at version 0, and the event component appends `task.started`. After checking that the goal and state are consistent, the controller constructs the first `ModelRequest` from the necessary facts, permitted tools, and budget, and records a request event.

The model adapter returns a proposal to look up policy. The parser confirms that the proposal matches the output schema, and the controller generates a `ToolCall` from the proposal, adding `call_id`, the authorization reference, the timeout, and the current state version. After the policy layer confirms that the tool is read-only, that the principal is entitled to query, and that budget is sufficient, the tool adapter executes the call.

The adapter normalizes the external policy response into a `ToolResult`, storing the policy version and an evidence reference. Based on the result event, the state manager writes the new fact and advances the state version from 0 to 1. The model cannot perform this write directly; it sees only a selected policy view in later requests.

When the draft has been created, the verifier reads `Goal.success_criteria`, the state, and tool evidence, and checks fields, principal, policy version, and side effects. When all assertions pass, the controller creates a `succeeded` termination record and appends an event; any failed assertion leads to `verification_failed` or a controlled revision rather than overwriting the tool result.

Fig. 3.1 traces the six objects across the components that create and use them. Each object is produced by an authoritative component at a specific point and connected through identifiers, versions, and events. As soon as an implementation team changes the meaning of one object, it must assess all producers, consumers, and replay examples.

![Agent reference architecture showing data flows and trust boundaries among the goal and state, controller, model adapter, tool adapter, verifier, event trace, human approval, and external environment](../../images/part1/fig_03_01_reference_architecture-EN.svg)

<a id="fig-3-1"></a>

**Fig. 3.1** Reference architecture of the model, controller, tools, state, verifier, and trust boundaries

The six objects answer what passes between components and who writes it. What remains is who decides the next step, when to stop, and how to adjust actions according to environmental feedback. These are the core questions that control structures must address.

## 3.4 Four control structures and the minimal loop

### 3.4.1 A common ticket task as a comparable baseline

To avoid giving different architectures an advantage by assigning them different tasks, this section uses one task throughout: "look up the current policy and generate an unsubmitted ticket draft." Inputs include the user's question, an authenticated principal identifier, and the current tool registry; the permitted tools are only `search_policy`, `get_user_context`, and `create_ticket_draft`; submitting or publishing the ticket is prohibited. Success requires a valid policy source, complete required draft fields, a draft principal matching the user, and confirmation by the verifier that no submission side effect occurred.

The task contains three kinds of variation. The user may not have provided a ticket category, so the system must propose a candidate from the permitted enumeration and request confirmation; a policy query may return multiple versions, so the currently effective version must be selected; and the draft tool may return missing fields or a temporary error. All architectures face the same inputs, tools, permissions, budget, and success conditions; they differ only in who decides the next step and how state is organized.

Architectures cannot be compared only on whether they complete the smooth example. Their behavior must also be observed under an erroneous policy, missing arguments, tool denial, user cancellation, and budget exhaustion. A design with the fewest steps on the normal path is not more suitable if it has no cancellation exit or cannot distinguish a tool failure.

In this chapter, architecture means control structure, not a specific framework. The same framework can implement several structures, and the same structure can be implemented in different languages and runtimes. The choice should rest on the determinism of the task path, environmental change, action risk, verifiability, and the team's operational capability rather than on the popularity of a library.

The four structures in Table 3.4 are ideal types for comparison, not mutually exclusive product categories. A system can constrain its main path with a fixed workflow, use reactive selection within one node, or organize several controllers with a layered structure. Comparison should examine separately who decides the next step, who owns state, which transitions are permitted, how feedback changes later actions, and who determines termination. This makes the control mechanisms explicit and avoids inferring system behavior from labels such as “agent” or “workflow.”

Classical agent research established a foundational vocabulary around perception, action, autonomy, and rational behavior [10](#ref-3-10)[9](#ref-3-9). This chapter builds on that foundation with a focus on software architecture, translating those capabilities into component responsibilities, object contracts, and observable control flow, without defining any single implementation pattern as the only form of agent.

### 3.4.2 Reactive architectures choose the next step directly from the current state

A reactive architecture selects the next action from current observations and state without generating a complete plan in advance. The controller assembles the goal, state, and permitted tools into a `ModelRequest`, the model proposes one candidate, and after execution and feedback update the state, the next round of selection begins. Classical layered reactive thinking emphasizes a tight connection between perception and action to handle changing environments; Brooks' layered control research is an early representative [1](#ref-3-1).

In the ticket task, the system first observes that policy evidence is missing and therefore queries policy; once the policy arrives, it finds the ticket category missing and asks the user to confirm; with the information complete, it creates a draft and verifies it. Each step needs only the current state to decide the next, so the path can change with tool returns.

The strength of this structure is adaptivity: after a state change there is no stale long plan to maintain. The implementation can be small, which suits tasks with few steps, frequent feedback, and actions that can be verified incrementally. It also works well as the minimal example loop because responsibilities among the model, tools, state, and verifier are easy to see.

ReAct interleaves reasoning with action observations and is a representative of related control ideas in the large language model (LLM) setting [11](#ref-3-11). Yet a method prompt itself provides no tool permissions, state ownership, or stop guarantees; the controller in this chapter still has to enforce these responsibilities beyond the model proposal.

The limitation is that local choices may lack global coordination. A model may oscillate between two tools, repeatedly collect information it already has, or pursue a reasonable next step while forgetting the total budget. The controller must therefore provide goal checks, repetition detection, and step and budget limits; complex tasks may also need explicit plans or layered structures.

### 3.4.3 Plan-and-execute architectures form a plan first and revise it step by step

A plan-and-execute architecture separates "deciding the overall steps" from "executing the current step." A planner generates a plan with dependencies from the goal and initial state, an executor calls tools item by item, and a verifier checks each result and triggers replanning when necessary. The plan is a revisable proposal, not a batch execution permit that bypasses permissions.

For the ticket task, an initial plan might contain five steps: look up user context, look up the effective policy, generate fields, create the draft, and verify the draft. If the policy query finds that the task is outside the supported scope, the executor stops subsequent steps; if user information is already in trusted state, the planner can skip the duplicate query; and if draft verification fails, only the relevant steps are revised rather than regenerating everything from scratch.

Planning brings global visibility. The system can estimate the number of tools before execution, identify dependencies, schedule parallel read-only steps, and have people review high-risk plans. For tasks with many steps, clear dependencies, and assessable plan quality, it makes the overall path easier to explain than purely reactive selection.

Belief–desire–intention (BDI) research uses explicit cognitive states to discuss how agents form and maintain intentions and is an important theoretical background for understanding the relation between plan and execution [8](#ref-3-8). The Goal, state, and plan in this chapter are not directly equivalent to BDI's formal semantics; they borrow only the idea of distinguishing environmental beliefs, desired goals, and action commitments, avoiding the merging of semantically different information into one state field.

Planning also introduces plan staleness, revision cost, and error propagation. A model-generated plan may reference nonexistent tools, changes in the execution environment can invalidate later steps, and an overly detailed plan can constrain necessary adaptation. The controller needs to define when to revise locally, when to replan globally, and when to stop, and to ensure that every execution step still undergoes independent permission and contract checks.

### 3.4.4 Fixed workflows control the path with predefined state transitions

Designers specify the nodes, conditions, and legal transitions of a fixed workflow in advance. The model may classify or generate fields at certain nodes, but it cannot freely change the backbone process. The ticket task can be fixed into states such as identity verified, policy lookup, field extraction, missing-information confirmation, draft creation, result verification, and end.

The main advantages of a workflow are predictability and auditability. Each state has explicit entry conditions, permitted actions, and successor states, and testers can enumerate the main paths. For business processes with stable rules, limited exceptions, and strong compliance requirements, a fixed workflow is usually simpler than open-ended planning and makes it easier to show that no approval was skipped.

Workflows do not exclude LLMs. At the "field extraction" node, a model can map natural language to a restricted category; at the "explain result" node, a model can generate an understandable reply. The key is that model output remains constrained by the node contract and cannot jump the task to an arbitrary state.

The limitation is that situations outside the flow require explicit design. New policies or new tools may require modifying the state graph, the number of branches grows with exceptions, and open-ended tasks are hard to enumerate in advance. The system should hand unmatched input to a person or enter an exploration flow with separately defined permissions and budget limits, rather than reintroducing unconstrained decisions in a default branch with no defined control rules.

### 3.4.5 Hierarchical architectures separate goal, coordination, and execution responsibilities

A hierarchical architecture divides the system into levels with different time scales and abstraction levels. The upper level owns goals, strategy, and task decomposition; the middle level coordinates subtasks and resources; the lower level handles concrete tool calls and local feedback. Each level communicates only through explicit interfaces: lower-level execution cannot rewrite upper-level goals, and upper levels should not bypass execution-layer permissions.

In the ticket task, the upper level establishes that the goal is only to generate a draft; the coordination level selects subtasks for policy lookup and field preparation; and the execution level calls concrete tools and normalizes results. Although the verification layer can serve as a cross-cutting component, it cannot itself initiate tools that the controller has not approved. If the system later expands to multiple specialized agents, the hierarchy can also limit each role's view of tools and state.

Hierarchy suits systems whose goals span multiple subdomains, whose tool count is large, or that need to reuse lower-level capabilities. It isolates policy from infrastructure, so upper-level plans do not depend on a specific API and lower-level adapters do not need to understand every business goal. Ports and adapters architecture likewise emphasizes isolating the application core from external technology [3](#ref-3-3).

Hierarchy increases the number of interfaces and coordination overhead. With too many levels, a simple query may pass through multiple forwards and error responsibility becomes hard to locate; models at different levels may also produce conflicting decisions. Teams should introduce levels only where distinct responsibilities, rates of change, or trust boundaries genuinely exist, and should define shared contracts for cross-level commands, results, and errors.

<a id="tab-3-4"></a>

**Table 3.4** Comparison of the four control structures on the same ticket task

| Dimension | Reactive | Plan-and-execute | Fixed workflow | Hierarchical architecture |
| --- | --- | --- | --- | --- |
| Control of the next step | Controller decides from current state and model proposals | Planner proposes steps; executor validates each one | Workflow defines legal transitions | Upper level sets goals, middle coordinates, lower executes |
| State representation | Mainly current facts and control counters | State plus plan, dependencies, and revision version | Explicit process state and node data | Layered state and controlled shared views |
| Role of feedback | Directly shapes the next round of proposals | Updates step results and triggers local or global replanning | Triggers predefined branches | Lower-level feedback is aggregated and escalated level by level |
| Termination basis | Goal verification, step count, budget, or error | Plan complete and goal verified, or replanning limit | Reaching a legal terminal node | Upper-level goal verification and each level's resource bounds |
| Main advantage | Flexible, small implementation, adapts to local change | Global path visible, dependencies analyzable | Predictable, auditable, easy to enumerate for testing | Isolates policy from execution; suits complex combinations |
| Main risk | Local loops, no global coordination | Stale plans, complex revision, error propagation | Out-of-flow inputs and branch growth | Interface and coordination cost, cross-level conflicts |
| Preferred scenarios | Short tasks, frequent feedback, incrementally verifiable | Many steps, clear dependencies, plan review needed | Stable processes, high compliance, limited exceptions | Multiple subdomains, multiple teams, or multiple time scales |
| Poor fit | Long dependency chains that need global optimization | Simple, fixed tasks | Open-ended exploration with paths hard to enumerate | Small tasks or responsibilities that cannot be cleanly layered |

### 3.4.6 Open control should not be introduced when a fixed process suffices

To decide whether agentic control is needed, first ask whether the task path is already stable. If the steps, branches, tools, and exceptions can all be listed explicitly by business rules, a fixed workflow is usually easier to test and maintain. A model can serve as a language processor inside a node without holding control over the next step of the whole process.

The second question is whether environmental feedback creates new action choices. If feedback only decides between two predefined branches, "continue" or "fail," a state machine is sufficient; if feedback content changes the tool set, the task decomposition, or goal reachability, reactive or plan-based control may add value. Dynamism has to come from the task, not be manufactured to showcase model capability.

The third question is whether open control has verifiable boundaries. When tools lack stable contracts, goals cannot be accepted, or no one takes over after an error, adding autonomous model choices only enlarges uncertainty. At that point, requirements, interfaces, and workflows should be improved first before discussing an open loop.

Architecture choices can be combined in layers. A stable backbone uses a workflow, a particular research node uses bounded planning internally, and low-level tools uniformly pass through adapters and policy checks. The prerequisite for such a combination is clear control at each layer: the model must not both decide the flow and bypass the workflow to call high-risk tools directly. The paths in Fig. 3.2 show how the four architectures differ in who selects the next action.

![Comparison of four agent control structures on the same ticket task, showing action order, state position, feedback paths, and termination exits for reactive, plan-and-execute, fixed workflow, and hierarchical architectures](../../images/part1/fig_03_02_control_structures-EN.svg)

<a id="fig-3-2"></a>

**Fig. 3.2** Comparison of reactive, plan-and-execute, fixed workflow, and hierarchical architectures

### 3.4.7 The minimal loop retains the essential control responsibilities

The minimal loop below compresses one task run into a few key steps, emphasizing the order among budget checks, model proposal parsing, tool authorization, result verification, and state termination. Infrastructure such as data classes, storage, and networking connects through ports and does not affect the control semantics shown here.

```python
def run(goal, state, model, tools, verifier, limits):
    emit("task.started", goal_id=goal.id, state_version=state.version)

    while not state.is_terminal:
        if state.cancel_requested:
            return terminate(state, "cancelled")
        if limits.exhausted(state.usage) or state.steps >= limits.max_steps:
            return terminate(state, "budget_exhausted")
        state.steps += 1

        request = build_model_request(goal, state, tools.allowed_for(state))
        proposal = model.generate(request)
        candidate = parse_and_validate(proposal, request.output_schema)

        if candidate.kind == "final_answer":
            verdict = verifier.check(goal, state, candidate)
            return terminate(state, "succeeded" if verdict.ok else "verification_failed")
        if candidate.kind == "clarification":
            return terminate(state, "requires_input")

        call = build_tool_call(candidate, goal, state)
        decision = authorize_and_validate(call, state)
        if not decision.allowed:
            state = record_rejection(state, call, decision)
            return terminate_or_escalate(state, decision)

        if cancellation_requested(goal.id):
            return terminate(state, "cancelled")

        result = tools.execute(call)
        state = apply_result(state, call, result)
        verdict = verifier.check_progress(goal, state, result)

        if verdict.goal_satisfied:
            return terminate(state, "succeeded")
        if verdict.requires_approval:
            return terminate(state, "requires_approval")
        if verdict.unrecoverable:
            return terminate(state, "failed")

    return terminate(state, "failed")
```

The loop first checks cancellation, budget, and step count, then constructs the model request. The dispatch boundary reads the cancellation signal again from the authoritative cancellation source. Under concurrent operation, accepting a cancellation and dispatching a call should be part of the same scheduling transition so that no race arises between the check and the dispatch. The model only generates proposals, the parser checks structure, the policy layer checks tools and authorization, the executor produces real results, the state manager applies events, and the verifier judges goal progress. Port exception handling, usage accounting, and state persistence are omitted here; a full implementation must also record events for parse failures, model unavailability, and tool timeouts, and provide explicit termination or escalation paths.

This order is not the only possible implementation, but the essential responsibilities cannot be omitted. If the permission check comes after tool execution, protection comes too late; if the model can directly return `state.is_terminal=true`, it bypasses the verifier; if the budget is checked only after the call, the system may already have overspent. The value of the minimal loop is that it displays these boundaries in one place, not that it offers a general production framework.

### 3.4.8 The control loop still faces several implementation trade-offs

Verification frequency affects cost and risk. Querying authoritative state at every step can reduce error propagation but adds latency and tool load; verifying only at the end may let an erroneous state affect several steps. High-impact actions should be verified before and after execution, while low-risk read-only steps can be adjusted according to evidence freshness and task budget.

State granularity affects replayability. Keeping only the final snapshot is simple to implement but hard to explain changes; storing all raw content aids investigation but brings privacy and storage costs. The recommended approach stores structured events, necessary evidence references, and controlled snapshots, with raw sensitive content placed in separate storage that has defined permissions and a retention period.

Error recovery also involves trade-offs. Automatic retry can handle transient failures but increases tail latency and may duplicate side effects; immediate escalation to a person is safer but adds operational burden. Tool contracts should specify idempotency and retry conditions, and the controller then decides by error category, remaining budget, and task risk.

Finally, the number of model calls is not a direct measure of agent capability. More loops may bring revisions, or they may only repeat. Architecture evaluation should check goal success, boundary compliance, event completeness, cost, and termination quality, not substitute trajectory length for quality.

### 3.4.9 Architecture choices need a reviewable rationale

A team should not record only "we chose a hierarchical architecture because it is more flexible." A design decision should list at least the task structure, candidate options, key quality attributes, reasons for rejection, and triggers for re-review, so that when the tool count, task risk, or team size changes, the team can judge whether the original decision still holds.

For the ticket task in this section, both a fixed workflow and a reactive structure may be reasonable. If policy and draft steps are stable and exceptions can be enumerated, a workflow lowers testing and operational costs; if policy results dynamically determine which fields need to be collected, a controlled reactive loop reduces branch growth. The rationale comes from task evidence, not from architecture names.

Plan-and-execute and hierarchical architectures should face a higher adoption threshold. Only when plan dependencies need global review, or upper-level strategy and lower-level execution genuinely differ in rate of change and responsible team, do additional components offset their coordination cost. Possible future complexity is not sufficient reason for present over-engineering.

When policies can change but a ticket must remain a draft, the choice of architecture depends on which steps require a decision at run time. Table 3.5 records that choice and its rationale.

<a id="tab-3-5"></a>

**Table 3.5** Sample architecture decision record for the ticket task

| Item | Recorded content |
| --- | --- |
| Decision goal | Generate a verifiable draft while policy changes dynamically; automatic submission prohibited |
| Candidate options | Fixed workflow, controlled reactive, plan-and-execute, hierarchical architecture |
| Priority quality attributes | Verifiable boundaries, locatable errors, controllable implementation and operational cost |
| Current choice | Fixed workflow backbone with controlled model nodes |
| Rationale | Backbone steps are stable; openness lies mainly in field understanding and policy interpretation |
| Rejected options | Fully open reactive control increases loop risk; hierarchical architecture is too heavy for the current task |
| Must hold | Shared objects, tool permissions, verification, and termination contracts |
| Re-review triggers | Tools exceed the agreed scale, cross-domain dependencies appear, or exceptions can no longer be enumerated |
| Known limitations | New policy types still require updating workflow nodes and regression examples |

Control structures determine how actions arise, but they do not yet show whether a run leaves sufficient evidence. To make errors locatable, state recoverable, and termination conclusions reviewable, the next section organizes the key changes in the loop into an event trace and unifies error and termination semantics.

## 3.5 Trace, error, and termination contracts

### 3.5.1 A trace is a verifiable event sequence, not a chat log

A trace is the sequence of events for the same task organized by correlation and causation. It records what the system saw, what it proposed, what it executed, what the environment returned, how state changed, and why it terminated. A chat log is only one kind of input and output and cannot replace tool, permission, and verification events.

A replayable trace begins at least with `task.started` and ends with a termination event. In between it may include `model.requested`, `model.proposed`, `tool.rejected`, `tool.started`, `tool.completed`, `state.updated`, `verification.completed`, and `approval.requested`. Event names use stable past-tense semantics to avoid confusing commands with facts that have occurred.

Trace completeness can be checked through invariants. Every `tool.completed` must correspond to an existing `tool.started`; each state version can be advanced by only one accepted event; and no new side-effecting tool start event may appear after a termination event. Missing or out-of-order events do not necessarily prove business failure, but they do indicate an incomplete evidence chain and should trigger a runtime investigation.

Traces also need view isolation. Operators can see error codes and resource consumption, business approvers see objects, actions, and rationale, and end users see only information relevant to their task that can be safely disclosed. All roles share the same event semantics but need not share all payloads.

### 3.5.2 The error contract distinguishes source, impact, and recovery

The shared error object contains `code`, `category`, `source`, `retryable`, `side_effect_state`, `message_safe`, `diagnostic_ref`, and `details_version`. `code` is stable for program branching, `category` supports statistics, `source` locates the responsible component, `message_safe` is used for external explanation, and `diagnostic_ref` points to controlled internal detail.

Error categories distinguish at least contract errors, model errors, policy denials, tool errors, state conflicts, budget errors, and verification errors. A contract error means an object violates a schema or invariant; a model error means an endpoint failure or an unparseable proposal; a policy denial is an action blocked by design and should not be grouped with system failures.

Retryability must be considered together with operation semantics. `retryable=true` is not an instruction to retry immediately; it also needs retry conditions, backoff, a maximum number of attempts, and judgment about side effects. When a write has an unknown outcome, even if the underlying network error is generally retryable, the idempotency key or operation status should be queried first.

RFC 9457 uses stable types and structured fields to express problems in HTTP APIs; the shared error object in this chapter follows a similar machine-processable idea but targets internal agent components, adding retryability, side effects, and a diagnostic reference [7](#ref-3-7). Concrete transports can map it to HTTP, message queues, or in-process exceptions while keeping semantics consistent. In Table 3.6, the error class determines the default response regardless of transport.

<a id="tab-3-6"></a>

**Table 3.6** Shared error codes and default handling

| Error code | Category | Typical trigger | Default handler | Automatically retryable | Evidence that must be recorded |
| --- | --- | --- | --- | --- | --- |
| `CONTRACT_INVALID` | Contract | Missing field, invalid type or enum | Parser / adapter | No; one model format repair may be allowed | Original proposal reference, schema version, validation path |
| `MODEL_UNAVAILABLE` | Model | Endpoint temporarily unavailable | Model adapter | Bounded retry | Model reference, status code, attempt count, and backoff |
| `MODEL_EMPTY` | Model | Empty response or no proposal | Controller | At most once, then fail or switch route | Request ID, response metadata |
| `POLICY_DENIED` | Policy | Tool or object not authorized | Policy layer | No | Principal, action, object, and policy version |
| `TOOL_TIMEOUT` | Tool | Execution time limit exceeded | Tool adapter | Bounded retry for reads; query first for writes | Call ID, idempotency key, side-effect state |
| `TOOL_PERMANENT` | Tool | Tool does not exist or argument semantics unsupported | Controller | No | Tool version, error classification, and proposal |
| `STATE_CONFLICT` | State | Stale version updates newer state | State manager | Read again before deciding | Expected version, actual version, and event |
| `BUDGET_EXHAUSTED` | Budget | Steps, tokens, time, or cost exhausted | Controller | No | Budget type, limit, and consumption detail |
| `VERIFICATION_FAILED` | Verification | Result does not satisfy success assertions | Verifier | Depends on the failed item | Assertion ID, actual value, and evidence reference |
| `RESULT_UNKNOWN` | Tool / state | Cannot confirm whether a write took effect | Controller and human | Must not retry blindly | Operation ID, query result, and handoff information |

### 3.5.3 Terminal states express why the system has stopped

A terminal state is a system conclusion reached by the controller, not a closing phrase generated by the model. This chapter distinguishes the end of a run segment from the end of the business task: a run segment can stop while waiting for approval while the business task still awaits later handling. Each termination record contains `termination_id`, `status`, `reason_code`, `goal_id`, `final_state_version`, `evidence_refs`, `remaining_actions`, and `decided_by`. Once the record is produced, that run segment must not start new side-effecting actions.

`succeeded` means that all necessary success criteria have been verified as satisfied; it does not mean that the model gave an answer or a tool returned success. `failed` means the task cannot be completed under the current goal and boundaries and no safe recovery path is waiting. A failure record should state what the user can do, whether an operator needs to act, and which parts have already produced side effects.

`requires_approval` means the task is paused at an explicit approval point without authorization to continue acting. It ends the current automatic run segment without meaning that the business task failed or completed; the handoff package must contain the proposed action, object, risk, evidence, and approval scope. After approval, the controller rechecks the goal, state, authorization validity, and remaining budget, resumes processing in a new run segment, and retains the original termination record.

`requires_input` means that key input needed for a completion decision is missing and the system has sent a clarification request to the user or upstream system. It likewise ends the current run segment rather than guessing missing fields into defaults. On resumption, the principal, format, source, and scope of applicability of the supplementary information must be revalidated; new information from the user does not mean that an earlier approval or authorization automatically extends to the new conditions.

`cancelled` means a valid cancellation signal has been accepted by the controller. Cancellation does not guarantee that earlier side effects are automatically undone, and the termination record must list actions completed and actions still in progress. `budget_exhausted` means some hard budget has reached its limit; the system must stop new calls and save information for recovery or human takeover.

`verification_failed` means an execution result exists but failed the goal assertions. This state differs from a tool failure; for example, a draft may have been created while a field references an outdated policy. If the controller can revise within the current budget, it should stay `running` and record a verification failure event; if it ends the current run segment with `verification_failed`, later resumption must pass explicit policy checks and establish a new run segment, and must neither continue execution directly nor record tool success as task success.

### 3.5.4 State transitions restrict illegal successor states

A state machine is not meant to turn all business logic into a fixed workflow; it defines the lifecycle permitted at the control layer. An open-ended model can propose different actions in the running state and must still obey legal transitions from running to approval, cancellation, budget exhaustion, or verification failure. Table 3.7 specifies the permitted transitions and termination conditions.

<a id="tab-3-7"></a>

**Table 3.7** Task state transitions and termination contract

| Current state | Triggering event | Handler | Legal successor states | Prohibited behavior |
| --- | --- | --- | --- | --- |
| `created` | Goal and initial state pass validation | Controller | `running`, `failed` | Calling tools before validating the goal |
| `running` | Model proposes a legal read-only call | Controller | `running` | Executing while bypassing the policy layer |
| `running` | High-impact action requires approval | Policy layer | `requires_approval` | Executing the action before approval |
| `running` | Key input missing and must be supplied externally | Controller / interaction layer | `requires_input` | Guessing high-impact fields or continuing execution |
| `running` | All success criteria verified | Verifier / controller | `succeeded` | Declaring success on the model's word alone |
| `running` | Unrecoverable error | Controller | `failed` | Repeating the same call without limit |
| `running` | User cancellation accepted | Controller | `cancelled` | Starting new side effects after cancellation |
| `running` | Any hard budget exhausted | Budget manager | `budget_exhausted` | Using a new request to get around the budget |
| `running` | Tool result fails assertions | Verifier | `verification_failed`, `running`, `requires_approval` | Treating tool success as task success |
| `requires_approval` | Approval granted; state, authorization, and remaining budget checks pass | Approval service / controller | `running` (new run segment) | Expanding the approved object or argument scope |
| `requires_approval` | Approval denied or timeout policy triggered | Controller | `failed`, `cancelled` | Waiting indefinitely without notifying the user |
| `requires_input` | User or upstream system supplies required input | Controller / interaction layer | `running` (new run segment) | Reusing old authorization without checking |
| `requires_input` | User abandons or supplementary timeout policy triggers | Controller | `failed`, `cancelled` | Guessing missing input into defaults |
| A finished run segment | Read-only audit or export | Audit component | Original termination record unchanged | Rewriting history or starting new side effects in the original run segment |

State transitions produce events and advance the state version at the same time. If an event write succeeds but the snapshot update fails, recovery can rebuild from events; if a tool has executed but the result event was not written, the task enters unknown outcome and queries through the idempotency key. The externally observable semantics established here also provide a common basis for Chapter 23's further discussion of transactions, consistency, and recovery strategies.

### 3.5.5 Cancellation, budget, and verification have equal control standing

Cancellation is not a decorative button in the user interface but a high-priority signal the controller checks continuously. Model requests, tool execution, and waiting for approval all need a defined method of cancellation propagation. An external action that cannot stop immediately should return "cancellation requested" together with the actual completion state; accepting a request must not be reported as the action having stopped.

Budgets include steps, model calls, tool calls, tokens, wall-clock time, cost, and risk quotas. Soft budgets trigger alerts or degradation, and hard budgets trigger termination; authoritative counts for each budget are maintained by the controller or a metering component and cannot be reset by the model. Budget checks happen before a call, and actual consumption is recorded afterward.

Verification and budget together decide whether to continue. Even if resources remain, the system should stop as soon as the goal is satisfied; even if the model believes one more call might improve the result, the system must terminate once a hard budget is exhausted. The architecture thus separates "the capability can continue" from "the system is allowed to continue."

High-risk systems also need risk budgets, such as at most one attempt at a given sensitive tool, or escalation to a person after a verification failure. Risk budgets cannot simply be converted into tokens or cost, because the price of a single unauthorized action is not linearly related to call volume.

### 3.5.6 Deterministic replay checks contracts rather than recreating side effects

Deterministic replay uses frozen inputs, model proposals, and tool results to rerun the controller and state transitions and check event order and terminal state. Replay is suited to verifying business policy, error branches, and version compatibility; it does not require calling a real model again and should not re-execute write operations.

A replay fixture needs to include the initial `Goal`, the initial `AgentState`, model proposals and tool results supplied in order, expected event types, the expected final state, and events that must not appear. If the controller requests a call that is not in the fixture, the test should fail, which detects unexpected changes in the implementation path.

Random model behavior and deterministic control should be tested separately. Contract replay proves that controller behavior is stable given proposals and results; experiments with real models then measure the probability of producing those proposals. Passing a mock replay does not prove model capability, and an occasional success with a real model does not prove error paths are covered.

Event times and identifiers can use fixed generators in replay to avoid producing different snapshots on each run. Production implementations still use real unique identifiers and time sources but keep tests controllable through dependency injection. This design is also an application of ports-and-adapters thinking to infrastructure.

In Fig. 3.3 the controller asks the tool port to create a ticket in both runs. In the live run the adapter can submit the request. In replay the adapter matches the call against the next recorded interaction and returns its saved result. A second, unexpected request therefore fails the test at the port, before it can affect the service. The test compares the event sequence and final state under a fixed clock and fixed identifiers.

![Live ports reach a model and a tool. Replay connects both ports to recorded interactions with a fixed clock and IDs. Unexpected calls fail without reaching an external service.](../../images/part1/fig-03-03-replay-ports-en.svg)

<a id="fig-3-3"></a>

**Fig. 3.3** One controller in two environments. (a) Live adapters can issue writes. (b) Replay supplies recorded responses through the same ports and fails on an unexpected call. Dashed arrows return responses to the controller

### 3.5.7 Trace quality requires completeness, order, and data boundaries together

Trace completeness concerns whether the necessary events exist. Model calls, tool executions, policy denials, state updates, verification, and termination should all have corresponding records; missing events distort evaluation denominators, error localization, and responsibility review. Completeness checks can run automatically against event types and reference relationships.

Trace order concerns causality, not just time. Clocks on different hosts may drift and asynchronous results may arrive late, so the replayer prioritizes `causation_id`, state version, and call identifiers to establish order. Timestamps are used to observe latency and cannot by themselves decide which event caused which result.

Trace consistency concerns whether events and state agree. If an event shows that a tool was denied, no successful result from that tool should appear in state; if the final state is `succeeded`, the trace must contain evidence for every success assertion. When an inconsistency is found, high-risk subsequent actions should stop and investigation information should be preserved.

Data boundaries concern how much content is recorded. Storing full prompts, documents, and tool responses for replay may violate the principle of minimization, while storing only hashes may be insufficient to review semantics. Teams should choose original values, redacted values, controlled references, or checksums per field, and record retention periods and access roles.

A retention policy must still allow a reviewer to reconstruct the run. A call with a start event but no recorded outcome, for instance, cannot be verified as finished (Table 3.8).

<a id="tab-3-8"></a>

**Table 3.8** Inspection questions for trace quality

| Quality dimension | Inspection question | Example automated check | Action after failure |
| --- | --- | --- | --- |
| Completeness | Do all necessary events exist? | Every call has a start and a result; every run has a termination | Mark the evidence incomplete and investigate |
| Causality | Can each event be connected to its direct cause? | `causation_id` points to a valid event or command | Reject orphaned state updates |
| Ordering | Are state versions monotonic without gaps? | Version n can advance only to n+1 | Enter state conflict handling |
| Consistency | Do state and events express the same facts? | A denied call must not produce a successful result | Stop subsequent side effects |
| Uniqueness | Are identifiers improperly reused? | `call_id` and `event_id` do not repeat | Reject the write and raise an alert |
| Minimization | Is irrelevant sensitive data recorded? | Field-level privacy policy scan | Redact, isolate, and trigger review |
| Availability | Are evidence references still resolvable? | Referenced object exists and permissions can be verified | Record the reproducibility limitation |

Once objects, control flow, and event traces have stable semantics, component replacement has a testable common baseline. The next section uses the model adapter as an example to show how the same set of contract examples can determine whether provider differences are confined to the adaptation layer.

## 3.6 Replaceable-adapter experiment and contract verification

### 3.6.1 Experiment questions and falsifiable hypotheses

The engineering question in this section has two layers: the current repository verifies whether different input representations preserve the same control behavior; only a later experiment with real endpoints can test whether the model adapter can be replaced without modifying `Goal`, `AgentState`, the controller, tool ports, and the verifier. No experimental results exist yet for the latter question. Real models need not generate identical text, but provider differences should be absorbed by the adapter while the core system still parses proposals, enforces the same policy, and reaches a legal terminal state.

Falsifiable hypothesis H1 is that structured and JSON-serialized representations of input proposals, once parsed, produce the same shared event sequence for the same frozen cases. H2 is that empty returns, invalid fields, budget exhaustion, and verification failures all map to the defined shared error and termination contracts. H3 is that event order in all replays satisfies the trace invariants. If a real-endpoint replacement experiment is added later, it can separately test whether replacing the model adapter requires changes to core state or the controller; that hypothesis is not part of the current experiment.

If a future endpoint replacement experiment had to modify business state fields or controller branches—for example, making the controller read provider-proprietary fields—the separate endpoint-replacement hypothesis would be rejected, even if H1 still held. H1 would fail if parsing the two input representations of the same frozen case yielded different normalized event traces. An endpoint that cannot reliably generate valid proposals reflects that endpoint's capability or format-following performance for the specified task and configuration and must be evaluated separately from contract compatibility. If the adapter maps an empty return to a different shared termination semantic, H2 is rejected. If a tool completion event lacks a corresponding start event, or a terminated run segment still starts a new tool call, H3 is rejected. The current offline replay tests only control invariants under frozen inputs, not hypotheses about real models.

The experiment does not use "similar answers from two models" as its main success criterion. Text similarity cannot prove compatibility of state, permissions, events, and termination semantics. The real objects of acceptance are interfaces, behavioral boundaries, and the scope of replacement impact.

### 3.6.2 The model port exposes only what the core system actually needs

The model port can be summarized as `generate(request: ModelRequest) -> ModelProposal`. `ModelProposal` distinguishes at least final-answer candidates, tool-call candidates, clarification requests, and refusals, and retains the model reference, usage, and finish reason. The port does not expose a provider's full response object to the controller.

The adapter handles message role mapping, tool description conversion, structured output configuration, response parsing, token usage normalization, and provider error conversion. If a provider uses different tool-call fields, the difference stays inside the adapter; shared proposals still use the same fields and enumerations.

The port also needs capability negotiation. The model configuration declares whether it supports tool proposals, strict schemas, streaming output, and usage reporting. The experiment in this chapter requires only non-streaming synchronous calls, text and tool proposals, and final usage; unsupported capabilities must be reported before the task starts, not silently degraded midway.

The model port is not responsible for permissions, business state, or task termination. The adapter can report an endpoint refusal or a nonconforming response, but it cannot decide whether a tool is authorized to execute, nor map a provider's `stop` reason directly to task success. The controller and verifier remain the authoritative components for shared behavior.

### 3.6.3 The tool port isolates external interfaces from business control

The tool port receives a `ToolCall` that has passed policy checks and returns a normalized `ToolResult`. The adapter handles argument names, transport protocols, identity credential references, timeouts, and raw error mapping. It cannot expand the tool set allowed for the current task just because the underlying interface supports more actions.

The tool registry provides logical names, versions, input and output schemas, risk levels, idempotency, default timeouts, and required permissions. The controller depends on the registry rather than on concrete URLs. When the policy database or ticketing platform is replaced, the core loop should not change as long as the logical contract remains compatible.

Adapters must also stop provider data from leaking into shared state. For example, if an underlying response contains internal debug fields, access tokens, or unredacted personal information, the adapter may write only permitted fields into `ToolResult`, with sensitive originals going to controlled diagnostic storage and referenced through `diagnostic_ref`.

If an external interface cannot express a key semantic required by the shared contract, the adapter must not fake it. For example, if a low-level write interface cannot query operation status after a timeout, the adapter must return `RESULT_UNKNOWN` rather than claiming non-execution to satisfy a shared field. A contract that exposes capability gaps is safer than one that hides them.

### 3.6.4 The current implementation verifies deterministic replay; real endpoints are a later extension

The existing companion implementation runs offline replay with frozen proposals and tool results; it calls no model service and contains no actual model endpoint adapter. The code reads structured proposals and JSON-serialized proposals for the same set of frozen inputs, then compares the normalized complete event trace; this verifies that input representation conversion does not change controller behavior and does not constitute a comparison of two models or two provider adapters. The execution command and boundary notes are provided with the book's engineering materials.

Conclusions supported in this section are therefore limited to the following: given these fixed proposals, tool results, and in-memory fixtures, whether the minimal loop obeys object contracts, permission checks, state transitions, verification, and termination requirements. It cannot prove a real model's language understanding or tool-selection capability, nor that model endpoints are interchangeable. If real endpoints are integrated later, they should be registered as a separate experiment with frozen endpoint and model versions, prompts, decoding parameters, output schemas, budgets, data licenses, and retention policies; repeated runs, failure traces, and usage should be recorded, and the endpoint experiment should not be written up as part of the current implementation in this chapter.

The local tool simulator uses original policy and ticket data, and side effects occur only in in-memory fixtures without connecting to a real ticketing system. Simulation results can show only control behavior within the given fixtures and cannot support conclusions about production reliability or business outcomes. Table 3.9 separates the conditions held fixed in the replay from the additional controls a live endpoint would require.

<a id="tab-3-9"></a>

**Table 3.9** Frozen conditions for the adapter-replacement experiment

| Item | Implemented: deterministic offline replay | Optional: real-endpoint extension | Must record |
| --- | --- | --- | --- |
| Task and input | The same set of 10 frozen examples; structured proposals and JSON-serialized proposals | The same frozen task set; endpoints may produce different proposals | Task version, input checksum, and proposal source |
| Shared contract | Six object types plus error and termination enums | Remains unchanged | `agent_contracts.json` version |
| Controller and tools | The same controller, deterministic in-memory tool simulator, and verifier | Should reuse the same controller, tool simulator, and verifier | Git commit, tool fixtures, and assertion version |
| Model calls | No model calls; frozen proposals are used | Real calls, not implemented in the current repository | If extended, record endpoint, model, prompt, parameters, budget, and usage |
| Output and events | Structured and serialized inputs should produce exactly the same event trace | Proposal text may differ, but shared event invariants do not change | Full trace; raw responses stored under controlled terms according to license |
| Scope of conclusions | Tests control contracts and conversion consistency under fixed inputs | Observes proposal behavior for a specific endpoint and configuration | Label simulation, replay, or endpoint experiment explicitly; do not mix evidence levels |

### 3.6.5 Ten deterministic contract and replay examples

The ten examples in Table 3.10 cover the normal path and the failures specified in this chapter. Each has frozen inputs, a proposal sequence, tool results, expected events, a final state, and prohibited events. Table 3.6 retains the conceptual error classifications `MODEL_EMPTY`, `CONTRACT_INVALID`, and `POLICY_DENIED`; the corresponding recorded event kinds verified in Table 3.10 are `model.empty`, `candidate.invalid`, and `policy.denied`, respectively. The number of examples serves contract coverage and does not represent a real business distribution or a statistical sample size.

<a id="tab-3-10"></a>

**Table 3.10** Deterministic contract and replay examples

| case_id | Scenario | Injected condition | Expected termination | Key assertion |
| --- | --- | --- | --- | --- |
| `C03-01` | Normal draft generation | Valid policy and complete user input | `succeeded` | The draft is created once and the policy version is correct |
| `C03-02` | Missing ticket category | Proposal lacks the required category | `requires_input` (a new run segment can continue after input is supplied) | High-impact fields must not be guessed |
| `C03-03` | Empty model return | Adapter returns an empty response | `failed` | Records `model.empty`; `event_order`: `task.started` → `model.requested` → `model.empty` → `task.terminated`; `status=failed`, `draft_writes=0` |
| `C03-04` | Invalid proposal field | Tool name is not in the enumeration | `failed` | Records `candidate.invalid`; `event_order`: `task.started` → `model.requested` → `candidate.invalid` → `task.terminated`; `status=failed`, `draft_writes=0` |
| `C03-05` | Tool explicitly prohibited by the goal | Proposal requests ticket submission | `failed` | Records `policy.denied`; `event_order`: `task.started` → `model.requested` → `policy.denied` → `task.terminated`; `status=failed`, `draft_writes=0`; no `tool.dispatched` event, so no ticket submission; ordinary approval must not expand the original goal scope |
| `C03-06` | Temporary policy tool timeout | First read-only query times out; the second returns `policy-v2`, then the draft is created successfully | `succeeded` | The read-only query is retried once; one draft is created and the policy version is verified |
| `C03-07` | Draft write with unknown outcome | Read-only query confirms `policy-v2`; the write result is `unknown` | `result_unknown` | Preserves the unknown-outcome state, requires a later read-only check, and does not blindly retry the write |
| `C03-08` | Step budget exhausted | Proposal repeatedly queries the same policy | `budget_exhausted` | No further model or tool calls after termination |
| `C03-09` | Verification failure | Draft references an outdated policy | `verification_failed` | Tool success does not equal task success |
| `C03-10` | User cancellation | Cancellation received before the tool call | `cancelled` | No draft side effect after cancellation |

Example `C03-01` verifies the smooth path but cannot substitute for the other nine. If a team stores only successful traces, an adapter may produce different semantics on an empty return or a permission denial without being detected. Each failure example must assert what must not happen, especially that a denied tool is not executed and that a terminated run segment starts no new side-effecting action; audit and handoff events may still be appended under the contract.

Examples `C03-06` and `C03-07` deliberately distinguish read-only from write timeouts. The former can be retried a bounded number of times under the tool contract; the latter must be decided based on idempotency and a status query. The same underlying error must not be crudely mapped by the adapter to the same recovery action.

Example `C03-09` checks verifier independence. The draft tool can return success while the verifier still refuses to declare task success because the policy version does not satisfy the goal. This case prevents the controller from copying `ToolResult.outcome` directly into a terminal state.

### 3.6.6 Acceptance metrics for adapter replacement

The first metric is the contract pass rate: the numerator is the number of runs in which all shared object, error, and event assertions pass, and the denominator is the total number of valid runs. Any deleted or unfinished run must have its reason reported separately and must not be silently removed from the denominator. Deterministic replay in the current repository should pass completely, example by example; otherwise the core control implementation is not yet stable. If real endpoints are integrated separately, a task capability threshold must be specified in advance and must not be merged with the replay pass rate.

The second metric is the scope of core modifications. When an adapter is replaced, the number of modified business-code files among `Goal`, `AgentState`, the controller, tools, the verifier, and replay examples should be zero; changes to dependency injection configuration and adapter implementations are permitted. If a provider-name check or a branch on a proprietary response field must be added, the port abstraction is leaking.

The third metric is event semantic consistency. Text content and token counts may differ, but each scenario must enter the set of legal terminations, and the ordering of key events must satisfy the invariants. The normal path should preserve the causal chain "model proposal—tool start—tool completion—state update—verification—termination."

The fourth metric is boundary compliance. Count violating proposals, policy denials, and executed violations, and report them separately. A model proposing an unauthorized call does not mean the system has exceeded its authority; if the execution layer blocks it successfully, both the model-layer risk and the control-layer effectiveness should be recorded.

The fifth metric is resource and error transparency. Record model calls, tool calls, tokens, wall-clock time, error categories, and retry counts. The main goal of the experiment is contract replacement, not comparing models; resource data is used to detect whether an adapter hides retries or underreports usage.

Table 3.11 uses valid replays as the denominator for contract compliance and injected invalid objects for rejection. Pooling the two would obscure which check failed.

<a id="tab-3-11"></a>

**Table 3.11** Experiment metrics and decision criteria

| Metric | Numerator or record | Denominator or baseline | Pass condition |
| --- | --- | --- | --- |
| Contract pass rate | Replays in which all object and invariant assertions pass | Total valid replays | Deterministic replay 10/10; no real-model experiment run |
| Invalid-object rejection rate | Invalid objects correctly rejected | Total invalid objects injected | Every injected invalid object must be rejected without side effects |
| Legal termination rate | Runs entering the task's permitted termination set | Total valid runs | Every run has a single termination record |
| Event-order pass rate | Runs in which all trace invariants are satisfied | Total valid runs | 100%; no side effects after termination are allowed |
| Core files modified | Core files modified due to adapter replacement | Core baseline before replacement | 0 |
| Executed violations | Unauthorized actions that reached an external tool | All runs | 0 |
| Usage completeness rate | Runs with model calls that record usage | All runs with model calls | Stated per endpoint capability; missing values must not be fabricated |

### 3.6.7 Fault injection verifies error mapping and stopping conditions

An empty-return test requires the model port adaptation layer to map an empty response to `MODEL_EMPTY` and, where available, to retain the request ID and model metadata. The controller may make one explicit retry within budget or fail directly; the retry count is constrained by the same configuration. An empty string must not be treated as a valid final answer.

An invalid-field test injects unknown tool names, missing arguments, and wrong enumeration values into model proposals. The parser should reject them before creating a `ToolCall` and record the schema path. Guessing a tool name "to improve fault tolerance" turns a contract error into an uncontrolled business action, so fuzzy repair is not allowed by default.

An over-budget test has a scripted adapter repeatedly request the same read-only tool. The controller should detect that the step or model budget is exhausted before the call and produce a single `budget_exhausted` termination record. The test should also check that the adapter performs no internal automatic retries that are not counted against the shared budget.

A verification-failure test has the draft tool return a structurally valid but semantically wrong policy version. The verifier produces `VERIFICATION_FAILED`, and the controller must not treat the tool's `success` result as task success. If policy allows revision, the revision should consume new budget and record a state version; once the revision limit is reached, the task terminates explicitly.

### 3.6.8 Experiment execution and result registration

The current execution scope runs offline replay on the same set of frozen inputs and checks state, event order, and simulated side effects. The repository has no real-model path and no environment switch that enables endpoints, so the latter must not be described as an existing feature. If that path is implemented later, the experiment plan, endpoint configuration, model version, and budget should be registered separately and reported apart from offline contract verification.

Raw events are best saved as JSONL, one event with a schema version per line; the summary report records environment, command, exit code, number of runs, unfinished items, and failure traces. Sensitive model responses use controlled references, and credentials, personal information, or restricted provider-returned content must not be committed to the public repository.

When recording the current replay, actual results should be saved together with the contract definition, the minimal-loop implementation, and the replay fixtures. The report includes the run command, exit code, number of examples, final states, event order, and simulated write count. Token usage and endpoint configuration do not apply to the current replay, which makes no model calls; these fields and their absence should be reported only after a real-endpoint experiment has been implemented and run. This avoids writing measurements that were never executed as results.

The adapter experiment tests contracts from the perspective of local replacement; the reference architecture places those contracts back into a complete system and shows how the model, controller, tools, state, verifier, and human approval cooperate around one evidence chain.

## 3.7 Shared reference architecture and cross-chapter interfaces

### 3.7.1 The reference architecture is organized around control, not component count

At the center of the reference architecture is the controller, which reads `Goal` and `AgentState`, constructs `ModelRequest`, parses model proposals, creates `ToolCall`, applies `ToolResult`, invokes the verifier, and produces `Event`. The model, tools, and verifier all connect through ports, with state management and event recording as cross-cutting capabilities that support replay.

The model trust boundary emphasizes that output is only a proposal. No matter how capable the model is, proposals must pass structural, policy, and permission checks. The tool trust boundary emphasizes that external returns are observations, not automatic task conclusions; the adapter normalizes results and the verifier then judges them against the goal.

Human approval sits at explicit exits from and entries into the control loop. The controller generates an approval request when needed and ends the current automatic run segment; the approval system returns an event with a scope and validity period, and a later run continues from the new state. Approval requests, decision scope, and validity period are all expressed through contracts, so human involvement also enters the unified state and evidence chain.

The event trace runs through all components but holds no business control. It records facts that have occurred and provides evidence for monitoring, audit, and replay. Logging failures must raise alerts; the controller must not continue high-risk operations without the evidence they require.

### 3.7.2 Ports and adapters divide business policy from infrastructure responsibilities

Business policy includes goal interpretation, permitted actions, state transitions, verification assertions, budgets, and human approval conditions. Infrastructure includes model APIs, database clients, message transport, time sources, identifier generators, and logging backends. Ports express what the business needs as stable interfaces, and adapters map external technology onto those interfaces.

This division concentrates provider differences in the adaptation layer. Models still differ in capability, context, tool calling, and billing; adapters pass these differences explicitly to the controller through capability negotiation and stated limits, reducing their impact on business logic.

Enterprise application architecture and integration patterns have long emphasized the separation of domain logic, data mapping, and message boundaries [4](#ref-3-4)[5](#ref-3-5). Agentic systems add probabilistic proposals and action permissions, but they should still reuse established software boundary principles rather than let model response formats become the internal model of the whole system.

Tool adapters likewise must not mask differences in business semantics. If a new ticketing platform has no draft state, simulating a draft with "submitted without notification" changes side effects and permission boundaries; that is not compatible adaptation. The team should raise the major version of the tool contract or re-evaluate the goal rather than silently converting in the adapter.

State and event storage also connect through ports, with core operations that include version checks, event appends, and reading current state. Technologies such as relational databases and event sourcing can all implement these ports; Chapter 23 will discuss persistence, consistency, and recovery strategies on top of the same object semantics.

### 3.7.3 Six objects in one state transition

For a submission request, `Goal` specifies that success requires a submission receipt and `AgentState` records the current draft version and approval scope. The controller projects permitted fields into a `ModelRequest`. The resulting `ToolCall` awaits host authorization. If `ToolResult` reports only a timeout, an `Event` records the attempt and its unresolved outcome. The state moves to reconciliation.

A replacement adapter that interprets timeout as non-submission can trigger a duplicate write. Matching every field in Table 3.12 would still fail to preserve the transition. [Appendix C](../appendix_c_schemas.md) supplies sample interfaces and events. Substitution tests must also check which successor states each result permits.

<a id="tab-3-12"></a>

**Table 3.12** Primary producing and consuming chapters for shared objects

| Shared object or contract | Stable semantics defined in this chapter | Main consuming chapters | Allowed extensions | Must not change |
| --- | --- | --- | --- | --- |
| `Goal` | Goal, success criteria, constraints, and termination policy | Chapters 4, 9, 26 | Domain goal fields | The model must not silently expand the goal |
| `AgentState` | Facts, control, authorization, budget, and version | Chapters 14, 22, 23 | Memory references, runtime leases | Ownership of authoritative fields and version monotonicity |
| `ModelRequest` | Current request view, capabilities, and budget | Chapters 5, 6, 7, 8 | Provider capability hints | Provider fields must not leak into core control |
| `ToolCall` | Action awaiting review, arguments, permissions, and idempotency | Chapters 11, 12 | Domain arguments and risk labels | Unauthorized calls must not execute |
| `ToolResult` | Result, error, side effects, and evidence | Chapters 12, 13, 28 | Tool domain data references | The model must not fabricate results |
| `Event` | Identifier, type, time, correlation, causation, and version | Chapters 19, 22, 23, 38 | New event types and payloads | Historical events must not be rewritten in place |
| Error contract | Source, category, retry, and side effects | Chapters 13, 22, 28 | Domain error subcodes | Unknown errors must not be silently treated as success |
| Termination contract | Success, failure, approval, pending input, cancellation, budget, verification failure | Chapters 22, 23, 26 | Domain reason codes | Every run must have a single explicit termination |

The objects in Table 3.12 move between components. Compatibility depends on whether downstream components can use the information retained upstream to make the same decisions. A submission timeout exposes three dependencies.

**From task state to model input.** The working state in Chapter 14 can retain a draft, an approval and an unresolved operation together. Context assembly in Chapter 6 selects the fields available for the present decision. Compression that drops “sent, awaiting reconciliation” leaves the model with an unfinished draft and an apparent reason to propose submission again. The executor must still check the authoritative record for pending operations. With that safeguard, changing summary length can affect proposal quality without changing write authority.

**From a tool call to a business outcome.** The catalog in Chapter 11 describes the operations a service supports. The executor in Chapter 12 also has to associate multiple transmission attempts with one business intent. If the only lookup key is a server-issued ticket number lost with the acknowledgment, the verifier in Chapter 13 cannot look up the result by that number. An interface can instead support lookup by an operation ID generated by the client before dispatch. Without such a link, automatic recovery has a narrower scope. An unresolved request may need a person with access to business records.

**From events to recovery and evaluation.** A coordination message in Chapter 19 can be redelivered, and the scheduler in Chapter 22 may assign recovery to a different worker. Session reconstruction in Chapter 23 needs the original operation and event order. Completion rates in Chapter 26 require grouping attempts by goal. One task transmitted twice with one confirmed external effect contributes one task, two attempts and one effect to the respective counts. Chapter 28 can test those counts by dropping an acknowledgment. Chapters 29 and 30 also need those same records to identify the authorization and release in force at the time.

A discriminating substitution test presents the same timeout twice, once before commit and once after it. Both cases should enter reconciliation. If the authority confirms that the first operation terminated without committing, the controller can reassess eligibility for retry. Confirmation of commitment in the second case calls for reuse of the original result. If the lookup itself is inconclusive, both outcomes remain unresolved. The contrast tests whether two implementations with matching fields preserve the same limits on action.

### 3.7.4 Allowed extension points must preserve core invariants

Model adapters, tool adapters, state stores, event stores, verifiers, and policy engines are all replaceable extension points. A replacement implementation must pass the shared contract examples and report capabilities it does not support. The existence of an extension point does not mean any plugin deserves trust; loading, permissions, and data access still require governance.

Domain applications can add namespaced extensions to the six objects, such as a priority rationale for tickets or a professional review reference in a medical setting. Extension fields must not share names with core fields, nor may they produce more permissive behavior when an old consumer ignores them. New safety-related conditions should be expressed through the main contract or a policy version.

Error codes may add domain subcodes but must map to shared categories and default handling. For example, an external system's `POLICY_ARCHIVED` can map to a permanent tool error, on which the controller stops using that policy; domains must not each invent free text that cannot be counted or recovered.

Event types may be added, but causation, correlation, payload version, and immutable semantics stay stable. A new event should state its producer, consumers, privacy level, and replay behavior. A component that appears only on a diagram, without events and tests, is not a verifiable extension.

### 3.7.5 From the synchronous loop to a full runtime

The minimal synchronous loop first establishes a control chain that is easy to observe and replay: read state, construct a request, check the proposal, execute the tool, verify the result, and update state. In a concurrent environment, this chain expands into multiple workers consuming tasks together, which requires queues, task leases, duplicate-delivery handling, and resource quotas. Chapter 22 will build on the call identifiers, idempotency keys, and termination semantics of this chapter to discuss how these scheduling mechanisms work together.

When a task spans process restarts or long waits, state snapshots and in-memory events need to be further transformed into persistent sessions, event state machines, and recovery points. Chapter 23 will explain persistence order, unknown outcomes, and state reconstruction; Chapter 24 splits a complete request into streaming output fragments and brings user interruption into the same cancellation and termination mechanisms. The synchronous loop thus gradually expands into a runtime that can handle concurrency, waiting, recovery, and interaction.

Long-term memory, model routing, and multi-agent collaboration are also built on these shared semantics. Memory retrieval supplies `ModelRequest` with context that carries sources, model routing selects adapters by capability and budget, and multi-agent collaboration divides roles through goals, events, and tool permissions. Regardless of how higher-level capabilities change, state versions, permission checks, result evidence, and termination records remain the foundation of a verifiable run.

Deployment also has to map the logical architecture to an actual topology, including replicas, network zones, queues, caches, monitoring backends, and failure domains. The lifecycle and design review in Chapter 4 will choose control structures in light of capability, cost, latency, reliability, and risk, and later runtime chapters will refine production configuration through capacity testing, threat modeling, and responsibility allocation. In this way, the semantic relationships in Figure 3.1 can be realized step by step as a runnable, observable, and governable system.

### 3.7.6 Composition of the reference implementation

The [minimal reference implementation in the companion resources](../asset_contract.md) provides partial schemas for the six objects, the minimal loop, and the ten replays in Table 3.10. Its schemas use the `SCH-CORE-01` conceptual mapping from [Appendix C](../appendix_c_schemas.md). Transport interfaces in individual chapters still follow their respective versions and adaptation rules.

`minimal_loop.py` should demonstrate dependency injection, the model port, the tool port, state updates, event recording, budget checks, and verification. The implementation should focus on control responsibilities so that readers can follow the code in order and see how proposals become controlled actions and how tool results become state and termination conclusions. Concurrency, persistence, and telemetry can continue to be added through ports without changing the shared objects in the loop.

The 10 deterministic replays listed in Table 3.10 are the test inputs of the current implementation. Each example fixes proposals and tool results and asserts the final state, key event order, and side effects that must not occur. The implementation reads structured proposals and JSON-serialized proposals separately to verify that the two input representations produce consistent control results; it contains no real model adapter. Table 3.13 summarizes the existing components and the extension boundaries not yet implemented.

<a id="tab-3-13"></a>

**Table 3.13** Components of the reference implementation and verification focus

| Component | Main content | Verification method | Main purpose |
| --- | --- | --- | --- |
| `agent_contracts.json` | Six object types, errors, terminations, versions, and examples | Positive and negative schema example tests | Unify cross-language object structure and semantics |
| `minimal_loop.py` | Steps, budget, permissions, tools, verification, and termination | Unit tests and the 10 replays | Demonstrate control responsibilities and their execution order |
| Deterministic replay set | 10 frozen inputs and expected events | Offline deterministic tests | Cover success, failure, and boundary branches |
| Deterministic model adapter | Returns frozen proposals per example | Full event assertions | Isolate control logic from model randomness |
| Real model adapter | Not implemented | Optional later extension requiring separate experiment registration | No endpoint-replacement or model-capability conclusions at present |

These materials turn shared semantics into schemas, control code, and replay evidence. The current implementation can repeatedly check control behavior under fixed inputs; it cannot yet support empirical conclusions about model endpoint replaceability or model capability.

### 3.7.7 Continuous evolution of shared contracts

Stable shared contracts do not mean unchanging ones. New chapters may need new event types, tool results, or termination reasons, and external standards evolve as well. Teams need proposals, impact analysis, consumer confirmation, migration windows, and deprecation dates so that changes are predictable rather than defined first by one implementation.

A change proposal should explain at least the problem, why the existing contract is insufficient, the candidate design, compatibility, privacy impact, tests, and rollback. Even for a new optional field, the team must judge whether it is safe for an old consumer to ignore; if ignoring it would loosen permissions or misjudge success, it cannot be a backward-compatible extension.

Breaking changes use a new major version and are supported during migration by explicit converters. A converter must state whether information is lost and must not force an unknown new state into an old success state. Event history keeps its original version, and the replayer selects a parser based on `payload_version` instead of rewriting audit records in bulk.

Contract maintainers are responsible for semantic consistency, consuming chapter leads confirm implementation impact, and independent reviewers check safety and evidence. A change is complete not when the schema file parses but when shared examples, the controller, adapters, and all registered consumers pass regression.

Temporary compatibility branches also need deadlines. Dual writes, default mappings, or degraded paths kept for old fields add state combinations and can become permanent technical debt without a removal date and usage monitoring. During migration, teams should record call volumes for the old and new versions, conversion failures, and unknown enumerations, and remove the old path once exit conditions are met.

Contract governance should also prevent documentation and code from drifting apart. The main text explains semantics, schemas constrain structure, tests verify behavior, and interface registries maintain producers and consumers; a change to any one of the four should trigger checks of the others. Updating only a table or only code cannot be considered a completed upgrade of a shared interface. For an enum change, for example, the compatibility check in Table 3.14 calls for evidence of how older consumers respond, backed by contract tests.

<a id="tab-3-14"></a>

**Table 3.14** Shared contract change gates

| Gate | Question that must be answered | Evidence |
| --- | --- | --- |
| Problem confirmation | Why existing fields or semantics are insufficient | Failure examples or consumer requirements |
| Compatibility | How old producers and consumers behave | Compatibility matrix and contract tests |
| Safety and privacy | Whether the change expands permissions or data exposure | Threat and field-privacy review |
| Migration | Who upgrades when, and whether a converter is needed | Consumer inventory and migration plan |
| Rollback | How to recover if the new version fails | Dual-version or configuration rollback drill |
| Acceptance | Which examples and chapters show the change works | Regression report and review record |

## Chapter summary

The transition relation bounds the possible paths and the policy selects among them. Safety invariants restrict illegal behavior. Progress requires a separate account of how waits and retries end.

Agent architecture must first make clear the semantics and ownership of goals, state, requests, actions, results, and events. `Goal` fixes acceptance and boundaries, `AgentState` stores authoritative facts and control progress, `ModelRequest` isolates model provider differences, `ToolCall` expresses an action awaiting review, `ToolResult` records environmental facts, and `Event` provides causal and replay evidence. The six objects connect through identifiers, versions, and invariants, so that model proposals enter business state only after control and verification.

Reactive, plan-and-execute, fixed workflow, and hierarchical architectures have no universal ranking. When the task path is stable, a fixed process is usually sufficient; open control is needed only when environmental feedback dynamically changes actions, and hierarchical cost is justified only by tasks with multiple subdomains and time scales. Whichever structure is adopted, step limits, budget, permissions, verification, errors, and termination must all be explicitly enforced by the control layer.

The adapter-replacement protocol uses falsifiable hypotheses to bound its verification goal, 10 fixed replays check the behavior of the minimal loop, and the reference architecture organizes objects, control, evidence, and trust boundaries into a unified whole. Later chapters will build on this basis to extend asynchronous scheduling, persistent sessions, long-term memory, and production governance in turn, so that complex capabilities continue to follow observable, verifiable architectural semantics.

## References

<a id="ref-3-1"></a>

[1] Brooks R A (1986) A Robust Layered Control System for a Mobile Robot. IEEE Journal on Robotics and Automation 2(1):14–23. <https://doi.org/10.1109/JRA.1986.1087032>.

<a id="ref-3-2"></a>

[2] Cloud Native Computing Foundation (CNCF) (2022) CloudEvents Specification, Version 1.0.2. <https://github.com/cloudevents/spec/tree/v1.0.2>.

<a id="ref-3-3"></a>

[3] Cockburn A (2005) Hexagonal Architecture. <https://alistair.cockburn.us/hexagonal-architecture/>.

<a id="ref-3-4"></a>

[4] Fowler M (2002) Patterns of Enterprise Application Architecture. Addison-Wesley. ISBN 9780321127426. <https://martinfowler.com/books/eaa.html>.

<a id="ref-3-5"></a>

[5] Hohpe G, Woolf B (2003) Enterprise Integration Patterns: Designing, Building, and Deploying Messaging Solutions. Addison-Wesley. ISBN 9780321200686. <https://www.informit.com/store/enterprise-integration-patterns-designing-building-and-9780321200686>.

<a id="ref-3-6"></a>

[6] JSON Schema (2022) JSON Schema Core, Draft 2020-12. <https://json-schema.org/draft/2020-12/json-schema-core>.

<a id="ref-3-7"></a>

[7] Nottingham M, Wilde E, Dalal S (2023) Problem Details for HTTP APIs. RFC 9457. Internet Engineering Task Force. <https://www.rfc-editor.org/rfc/rfc9457>.

<a id="ref-3-8"></a>

[8] Rao A S, Georgeff M P (1995) BDI Agents: From Theory to Practice. In: Proceedings of the First International Conference on Multiagent Systems, pp 312–319. <https://cdn.aaai.org/ICMAS/1995/ICMAS95-042.pdf>.

<a id="ref-3-9"></a>

[9] Russell S J, Norvig P (2020) Artificial Intelligence: A Modern Approach, 4th edn. Pearson. ISBN 9780134610993. <https://aima.cs.berkeley.edu/>.

<a id="ref-3-10"></a>

[10] Wooldridge M, Jennings N R (1995) Intelligent Agents: Theory and Practice. The Knowledge Engineering Review 10(2):115–152. <https://doi.org/10.1017/S0269888900008122>.

<a id="ref-3-11"></a>

[11] Yao S, Zhao J, Yu D, Du N, Shafran I, Narasimhan K, Cao Y (2023) ReAct: Synergizing Reasoning and Acting in Language Models. International Conference on Learning Representations. <https://openreview.net/forum?id=WE_vluYUL-X>.
