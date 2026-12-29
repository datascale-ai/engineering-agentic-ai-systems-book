# Chapter 23: Sessions, Events, and State Machines

## Abstract

Durable sessions preserve business facts across disconnects, approval delays, and restarts. This chapter compares current state, event history, and snapshots, then examines a six-state lifecycle, command deduplication, deterministic reduction, and schema evolution. Three sessions and twenty failure variants test replay, gap handling, and duplicate writes and delimit what a single log can establish about external consistency.

## Keywords

Session lifecycle · Event sourcing · Explicit state machine · Snapshots and incremental replay · Command idempotency · Schema evolution

[External action and idempotency semantics in Chapter 12](../part3/ch12_action_execution.md), [business state and working memory in Chapter 14](../part4/ch14_state_working_memory_context.md), and [the execution runtime in Chapter 22](ch22_orchestration_runtime.md) jointly constrain session recovery. [Chapter 24](ch24_streaming_interrupts.md) examines streaming and interruption within a turn.

## 23.1 Session histories and state representations

### 23.1.1 Information sufficient for the next decision

Session state compresses interaction history. Consider two histories mapped to the same state. If the same subsequent command permits different actions or requires different business outcomes, the representation has discarded a distinction the decision needs. Sufficiency depends on the questions the service must answer. A display, an authorization decision, and an audit often require different levels of historical detail.

Two applications may both display “approved” even though the payee on one changed after approval. Approval status alone cannot determine whether payment may proceed. Binding approval to the application revision and comparing it with the current revision at execution restores that distinction. Explaining who made the change and why still requires a change record.

In long-running agent sessions, this equivalence-class partition determines which distinctions the persistent state must preserve. For a single travel reimbursement, the user interface only needs to display current progress such as pending approval, ticket created, or canceled. Upon receiving a retried write command, the execution layer must distinguish among three histories: the command has not run, intent was persisted while the remote outcome remains unknown, or the ticket was confirmed as committed. The audit layer further needs to trace who approved submission, at what time, and under which policy version.

If a system collapses two histories, one canceled after ticket commitment and one canceled before any external write, into the same `cancelled` status label while discarding committed records, the interface may look identical while financial reconciliation and refund compensation fail. Similarly, retaining only the latest ticket number while dropping processed command identifiers produces correct results for ordinary reads, yet triggers duplicate ticket creation when the network resends the same submission command. Defining session-state fields should start from all legal subsequent commands and audit queries, working backward to identify which historical differences change their outputs.

### 23.1.2 Current values, event sourcing, and snapshots

Overwriting a value suits queries concerned only with the latest state. Conditional updates can reject writes based on obsolete revisions. Event sourcing makes accepted changes authoritative and derives current values from ordered history. The same history can supply a work queue and an audit view whose projections advance at different rates. A read that includes its processed position allows the caller to determine whether a recently acknowledged change is visible.

Read-position watermarks also govern read-your-writes semantics across multiple projections. When an employee submits an expense claim and receives a confirmation receipt at sequence 83, opening a work-queue view whose projection has reached only sequence 80 exposes the lag directly from the sequence gap. The client or gateway can then wait briefly for the projection to catch up or query the primary log directly rather than reporting a lost submission.

A snapshot reuses computation over a particular prefix. Suppose it covers event 80, the server has confirmed events through 83, and only 81 and 83 have reached the client since the snapshot. The highest observed position is 83, but contiguous reduction reaches only 81. Resuming from the highest observed position would skip event 82 on reconnection.

A composition law tests whether a snapshot can replace a prefix. Write $F(s,h)$ for the state obtained by applying history $h$ to state $s$. For prefix $u$ and suffix $v$, sequential reduction gives $F(s,uv)=F(F(s,u),v)$. If $C$ denotes saving and loading a snapshot, $F(C(F(s,u)),v)$ must also be business-equivalent to the left side. Storage formats may change provided subsequent legal commands encounter equivalent decision conditions.

Checking only displayed values at the instant of recovery can miss two hidden omissions. First, a snapshot might preserve the ticket number and completion status while omitting processed command identifiers or the seen-event set. With an empty suffix both displays agree, yet once a redelivered command arrives in the suffix, full history recognizes the duplicate while a snapshot missing deduplication metadata may write again (repeated events are blocked by the sequence watermark, and pure reduction never issues external writes).

Second, a snapshot taken after invoking a remote tool and before persisting confirmation might omit pending operation identifiers. After a process restart, recovery then loses the reference needed to query the external service for actual commit status. Cutting snapshots immediately before and after acknowledgment and between intent and commit, then resubmitting commands or running recovery checks, directly tests whether those fields survive persistence.

### 23.1.3 Duplicate ticket creation from disconnect resends and stale snapshots

Consider a constructed scenario. An enterprise policy research and ticketing assistant lets employees initiate a domestic travel reimbursement session for CNY 250. The business requires that when a user switches mobile networks, refreshes the browser, or reopens the session hours later while waiting for supervisor approval, the interface displays accurate current progress and the external ticketing system does not create duplicate tickets. The first version writes conversation messages to a chat-history table and periodically overwrites a JSON snapshot of the current session object; its designers assume that resending a request when the client misses a receipt, or reading the latest snapshot on reconnect, suffices to restore consistent state.

The failure occurs during a cellular handover. After the frontend sends a “create ticket” request, the server calls the external ticketing interface and creates `TK-1001`, but the network connection drops before the receipt reaches the frontend. The client times out, reconnects, and automatically resends the same request. Because the server maintains no idempotency ledger indexed by client command identifier, it treats the retry as a fresh submission, calls the ticketing interface again, and creates a duplicate ticket `TK-1002`. Shortly afterward, another service replica restores the interface from a stale snapshot that has not been refreshed; the page still shows “Not yet submitted,” prompting the employee to submit manually a third time.

Placing the client request timeline beside server-confirmed business facts exposes three structural gaps. First, the system conflates client intent to act with durable facts already confirmed by the server, leaving resent requests without a basis for deduplication or receipt reuse. Second, snapshots are not bound to a monotonically increasing authoritative sequence number assigned by the server, so recipients cannot tell whether a snapshot leads or lags the latest events. Third, session progress is inferred from scattered boolean flags and trailing chat text, without an explicit state machine to block illegal writes during terminal states or approval pauses.

These three gaps interact, so fixing only one does not stop duplicate ticket creation. A command ledger can suppress automatic retries. If a stale display says “Not yet submitted,” however, an employee may submit again. The new command has a fresh ID and passes the ledger check. A separate uniqueness constraint on application ID, revision and operation type can identify the repeated business action. Likewise, adding authoritative sequence numbers while letting the reducer call external write interfaces during replay triggers extra writes on every crash recovery.

**Reliable recovery requires separating a replayable log of facts from discardable query views.** The corresponding architectural fix spans four boundaries: maintaining an ingress command idempotency ledger indexed by `command_id` that verifies payload digests; treating an append-only event log with server-assigned monotonically increasing sequence numbers as the single source of truth; tagging every snapshot with an exact `last_sequence` so reconnection rejects regression to older watermarks and fetches trailing incremental events; and reconstructing state through a pure-function reducer free of external I/O. The controlled experiment in Sect. 23.5 tests the convergence behavior of these boundaries under 20 interruption, gap, reordering, duplication, and cross-version faults.

### 23.1.4 Division of responsibilities and object boundaries across chapters

This book divides state-related responsibilities across three layers: [Chapter 14](../part4/ch14_state_working_memory_context.md) defines the semantics, provenance, and summary boundaries of business state fields; this chapter establishes how that state is persisted and consistently recovered through commands, events, explicit state machines, and snapshots; and [Chapter 24](ch24_streaming_interrupts.md) handles millisecond-scale streaming output and interruption cleanup within a single interaction turn. For external tool writes, uncertain outcomes after timeouts, and compensation semantics, this chapter connects directly to the action contract in [Chapter 12](../part3/ch12_action_execution.md) and the execution lifecycle in [Chapter 22](ch22_orchestration_runtime.md).

