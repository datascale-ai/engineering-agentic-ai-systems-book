# Introduction

Consider a request to reimburse a hotel stay. An assistant may find a policy, quote the nightly limit and prepare a claim. Each step changes the question that the system must answer. Was the policy in force on the date of travel? Does it cover this employee? May the assistant submit a claim on the employee’s behalf? Can it verify that the finance service recorded exactly one submission? A strong retrieval score bears on only part of the first question.

## Scope and background

This handbook approaches these questions from the perspective of system design. It is intended for researchers, graduate students, software and AI engineers, architects and technical leads. The discussion assumes familiarity with programming, data structures, APIs and the basic concepts of machine learning. Capacity analysis draws on elementary probability and statistics. The chapters on coordination and recovery use concepts from concurrency, persistence and distributed systems.

A recurring distinction is between a proposed action, an authorized operation and a verified outcome. A model can propose a call. The host checks the arguments, the principal and the scope of the request. The service may then accept the operation for processing. In the reimbursement example, a receipt for submission establishes neither approval nor payment.

## Reading by engineering problem

| Problem | Starting point | Evidence to examine |
| --- | --- | --- |
| Designing a first system | Parts I–III, then Chapters 14, 16, 22 and 26 | The smallest feedback loop that can verify the goal and stop safely |
| Revising a knowledge assistant | Chapters 14–17, 6, 13 and 29 | Source versions, access decisions and the support for each claim |
| Building an execution platform | Chapters 3, 12–13, 22–25 and 27–30 | Durable state, cancellation boundaries, queue behavior and recovery records |
| Comparing architectures | Chapters 18–21 and 31–35 | Information available to each role, coordination costs and responsibility for the outcome |
| Assessing a release | Chapters 26–30 and 36–39 | A fixed evaluation set, comparable versions, failure traces and rollback evidence |

The [contents](index.md) link to the nine parts. The chapter sequence follows design dependencies. In operation these dependencies run in both directions. A service that lacks a reliable lookup by business key, for instance, changes which retries a planner can safely authorize.

## Comparing the projects

Chapter 34 compares architectures on a common set of expense requests. Chapter 36 introduces a separate implementation for examining behavior during execution and recovery. Both use the labels PRJ-1 through PRJ-3 to denote design goals. Their implementations and task sets differ. A comparison of results requires a common task definition, environment and outcome measure.

## Interpreting results

A rate is meaningful only with its population and observation window. In a retrieval experiment the denominator may be the queries with known answers. A service measure may include every admitted task, including those that ended in abstention or escalation. [Appendix B](appendix_b_metrics.md) describes measurement conventions. [Appendix C](appendix_c_schemas.md) gives examples of the events needed to reconstruct a task.

## Reproducing an observation

A reproducible record identifies the source revision, the input, the configuration and the result. Where an external service has changed, the original trace may still explain a decision even if a new run cannot reproduce it. [Appendix E](appendix_e_config.md) describes the configuration record. The [version notes](afterword.md) explain how to report a discrepancy.
