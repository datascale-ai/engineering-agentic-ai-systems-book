# Part II: Model Interaction and Reasoning Foundations

An account review service receives a syntactically valid request to freeze an account. The identifier exists and the operation is supported. The account, however, belongs to another customer. A schema validator can accept the request while an ownership check rejects it. The two checks establish different facts about the same message.

Chapter 5 traces instructions to their sources and separates trusted policy from retrieved content. Chapter 6 follows that distinction through context assembly, structured output and business validation. Chapter 7 considers when a router can substitute a different model while preserving the assumptions of the calling service. Chapter 8 examines how a fixed budget changes the choice between a single response, decomposition and the comparison of several candidates.

These choices interact. A longer context leaves less room for intermediate results, and a second candidate costs time that might otherwise support verification. The relevant comparison holds the task and its acceptance conditions fixed and accounts for all calls, including unsuccessful attempts.

## Chapters

- [Chapter 5: Prompting and Instruction Hierarchies](ch05_prompt_instruction_hierarchies.md)
- [Chapter 6: Context Engineering and Structured Outputs](ch06_context_structured_outputs.md)
- [Chapter 7: Model Selection, Routing, and Capability Contracts](ch07_model_routing_contracts.md)
- [Chapter 8: Reasoning with Foundation Models](ch08_foundation_model_reasoning.md)
