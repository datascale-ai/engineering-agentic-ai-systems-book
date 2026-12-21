# Appendix C: Interfaces, Schemas, and Event Traces

The chapters of this book share common object semantics: goals constrain actions, plans organize dependencies, tool call requests enter controlled execution, and results and events support state updates and independent verification. Shared semantics do not mean that every chapter's reference implementation shares one JSON Schema. Chapter 3 introduces conceptual objects; Chapters 9–21 isolate planning, tools, state, memory, and coordination; Chapters 23–25 define interaction events; and Chapter 36 implements a narrowly scoped reference system.

This appendix specifies how those objects correspond, which fields are not interchangeable, and what integration checks are required. Each local implementation validates against its own schema version; absent cross-implementation compatibility evidence, none is claimed to be a frozen universal wire protocol. Configuration and run records appear in [Appendix E](appendix_e_config.md).

## C.1 Semantic interface registry

| Registry ID | Objects and required semantics | Producer and consumer chapters | Integration constraints |
| --- | --- | --- | --- |
| SCH-CORE-01 | `Goal`, `AgentState`, `ModelRequest`, `ToolCall`, `ToolResult`, `Event` | Chapter 3; book-wide | Conceptual interfaces whose concrete types are implemented by local adapters; model proposals and execution facts remain separate |
| SCH-PLAN-01 | Goal reference, plan version, task dependencies, preconditions and postconditions, budget, and acceptance | Chapters 9–10 → Chapters 11–13, 22 | Validate DAG acyclicity, version, and current state; structural validity does not prove real-world feasibility |
| SCH-TOOL-01 | Tool identifier, catalog version, input/output schemas, permissions, effects, and deadlines | Chapter 11 → Chapter 12 | Model-generated tool names and permission claims do not constitute trusted authorization |
| SCH-ACT-01 | Business intent, invocation attempt, idempotency identity, unknown outcome, and compensation | Chapter 12 → Chapters 13, 23 | Redeliveries reuse the same business intent; detect identity conflicts when payloads change |
| SCH-VERIFY-01 | Condition version, evidence references, pass/fail/unknown status, and recovery preconditions | Chapter 13 → Chapters 10, 26, 28 | Do not equate tool call success with goal completion; re-collect evidence once it expires |
| SCH-STATE-01 | Task/subject, state version, fact revision, provenance, and summary basis | Chapter 14 → Chapters 6, 15–17, 23 | Validate state updates and summary updates separately; compression must not strip provenance or validity periods |
| SCH-MEM-01 | Memory ownership, category, scope, revision, temporal validity, provenance, and deletion | Chapter 15 → Chapters 6, 17, 33 | Memory supplies informational support and never grants tool permissions |
| SCH-KNOW-01 | Document/chunk, version, effective period, permissions, source, and citation locator | Chapter 16 → Chapters 13, 26, 33 | Distinguish retrieval relevance, current access authorization, and sufficiency to support a claim |
| SCH-ADAPT-01 | Feedback, candidate change, validation set, acceptance criteria, and rollback | Chapter 17 → Chapters 26, 30, 35 | Compare before and after updates under the same protocol; do not treat self-evaluation as independent verification |
| SCH-COORD-01 | Role, task/message identity, revision, assignment epoch, lease, evidence, and budget | Chapters 18–20 → Chapters 22, 34, 36 | Task revision, assignment epoch, and message deduplication each serve a distinct responsibility |
| SCH-ENV-01 | Environment/episode, observation timestamp, action identity, feedback, and stop reason | Chapter 21 → Chapters 25, 35 | Stale observations, expired episodes, and unknown external effects must not enter current decisions |
| SCH-RT-22 | Execution slots, queue capacity, tenant quotas, leases, deadlines, and cancellation channel | Chapter 22 → Chapters 27, 30, 36 | Use consistent capacity and time units; lease expiry does not automatically reverse remote writes |
| SCH-EVT-23 | Session/turn, event identity, sequence number, schema, causation, and payload | Chapter 23 → Chapters 24, 34, 38 | Sequence numbers are ordered within the designated log partition; replay never re-executes external effects |
| SCH-FSM-23 | Created, running, paused, completed, canceled, and failed states with transition guards | Chapter 23 → Chapters 22, 24, 36 | Terminal-state rules belong to that session model; new requests start a new session or an explicit successor |
| SCH-STR-24 | Turn/output generation, channel, interruption timestamps, and committed effects | Chapter 24 → Chapters 25, 27, 34 | Handle cancellation, stale-output discard, and business compensation separately |
| SCH-MM-25 | Modality/source, capture and receive timestamps, chunk revision, referent target, and state version | Chapter 25 → Chapters 27, 29, 35 | Calibrate source clocks first; temporal alignment does not guarantee correct semantic coreference |
| SCH-TRACE-38 | Stable trace fields, risk slices, diffs, and observability assertions | Chapter 38 → Chapters 30, 39 | OpenTelemetry-style fields do not prove compatibility with a production collector backend or full telemetry specification |
| SCH-CD-39 | Environment stage, artifact and configuration versions, gates, and recovery records | Chapter 39 → Chapter 30, Appendix D | Record environment stages and architecture tiers separately; recovery must reconcile external business effects |

