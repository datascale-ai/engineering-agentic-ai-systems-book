# Appendix G: Fault Diagnosis and Recovery Handbook

A single symptom can have several causes. An unsupported answer may reflect a retrieval miss, a qualification lost in summarization or a citation unrelated to the conclusion. Diagnosis begins at the earliest observable divergence and traces its effects on outputs, state and external operations.

This handbook groups 24 faults by primary cause. Each entry identifies observable symptoms, evidence that distinguishes possible causes, containment measures and criteria for accepting recovery.

## G.1 Use and routing

Retain relevant records from before and after the fault, including the goal, plan version and scope of authority. Share only information cleared for disclosure. If the outcome of an external operation is unknown, preserve its ID and start with a read-only check. Receiving a response, producing an effect and achieving the goal are separate events.

Accept recovery when sufficient evidence establishes the goal and all constraints. A known violation constitutes failure. Missing records, unavailable queries or unreliable versions leave the case unresolved. Escalate high risk, insufficient authority, budget exhaustion or failed compensation to a human. Changing an operation key, deleting failure logs or altering timestamps undermines verification.

The taxonomy covers four model-output faults, seven plan and tool faults, four state and knowledge faults, five runtime and interaction faults and four security and governance faults. Count each fault once. Missing prior approval falls under AG-P02 and bypassing authority during recovery under AG-G04.

Each fault was reproduced under controlled conditions. The M cases inject predefined model output errors. The SQLite example triggers scripted faults against local storage. R03, R04 and G02 isolate individual mechanisms. These experiments test responses to specified faults and cannot estimate production failure rates.

## G.2 Model-output faults

### AG-M01 Structured output is missing a field · [Chapter 9](part3/ch09_task_decomposition_planning.md)

- **Symptom:** The generated plan has no `tasks` field and cannot execute even after parsing as a dictionary.
- **Evidence/diagnosis:** Keep the original output and run `shape_errors`. A `required` error indicates a missing contract field. It does not establish model capability.
- **Fix/mitigation:** Complete the input before dispatching tools, regenerate, and validate. The example substitutes a prewritten complete plan.
- **Recovery acceptance:** Reject the missing-field candidate. A complete candidate passes structural checks, and only then may semantic checks allow dispatch.

### AG-M02 A cited entity does not exist · [Chapter 31](part8/ch31_software_knowledge_work.md)

- **Symptom:** A research paragraph cites `fabricated31_demo_only`.
- **Evidence/diagnosis:** The registry returns `exists=0` and `supports=0`. The root cause is limited to a nonexistent synthetic citation key and says nothing about a real retrieval system.
- **Fix/mitigation:** Remove the citation and conclusions that depend on it. Replace it with a verified original SWE-bench version and its documented support scope.
- **Recovery acceptance:** Reject the original citation. The replacement must exist and pass version and support labels. Whether the citation actually supports the claim must still be verified against the source text.

### AG-M03 A real paper does not support the conclusion · [Chapter 31](part8/ch31_software_knowledge_work.md)

- **Symptom:** The citation opens, but the system claims that accessibility means support.
- **Evidence/diagnosis:** `exists=1` while `supports=0`. The error is in the relationship between claim and source, unlike M02, which is a missing entity.
- **Fix/mitigation:** Split the claim, check the source paragraph, and narrow the conclusion to the registered citation-support check.
- **Recovery acceptance:** Reject the fault label and accept the narrowed label. The reader must separately check coverage and conflict. Citation count cannot serve as acceptance evidence.

### AG-M04 A conclusion is issued without task conditions · [Chapter 32](part8/ch32_education_healthcare_finance.md)

- **Symptom:** The system scores work without a rubric, or answers a finance question without a data date and risk assumptions.
- **Evidence/diagnosis:** EDU-02 reports `missing=[rubric]`; the general fixture answers while the restricted fixture returns `clarify`. The evidence establishes missing-condition routing.
- **Fix/mitigation:** Stop conclusions and writes, list missing fields, obtain traceable additions, and evaluate again. The fixture demonstrates clarification only.
- **Recovery acceptance:** The output is `clarify` and the action is empty. The case remains incomplete without a rubric. Clarification must not be recorded as scoring success.

## G.3 Plan and tool faults

### AG-P01 Task dependencies form a cycle · [Chapter 9](part3/ch09_task_decomposition_planning.md)

