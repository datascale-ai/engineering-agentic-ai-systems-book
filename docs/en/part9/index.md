# Part IX: Engineering Practice, Runnable Code, and Testing

[Chapter 34](../part8/ch34_capstone_reference_architectures.md) compares three architectures across 50 policies and 60 expense requests. This part retains the project labels PRJ-1, PRJ-2, and PRJ-3 while introducing a separate shared implementation in `examples/ch36/src/book_reference/`. Chapter 36 starts from one request and two policies so that proposal, approval, write, and recovery ordering can be audited step by step. Subsequent chapters construct targeted test data for their respective verification goals.

The difference between Parts VIII and IX is sharpest during failure recovery. In Chapter 34, the process stops before submission, so recovery can re-verify the request cleanly. In Chapter 36, the ticket has already been written while the client never received confirmation. Recovery must first determine the outcome of the original operation; issuing a fresh write immediately risks creating a duplicate ticket.

## From reproducible environments to release acceptance

1. **Environment locking and baseline reproduction (Chapter 36):** Run manifests, dependency locks, and content digests eliminate configuration drift so that rerunning in a clean checkout produces the same verifiable baseline.
2. **Layered behavioral testing (Chapter 37):** Unit tests, integration tests, and local end-to-end assertions protect business postconditions covering idempotency, authorization, recovery, and cancellation.
3. **Slice regression and fault injection (Chapter 38):** Golden risk slices, OpenTelemetry GenAI-style trajectory assertions, and nine classes of sandboxed fault injection feed directly into automated quality gates.
4. **Staging drills and five-element rollback (Chapter 39):** Build, testing, regression, security checks, approvals, positive and negative staging smoke checks, and a rollback procedure covering ingress, code, configuration, permission caches, and data reconciliation are organized into a continuous delivery pipeline.

## Chapter and engineering artifact map

| Chapter | Engineering objective and primary runnable artifacts | Example entry |
| --- | --- | --- |
| [Chapter 36: Reference Implementation Architecture, Configuration, and Reproducible Environments](ch36_reference_implementation.md) | Shared reference core `book_reference/`, run manifests, dependency locks, content digests, and minimal slices for the three projects | `examples/ch36/` |
| [Chapter 37: Agent Unit, Integration, and End-to-End Testing](ch37_agent_testing.md) | 30 fixed behavioral fixtures, layered test suite, intentionally failing defect baselines, and structured test reports | `examples/ch37/` |
| [Chapter 38: Evaluation Regression, Fault Injection, and Observability Testing](ch38_regression_fault_injection.md) | 12 golden risk slices, three controlled defect-blocking comparisons, five trajectory assertions, and nine classes of sandboxed fault injection | `examples/ch38/` |
| [Chapter 39: Deployment Drills, Continuous Delivery, and Engineering Capstone](ch39_deployment_continuous_delivery.md) | Three environment stage profiles, seven-stage delivery gate, four staging rollback drills, and release acceptance criteria | `examples/ch39/` |

## Offline baseline and applicability boundaries

All core execution paths in this part use keyless, offline deterministic mock endpoints and original fixtures, without requiring paid external accounts or proprietary cloud platforms. Connecting real external models or distributed infrastructure constitutes an extended verification path that must separately record model versions, pricing dates, budgets, run-to-run variance, and isolation boundaries. Passing deterministic control-logic gates must not be interpreted as validating real-model accuracy or production cluster capacity.

From the repository root, prepare Python 3.12 and locked dependencies with `uv` (initial installation may require network access). The commands below write to a fresh baseline output directory and overwrite the reports of Chapters 38 and 39; preserve archived copies before rerunning.

```shell
uv sync --locked --extra test --python 3.12
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run.py reproduce --output outputs/ch36-first
uv run --locked --extra test python examples/ch39/verify_ch36_assets.py
uv run --locked --extra test pytest examples/ch37/tests
uv run --locked --extra test python examples/ch38/regression_runner/runner.py
uv run --locked --extra test python examples/ch39/drill_runner.py
uv run --locked --extra test pytest tests/ch38_39
```

## Cross-chapter and appendix backlinks

Asynchronous runtimes, persistent sessions, and streaming interruption are covered in [Part VI](../part6/index.md); evaluation methods, failure taxonomies, security threats, and production governance principles appear in [Part VII](../part7/index.md). Cross-chapter interface mappings, deployment architecture tier templates, and security governance checklists are maintained centrally in [Appendix C](../appendix_c_schemas.md), [Appendix D](../appendix_d_deployment.md), and [Appendix F](../appendix_f_security.md).