## C.2 Local schemas and version boundaries

| Reference implementation | Locatable schema / version | Key fields | Compatibility not to be assumed |
| --- | --- | --- | --- |
| Chapter 9 plan | `ch09-proposal-0.1` | `plan_id`, `version`, `previous_version`, `snapshot_id`, `tasks` | Remains a local instructional proposal rather than a book-wide Plan wire protocol |
| Chapter 14 task state | `agent-state-draft-0.1` | `task_id`, `tenant_id`, `owner_id`, `state_version`, `task_revision`, `facts_revision` | Cannot losslessly substitute for the simplified Chapter 36 task fixture |
| Chapter 15 memory | Schema title `memory-record-1.0` | `memory_id`, `tenant_id`, `owner_id`, `kind`, `scope`, `revision`, `valid_from`, `valid_until` | The title is schema registration metadata and does not imply every payload carries an identically named version field |
| Chapter 23 session events | `event-v1` / `event-v2` | `session_id`, `turn_id`, `event_id`, `sequence`, `producer`, `payload` | The upcaster covers only declared legacy versions and cannot migrate arbitrary third-party histories |
| Chapter 25 multimodal events | `mm-event-v1` | `modality`, `event_time_ms`, `receive_time_ms`, `revision` | Does not automatically synchronize device clocks or transport live media streams |
| Chapter 34 project handoff | Schema title `project-handoff-1.0`; payload `schema_version=1.0` | `message_id`, `task_id`, `generation`, `remaining_steps`, `release`, `evidence` | `generation` is not a universal alias for similarly named fields in other chapters |
| Chapter 19 local coordination message | `coordination-local-1` | `revision`, `epoch`, `lease_until`, `candidate_id` | Produced by `Board.envelope` and accepted by `Board.submit`; schema lives in `examples/ch36/fixtures/study/message_schema.json` and rejects field spellings from Chapter 19's conceptual JSON |
| Chapter 36 task fixture | `demo-1` | `task_id`, `tenant`, `revision`, `assignment_epoch`, `amount`, `policy_version` | Trusted local input; provides no real authentication, lease service, or open tool protocol |

Schema files and their declared fields are registered centrally in the repository's [interface source registry](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/main/manuscript_metadata/interfaces.json). Note that the `main` branch evolves over time; reproducible experiments should pin a specific commit. Schema validation verifies structure only within its declared scope; identity, authorization, temporal validity, and business goals still require execution logic and independent observation.

## C.3 Field mappings and identities that must not be merged

| Semantics | Representative fields | Mapping rules |
| --- | --- | --- |
| Task identity | `task_id` | Preserve stable references across components; where namespaces differ, add an explicit source tag and mapping table |
| Tenant / ownership | Chapters 14–15 `tenant_id`; Chapter 36 `tenant` | Rename only when subject, scope, and trusted authority match; never establish authenticated identity from an arbitrary model payload |
| Task change | `task_revision`; Chapter 36 `revision` | Corresponds within a local task object; do not conflate with state write counters, prompt versions, or memory revisions |
| State update | `state_version` | Identifies the state version governing conditional writes |
| Fact revision | `facts_revision` | Identifies the fact set and summary basis; a new event does not necessarily alter facts |
| Execution authorization epoch | `assignment_epoch`, local `epoch` | Distinguishes successive grants of authority over the same task; cannot replace task revision |
| Lease | `lease_id`, local `lease_until` | The former identifies the lease and the latter marks its expiry under an authoritative clock; the Chapter 36 baseline fixture checks only the epoch |
| User interaction and output | `session_id`, `turn_id`, `generation_id` | Hierarchically links session, turn, and output generation within a turn; cannot be collapsed into one integer |
| Commands and external effects | `command_id`, `operation_id`, idempotency key, attempt ID | Track command resends, a single business effect, and individual transport attempts separately; mappings must preserve duplicate detection and same-key different-payload checks |
| Event identity and ordering | `event_id`, `sequence`, causal links | Event uniqueness and log total order are two distinct constraints; wall-clock timestamps cannot establish a total order across logs |
| Project message generation | Chapter 34 `generation` | Interpreted as task generation within that project; does not map directly to Chapter 24's media output generation |
| Monetary amount and currency unit | Chapter 14 `budget_minor`; Chapter 34 `amount_yuan`, `limit_yuan`; Chapter 36 `amount` | Chapter 14 uses integer minor currency units (fen); Chapter 34 explicitly labels amounts in CNY (yuan); Chapter 36 `demo-1` integer `amount` (and sample amounts in Appendix F Sect. F.3) are interpreted as yuan solely inside a single-currency instructional fixture without a built-in currency field. Cross-chapter or production integration must carry explicit `currency` and unit conversion factors and must never pass minor units and yuan interchangeably |