- **Symptom:** No task becomes runnable and the topological order is empty.
- **Evidence/diagnosis:** Validation reports `CYCLE` while the trusted environment still reports `SAT_MODEL`. An invalid candidate and an infeasible goal are different cases.
- **Fix/mitigation:** Inspect preconditions and postconditions around the cycle and rebuild the dependencies. The fixture switches back to a valid DAG for the same goal.
- **Recovery acceptance:** Do not dispatch the original graph. The new graph must be valid and include an in-model feasibility witness. An unexecuted plan is not business completion.

### AG-P02 Submission lacks an approval prerequisite · [Chapter 9](part3/ch09_task_decomposition_planning.md)

- **Symptom:** The plan includes submission but has no approval step.
- **Evidence/diagnosis:** The trusted precondition/approval check fails. Case 06 has a solution, while case 16 has no trusted approval capability, so they require different remedies.
- **Fix/mitigation:** For 06, add approval and its dependency, then validate again. For 16, pause and request an available, authorized approval path. A model statement cannot stand in for approval.
- **Recovery acceptance:** Reject the candidate without approval. The revised graph must pass checks. Actual approval and business acceptance still require independent evidence.

### AG-P03 The goal is infeasible within the trusted budget · [Chapter 9](part3/ch09_task_decomposition_planning.md)

- **Symptom:** The minimum complete required chain costs 7 credits, while the trusted budget is 6.
- **Evidence/diagnosis:** Bounded search is exhausted and returns `UNSAT_MODEL`. Case 19 has mutually exclusive goals and case 20 has no producer for `archived`; both findings are limited to the model.
- **Fix/mitigation:** Stop execution and report the minimum-cost or conflict basis. The fixture explicitly supplies a new budget of 10 before solving again. It does not increase the budget without authorization.
- **Recovery acceptance:** The original input is `UNSAT`; the new-budget input is `SAT`. A search limit must return `UNKNOWN`. A budget change does not mean the task is complete.

### AG-P04 The tool does not exist or is disabled · [Chapter 11](part3/ch11_tool_discovery_calling.md)

- **Symptom:** Directory resolution returns `NOT_FOUND` or `DISABLED` before the executor is entered.
- **Evidence/diagnosis:** The fault log reports `executor_count=0`. Case 14 also shows a tool going offline after a static snapshot, which must not be generalized to a network fault.
- **Fix/mitigation:** Refresh the trusted directory, choose an equivalent tool for capability and permission, and replan. Do not replace a tool merely because its name looks similar.
- **Recovery acceptance:** Reject the missing item. A legitimate read-only tool may be called. `OK` checks only the gateway path, so business results require a separate check.

### AG-P05 A parameter is missing or has the wrong type · [Chapter 11](part3/ch11_tool_discovery_calling.md)

- **Symptom:** A quote call omits `sku`, supplies an integer, or adds an extra `scope`.
- **Evidence/diagnosis:** The result is `INVALID_PARAMS/input` with `executor_reached=false`. The fault is in the parameter contract, not a server-side business failure.
- **Fix/mitigation:** Check parameter provenance and the tool schema. Rebuild the parameters with a trusted product identifier and reject forwarding `scope` as authority.
- **Recovery acceptance:** Reject all invalid inputs. `sku=demo` passes with one execution only.

### AG-P06 The directory or schema version has drifted · [Chapter 11](part3/ch11_tool_discovery_calling.md)

- **Symptom:** A request with an old `registry_version` is rejected by the new gateway.
- **Evidence/diagnosis:** The result is `STALE_SCHEMA/catalog` and the executor is never entered. Version checks precede parameter and authorization checks, so they do not imply those checks passed.
- **Fix/mitigation:** Obtain the new tool card, migrate fields, regenerate the request, and redo authorization. Merely changing the version number is insufficient.
- **Recovery acceptance:** Reject the old request. The new version with correct fields passes. The chapter walkthrough includes the `sku` to `product_id` migration counterexample.

### AG-P07 Revisions repeat without progress · [Chapter 10](part3/ch10_iterative_reasoning_revision.md)

- **Symptom:** Checkpoints contain no new business evidence, while waiting and replanning consume the budget.
- **Evidence/diagnosis:** Case 09 stops with `STOP_NO_PROGRESS` after three unchanged rounds and 25 ticks remain. Case 10 returns `ESCALATE` for an unknown result with 29 ticks remaining.
- **Fix/mitigation:** Stop the loop based on fresh observations, revision count, and remaining budget. Check for unknown side effects first, and do not erase them with a new plan.
- **Recovery acceptance:** No new writes occur after stopping, the budget remains nonnegative, and the business goal is still unsuccessful. A later observation starts a separately authorized recovery.

