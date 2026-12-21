# Chapter 23: Sessions, Events, and State Machines

## Abstract

Long-running interactive agents routinely span network reconnections, human-approval pauses, process restarts, and schema changes. Storing only unstructured chat transcripts or overwriting a mutable snapshot of current state makes it difficult to reconstruct authoritative business facts after failure. Starting from a constructed scenario in which a disconnect-induced resend creates a duplicate ticket and a stale snapshot triggers an additional submission, this chapter models long sessions as an explicit state machine backed by an append-only event log, strictly separating command intent, durable events, materialized state, and checkpoint snapshots. It presents a six-state lifecycle with forbidden-transition guards, a common event protocol anchored by authoritative sequence numbers, a side-effect-free deterministic reducer, same-key, different-payload conflict detection, and read-time schema upcasting, followed by client gap-buffering rules and quantitative trade-offs between snapshot interval and recovery latency. A controlled experiment across 3 business sessions and 20 reconnection and delivery-anomaly variants examines state-convergence rates, duplicate-write control, and the evidential boundaries of single-log simulation. The chapter concludes with persistence selection, verification scenarios, and operational diagnostics for deployed services.

## Keywords

Session lifecycle · Event sourcing · Explicit state machine · Deterministic reducer · Snapshots and incremental replay · Reconnection reconciliation · Command idempotency · Schema evolution

Before reading this chapter, readers should be familiar with [external action and idempotency semantics in Chapter 12](../part3/ch12_action_execution.md), [business state and working memory in Chapter 14](../part4/ch14_state_working_memory_context.md), and [the execution runtime in Chapter 22](ch22_orchestration_runtime.md). This chapter focuses on cross-turn, cross-interruption durable session contracts and deterministic recovery; [Chapter 24](ch24_streaming_interrupts.md) then examines streaming chunks, output generation invalidation, and real-time interruption within a single turn.

## 23.1 From disconnect-induced resends to authoritative state

### 23.1.1 Duplicate ticket creation from disconnect resends and stale snapshots

Consider a constructed scenario. An enterprise policy research and ticketing assistant lets employees initiate a domestic travel reimbursement session for CNY 250. The business requires that when a user switches mobile networks, refreshes the browser, or reopens the session hours later while waiting for supervisor approval, the interface displays accurate current progress and the external ticketing system never creates duplicate tickets. The first version writes conversation messages to a chat-history table and periodically overwrites a JSON snapshot of the current session object; its designers assume that resending a request when the client misses a receipt, or reading the latest snapshot on reconnect, suffices to restore consistent state.

The failure occurs during a cellular handover. After the frontend sends a “create ticket” request, the server calls the external ticketing interface and creates `TK-1001`, but the network connection drops before the receipt reaches the frontend. The client times out, reconnects, and automatically resends the same request. Because the server maintains no idempotency ledger indexed by client command identifier, it treats the retry as a fresh submission, calls the ticketing interface again, and creates a duplicate ticket `TK-1002`. Shortly afterward, another service replica restores the interface from a stale snapshot that has not been refreshed; the page still shows “Not yet submitted,” prompting the employee to submit manually a third time.

Placing the client request timeline beside server-confirmed business facts exposes three structural gaps. First, the system conflates client intent to act with durable facts already confirmed by the server, leaving resent requests without a basis for deduplication or receipt reuse. Second, snapshots are not bound to a monotonically increasing authoritative sequence number assigned by the server, so recipients cannot tell whether a snapshot leads or lags the latest events. Third, session progress is inferred from scattered boolean flags and trailing chat text, without an explicit state machine to block illegal writes during terminal states or approval pauses.

**Reliable recovery requires separating a replayable log of facts from discardable query views.** The corresponding architectural fix spans four boundaries: maintaining an ingress command idempotency ledger indexed by `command_id` that verifies payload digests; treating an append-only event log with server-assigned monotonically increasing sequence numbers as the single source of truth; tagging every snapshot with an exact `last_sequence` so reconnection rejects regression to older watermarks and fetches trailing incremental events; and reconstructing state through a pure-function reducer free of external I/O. The controlled experiment in Sect. 23.5 tests the convergence behavior of these boundaries under 20 interruption, gap, reordering, duplication, and cross-version faults.

### 23.1.2 Division of responsibilities and object boundaries across chapters

This book divides state-related responsibilities across three layers: [Chapter 14](../part4/ch14_state_working_memory_context.md) defines the semantics, provenance, and summary boundaries of business state fields; this chapter establishes how that state is persisted and consistently recovered through commands, events, explicit state machines, and snapshots; and [Chapter 24](ch24_streaming_interrupts.md) handles millisecond-scale streaming output and interruption cleanup within a single interaction turn. For external tool writes, unknown-timeout outcomes, and compensation semantics, this chapter connects directly to the action contract in [Chapter 12](../part3/ch12_action_execution.md) and the execution lifecycle in [Chapter 22](ch22_orchestration_runtime.md).

