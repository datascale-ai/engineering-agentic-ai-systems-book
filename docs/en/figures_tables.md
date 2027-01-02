# Figures and Tables

[Fig. FM-1](preface.md#fig-fm-1) The nine parts of the handbook and the agent execution cycle

The entries follow the nine parts of the book. Each number links to the figure or table in context, including its sources and conditions of use. Page numbers depend on final typesetting. Permissions must be checked for each asset separately from the code license.

## [Chapter 1: Introduction to Agentic AI](part1/ch01_agentic_ai_overview.md)

| Item | Caption |
| --- | --- |
| [Fig. 1.1](part1/ch01_agentic_ai_overview.md#fig-1-1) | A minimal feedback loop. Waiting and stopping are valid outcomes. Each proposed action must pass a pre-execution check. The components are independent of any particular framework's classes or functions |
| [Table 1.1](part1/ch01_agentic_ai_overview.md#tab-1-1) | Seven aspects of an agentic system |
| [Table 1.2](part1/ch01_agentic_ai_overview.md#tab-1-2) | What each description tells us and what remains to be established |
| [Fig. 1.2](part1/ch01_agentic_ai_overview.md#fig-1-2) | Five dimensions of a single system. Human interaction, process structure, automation, feedback control, and discretion over actions can coexist |
| [Table 1.3](part1/ch01_agentic_ai_overview.md#tab-1-3) | Decision variables and engineering objects |
| [Table 1.4](part1/ch01_agentic_ai_overview.md#tab-1-4) | A hypothetical literature search and the decisions it prompts |
| [Table 1.5](part1/ch01_agentic_ai_overview.md#tab-1-5) | Three implementations for the refund scenario |
| [Table 1.6](part1/ch01_agentic_ai_overview.md#tab-1-6) | Outcomes and conditions for proceeding |
| [Table 1.7](part1/ch01_agentic_ai_overview.md#tab-1-7) | Deriving a task contract from user and operational needs |
| [Table 1.8](part1/ch01_agentic_ai_overview.md#tab-1-8) | Tracing symptoms to components that may require repair |
| [Table 1.9](part1/ch01_agentic_ai_overview.md#tab-1-9) | Task environments and their main system requirements |
| [Table 1.10](part1/ch01_agentic_ai_overview.md#tab-1-10) | How the nine parts support the design of agentic AI systems |
| [Fig. 1.3](part1/ch01_agentic_ai_overview.md#fig-1-3) | Relationship among the nine parts. Tests and observations from engineering practice inform architectural choices |

## [Chapter 2: From Large Language Models to AI Agents](part1/ch02_from_llms_to_agents.md)

| Item | Caption |
| --- | --- |
| [Table 2.1](part1/ch02_from_llms_to_agents.md#tab-2-1) | Uncertainty arises jointly from the model, the task, and the environment |
| [Table 2.2](part1/ch02_from_llms_to_agents.md#tab-2-2) | Tokens, context, and state compared |
| [Table 2.3](part1/ch02_from_llms_to_agents.md#tab-2-3) | Error types in the model–controller–environment layers |
| [Table 2.4](part1/ch02_from_llms_to_agents.md#tab-2-4) | Confident phrasing does not guarantee interface availability |
| [Table 2.5](part1/ch02_from_llms_to_agents.md#tab-2-5) | Information required to turn a raw response into control feedback |
| [Table 2.6](part1/ch02_from_llms_to_agents.md#tab-2-6) | Minimal state fields for an account recovery task |
| [Fig. 2.1](part1/ch02_from_llms_to_agents.md#fig-2-1) | Single-turn model versus controlled feedback loop |
| [Table 2.7](part1/ch02_from_llms_to_agents.md#tab-2-7) | Main objects in the loop and their responsibility boundaries |
| [Table 2.8](part1/ch02_from_llms_to_agents.md#tab-2-8) | Detection and protection matrix for model capabilities and typical failures |
| [Table 2.9](part1/ch02_from_llms_to_agents.md#tab-2-9) | Protection layers and acceptable evidence |
| [Table 2.10](part1/ch02_from_llms_to_agents.md#tab-2-10) | Recommended fields and a complete example for the failure catalog |
| [Table 2.11](part1/ch02_from_llms_to_agents.md#tab-2-11) | Task set and task cards |
| [Table 2.12](part1/ch02_from_llms_to_agents.md#tab-2-12) | Experimental budget and record fields |
| [Table 2.13](part1/ch02_from_llms_to_agents.md#tab-2-13) | Task-level result record template for the three-way comparison experiment |
| [Table 2.14](part1/ch02_from_llms_to_agents.md#tab-2-14) | Six engineering layers carry different responsibilities |
| [Table 2.15](part1/ch02_from_llms_to_agents.md#tab-2-15) | Choosing the minimal sufficient design based on task conditions |
| [Fig. 2.2](part1/ch02_from_llms_to_agents.md#fig-2-2) | Six-stage engineering evolution from prompts to production governance |

## [Chapter 3: Foundations of Agent Architectures](part1/ch03_agent_architecture.md)

| Item | Caption |
| --- | --- |
| [Table 3.1](part1/ch03_agent_architecture.md#tab-3-1) | Control structures in the transition-system model |
| [Table 3.2](part1/ch03_agent_architecture.md#tab-3-2) | Responsibilities and core fields of the six shared objects |
| [Table 3.3](part1/ch03_agent_architecture.md#tab-3-3) | Field registry for the six shared objects |
| [Fig. 3.1](part1/ch03_agent_architecture.md#fig-3-1) | Reference architecture of the model, controller, tools, state, verifier, and trust boundaries |
| [Table 3.4](part1/ch03_agent_architecture.md#tab-3-4) | Comparison of the four control structures on the same ticket task |
| [Fig. 3.2](part1/ch03_agent_architecture.md#fig-3-2) | Comparison of reactive, plan-and-execute, fixed workflow, and hierarchical architectures |
| [Table 3.5](part1/ch03_agent_architecture.md#tab-3-5) | Sample architecture decision record for the ticket task |
| [Table 3.6](part1/ch03_agent_architecture.md#tab-3-6) | Shared error codes and default handling |
| [Table 3.7](part1/ch03_agent_architecture.md#tab-3-7) | Task state transitions and termination contract |
| [Table 3.8](part1/ch03_agent_architecture.md#tab-3-8) | Inspection questions for trace quality |
| [Table 3.9](part1/ch03_agent_architecture.md#tab-3-9) | Frozen conditions for the adapter-replacement experiment |
| [Table 3.10](part1/ch03_agent_architecture.md#tab-3-10) | Deterministic contract and replay examples |
| [Table 3.11](part1/ch03_agent_architecture.md#tab-3-11) | Experiment metrics and decision criteria |
| [Table 3.12](part1/ch03_agent_architecture.md#tab-3-12) | Primary producing and consuming chapters for shared objects |
| [Table 3.13](part1/ch03_agent_architecture.md#tab-3-13) | Components of the reference implementation and verification focus |
| [Table 3.14](part1/ch03_agent_architecture.md#tab-3-14) | Shared contract change gates |

## [Chapter 4: Agentic AI System Lifecycle and Design Principles](part1/ch04_system_lifecycle_design.md)

| Item | Caption |
| --- | --- |
| [Table 4.1](part1/ch04_system_lifecycle_design.md#tab-4-1) | Five-stage lifecycle gates |
| [Table 4.2](part1/ch04_system_lifecycle_design.md#tab-4-2) | Lifecycle anti-patterns and corrective gates |
| [Fig. 4.1](part1/ch04_system_lifecycle_design.md#fig-4-1) | Lifecycle gates and return paths across definition, architecture, build, evaluation, and deployment |
| [Table 4.3](part1/ch04_system_lifecycle_design.md#tab-4-3) | Quality-attribute scenarios and lifecycle evidence |
| [Table 4.4](part1/ch04_system_lifecycle_design.md#tab-4-4) | Checkable requirements for the four design principles |
| [Table 4.5](part1/ch04_system_lifecycle_design.md#tab-4-5) | Design and acceptance fields for the loop elements |
| [Table 4.6](part1/ch04_system_lifecycle_design.md#tab-4-6) | Responsibilities and timing of loop gates |
| [Fig. 4.2](part1/ch04_system_lifecycle_design.md#fig-4-2) | Loop control, budget consumption, abort, and escalation exits |
| [Table 4.7](part1/ch04_system_lifecycle_design.md#tab-4-7) | Design decision record for the purchase-draft options |
| [Table 4.8](part1/ch04_system_lifecycle_design.md#tab-4-8) | Decision confidence and permitted scope of action |
| [Table 4.9](part1/ch04_system_lifecycle_design.md#tab-4-9) | Design review checklist for agentic systems |
| [Table 4.10](part1/ch04_system_lifecycle_design.md#tab-4-10) | Sample design review findings and resolution records |
| [Table 4.11](part1/ch04_system_lifecycle_design.md#tab-4-11) | Design decision record template |
| [Table 4.12](part1/ch04_system_lifecycle_design.md#tab-4-12) | Sample lifecycle gate entries |
| [Table 4.13](part1/ch04_system_lifecycle_design.md#tab-4-13) | Sample claim and engineering evidence index |
| [Table 4.14](part1/ch04_system_lifecycle_design.md#tab-4-14) | Evidence handoff to Chapters 26–27 |
| [Table 4.15](part1/ch04_system_lifecycle_design.md#tab-4-15) | Risk and governance handoff to Chapters 28–30 |
| [Table 4.16](part1/ch04_system_lifecycle_design.md#tab-4-16) | Composition and verification focus of the engineering launch package |
| [Table 4.17](part1/ch04_system_lifecycle_design.md#tab-4-17) | Engineering launch package readiness check |

## [Chapter 5: Prompting and Instruction Hierarchies](part2/ch05_prompt_instruction_hierarchies.md)

| Item | Caption |
| --- | --- |
| [Table 5.1](part2/ch05_prompt_instruction_hierarchies.md#tab-5-1) | How policy, tasks, and data are used |
| [Fig. 5.1](part2/ch05_prompt_instruction_hierarchies.md#fig-5-1) | Trust boundaries for messages and authorization at execution time |
| [Table 5.2](part2/ch05_prompt_instruction_hierarchies.md#tab-5-2) | Role semantics across three API families |
| [Table 5.3](part2/ch05_prompt_instruction_hierarchies.md#tab-5-3) | Prompt conflicts and failure modes |
| [Table 5.4](part2/ch05_prompt_instruction_hierarchies.md#tab-5-4) | API results for the two prompt layouts |
| [Fig. 5.2](part2/ch05_prompt_instruction_hierarchies.md#fig-5-2) | Prompt releases, evidence requirements, and rollback |

## [Chapter 6: Context Engineering and Structured Outputs](part2/ch06_context_structured_outputs.md)

| Item | Caption |
| --- | --- |
| [Table 6.1](part2/ch06_context_structured_outputs.md#tab-6-1) | Retention rules for five types of context |
| [Table 6.2](part2/ch06_context_structured_outputs.md#tab-6-2) | Information budget ledger |
| [Fig. 6.1](part2/ch06_context_structured_outputs.md#fig-6-1) | Context assembly pipeline with a budget ledger |
| [Table 6.3](part2/ch06_context_structured_outputs.md#tab-6-3) | API results for three context assembly strategies |
| [Fig. 6.2](part2/ch06_context_structured_outputs.md#fig-6-2) | Validation stages between structured output and external action |
| [Table 6.4](part2/ch06_context_structured_outputs.md#tab-6-4) | Output error and recovery matrix |

## [Chapter 7: Model Selection, Routing, and Capability Contracts](part2/ch07_model_routing_contracts.md)

| Item | Caption |
| --- | --- |
| [Table 7.1](part2/ch07_model_routing_contracts.md#tab-7-1) | Capability contract checklist |
| [Fig. 7.1](part2/ch07_model_routing_contracts.md#fig-7-1) | Decision tree for model routing, quality escalation, and failover |
| [Table 7.2](part2/ch07_model_routing_contracts.md#tab-7-2) | Task cost ledger |
| [Table 7.3](part2/ch07_model_routing_contracts.md#tab-7-3) | Capability registry for three simulated endpoints |
| [Table 7.4](part2/ch07_model_routing_contracts.md#tab-7-4) | CPU simulation results for three routing strategies |
| [Fig. 7.2](part2/ch07_model_routing_contracts.md#fig-7-2) | Quality and cost in the CPU simulation. Costs are in simulated units. Success rates cover only the 30 eligible tasks |

## [Chapter 8: Reasoning with Foundation Models](part2/ch08_foundation_model_reasoning.md)

| Item | Caption |
| --- | --- |
| [Table 8.1](part2/ch08_foundation_model_reasoning.md#tab-8-1) | Budgets and verification methods by solution strategy |
| [Fig. 8.1](part2/ch08_foundation_model_reasoning.md#fig-8-1) | Where verification occurs in four solution strategies |
| [Table 8.2](part2/ch08_foundation_model_reasoning.md#tab-8-2) | Three model strategies and a local enumeration baseline for four-person assignments |
| [Fig. 8.2](part2/ch08_foundation_model_reasoning.md#fig-8-2) | How reasoning evidence enters the audit record |

## [Chapter 9: Task Decomposition and Planning](part3/ch09_task_decomposition_planning.md)

| Item | Caption |
| --- | --- |
| [Fig. 9.1](part3/ch09_task_decomposition_planning.md#fig-9-1) | Two prerequisites for approval and independent verification after submission |
| [Table 9.1](part3/ch09_task_decomposition_planning.md#tab-9-1) | Example subtask schema |
| [Fig. 9.2](part3/ch09_task_decomposition_planning.md#fig-9-2) | Static validation, preflight review, execution, and independent verification of the outcome |
| [Table 9.2](part3/ch09_task_decomposition_planning.md#tab-9-2) | Plan defect matrix |
| [Table 9.3](part3/ch09_task_decomposition_planning.md#tab-9-3) | Deterministic experiment results for three plan-processing configurations |
| [Table 9.4](part3/ch09_task_decomposition_planning.md#tab-9-4) | Key terms and common confusions |

## [Chapter 10: Iterative Reasoning and Plan Revision](part3/ch10_iterative_reasoning_revision.md)

| Item | Caption |
| --- | --- |
| [Fig. 10.1](part3/ch10_iterative_reasoning_revision.md#fig-10-1) | Four decisions at a checkpoint |
| [Table 10.1](part3/ch10_iterative_reasoning_revision.md#tab-10-1) | Revision triggers, evidence, actions, and limits |
| [Fig. 10.2](part3/ch10_iterative_reasoning_revision.md#fig-10-2) | Preserving history across a plan revision |
| [Table 10.2](part3/ch10_iterative_reasoning_revision.md#tab-10-2) | Task completion and budget consumption by strategy (time in simulated ticks) |
| [Table 10.3](part3/ch10_iterative_reasoning_revision.md#tab-10-3) | Terms used in plan revision |

## [Chapter 11: Tool Discovery, Selection, and Calling](part3/ch11_tool_discovery_calling.md)

| Item | Caption |
| --- | --- |
| [Fig. 11.1](part3/ch11_tool_discovery_calling.md#fig-11-1) | Tool admission and result verification |
| [Table 11.1](part3/ch11_tool_discovery_calling.md#tab-11-1) | Selected tool cards from the twelve-tool catalog |
| [Table 11.2](part3/ch11_tool_discovery_calling.md#tab-11-2) | Error semantics and response boundaries |
| [Fig. 11.2](part3/ch11_tool_discovery_calling.md#fig-11-2) | Trust boundaries for local and remote tools |
| [Table 11.3](part3/ch11_tool_discovery_calling.md#tab-11-3) | Selection results by catalog group |
| [Table 11.4](part3/ch11_tool_discovery_calling.md#tab-11-4) | Tool interface terminology |

## [Chapter 12: Action Execution and External Operations](part3/ch12_action_execution.md)

| Item | Caption |
| --- | --- |
| [Fig. 12.1](part3/ch12_action_execution.md#fig-12-1) | A committed write with a lost response |
| [Table 12.1](part3/ch12_action_execution.md#tab-12-1) | Operation risks and control gates |
| [Table 12.2](part3/ch12_action_execution.md#tab-12-2) | Retry decisions |
| [Fig. 12.2](part3/ch12_action_execution.md#fig-12-2) | Checking the ticket outcome before releasing reserved quota |
| [Table 12.3](part3/ch12_action_execution.md#tab-12-3) | Business effects by fault scenario |
| [Table 12.4](part3/ch12_action_execution.md#tab-12-4) | Boundary cases and the limits of the evidence |
| [Table 12.5](part3/ch12_action_execution.md#tab-12-5) | Key terms and common distinctions |

## [Chapter 13: Action Traces, Verification, and Recovery](part3/ch13_action_traces_recovery.md)

| Item | Caption |
| --- | --- |
| [Fig. 13.1](part3/ch13_action_traces_recovery.md#fig-13-1) | From the user’s goal to independent verification |
| [Table 13.1](part3/ch13_action_traces_recovery.md#tab-13-1) | Example action trace fields |
| [Table 13.2](part3/ch13_action_traces_recovery.md#tab-13-2) | Acceptance rules |
| [Fig. 13.2](part3/ch13_action_traces_recovery.md#fig-13-2) | Recovery decisions after verification |
| [Table 13.3](part3/ch13_action_traces_recovery.md#tab-13-3) | Initial judgments and query costs by verification method |

## [Chapter 14: Agent State, Working Memory, and Context Management](part4/ch14_state_working_memory_context.md)

| Item | Caption |
| --- | --- |
| [Fig. 14.1](part4/ch14_state_working_memory_context.md#fig-14-1) | The summary and the current task state on a work desk. The note can omit a condition. The application on the clipboard still shows pending approval. Luggage and paperwork place the state in a concrete task |
| [Table 14.1](part4/ch14_state_working_memory_context.md#tab-14-1) | Write authority and validity of state |
| [Fig. 14.2](part4/ch14_state_working_memory_context.md#fig-14-2) | Task state, working memory, and model context. The blue path reads current business state directly before execution. A summary is derived working memory and has no authority to change approval or budget. The diagram omits model and storage adapters to show the two paths clearly |
| [Table 14.2](part4/ch14_state_working_memory_context.md#tab-14-2) | Task state fields and update responsibilities. The fields belong to this chapter's local schema. Validity limits use in a current check. Logs may follow a separate retention schedule |
| [Fig. 14.3](part4/ch14_state_working_memory_context.md#fig-14-3) | Sequence of a state update and summary generation. State version eight corresponds to fact revision four. During generation a new fact advances the state to version nine and the facts to revision five. Reject the old summary and reread before publishing. Solid lines show requests or data delivery. Dashed lines show responses |
| [Table 14.3](part4/ch14_state_working_memory_context.md#tab-14-3) | Handling summary omissions and state conflicts. The acceptance criteria are checks the receiving service can perform independently of model fluency |
| [Table 14.4](part4/ch14_state_working_memory_context.md#tab-14-4) | Local results for deterministic representation retention. Each condition uses 50 snapshots and 200 current facts. Sizes include the full serialized object. No language model was called |
| [Table 14.5](part4/ch14_state_working_memory_context.md#tab-14-5) | Capacity of the recent-utterance summary. The limit applies only to utterance text. The data, selection order, and evaluator are fixed |
| [Table 14.6](part4/ch14_state_working_memory_context.md#tab-14-6) | Key terms and boundaries |

## [Chapter 15: Long-Term Memory and Personalization](part4/ch15_long_term_memory.md)

| Item | Caption |
| --- | --- |
| [Fig. 15.1](part4/ch15_long_term_memory.md#fig-15-1) | A one-time ticket and a standing preference. The calendar gives the midday departure for this trip. The filing cabinet preserves the user's standing default. Both apply within their own scopes |
| [Table 15.1](part4/ch15_long_term_memory.md#tab-15-1) | Scope of departure-time records |
| [Fig. 15.2](part4/ch15_long_term_memory.md#fig-15-2) | Long-term memory lifecycle. Candidates and active records remain separate. Recall checks identity, scope, and validity before ranking. Correction and revocation reach the primary record and its derived layers |
| [Table 15.2](part4/ch15_long_term_memory.md#tab-15-2) | A memory card with a completed example. The validity interval governs use. Retention and deletion status are tracked separately |
| [Table 15.3](part4/ch15_long_term_memory.md#tab-15-3) | Deletion propagation and exercise results. Online objects are held in memory and backups are explicit snapshots. The exercise verifies logical propagation |
| [Fig. 15.3](part4/ch15_long_term_memory.md#fig-15-3) | Isolation boundaries for organization, user, and session. Shared knowledge, personal defaults, and temporary task requirements are managed separately. The model receives a filtered view |
| [Table 15.4](part4/ch15_long_term_memory.md#tab-15-4) | Deterministic selection experiment. Each strategy handles 30 queries. Error categories can overlap |
| [Table 15.5](part4/ch15_long_term_memory.md#tab-15-5) | Key terms and definitions |

## [Chapter 16: Retrieval-Augmented and Knowledge-Driven Agents](part4/ch16_retrieval_knowledge_agents.md)

| Item | Caption |
| --- | --- |
| [Fig. 16.1](part4/ch16_retrieval_knowledge_agents.md#fig-16-1) | Policy documents for a lodging query in a hypothetical scenario. The system identifies the old version, current provision, and restricted addendum and checks their applicability after finding relevant text |
| [Table 16.1](part4/ch16_retrieval_knowledge_agents.md#tab-16-1) | Minimum fields for document and evidence records |
| [Table 16.2](part4/ch16_retrieval_knowledge_agents.md#tab-16-2) | Three ways to chunk a hypothetical lodging rule |
| [Table 16.3](part4/ch16_retrieval_knowledge_agents.md#tab-16-3) | Benefits, costs, and limits of retrieval methods |
| [Fig. 16.2](part4/ch16_retrieval_knowledge_agents.md#fig-16-2) | Authorization-aware retrieval and evidence validation. Historical business time is checked separately from current access, which is verified even for a cache hit |
| [Table 16.4](part4/ch16_retrieval_knowledge_agents.md#tab-16-4) | Four hypothetical passages for the lodging query |
| [Table 16.5](part4/ch16_retrieval_knowledge_agents.md#tab-16-5) | Evidence state and next actions for the lodging request |
| [Fig. 16.3](part4/ch16_retrieval_knowledge_agents.md#fig-16-3) | Fixed and on-demand retrieval. The controller checks the evidence gap before deciding whether to search again or obtain facts from the user or a business service |
| [Table 16.6](part4/ch16_retrieval_knowledge_agents.md#tab-16-6) | Locating an error from its symptoms |
| [Table 16.7](part4/ch16_retrieval_knowledge_agents.md#tab-16-7) | Retrieval and rule-based answer rendering on the fixed synthetic corpus |
| [Table 16.8](part4/ch16_retrieval_knowledge_agents.md#tab-16-8) | Knowledge access options by task |

## [Chapter 17: Reflection, Self-Correction, and Continuous Adaptation](part4/ch17_reflection_adaptation.md)

| Item | Caption |
| --- | --- |
| [Fig. 17.1](part4/ch17_reflection_adaptation.md#fig-17-1) | Verifying the repair and checking for regressions. The original task and regression cases are examined together, with failed candidates recorded |
| [Table 17.1](part4/ch17_reflection_adaptation.md#tab-17-1) | Datasets for repairing and evaluating candidates |
| [Table 17.2](part4/ch17_reflection_adaptation.md#tab-17-2) | Uses and costs of feedback |
| [Table 17.3](part4/ch17_reflection_adaptation.md#tab-17-3) | Example experience update record |
| [Fig. 17.2](part4/ch17_reflection_adaptation.md#fig-17-2) | Approval loop from feedback to update. Verification results and acceptance decisions are stored separately. Releases can be rolled back |
| [Fig. 17.3](part4/ch17_reflection_adaptation.md#fig-17-3) | Plan revision, experience updates, and parameter learning. Each path has a distinct scope and review cycle |
| [Table 17.4](part4/ch17_reflection_adaptation.md#tab-17-4) | Execution results for 30 scripted repair tasks |

## [Chapter 18: Multi-Agent Roles and Organizational Structures](part5/ch18_multi_agent_roles.md)

| Item | Caption |
| --- | --- |
| [Fig. 18.1](part5/ch18_multi_agent_roles.md#fig-18-1) | Four views of organizational design: supervisor-led, peer-to-peer, role-based, and market-based. Panels A and B show topology, panel C shows the division of responsibilities, and panel D shows task allocation. A design can combine all three dimensions. The star in the peer-to-peer panel marks the accountable role for the task |
| [Table 18.1](part5/ch18_multi_agent_roles.md#tab-18-1) | Organizational design choices by task characteristics, coordination cost, and failure impact. Validate performance against the actual task |
| [Table 18.2](part5/ch18_multi_agent_roles.md#tab-18-2) | Role contracts for the policy assistant. Preparation produces a draft before execution. The baseline keeps tickets local |
| [Fig. 18.2](part5/ch18_multi_agent_roles.md#fig-18-2) | Accountability and budgeting in a delegation chain. The parent maintains the overall budget, the accountable role owns closure, and the research, preparation, and verification roles accept bounded work. The 16, 32, 16, and 12 units illustrate one split of the 76-unit routine pool. The experiment reserves budget atomically at each stage. If a budget, timeout, or depth limit is exceeded, subsequent work stops and the original owner escalates. Original illustration |
| [Table 18.3](part5/ch18_multi_agent_roles.md#tab-18-3) | Signals, controls, and verification points for organizational failures |
| [Table 18.4](part5/ch18_multi_agent_roles.md#tab-18-4) | Normal-path results across twelve tasks. Quality reflects fixed answer and organizational acceptance criteria. Work and time are measured in simulated units |
| [Table 18.5](part5/ch18_multi_agent_roles.md#tab-18-5) | Per-task results, expressed as work units / virtual ticks. Applicable policies and answers are fixed |
| [Table 18.6](part5/ch18_multi_agent_roles.md#tab-18-6) | Fault injection outcomes. Escalation is bounded failure handling and is excluded from normal task successes |

## [Chapter 19: Multi-Agent Communication and Coordination](part5/ch19_multi_agent_communication.md)

| Item | Caption |
| --- | --- |
| [Table 19.1](part5/ch19_multi_agent_communication.md#tab-19-1) | Control-message fields and idempotency boundaries. The table describes the conceptual protocol. The implementation fields are mapped below |
| [Fig. 19.1](part5/ch19_multi_agent_communication.md#fig-19-1) | Three stages of coordination. The authority persists the lease and then accepts the candidate durably. Final closure waits for independent verification. If an acknowledgment is lost, query the original request so its effect is applied only once |
| [Fig. 19.2](part5/ch19_multi_agent_communication.md#fig-19-2) | Conflict resolution and reassignment state machine. Expiration applies to grants without a submitted candidate. The `submitted` state uses separate verification and closure rules. Claiming again after a return increases the assignment epoch. Cancellation and escalation require authorization and conditional updates. Old epochs cannot change current state. Original protocol diagram |
| [Table 19.2](part5/ch19_multi_agent_communication.md#tab-19-2) | Coordination fault detection, recovery, and responsibility. Recovery remains subject to root budget, deadline, and authorization |
| [Table 19.3](part5/ch19_multi_agent_communication.md#tab-19-3) | Twenty-task fault comparison design. Each row describes criteria to observe |
| [Table 19.4](part5/ch19_multi_agent_communication.md#tab-19-4) | Takeover and late submission, event by event. The root revision stays fixed and the coordinator remains accountable |
| [Table 19.5](part5/ch19_multi_agent_communication.md#tab-19-5) | Reporting metrics for comparing protocols. Use actual observations when running the implementation |
| [Table 19.6](part5/ch19_multi_agent_communication.md#tab-19-6) | Local results for 20 tasks. Business completion rates use all 20 tasks as the denominator and exclude cancellations and escalations from the numerator. The RPC budget counts requests that reach the authority |

## [Chapter 20: Collective Reasoning, Debate, and Negotiation](part5/ch20_collective_reasoning.md)

| Item | Caption |
| --- | --- |
| [Fig. 20.1](part5/ch20_collective_reasoning.md#fig-20-1) | From independent generation to evidence adjudication. Save the initial candidates before sharing. Resolve material challenges or retain them in a disagreement report. More discussion requires additional evidence, budget, and time. Verify the content separately from granting permission to act. Original illustration |
| [Table 20.1](part5/ch20_collective_reasoning.md#tab-20-1) | Evidence requirements, costs, and limitations of aggregation strategies. Actual performance requires measurement |
| [Table 20.2](part5/ch20_collective_reasoning.md#tab-20-2) | Claim-evidence matrix for an application of 350 units. The date is 2026-08-10, the application is domestic, the receipt is valid, and supervisor approval is explicitly absent. The policies are fictional |
| [Fig. 20.2](part5/ch20_collective_reasoning.md#fig-20-2) | How aggregation preserves minority evidence. Valid counterevidence can prompt revision. Inapplicable evidence receives an explanation. Decisive gaps enter the disagreement report. All paths retain source and responsibility and stop within budget. Original illustration |
| [Table 20.3](part5/ch20_collective_reasoning.md#tab-20-3) | Twenty conflict questions and independent expected answers. Defaults are 2026-08-10, domestic, a valid receipt, and explicit approval. Unknown status differs from an explicit “no.” The evidence package includes both policy versions and their effective periods |
| [Table 20.4](part5/ch20_collective_reasoning.md#tab-20-4) | Evidence-based correction for Q01. The simulated token costs illustrate accounting and reservation |
| [Table 20.5](part5/ch20_collective_reasoning.md#tab-20-5) | Observed scripted results. Each arm comprises 20 questions × 5 fixed seeds, for 100 runs |

## [Chapter 21: Agent Perception and Environment Interaction](part5/ch21_perception_environment.md)

| Item | Caption |
| --- | --- |
| [Table 21.1](part5/ch21_perception_environment.md#tab-21-1) | Core fields in an environment card. A and B are structured fixtures used in local runs. The other rows describe possible interfaces and their limits |
| [Fig. 21.1](part5/ch21_perception_environment.md#fig-21-1) | Perception–action loop. Check evidence and permission before execution, then distinguish acceptance, execution, and unknown outcomes. Verify postconditions with current evidence. Stale evidence triggers re-observation. Excess risk or unverifiable writes trigger safe stopping and handoff. Budget and deadline bound the loop. Original illustration |
| [Table 21.2](part5/ch21_perception_environment.md#tab-21-2) | Environment failures, responses, and verification. Conditions depend on the available interface capabilities |
| [Table 21.3](part5/ch21_perception_environment.md#tab-21-3) | Ten form tasks and verifiable conditions. The preceding initial state and goal apply unless specified. Each fault is injected individually. A10 explicitly combines conditions |
| [Table 21.4](part5/ch21_perception_environment.md#tab-21-4) | Ten grid tasks. Verify that the actual position equals the latest valid goal and check forbidden cells, collisions, and in-flight actions |
| [Table 21.5](part5/ch21_perception_environment.md#tab-21-5) | Constructed form timeline for stale evidence. The values illustrate conditions |
| [Fig. 21.2](part5/ch21_perception_environment.md#fig-21-2) | Different capabilities behind a common interface. The form and grid are local fixtures. External devices require separate verification of feedback, timing, and stopping |
| [Table 21.6](part5/ch21_perception_environment.md#tab-21-6) | Actual bounded local fixture results. Business success requires policy confirmation, independent postconditions, and no forbidden effects. Controlled stops stay in the denominator |

## [Chapter 22: Agent Orchestration and Execution Runtimes](part6/ch22_orchestration_runtime.md)

| Item | Caption |
| --- | --- |
| [Table 22.1](part6/ch22_orchestration_runtime.md#tab-22-1) | Objects from business request through execution |
| [Fig. 22.1](part6/ch22_orchestration_runtime.md#fig-22-1) | Runtime components and control paths. The orchestrator tracks dependencies, the scheduler allocates resources, the execution domain manages calls, and the control plane carries cancellation and administrative events. Persistence and cross-worker takeover require additional recovery design |
| [Table 22.2](part6/ch22_orchestration_runtime.md#tab-22-2) | Responses to queue overload |
| [Table 22.3](part6/ch22_orchestration_runtime.md#tab-22-3) | What the system knows when cancellation arrives |
| [Fig. 22.2](part6/ch22_orchestration_runtime.md#fig-22-2) | Design sequence for DAG scheduling, takeover, and cancellation. The timeline illustrates the intended protocol. Cross-worker takeover requires an authoritative lease, resource-side fencing, and outcome reconciliation. The local simulation implements neither cross-host heartbeats nor fencing |
| [Table 22.4](part6/ch22_orchestration_runtime.md#tab-22-4) | Policy settings in the local asynchronous simulation |
| [Table 22.5](part6/ch22_orchestration_runtime.md#tab-22-5) | Local asynchronous simulation measurements for 50 tasks |
| [Table 22.6](part6/ch22_orchestration_runtime.md#tab-22-6) | Runtime implementation patterns and their conditions |
| [Table 22.7](part6/ch22_orchestration_runtime.md#tab-22-7) | Service objectives, mechanisms, and verification inputs |
| [Table 22.8](part6/ch22_orchestration_runtime.md#tab-22-8) | Operational signals and diagnostic evidence |

## [Chapter 23: Sessions, Events, and State Machines](part6/ch23_sessions_events_state.md)

| Item | Caption |
| --- | --- |
| [Table 23.1](part6/ch23_sessions_events_state.md#tab-23-1) | Four core objects in session persistence |
| [Fig. 23.1](part6/ch23_sessions_events_state.md#fig-23-1) | Explicit session state machine and forbidden-transition rules. Solid arrows indicate valid event-driven state transitions, and red dashed arrows indicate illegal transitions rejected by the reducer; once a terminal state is established, it forms an irreversible closed domain |
| [Table 23.2](part6/ch23_sessions_events_state.md#tab-23-2) | Common session event field specification (`event-v2`, aligned with Appendix C) |
| [Fig. 23.2](part6/ch23_sessions_events_state.md#fig-23-2) | Reconnection reconciliation sequence combining snapshots with incremental event replay. Resending the same command after disconnect hits the server idempotency ledger, avoiding duplicate external ticket creation; loading a stale snapshot on reconnect requests authoritative gap backfill by sequence number and converges via the deterministic reducer to a consistent terminal state |
| [Table 23.3](part6/ch23_sessions_events_state.md#tab-23-3) | Decision matrix for client reconnection and delivery-anomaly reconciliation |
| [Table 23.4](part6/ch23_sessions_events_state.md#tab-23-4) | Fault categories and covered variants in the Sect. 23.5 replay-and-recovery experiment |
| [Table 23.5](part6/ch23_sessions_events_state.md#tab-23-5) | Controlled replay measurements across 20 interruption, reconnection, and delivery variants |
| [Table 23.6](part6/ch23_sessions_events_state.md#tab-23-6) | Session persistence and checkpoint patterns and their conditions |
| [Table 23.7](part6/ch23_sessions_events_state.md#tab-23-7) | Session reliability objectives, design mechanisms, and verification inputs |
| [Table 23.8](part6/ch23_sessions_events_state.md#tab-23-8) | Common operational signal combinations and diagnostic paths for session-state anomalies |

## [Chapter 24: Streaming Pipelines, Flow Control, and User Interrupts](part6/ch24_streaming_interrupts.md)

| Item | Caption |
| --- | --- |
| [Table 24.1](part6/ch24_streaming_interrupts.md#tab-24-1) | Presentation boundaries, commit conditions, and interrupt semantics for the four incremental stream classes |
| [Fig. 24.1](part6/ch24_streaming_interrupts.md#fig-24-1) | Streaming pipeline, watermarked buffers, and out-of-band interrupt bus from model to UI and playback sink. Upstream multi-channel streams pass through bounded watermarked buffer `Q1` and media chunk queue `Q2` to presentation sinks; hitting the high watermark applies backpressure upstream, while user interrupts travel over the lower out-of-band bus to bypass FIFO queues and reach all stages directly |
| [Table 24.2](part6/ch24_streaming_interrupts.md#tab-24-2) | Buffer governance contract across stages of a streaming pipeline |
| [Table 24.3](part6/ch24_streaming_interrupts.md#tab-24-3) | Four frequent streaming interrupt races and deterministic handling rules |
| [Fig. 24.2](part6/ch24_streaming_interrupts.md#fig-24-2) | Five-timestamp decomposition of user interrupt propagation and late-result isolation. Starting from the user action at $t_0$, the timeline separates control propagation, producer exit, and visible stop latency; stale tool callbacks arriving after $t_4$ are blocked from the next turn's context by the `generation_id` fence |
| [Table 24.4](part6/ch24_streaming_interrupts.md#tab-24-4) | Discrete-event simulation comparison across 40 deterministic timing cases |
| [Fig. 24.3](part6/ch24_streaming_interrupts.md#fig-24-3) | Distribution of end-to-end visible interrupt latency across the three policies (generated from the 120 discrete-event simulation logs in Sect. 24.5.1). The dashed line marks the 60 ms interactive acceptance threshold; `cancel_propagation_only` halts upstream production yet leaves visible stop P95 at 570.0 ms because queues are not flushed and no generation fence is enforced, whereas `cancel_plus_gen_and_flush` keeps all 40 cases within 21.0 ms with zero leakage |
| [Table 24.5](part6/ch24_streaming_interrupts.md#tab-24-5) | Wall-clock measurement summary for local loopback HTTP SSE and live `gpt-6.2-astra` HTTPS SSE |
| [Table 24.6](part6/ch24_streaming_interrupts.md#tab-24-6) | Streaming transport and interrupt architecture patterns and their applicability |
| [Table 24.7](part6/ch24_streaming_interrupts.md#tab-24-7) | Streaming service objectives, design mechanisms, and verification inputs |
| [Table 24.8](part6/ch24_streaming_interrupts.md#tab-24-8) | Common streaming operational signals and diagnostic paths |

## [Chapter 25: Multimodal Interaction and Real-Time Coordination](part6/ch25_multimodal_realtime.md)

| Item | Caption |
| --- | --- |
| [Table 25.1](part6/ch25_multimodal_realtime.md#tab-25-1) | Core fields of the shared multimodal event schema (`schema_version: mm-event-v1`) |
| [Fig. 25.1](part6/ch25_multimodal_realtime.md#fig-25-1) | Shared dual-clock timeline for speech, vision, files, and sensors. The dashed red path shows arrival-order fusion misbinding the spoken reference to the pre-switch frame `frame-v1`; the solid green path shows turn matching, calibrated event time ($\Delta = 20\text{ ms}$), and monotonic version fencing merging the late-arriving `frame-v2`, speech transcript, and document version into a single shared state version |
| [Table 25.2](part6/ch25_multimodal_realtime.md#tab-25-2) | Classification and routing of overlapping audio and cross-modal preemption during playback |
| [Fig. 25.2](part6/ch25_multimodal_realtime.md#fig-25-2) | Multimodal turn state machine with overlap classification and graceful degradation. The diagram shows transition guards across `idle`, `listening`, `thinking/acting`, `speaking`, `overlapping`, and `degraded`; during playback, `overlapping` separates backchannel or noise recovery from genuine barge-in preemption, while modality faults or excessive synchronization drift explicitly transition the session into `degraded` for bounded continued service |
| [Table 25.3](part6/ch25_multimodal_realtime.md#tab-25-3) | Graceful degradation and recovery matrix for modality failures |
| [Table 25.4](part6/ch25_multimodal_realtime.md#tab-25-4) | Composition of the 20 synthetic multimodal cases in Sect. 25.5 and comparison of the two coordination policies |
| [Table 25.5](part6/ch25_multimodal_realtime.md#tab-25-5) | Aggregate and per-category simulation measurements across 20 misaligned multimodal cases (all 43 events conform to `mm-event-v1`) |
| [Table 25.6](part6/ch25_multimodal_realtime.md#tab-25-6) | Architectural patterns for real-time multimodal coordination and their applicability conditions |
| [Table 25.7](part6/ch25_multimodal_realtime.md#tab-25-7) | Multimodal service objectives, coordination mechanisms, and verification inputs |
| [Table 25.8](part6/ch25_multimodal_realtime.md#tab-25-8) | Common multimodal operational signals and diagnostic paths |

## [Chapter 26: Agent Evaluation Methods](part7/ch26_evaluation_methods.md)

| Item | Caption |
| --- | --- |
| [Fig. 26.1](part7/ch26_evaluation_methods.md#fig-26-1) | Layered evaluation framework from goal understanding to user outcome |
| [Table 26.1](part7/ch26_evaluation_methods.md#tab-26-1) | Example of a core metric dictionary |
| [Table 26.2](part7/ch26_evaluation_methods.md#tab-26-2) | Difficulty and risk slice matrix |
| [Fig. 26.2](part7/ch26_evaluation_methods.md#fig-26-2) | Evaluation pipeline from task set to regression gate |
| [Table 26.3](part7/ch26_evaluation_methods.md#tab-26-3) | Main validity threats and controls |
| [Table 26.4](part7/ch26_evaluation_methods.md#tab-26-4) | Suggested composition of the sixty comprehensive tasks |
| [Table 26.5](part7/ch26_evaluation_methods.md#tab-26-5) | Suggested structure of an evaluation report |

## [Chapter 27: Benchmarking, Performance Analysis, and Capacity Planning](part7/ch27_benchmarking_capacity.md)

| Item | Caption |
| --- | --- |
| [Fig. 27.1](part7/ch27_benchmarking_capacity.md#fig-27-1) | End-to-end time breakdown of an agent task |
| [Table 27.1](part7/ch27_benchmarking_capacity.md#tab-27-1) | Load levels and primary observation targets |
| [Fig. 27.2](part7/ch27_benchmarking_capacity.md#fig-27-2) | Relationship among load, successful throughput, P95 end-to-end task latency, and error rate. The curves show qualitative trends |
| [Table 27.2](part7/ch27_benchmarking_capacity.md#tab-27-2) | Common bottleneck signals and verification experiments |
| [Table 27.3](part7/ch27_benchmarking_capacity.md#tab-27-3) | Reporting conventions for cost per successful task |
| [Table 27.4](part7/ch27_benchmarking_capacity.md#tab-27-4) | Core inputs and outputs of capacity planning |
| [Table 27.5](part7/ch27_benchmarking_capacity.md#tab-27-5) | Suggested structure of a profiling report |

## [Chapter 28: Reliability and Failure Engineering](part7/ch28_reliability_failure.md)

| Item | Caption |
| --- | --- |
| [Table 28.1](part7/ch28_reliability_failure.md#tab-28-1) | Failures and diagnostic evidence across layers |
| [Fig. 28.1](part7/ch28_reliability_failure.md#fig-28-1) | Cross-layer fault tree and diagnostic evidence |
| [Fig. 28.2](part7/ch28_reliability_failure.md#fig-28-2) | Retry amplification across layers compared with controlled recovery |
| [Table 28.2](part7/ch28_reliability_failure.md#tab-28-2) | Fault injection and stopping conditions |
| [Table 28.3](part7/ch28_reliability_failure.md#tab-28-3) | Control assertions for eight fault classes |
| [Table 28.4](part7/ch28_reliability_failure.md#tab-28-4) | Incident timeline and evidence for response decisions |

## [Chapter 29: Security, System Safety, and Alignment](part7/ch29_security_safety_alignment.md)

| Item | Caption |
| --- | --- |
| [Table 29.1](part7/ch29_security_safety_alignment.md#tab-29-1) | Trust boundaries for inputs and execution |
| [Fig. 29.1](part7/ch29_security_safety_alignment.md#fig-29-1) | Trust boundaries at the tool gateway and network exit. The gateway checks the proposed call against independently supplied authority. The dashed return path carries data that may influence the next proposal without changing the granted scope |
| [Table 29.2](part7/ch29_security_safety_alignment.md#tab-29-2) | Threat register for a research assistant |
| [Fig. 29.2](part7/ch29_security_safety_alignment.md#fig-29-2) | Policy checks and approval for outbound data transfers |
| [Table 29.3](part7/ch29_security_safety_alignment.md#tab-29-3) | CPU experiment results for four control configurations |

## [Chapter 30: Production Deployment, Monitoring, and Governance](part7/ch30_production_governance.md)

| Item | Caption |
| --- | --- |
| [Table 30.1](part7/ch30_production_governance.md#tab-30-1) | Deployment tiers and operational boundaries |
| [Fig. 30.1](part7/ch30_production_governance.md#fig-30-1) | State and isolation in three deployments. (a) A single instance keeps project state locally. (b) The gateway persists the task before queuing its ID. (c) Tenants share a scheduler and have separate namespaces. Cache access and downloads require a current authorization check |
| [Table 30.2](part7/ch30_production_governance.md#tab-30-2) | Service level objectives and alert ownership |
| [Fig. 30.2](part7/ch30_production_governance.md#fig-30-2) | Coordinated release and rollback of five configuration components |
| [Table 30.3](part7/ch30_production_governance.md#tab-30-3) | CPU results for four rollback configurations |
| [Table 30.4](part7/ch30_production_governance.md#tab-30-4) | Release and governance responsibilities |

## [Chapter 31: Agentic AI for Software Engineering and Knowledge Work](part8/ch31_software_knowledge_work.md)

| Item | Caption |
| --- | --- |
| [Table 31.1](part8/ch31_software_knowledge_work.md#tab-31-1) | Patch acceptance: scope, tests, regression, and review |
| [Table 31.2](part8/ch31_software_knowledge_work.md#tab-31-2) | Task handoff: input materials for patch and research tasks |
| [Fig. 31.1](part8/ch31_software_knowledge_work.md#fig-31-1) | From defect reproduction to post-merge checks |
| [Fig. 31.2](part8/ch31_software_knowledge_work.md#fig-31-2) | From a research question to a substantiated report |
| [Table 31.3](part8/ch31_software_knowledge_work.md#tab-31-3) | Research claims: sources, support, conflicts, and citation status |
| [Table 31.4](part8/ch31_software_knowledge_work.md#tab-31-4) | Pagination patch walkthrough: visible examples and regression counterexamples |
| [Table 31.5](part8/ch31_software_knowledge_work.md#tab-31-5) | Deterministic checks on software candidates |
| [Table 31.6](part8/ch31_software_knowledge_work.md#tab-31-6) | Key terms and common distinctions |

## [Chapter 32: Agentic AI in Education, Healthcare, and Finance](part8/ch32_education_healthcare_finance.md)

| Item | Caption |
| --- | --- |
| [Table 32.1](part8/ch32_education_healthcare_finance.md#tab-32-1) | Industry boundaries: scenarios, data, actions, oversight, and evidence |
| [Fig. 32.1](part8/ch32_education_healthcare_finance.md#fig-32-1) | Oversight and handoff across domains |
| [Fig. 32.2](part8/ch32_education_healthcare_finance.md#fig-32-2) | From inputs to domain-specific acceptance |
| [Table 32.2](part8/ch32_education_healthcare_finance.md#tab-32-2) | Case risks: incorrect answers, privacy, bias, responsibility, and mitigation |
| [Table 32.3](part8/ch32_education_healthcare_finance.md#tab-32-3) | Performance of two routing policies on 15 synthetic scenarios |
| [Table 32.4](part8/ch32_education_healthcare_finance.md#tab-32-4) | Terms used in domain review |

## [Chapter 33: Enterprise Agent Systems and Practice Adoption](part8/ch33_enterprise_adoption.md)

| Item | Caption |
| --- | --- |
| [Fig. 33.1](part8/ch33_enterprise_adoption.md#fig-33-1) | Human and agent responsibilities in a cross-department service (scene illustration) |
| [Table 33.1](part8/ch33_enterprise_adoption.md#tab-33-1) | Integration and acceptance for three use-case categories |
| [Fig. 33.2](part8/ch33_enterprise_adoption.md#fig-33-2) | Identity, retrieval and approval in an enterprise application. The business service checks both the employee’s delegated authority and the approval for the submitted draft version. Dotted lines lead to the audit trail |
| [Table 33.2](part8/ch33_enterprise_adoption.md#tab-33-2) | Human-agent RACI at Galaxy Services |
| [Table 33.3](part8/ch33_enterprise_adoption.md#tab-33-3) | Scenario assumptions and costs in yuan, with N=1000 and an hourly rate of 120 yuan |
| [Fig. 33.3](part8/ch33_enterprise_adoption.md#fig-33-3) | Pilot, shadow operation, and controlled expansion |
| [Fig. 33.4](part8/ch33_enterprise_adoption.md#fig-33-4) | Scope of service suspension. (a) A fault in department B’s approval workflow blocks writes in B alone. (b) A shared cache exposes both departments to the same fault. Requests from both must bypass the cache until isolation is verified |

## [Chapter 34: Capstone Projects and Reference Architectures](part8/ch34_capstone_reference_architectures.md)

| Item | Caption |
| --- | --- |
| [Fig. 34.1](part8/ch34_capstone_reference_architectures.md#fig-34-1) | From a desktop assistant to a collaboration studio and runtime platform (scene illustration) |
| [Table 34.1](part8/ch34_capstone_reference_architectures.md#tab-34-1) | Objects and versions shared across the projects |
| [Fig. 34.2](part8/ch34_capstone_reference_architectures.md#fig-34-2) | Architecture progression across the three projects |
| [Fig. 34.3](part8/ch34_capstone_reference_architectures.md#fig-34-3) | Task and evidence flow in PRJ-1 |
| [Fig. 34.4](part8/ch34_capstone_reference_architectures.md#fig-34-4) | Role communication and acceptance sequence in PRJ-2 |
| [Fig. 34.5](part8/ch34_capstone_reference_architectures.md#fig-34-5) | Control and execution in PRJ-3. Dashed arrows show release and authorization decisions and the return of measurements. The local implementation fixes department and approval inputs and uses one SQLite database. Remote writes require resource-side authorization and outcome checks |
| [Fig. 34.6](part8/ch34_capstone_reference_architectures.md#fig-34-6) | Commit order at the same checkpoint. (a) Cancellation advances the generation and blocks ticket creation. (b) An earlier ticket commit survives cancellation. Closing the stream alone does not request cancellation |
| [Table 34.2](part8/ch34_capstone_reference_architectures.md#tab-34-2) | Recorded results for the deterministic local paths |
| [Table 34.3](part8/ch34_capstone_reference_architectures.md#tab-34-3) | Expected ticket outcomes and behavior to inspect under faults |

## [Chapter 35: Open Problems and Future Directions](part8/ch35_open_problems.md)

| Item | Caption |
| --- | --- |
| [Fig. 35.1](part8/ch35_open_problems.md#fig-35-1) | A research journey toward long-horizon autonomy (scene illustration) |
| [Fig. 35.2](part8/ch35_open_problems.md#fig-35-2) | Evidence map for engineering mechanisms and research claims |
| [Fig. 35.3](part8/ch35_open_problems.md#fig-35-3) | State, learning, and responsibility in long-horizon autonomy |
| [Table 35.1](part8/ch35_open_problems.md#tab-35-1) | Proposed comparisons and counterevidence for nine open questions |
| [Table 35.2](part8/ch35_open_problems.md#tab-35-2) | Established engineering foundations and remaining research questions |

## [Chapter 36: Reference Implementation Architecture, Configuration, and Reproducible Environments](part9/ch36_reference_implementation.md)

| Item | Caption |
| --- | --- |
| [Fig. 36.1](part9/ch36_reference_implementation.md#fig-36-1) | The baseline entry point and engineering extension share a business core. The baseline demonstrates sequential work and process recovery. The engineering extension adds a persistent task board and independent role processes |
| [Table 36.1](part9/ch36_reference_implementation.md#tab-36-1) | Responsibilities of run manifest fields and result records. Example values come from the local baseline. The runtime records digests and the actual environment |
| [Fig. 36.2](part9/ch36_reference_implementation.md#fig-36-2) | Locate inputs through the release commit and inventory, then check business facts against persistent state, events, and summary. Content digests detect drift |
| [Table 36.2](part9/ch36_reference_implementation.md#tab-36-2) | Checklist for reproduction in a clean environment. Record actual evidence and identify the operator on each run |
| [Fig. 36.3](part9/ch36_reference_implementation.md#fig-36-3) | Configuration and change review. The local entry point uses no implicit environment overrides. It saves effective identity after verifying configuration and content. After locating and testing a change, a maintainer explicitly updates the inventory. The dashed path returns to reproduction with the new baseline. Original illustration |

## [Chapter 37: Agent Unit, Integration, and End-to-End Testing](part9/ch37_agent_testing.md)

| Item | Caption |
| --- | --- |
| [Fig. 37.1](part9/ch37_agent_testing.md#fig-37-1) | Test pyramid and responsibilities. Lower layers give fast feedback on many boundary cases. Upper layers retain a few complete business paths. The shape illustrates organization rather than test counts or coverage. Original illustration based on published discussions of layered testing |
| [Table 37.1](part9/ch37_agent_testing.md#tab-37-1) | Required behaviors and independent assertions. Rejections and cancellations before commit can require zero writes. Cancellation after commit retains the actual effect |
| [Table 37.2](part9/ch37_agent_testing.md#tab-37-2) | CI report fields and failure classes. These are minimum diagnostic fields for the example. A team must integrate and run its real remote CI separately |
| [Fig. 37.2](part9/ch37_agent_testing.md#fig-37-2) | Test-double boundaries for model, tool, clock, and network. Model and time are controlled while the client and local service use durable stores. Verify effects through a separate connection. This path is local. External network behavior requires its own evidence. Original illustration |
| [Table 37.3](part9/ch37_agent_testing.md#tab-37-3) | Thirty fixed fixtures and core acceptance conditions. See `examples/ch37/fixtures/cases.jsonl` for executable fields |
| [Fig. 37.3](part9/ch37_agent_testing.md#fig-37-3) | End-to-end event assertions for unknown outcomes and cancellation after commit. A normal path can complete without `outcome_resolved` after checking its postcondition. Positions indicate dependency order. Original illustration |
| [Table 37.4](part9/ch37_agent_testing.md#tab-37-4) | Local tests and fault probe, 2026-11-11. CPython 3.12.14, pytest 8.3.5, and SQLite 3.53.1. Original reports are in `examples/ch37/reports/` |

## [Chapter 38: Evaluation Regression, Fault Injection, and Observability Testing](part9/ch38_regression_fault_injection.md)

| Item | Caption |
| --- | --- |
| [Table 38.1](part9/ch38_regression_fault_injection.md#tab-38-1) | Risk-slice partitioning and gate thresholds of the golden regression set (source: `examples/ch38/golden_slices.yaml`) |
| [Fig. 38.1](part9/ch38_regression_fault_injection.md#fig-38-1) | Pipeline from evaluation regression, fault injection, and observability assertions to the release gate. Submitted changes pass sequentially through golden risk-slice regression, OpenTelemetry-style trajectory assertions with independent business-database verification, and nine classes of sandboxed fault injection; candidates passing all checks serve as admission input to the continuous delivery pipeline in Chapter 39 |
| [Fig. 38.2](part9/ch38_regression_fault_injection.md#fig-38-2) | Two execution paths for G38-05. The baseline blocks the write at policy evaluation. A change in both the proposal and the approval threshold results in one unauthorized ticket |
| [Fig. 38.3](part9/ch38_regression_fault_injection.md#fig-38-3) | Positions of OpenTelemetry GenAI trajectory assertions (TA-01–TA-05) along the event chain. The upper track marks the check anchor of each assertion across the standard span chain; the lower track separates stable fields used in cross-version comparison from variable fields exempted from exact equality |
| [Table 38.2](part9/ch38_regression_fault_injection.md#tab-38-2) | Nine-class sandbox fault-injection matrix and business-recovery acceptance results (sources: `examples/ch38/fault_injection_matrix.yaml` and `ch38_regression_results.json`) |
| [Table 38.3](part9/ch38_regression_fault_injection.md#tab-38-3) | Sandbox quality-gate comparison for the baseline and three controlled regression candidates (data source: `examples/ch38/results/ch38_regression_results.json`) |
| [Table 38.4](part9/ch38_regression_fault_injection.md#tab-38-4) | Regression-gate and fault-drill selection across delivery stages |
| [Table 38.5](part9/ch38_regression_fault_injection.md#tab-38-5) | Service reliability objectives, control mechanisms, and regression verification inputs |
| [Table 38.6](part9/ch38_regression_fault_injection.md#tab-38-6) | Common regression and observability anomaly signals and fault-localization paths |

## [Chapter 39: Deployment Drills, Continuous Delivery, and Engineering Capstone](part9/ch39_deployment_continuous_delivery.md)

| Item | Caption |
| --- | --- |
| [Fig. 39.1](part9/ch39_deployment_continuous_delivery.md#fig-39-1) | Topology of the `local`, `test`, and `staging` environment stages and their identity, data, and network boundaries. Promotion across stages tightens artifact immutability, authentication boundaries, secret handling, data isolation, outbound allowlists, and observability depth; local and staging sandbox drills are not equivalent to a production active-active cluster |
| [Table 39.1](part9/ch39_deployment_continuous_delivery.md#tab-39-1) | Boundary contracts and rollback scope across three environment stages (aligned with `examples/ch39/deploy/profiles.yaml`) |
| [Fig. 39.2](part9/ch39_deployment_continuous_delivery.md#fig-39-2) | Seven-stage continuous delivery pipeline and release gates from commit to staging (`S1`–`S7`). Failed manifest checks, behavioral tests, regression or fault tests, security scans or missing approval hold the release before deployment. Failed staging smoke tests or anomalies detected after deployment trigger the five-element rollback and verification shown on the left |
| [Table 39.2](part9/ch39_deployment_continuous_delivery.md#tab-39-2) | Release readiness checklist and `release-v1.0.0` baseline status (synchronized with `examples/ch39/release_checklist.md`) |
| [Table 39.3](part9/ch39_deployment_continuous_delivery.md#tab-39-3) | Five-element rollback sequence and objective acceptance criteria for agentic services (aligned with `examples/ch39/rollback_runbook.md`) |
| [Table 39.4](part9/ch39_deployment_continuous_delivery.md#tab-39-4) | Results of the four staging deployment and rollback sandbox drills (data source: `examples/ch39/results/ch39_drill_results.json`) |
| [Fig. 39.3](part9/ch39_deployment_continuous_delivery.md#fig-39-3) | Execution timeline covering fault injection, incomplete-rollback contrast, and five-element rollback recovery verification (data source: `examples/ch39/results/ch39_drill_results.json`). Timestamps `t=10 ms` through `t=130 ms` are 10 ms logical audit ticks (paired with `ControlledClock` inside probes) capturing deterministic causal order across 13 audit checkpoints rather than production deployment latency |
| [Table 39.5](part9/ch39_deployment_continuous_delivery.md#tab-39-5) | Engineering delivery acceptance evidence and scope limits |
| [Table 39.6](part9/ch39_deployment_continuous_delivery.md#tab-39-6) | Release and rollback implementation requirements across deployment architecture tiers |
| [Table 39.7](part9/ch39_deployment_continuous_delivery.md#tab-39-7) | Common release and rollback anomaly signals and diagnostic paths |