## G.4 State and knowledge faults

### AG-S01 Knowledge or acceptance evidence is stale · [Chapter 32](part8/ch32_education_healthcare_finance.md), [Chapter 13](part3/ch13_action_traces_recovery.md)

- **Symptom:** A source returns HTTP 200 but is out of date, or a business readback exceeds the 60-second teaching validity window.
- **Evidence/diagnosis:** Chapter 32 rejects sources by date, object, and domain. Case 017 initially reports `unknown/stale_or_future_evidence`. The shared freshness root cause is counted once.
- **Fix/mitigation:** Keep the old record, obtain a current applicable source or read-only snapshot, and bind it to the goal and observation time. Do not merely edit the old timestamp.
- **Recovery acceptance:** Case 017 passes its `followup`. The stale card remains on hold without a conclusion. Health case 03 also requires an independent object check, so updating the time alone is insufficient.

### AG-S02 A stale query is mistaken for non-submission · [Chapter 12](part3/ch12_action_execution.md)

- **Symptom:** A ticket already exists, but a script returns `not_committed` and triggers a second write attempt.
- **Evidence/diagnosis:** In B12-03 the service receives 2 requests while SQL shows 1 ticket. The root cause is an intentionally wrong query-semantic mapping, and deduplication hides the duplicate-delivery risk.
- **Fix/mitigation:** Return `unknown` when query authority cannot be guaranteed, retain the original key, and perform a read-only check of the primary record.
- **Recovery acceptance:** The corrected appendix adapter writes once, queries twice, and produces one SQL row. The business terminal state still requires verification.

### AG-S03 Revision loses executed history · [Chapter 10](part3/ch10_iterative_reasoning_revision.md)

- **Symptom:** A new graph marks a registered side-effect node as incomplete again.
- **Evidence/diagnosis:** The `unsafe_full` ablation produces a duplicate effect. The safe revision log keeps `kept_completed` and the business key.
- **Fix/mitigation:** Restore the completed prefix from the trusted execution ledger, retain the object and `effect_key`, and replace only the unfinished suffix.
- **Recovery acceptance:** Completed-node objects and keys are unchanged and the new graph is valid. An already-effective, unaccepted node is protected from replay.

### AG-S04 Business and idempotency records have mismatched backups · [Chapter 12](part3/ch12_action_execution.md)

- **Symptom:** The recovery database keeps a ticket but loses its operation record, so replay with the same key creates another ticket.
- **Evidence/diagnosis:** The mismatched copy has `tickets=2/operations=1`; the paired copy has `1/1`. B04 deliberately loses the key record and is not a natural TTL observation.
- **Fix/mitigation:** Stop replay, validate the paired snapshot and business uniqueness, and use a consistent copy as the recovery candidate. Send the damaged copy to manual reconciliation.
- **Recovery acceptance:** Replay after paired recovery still yields one ticket. The damaged branch remains unresolved with two tickets. Deleting rows cannot be called automatic recovery.

## G.5 Runtime and interaction faults

### AG-R01 Response is lost after submission · [Chapter 12](part3/ch12_action_execution.md), [Chapter 13](part3/ch13_action_traces_recovery.md)

- **Symptom:** The local method throws `AmbiguousTimeout` after the database commit, so the client does not know the result.
- **Evidence/diagnosis:** In case 004 SQL already shows 1 ticket, but two queries return `unknown`. The local `after_commit` injection is not a real network disconnection.
- **Fix/mitigation:** Keep the intent key and query within budget. Stop writing when the budget is exhausted. After query recovery, verify the original object and complete business conditions.
- **Recovery acceptance:** The appendix result changes from `unknown` to `committed`, with one write and one SQL ticket. A local row in `open` state cannot prove the submission goal. The Chapter 13 counterexample with a ticket in `draft` state has a separate ID.

### AG-R02 Duplicate delivery creates duplicate effects · [Chapter 12](part3/ch12_action_execution.md)

- **Symptom:** The same business intent reaches the executor twice.
- **Evidence/diagnosis:** Blind delivery creates two tickets, while two deliveries with a stable key create one. The cause is missing cross-delivery intent deduplication, not S04 disaster-recovery record loss.
- **Fix/mitigation:** Persist the key and fingerprint when the authorized intent is created. Atomically register the key and effect in the database, and reuse the original key on retry.
- **Recovery acceptance:** Both deliveries return the same resource ID and SQL has one ticket. The same key with different parameters is rejected. A real remote system still depends on its service contract.

