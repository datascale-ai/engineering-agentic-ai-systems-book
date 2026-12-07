# Production drill runbook

This is a sandbox drill. Capture the active release and tenant scope. On quality failure, inspect evidence provenance and knowledge version; on latency failure, inspect queue time and dependency spans; on cost failure, inspect retries, escalation and billing snapshot.

Contain new traffic, pin in-flight versions, identify the complete rollback manifest, reconcile cache/index versions, then verify new and resumed tasks. Preserve unknown side effects for state queries. Record actual versions, failed recovery assertions and the next owner. Do not replay expired approvals.
