# Part VII: Evaluation, Trustworthiness, and Production Governance

A service can report a shorter response time after a release simply because it now rejects difficult requests earlier. If latency is measured only for completed tasks, the slowest cases disappear from the sample. A release decision therefore depends on which requests enter each denominator and what happened to the rest.

Chapter 26 defines the task, evidence and acceptance criteria behind an evaluation. Chapter 27 connects those definitions to workload mix, queues and capacity. Chapter 28 follows failures across dependencies and examines the cost of recovery. Chapter 29 considers actions that must remain prohibited even when they would improve a completion metric. Chapter 30 brings the measurements together in deployment, monitoring and governance.

For the release above, the first comparison is between matched cohorts of submitted requests. The next step is to separate rejection, abandonment, successful completion and unresolved effects, then inspect latency within each group. These distinctions make a change in service policy visible alongside a change in performance.

## Chapters

- [Chapter 26: Agent Evaluation Methods](ch26_evaluation_methods.md)
- [Chapter 27: Benchmarking, Performance Analysis, and Capacity Planning](ch27_benchmarking_capacity.md)
- [Chapter 28: Reliability and Failure Engineering](ch28_reliability_failure.md)
- [Chapter 29: Security, System Safety, and Alignment](ch29_security_safety_alignment.md)
- [Chapter 30: Production Deployment, Monitoring, and Governance](ch30_production_governance.md)