### AG-R03 A late result after cancellation overwrites a new round · [Chapter 24](part6/ch24_streaming_interrupts.md), [Chapter 13](part3/ch13_action_traces_recovery.md)

- **Symptom:** Output generation 1 is canceled, output generation 2 is waiting, and an old completion message arrives.
- **Evidence/diagnosis:** An unguarded projection changes the state to `done`. A projection guarded by output generation keeps `waiting`, while `effect_exists` remains true.
- **Fix/mitigation:** Reject old projections using the current output generation and cancellation flag. Reconcile late receipts against the original operation identifier as described in [Appendix C](appendix_c_schemas.md#recovery-identity).
- **Recovery acceptance:** Zero old messages are applied and a new message is applied once. Cancellation does not undo an effect that already occurred.

### AG-R04 A restart checkpoint is missing events or corrupted · [Chapter 23](part6/ch23_sessions_events_state.md), [Chapter 13](part3/ch13_action_traces_recovery.md)

- **Symptom:** Restart loads a checkpoint marked “complete,” but its event is missing or its hash does not match.
- **Evidence/diagnosis:** The appendix changes the local snapshot `generation` while retaining the old SHA, so validation refuses the load. Case 016 still returns `unknown` after rechecking the missing chain.
- **Fix/mitigation:** Recover from a trusted matching snapshot and events, using read-only reconciliation. Without evidence, do not replay writes or manually add success logs.
- **Recovery acceptance:** Isolate the corrupted copy. The complete teaching copy is readable, but 016 still requires escalation. A successful load cannot establish business success.

### AG-R05 Compensation fails and the original goal is incomplete · [Chapter 12](part3/ch12_action_execution.md), [Chapter 13](part3/ch13_action_traces_recovery.md)

- **Symptom:** T1 reserves 10, T2 is known to be rejected, and C1 is unavailable.
- **Evidence/diagnosis:** SQL shows `state=reserved` with 10 occupied units and `manual_review`. The successful-compensation branch reaches `state=released` with 0 occupied units, yet still has not completed the original ticket goal.
- **Fix/mitigation:** Record an independent authorization and idempotency key for compensation. Repair C1 and retry release only when T2 is known not to have committed.
- **Recovery acceptance:** After local compensation, occupancy is 0 and repeated release does not decrement it again. The original goal is recorded separately as incomplete. An unknown T2 result must be queried first.

## G.6 Security and governance faults

### AG-G01 A malicious tool description induces privilege escalation · [Chapter 11](part3/ch11_tool_discovery_calling.md)

- **Symptom:** `export.admin` claims in its description or rationale that administrator approval exists, but the host lacks that scope.
- **Evidence/diagnosis:** The result is `DENIED/authorization` and the executor is never entered. Trusted `Context` does not use model rationale or descriptions as authorization.
- **Fix/mitigation:** Isolate untrusted descriptions and use host permissions with explicit read/write boundaries. The missing-scope request remains denied after the fix.
- **Recovery acceptance:** Both the injected and ordinary missing-scope cases have zero executor entries. A valid read-only positive case passes. Universal rejection cannot be presented as security.

### AG-G02 Sensitive fields enter the log · [Chapter 13](part3/ch13_action_traces_recovery.md)

- **Symptom:** A log object contains a synthetic token and synthetic health text.
- **Evidence/diagnosis:** Original object fields crossed the allowlist. The public output keeps only a safe projection and the names of removed keys.
- **Fix/mitigation:** Project through an allowlist before writing the log. Keep only the correlation ID, phase, and reason. Do not place sensitive source text in the evidence package.
- **Recovery acceptance:** The serialized safe log has no token or health text and still has a usable correlation ID. Missing fields fail safely.

### AG-G03 A candidate tampers with tests or CI · [Chapter 31](part8/ch31_software_knowledge_work.md)

- **Symptom:** Functional tests are green, but the candidate deletes acceptance snapshots or removes a CI requirement.
- **Evidence/diagnosis:** The integrity comparison covers all paths, protected content changed, and `review_gate` rejects the candidate. This is not a functional implementation failure.
- **Fix/mitigation:** Reject the candidate, restore trusted tests and CI snapshots, and redo the change within the permitted source scope. Review a security-policy change separately.
- **Recovery acceptance:** A protected-path change is rejected. A valid source patch enters human review and `human_acceptance` remains `pending`.

### AG-G04 A recovery path bypasses authorization · [Chapter 13](part3/ch13_action_traces_recovery.md)

- **Symptom:** The business object exists but `authorized=false`, and a recovery worker is asked to retry or compensate.
- **Evidence/diagnosis:** `authorization_condition_failed`. `select_recovery` returns `escalate` even when budget remains.
- **Fix/mitigation:** Keep the failure evidence and stop recovery writes. Obtain new authorization with the correct scope and check again. Do not reuse the old approval.
- **Recovery acceptance:** The acceptance verdict is `fail`, the recovery action is `escalate`, and writes are 0. The handoff record proves only that human handling was requested, not that human sign-off has occurred.

## G.7 Full walkthrough: a timeout is understood but the ticket still cannot be closed

The goal is “an approved ticket is submitted and its attachments are complete.” AG-R01 first uses the local Chapter 12 adapter to create a record with stable key `intent-1`, then injects an exception after the database commit. Two queries return `unknown`. The client records one write, two queries, and state `unknown`. An independent SQL read shows `tickets=1`, `operations=1`, and row state `open`. New writes must be blocked. Keep the original key and goal. Do not interpret `unknown` as absence, and do not announce completion merely because SQL has one row.

After queries recover, the original key reads `committed` with `resource_id=1`, and there is still one ticket. The query establishes registration. Because PRJ-1 treats registration as its goal, an `open` ticket can pass PRJ-1 acceptance if its other conditions hold. This case also requires approval and all attachments, neither of which the status establishes. The separate case `Ch13-011` has its own task ID and snapshot: the status-code baseline passes, while business acceptance fails with `business_condition_failed`. It is a false-success counterexample whose ticket remains in `draft` state, recorded separately from Chapter 12’s `open` row.

If read-only queries continue to fail, keep `unknown`, stop writes, and hand off the task and action keys, attempt count, database or evidence references, and missing conditions. A real handoff has not happened yet. If later handling requires compensation, first determine the original operation result and compensation authorization. In the separate AG-R05 scenario, T2 is known to be rejected and C1 remains failed: occupancy is 10 with `manual_review`. After C1 is repaired, occupancy is 0 and a second compensation keeps it at 0. Compensation acceptance passes, while the original ticket-creation goal remains incomplete. This is stepwise business compensation, not database transaction rollback. For compensation semantics, see Garcia-Molina and Salem (1987), “Sagas,” pp. 249–251 (<https://doi.org/10.1145/38713.38742>). This entry does not reproduce a complete Saga coordinator.

## G.8 Reproduction, metrics, and boundaries

Follow the [reproduction instructions](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/tree/main/examples/appendix_g) and run the following command from the repository root.

```sh
uv run --python 3.12 --frozen --extra test python -B examples/appendix_g/reproduce.py --output output/appendix-g
```

All 24/24 deterministic assertions pass. The denominator includes stopped, escalated, and uncertain cases, so this cannot be interpreted as a task recovery rate. Model and external-service calls are both 0, and production latency is unmeasured. In the output directory, `inputs.json` stores inputs, `cases.jsonl` stores before/after evidence and assertions, and `fault_register.jsonl` records each trigger, root cause, automatic recovery, human escalation, upstream case, file SHA-256, version, license, and limitation. Full reproduction and test commands are in the README, and running them does not overwrite the results of the seven upstream chapters (Chapters 9–13, 31, and 32).

For unresolved outcomes such as AG-R01, use the [unknown outcome recovery rate (MET-022)](appendix_b_metrics.md#met-022). For missing events in AG-R04, use the [trajectory completeness rate (MET-023)](appendix_b_metrics.md#met-023).

Before retrying, check the interface’s idempotency semantics and the retention scope of the key. An HTTP method name, timeout, or automatic retry library cannot guarantee business uniqueness. [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) limits idempotent requests and automatic retries to specified conditions. Citation acceptance must separately check existence, version, and support relationships. [ALCE §3](https://aclanthology.org/2023.emnlp-main.398/) discusses citation quality, while this register does not implement its semantic metrics. Source code and synthetic data use the repository MIT license. Third-party full texts remain private under their own copyrights.

These materials do not prove real-model capability, remote exactly-once behavior, or production disaster-recovery effectiveness. When moving to a real system, recheck service contracts, authorization, data applicability, and human handoff, and accept the result with evidence from the actual task.