Before integrating two components, determine which invariants the producer and consumer must preserve, then decide which fields can be transformed and which data must be fetched anew. When tenant provenance, external operation identity, or version semantics are missing, reject the conversion or narrow the supported scope rather than supplying a plausible default.

### Same request versus same write

[Chapter 34](part8/ch34_capstone_reference_architectures.md) constrains each request to create at most one ticket, using `task_id` directly as the ticket table's primary key. Within that scope, duplicate delivery of a request and duplicate ticket creation can be detected with the same key. If a business process permits one request to create separate travel and lodging tickets, retaining that constraint will reject the legitimate second ticket.

[Chapter 36](part9/ch36_reference_implementation.md) records tasks and operations separately. The ticketing service enforces uniqueness on `(tenant, operation_id)`. For instance, `T-DEMO-01:1:create` identifies a single creation intent. After a lost response and restart, the client still queries the server under the original operation identifier. Generating a fresh identifier on every retry allows both requests to pass the uniqueness check independently. That identifier format is a local convention; other implementations must define their own operation scope and payload conflict checks.

Retrying the same operation must also be distinguished from revising request content. When the requested amount changes, first determine whether the earlier operation took effect and re-verify authorization for the new amount. Incrementing the task revision cannot undo a ticket that has already been written. Related definitions of idempotency key, task revision, and compensation appear in [Appendix A](appendix_a_terms.md).

<a id="recovery-identity"></a>

### Which identifiers change during handoff and cancellation

Suppose an expense request is waiting when three events occur in succession: the original executor loses contact, the user stops audio playback, and the user then modifies the requested amount. Each change acts on a different scope.

| Change | Object requiring a new decision | Facts that must be preserved |
| --- | --- | --- |
| Task reassignment in [Chapter 19](part5/ch19_multi_agent_communication.md) | The new worker acquires a fresh assignment epoch, and the prior worker loses authority to commit new decisions | Original task revision and already issued operation identifiers for the new worker to query |
| Playback interruption in [Chapter 24](part6/ch24_streaming_interrupts.md) | Whether the current output generation may still present chunks | Issued requests and their receipts for independent reconciliation |
| Amount modification in [Chapter 14](part4/ch14_state_working_memory_context.md) | Increment the task revision and re-verify approval scope and new actions | Prior amount, original approval, and historical links to already submitted tickets |

A single user action can trigger multiple handlers simultaneously. Explicitly withdrawing an entire request may stop playback and block unsubmitted actions at once, yet the two mechanisms take effect at different times. Observing silence alone does not prove that business cancellation succeeded.

## C.4 Complete event example and interpretation

The following instructional event uses the Chapter 23 `event-v2` structure. It records a tool effect that has already committed rather than a command requesting tool execution. All identifiers are synthetic, and the example carries no live execution claim.

```json
{
  "schema_version": "event-v2",
  "session_id": "S-C-01",
  "turn_id": "TURN-C-01",
  "event_id": "EV-C-03",
  "sequence": 3,
  "event_type": "tool_effect_committed",
  "occurred_at_ms": 300,
  "producer": "session-authority",
  "command_id": "CMD-C-01",
  "correlation_id": "S-C-01",
  "causation_id": "EV-C-02",
  "payload": {
    "operation_id": "OP-C-01",
    "tool": "create_ticket",
    "ticket_id": "TK-C-01"
  }
}
```

Assume a trusted snapshot watermark at sequence 2 has already recorded `OP-C-01` issued by `CMD-C-01` with an unknown outcome. Applying sequence 3 marks the operation committed, binds `TK-C-01`, and advances the watermark to 3; receiving an identical copy of `EV-C-03` produces no second effect. If the same `event_id` arrives pointing to a different ticket, the reducer must flag a payload conflict and refuse to overwrite the existing mapping. This single record neither proves that the entire session is replayable nor guarantees through schema validation alone that `TK-C-01` exists externally. During replay, the payload is folded into local state without calling `create_ticket` again. If the business goal is "request approved," ticket creation still does not constitute final acceptance evidence.

Similarly, interruption records in Chapter 24 must retain the timestamps of receiving the request, stopping production, propagating cancellation, draining stale generations, and visible stop; Chapter 25 must retain both capture and receive timestamps alongside calibration evidence. Recording a timestamp does not imply that all devices share a single clock.

## C.5 Compatibility and change checks

Whether adding an optional field remains compatible depends on whether consumers reject unknown fields. Renaming fields or changing units, enumerations, or terminal-state semantics generally requires an explicit adapter. Read-time upcasting alters only in-memory interpretation and never overwrites immutable historical events. New consumers encountering an unrecognized major version require an explicit rejection, migration, or degradation path.

Cross-chapter integration tests should cover at least valid payloads, missing fields, unknown fields, legacy versions, duplicate identifiers, same identifier with conflicting content, stale state versions, stale-generation results, and unknown external effects. Verification records should bind producer version, consumer version, input fixture, and observed verdict. Compatibility claims belong only to the specific release scope backed by that evidence; the semantic mappings in this appendix do not by themselves guarantee compatibility across arbitrary implementations.
