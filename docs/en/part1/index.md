# Part I: Agentic AI Systems Foundations

A customer asks for a refund. A model can explain the policy, a workflow can route the request, and a payment service can credit an account. Which component decides that the evidence is sufficient to proceed? The answer determines where the system needs state, who may authorize a change, and where an operator can interrupt the process.

Chapter 1 examines autonomy at the level of individual decisions. Chapter 2 follows a model response into a feedback loop, where an observation can change the next action. Chapter 3 compares architectures by tracing the same task through their components. Chapter 4 follows these choices into operation. A change in policy, for instance, can invalidate an earlier evaluation even when the model and its prompt remain unchanged.

A useful design record names the decision, its owner, the evidence available at that point and the condition that ends the task. Part II examines how much of that record a model can see and what the host can infer from its response.

## Chapters

- [Chapter 1: Introduction to Agentic AI](ch01_agentic_ai_overview.md)
- [Chapter 2: From Large Language Models to AI Agents](ch02_from_llms_to_agents.md)
- [Chapter 3: Foundations of Agent Architectures](ch03_agent_architecture.md)
- [Chapter 4: Agentic AI System Lifecycle and Design Principles](ch04_system_lifecycle_design.md)
