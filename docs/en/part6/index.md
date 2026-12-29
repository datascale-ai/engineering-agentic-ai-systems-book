# Part VI: Runtime Engineering and Interaction Infrastructure

Computation, delivery, and presentation occur at different times. Between them, another task may claim a shared resource, a user may interrupt playback, or an object on the screen may change. The runtime must decide which work can continue and which results still apply.

These decisions span several timescales. A scheduler allocates limited resources across tasks. Session records preserve history across interruptions. Streaming divides a response into chunks, some still being computed and others already buffered for playback. Multimodal interaction also requires deciding whether signals from different devices refer to the same event.

This part separates general runtime mechanisms from specific frameworks or media codecs. Its four chapters organize object contracts, state invariants, backpressure rules, and timing measurement conventions, while distinguishing the evidence boundaries of deterministic simulation, local loopback measurement, and live streaming measurement.

## Chapters and reading progression

| Chapter | Core problem and engineering boundary | Contracts and metrics carried forward |
| --- | --- | --- |
| [Chapter 22: Agent Orchestration and Execution Runtimes](ch22_orchestration_runtime.md) | Translates task graphs into resource-constrained asynchronous execution; addresses task fan-out, bounded queues, tenant isolation, lease takeover, and cancellation cleanup | Layered runtime responsibilities, resource-limit configurations, and load criteria |
| [Chapter 23: Sessions, Events, and State Machines](ch23_sessions_events_state.md) | Models long-running sessions as explicit state machines over append-only event logs; implements deterministic reduction, incremental snapshot replay, read-time schema upcasting, command idempotency, event replay, and external outcome reconciliation | Session state machine, event field specifications, and replay invariants (see [Appendix C](../appendix_c_schemas.md)) |
| [Chapter 24: Streaming Pipelines, Flow Control, and User Interrupts](ch24_streaming_interrupts.md) | Manages multichannel incremental streams, high/low watermark backpressure buffers, out-of-band cancellation propagation, generation fencing, and five-timestamp interruption latency measurement | Multichannel chunk boundaries, three-tier interruption comparison conventions, and tail-latency distributions |
| [Chapter 25: Multimodal Interaction and Real-Time Coordination](ch25_multimodal_realtime.md) | Integrates text, speech, vision, document, and sensor events into shared state; separates event time from receive time, and handles transcript revisions, adaptive interruption, and graceful degradation | Multimodal event schema, dual-clock alignment rules, and degradation matrix |

Chapter 22 examines concurrency and resource ownership. Chapter 23 considers durable events and recovery across processes. Chapter 24 narrows the timescale to a single response to examine backpressure and interruption. Chapter 25 distinguishes event time from arrival time and examines limits on automatic action when alignment is uncertain.

## Interfaces and measurement conditions

Chapters 22, 23, and 25 use local simulations. Alongside discrete-event simulation, Chapter 24 also reports local loopback and live streaming measurements. Simulation controls event order, loopback measurements reflect local processing costs, and live measurements also reflect network conditions and service load. Production capacity requires a separate evaluation under the intended workload.

| Interface contract | Provider → Consumer | Minimum required semantics and key invariants | Main-text entry |
| --- | --- | --- | --- |
| Runtime configuration and ownership boundary | Chapter 22 → Chapters 27, 30, 36 | Global and per-tenant active limits, queue limits, lease generations, and control-plane channels; verifiable resource ownership and cleanup | [Chapter 22](ch22_orchestration_runtime.md) |
| Session state machine and event schema | Chapter 23 → Chapters 22, 24, 34, 36, 38, Appendix C | `session_id`, `turn_id`, `event_id`, `sequence`, `schema_version`, and `command_id`; strictly increasing per-session sequence numbers; replay reduction performs no external writes; external writes are reconciled separately by stable ID | [Chapter 23](ch23_sessions_events_state.md) |
| Streaming chunks and interruption fencing | Chapter 24 → Chapters 25, 27, 34 | `turn_id`, `generation_id`, `channel`, and five timestamps $t_0\text{–}t_4$; stale generations never enter a new turn; cancellation does not claim reversal of committed side effects | [Chapter 24](ch24_streaming_interrupts.md) |
| Multimodal events and degradation contract | Chapter 25 → Chapters 27, 29, 35, Appendix C | `modality`, `event_time_ms`, `receive_time_ms`, `revision`, `ref_target_id`, and `state_version`; higher revisions supersede lower ones; stale sensor data blocks automated writes | [Chapter 25](ch25_multimodal_realtime.md) |

## Reading paths

Platform and backend engineers can read Chapters 22 through 25 in sequence, then continue to [Chapter 27: Benchmarking, Performance Analysis, and Capacity Planning](../part7/ch27_benchmarking_capacity.md) and [Part IX: Engineering Practice, Runnable Code, and Testing](../part9/index.md). Developers of real-time voice and multimodal applications can start with [Chapter 24](ch24_streaming_interrupts.md) for backpressure, out-of-band cancellation, and generation fencing, continue to [Chapter 25](ch25_multimodal_realtime.md) for dual-clock alignment and adaptive interruption, and then return to [Chapter 23](ch23_sessions_events_state.md) to complete disconnect-tolerant state coordination.

## Which results survive an interruption?

Suppose a user listening to a description of a screen switches windows, interrupts playback, and asks, “Why did the value here change?” Audio from the previous turn is still buffered. The image of the new window may arrive after the speech.

The scheduler can stop pending work. The player must also discard late chunks from the previous generation. Session records must still preserve the commands already sent. If the connection drops, event replay can reconstruct the session view. An unresolved external operation requires a separate query using its original ID. Stopping playback cannot undo a committed write.

Resolving “here” requires different evidence. The last frame received may have been captured before the switch. The system must compare capture times of the speech and the frame, object identities, and state versions. If clock uncertainty could change the referent, retaining both candidates and asking for clarification is more reliable than choosing the last frame received.
