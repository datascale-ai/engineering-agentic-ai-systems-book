# Appendix E: Model, Tool, Prompt, and Knowledge Configuration Records

Several assets jointly determine how a system behaves during a run. Even with the same code commit, a model alias may point to a new version. With unchanged knowledge files, chunking, embeddings, or access rules may have changed. Identical prompt text can still produce different requests if message roles or context assembly differ. Configuration records must therefore capture the values resolved at runtime and the relationships among them. A parameter template alone cannot reconstruct a run.

This appendix specifies the minimum contents of a configuration record and gives a worked example. Use it alongside the discussion of model interaction in [Chapters 5–7](part2/index.md), the knowledge lifecycle in [Chapter 16](part4/ch16_retrieval_knowledge_agents.md), release governance in [Chapter 30](part7/ch30_production_governance.md), and the reproducible environment in [Chapter 36](part9/ch36_reference_implementation.md). See [Appendix C](appendix_c_schemas.md) for differences between interface objects and [Appendix D](appendix_d_deployment.md) for pre-launch acceptance checks.

## E.1 What to Record and How to Link Records

| Object | Fields to retain | Rationale |
| --- | --- | --- |
| Run identity | Run ID, start and end times, task set version, environment, source commit, entry point | Distinguishes a single run from a configuration that can be reused. |
| Model | Provider, requested name, returned version or revision, parameters, adapter version, capability constraints | An alias may resolve to different weights. If the provider returns no revision ID, record that the exact model revision cannot be pinned. |
| Tools | Stable ID, catalog version, input and output schemas, endpoint tier, timeout, source of permissions | Tools with identical names and parameter structures can have different side effects. |
| Prompt | Template version, content digest, message roles, assembly order, sources of runtime variables | Both text and assembly determine the actual request. |
| Context | Selection policy, budget, compressor version, evidence references, excluded sources | Reconstructs the information available to the model at the time. |
| Knowledge | Data snapshot, validity period, chunker, embedding revision, index, filtering and reranking configuration | Retrieval depends on more than the original documents. |
| Policies and schemas | Business policies, authorization rules, schema versions, compatibility decisions | A configuration may parse successfully even when business rules prohibit the operation. |
| Environment and dependencies | Operating system, Python version, lockfile digest, hardware, clock type | Distinguishes simulated logical time from elapsed service time. |
| Results and acceptance | Raw result location, measurement definitions, acceptance decision, anomalies, unverified scope | Links conclusions to the configuration that produced the results. |

A digest helps detect changes in content. It neither authenticates the source nor grants access. Keep secret values out of the record. Store only controlled references to secrets and their versions. For inputs containing personal information, use redacted or synthetic substitutes in public records and explain how the substitution affects the experiment.

## E.2 Worked Example of an Offline Reference Configuration

This example uses the Chapter 36 reference files to document a **deterministic local run with no remote model calls**. The record alone cannot establish production readiness. Fill in the run ID, commit hash, and output digest after each execution. Leave the pass status blank until the run has taken place, even if an earlier report recorded a successful run.

| Entry | Known configuration value | Source or interpretation |
| --- | --- | --- |
| Configuration record ID | `CFG-REF-DEMO-01` | Identifies this example only. An actual execution receives its own run ID. |
| Reference baseline | `ch36-local-0.1` | The `baseline_id` field in `run_manifest.toml` |
| Environment profile | `reference-demo-1`, Python 3.12, standard library and SQLite | Environment declaration. The checked-out `uv.lock` pins the dependencies. |
| Model source | Fixed response fixture `fixtures/model_response.json` | `decision=eligible`. No vendor model name, sampling parameters, or token charges apply. |
| Task input | `T-DEMO-01`, `tenant=course`, `revision=1`, `assignment_epoch=1` | The fixture does not authenticate a real user. |
| Business input | `amount=250`, domestic request, valid receipt | The demo service uses its own integer units. Convert them before combining these amounts with values expressed in minor currency units elsewhere. |
| Policy | `P20-A@2.0`, limit of 500, additional supervisor approval above 300 | The baseline does not obtain approval from a human supervisor. |
| Prompt | Checked-out contents of `fixtures/prompt.txt` | A fixed response cannot establish that a model followed the prompt. When connecting a live model, record the actual message bundle separately. |
| Knowledge source | Two policy clauses in `fixtures/policy.json` | The baseline path has no vector index. Mark retrieval parameters as inapplicable. |
| Evidence references | `P20-A@2.0#1`, `P20-A@2.0#2` | Check that each reference exists and supports the current decision. |
| Tools and storage | Local policy lookup and ticket services, separate SQLite business records | Side effects are confined to the demonstration directory. No live business services are accessed. |
| Resource limits | `max_attempts=2`, `deadline_ms=5000` | From the manifest. Interpret the deadline using the specified clock. |
| Clock and approval window | `clock_start_ms=1000`, `approval_expires_at_ms=4000` | The difference is measured in controlled logical time and does not measure how long a human reviewer takes to approve a request. |
| Run results | No result recorded for a new run | After execution, link the run ID, command, raw events, and business acceptance decision. |
| Scope | Single machine, fixed input, deterministic model substitute | The run cannot establish live model quality, real identity isolation, or cross-machine recovery. |

Check these values against the [reference environment manifest](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/main/examples/ch36/run_manifest.toml), [task input](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/main/examples/ch36/fixtures/task.json), and [policy input](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/main/examples/ch36/fixtures/policy.json). These public links track the main branch. For reproduction, record the commit actually checked out and pin the links to that commit.

## E.3 Incremental Records for Retrieval, Prompts, and Routing

When adding a component to the baseline, append its configuration and preserve the original record. The reference retrieval implementation in Chapter 16 uses `BAAI/bge-small-zh-v1.5`. Its record includes the observed model revision, `fastembed==0.7.3`, document and query encoding, filters, dot-product similarity, and rank fusion. The generative model field is `null`. These retrieval metrics therefore cannot establish the question-answering performance of a generative model.

For the prompt bundle in Chapter 5, save the message roles and assembly rules together. For the router in Chapter 7, also record how it selects a model, when it escalates, and which capabilities a fallback model must support. A list of models alone cannot identify the routing policy version. If failover changes the context window or available tool calls, log the difference for that run and recheck the output contract.

Use stable IDs to link each result to a run and each run to its resolved configuration snapshot. The snapshot identifies the exact versions of the models, tools, prompts, knowledge sources, and policies used. Create a new snapshot whenever a shared component changes so that earlier results remain traceable to their original configurations.

## E.4 Change and Rollback Records

| Change | Required rechecks | Evidence to retain for rollback |
| --- | --- | --- |
| Model or routing | Capability contract, output schema, quality, cost, latency, failover | Original endpoints and rules, comparison tasks, anomalous responses |
| Prompt or context assembly | Sources with different levels of authority, branches for missing fields, injection and regression tasks | Digest of the actual message bundle, assembly differences, previous results |
| Tool or schema | Parameter compatibility, object-level authorization, idempotency keys, handling of unknown outcomes | Version used for the call, external operation ID, reconciliation with business records |
| Knowledge or index | Scope of applicability, permissions, recall, evidentiary support, cache invalidation | Original knowledge snapshot, index configuration, query slices |
| Policy or permissions | Permitted actions, approval scope, in-flight tasks, caches | Change decision, revocation records, affected tasks |

Rolling back a configuration cannot undo business effects that have already occurred. Pause new actions, reconcile in-flight outcomes, and then restore compatible code and configuration. Record data repairs, compensation, and notifications separately. For the full procedure, see Chapters 30 and 39 as well as Appendix D.