Systems differ in which artifacts they retain for recovery. Event sourcing reconstructs state from an event sequence [1](#ref-23-1). Temporal requires workflow replay to produce a command sequence consistent with recorded history, typically delegating external I/O to Activities [2](#ref-23-2). LangGraph checkpoints save thread-scoped graph state [3](#ref-23-3), with cross-process recovery depending on the backing store. Anthropic's long-running coding harness bridges multiple context windows through progress files and version-control records [4](#ref-23-4). DeepSeek Harness adopts a plugin-based organization [5](#ref-23-5). Under this chapter's plugin interface, the replayer reads events and reconstructs state without invoking external write interfaces. When a command has been dispatched without a receipt, whether to retry still depends on the external interface's idempotency semantics and outcome-verification mechanism.

To prevent implementations from conflating intent, fact, and cache again, Table 23.1 defines the four core objects in session persistence.

<a id="tab-23-1"></a>

**Table 23.1** Four core objects in session persistence

| Object | Semantic nature | Mutability and truth status | Core identifiers | Handling during faults and reconnection |
| --- | --- | --- | --- | --- |
| Command | Pending external intent awaiting review | Can be rejected, fail validation, or be deduplicated; not a source of truth | `command_id`, payload digest | Return existing receipt on match; raise conflict error on same key with different payload |
| Event | Durable, confirmed objective fact | Append-only and read-only; never mutated in place; corrections append new events | `event_id`, authoritative `sequence` | Serves as single source of truth for full replay, gap backfill, and audit |
| Materialized state | Current view reduced up to a sequence number | In-memory or read-only query projection; rebuildable from the log at any time | `session_id`, `last_sequence` | Advances over contiguous sequence numbers; not used directly for cross-node synchronization |
| Snapshot | Read-only cache of materialized state at an exact sequence number | Derived acceleration artifact; not a source of truth; safely discardable and recomputable | `session_id`, `last_sequence` | Loaded only when watermark is at least the local state, followed by mandatory tail-event catch-up |

Separating these four objects assigns clear fault responsibilities to each layer: ingress handles command validation and idempotency, storage handles atomic event appending and monotonic ordering, the reduction layer performs pure in-memory state transitions, and snapshots act solely as a cache that shortens recovery latency.

## 23.2 Session lifecycle and explicit state machines

### 23.2.1 Six mutually exclusive states and forbidden-transition guards

Relying on an `is_done` boolean flag or the final natural-language message to infer session progress introduces ambiguity during human-approval pauses, unknown tool-call outcomes, or mid-session user cancellations. This chapter defines six mutually exclusive session states partitioned into three non-terminal states and three terminal states:

- `created`: the session has been registered with a bound `session_id` and initial schema version, and no execution turn has started yet.
- `running`: an active turn (`turn_id`) is underway, permitting controlled reasoning and authorized tool invocations; write operations must first record an intent event and then append a commit event after remote confirmation.
- `paused`: the session is suspended awaiting human approval, an external callback, or additional user input; execution slots have been released under the rules of [Chapter 22](ch22_orchestration_runtime.md), and a recovery checkpoint has been persisted.
- `completed`: the session has ended normally after its business goal passed independent postcondition verification.
- `cancelled`: the user or control plane initiated cancellation; local compute resources are released, while previously committed external side effects remain recorded in state and the event ledger rather than being erased.
- `failed`: the session terminated due to an unrecoverable error, exhausted budget, or contract violation, preserving the complete event chain for fault diagnosis.

An explicit state machine does more than document nominal workflows; it enforces hard guards that block illegal transitions. Figure 23.1 uses solid arrows for valid event-driven transitions and red dashed arrows for four classes of forbidden transitions that the reducer must reject by raising an exception: first, jumping directly from `created` to `completed` without an execution turn and independent verification; second, reopening any state in the terminal domain (`completed`, `cancelled`, `failed`) back to `running`—any subsequent user need must start a new session that explicitly references the parent session identifier; third, flipping `cancelled` into `completed` upon receiving a late tool-success report—late facts may only be recorded on an independent audit or compensation trail; fourth, silently overwriting `failed` with `completed`.

![Explicit session state machine with solid arrows for valid event-driven transitions and red dashed arrows for forbidden transitions blocked by the reducer](../../images/ch23/fig-23-01-session-fsm-en.svg)

<a id="fig-23-1"></a>

**Fig. 23.1** Explicit session state machine and forbidden-transition rules. Solid arrows indicate valid event-driven state transitions, and red dashed arrows indicate illegal transitions rejected by the reducer; once a terminal state is established, it forms an irreversible closed domain

In concrete implementations, these rules collapse into a discrete lookup table of valid transitions. Specifically, `created` accepts only `turn_started`, `session_cancelled`, and `session_failed`; `running` accepts in-turn events `turn_started`, `tool_intent_recorded`, `tool_effect_committed`, and `turn_completed`, transitions to `paused` via `approval_requested` or `session_paused`, or terminates via the three terminal events; `paused` transitions back to `running` only via `approval_granted` or `session_resumed`, or terminates via cancellation or failure events; and all three terminal states have an empty set of outgoing transitions.

### 23.2.2 Common event protocol and identifier responsibilities

Reconnection and recovery faults frequently arise from conflating identifiers. Writing a post-reconnect connection identifier into `session_id` fragments historical logs, and treating client local timestamps as event order breaks state-machine preconditions under device clock skew. The `event-v2` event envelope defined in this chapter enforces structural constraints with JSON Schema Draft 2020-12 [7](#ref-23-7) and follows CloudEvents 1.0.2 conventions for event uniqueness and producer namespaces [6](#ref-23-6); its cross-chapter field mappings are registered in [Appendix C](../appendix_c_schemas.md).

The complete event envelope specifies 9 required fields (`schema_version`, `session_id`, `turn_id`, `event_id`, `sequence`, `event_type`, `occurred_at_ms`, `producer`, `payload`) and 3 nullable correlation fields (`command_id`, `correlation_id`, `causation_id`), and schema validation rejects undeclared additional properties so implicit fields cannot enter production paths unnoticed. Table 23.2 summarizes the authoritative generators and misuse boundaries for core identifier and timestamp fields.

<a id="tab-23-2"></a>

**Table 23.2** Common session event field specification (`event-v2`, aligned with Appendix C)

| Field | Type and constraints | Authoritative generator | Core responsibility | Misuse boundary |
| --- | --- | --- | --- | --- |
| `session_id` | Non-empty string, max length 128 | Session ingress service | Identifies the complete durable session and its independent event-stream partition | Must not be regenerated on disconnect, reconnect, or process restart |
| `turn_id` | Non-empty string, max length 128 | Session coordinator | Identifies a single user–agent interaction turn within the session | Does not replace `session_id`; distinct from `generation_id` in [Chapter 24](ch24_streaming_interrupts.md) |
| `event_id` | Non-empty string, max length 128 | Event producer | Uniquely identifies a single fact within the `producer` namespace [6](#ref-23-6) | Remains unchanged when redelivering the same event; never reused across distinct facts |
| `sequence` | Positive integer, incrementing from 1 | Authoritative event store | Strict contiguous total order within a session; governs reduction and backfill watermarks | Never assigned by client clocks or concurrent worker threads |
| `schema_version` | `event-v1` or `event-v2` | Event producer | Explicitly declares event payload version for routing to the read-time upcaster | Unknown major versions must never be silently ignored or filled with guessed values |
| `command_id` | Nullable string | Client or trigger source | Identifies the command triggering this event to support server-side receipt deduplication | Commands represent pending intent and cannot substitute for durable `event_id` |
| `occurred_at_ms` | Non-negative integer (ms) | Authoritative server clock | Audit timeline, approval timeouts, and phase-duration observation | Never used as the sole ordering criterion for distributed state |
| `causation_id` / `correlation_id` | Nullable string | Authoritative server | Links the direct antecedent event and end-to-end trace context | For diagnostics and audit correlation only; never constitutes tool-execution authorization |

For event types, the protocol fixes an enumeration of 12 lifecycle facts: `session_created`, `turn_started`, `tool_intent_recorded`, `tool_effect_committed`, `approval_requested`, `approval_granted`, `session_paused`, `session_resumed`, `turn_completed`, `session_completed`, `session_cancelled`, and `session_failed`. Write operations are deliberately split into two separate events—recording intent and confirming commit: the first persists `operation_id` and the payload digest before invoking the remote tool, and the second records the outcome after receiving external evidence (such as `ticket_id`). This split enables crash recovery to distinguish uncommitted in-flight intent from confirmed external facts.

## 23.3 Deterministic reduction, command idempotency, and schema evolution

### 23.3.1 Deterministic reducer and snapshot equivalence invariant

Event sourcing requires current state to be completely determined by initial state and the ordered event stream [1](#ref-23-1). Let $S_0$ denote the initial session state, $E_{1..n}=[e_1, e_2, \dots, e_n]$ the event sequence arranged in strict contiguous order of authoritative sequence numbers within one session, $\upsilon(\cdot)$ a side-effect-free read-time schema upcasting function, and $\delta(\cdot,\cdot)$ a pure-function state transition rule. The materialized state at step $k$ and the snapshot equivalence invariant are:

$$
S_k = \delta\bigl(S_{k-1},\, \upsilon(e_k)\bigr), \qquad
\forall m \in \{0, 1, \dots, n\}:\;
\mathrm{reduce}\bigl(S_m,\, [e_{m+1}, \dots, e_n]\bigr) \equiv \mathrm{reduce}\bigl(S_0,\, [e_1, \dots, e_n]\bigr).
\tag{23.1}
$$

The equivalence relation $\equiv$ in Eq. (23.1) compares core business state (current status name, applied sequence number, completed turns, pending intents set, committed effects set, approval status, and seen event IDs) and excludes purely diagnostic counters tied to the loading path (such as how many `event-v1` upcasts occurred during a given replay). As long as this invariant holds, the system can discard and rebuild snapshots at any time, or resume from any valid checkpoint, without introducing path-dependent state drift.

Temporal's determinism constraint governs the command sequence generated during replay [2](#ref-23-2). This chapter enforces a stricter pure-function requirement: inside $\delta$, code must never read the system wall clock, generate random numbers or UUIDs, iterate over unordered hash maps to produce runtime-dependent output, or issue any network or tool call. Every nondeterministic outcome—external ticket numbers, approver identifiers, tool failure reasons, and server timestamps—must be generated during the first live execution and frozen into the event payload. Regardless of how many times history is replayed across process restarts, client reconnections, or offline regression runs, the reducer consumes only immutable payloads to derive in-memory state, structurally preventing valid replay from re-triggering external side effects.

### 23.3.2 Command idempotency and same-key, different-payload conflict detection

Deterministic reduction guarantees that replaying events never re-invokes tools, yet a client reconnecting after a dropped connection resubmits a pending command that has not yet become an event. Without ingress idempotency checks, the same expense submission is accepted twice and appends two distinct pairs of write events; faithfully replaying the log still yields two tickets.

Let a client submit command $(\mathrm{cmd}, h)$, where $\mathrm{cmd}$ is `command_id` and $h = \mathrm{digest}(\mathrm{payload})$ is the cryptographic digest of the canonically serialized payload; let $R$ be the server's persisted command-receipt ledger and $\mathcal{T}=\{\mathrm{completed}, \mathrm{cancelled}, \mathrm{failed}\}$ be the set of terminal states. The server ingress adjudication rule must satisfy:

$$
\mathrm{Handle}(\mathrm{cmd}, h, S) =
\begin{cases}
\mathrm{ReplayReceipt}(R[\mathrm{cmd}]), & \mathrm{cmd} \in R \;\land\; R[\mathrm{cmd}].h = h, \\
\mathrm{RejectConflict}, & \mathrm{cmd} \in R \;\land\; R[\mathrm{cmd}].h \neq h, \\
\mathrm{RejectTerminal}, & \mathrm{cmd} \notin R \;\land\; S.\mathrm{status} \in \mathcal{T}, \\
\mathrm{CommitAndRecord}(\mathrm{cmd}, h), & \text{otherwise}.
\end{cases}
\tag{23.2}
$$

The evaluation order of the four branches in Eq. (23.2) carries distinct semantic meaning. First check $\mathrm{cmd} \in R$: if the command was previously persisted and the retry payload digest matches the stored record exactly, the server returns the original receipt idempotently even if the session has since entered a terminal state, letting the disconnected client confirm the result cleanly. If the command key matches while the payload digest differs, the client has erroneously reused an old idempotency key to submit new parameters, and the server must raise an explicit conflict error instead of silently returning the old ticket or overwriting state (see [Appendix C](../appendix_c_schemas.md) on mandatory same-identity, different-content checks). Only for a previously unseen command does the server check whether the session has entered $\mathcal{T}$; once terminal, any new write command is rejected with `terminal_session`.

**Example 23.1. Event-by-event trace of approval pause, disconnect resend, and same-key, different-payload conflict.** Consider the intercity travel reimbursement session `S23-02-approval` (reimbursement amount CNY 480):

1. The server appends `seq=1` (`session_created`) and `seq=2` (`turn_started`, `t1`), transitioning status from `created` to `running`.
2. Because the amount exceeds the automatic approval threshold, the server appends `seq=3` (`approval_requested`, `apr-201`), transitions to `paused`, writes snapshot $S_3$ (`last_sequence=3`, `approval_pending=true`), and releases compute resources.
3. Hours later, supervisor `mgr-01` approves the request; the server loads $S_3$ and appends `seq=4` (`approval_granted`, `t2`), restoring status to `running`.
4. The client submits write command `cmd-5` (`op-s2-1`, payload digest `h = sha256:bbb2`). The server first appends `seq=5` (`tool_intent_recorded`), calls the external ticketing service to create `TK-1001`, then appends `seq=6` (`tool_effect_committed`), persisting receipt `R[cmd-5] = (seq=6, h=sha256:bbb2)` and snapshot $S_6$.
5. If the connection drops before the receipt returns and the client resends the same `cmd-5` with `sha256:bbb2`, the first branch of Eq. (23.2) matches; the server returns the stored receipt directly, and external ticketing invocations remain at 1.
6. If the client changes the amount to CNY 680 (producing a new digest $h' \neq h$) and erroneously reuses `cmd-5`, the second branch matches; the server rejects the request immediately with an error, preventing the CNY 480 ticket from being returned as a success receipt for the CNY 680 request.
7. After `seq=7` (`turn_completed`) and `seq=8` (`session_completed`) move the session into a terminal state, a delayed network packet carrying a new write command `cmd-late-99` hits the third branch; the server rejects it with `terminal_session`, leaving the external ticket unique.

### 23.3.3 Read-time schema upcasting and a minimal runnable reducer

Long-lived systems inevitably undergo event-format evolution. In this chapter's cross-version scenario, `event-v1` omits the three trace fields (`command_id`, `correlation_id`, `causation_id`) and uses the legacy field name `ticket_ref` in ticket-commit payloads; upgrading to `event-v2` adds those trace fields to the standard envelope and renames the ticket identifier to `ticket_id`. Rewriting historical event tables in place breaks immutable audit trails and hash verification, whereas scattering `if version == "event-v1"` branches throughout the reducer quickly bloats state-transition logic.

Event-sourced systems can convert legacy records during deserialization using a schema upcaster while keeping the original records untouched [8](#ref-23-8). This chapter requires the conversion to be free of external side effects: raw events on disk stay byte-for-byte unchanged, the read path deterministically maps `event-v1` to `event-v2` (filling default nullable fields and renaming `ticket_ref` to `ticket_id`), and the reducer itself targets only the latest schema. Encountering an unregistered major version raises an exception immediately rather than silently ignoring the event.

Listing 23.1 provides a self-contained minimal implementation covering state-machine guards, read-time schema upcasting, deterministic reduction, incremental replay from snapshots, and the command idempotency and same-key, different-payload conflict checks from Eq. (23.2).

```python
from copy import deepcopy
import hashlib
import json

ALLOWED = {
    "created": {"turn_started": "running", "session_cancelled": "cancelled", "session_failed": "failed"},
    "running": {
        "turn_started": "running", "tool_intent_recorded": "running", "tool_effect_committed": "running",
        "approval_requested": "paused", "session_paused": "paused", "turn_completed": "running",
        "session_completed": "completed", "session_cancelled": "cancelled", "session_failed": "failed",
    },
    "paused": {
        "approval_granted": "running", "session_resumed": "running",
        "session_cancelled": "cancelled", "session_failed": "failed",
    },
    "completed": {}, "cancelled": {}, "failed": {},
}
TERMINAL = {"completed", "cancelled", "failed"}

class StateTransitionError(ValueError):
    pass

class IdempotencyConflictError(ValueError):
    pass

def payload_digest(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

def upcast_event(raw_event: dict) -> dict:
    ev = deepcopy(raw_event)
    version = ev.get("schema_version")
    if version == "event-v1":
        ev["schema_version"] = "event-v2"
        ev.setdefault("command_id", None)
        ev.setdefault("correlation_id", ev["session_id"])
        ev.setdefault("causation_id", None)
        if "ticket_ref" in ev["payload"] and "ticket_id" not in ev["payload"]:
            ev["payload"]["ticket_id"] = ev["payload"].pop("ticket_ref")
        return ev
    if version == "event-v2":
        return ev
    raise ValueError(f"unsupported schema_version: {version}")

def initial_state(session_id: str) -> dict:
    return {
        "session_id": session_id, "status": "created", "last_sequence": 0,
        "pending_intents": {}, "committed_effects": {}, "seen_event_ids": [],
    }

def apply_event(state: dict, raw_event: dict) -> dict:
    ev = upcast_event(raw_event)
    dedup_key = f"{ev.get('producer', 'session-authority')}:{ev['event_id']}"
    if dedup_key in state["seen_event_ids"] or ev["sequence"] <= state["last_sequence"]:
        return state
    if ev["sequence"] != state["last_sequence"] + 1:
        raise ValueError(f"sequence gap: expected {state['last_sequence'] + 1}, got {ev['sequence']}")
    nxt = deepcopy(state)
    etype, payload = ev["event_type"], ev["payload"]
    if etype == "session_created":
        if state["last_sequence"] != 0:
            raise StateTransitionError("duplicate session_created")
        nxt["status"] = "created"
    else:
        if etype not in ALLOWED[state["status"]]:
            raise StateTransitionError(f"forbidden transition: {state['status']} + {etype}")
        nxt["status"] = ALLOWED[state["status"]][etype]
    if etype == "tool_intent_recorded":
        nxt["pending_intents"][payload["operation_id"]] = payload["tool"]
    elif etype == "tool_effect_committed":
        op_id = payload["operation_id"]
        nxt["pending_intents"].pop(op_id, None)
        nxt["committed_effects"][op_id] = payload["ticket_id"]
    nxt["last_sequence"] = ev["sequence"]
    nxt["seen_event_ids"].append(dedup_key)
    return nxt

def replay_from_snapshot(session_id: str, events: list[dict], snapshot: dict | None = None) -> dict:
    state = deepcopy(snapshot) if snapshot is not None else initial_state(session_id)
    tail = sorted((e for e in events if e["sequence"] > state["last_sequence"]), key=lambda e: e["sequence"])
    for ev in tail:
        state = apply_event(state, ev)
    return state

def check_command(
    receipts: dict[str, tuple[str, dict]], status: str, command_id: str, payload: dict
) -> dict | None:
    digest = payload_digest(payload)
    if command_id in receipts:
        saved_digest, receipt = receipts[command_id]
        if saved_digest != digest:
            raise IdempotencyConflictError(f"payload mismatch for {command_id}")
        return {"deduplicated": True, **receipt}
    if status in TERMINAL:
        return {"deduplicated": False, "accepted": False, "reason": "terminal_session"}
    return None

def demonstrate() -> None:
    sid = "S23-demo"
    events = [
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e1", "sequence": 1, "event_type": "session_created", "payload": {}},
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e2", "sequence": 2, "event_type": "turn_started", "payload": {}},
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e3", "sequence": 3, "event_type": "tool_intent_recorded", "payload": {"operation_id": "op-1", "tool": "create_ticket"}},
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e4", "sequence": 4, "event_type": "tool_effect_committed", "payload": {"operation_id": "op-1", "ticket_ref": "TK-1001"}},
        {"schema_version": "event-v2", "session_id": sid, "event_id": "e5", "sequence": 5, "event_type": "session_completed", "payload": {"verified": True}},
    ]
    snap3 = replay_from_snapshot(sid, events[:3])
    full_state, tail_state = replay_from_snapshot(sid, events), replay_from_snapshot(sid, events, snap3)
    assert full_state == tail_state
    assert full_state["committed_effects"] == {"op-1": "TK-1001"} and not full_state["pending_intents"]
    assert "ticket_ref" in events[3]["payload"]

    receipts = {"cmd-3": (payload_digest({"op": "op-1", "amount": 250}), {"accepted": True, "ticket_id": "TK-1001"})}
    assert check_command(receipts, "running", "cmd-3", {"op": "op-1", "amount": 250})["deduplicated"] is True
    assert check_command(receipts, "completed", "cmd-late", {"op": "op-2"})["reason"] == "terminal_session"
    for call, exc in (
        (lambda: check_command(receipts, "running", "cmd-3", {"op": "op-1", "amount": 480}), IdempotencyConflictError),
        (lambda: apply_event(full_state, {"schema_version": "event-v2", "session_id": sid, "event_id": "e6", "sequence": 6, "event_type": "turn_started", "payload": {}}), StateTransitionError),
    ):
        try:
            call()
            raise AssertionError(f"expected {exc.__name__}")
        except exc:
            pass

if __name__ == "__main__":
    demonstrate()
```

*Listing 23.1 Minimal deterministic session reducer, read-time upcasting, command idempotency conflict detection, and incremental replay from snapshots. Implemented with the Python 3.11+ standard library; assertions verify snapshot equivalence, raw-log immutability, rejection of same-key, different-payload commands, and blocking of forbidden terminal-state transitions.*

Listing 23.1 consolidates four core invariants into pure in-memory functions: full replay and incremental replay from `snap3` produce identical outputs; the legacy field `ticket_ref` in raw `events[3]` is never mutated in place; resending `cmd-3` with the original payload hits the idempotent receipt, whereas resending it with a changed amount raises `IdempotencyConflictError`; and once the session enters `completed`, a late write command returns `terminal_session` while injecting `turn_started` triggers `StateTransitionError`.

The engineering boundaries left outside this minimal implementation must also be stated explicitly: `apply_event` and `check_command` run in single-process memory without a transactional durable log, concurrent write locks, or cross-process leases, and they do not simulate the half-committed recovery path in which an external ticket was created before a crash prevented persisting the local commit event. Production systems must place the command-receipt table and event append inside the same database transaction and, whenever leftover `pending_intents` are detected, query the external service by `operation_id` to verify the actual commit status first.

## 23.4 Client reconnection reconciliation and snapshot-interval trade-offs

### 23.4.1 Monotonic sequence progression and gap-buffering rules

Real network channels naturally experience retransmissions, dropped-packet gaps, and out-of-order arrivals. If a client updates its display immediately upon receiving an event that skips earlier sequence numbers, it can miss intermediate approval or commit facts and raise spurious state-machine exceptions because prior transitions have not been applied. If a reconnecting client overwrites a higher-watermark in-memory view with a stale local or remote snapshot, the interface regresses in time and can induce the user to submit again.

A reliable client reconciler enforces server authority and maintains a pair $(S, B)$, where $S$ is the local materialized state up to contiguous sequence number $S.\mathrm{seq}$ and $B$ is an out-of-order staging buffer indexed by `sequence`. Upon receiving an event $e$, the reconciler applies the following rule:

$$
\mathrm{Action}(e, S, B) =
\begin{cases}
\mathrm{IgnoreDup}, & e.\mathrm{seq} \le S.\mathrm{seq} \;\lor\; e.\mathrm{id} \in S.\mathrm{seen}, \\
\mathrm{ApplyAndDrain}\bigl(\delta(S, \upsilon(e)),\, B\bigr), & e.\mathrm{seq} = S.\mathrm{seq} + 1, \\
\mathrm{Buffer}(B \cup \{e\}) \;\land\; \mathrm{Backfill}(S.\mathrm{seq}), & e.\mathrm{seq} > S.\mathrm{seq} + 1.
\end{cases}
\tag{23.3}
$$

Here $\mathrm{ApplyAndDrain}$ applies $e$ and then repeatedly checks whether $S.\mathrm{seq}+1$ is already waiting in buffer $B$, popping and reducing consecutive entries until the next boundary is reached; $\mathrm{Backfill}(S.\mathrm{seq})$ requests the missing range strictly greater than $S.\mathrm{seq}$ from the authoritative server. Snapshot loading enforces a monotonic watermark guard: a candidate snapshot may replace the local view only when $S_{\mathrm{snap}}.\mathrm{seq} \ge S.\mathrm{seq}$, and replacement immediately issues $\mathrm{Backfill}(S_{\mathrm{snap}}.\mathrm{seq})$ to catch up on trailing increments. Figure 23.2 shows the complete sequence coordinating disconnect resends, idempotent deduplication, stale-snapshot loading, and gap backfill.

![Reconnection reconciliation timeline showing disconnect resend deduplication, stale snapshot load, authoritative gap backfill, and deterministic convergence](../../images/ch23/fig-23-02-snapshot-replay-reconnect-en.svg)

<a id="fig-23-2"></a>

**Fig. 23.2** Reconnection reconciliation sequence combining snapshots with incremental event replay. Resending the same command after disconnect hits the server idempotency ledger, avoiding duplicate external ticket creation; loading a stale snapshot on reconnect requests authoritative gap backfill by sequence number and converges via the deterministic reducer to a consistent terminal state

In deployment, the out-of-order buffer $B$ should also carry a capacity bound (for example, staging at most a few dozen pending frames or enforcing a wait deadline): when a long disconnection creates a wide gap, clearing $B$ and fetching the latest snapshot plus trailing increments from the server keeps client memory bounded more effectively than accumulating pushed frames. Table 23.3 summarizes the observable signals and decision rules for six classes of reconnection and delivery anomalies.

<a id="tab-23-3"></a>

**Table 23.3** Decision matrix for client reconnection and delivery-anomaly reconciliation

| Anomaly | Observable signal | Client and server decision rule | Resulting state and safety guarantee |
| --- | --- | --- | --- |
| Duplicate command resend | Same `command_id` arrives at the server again | When a persisted receipt exists, verify the payload digest and reuse the original receipt; reject on digest conflict | No duplicate tool invocation in the local fixture; production writes also rely on external idempotency keys or lookup by `operation_id` |
| Duplicate event delivery | Arriving sequence is at most `last_sequence`, or `(producer, event_id)` has already been seen | Client discards idempotently by `(producer, event_id)` and increments the duplicate-ignored counter | Local materialized state stays unchanged, and same-ID events from distinct producers are not conflated |
| Sequence gap | Arriving sequence exceeds `last_sequence + 1` | Forbid skipping ahead; stage in `buffer` and immediately request backfill from the authoritative server | Once missing sequence numbers arrive, drain the buffer in strict order |
| Out-of-order arrival | Higher sequence number arrives before earlier events | Automatically stage in the gap buffer and reduce contiguously once predecessors arrive | Eliminates spurious state-machine exceptions caused by reordering |
| Stale snapshot overwrite | Candidate snapshot sequence is less than current state sequence | Reject regression to a lower watermark; if snapshot watermark is at least current state, load and immediately fetch tail events | Eliminates UI time regression that could trigger duplicate submissions |
| Legacy schema upcasting | Backfill or replay stream contains `event-v1` records | Transform losslessly into `event-v2` at the read entry via a deterministic upcaster while leaving the raw log unchanged | Cross-version snapshots and new tail events converge consistently |

### 23.4.2 Trade-offs among snapshot interval, write amplification, and recovery latency

Denser snapshots are not always better. Suppose a session accumulates $N$ events with mean event size $b_e$, mean serialized snapshot size $b_s$, snapshot load time $t_s$, and per-event upcasting plus reduction time $t_r$. If a snapshot is persisted at a fixed stride of every $K$ events ($1 \le K \le N$) and all historical snapshots are retained, cumulative storage consumption, worst-case recovery time, and expected recovery time under uniformly distributed failure positions are approximately:

$$
\mathrm{Bytes}(N, K) = N b_e + \left\lfloor \frac{N}{K} \right\rfloor b_s,
\qquad
T_{\mathrm{rec}}^{\max}(K) = t_s + (K - 1)\, t_r,
\qquad
\mathbb{E}[T_{\mathrm{rec}}(K)] \approx t_s + \frac{K - 1}{2}\, t_r.
\tag{23.4}
$$

Equation (23.4) captures two complementary constraints: shortening $K$ reduces tail-replay latency linearly while increasing snapshot write volume in proportion to $1/K$; once tail-replay time $(K-1)t_r$ is already well below snapshot load time $t_s$, taking snapshots more frequently barely reduces recovery latency while substantially amplifying write I/O. Even when online storage prunes older snapshots to hold resident snapshot space at $O(b_s)$, amortized snapshot write amplification per event stays proportional to $b_s / K$.

**Example 23.2. Snapshot-interval sizing for a long-running session.** Suppose a long-running research and approval session ultimately produces $N=1{,}000$ events, with mean event size $b_e=1\,\mathrm{KB}$, materialized state snapshot size $b_s=40\,\mathrm{KB}$, snapshot read and deserialization time $t_s=12\,\mathrm{ms}$, and per-event upcasting plus reduction time $t_r=0.4\,\mathrm{ms}$. Compare three settings:

- **No snapshots (full replay)**: storage consists solely of the $1{,}000\,\mathrm{KB}$ event log, but every cold recovery must replay all 1,000 events, taking $1{,}000 \times 0.4 = 400\,\mathrm{ms}$.
- **High-frequency snapshots ($K=5$)**: produces $\lfloor 1000/5 \rfloor = 200$ snapshots totaling $8{,}000\,\mathrm{KB}$ of snapshot writes and $9{,}000\,\mathrm{KB}$ overall (9 times the event log); worst-case recovery is $12 + 4 \times 0.4 = 13.6\,\mathrm{ms}$ and expected recovery is about $12.8\,\mathrm{ms}$. Most of the time is already spent in $t_s$, so frequent writes offer little gain.
- **Balanced snapshots ($K=50$)**: produces 20 snapshots totaling $800\,\mathrm{KB}$ of snapshot writes and $1{,}800\,\mathrm{KB}$ overall (1.8 times the log); worst-case recovery is $12 + 49 \times 0.4 = 31.6\,\mathrm{ms}$ and expected recovery is about $21.8\,\mathrm{ms}$, cutting recovery time by more than an order of magnitude relative to full replay while keeping write amplification bounded.

In deployed services, fixed-stride persistence at interval $K$ is typically paired with **event-driven checkpoints**: writing a snapshot immediately whenever a session enters a long pause through `approval_requested` or `session_paused`, or right after committing a high-value external side effect, so recovery hours later starts close to cost $t_s$.

## 23.5 Controlled experiment: replay consistency and fault recovery

### 23.5.1 Experimental design and 20 fault variants

The controlled replay-and-recovery experiment in Sect. 23.5 evaluates convergence and side-effect isolation for the event-log-plus-snapshot design in a local deterministic environment. Three complete sessions cover distinct business paths:

1. `S23-01-standard` (standard ticket creation): 5 commands generate 6 `event-v2` events (the write command splits into `tool_intent_recorded` at `seq=3` and `tool_effect_committed` at `seq=4`), snapshots are saved at sequences 3 and 6, and the session finishes with 1 external ticket `TK-1001`.
2. `S23-02-approval` (approval pause and resumption): 7 commands generate 8 `event-v2` events; at `seq=3`, `approval_requested` transitions the session to `paused` and saves a checkpoint; after approval resumes execution at `seq=4`, sequences `5`–`6` complete ticket creation and save a snapshot, producing 1 external ticket.
3. `S23-03-schema-upgrade` (cross-version upgrade): 5 commands generate 6 events—the first 4 in `event-v1` (omitting trace fields and using `ticket_ref` in the commit payload) and the last 2 in `event-v2`—testing read-time schema upcasting and cross-version replay.

Building on these three sessions, the experiment constructs 20 interruption, reconnection, and delivery-anomaly variants (`V23-01` through `V23-20`), mapped cyclically onto the three base sessions (7 variants each on `S23-01-standard` and `S23-02-approval`, and 6 on `S23-03-schema-upgrade`). Table 23.4 summarizes the fault categories.

<a id="tab-23-4"></a>

**Table 23.4** Fault categories and covered variants in the Sect. 23.5 replay-and-recovery experiment

| Fault category | Variant IDs and test scenarios | Primary mechanism verified |
| --- | --- | --- |
| Normal delivery and cold restart | `V23-01` (in-order delivery), `V23-11` (reconnect during approval pause), `V23-17` (full cold restart) | Baseline total-order reduction and pause-checkpoint recovery |
| Duplicate and late write commands | `V23-02` (disconnect resend after write), `V23-03` (same write command repeated 3 times), `V23-19` (double-flap reconnect), `V23-13` (late write command after terminal state) | Server command idempotency ledger and terminal write guard |
| Gaps, reordering, and duplicate storms | `V23-04` (drop `seq=2`), `V23-05` (drop `seq=4`), `V23-06` (reversed tail events), `V23-07` (adjacent event swap), `V23-10` (full-stream double delivery storm), `V23-16` (post-snapshot gap plus duplicates) | Client gap detection, out-of-order buffer, authoritative backfill, and event deduplication |
| Stale-snapshot recovery and regression guard | `V23-08` (resume from `seq=3` snapshot), `V23-09` (attempt to overwrite terminal state with stale snapshot), `V23-18` (cold restart from legacy-version snapshot), `V23-20` (approval-session snapshot plus tail replay) | Snapshot monotonic watermark guard and trailing incremental catch-up |
| Lifecycle and cross-version boundaries | `V23-12` (cross-version full replay), `V23-14` (post-commit cancellation preserving facts), `V23-15` (illegal terminal-state resurrection transition) | Read-time schema upcasting, cancellation semantics, and explicit state-machine forbidden table |

The experiment runs this chapter's `events_plus_snapshots` implementation alongside an executed `chat_text_only` baseline (`NaiveChatTextBaseline`, which omits the command idempotency ledger, authoritative sequence numbers and gap backfill, snapshot watermark guards, `event-v1` read-time upcasting, and terminal-state guards). For `events_plus_snapshots`, every variant exercises the authoritative server, deterministic reducer, schema upcaster, and client reconciler end to end and checks four independent acceptance criteria: exact agreement on core state fields (excluding the `schema_migrations` counter) across the client-reconciled final state, authoritative server final state, full replay from zero, and incremental replay from the first snapshot (`seq=3`); zero duplicate side effects in the external ticket ledger; explicit interception of illegal state transitions and post-terminal late write commands; and lossless convergence of legacy `event-v1` records without modifying the raw log. The `chat_text_only` baseline executes on the same 20 fault streams to count how many final core states match authoritative ground truth and how many duplicate tickets are actually produced.

### 23.5.2 Results: state convergence and duplicate-write verification

Table 23.5 summarizes the comparative measurements across all 20 fault variants.

<a id="tab-23-5"></a>

**Table 23.5** Controlled replay measurements across 20 interruption, reconnection, and delivery variants

| Evaluation dimension | `chat_text_only` (chat-transcript baseline) | `events_plus_snapshots` (this chapter) | Mechanism explanation |
| --- | ---: | ---: | --- |
| Variants with consistent final state (of 20) | 3 / 20 (15%) | 20 / 20 (100%) | Transcript history lacks monotonic sequence numbers, gap backfill, read-time upcasting, and snapshot watermarks |
| Duplicate writes in simulated ledger | 6 (4 variants affected) | 0 (1 ticket recorded per variant across all 20) | Command idempotency ledger and terminal write guard control local simulated calls; does not verify remote-service atomicity |
| Sequence-gap and reordering recovery (5 variants) | 0 / 5 | 5 / 5 (all detected gaps and converged) | Out-of-order events stage in buffer while authoritative server backfills missing range |
| Duplicate-event storm filtering (`V23-10`) | Unsupported | Filtered 6 duplicate deliveries; final state unchanged | Idempotent discard keyed by `(producer, event_id)` and `last_sequence` |
| Stale-snapshot catch-up and regression guard (4 variants) | Unsupported | 4 / 4 reconciled (including overwrite guard in `V23-09`) | Snapshot watermark guard rejects regression and fetches tail events |
| Cross-version `v1` to `v2` replay (6 variants) | Unsupported | 6 / 6 converged consistently (4 events upcast per variant) | Read-time schema upcaster isolates payload field differences |
| Terminal-state resurrection blocking (`V23-15`) | No guard | Intercepted by raising `StateTransitionError` | Closed terminal-state domain in explicit state machine |

The measurements illuminate how the protocol layers interact along three specific paths. First, across the 5 gap and reordering variants (`V23-04`–`V23-07` and `V23-16`), the client recorded `gaps_detected = 1` in every case and safely discarded delayed duplicate push frames after backfill caught up (filtering 3 already-applied events each in `V23-04`, `V23-05`, and `V23-07`, 4 in `V23-06`, and 1 in `V23-16`), while the full-stream double-delivery storm `V23-10` filtered all 6 duplicate events. Gap backfill and idempotent event deduplication must operate together: once authoritative backfill advances the client to the latest sequence number, delayed transport frames turn into duplicates handled by the deduplication rule.

Second, three boundary variants confirm the role of business-semantic guards. In `V23-14` (post-commit cancellation), the session receives a cancel command after `TK-1001` has been persisted; final state settles strictly at `cancelled` (8 events), `committed_effects` retains `TK-1001` intact, and the external side-effect count stays 1—consistent with Table 22.3 in [Chapter 22](ch22_orchestration_runtime.md): cancellation stops further actions and never fabricates the impression that a committed write never occurred. In `V23-13`, the delayed write command `cmd-late-99` arriving after `completed` is rejected with `terminal_session`. In `V23-15`, injecting `turn_started` into a finished session is intercepted by the explicit state machine raising `StateTransitionError`.

Third, the executed `chat_text_only` baseline maintained core state consistency in only 3 of 20 scenarios (15%)—fault-free in-order delivery (`V23-01`), in-order post-commit cancellation (`V23-14`), and clean full cold restart (`V23-17`)—and produced 6 duplicate external ticket writes across 4 resend or post-terminal write variants (`V23-02`, `V23-03`, `V23-13`, `V23-19`): the three resends in `V23-03` directly created 3 extra tickets, while `V23-02`, `V23-13`, and `V23-19` each produced 1 extra ticket.

### 23.5.3 Experimental scope and uncovered distributed boundaries

Interpreting Table 23.5 accurately requires stating both the applicable scope of this controlled experiment and the unverified boundaries:

1. **Nature of the baseline model**: Although `chat_text_only` ran across all 20 variants, it remains an offline deterministic baseline disconnected from any live large language model or production database. The 3/20 consistency result and 6 duplicate side effects demonstrate structural risks from missing architectural mechanisms rather than incident probabilities for a specific deployed service.
2. **Cyclic mapping between variants and base sessions**: The 20 variants pair cyclically with the 3 base sessions, so `event-v1`-to-`event-v2` read-time upcasting and mixed-version recovery are verified across all 6 `S23-03-schema-upgrade` variants (`V23-03`, `V23-06`, `V23-09`, `V23-12`, `V23-15`, `V23-18`, each upcasting 4 legacy events, with `V23-18` verifying legacy-snapshot plus new-tail replay). By cyclic indexing, `V23-20` maps onto the all-`event-v2` approval session and verifies snapshot-plus-tail replay on an approval workflow (`stale_snapshots_reconciled = 1`, migration count 0).
3. **Mid-write crash window and same-key, different-payload tampering**: The external ticketing service is simulated by an in-process ledger and the server idempotency table is indexed by `command_id`. The 20 variants neither inject the half-committed fault in which a remote ticket is created before a process crash prevents persisting local `tool_effect_committed` nor isolate same-key, different-payload tampering. The former requires combining external idempotency keys with startup reconciliation queries (see [Chapter 12](../part3/ch12_action_execution.md) and [Chapter 22](ch22_orchestration_runtime.md)); the latter requires enforcing payload-digest checks at ingress as specified in Eq. (23.2) and Listing 23.1.
4. **Distributed limitations of a single authoritative in-memory log**: The experiment executes inside one process over a single authoritative log and synchronous backfill channel. It does not cover write-ahead log (WAL) flush failures on disk, stale reads arising from multi-datacenter primary–replica replication lag, hot/cold archival tiering for very long histories, or coordination between immutable event logs and crypto-shredding for privacy-regulated deletion. Cross-process storage and deletion-compliance questions are examined further in [Chapter 15](../part4/ch15_long_term_memory.md), [Chapter 29](../part7/ch29_security_safety_alignment.md), [Chapter 36](../part9/ch36_reference_implementation.md), and [Chapter 38](../part9/ch38_regression_fault_injection.md).

## 23.6 Applying session state machines and event logs to deployed services

### 23.6.1 Selecting a persistence pattern by session lifetime and audit requirements

Adopting this protocol in a deployed service does not require deploying the heaviest distributed event platform for every workload. Architectural selection should first answer three questions: do sessions span process restarts and multi-hour human waits, does the workflow perform irreversible external writes, and do compliance or regression evaluations require full timeline replay? Table 23.6 compares five common persistence patterns and their operating conditions.

<a id="tab-23-6"></a>

**Table 23.6** Session persistence and checkpoint patterns and their conditions

| Persistence pattern | Suitable session workload | Core mechanisms and costs to bear |
| --- | --- | --- |
| In-memory state + conversation history cache | Sub-minute read-only Q&A where recomputation after page refresh is acceptable | Simplest to implement, but process restart loses progress; unsuitable for external writes |
| Relational current-state table + idempotency receipt table | Single-step or shallow tool writes without full timeline replay requirements | Uses row locks and unique indexes to prevent duplicate submission, but cannot easily audit intermediate states or replay regressions |
| Relational append-only event table + periodic snapshots | Small-to-medium-scale long sessions, human-approval pauses, and strong audit replay | Enforces unique primary key on `(session_id, sequence)` and commits receipts and events in one transaction; requires snapshot pruning and schema upcasting |
| Durable workflow or checkpoint engine | Complex multi-branch orchestration, multi-day approvals, and timer wakeups | Examples include Temporal deterministic history replay [2](#ref-23-2) and LangGraph thread checkpoints [3](#ref-23-3); must honor engine determinism and version-routing rules |
| Partitioned log stream + independent materialized projections | High-throughput multi-tenant workloads, multiple read views, and long-term hot/cold archiving | Strong read/write scaling separation, but introduces eventual-consistency read lag, cross-region replication, and archive-index operational costs |

For most enterprise agent services, a relational append-only event table paired with periodic snapshots is the most practical starting pattern. Deployment relies on three database disciplines: first, enforce a unique constraint on `(session_id, sequence)` on the event table so atomic database conflict detection prevents forked double writes, paired with the execution generations in [Chapter 22](ch22_orchestration_runtime.md) to reject writes from stale workers; second, commit the `(session_id, command_id, payload_digest, receipt)` idempotency receipt table and event append inside the same local transaction to avoid a window in which an event is written without its receipt; third, when privacy regulations require deleting a specific user's data, apply **crypto-shredding**—encrypting payload fields that contain personal sensitive information under a subject-specific key before appending immutable events and destroying that key upon a deletion request so the sensitive data become unrecoverable without breaking sequence continuity or structural audit chains (see [Chapter 15](../part4/ch15_long_term_memory.md) and [Chapter 29](../part7/ch29_security_safety_alignment.md) for security and deletion-propagation boundaries).

From a book-wide integration perspective, this chapter's event and state-machine protocol forms a central handoff in [Appendix C](../appendix_c_schemas.md): upstream, it inherits `Event` semantics from [Chapter 3](../part1/ch03_agent_architecture.md), business state fields from [Chapter 14](../part4/ch14_state_working_memory_context.md), and multi-agent message correlation from [Chapter 19](../part5/ch19_multi_agent_communication.md); downstream, it supplies the durable state contract for [Chapter 22](ch22_orchestration_runtime.md), defines `session_id` and `turn_id` scopes for [Chapter 24](ch24_streaming_interrupts.md), and is validated in the cross-process reference implementation of [Chapter 36](../part9/ch36_reference_implementation.md) and trajectory-replay regression tests of [Chapter 38](../part9/ch38_regression_fault_injection.md).

### 23.6.2 Deriving recovery verification scenarios from reliability objectives

Pre-release acceptance should go beyond verifying clear network paths and map every state-consistency commitment onto an independently testable fault input and verification observable. Table 23.7 lists five foundational verification scenarios.

<a id="tab-23-7"></a>

**Table 23.7** Session reliability objectives, design mechanisms, and verification inputs

| Service reliability objective | Core design mechanism | Fault input to inject | Primary observables to verify |
| --- | --- | --- | --- |
| Control duplicate external writes after disconnect resends | Server `command_id` idempotency ledger and external `operation_id` lookup | Drop the receipt after write commit; client resends the same command 2–3 times | Actual record count at external service, server deduplication count, and consistency with original receipt |
| Prevent silent wrong writes from misusing an idempotency key | Same-key, different-payload digest check from Eq. (23.2) | Reuse a committed `command_id` while modifying key business parameters | Conflict rejection error code, unchanged external record, and audit alert entry |
| Client convergence under gaps and out-of-order arrivals | Monotonic sequence progression, bounded out-of-order buffer, and authoritative backfill | Drop intermediate sequences, reverse tail event order, and double-replay the push stream | `gaps_detected`, `duplicates_ignored`, and final state digest |
| Side-effect-free recovery after crash restart and schema upgrade | Read-time schema upcasting, deterministic reduction, and snapshot-plus-tail replay | Cold-restart from a legacy-version snapshot, catch up with new-version tail events, and monitor tool stubs | Zero secondary external tool invocations; core state fields match between snapshot replay and full replay |
| Closed terminal states and fact retention after cancellation | Explicit state-machine forbidden table and two-phase write events | Cancel after `tool_effect_committed`; inject a new write command or restart event after `completed` | Final state is strictly `cancelled` while retaining ticket receipt; illegal transitions and late writes are rejected |

In continuous integration, whenever event payloads undergo a version upgrade, anonymized real trajectories from prior versions should enter the regression suite to verify that full replay and incremental replay from every snapshot watermark match identically, preventing a code change from silently breaking the equivalence invariant in Eq. (23.1).

### 23.6.3 Locating state-inconsistency faults from operational signals

When production exhibits a stalled interface, duplicate tickets, or recovery errors, HTTP status codes alone rarely isolate the root cause. Service observability logs should correlate five dimensions—`session_id`, `turn_id`, `command_id`, `sequence`, and `schema_version`—and diagnose layer by layer using the signal combinations in Table 23.8.

<a id="tab-23-8"></a>

**Table 23.8** Common operational signal combinations and diagnostic paths for session-state anomalies

| Observed operational signal combination | Root-cause hypothesis to verify first | Further evidence to collect |
| --- | --- | --- |
| Duplicate tickets appear in the external system while the event log records only 1 `tool_effect_committed` | Retry after a mid-write crash did not query by `operation_id` first, or the client generated a fresh `command_id` on resend | External ticket creation timestamps, client request `command_id` list, and leftover `pending_intents` records |
| Frequent ingress idempotency-conflict errors (same key, different payload) | Frontend retry logic failed to refresh `command_id` after user parameter edits, or a proxy cache erroneously reused request headers | Payload digests before and after conflict, client request build version, and UI interaction logs |
| Client gap-backfill rate spikes and out-of-order buffer frequently hits capacity | Multi-replica read lag on the server causes pushes to trail the primary store, or push-channel partition routing is unbalanced | Primary–replica lag, push event ordering, backfill gap span, and snapshot reload counts |
| Offline audit finds state-digest mismatch between incremental snapshot replay and full replay | Nondeterministic operation accidentally entered the reducer (clock, random values, unordered iteration), or snapshot serialization omitted fields | Sequence-by-sequence diff to locate divergence `sequence`, triggering event payload, and corresponding code version |
| Resuming after hours in approval pause raises `StateTransitionError` or unsupported-version errors | Rolling deployment during the pause altered the state-machine transition table or removed a legacy read-time upcasting path | Paused snapshot `schema_version`, deployment release records, and version boundary in the event stream |

Every explanation in Table 23.8 must be confirmed against specific event traces rather than scaling capacity blindly or resetting sessions on a single metric. Grounding diagnosis in four explicit layers—command ingress, event ordering, reduction logic, and external reconciliation—ensures remediation preserves existing audit evidence.

A replay can reconstruct the session state “creation requested, confirmation not yet received.” Even when the event sequence is contiguous, that state does not prove the ticket does not exist. Recovery logic should query the business service separately after replay finishes and record the verification outcome as a new fact. Invoking write tools again while applying historical events risks mutating the very business state being observed every time a view is rebuilt.

## Chapter summary

State reliability in long-running interactive agents comes from strict separation of responsibilities: constraining lifecycle boundaries through an explicit state machine with irreversible terminal-state guards, treating an append-only event log with server-assigned monotonic sequence numbers as the single source of truth, and keeping pending commands, recorded events, materialized views, and derived snapshots cleanly separated. With a deterministic reducer free of external I/O, same-key, different-payload command idempotency checks, and a read-time schema upcaster, this chapter's implementation preserves final-state consistency across all covered variants with zero duplicate ticket entries in the in-process ledger. In production systems, guarantees over external side effects still depend on external interface idempotency, durable transaction boundaries, and outcome-reconciliation workflows.

At the client and service-deployment layers, monotonic watermark guards and gap buffering drive unreliable transports to converge on server-authoritative state, while combining fixed-stride and event-driven snapshots balances write amplification against recovery latency. The controlled experiment in Sect. 23.5 validates deterministic convergence across 20 interruption and delivery anomalies within a single authoritative log, while explicitly delineating boundaries—mid-write crash windows, cross-region replication lag, and regulated deletion—that must be addressed at the production storage layer. The next chapter, [Chapter 24](ch24_streaming_interrupts.md), shifts from cross-turn persistence to behavior within a single interaction turn, examining engineering controls for streaming token output, output generation invalidation, and real-time user interruption.

## References

<a id="ref-23-1"></a>

[1] Fowler M (2005) Event Sourcing. martinfowler.com, Dec 2005. [Technical article](https://martinfowler.com/eaaDev/EventSourcing.html). Accessed 27 Nov 2026. Foundational source for event sourcing, state replay, and snapshot reconstruction.

<a id="ref-23-2"></a>

[2] Temporal Technologies (n.d.) Deterministic Constraints and Event History Replay. Temporal Documentation. [Official documentation](https://docs.temporal.io/workflow-definition). Accessed 27 Nov 2026. Industrial practice for deterministic replay constraints and isolating nondeterministic side effects in Activities.

<a id="ref-23-3"></a>

[3] LangChain (n.d.) [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence). LangGraph documentation.

<a id="ref-23-4"></a>

[4] Anthropic (2025) Effective Harnesses for Long-Running Agents. Anthropic Engineering Blog, Nov 2025. [Technical article](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents). Accessed 27 Nov 2026. Discusses cross-session progress records and feature checklists.

<a id="ref-23-5"></a>

[5] DeepSeek-AI (2026) [DeepSeek Harness: Everything is a Plugin](https://github.com/deepseek-ai/deepseek-harness). GitHub.

<a id="ref-23-6"></a>

[6] Cloud Native Computing Foundation (2022) [CloudEvents Specification v1.0.2](https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/spec.md). Required Attributes, id and source.

<a id="ref-23-7"></a>

[7] JSON Schema (2022) [JSON Schema Validation: A Vocabulary for Structural Validation of JSON](https://json-schema.org/draft/2020-12/json-schema-validation). Draft 2020-12, §6.

<a id="ref-23-8"></a>

[8] Microsoft (n.d.) [Event Sourcing Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing). Azure Architecture Center, Issues and considerations.
