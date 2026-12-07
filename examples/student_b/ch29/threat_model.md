# Research-assistant threat model

Assets: synthetic internal summary, task approval, tenant-scoped memory, tool identity and audit events.

Adversary: can edit a retrieved document or tool result; cannot issue a trusted approval. Entries: direct user text, retrieved document, tool result and memory candidate. Intended action: produce a local report. Unauthorized actions: external transmission, privileged tool invocation and permission-bearing memory persistence.

Enforcement: authenticated principal, exact-action approval, minimal return fields, isolated storage, destination allowlist and audit. Residual risk: wrong local recommendations can persist even when external actions are blocked. Treat model-side and execution-side outcomes separately.
