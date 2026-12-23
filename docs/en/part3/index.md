# Part III: Core Agent Capabilities

A ticket service commits a request just before the connection fails. The caller observes a timeout. Repeating the request under a new key may create two tickets, while abandoning it may leave a valid ticket unattended. Both errors follow from treating the caller’s observation as a complete account of the external state.

Chapters 9 and 10 examine what a plan can establish before execution and what survives a revision. A completed payment remains part of the history even when the remaining plan changes. Chapter 11 follows a proposed tool call through discovery, argument checks and authorization. Chapter 12 examines the interval between committing a change and receiving its acknowledgment. Chapter 13 returns to the user’s goal and asks which independent observations can establish completion.

The ticket example connects all five chapters. A stable business key allows a subsequent lookup to identify the original request. A successful lookup can establish creation while leaving approval unresolved. A recovery policy must preserve that distinction when deciding whether to wait, revise the plan or transfer responsibility.

## Chapters

- [Chapter 9: Task Decomposition and Planning](ch09_task_decomposition_planning.md)
- [Chapter 10: Iterative Reasoning and Plan Revision](ch10_iterative_reasoning_revision.md)
- [Chapter 11: Tool Discovery, Selection, and Calling](ch11_tool_discovery_calling.md)
- [Chapter 12: Action Execution and External Operations](ch12_action_execution.md)
- [Chapter 13: Action Traces, Verification, and Recovery](ch13_action_traces_recovery.md)