Systems differ in which artifacts they retain for recovery. Event sourcing reconstructs state from an event sequence [1](#ref-23-1). Temporal requires workflow replay to produce a command sequence consistent with recorded history, typically delegating external I/O to Activities [2](#ref-23-2). LangGraph checkpoints save thread-scoped graph state [3](#ref-23-3), with cross-process recovery depending on the backing store. Anthropic's long-running coding harness bridges multiple context windows through progress files and version-control records [4](#ref-23-4). DeepSeek Harness adopts a plugin-based organization [5](#ref-23-5).

Under this chapter's plugin interface, the replayer reads events and reconstructs state without invoking external write interfaces. Pure data reduction carries different upgrade constraints from command-replay workflow engines: workflow code upgrades must preserve compatibility with command sequences along historical execution paths, whereas this chapter's reducer absorbs legacy field changes through read-time schema upcasting while freezing nondeterministic external outcomes inside event payloads. When a command has been dispatched without a receipt, whether to retry still depends on the external interface's idempotency semantics and outcome-verification mechanism.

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

Relying on an `is_done` boolean flag or the final natural-language message to infer session progress introduces ambiguity during human-approval pauses, unknown tool-call outcomes, or mid-session user cancellations. This chapter defines six mutually exclusive session states partitioned into three non-terminal states and three terminal states so each phase has explicit boundaries for accepted events and resource holding.

The three non-terminal states distinguish preparation, execution, and suspension, while the uninitialized pre-creation phase sits outside these six states until `session_created` at sequence 1 initializes `created`. In `created`, the session has been registered with a bound `session_id` and initial schema version, and no execution turn has started yet.

In `running`, the session is in its executable phase with turns tracked via an active turn identifier, permitting controlled reasoning and authorized tool invocations; write operations first record an intent event and then append a commit event after remote confirmation. In `paused`, the session is suspended awaiting human approval, an external callback, or additional user input; execution slots are released under the rules of [Chapter 22](ch22_orchestration_runtime.md) and a recovery checkpoint is persisted so long waits do not hold active worker threads.

The three terminal states distinguish normal completion, deliberate stop, and abnormal termination. In `completed`, the session has ended normally after its business goal passed independent postcondition verification. In `cancelled`, the user or control plane initiated cancellation; local compute resources are released, while previously committed external side effects remain recorded in state and the event ledger rather than being erased. In `failed`, the session terminated due to an unrecoverable error, exhausted budget, or contract violation, preserving the full event chain for fault diagnosis.

Separating retryable faults from terminal `failed` is also part of the state-machine boundary. Transient network glitches, remote rate limits, or single tool timeouts stay in `running` within the bounded retry budget of [Chapter 22](ch22_orchestration_runtime.md), or move to `paused` when human intervention is configured. The coordinator appends `session_failed` only when retry or budget limits are exhausted or an unrecoverable contract violation occurs; once `failed` is recorded, remediation must open a new child session referencing the parent `session_id` rather than reactivating the failed stream.

The boundary between `paused` and `cancelled` is frequently blurred in practice. A session in `paused` awaits external approval or follow-up input; if approval times out or is denied, an explicit failure or cancellation event must transition the session into a terminal state rather than leaving it half-suspended for an expired token to wake later. If the claim amount is edited while awaiting approval, resumption must verify that `approval_granted` binds to the current claim revision, following the revision-binding discipline of [Chapter 14](../part4/ch14_state_working_memory_context.md) so a stale approval cannot authorize a modified amount.

A session in `cancelled` has closed its execution path. If a remote tool request dispatched before cancellation returns a success receipt afterward, that late confirmation must not rewrite the session to `completed`; it routes instead to an independent audit or compensation trail to handle the committed external side effect. Separating “stop further execution” from “retain confirmed external facts” keeps financial reconciliation aligned with user-facing status.

An explicit state machine both documents nominal workflows and enforces hard guards that block illegal transitions. Figure 23.1 uses solid arrows for valid event-driven transitions and red dashed arrows for four classes of forbidden transitions that the reducer rejects by raising an exception. First, jumping directly from `created` to `completed` without an execution turn and independent verification is forbidden. Second, the set of terminal states (`completed`, `cancelled`, `failed`) is closed: no finished session may reopen to `running`, and any subsequent user need must start a new session that explicitly references the parent session identifier.

Third, flipping `cancelled` into `completed` upon receiving a late tool-success report is forbidden; late facts belong only on an independent audit or compensation trail. Fourth, overwriting `failed` with `completed` without raising an error is forbidden.

![Two-section session state diagram separating Accepted events above from Rejected transitions below. In the upper section, solid transitions move a session from created to running, cycle between running and paused on approval or pause events, reach completed from running, or enter cancelled or failed from any nonterminal state. The lower section lists four forbidden dashed transitions—skipping directly from created to completed, reopening any terminal state to running, or overwriting cancelled or failed with completed.](../../images/ch23/fig-23-01-session-fsm-en.svg)

<a id="fig-23-1"></a>

**Fig. 23.1** Explicit session state machine and forbidden-transition rules. Solid arrows indicate valid event-driven state transitions, and red dashed arrows indicate illegal transitions rejected by the reducer; once a terminal state is established, it forms an irreversible closed domain

In concrete implementations, these rules collapse into a discrete lookup table of valid transitions. Specifically, `created` accepts only `turn_started`, `session_cancelled`, and `session_failed`; `running` accepts in-turn events `turn_started`, `tool_intent_recorded`, `tool_effect_committed`, and `turn_completed`, transitions to `paused` via `approval_requested` or `session_paused`, or terminates via the three terminal events; `paused` transitions back to `running` only via `approval_granted` or `session_resumed`, or terminates via cancellation or failure events; and all three terminal states have an empty set of outgoing transitions.

### 23.2.2 Common event protocol and identifier responsibilities

Reconnection and recovery faults frequently arise from conflating identifiers. Writing a post-reconnect connection identifier into `session_id` fragments historical logs, and treating client local timestamps as event order breaks state-machine preconditions under device clock skew. The `event-v2` event envelope defined in this chapter enforces structural constraints with JSON Schema Draft 2020-12 [7](#ref-23-7) and follows CloudEvents 1.0.2 conventions for event uniqueness and producer namespaces [6](#ref-23-6); its cross-chapter field mappings are registered in [Appendix C](../appendix_c_schemas.md).

The complete event envelope specifies 9 required fields (`schema_version`, `session_id`, `turn_id`, `event_id`, `sequence`, `event_type`, `occurred_at_ms`, `producer`, `payload`) and 3 nullable correlation fields (`command_id`, `correlation_id`, `causation_id`), and schema validation rejects undeclared additional properties so implicit fields cannot enter production paths unreviewed. Table 23.2 summarizes the authoritative generators and misuse boundaries for core identifier and timestamp fields.

<a id="tab-23-2"></a>

**Table 23.2** Common session event field specification (`event-v2`, aligned with Appendix C)

| Field | Type and constraints | Authoritative generator | Core responsibility | Misuse boundary |
| --- | --- | --- | --- | --- |
| `session_id` | Non-empty string, max length 128 | Session ingress service | Identifies the complete durable session and its independent event-stream partition | Must not be regenerated on disconnect, reconnect, or process restart |
| `turn_id` | Non-empty string, max length 128 | Session coordinator | Identifies a single user–agent interaction turn within the session | Does not replace `session_id`; distinct from `generation_id` in [Chapter 24](ch24_streaming_interrupts.md) |
| `event_id` | Non-empty string, max length 128 | Event producer | Uniquely identifies a single fact within the `producer` namespace [6](#ref-23-6) | Remains unchanged when redelivering the same event; never reused across distinct facts |
| `sequence` | Positive integer, incrementing from 1 | Authoritative event store | Strict contiguous total order within a session; governs reduction and backfill watermarks | Never assigned by client clocks or concurrent worker threads |
| `schema_version` | `event-v1` or `event-v2` | Event producer | Explicitly declares event payload version for routing to the read-time upcaster | Unknown major versions must never be ignored without error or filled with guessed values |
| `command_id` | Nullable string | Client or trigger source | Identifies the command triggering this event to support server-side receipt deduplication | Commands represent pending intent and cannot substitute for durable `event_id` |
| `occurred_at_ms` | Nonnegative integer (ms) | Authoritative server clock | Audit timeline, approval timeouts, and phase-duration observation | Never used as the sole ordering criterion for distributed state |
| `causation_id` / `correlation_id` | Nullable string | Authoritative server | Links the direct antecedent event and end-to-end trace context | For diagnostics and audit correlation only; never constitutes tool-execution authorization |

Misusing any identifier across boundaries creates a specific recovery failure. Treating a fresh reconnect ID as `session_id` splits approval and ticketing events into separate streams and leaves the reconnected page blank. Ordering by `occurred_at_ms` instead of monotonic `sequence` allows tens of milliseconds of clock skew between replicas to place `approval_granted` ahead of `approval_requested`, triggering spurious transition errors. Treating `command_id` as the unique event key causes primary-key collisions whenever one write command emits both an intent event and a commit event.

The protocol distinguishes 12 event types. A session begins with `session_created` and ends with one of `session_completed`, `session_cancelled` or `session_failed`. A turn starts with `turn_started` and normally closes with `turn_completed`. The events `session_paused` and `session_resumed` delimit a suspension. The approval process records a request as `approval_requested` and a grant as `approval_granted`. Events outside a turn, such as creation or cancellation without an active turn, carry a nonempty session-level placeholder in `turn_id`, as required by Table 23.2.

The remaining two types distinguish a decision to write from evidence that the write took effect. Before invoking a remote tool, `tool_intent_recorded` persists the `operation_id` and payload digest. After the service confirms the effect, `tool_effect_committed` records evidence such as a `ticket_id`.

A crash between the two records leaves the outcome unknown. The external service might already have created a ticket when the process stopped. On restart the reducer reconstructs an open entry in `pending_intents`. The recovery handler queries the service by `operation_id`. A confirmed effect allows it to append the missing event. A retry requires evidence that it is safe, such as a durable idempotency guarantee for the same operation and payload.

During rolling upgrades, schema validation must coordinate with deployment order. New consumers can read older events when newly added fields are optional or populated by read-time upcasters, noting that nullable is distinct from optional.

Because strict older schemas reject undeclared additional properties, both adding new fields and renaming existing keys require deploying updated consumers and read-time upcasters before enabling producers to emit the new format. If a new producer writes an unregistered `schema_version` or event type first, an older reducer must fail closed and alert rather than skipping unknown events, because dropping an approval or commit event invalidates every subsequent state transition.

## 23.3 Deterministic reduction, command idempotency, and schema evolution

### 23.3.1 Deterministic reducer and snapshot equivalence invariant

Event sourcing requires current state to be uniquely determined by initial state and the ordered event stream [1](#ref-23-1). Let $S_0$ denote the initial state and $E_{1..n}=[e_1, e_2, \dots, e_n]$ the events of one session in contiguous authoritative sequence order. The side-effect-free function $\upsilon$ upgrades each event on read. The pure transition function $\delta$ applies the result to the preceding state. The operation $\mathrm{reduce}$ repeats these two steps over a slice of events. As in Sect. 23.1.2, $C = \mathrm{load}\circ\mathrm{save}$ denotes a snapshot round trip. The materialized state at step $k$ and the snapshot equivalence invariant are:

$$
S_k = \delta\bigl(S_{k-1},\, \upsilon(e_k)\bigr), \qquad
\forall m \in \{0, 1, \dots, n\}:\;
\mathrm{reduce}\bigl(C(S_m),\, [e_{m+1}, \dots, e_n]\bigr) \equiv \mathrm{reduce}\bigl(S_0,\, [e_1, \dots, e_n]\bigr).
\tag{23.1}
$$

The equivalence relation $\equiv$ in Eq. (23.1) expresses business-semantic equivalence across core state (current status name, applied sequence number, completed turns, pending intents set, committed effects set, approval status, and equivalent deduplication behavior for legal future commands and event redeliveries). It excludes path-dependent diagnostic counters such as `event-v1` upcast counts and does not require byte-identical internal deduplication index representations. As long as this invariant holds, the system can discard and rebuild snapshots at any time, or resume from any valid checkpoint, without introducing path-dependent state drift.

Temporal's determinism constraint governs the command sequence generated during replay [2](#ref-23-2). This chapter enforces a direct pure-function requirement: inside $\delta$, code must not read the system wall clock, generate random numbers or UUIDs, iterate over unordered hash maps to produce runtime-dependent output, or issue any network or tool call.

Many production bugs arise from hidden external dependencies rather than deliberate network calls inside a reducer. If $\delta$ reads the current wall clock while applying `approval_requested` to test whether 24 hours have elapsed, replaying the same log today yields `paused` while replaying it tomorrow yields `failed`, directly breaking Eq. (23.1).

Configuration drift breaks the equivalence invariant in the same way. Suppose a CNY 480 claim needed no approval under last month's policy, yet the reducer queries a live threshold table during replay. Once policy lowers the auto-approval cap to CNY 400 next month, full replay from zero misclassifies the completed session as missing approval while incremental replay from an old snapshot keeps `completed`, causing the two paths to diverge. Freezing the active policy version, approval threshold, and timeout decision inside event payloads during the first live execution prevents such drift.

All nondeterministic outcomes, including external ticket numbers, approver identifiers, tool failure reasons, timeout rulings, and server timestamps, must be generated during the first live execution and written into immutable events. Regardless of how many times history is replayed across process restarts, client reconnections, or offline regression runs, the reducer consumes only immutable payloads to derive in-memory state, structurally preventing valid replay from re-triggering external side effects.

### 23.3.2 Command idempotency and same-key, different-payload conflict detection

Event replay reconstructs state from existing records. Command redelivery brings a request back to the server and may trigger a new write. Even a pure reducer will faithfully reproduce the history of two tickets if the service accepted the same submission twice.

Let $c$ be the command identifier (`command_id`) and $h$ the digest of the canonical payload. After verifying access to the tenant and session, the service consults a durable receipt ledger $R$ scoped to that tenant and session. An existing entry records the payload digest $h_c$ and phase $s_c$. This model considers two phases, `pending` and `committed`. With $S$ denoting the session state and $\mathcal{T}$ the set of terminal statuses (`completed`, `cancelled`, and `failed`), the admission decision for a write command is

$$
D(c,h,S)=
\begin{cases}
\mathrm{replay}, & c\in R,\ h=h_c,\ s_c=\mathrm{committed}, \\
\mathrm{reconcile}, & c\in R,\ h=h_c,\ s_c=\mathrm{pending}, \\
\mathrm{conflict}, & c\in R,\ h\ne h_c, \\
\mathrm{reject}, & c\notin R,\ S.\mathrm{status}\in\mathcal{T}, \\
\mathrm{validate}, & \text{otherwise}.
\end{cases}
\tag{23.2}
$$

For a known command, a matching retry can recover a committed receipt even after the session ends. If work is pending, the service returns progress or reconciles the original outcome. A changed payload under the same key is a conflict, as discussed in [Appendix C](../appendix_c_schemas.md). The terminal-state check applies only to previously unseen commands.

The last branch admits the command to validation only. The server still checks session phase, approval, and business uniqueness. It must register the command and write intent atomically. If a concurrent request wins that registration, the losing request rereads the receipt and applies Eq. (23.2) again. Without this step, two callers could both observe an empty ledger entry.

A client retains the same key for retries of one logical write. A fresh key after every timeout defeats command-level deduplication. A separate business constraint can enforce uniqueness by claim ID, revision, and operation type. The parties must agree on payload canonicalization, and the ledger must retain receipts throughout the permitted retry and recovery window.

**Example 23.1. Approval, redelivery, and a changed payload.** In the companion scenario `S23-02-approval`, an employee requests reimbursement of CNY 480. Session creation and the first turn occupy sequence numbers 1 and 2. At sequence 3, `approval_requested` pauses the session. At sequence 4, `approval_granted` records the decision by supervisor `mgr-01`. Command `cmd-5` identifies the write for operation `op-s2-1`. Events 5 and 6 record the intent and the commit of ticket `TK-1001`. Events 7 and 8 close the turn and session.

Two checks matter here. The replay harness stores receipts in memory by command ID. Redelivering the same `cmd-5` retrieves the receipt. A new command after completion is rejected. Now suppose the amount changes to CNY 680 under the original key. Equation (23.2) requires a conflict. The helper `check_command` in Listing 23.1 demonstrates the digest comparison. The companion method `submit_command` looks up the key alone. Its 20 replay variants therefore do not demonstrate rejection of a changed payload or recovery of a durable receipt ledger after a process crash.

### 23.3.3 Read-time schema upcasting and a minimal runnable reducer

Long-lived systems inevitably undergo event-format evolution. In this chapter's cross-version scenario, `event-v1` omits the three trace fields (`command_id`, `correlation_id`, `causation_id`) and uses the legacy field name `ticket_ref` in ticket-commit payloads; upgrading to `event-v2` adds those trace fields to the standard envelope and renames the ticket identifier to `ticket_id`. Rewriting historical event tables in place breaks immutable audit trails and hash verification, whereas scattering version-specific branches throughout the reducer quickly bloats state-transition logic.

Event-sourced systems can convert legacy records during deserialization using a schema upcaster while keeping the original records untouched [8](#ref-23-8). This chapter requires the conversion to be free of external side effects: raw events on disk stay byte-for-byte unchanged, the read path deterministically maps `event-v1` to `event-v2` by filling default nullable fields and renaming `ticket_ref` to `ticket_id`, and the reducer itself targets only the latest schema. Encountering an unregistered major version raises an exception immediately rather than ignoring the event without notice.

Listing 23.1 provides a self-contained minimal implementation covering state-machine guards, read-time schema upcasting, deterministic reduction, incremental replay from snapshots, and the command idempotency and same-key, different-payload conflict checks from Eq. (23.2). The commentary below explains its design conditions in three parts: reduction with upcasting, incremental replay from snapshots, and command redelivery with conflict checks.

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
```

Concatenate the blocks of this listing in order, preserving indentation. The first block fixes three shared contracts: the `ALLOWED` transition whitelist leaves all three terminal states with empty maps so illegal transitions fall through to an exception; two dedicated exception classes separate state-machine violations from idempotency conflicts; and `payload_digest` canonically encodes dictionaries with sorted keys and compact separators before hashing so equivalent objects produce identical fingerprints. Deployed services should retain the full 256-bit digest (64 hexadecimal characters) to minimize collision risk.

Before reduction, old payloads move to the current schema. Mutating the original event would change the input to a second replay. The second block below implements side-effect-free read-time upcasting and empty state initialization: `upcast_event` deep-copies the input before popping `ticket_ref` so the caller's raw history stays untouched, and it raises immediately on unknown `schema_version` values rather than guessing under a rollout mismatch.

```python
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
```

The third block centers on core reduction invariants. Reduction advances only through legal contiguous transitions; calling the ticket service from replay could create a ticket on every recovery.

The producer and event ID jointly identify an event. Both fields may contain colons, so `["service:a", "7"]` and `["service", "a:7"]` must remain distinct. An array preserves that distinction when a snapshot is written to JSON and read back. The listing shows only the fields needed for reduction; the reference implementation also checks key structure when loading snapshots, and a legacy snapshot holding only concatenated strings requires reconstruction from the original event log.

Inside `apply_event`, four checks run in fixed order. First, `upcast_event` normalizes the schema. Second, any already-seen deduplication key or sequence at or below `last_sequence` returns the existing state unchanged, keeping replay idempotent. Third, any sequence other than `last_sequence + 1` raises a gap error instead of skipping ahead. Fourth, transitions validate against `ALLOWED`, with `session_created` additionally restricted to `last_sequence` equal to zero to block duplicate creation events; two-phase write events update `pending_intents` and `committed_effects`.

```python
def apply_event(state: dict, raw_event: dict) -> dict:
    ev = upcast_event(raw_event)
    dedup_key = [ev["producer"], ev["event_id"]]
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
```

The fourth block pairs incremental snapshot replay with command redelivery checks. A snapshot saves prefix computation, provided `replay_from_snapshot` deep-copies the snapshot to avoid mutating cached objects, filters for tail events above `last_sequence`, and passes them in ascending sequence order to `apply_event`. Any gap in the tail is rejected rather than skipped, and a snapshot missing `seen_event_ids` or `pending_intents` breaks equivalence and must be discarded in favor of full replay from `initial_state`.

In Eq. (23.2), the order of checks matters when delivery resumes after a disconnect. The function `check_command` looks up `receipts` before checking `TERMINAL`. While the original entry is available, a matching command and digest recover the saved receipt even after the session ends. A changed digest under the same `command_id` raises `IdempotencyConflictError`. Only an unseen command in a nonterminal session returns `None` for further validation. Losing the receipt store would also lose the distinction between a new command and a repeat.

```python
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
```

The final `demonstrate` block replays one cross-version history from an empty state and from the snapshot after event three while testing command redelivery and illegal transitions. If full and snapshot replays diverge, inspect the last sequence covered by the snapshot, check whether boundary events were duplicated or skipped in the tail, and verify that raw `ticket_ref` stayed untouched.

```python
def demonstrate() -> None:
    sid = "S23-demo"
    events = [
        {"schema_version": "event-v1", "session_id": sid, "producer": "session-authority", "event_id": "e1", "sequence": 1, "event_type": "session_created", "payload": {}},
        {"schema_version": "event-v1", "session_id": sid, "producer": "session-authority", "event_id": "e2", "sequence": 2, "event_type": "turn_started", "payload": {}},
        {"schema_version": "event-v1", "session_id": sid, "producer": "session-authority", "event_id": "e3", "sequence": 3, "event_type": "tool_intent_recorded", "payload": {"operation_id": "op-1", "tool": "create_ticket"}},
        {"schema_version": "event-v1", "session_id": sid, "producer": "session-authority", "event_id": "e4", "sequence": 4, "event_type": "tool_effect_committed", "payload": {"operation_id": "op-1", "ticket_ref": "TK-1001"}},
        {"schema_version": "event-v2", "session_id": sid, "producer": "session-authority", "event_id": "e5", "sequence": 5, "event_type": "session_completed", "payload": {"verified": True}},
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
        (lambda: apply_event(full_state, {"schema_version": "event-v2", "session_id": sid, "producer": "session-authority", "event_id": "e6", "sequence": 6, "event_type": "turn_started", "payload": {}}), StateTransitionError),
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

Listing 23.1 tests four properties in memory. Full replay and replay from `snap3` agree field by field. The original `events[3]` retains its legacy `ticket_ref`. Repeating `cmd-3` with the original payload returns a receipt, while changing the amount raises `IdempotencyConflictError`. Once the session is `completed`, a late write returns `terminal_session` and an injected `turn_started` raises `StateTransitionError`.

Tracing what breaks when any guard is omitted clarifies the design conditions in Listing 23.1. If `upcast_event` skips deep-copying and pops `ticket_ref` in place, a second in-memory replay may still execute, yet hash verification of the original event fails immediately. If `apply_event` omits the zero-sequence guard on `session_created`, a duplicate creation event in a corrupted log resets an active session back to `created`. If `check_command` checks `TERMINAL` before `receipts`, a client that disconnects right after ticket creation and retries after completion is wrongly rejected without receiving its ticket ID.

Listing 23.1 assumes that the event envelopes have already been validated. Its `apply_event` and `check_command` functions run in one process without a durable transactional log, concurrent write locks or cross-process leases. A crash after a remote ticket is created but before the local commit event is saved lies outside the example.

A production reducer first checks that `session_created` has sequence 1 and that `session_id` matches the target session. Resume and completion require the appropriate approval and acceptance conditions. A `tool_effect_committed` event must match an open entry in `pending_intents`, with no conflicting `operation_id`. Before entering the deduplication branch of Eq. (23.3), a repeated `(producer, event_id)` at a different sequence, or a different event at the same sequence, signals an integrity error. Snapshot loading also requires validation of fields and key structure. Production services must also commit command receipts and events in one database transaction and query external services by `operation_id` when leftover `pending_intents` appear.

## 23.4 Client reconnection reconciliation and snapshot-interval trade-offs

### 23.4.1 Monotonic sequence progression and gap-buffering rules

Real network channels experience retransmissions, dropped-packet gaps, and out-of-order arrivals. If a client updates its display immediately upon receiving an event that skips earlier sequence numbers, it can miss intermediate approval or commit facts and raise spurious state-machine exceptions because prior transitions have not been applied. If a reconnecting client overwrites a higher-watermark in-memory view with a stale local or remote snapshot, the interface regresses in time and can induce the user to submit again.

A reliable client reconciler enforces server authority and maintains a pair $(S, B)$, where $S$ is the local materialized state up to contiguous sequence number $S.\mathrm{seq}$ and $B$ is an out-of-order staging buffer indexed by `sequence`. Writing $k(e) = (e.\mathrm{producer}, e.\mathrm{id})$ for the producer-scoped event deduplication key, the reconciler applies the following mutually exclusive rule upon receiving an event $e$:

$$
\mathrm{Action}(e, S, B) =
\begin{cases}
\mathrm{IgnoreDup}, & e.\mathrm{seq} \le S.\mathrm{seq} \;\lor\; k(e) \in S.\mathrm{seen}, \\
\mathrm{ApplyAndDrain}\bigl(\delta(S, \upsilon(e)),\, B\bigr), & k(e) \notin S.\mathrm{seen} \;\land\; e.\mathrm{seq} = S.\mathrm{seq} + 1, \\
\mathrm{Buffer}(B \cup \{e\}) \;\land\; \mathrm{Backfill}(S.\mathrm{seq}), & k(e) \notin S.\mathrm{seen} \;\land\; e.\mathrm{seq} > S.\mathrm{seq} + 1.
\end{cases}
\tag{23.3}
$$

Here $\mathrm{ApplyAndDrain}$ applies $e$ and then repeatedly checks whether $S.\mathrm{seq}+1$ is already waiting in buffer $B$, popping and reducing consecutive entries until the next boundary is reached; $\mathrm{Backfill}(S.\mathrm{seq})$ requests the missing range above $S.\mathrm{seq}$ from the authoritative server. Snapshot loading enforces a monotonic watermark guard: a candidate snapshot may replace the local view only when $S_{\mathrm{snap}}.\mathrm{seq} \ge S.\mathrm{seq}$, and replacement immediately issues $\mathrm{Backfill}(S_{\mathrm{snap}}.\mathrm{seq})$ to catch up on trailing increments. Figure 23.2 shows the complete sequence coordinating disconnect resends, idempotent deduplication, stale-snapshot loading, and gap backfill.

![Three-column sequence diagram connecting Client, Session server, and Ticket service through a post-commit disconnect and recovery. After the server creates ticket TK-1001 and persists the receipt before the client disconnects, retrying cmd-3 hits the receipt ledger and returns the stored receipt without a second external call. On reconnect with a stale local snapshot, the client requests subsequent events and replays missing facts so the database retains one ticket and the reconstructed core business state matches the server’s.](../../images/ch23/fig-23-02-snapshot-replay-reconnect-en.svg)

<a id="fig-23-2"></a>

**Fig. 23.2** Reconnection reconciliation sequence combining snapshots with incremental event replay. Resending the same command after disconnect hits the server idempotency ledger, avoiding duplicate external ticket creation; loading a stale snapshot on reconnect requests authoritative gap backfill by sequence number and converges via the deterministic reducer to a consistent terminal state

A concrete interleaved arrival sequence traces how Eq. (23.3) progresses frame by frame. Suppose a client starts at $S.\mathrm{seq}=1$ with an empty buffer $B$ and receives six frames in the sequence order `2, 5, 3, 5, 4, 3`. Frame 2 matches $S.\mathrm{seq}+1$ and reduces directly, advancing the watermark to 2. Frame 5 skips 3 and 4, entering the gap branch to store $B=\{5\}$ and issue $\mathrm{Backfill}(2)$.

Next, frame 3 arrives and reduces contiguously to watermark 3, while 5 remains buffered because 4 is still missing; the repeated frame 5 overwrites or is ignored without duplicate reduction. Once backfill delivers frame 4, the reconciler reduces 4 and $\mathrm{ApplyAndDrain}$ immediately drains buffered frame 5, advancing the watermark contiguously to 5 with $B$ empty. The delayed duplicate frame 3 then satisfies $3 \le S.\mathrm{seq}$ and is discarded idempotently by the first branch.

Split-brain writes caused by a network partition require server-side ordering paired with external verification. Suppose worker A holds a session lease before a partition and prepares to commit event 6. During the partition, the control plane revokes the stale lease under [Chapter 22](ch22_orchestration_runtime.md) and grants a higher execution generation to worker B, which commits sequence 6 to the authoritative event store first.

When the partition heals and worker A tries to append its own sequence 6, the authoritative store's unique constraint on `(session_id, sequence)` together with generation fencing atomically rejects worker A's write, preventing two conflicting versions of sequence 6. If worker A had already issued an external ticket write before its local append failed, recovery cannot infer from the missing local event that no remote write occurred; it must query the ticketing service by `operation_id` or external idempotency key to establish actual state.

In deployment, the out-of-order buffer $B$ should carry a capacity bound, such as staging at most a few dozen pending frames or enforcing a wait deadline: when a long disconnection creates a wide gap, clearing $B$ and fetching the latest snapshot plus trailing increments from the server keeps client memory bounded more effectively than accumulating pushed frames.

Overflow handling must honor the same monotonic watermark discipline: clearing $B$ must not advance local $S.\mathrm{seq}$ or apply high-sequence buffered frames directly into state. The client discards only unreduced staged frames, requests a consistent server snapshot with watermark at least $S.\mathrm{seq}$, and catches up on trailing events from there, bounding memory without skipping intermediate transitions.

The convergence preconditions of Eq. (23.3) must be narrowed explicitly, separating fixed-prefix convergence, bounded lag on an ongoing stream, and catching up to a moving head. Authoritative storage enforces a one-to-one mapping between `(producer, event_id)` and `sequence`; before entering Eq. (23.3)'s `IgnoreDup` branch, a client receiving the same event identity at a different sequence, or the same sequence with a different identity, must raise an integrity conflict rather than discarding it as a benign duplicate.

For any fixed authoritative log prefix, eventual convergence requires three conditions: the authoritative event store or a consistent snapshot store becomes reachable, every sequence gap is repaired in finite time by backfill or safely replaced by a consistent snapshot on buffer overflow, and client and server execute equivalent deterministic reduction and schema-upcasting semantics without skipping valid events. Eventual processing of a fixed prefix does not itself require consumption throughput to exceed the append rate.

When the server continues appending events, keeping lag bounded requires effective client consumption throughput to at least match the append rate. Draining an existing backlog to catch up to the moving head requires effective consumption throughput to exceed the append rate during catch-up, or jumping ahead via a newer authoritative snapshot. Table 23.3 summarizes the observable signals and decision rules for six classes of reconnection and delivery anomalies.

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

Denser snapshots are not universally better. Suppose a session accumulates $N$ events with mean event size $b_e$, mean serialized snapshot size $b_s$, snapshot load time $t_s$, and per-event upcasting plus reduction time $t_r$. If a snapshot is persisted at a fixed stride of every $K$ events, where $1 \le K \le N$, and all historical snapshots are retained, cumulative storage consumption, worst-case recovery time, and expected recovery time under uniformly distributed failure positions are approximately:

$$
\mathrm{Bytes}(N, K) = N b_e + \left\lfloor \frac{N}{K} \right\rfloor b_s,
\qquad
T_{\mathrm{rec}}^{\max}(K) = t_s + (K - 1)\, t_r,
\qquad
\mathbb{E}[T_{\mathrm{rec}}(K)] \approx t_s + \frac{K - 1}{2}\, t_r.
\tag{23.4}
$$

Equation (23.4) captures two complementary constraints: shortening $K$ reduces tail-replay latency linearly while increasing snapshot write volume in proportion to $1/K$; once tail-replay time $(K-1)t_r$ is already well below snapshot load time $t_s$, taking snapshots more frequently barely reduces recovery latency while substantially amplifying write I/O. Even when online storage prunes older snapshots to hold resident snapshot space at $O(b_s)$, amortized snapshot write amplification per event stays proportional to $b_s / K$.

At a fixed event count $N$, the latest usable periodic snapshot covers $m=K\lfloor N/K\rfloor$ events, assuming it has been persisted and is valid. The saved replay time is $m t_r$, offset by the load cost $t_s$. Thus recovery is faster when $m>t_s/t_r$. A sufficient condition that allows for any position within the interval is $N-(K-1)>t_s/t_r$. The expected time in Eq. (23.4) assumes that failures are equally likely at each position. If long pauses concentrate failures immediately after an approval request, the observed distribution of recovery positions is a better basis for choosing $K$.

Applying Eq. (23.4) to long sessions also requires checking whether snapshot size $b_s$ and per-event cost $t_r$ stay bounded as $N$ grows. Example 23.2's constant $t_r$ models $O(1)$ hash lookup and incremental updates in production, whereas Listing 23.1's list membership checks and full deep copies incur $O(N^2)$ replay cost over $N$ events.

Likewise, embedding all historical `seen_event_ids` in every snapshot inflates snapshot size to $O(N)$ and cumulative snapshot writes to $O(N^2 / K)$. Because contiguous monotonic `sequence` numbers reject events at or below `last_sequence`, a bounded deduplication index preserves equivalent deduplication behavior under the redelivery protocol; however, bounding event deduplication does not automatically bound `committed_effects`, which still grows with distinct committed write operations in the session.

**Example 23.2. Snapshot-interval sizing for a long-running session.** Suppose a long-running research and approval session ultimately produces $N=1{,}000$ events, with mean event size $b_e=1\,\mathrm{KB}$, materialized state snapshot size $b_s=40\,\mathrm{KB}$, snapshot read and deserialization time $t_s=12\,\mathrm{ms}$, and per-event upcasting plus reduction time $t_r=0.4\,\mathrm{ms}$. Since $t_s / t_r = 12 / 0.4 = 30$, any short session of at most 30 events replays from zero in at most $12\,\mathrm{ms}$ and needs no snapshots. For a 1,000-event session, three settings compare as follows.

Without snapshots (full replay), storage consists solely of the $1{,}000\,\mathrm{KB}$ event log with zero extra snapshot writes, yet every cold recovery must replay all 1,000 events, taking $1{,}000 \times 0.4 = 400\,\mathrm{ms}$.

With high-frequency snapshots at $K=5$, the session writes $\lfloor 1000/5 \rfloor = 200$ snapshots totaling $8{,}000\,\mathrm{KB}$ of snapshot writes and $9{,}000\,\mathrm{KB}$ overall, 9 times the event log. Worst-case recovery is $12 + 4 \times 0.4 = 13.6\,\mathrm{ms}$ and expected recovery is about $12.8\,\mathrm{ms}$; most of the time is already spent in $t_s$, so frequent persistence yields little latency gain.

With balanced snapshots at $K=50$, the session writes 20 snapshots totaling $800\,\mathrm{KB}$ of snapshot writes and $1{,}800\,\mathrm{KB}$ overall, 1.8 times the log. Worst-case recovery is $12 + 49 \times 0.4 = 31.6\,\mathrm{ms}$ and expected recovery is about $21.8\,\mathrm{ms}$, cutting recovery time by more than an order of magnitude relative to full replay while keeping write amplification bounded.

In deployed services, fixed-stride persistence at interval $K$ is typically paired with **event-driven checkpoints**: writing a snapshot immediately whenever a session enters a long pause through `approval_requested` or `session_paused`, or right after committing a high-value external side effect, so recovery hours later starts close to cost $t_s$.

Suppose the session pauses just after event 137. With $K=50$, the previous snapshot covers 100 events. Restoring the paused state requires another 37 events, taking $12+37\times0.4=26.8\,\mathrm{ms}$. A snapshot at the pause adds 40 KB, or 4% of the eventual 1,000 KB log. It reduces restoration of that state to 12 ms. If the approval arrives as event 138, both strategies still have to apply it. The corresponding times are 27.2 and 12.4 ms.

## 23.5 Controlled experiment: replay consistency and fault recovery

### 23.5.1 Experimental design and 20 fault variants

The controlled replay-and-recovery experiment in Sect. 23.5 evaluates convergence and side-effect isolation for the event-log-plus-snapshot design in a local deterministic environment. Three complete sessions cover distinct business paths: standard ticket creation, approval pause and resumption, and cross-version schema upgrade.

The first session `S23-01-standard` represents standard ticket creation: 5 commands generate 6 `event-v2` events, splitting the write command into `tool_intent_recorded` at sequence 3 and `tool_effect_committed` at sequence 4, with snapshots at sequences 3 and 6, finishing with 1 external ticket `TK-1001`. The second session `S23-02-approval` represents approval pause and resumption: 7 commands generate 8 `event-v2` events, entering `paused` with a checkpoint on `approval_requested` at sequence 3, resuming after approval at sequence 4, completing ticket creation across sequences 5 and 6 with a snapshot, and producing 1 external ticket.

The third session `S23-03-schema-upgrade` represents cross-version upgrade: 5 commands generate 6 events, the first 4 in `event-v1` (omitting trace fields and using `ticket_ref` in the commit payload) and the last 2 in `event-v2`, testing read-time upcasting and mixed-version replay. Building on these three sessions, 20 interruption, reconnection, and delivery-anomaly variants (`V23-01` through `V23-20`) map cyclically onto the three base sessions (7 variants each on `S23-01-standard` and `S23-02-approval`, and 6 on `S23-03-schema-upgrade`). Table 23.4 summarizes the fault categories.

<a id="tab-23-4"></a>

**Table 23.4** Fault categories and covered variants in the Sect. 23.5 replay-and-recovery experiment

| Fault category | Variant IDs and test scenarios | Primary mechanism verified |
| --- | --- | --- |
| Normal delivery and cold restart | `V23-01` (in-order delivery), `V23-11` (reconnect during approval pause), `V23-17` (full cold restart) | Baseline total-order reduction and pause-checkpoint recovery |
| Duplicate and late write commands | `V23-02` (disconnect resend after write), `V23-03` (same write command repeated 3 times), `V23-19` (double-flap reconnect), `V23-13` (late write command after terminal state) | Server command idempotency ledger and terminal write guard |
| Gaps, reordering, and duplicate storms | `V23-04` (drop `seq=2`), `V23-05` (drop `seq=4`), `V23-06` (reversed tail events), `V23-07` (adjacent event swap), `V23-10` (full-stream double delivery storm), `V23-16` (post-snapshot gap plus duplicates) | Client gap detection, out-of-order buffer, authoritative backfill, and event deduplication |
| Stale-snapshot recovery and regression guard | `V23-08` (resume from `seq=3` snapshot), `V23-09` (attempt to overwrite terminal state with stale snapshot), `V23-18` (restart from a current snapshot of upcast events), `V23-20` (approval-session snapshot plus tail replay) | Snapshot monotonic watermark guard and trailing incremental catch-up |
| Lifecycle and cross-version boundaries | `V23-12` (cross-version full replay), `V23-14` (post-commit cancellation preserving facts), `V23-15` (illegal terminal-state resurrection transition) | Read-time schema upcasting, cancellation semantics, and explicit state-machine forbidden table |

The experiment runs `events_plus_snapshots` and `chat_text_only` on the same fault variants. In `chat_text_only` every write command creates a ticket. The baseline neither deduplicates `command_id` nor blocks late writes after termination. It applies incoming frames in arrival order, without checking sequence continuity, filling gaps or discarding duplicates.

On snapshot loading, the baseline overwrites local state directly without comparing watermarks or fetching tail events. When encountering `event-v1` payloads it performs no read-time upcasting from `ticket_ref` to `ticket_id`, and in terminal states it applies no guard against forbidden transitions.

For `events_plus_snapshots`, `terminal_consistent` compares four views of a session. The client state after reconciliation, full replay and replay from the snapshot at sequence 3 must each agree with the authoritative state. The comparison excludes the diagnostic counter `schema_migrations`. The runner counts duplicate writes separately in a simulated ledger. Only the variants that inject a late command, an illegal transition or a legacy record exercise the corresponding guard or conversion.

The `chat_text_only` baseline executes on the same 20 fault streams and counts how many variants simultaneously match authoritative ground truth across six conditions: final status, committed effects, completed turns, approval-pending flag, received sequence list, and zero duplicate tickets, along with total excess tickets created.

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

The measurements illuminate how the protocol layers interact along three paths while separating final core-state and applied-sequence consistency from transport-level out-of-order and duplicate frame counts. First, across the 5 gap and reordering variants (`V23-04` through `V23-07` and `V23-16`), the client recorded `gaps_detected = 1` in every case. Because the first gap triggers synchronous backfill up to the server head, all subsequent frames arriving from the faulted push stream become already-applied duplicates discarded by `IgnoreDup` (filtering 3 each in `V23-04`, `V23-05`, and `V23-07`, 4 in `V23-06`, and 1 in `V23-16`), while the full-stream double-delivery storm `V23-10` filtered all 6 duplicate events. Gap backfill and idempotent event deduplication must therefore operate together.

Second, three boundary variants confirm the role of business-semantic guards. In `V23-14` (post-commit cancellation), the session receives a cancel command after `TK-1001` has been persisted; final state settles at `cancelled` (8 events), `committed_effects` retains `TK-1001` intact, and the external side-effect count stays 1, consistent with Table 22.3 in [Chapter 22](ch22_orchestration_runtime.md): cancellation stops further actions and does not fabricate the impression that a committed write did not occur. In `V23-13`, the delayed write command `cmd-late-99` arriving after `completed` is rejected with `terminal_session`. In `V23-15`, injecting `turn_started` into a finished session is intercepted by the explicit state machine raising `StateTransitionError`.

Third, all 20 outcomes of the `chat_text_only` baseline can be reproduced by fault category. It satisfied all six consistency conditions in only 3 of 20 scenarios (15%): fault-free in-order delivery (`V23-01`), in-order post-commit cancellation (`V23-14`), and clean full cold restart (`V23-17`).

The other 17 variants diverged. `V23-02`, `V23-03`, `V23-13` and `V23-19` created 1, 3, 1 and 1 excess tickets, respectively. Three additional deliveries of the same write command in `V23-03` alone account for half of the six duplicates. Six variants (`V23-04` through `V23-07`, `V23-10` and `V23-16`) lost, reordered or repeated frames. Four (`V23-08`, `V23-09`, `V23-18` and `V23-20`) retained stale snapshots without applying the tail. `V23-11` lost the events after an approval pause. `V23-12` dropped the ticket because it could not convert `ticket_ref`. In `V23-15` an illegal `turn_started` returned the session to `running`.

### 23.5.3 Experimental scope and uncovered distributed boundaries

The columns in Table 23.5 use different consistency checks. The event-based implementation counts agreements between state views and reports duplicates separately. The transcript baseline includes duplicate absence in its six-part test. Comparing the failure traces and the ticket counts makes the source of each discrepancy clearer than the two percentages alone.

The baseline `chat_text_only` ran across all 20 variants, yet it remains an offline deterministic baseline disconnected from any live large language model or production database. The 3/20 consistency result and 6 duplicate side effects demonstrate structural risks from missing architectural mechanisms rather than incident probabilities for a specific deployed service.

The three sessions rotate across the 20 variants. In `V23-03`, `V23-06`, `V23-09`, `V23-12`, `V23-15` and `V23-18`, full replay upgrades four legacy events. In `V23-18` the snapshot at sequence 3 already stores current state derived from three `event-v1` records. Recovery still has to upcast the fourth event, which contains `ticket_ref`, before applying two `event-v2` records. This tests migration of events. An obsolete snapshot format would require a separate test. Despite its fault name, `V23-20` uses the all-`event-v2` approval session. It records `stale_snapshots_reconciled = 1` and zero migrations.

The simulated ticketing service relies on an in-process ledger and a server idempotency table indexed by `command_id`. The 20 variants neither inject the half-committed fault in which a remote ticket is created before a process crash prevents persisting local `tool_effect_committed` nor isolate same-key, different-payload tampering. The former requires combining external idempotency keys with startup reconciliation queries (see [Chapter 12](../part3/ch12_action_execution.md) and [Chapter 22](ch22_orchestration_runtime.md)); the latter requires enforcing payload-digest checks at ingress as specified in Eq. (23.2) and Listing 23.1.

The single-process harness executes over one authoritative in-memory log and a synchronous backfill channel. It does not cover write-ahead log flush failures on disk, stale reads arising from multi-datacenter primary-replica replication lag, hot/cold archival tiering for very long histories, or coordination between immutable event logs and crypto-shredding for privacy-regulated deletion.

In production validation, these four boundaries require separate persistence fault injection, read-your-writes testing under artificial replica lag, archival restore drills, and key-destruction audits; cross-process storage and deletion-compliance questions are examined further in [Chapter 15](../part4/ch15_long_term_memory.md), [Chapter 29](../part7/ch29_security_safety_alignment.md), [Chapter 36](../part9/ch36_reference_implementation.md), and [Chapter 38](../part9/ch38_regression_fault_injection.md).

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

A relational append-only event table with periodic snapshots is a useful starting point when one authority can serialize writes for each session. A unique constraint on `(session_id, sequence)` rejects competing appends at that authority. Independent writable replicas cannot enforce this constraint across a partition without coordination. The execution generations in [Chapter 22](ch22_orchestration_runtime.md) fence out stale workers. Committing the event and its `(session_id, command_id, payload_digest, receipt)` record in the same local transaction prevents a durable event from losing its receipt.

When throughput scales to the fifth pattern in Table 23.6, partitioned log streams with independent materialized projections, the eventual-consistency read lag from read-write separation requires an explicit protocol contract. After the write path commits sequence $k$ to the authoritative log, an asynchronous projection consumer may still sit at $k - \Delta$. Returning authoritative sequence $k$ on write receipts and the processed watermark on projection reads lets clients or gateways requiring read-your-writes consistency wait briefly until the projection reaches $k$, or fall back to reading the primary log directly without routing all query traffic to the write store.

When privacy regulations require deleting a specific user's data, immutable event logs can pair with **crypto-shredding**: encrypting payload fields containing personal sensitive data before appending events and destroying the corresponding encryption key upon a deletion request so the protected plaintext becomes unrecoverable without breaking sequence continuity or structural audit chains.

Consistent with key-granularity boundaries in [Chapter 15](../part4/ch15_long_term_memory.md), destroying a per-subject key renders all encrypted sensitive fields of that subject unrecoverable and suits account offboarding, whereas single-session or single-record erasure requires finer-grained keys. Crypto-shredding is also distinct from physical destruction of backup media (see [Chapter 15](../part4/ch15_long_term_memory.md) and [Chapter 29](../part7/ch29_security_safety_alignment.md) for security and deletion-propagation boundaries).

From a book-wide integration perspective, this chapter's event and state-machine protocol forms a central handoff in [Appendix C](../appendix_c_schemas.md): upstream, it inherits `Event` semantics from [Chapter 3](../part1/ch03_agent_architecture.md), business state fields from [Chapter 14](../part4/ch14_state_working_memory_context.md), and multi-agent message correlation from [Chapter 19](../part5/ch19_multi_agent_communication.md); downstream, it supplies the durable state contract for [Chapter 22](ch22_orchestration_runtime.md), defines `session_id` and `turn_id` scopes for [Chapter 24](ch24_streaming_interrupts.md), and is validated in the cross-process reference implementation of [Chapter 36](../part9/ch36_reference_implementation.md) and trajectory-replay regression tests of [Chapter 38](../part9/ch38_regression_fault_injection.md).

### 23.6.2 Deriving recovery verification scenarios from reliability objectives

Pre-release acceptance should go beyond testing under normal network conditions and map every state-consistency commitment onto an independently testable fault input and verification observable. Table 23.7 lists five foundational verification scenarios.

<a id="tab-23-7"></a>

**Table 23.7** Session reliability objectives, design mechanisms, and verification inputs

| Service reliability objective | Core design mechanism | Fault input to inject | Primary observables to verify |
| --- | --- | --- | --- |
| Control duplicate external writes after disconnect resends | Server `command_id` idempotency ledger and external `operation_id` lookup | Drop the receipt after write commit; client resends the same command 2–3 times | Actual record count at external service, server deduplication count, and consistency with original receipt |
| Prevent silent wrong writes from misusing an idempotency key | Same-key, different-payload digest check from Eq. (23.2) | Reuse a committed `command_id` while modifying key business parameters | Conflict rejection error code, unchanged external record, and audit alert entry |
| Client convergence under gaps and out-of-order arrivals | Monotonic sequence progression, bounded out-of-order buffer, and authoritative backfill | Drop intermediate sequences, reverse tail event order, and double-replay the push stream | `gaps_detected`, `duplicates_ignored`, and final state digest |
| Side-effect-free recovery after crash restart and schema upgrade | Read-time schema upcasting, deterministic reduction, and snapshot-plus-tail replay | Cold-restart from a legacy-version snapshot, catch up with new-version tail events, and monitor tool stubs | Zero secondary external tool invocations; core state fields match between snapshot replay and full replay |
| Closed terminal states and fact retention after cancellation | Explicit state-machine forbidden table and two-phase write events | Cancel after `tool_effect_committed`; inject a new write command or restart event after `completed` | Final state is strictly `cancelled` while retaining ticket receipt; illegal transitions and late writes are rejected |

In continuous integration, whenever event payloads undergo a version upgrade, anonymized real trajectories from prior versions should enter the regression suite to verify that full replay and incremental replay from every snapshot watermark match identically, preventing code changes from breaking the equivalence invariant in Eq. (23.1).

Snapshot cuts should bracket both sides of the schema transition to confirm that decoding a legacy snapshot and replaying new-version tail events matches full upcast replay from sequence 1 field by field; replay tests should also bind external tool interfaces to fail-fast stubs that raise on any call so regressions cannot trigger accidental writes during replay.

For cross-process services, regression suites should also include partition-handover and mid-write crash cases, checking that once the database unique constraint and execution generation block a stale worker, the successor worker reconciles leftover `pending_intents` against the external stub service and converges to a single ticket.

### 23.6.3 Locating state-inconsistency faults from operational signals

When production exhibits a stalled interface, duplicate tickets, or recovery errors, HTTP status codes alone rarely isolate the root cause. Service observability logs should correlate five dimensions (`session_id`, `turn_id`, `command_id`, `sequence`, and `schema_version`) and diagnose layer by layer using the signal combinations in Table 23.8.

<a id="tab-23-8"></a>

**Table 23.8** Common operational signal combinations and diagnostic paths for session-state anomalies

| Observed operational signal combination | Root-cause hypothesis to verify first | Further evidence to collect |
| --- | --- | --- |
| Duplicate tickets appear in the external system while the event log records only 1 `tool_effect_committed` | Retry after a mid-write crash did not query by `operation_id` first, or the client generated a fresh `command_id` on resend | External ticket creation timestamps, client request `command_id` list, and leftover `pending_intents` records |
| Frequent ingress idempotency-conflict errors (same key, different payload) | Frontend retry logic failed to refresh `command_id` after user parameter edits, or a proxy cache erroneously reused request headers | Payload digests before and after conflict, client request build version, and UI interaction logs |
| Client gap-backfill rate spikes and out-of-order buffer frequently hits capacity | Multi-replica read lag on the server causes pushes to trail the primary store, or push-channel partition routing is unbalanced | Primary–replica lag, push event ordering, backfill gap span, and snapshot reload counts |
| Offline audit finds state-digest mismatch between incremental snapshot replay and full replay | Nondeterministic operation accidentally entered the reducer (clock, random values, unordered iteration), or snapshot serialization omitted fields | Sequence-by-sequence diff to locate divergence `sequence`, triggering event payload, and corresponding code version |
| Resuming after hours in approval pause raises `StateTransitionError` or unsupported-version errors | Rolling deployment during the pause altered the state-machine transition table or removed a legacy read-time upcasting path | Paused snapshot `schema_version`, deployment release records, and version boundary in the event stream |

Every explanation in Table 23.8 must be confirmed against specific event traces rather than scaling capacity indiscriminately or resetting sessions on a single metric. Grounding diagnosis in four explicit layers (command ingress, event ordering, reduction logic, and external reconciliation) ensures remediation preserves existing audit evidence.

Two look-alike duplicate-ticket incidents illustrate how correlating the five log dimensions separates root causes rapidly. If the external system holds two tickets and the event log also contains two `tool_effect_committed` events linked to two distinct `command_id` values, first investigate upstream command re-issuance, such as a stale snapshot rolling the screen back and prompting a manual resubmission with a fresh key, or a coordinator emitting a duplicate command on re-entry. If the external system holds two tickets while the event log records only one `tool_effect_committed` preceded by a process restart and an open `pending_intents` entry, the trace strongly suggests a mid-write crash window in which restart recovery retried without querying the external service by `operation_id` first.

A replay can reconstruct the session state “creation requested, confirmation not yet received.” Even when the event sequence is contiguous, that state does not prove the ticket does not exist. Recovery logic should query the business service separately after replay finishes and record the verification outcome as a new fact. Invoking write tools again while applying historical events risks mutating the very business state being observed every time a view is rebuilt.

Replay checks should vary both snapshot cuts and delivery batches. Recovery from an empty state and from snapshots on either side of a change should yield the same business projection for a fixed committed history. Failures confined to cuts spanning a schema change suggest comparing the field semantics used by snapshot decoding and event migration.

## Chapter summary

State reliability in long-running interactive agents comes from clean separation of responsibilities: constraining lifecycle boundaries through an explicit state machine with irreversible terminal-state guards, treating an append-only event log with server-assigned monotonic sequence numbers as the single source of truth, and keeping pending commands, recorded events, materialized views, and derived snapshots distinct.

Combining a deterministic reducer free of external I/O, `command_id` deduplication, and a read-time schema upcaster, the 20-variant replay harness preserves final-state consistency across all covered variants with zero duplicate ticket entries in the in-process ledger, while Listing 23.1 further illustrates same-key, different-payload digest conflict detection. In production systems, guarantees over external side effects still depend on external interface idempotency, durable transaction boundaries, cross-process lease generations, and outcome-reconciliation workflows.

A monotonic watermark identifies the contiguous prefix the client has processed and does not by itself imply unconditional convergence. If event 12 is permanently missing, receipt of events 13 through 100 leaves the watermark at 11.

To catch up to a fixed log prefix, three preconditions must hold jointly: the authoritative service eventually becomes reachable, every gap is repaired in finite time through backfill or safely replaced by a consistent snapshot when the buffer overflows, and client and server execute identical reduction and schema-upcasting semantics. The 20 variants in Sect. 23.5 replay a single authoritative log. If appends continue, the client’s sustained processing rate must at least match the append rate to keep lag bounded. Draining an existing backlog requires spare capacity above that rate or a jump to a more recent snapshot.

Recovery must preserve confirmed events, yet presentation may have to discard late output. [Chapter 24](ch24_streaming_interrupts.md) examines how an interruption separates these obligations.

## References

<a id="ref-23-1"></a>

[1] Fowler M (2005) Event Sourcing. martinfowler.com, Dec 2005. [Technical article](https://martinfowler.com/eaaDev/EventSourcing.html). Accessed 27 Nov 2026. Foundational source for event sourcing, state replay, and snapshot reconstruction.

<a id="ref-23-2"></a>

[2] Temporal Technologies (n.d.) Deterministic Constraints and Event History Replay. Temporal Documentation. [Official documentation](https://docs.temporal.io/workflow-definition). Accessed 27 Nov 2026. Industrial practice for deterministic replay constraints and isolating nondeterministic side effects in Activities.

<a id="ref-23-3"></a>

[3] LangChain (n.d.) Persistence. LangGraph documentation. [Official documentation](https://docs.langchain.com/oss/python/langgraph/persistence). Accessed 29 Dec 2026.

<a id="ref-23-4"></a>

[4] Anthropic (2025) Effective Harnesses for Long-Running Agents. Anthropic Engineering Blog, Nov 2025. [Technical article](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents). Accessed 29 Dec 2026. Discusses cross-session progress records and feature checklists.

<a id="ref-23-5"></a>

[5] DeepSeek-AI (2026) DeepSeek Harness: Everything is a Plugin. GitHub. [Project repository](https://github.com/deepseek-ai/deepseek-harness). Accessed 29 Dec 2026.

<a id="ref-23-6"></a>

[6] Cloud Native Computing Foundation (2022) CloudEvents Specification v1.0.2, Required Attributes (id and source). [Specification](https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/spec.md). Accessed 29 Dec 2026.

<a id="ref-23-7"></a>

[7] JSON Schema (2022) JSON Schema Validation: A Vocabulary for Structural Validation of JSON, Draft 2020-12, §6. [Specification](https://json-schema.org/draft/2020-12/json-schema-validation). Accessed 29 Dec 2026.

<a id="ref-23-8"></a>

[8] Microsoft (n.d.) Event Sourcing Pattern. Azure Architecture Center, Issues and considerations. [Official documentation](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing). Accessed 29 Dec 2026.
