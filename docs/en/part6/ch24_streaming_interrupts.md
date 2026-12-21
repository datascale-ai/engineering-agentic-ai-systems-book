# Chapter 24: Streaming Pipelines, Flow Control, and User Interrupts

## Abstract

Streaming output allows users to receive partial content before a complete response is generated, yet time to first token (TTFT) still depends on model decoding, server-side queueing, network transmission, and client-side buffering. Across the 15 live calls measured in this chapter, median TTFT is approximately 2.38 s. Streaming presentation also chains protocol parsing, buffer queues, speech synthesis, and external tool calls into a single asynchronous pipeline. When a user stops mid-stream or preempts with a new question, updating frontend state alone cannot terminate upstream production; stale chunks queued in intermediate buffers keep presenting at the consumer's cadence, and late tool callbacks can cross turn boundaries to contaminate the next turn's context. Starting from an interrupt failure in a dual-stage streaming assistant, this chapter distinguishes commit boundaries across reasoning deltas, text chunks, tool events, and media audio chunks, then formalizes a producer–consumer rate-mismatch backlog model, high/low watermark hysteresis backpressure conditions, generation-fence admission predicates, and a five-timestamp latency decomposition. Self-contained asynchronous code and a three-tier validation—a 40-case deterministic discrete-event simulation, local loopback HTTP SSE wall-clock measurements, and live LLM HTTPS SSE wall-clock measurements—compare tail latency and leakage across UI-only stop, upstream stream cancellation only, and out-of-band cancellation combined with generation fencing and buffer flushing. The chapter concludes with architecture selection, verification design, and diagnostic signals for deployed services.

## Keywords

Streaming pipelines · Backpressure · High/low buffer watermarks · User interrupts · Out-of-band cancellation propagation · Generation fencing · Visible stop latency · Stale-output cleanup

Before reading this chapter, familiarity with [structured output validation in Chapter 6](../part2/ch06_context_structured_outputs.md), [external action boundaries in Chapter 12](../part3/ch12_action_execution.md), [execution runtimes and control-plane cancellation in Chapter 22](ch22_orchestration_runtime.md), and [session and turn state in Chapter 23](ch23_sessions_events_state.md) is recommended. This chapter first develops a formal model of streaming buffers and interrupts, then examines latency, leakage, and resource cleanup through a minimal asynchronous implementation and a three-tier experimental comparison. Multimodal dual-clock synchronization spanning vision and sensors is addressed in [Chapter 25](ch25_multimodal_realtime.md).

## 24.1 Interrupt failures and responsibility boundaries in streaming interaction

### 24.1.1 Failure case: interface state decoupled from pipeline state

Consider a constructed scenario. An enterprise policy assistant supports streaming text rendering, streaming speech playback, and travel-expense ticket tool calls. Product requirements call for delivering the first token and the first spoken sentence as soon as possible after a query, while letting the user click Stop or barge in at any time so stale output falls silent within tens of milliseconds and never leaks into the next answer. The initial implementation assumes that resetting the frontend button and hiding the active message bubble completes cancellation, and that backend tasks will exit automatically once the browser closes the stream connection.

A voice query exposes the flaw in that assumption. A user asks, “Look up the 2026 overseas business-travel lodging cap and draft an expense ticket.” The model begins streaming explanatory text to the speech synthesizer while issuing a slower overseas-policy lookup tool call. At 150 ms, the user realizes they named the wrong destination and immediately barges in to ask about domestic travel instead. The interface switches to “Stopped” at once, yet the speaker keeps playing 8 stale audio segments already queued for playback for nearly a second. After 95 ms, the stale overseas-policy tool returns; because the backend callback entry point does not verify the turn generation, the overseas lodging cap is written directly into the active domestic-travel context, causing the new answer to cite the wrong region's limit.

Comparing timestamps across the model producer, parse buffer, speech-synthesis queue, playback sink, and tool callback isolates three independent failure points. First, the frontend state transition produced no cancellation signal propagating downstream, so the upstream model and speech synthesizer kept consuming compute and enqueuing new chunks. Second, an unflushed first-in, first-out (FIFO) queue sat between the producer and the playback sink; even if upstream production stopped, queued audio chunks still drained one by one at a fixed physical cadence. Third, asynchronous tool callbacks and streaming chunks lacked a monotonic generation identifier and admission filter, allowing late results to cross turn boundaries.

Fixing this failure class requires four coordinated mechanisms: attaching an immutable turn and generation identity to every streaming chunk and tool call; placing bounded buffers with high and low watermarks between asynchronous stages; operating an out-of-band control channel decoupled from data queues to advance the active generation atomically, abort upstream production, and flush stale buffers; and enforcing a generation fence at tool callback entry points while routing remote writes already committed before cancellation to a separate audit and reconciliation path.

### 24.1.2 Four incremental stream classes and commit boundaries

A conventional request–response service returns only after generating a complete result, keeping intermediate state hidden. To reduce time to first token (TTFT), a real-time agent must organize LLM decoding, protocol framing, sentence segmentation, speech synthesis, and tool invocation into a concurrent pipeline. Pipecat's frame-processing pipeline [3](#ref-24-3) and LiveKit Agents' cascaded real-time architecture [4](#ref-24-4) offer two engineering reference points. For the system studied in this chapter, the central challenge of interruption is identifying stale data distributed across multiple asynchronous buffers.

The DeepSeek-R1 paper discusses how reasoning traces and final answers are generated [1](#ref-24-1), whereas the serving interface governs which fields an application actually receives. In DeepSeek Chat Completions streaming responses, depending on the model and request options, a delta object can carry `reasoning_content`, `content`, or `tool_calls` [2](#ref-24-2). Server-Sent Events (SSE) specifies how event streams are framed and parsed [6](#ref-24-6), not the order in which those fields appear. A voice system additionally synthesizes audio chunks from speakable text. Tool design requires explicit invocation conditions and argument semantics [7](#ref-24-7); this chapter permits tool execution only after argument fragments assemble into a complete payload that passes schema and authorization checks.

<a id="tab-24-1"></a>

**Table 24.1** Presentation boundaries, commit conditions, and interrupt semantics for the four incremental stream classes

| Stream class | Typical protocol payload | Presentable or executable boundary | Handling required on interrupt | Irreversible scope |
| --- | --- | --- | --- | --- |
| Internal reasoning delta | SSE `reasoning_content` | Collapsible display in a controlled UI only; never a basis for authorization or business state | Stop rendering immediately and discard unread fragments | Already displayed text only; no external write state involved |
| User-facing text chunk | SSE `content` | Incremental rendering by token or punctuation; segmented into semantic clauses for synthesis | Stop incremental rendering immediately and flush pending clause buffers | Characters already rendered on screen remain historical fact |
| Structured tool-call event | SSE `tool_calls` argument fragments | Must wait for fragment closure and pass JSON parsing, schema validation, and authorization before dispatch | Discard unclosed fragments immediately and forbid execution; route dispatched calls through cancellation and outcome reconciliation | Remote write operations already committed to storage before cancellation |
| Media audio chunk | 20–40 ms synthesized audio frames | Constrained by physical time: 1 s of audio requires 1 s of playback | Abort synthesis requests and flush the pending playback queue | In-flight frames already submitted to sound-card hardware buffers (at most 1 frame) |

Table 24.1 defines the cross-chapter interface floor. Consistent with structured output validation in [Chapter 6](../part2/ch06_context_structured_outputs.md) and external side-effect semantics in [Chapter 12](../part3/ch12_action_execution.md), an unclosed tool-argument stream must never trigger an external write. If streaming fragments have arrived only up to `{"op":"create_ticket","amount":350` without a closing brace when the user interrupts, the parser must invalidate the incomplete invocation in full rather than guessing missing fields or submitting a partial ticket.

## 24.2 Rate mismatch, bounded buffering, and hysteresis backpressure

### 24.2.1 Backlog model under producer–consumer rate mismatch

The most frequent source of congestion in a streaming agent is rate mismatch between upstream and downstream stages. LLM decoding and text chunking often emit tens to hundreds of chunks per second, whereas speech playback is bound by physical time, and mobile clients on weak links or low-frame-rate displays also consume slowly. Placing an unbounded queue between producer and consumer rapidly accumulates unpresented output: it raises peak process memory, wastes inference cost on tokens decoded far ahead of playback, and pushes interrupt tail latency to hundreds of milliseconds or several seconds.

Let a single buffer stage have bounded capacity $B$ (in frames or chunks), effective upstream production rate $r_p$ (frames/s), and downstream consumption rate $r_c$ (frames/s, with per-frame consumption period $\tau_c = 1/r_c$). Over an interval $[0, t]$ of continuous production without backpressure or proactive drops, the backlog depth $Q(t)$ evolving from initial depth $Q(0)$ and the natural drain time $T_{\mathrm{drain}}$ required after upstream production stops at time $t_s$ satisfy

$$
Q(t) = \min\!\Big(B,\;\max\big(0,\; Q(0) + (r_p - r_c)\,t\big)\Big),
\qquad
T_{\mathrm{drain}}(Q) = Q\,\tau_c = \frac{Q}{r_c}.
\tag{24.1}
$$

For an unbounded queue, Eq. (24.1) corresponds to $B \to \infty$: whenever $r_p > r_c$, both backlog depth $Q(t)$ and natural drain time $T_{\mathrm{drain}}$ grow linearly with elapsed time. Equation (24.1) assumes approximately stationary rates over a short window; actual models produce bursty output and networks introduce jitter, so real peak backlogs often exceed mean-rate estimates.

**Example 24.1. How rate mismatch pushes cancellation latency beyond half a second.** Suppose upstream streaming produces at $r_p = 125$ frames/s (1 frame every 8 ms on average) and downstream speech playback consumes at $\tau_c = 35$ ms/frame ($r_c \approx 28.57$ frames/s). The net backlog rate is $r_p - r_c \approx 96.43$ frames/s. With an unbounded queue, just $t = 0.20$ s of continuous generation from an empty queue accumulates roughly 19 frames, whose natural drain time reaches $19 \times 35 = 665$ ms. Even with a hard capacity limit $B = 16$ frames, the queue saturates in $16 / 96.43 \approx 0.166$ s; if the user clicks Stop at saturation and the system halts upstream production without flushing that buffer, draining the 16 queued frames alone takes $T_{\mathrm{drain}}(16) = 16 \times 35 = 560$ ms. Adding a 10 ms ingress detection delay raises visible stop latency to 570 ms.

Example 24.1 establishes a key engineering conclusion: **a bounded queue alone caps memory but does not automatically eliminate drain latency.** Keeping memory bounded while maintaining responsive interrupts requires designing runtime backpressure throttling and interrupt-time queue flushing as separate, coordinated mechanisms.

### 24.2.2 High/low watermark hysteresis backpressure and buffering contracts

Drawing on Transmission Control Protocol (TCP) sliding-window flow control [8](#ref-24-8) and the Reactive Streams non-blocking backpressure specification [5](#ref-24-5), when downstream consumption lags upstream output, the buffer layer should signal the producer to pause pulling—a mechanism known as *backpressure*. Using a single threshold (for instance, pausing at 12 frames and resuming at 11 frames) causes every single consumed frame to toggle production on and off, driving upstream coroutines, socket reads, and the scheduler into high-frequency oscillation.

Production designs instead define a hysteresis band bounded by a **high watermark** $L_{\mathrm{high}}$ and a **low watermark** $L_{\mathrm{low}}$: when queue depth $q$ reaches $q \ge L_{\mathrm{high}}$, the buffer sets a pause flag and stops pulling from upstream; it stays paused until consumption drains the queue to $q \le L_{\mathrm{low}}$, at which point backpressure is released. Watermark parameters must satisfy the hysteresis and underflow-prevention constraints

$$
0 < L_{\mathrm{low}} < L_{\mathrm{high}} \le B,
\qquad
\Delta_{\mathrm{hyst}} = L_{\mathrm{high}} - L_{\mathrm{low}} \ge 1,
\qquad
T_{\mathrm{cool}} \ge \frac{L_{\mathrm{high}} - L_{\mathrm{low}}}{r_c} = \Delta_{\mathrm{hyst}}\,\tau_c.
\tag{24.2}
$$

Each bound in Eq. (24.2) has a concrete operational role. The hysteresis width $\Delta_{\mathrm{hyst}} = L_{\mathrm{high}} - L_{\mathrm{low}}$ sets the minimum cooldown window $T_{\mathrm{cool}}$ between consecutive pause–resume transitions, suppressing oscillation around the threshold. The lower bound $L_{\mathrm{low}} > 0$ retains a prefetch reserve of $L_{\mathrm{low}}\tau_c$ before resuming pulls so playback does not stall while upstream restarts. The upper headroom $B - L_{\mathrm{high}}$ absorbs frames already in flight before the backpressure signal reaches the producer, preventing hard-capacity overflow. With $B = 16$, $L_{\mathrm{high}} = 12$, $L_{\mathrm{low}} = 4$, and $\tau_c = 24$ ms, the minimum cooldown window is $8 \times 24 = 192$ ms, the underflow reserve is $4 \times 24 = 96$ ms, and 4 frames remain available for in-flight pushes.

![Streaming pipeline from model to UI and playback sink with watermarked buffers Q1 and Q2, upstream backpressure feedback, and an out-of-band interrupt bus bypassing FIFO queues](../../images/ch24/fig-24-01-streaming-pipeline-buffers-en.svg)

<a id="fig-24-1"></a>

**Fig. 24.1** Streaming pipeline, watermarked buffers, and out-of-band interrupt bus from model to UI and playback sink. Upstream multi-channel streams pass through bounded watermarked buffer `Q1` and media chunk queue `Q2` to presentation sinks; hitting the high watermark applies backpressure upstream, while user interrupts travel over the lower out-of-band bus to bypass FIFO queues and reach all stages directly

As Fig. 24.1 illustrates, an end-to-end streaming chain spans multiple buffer boundaries, each requiring an explicit capacity, backpressure action, cancellation flush rule, and owning component rather than being lumped into a single opaque queue. Table 24.2 specifies the governance contract for each layer.

<a id="tab-24-2"></a>

**Table 24.2** Buffer governance contract across stages of a streaming pipeline

| Buffer stage | Typical capacity and watermarks | Backpressure policy | Cleanup action on cancellation | Owning component |
| --- | --- | --- | --- | --- |
| Model SSE parse buffer (`Q0`) | Capacity 8 frames; high 6, low 2 | Pause reading the network socket to trigger transport-layer receive-window flow control | Close upstream stream connection and discard unclosed tool JSON fragments | Model streaming adapter |
| Text segmentation and action routing buffer (`Q1`) | Capacity 16 frames; high 12, low 4 | Set backpressure pause flag and notify upstream to pause pulling | Flush immediately by obsolete `generation_id` | Stream coordinator (this chapter) |
| Speech synthesis and audio chunk buffer (`Q2`) | Capacity 16 frames (approx. 320–560 ms of audio); high 12, low 4 | Pause feeding new clauses to the speech synthesizer | Abort synthesis requests, reset word-level timestamps, and flush pending playback queue | Media subsystem (Chapter 25) |
| Client presentation and sound-card DMA buffer | 1 to 2 frames at minimum hardware granularity | Cannot backpressure upstream; drop stale frames directly | Stop writing new frames; at most 1 audio frame already in sound-card DMA plays to completion | Frontend UI and playback sink |

Backpressure propagation has protocol limits. When `Q1` applies backpressure to `Q0` and pauses socket reads, TCP receive-window shrinkage does slow the remote sender [8](#ref-24-8), yet commercial LLM gateways typically enforce write timeouts or internal server-side buffers, so holding reads paused for too long can cause the server to terminate the connection. Watermark backpressure is therefore suited to absorbing transient rate fluctuations rather than suspending upstream inference connections indefinitely.

## 24.3 Out-of-band cancellation propagation, generation fencing, and race handling

### 24.3.1 Out-of-band control channel and generation-fence admission

If interrupt signals share a FIFO queue with queued audio, deeper audio backlogs delay cancellation precisely when fast stopping matters most. Pipecat assigns `InterruptionFrame` to high-priority system frames, with ordering still preserved within the same priority class, while data frames and control frames are processed sequentially in normal queues [3](#ref-24-3). LiveKit Agents provides configurable interruption policies [4](#ref-24-4). Neither mechanism by itself guarantees that every buffer stage empties at the same instant. Following the control-plane and data-plane separation in [Chapter 22](ch22_orchestration_runtime.md), this chapter invalidates the old generation first and then cancels work that can still be aborted. Even if a chunk arrives after the cancellation signal, the playback sink rejects it by generation.

The `session_id` from [Chapter 23](ch23_sessions_events_state.md) alone cannot isolate old and new outputs on a low-latency stream: within one session, a user may regenerate the same turn mid-stream or preempt directly into a new turn. Every streaming chunk and asynchronous tool call must therefore be bound at creation time to an immutable identity tuple $(\texttt{session\_id},\, \texttt{turn\_id},\, \texttt{generation\_id},\, \texttt{seq},\, \texttt{channel})$, where `generation_id` is a strictly monotonically increasing output generation counter $g \in \mathbb{Z}^+$ within the session. Whenever the out-of-band control channel accepts a stop, regeneration, or new-turn preemption request, the coordinator atomically increments the active generation $g_{\mathrm{act}}$ by 1.

Let the session's active identity be $(s_{\mathrm{act}}, g_{\mathrm{act}})$, and let any event $e$ arriving at a downstream buffer, renderer, or tool callback entry point carry source identity $(s_e, g_e)$ together with an executable completeness flag $c_e \in \{0, 1\}$ (with $c_e = 1$ for text and audio chunks, and $c_e = 1$ for tool-call events only when argument fragments have closed completely and passed schema and authorization checks). The **generation-fence** admission predicate is defined as

$$
\mathcal{A}(e;\, s_{\mathrm{act}}, g_{\mathrm{act}})
= \mathbb{I}\!\left[\, s_e = s_{\mathrm{act}} \;\land\; g_e = g_{\mathrm{act}} \;\land\; c_e = 1 \,\right].
\tag{24.3}
$$

Equation (24.3) gives every downstream node a lock-free, constant-time filtering invariant. Any stale chunk or late tool callback with $\mathcal{A} = 0$ is barred from entering the active rendering channel or the next turn's dialogue context. Late returns from external tools that already executed are not silently discarded; instead, they are routed to a separate audit log so outcomes remain traceable. Likewise, every cancellation command carries a target generation $g_{\mathrm{target}}$: if $g_{\mathrm{target}} < g_{\mathrm{act}}$ upon arrival, the coordinator treats it as an idempotent no-op rather than terminating a newly started generation.

### 24.3.2 Minimal runnable implementation: watermark backpressure, out-of-band interrupts, and generation fencing

Listing 24.1 constructs a self-contained bounded interruptible stream using the Python 3.11+ standard library. It verifies four core mechanisms: high/low watermark hysteresis backpressure, out-of-band cancellation wakeup while blocked on backpressure, stale-generation queue flushing with idempotent duplicate cancellation, and gating of unclosed tool arguments alongside generation-fence blocking of late callbacks.

```python
import asyncio
from dataclasses import dataclass
import json


@dataclass(frozen=True)
class Chunk:
    generation_id: int
    seq: int
    channel: str  # "text" | "tool_delta"
    payload: str


class BoundedInterruptibleStream:
    def __init__(self, cap: int = 16, high: int = 12, low: int = 4) -> None:
        self.queue: asyncio.Queue[Chunk] = asyncio.Queue(maxsize=cap)
        self.high, self.low = high, low
        self.active_gen = 1
        self.cancel_event = asyncio.Event()
        self.bp_allow = asyncio.Event()
        self.bp_allow.set()
        self.paused = False
        self.bp_pauses = self.bp_resumes = 0
        self.flushed = 0
        self.active_context: list[str] = []
        self.audit_rejected: list[tuple[int, str]] = []
        self.executed_tools: list[dict] = []

    async def push(self, chunk: Chunk) -> bool:
        if chunk.generation_id != self.active_gen:
            return False
        gen_cancel = self.cancel_event
        if self.queue.qsize() >= self.high and not self.paused:
            self.paused = True
            self.bp_pauses += 1
            self.bp_allow.clear()
        if self.paused:
            wait_bp = asyncio.create_task(self.bp_allow.wait())
            wait_cancel = asyncio.create_task(gen_cancel.wait())
            _, pending = await asyncio.wait(
                {wait_bp, wait_cancel}, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            if chunk.generation_id != self.active_gen or gen_cancel.is_set():
                return False
        await self.queue.put(chunk)
        return True

    async def pull(self) -> Chunk:
        chunk = await self.queue.get()
        if self.paused and self.queue.qsize() <= self.low:
            self.paused = False
            self.bp_resumes += 1
            self.bp_allow.set()
        return chunk

    def interrupt(self, target_gen: int) -> bool:
        if target_gen != self.active_gen:
            return False  # Duplicate cancellation for an obsolete generation remains idempotent
        old_cancel = self.cancel_event
        self.active_gen += 1
        self.cancel_event = asyncio.Event()
        old_cancel.set()
        while True:
            try:
                stale = self.queue.get_nowait()
            except asyncio.QueueEmpty:
                break
            if stale.generation_id != self.active_gen:
                self.flushed += 1
        self.paused = False
        self.bp_allow.set()
        return True

    def admit_tool_callback(self, gen_id: int, raw_json: str) -> bool:
        if gen_id != self.active_gen:
            self.audit_rejected.append((gen_id, raw_json))
            return False
        try:
            parsed = json.loads(raw_json)
        except json.JSONDecodeError:
            return False  # Unclosed tool arguments must not enter the executor
        self.executed_tools.append(parsed)
        self.active_context.append(raw_json)
        return True


async def demonstrate() -> None:
    stream = BoundedInterruptibleStream(cap=16, high=12, low=4)
    # 1. Verify hysteresis backpressure: pause at high watermark, resume at low watermark
    for seq in range(12):
        assert await stream.push(Chunk(1, seq, "text", f"tok-{seq}"))
    blocked_1 = asyncio.create_task(stream.push(Chunk(1, 12, "text", "tok-12")))
    await asyncio.sleep(0)
    assert stream.paused and stream.bp_pauses == 1
    for _ in range(8):
        await stream.pull()
    assert await blocked_1 is True
    assert not stream.paused and stream.bp_resumes == 1 and stream.queue.qsize() == 5

    # 2. Verify unclosed tool JSON fragments cannot trigger execution
    assert stream.admit_tool_callback(1, '{"op":"create_ticket","amount":') is False
    assert len(stream.executed_tools) == 0

    # 3. Refill to high watermark and test out-of-band interrupt: wakeup, flush, and idempotent retry
    for seq in range(13, 20):
        assert await stream.push(Chunk(1, seq, "text", f"tok-{seq}"))
    blocked_2 = asyncio.create_task(stream.push(Chunk(1, 20, "text", "tok-20")))
    await asyncio.sleep(0)
    assert stream.paused and stream.bp_pauses == 2
    assert stream.interrupt(target_gen=1) is True
    assert await blocked_2 is False
    assert stream.active_gen == 2 and stream.flushed == 12 and stream.queue.empty()
    assert stream.interrupt(target_gen=1) is False and stream.active_gen == 2

    # 4. Verify generation fence blocks stale late tool callbacks and admits valid new-turn callbacks
    assert stream.admit_tool_callback(1, '{"policy":"overseas","limit":2200}') is False
    assert len(stream.audit_rejected) == 1 and len(stream.active_context) == 0
    assert stream.admit_tool_callback(2, '{"policy":"domestic","limit":600}') is True
    assert len(stream.executed_tools) == 1 and len(stream.active_context) == 1


if __name__ == "__main__":
    asyncio.run(demonstrate())
```

*Listing 24.1 Minimal asynchronous implementation of high/low watermark hysteresis backpressure, out-of-band cancellation wakeup, queue flushing, and generation fencing (Python 3.11+ standard library).*

Two details in Listing 24.1 are easily missed in production code. First, while `push()` is paused under backpressure, the coroutine waits on both `bp_allow` and the generation-scoped `gen_cancel` event; waiting on `bp_allow` alone leaves a producer suspended or causes stale enqueues when cancellation strikes at high-watermark saturation. Second, `interrupt()` saves the prior `cancel_event`, increments `active_gen`, installs a fresh event, and only then calls `old_cancel.set()`, waking obsolete-generation waiters immediately without affecting the next generation `active_gen = 2` that starts right afterward.

This listing stays deliberately within a single-process, in-memory scope to test watermark and generation state-machine invariants. It omits real network socket shutdowns (such as using `SHUT_RDWR` to wake blocked reads), hardware audio direct memory access (DMA) in-flight frames, and durable external-write ledgers. Real network stream aborts and cross-process cleanup boundaries are examined in Sects. 24.5 and 24.6.

### 24.3.3 Four frequent race conditions and irreversible boundaries

In interactive dialogue streams, user interrupts routinely interleave with natural completion, duplicate triggers, slow tool returns, and new-turn preemptions. Table 24.3 summarizes the timing signatures, failure consequences, and deterministic handling rules for four frequent races.

<a id="tab-24-3"></a>

**Table 24.3** Four frequent streaming interrupt races and deterministic handling rules

| Race condition | Timing signature | Consequence in flawed implementations | Deterministic handling rule |
| --- | --- | --- | --- |
| Cancel–complete race (`cancel_complete_race`) | Upstream producer finishes naturally a few milliseconds before cancellation arrives | State machine throws an invalid-transition error, or stale output overwrites the new UI | Authoritative order follows the first persisted server event; if the user already stopped, record useful tail loss transparently without writing back to the new UI |
| Duplicate cancel (`duplicate_cancel`) | User clicks Stop twice in succession, or voice activity detection and the Stop button fire 12 ms apart | The second cancel kills the newly started turn or raises duplicate connection-close errors | Bind cancel commands to target `(turn_id, generation_id)`; duplicate cancels for obsolete generations return an idempotent no-op |
| Late tool callback (`late_tool_callback`) | A tool from the prior turn returns a success response 95 to 210 ms after stop | Stale data enters the active dialogue context and contaminates new-turn reasoning | Intercept obsolete generations at callback entry via Eq. (24.3); bar injection into active context and write to the audit log only |
| Next-turn preemption (`next_turn_preempt`) | User submits a new question without clicking Stop first | Text from two turns interleaves, or two audio streams overlap | Synthesize an implicit out-of-band interrupt for the prior generation before admitting the new turn; strictly flush the old stream before starting the new one |

An engineering contract must also acknowledge two irreversible boundaries rather than making promises that physics or distributed execution cannot keep. First, chunks already painted to the screen or submitted to sound-card hardware DMA buffers (at most 1 in-flight audio frame) before the stop request arrived are physical history; stream cancellation can only prevent unplayed queued frames from rendering. Second, if a remote ticketing or payment interface committed to its database before cancellation arrived, stream cancellation can only halt further generation, release local connection handles, and keep the response out of the new turn; the system must retain `tool_already_committed=true`, notify the user explicitly, and proceed through the compensation or manual reconciliation paths in [Chapter 12](../part3/ch12_action_execution.md) and [Chapter 13](../part3/ch13_action_traces_recovery.md).

## 24.4 Five-timestamp interrupt latency decomposition and observability definitions

### 24.4.1 Five-timestamp model from the user's physical trigger

A common reporting error in streaming benchmarks is measuring the return time of an in-memory `cancel_token.set()` call and reporting that figure as “interrupt latency.” Such numbers typically fall below 1 ms while omitting input detection, control propagation, upstream shutdown, and buffer drainage—diverging by one to two orders of magnitude from the moment the user actually hears silence. Extending the phased cancellation accounting in [Chapter 22](ch22_orchestration_runtime.md), this chapter decomposes the streaming interrupt path into five independently recordable timestamps (Fig. 24.2):

- **$t_0$ (user physical trigger)**: the instant the user presses Stop or begins an effective spoken barge-in;
- **$t_1$ (ingress detection)**: the instant the frontend event handler or voice activity detection (VAD) recognizes the interrupt intent;
- **$t_2$ (control arrival)**: the instant the out-of-band cancellation signal reaches the upstream producer and all buffer stages, incrementing the active generation and flushing queued frames;
- **$t_3$ (upstream production stop)**: the instant the model stream or tool producer exits and releases its network connection and execution slot handles;
- **$t_4$ (visible stop)**: the instant the UI or playback sink finishes rendering the last stale chunk—the moment the user perceives complete silence.

Within a single clock domain, control propagation latency $T_{\mathrm{ctrl}}$, upstream production stop latency $T_{\mathrm{prod}}$, and end-to-end visible stop latency $T_{\mathrm{vis}}$ decompose as follows:

$$
\begin{aligned}
T_{\mathrm{ctrl}} &= t_2 - t_0 = (t_1 - t_0) + (t_2 - t_1), \\
T_{\mathrm{prod}} &= t_3 - t_0 = T_{\mathrm{ctrl}} + (t_3 - t_2), \\
T_{\mathrm{vis}}  &= t_4 - t_0 =
\begin{cases}
T_{\mathrm{ctrl}} + \tau_{\mathrm{in\text{-}flight}}, & \text{with out-of-band flush and generation fence } (\tau_{\mathrm{in\text{-}flight}} \le \tau_c), \\
\max\!\Big((t_1 - t_0) + Q_{\mathrm{rem}}\,\tau_c,\; t_{\mathrm{late}} - t_0\Big), & \text{without buffer flush or generation fence.}
\end{cases}
\end{aligned}
\tag{24.4}
$$

In Eq. (24.4), $\tau_{\mathrm{in\text{-}flight}}$ is the remaining playback duration of the single in-flight frame already inside the playback sink or hardware buffer at $t_2$; $Q_{\mathrm{rem}}$ is the count of remaining frames the consumer must drain sequentially when buffers are not flushed (including any frames produced after stop if upstream does not terminate); and $t_{\mathrm{late}}$ is the instant a late tool callback leaks into presentation when no generation fence is present. When collecting timestamps across client and server hosts, system clocks can drift relative to each other; distributed instrumentation should record client-side and server-side intervals separately, or sum monotonic deltas per host, rather than subtracting raw wall-clock readings across machines.

![Five-timestamp decomposition of user interrupt propagation from t0 to t4 and isolation of late tool callbacks via generation fencing](../../images/ch24/fig-24-02-interrupt-propagation-timeline-en.svg)

<a id="fig-24-2"></a>

**Fig. 24.2** Five-timestamp decomposition of user interrupt propagation and late-result isolation. Starting from the user action at $t_0$, the timeline separates control propagation, producer exit, and visible stop latency; stale tool callbacks arriving after $t_4$ are blocked from the next turn's context by the `generation_id` fence

### 24.4.2 Worked example: latency accounting under full-watermark backpressure and late callbacks

**Example 24.2. Five-timestamp decomposition under full-watermark backpressure and a late callback.** Consider two boundary parameter sets to evaluate how policies differ under Eq. (24.4):

1. **Full-watermark backpressure case.** Suppose the user triggers Stop at $t_0 = 210$ ms, ingress detection takes $t_1 - t_0 = 10$ ms, the 16-frame buffer is saturated ($Q = 16$), the consumer plays at $\tau_c = 35$ ms/frame, and upstream emits one frame every 8 ms.
   - Under **cancellation propagation only (no flush)**, the control signal experiences queueing delay under backpressure ($t_2 - t_1 = 18$ ms), giving $T_{\mathrm{ctrl}} = 28$ ms; upstream exits at an 8 ms checkpoint, so $T_{\mathrm{prod}} = 36$ ms. Because the 16 queued frames are never flushed, draining them one by one yields $T_{\mathrm{vis}} = 10 + 16 \times 35 = 570$ ms.
   - Under **out-of-band cancellation with generation fencing and flushing**, the out-of-band bus bypasses the saturated data queue ($t_2 - t_1 = 5$ ms), yielding $T_{\mathrm{ctrl}} = 15$ ms; early upstream abort yields $T_{\mathrm{prod}} = 19$ ms. Fifteen queued stale frames are flushed immediately, and only 1 frame already in hardware DMA finishes its remaining playback (capped at 6 ms in flight), resulting in $T_{\mathrm{vis}} = 15 + 6 = 21$ ms.
2. **Combined with a late tool callback.** Suppose the buffer holds only 4 frames ($\tau_c = 24$ ms), while an asynchronous query from the prior turn returns at $t_0 + 95$ ms. Even after the 4 queued frames are flushed, omitting the generation fence of Eq. (24.3) lets that late result cross into the new turn after $t_0 + 95$ ms, causing cross-turn contamination. With the fence enabled, the stale generation mismatches the active generation and is intercepted in constant time for audit logging, leaving the new turn uncontaminated.

This worked example shows that upstream stop speed $T_{\mathrm{prod}}$ and user-perceived stop speed $T_{\mathrm{vis}}$ are distinct engineering targets: optimizing only the former while neglecting intermediate queue flushing and generation filtering still exposes users to hundreds of milliseconds of residual output and cross-turn leakage under full watermarks or slow tools.

## 24.5 Three-tier controlled experiments and evidence boundaries

### 24.5.1 Discrete-event simulation design and 40 deterministic test cases

Streaming interrupts involve rare races that random live load tests seldom cover systematically. This section uses a three-tier validation: a deterministic discrete-event simulation first exercises 7 timing scenarios cleanly, after which local loopback HTTP/1.1 SSE and live LLM HTTPS/TLS SSE benchmarks add operating-system wall-clock measurements.

The first tier constructs 40 deterministic cancellation cases (`C24-01` through `C24-40`) spanning six scenario groups: 10 normal mid-stream interrupts (`C24-01` to `C24-10`, queue depth 2 to 6 frames, consumption period 22 ms); 8 full-queue high-watermark backpressure interrupts (`C24-11` to `C24-18`, queue depth 14 to 16 frames, consumption period 35 ms); 7 late tool callbacks (`C24-19` to `C24-25`, tool arriving 95 to 215 ms after stop); 5 duplicate cancellations (`C24-26` to `C24-30`, second cancel arriving 12 ms after the first); 5 cancel-after-tool-commit cases (`C24-31` to `C24-35`, external ticket already committed with callback delayed 65 ms); and 5 cancel–complete race and next-turn preemption cases (`C24-36` to `C24-38` where upstream finishes naturally at $t_0 + 4$ ms, and `C24-39` to `C24-40` testing next-turn preemption accompanied by an 80 ms late callback).

Three policies run on the exact same 40 timelines, producing 120 per-case logs:

1. `ui_only_stop`: flips only local UI stop state without notifying upstream, flushing buffers, or filtering callbacks.
2. `cancel_propagation_only`: propagates cancellation to the upstream producer and releases handles, without flushing intermediate buffers or enforcing a generation fence.
3. `cancel_plus_gen_and_flush`: enables high-priority out-of-band cancellation propagation, a monotonically increasing generation fence, and immediate flushing across all buffer stages.

A case passes only when all four acceptance criteria hold simultaneously: zero late-tool callback leakage, 100% upstream producer resource release, end-to-end visible stop latency $T_{\mathrm{vis}} \le 60.0$ ms, and idempotent duplicate cancellation.

### 24.5.2 Discrete-event simulation results and tail-latency trade-offs

Table 24.4 summarizes the complete metrics for the three policies across the 40 deterministic cases, and Fig. 24.3 plots the per-case distribution of end-to-end visible stop latency against the 60 ms acceptance threshold.

<a id="tab-24-4"></a>

**Table 24.4** Discrete-event simulation comparison across 40 deterministic timing cases

| Evaluation metric | `ui_only_stop` (UI only) | `cancel_propagation_only` (Cancel only) | `cancel_plus_gen_and_flush` (Full scheme) |
| --- | ---: | ---: | ---: |
| Cases passing all acceptance criteria (out of 40) | 0 / 40 | 2 / 40 | 40 / 40 |
| Visible stop latency P50 / P95 / Max ($t_4 - t_0$, ms) | 376.0 / 850.0 / 850.0 | 147.5 / 570.0 / 570.0 | 16.0 / 21.0 / 21.0 |
| Control propagation latency P50 / P95 ($t_2 - t_0$, ms) | 7.0 / 11.0 | 14.0 / 28.0 | 10.0 / 15.0 |
| Upstream production stop latency P50 / P95 ($t_3 - t_0$, ms) | 246.0 / 290.0 | 26.0 / 36.0 | 15.5 / 19.0 |
| Total stale chunks still rendered (frames) | 670 | 299 | 37 (at most 1 in-flight DMA frame per case) |
| Proactively flushed or fenced items (frames/callbacks) | 0 | 0 | 262 |
| Late tool callbacks leaked into next turn | 14 | 14 | 0 |
| Upstream producer resource release rate | 0.0% | 100.0% | 100.0% |
| External side effects faithfully retained in cancel-after-commit cases | 5 / 5 | 5 / 5 | 5 / 5 |
| Cases with useful tail loss under cancel–complete race | 0 | 0 | 3 (`C24-36` to `C24-38`) |

![End-to-end visible interrupt latency distributions across the three control policies in the 40-case discrete-event simulation against the 60 ms threshold](../../images/ch24/fig-24-03-interrupt-tail-latency-en.svg)

<a id="fig-24-3"></a>

**Fig. 24.3** Distribution of end-to-end visible interrupt latency across the three policies (generated from the 120 discrete-event simulation logs in Sect. 24.5.1). The dashed line marks the 60 ms interactive acceptance threshold; `cancel_propagation_only` halts upstream production yet leaves visible stop P95 at 570.0 ms because queues are not flushed and no generation fence is enforced, whereas `cancel_plus_gen_and_flush` keeps all 40 cases within 21.0 ms with zero leakage

Table 24.4 confirms the analytical decomposition in Sect. 24.4.2. The second policy, `cancel_propagation_only`, reduces upstream stop P95 from 290.0 ms to 36.0 ms and achieves 100.0% resource release, yet passes only 2 of 40 cases (the two shallowest-queue cases, `C24-05` at 50.0 ms and `C24-10` at 52.0 ms). The remaining 38 failures stem from three gaps. First, 299 unflushed stale frames keep draining, pushing visible stop P95 to 570.0 ms in full-watermark backpressure cases. Second, omitting a generation fence allows all 14 cases containing late tool returns (7 plain late callbacks, 5 cancel-after-commit cases, and 2 next-turn preemptions) to leak across turn boundaries. Third, in all 5 duplicate-cancellation cases (`C24-26` to `C24-30`), the second cancel arriving 12 ms later lacks a target-generation binding and terminates the newly started generation (`duplicate_cancel_idempotent = false`).

The full scheme `cancel_plus_gen_and_flush` proactively flushes or fences 262 stale items, brings visible stop P95 down to 21.0 ms (maximum 21.0 ms), passes 40/40 cases, and eliminates late-callback leakage. Its 37 rendered frames correspond to at most 1 in-flight hardware DMA frame per case across the 37 non-race cases. At the same time, the full scheme makes an explicit engineering trade-off visible: in the 3 cancel–complete race cases (`C24-36` to `C24-38`), upstream completed naturally at $t_0 + 4.0$ ms, yet the out-of-band flush still discarded 3 unrendered trailing frames per case, producing 3 cases of useful tail loss. For interactive voice and streaming interfaces, prioritizing rapid silence after an explicit user stop and transparently logging tail loss is generally preferable to finishing a stale reply against the user's stated intent. Across all three policies, all 5/5 cancel-after-commit cases retain complete records of committed external side effects without altering historical facts upon stream cancellation.

### 24.5.3 Real asynchronous streaming wall-clock measurements: local loopback and live LLM comparison

Discrete-event simulation tests complex races without jitter, but it does not exercise real event-loop scheduling, TCP socket aborts, or public-network Transport Layer Security (TLS) streaming. To complement it, this section adds two controlled wall-clock benchmarks recorded with `time.perf_counter()`, summarized in Table 24.5.

The first wall-clock tier is a **local loopback HTTP/1.1 SSE benchmark** ($n = 12$ per group, 36 runs total). A real asynchronous SSE server on `127.0.0.1` pushes 32 frames at 5 ms intervals (approximately 200 frames/s) using the DeepSeek multi-channel schema—including 3 `reasoning_content` frames, body `content` frames, and 2 `tool_calls` JSON fragments intentionally missing their closing brace—through a real bounded `asyncio.Queue` (capacity 16, high watermark 12, low watermark 4) into a slow consumer running at 24 ms/frame (approximately 41.7 frames/s). Each run triggers a mid-stream interrupt at 120 ms and injects a stale-generation asynchronous tool callback 55 ms after stop.

The second wall-clock tier is a **live model HTTPS/TLS SSE measurement** ($n = 5$ per group, 15 public-network calls total). Using environment-configured access to `gpt-6.2-astra` over an OpenAI-compatible HTTPS/TLS streaming endpoint (capped at 140 output tokens; measured TTFT across the 15 calls had P50 = 2,380.09 ms and P95 = 3,318.49 ms), each run triggers a mid-stream interrupt after receiving 20 real text deltas feeding a 25 ms/chunk consumer and injects a late tool callback 60 ms after stop. Both cancellation-enabled policies invoke socket `SHUT_RDWR` on the out-of-band path to wake the blocked TLS reader thread immediately. Neither measurement scripts nor saved logs record credentials or private host addresses.

<a id="tab-24-5"></a>

**Table 24.5** Wall-clock measurement summary for local loopback HTTP SSE and live `gpt-6.2-astra` HTTPS SSE

| Environment and wall-clock metric | `ui_only_stop` (UI only) | `cancel_propagation_only` (Upstream abort only) | `cancel_plus_gen_and_flush` (Full scheme) |
| --- | ---: | ---: | ---: |
| Local loopback HTTP SSE ($n = 12$ per group) | | | |
| End-to-end visible stop latency P50 / P95 / Max (ms) | 600.18 / 618.69 / 631.03 | 182.98 / 187.47 / 191.94 | 0.32 / 8.51 / 8.56 |
| Control propagation latency P50 / P95 (ms) | 0.01 / 0.02 | 0.01 / 0.01 | 0.03 / 0.03 |
| Upstream SSE production stop latency P50 / P95 (ms) | 467.25 / 490.68 | 0.49 / 0.63 | 0.52 / 0.70 |
| Stale chunks still rendered / proactively flushed (total frames) | 288 / 0 | 94 / 0 | 12 / 84 |
| Cumulative backpressure pause triggers | 23 | 0 | 0 |
| Partial tool JSON mis-executions / late callback leaks | 0 / 12 | 0 / 12 | 0 / 0 |
| Live `gpt-6.2-astra` HTTPS SSE ($n = 5$ per group) | | | |
| End-to-end visible stop latency P50 / P95 / Max (ms) | 2,172.06 / 2,414.25 / 2,426.89 | 130.92 / 439.00 / 513.66 | 9.66 / 28.55 / 29.44 |
| Control propagation latency P50 / P95 (ms) | 0.00 / 0.01 | 0.32 / 0.39 | 0.38 / 0.41 |
| Client HTTPS read-stream exit and socket-abort latency P50 / P95 (ms) | 1,810.93 / 1,910.62 | 0.27 / 2.32 | 0.29 / 1.76 |
| Unwanted post-stop chunks still received (total chunks) | 323 | 0 | 1 (in-flight during abort race) |
| Stale chunks still rendered / proactively flushed (total chunks) | 357 / 0 | 33 / 0 | 5 / 34 |
| Late async callback leaks | 5 / 5 | 5 / 5 | 0 / 5 |

Both wall-clock tiers exhibit the same structural ordering observed in the discrete-event simulation while adding concrete asynchronous and network behaviors. In local loopback HTTP SSE, all 36 runs achieved zero mis-executions of unclosed tool JSON fragments through closure validation. Under `ui_only_stop`, continued upstream pushing triggered 23 high-watermark backpressure pauses and drove visible stop P95 to 618.69 ms. Neither cancellation-enabled policy crossed the high watermark of 12 before the 120 ms interrupt (having skipped reasoning and unclosed tool frames), so neither triggered a backpressure pause. Even so, `cancel_propagation_only` closed the upstream connection within 0.63 ms yet still drained 94 queued frames, holding visible stop P95 at 187.47 ms alongside 12/12 late-callback leaks. The full scheme flushed 84 queued frames immediately, left only 1 in-flight frame per run (12 total), reduced visible stop P95 to 8.51 ms (maximum 8.56 ms), and eliminated leakage.

In the live public-network `gpt-6.2-astra` HTTPS SSE runs, rate mismatch and network bursts widened the gap further. Under `ui_only_stop`, the client received 323 unwanted chunks after stop and rendered 357 stale chunks, pushing visible stop P95 to 2,414.25 ms (maximum 2,426.89 ms). Under `cancel_propagation_only`, client-side socket shutdown stopped the local reader thread and reception at P95 = 2.32 ms (0 unwanted post-stop chunks), yet real model bursts left up to 17 residual chunks across the bounded queue and in-flight consumer in a single trial, raising natural-drain visible stop P95 to 439.00 ms (maximum 513.66 ms) with 5/5 late-callback leaks. The full scheme combined local TLS abort, generation advancement, and flushing of 34 queued chunks, bringing visible stop P95 down to 28.55 ms (P50 = 9.66 ms, maximum 29.44 ms—close to the 25 ms single-frame consumption floor) and cutting late-callback leaks to 0/5; a single chunk arrived inside the concurrent socket-abort window and was caught immediately by the generation fence and queue flush, illustrating microsecond-level races in real concurrent network I/O. Crucially, this metric in Table 24.5 measures local reader-thread exit and client TLS socket-abort latency; it does not by itself establish that the remote inference node or billing system ceased computation in the same millisecond.

### 24.5.4 Measurement definitions, reproducibility, and evidence boundaries

Tables 24.4 and 24.5 come from three test environments of different fidelity. Interpreting them requires observing each environment's evidence boundaries and avoiding cross-tier comparisons of raw numbers:

1. **Perception delay and clock scope.** The discrete-event simulation in Sect. 24.5.1 explicitly includes 4 to 10 ms of ingress detection delay $t_1 - t_0$, giving a full-scheme control propagation P95 of 15.0 ms. Both wall-clock benchmarks in Sect. 24.5.3 trigger $t_0$ in-process without microphone capture, VAD, or browser uplink latency, so in-process control propagation is only 0.03 to 0.41 ms. End-to-end voice deployments must add frontend input capture and uplink round-trip time back into the latency budget.
2. **Local injection and hardware scope.** In the live `gpt-6.2-astra` runs, upstream streaming generation, TTFT (P50 = 2,380.09 ms, P95 = 3,318.49 ms), TLS socket aborts, and unwanted post-stop chunk counts reflect real public-network execution, whereas the 25 ms consumer cadence and 60 ms late callback are injected by local coroutines to keep comparisons reproducible. Neither wall-clock setup exercises real browser WebAudio scheduling, sound-card driver DMA jitter, or multi-user cluster contention.
3. **Small-sample and server-billing limits.** The live HTTPS SSE benchmark is a single-host small sample ($n = 5$ per group). Table P95 values use the linear interpolation implemented in the harness and cannot estimate a stable population tail quantile. Public-network routing fluctuations and remote inference queueing strongly affect TTFT and burst accumulation on reruns (the TTFT range across the 15 trials exceeded 2 s); these percentiles describe this sample alone and do not constitute production SLA guarantees. Cross-run replication should follow the statistical reporting protocol in [Chapter 27](../part7/ch27_benchmarking_capacity.md). Moreover, aborting a client TLS socket stops local reads immediately and signals disconnect to the peer, whereas when the remote serving stack halts GPU decoding and how generated tokens are billed depend on the provider's disconnect-detection interval and billing terms.

## 24.6 Applying streaming flow control and interrupts to deployed services

### 24.6.1 Selecting streaming transport and buffering architectures by interaction pattern

In a deployed service, transport protocol and gateway topology directly determine whether backpressure can propagate upstream and whether cancellation signals can bypass queued data. Before choosing a pattern, clarify two constraints: whether the interaction requires a real-time client-to-server preemption channel, and whether reverse proxies or content delivery networks implicitly buffer small chunks. Table 24.6 compares five common streaming architecture patterns and their operational costs.

<a id="tab-24-6"></a>

**Table 24.6** Streaming transport and interrupt architecture patterns and their applicability

| Architecture pattern | Suitable interactive workload | Mechanisms and costs to specify |
| --- | --- | --- |
| HTTP SSE downlink + dedicated cancel endpoint | Text Q&A, code generation, unidirectional progress updates | Reverse proxies must explicitly disable response buffering; server must maintain an active-stream registry mapping cancel requests to upstream socket closure |
| WebSocket full-duplex framed channel | Mixed text and tool-confirmation dialogues, frequent mid-stream preemption | Application layer must separate high-priority control frames from ordinary data frames to avoid head-of-line blocking over a single TCP connection |
| WebRTC media tracks + control data channel | Real-time full-duplex voice and audiovisual dialogue, lossy networks | Supports immediate audio-track muting and packet-loss concealment, at higher operational complexity for signaling, NAT traversal, and edge media nodes |
| Cascaded streaming proxy gateway | Multi-model unification, platforms requiring centralized generation fencing and auditing | Gateway centrally assigns `generation_id`, couples downstream and upstream connection aborts, and enforces per-tenant rate limits; adds one proxy hop of latency |
| Asynchronous job + status event subscription | Long-running write tools or batch workflows | Moves lengthy execution out of the live interaction stream and pushes progress events only; interrupting the UI does not cancel the durable background job |

Three deployment pitfalls occur frequently in practice and should be addressed upfront. First, reverse proxies such as Nginx or cloud gateways enable response buffering by default, holding kilobytes before flushing to the browser and defeating carefully tuned application watermarks and millisecond flushes; streaming endpoints must disable proxy buffering explicitly in both gateway configuration and response headers. Second, when a browser's `EventSource` reconnects after recording a non-empty last event identifier, it sends `Last-Event-ID` [6](#ref-24-6); if reconnection happens after an interrupt and the start of a new turn, the server must verify `generation_id` as well to avoid replaying events from an invalidated generation. Third, under horizontal scaling across multiple instances, a user's HTTP cancellation request may land on a different gateway node from the one holding the active stream connection; session-affinity routing or cross-node control broadcast (such as a lightweight publish–subscribe channel) is required to deliver out-of-band cancellation to the host process owning the upstream socket. Deployment and operational governance are detailed in [Chapter 30](../part7/ch30_production_governance.md).

### 24.6.2 Deriving streaming verification scenarios from service objectives

Before shipping a streaming pipeline to production, acceptance testing cannot rely on mean TTFT or happy-path demonstrations alone. Reproducible verification inputs should target bounded memory, interrupt tail latency, race isolation, and side-effect honesty separately. Table 24.7 maps service objectives to design mechanisms and verification inputs.

<a id="tab-24-7"></a>

**Table 24.7** Streaming service objectives, design mechanisms, and verification inputs

| Service objective | Design mechanism | Input or fault to apply | Primary observables |
| --- | --- | --- | --- |
| Keep memory and backlog bounded under slow consumers | Bounded queues and high/low watermark hysteresis backpressure | Push producer-to-consumer rate ratio above 5:1 under sustained output | Queue-depth trajectory, backpressure pause/resume count, peak memory, absence of high-frequency oscillation |
| Stop quickly and silently on user interrupt | Out-of-band cancel bus, generation increment, and synchronized `Q1`/`Q2` flush | Trigger mid-stream interrupts under both normal flow and high-watermark saturation | Five-timestamp segment latencies, $T_{\mathrm{vis}}$ P95/P99, residual stale frame count |
| Prevent unclosed tool arguments and late callbacks from contaminating new turns | Closure-validation gate and callback-entry generation fence | Inject interrupts and delayed callbacks halfway through tool JSON output and before/after commit | Partial-tool mis-executions, late-callback leaks, audit-log completeness |
| Preserve state under duplicate cancels and next-turn preemption | Target-generation idempotent tokens and implicit stop-before-start | Issue two cancels 10 to 20 ms apart; send a new query directly without clicking Stop | New-turn survival rate, cross-turn text or audio interleaving count |
| Preserve committed external side effects faithfully | Write commit receipts and immutable event ledger | Trigger a stream interrupt immediately after a remote ticket commits to storage | `tool_already_committed` retention rate, UI disclosure, manual reconciliation entry point |

When tuning parameters iteratively, tie each observed metric to its specific control path. If reducing queue capacity lowers interrupt tail latency but causes playback stalls, check whether the low watermark $L_{\mathrm{low}}$ falls below the upstream network's jitter-recovery window. Conversely, if enlarging a client-side buffer to absorb weak-network jitter, verify that the client immediately discards its local unplayed buffer upon receiving an out-of-band interrupt frame; otherwise the jitter buffer converts directly into interrupt tail latency.

### 24.6.3 Locating streaming bottlenecks and interrupt anomalies from operational signals

Production logs should correlate the five timestamp anchors, instantaneous queue depth, backpressure state-flip counts, flushed frame counts, and generation-fence rejection counts by `(session_id, turn_id, generation_id)`. Recording only a single end-to-end duration cannot distinguish whether a slow stop came from failed upstream abort, unflushed queues, or reverse-proxy buffering. Table 24.8 summarizes five recurring diagnostic signal patterns and where to investigate.

<a id="tab-24-8"></a>

**Table 24.8** Common streaming operational signals and diagnostic paths

| Observed metric pattern | Hypothesis to verify | Further evidence to collect |
| --- | --- | --- |
| Both $T_{\mathrm{ctrl}}$ and $T_{\mathrm{prod}}$ are below 20 ms, yet $T_{\mathrm{vis}}$ reaches hundreds of milliseconds | Upstream halted quickly, but intermediate buffers were not flushed or a secondary queue exists in speech synthesis or the client | Inspect `Q1`/`Q2` flush counts, speech-synthesis cancel logs, and client playback queue length |
| $T_{\mathrm{ctrl}}$ grows sharply with traffic load or queue depth | Cancel signals share a FIFO channel with data frames and suffer head-of-line blocking under backpressure | Measure control-message queue wait, event-loop stalls, and reverse-proxy buffering settings |
| Backpressure pause and resume counts oscillate rapidly per unit time | Single-threshold backpressure is in use, or hysteresis width $L_{\mathrm{high}} - L_{\mathrm{low}}$ is too narrow | Plot queue depth $q(t)$ and compare Eq. (24.2) cooldown window against consumer jitter |
| Prior-turn tool data or stale fragments occasionally appear in a new turn's reply | Callback entry points or the client renderer lack a generation fence, or reconnection replayed obsolete events | Compare `generation_id` across enqueue, callback, and render logs against the active generation at each instant |
| Client rendering has stopped, yet model token billing and active concurrency keep climbing | Only the frontend was hidden or the browser closed its socket without the gateway cascading an upstream abort | Correlate client disconnect timestamps, gateway upstream socket-close timestamps, and provider billing records |

Every entry in Table 24.8 represents a hypothesis to verify rather than a foregone conclusion. Elevated $T_{\mathrm{vis}}$, for example, can stem either from unflushed server queues or from coarse audio-driver buffering on the user's device. Checking hop-by-hop timestamps isolates the layer where backlog actually forms, avoiding blunt timeout reductions or accidental drops of valid output.

Suppose a receipt for a ticket created during the prior turn arrives after the user interrupts speech playback. The playback queue should drop the stale turn's audio, while the business layer still reconciles the receipt under the original operation identifier. Sharing a single “discard all old messages” rule across both paths keeps stale audio silent at the cost of permanently losing evidence of an already-committed write. [Appendix C](../appendix_c_schemas.md#recovery-identity) separates the distinct scopes of output generation, execution authorization, and task revision.

## Chapter summary

Streaming lowers initial waiting time in interactive agents while introducing multi-channel boundaries, producer–consumer rate mismatches, and cross-stage interrupt races. Governing reasoning deltas, user-facing text chunks, tool-call events, and media audio chunks by their respective commit boundaries keeps unclosed structured arguments from triggering external side effects. Constraining asynchronous buffers with bounded capacities and high/low watermark hysteresis bands controls memory growth and suppresses high-frequency start–stop oscillation, yet neither backpressure nor stopping upstream production alone removes tail latency caused by draining queued frames.

Across the scenarios examined in this chapter, an out-of-band cancellation channel, a monotonically increasing generation fence, buffer flushing, and five-timestamp instrumentation jointly controlled visible stop latency and stale-result leakage. The three validation tiers demonstrate the effect of cancellation propagation, generation checks, and buffer cleanup within their respective scopes: the discrete-event simulation covers prescribed races, the local loopback benchmark exercises real asynchronous streams in that implementation, and the small live sample records client-side behavior against a specific endpoint. These results do not establish identical latency across arbitrary services or devices, nor do they prove that remote inference stops the instant a client aborts its socket. Content already played and remote writes already committed still require separate handling. The next chapter extends these flow-control and interruption mechanisms to multimodal dual-clock synchronization and real-time interaction coordination.

## References

<a id="ref-24-1"></a>

[1] DeepSeek-AI (2025) DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 22 Jan 2025. [https://arxiv.org/abs/2501.12948](https://arxiv.org/abs/2501.12948) (Verified 27 Nov 2026). Architectural background on staged generation of reasoning chains and final answers.

<a id="ref-24-2"></a>

[2] DeepSeek (n.d.) [Chat Completions API](https://api-docs.deepseek.com/api/create-chat-completion/). Streaming response, choices.delta.

<a id="ref-24-3"></a>

[3] Pipecat (n.d.) [Pipeline & Frame Processing](https://docs.pipecat.ai/guides/learn/pipeline).

<a id="ref-24-4"></a>

[4] LiveKit (n.d.) [Turn detection and interruptions](https://docs.livekit.io/agents/build/turns/).

<a id="ref-24-5"></a>

[5] Reactive Streams Initiative (n.d.) Reactive Streams Specification for Non-Blocking Backpressure (v1.0.4). [https://www.reactive-streams.org/](https://www.reactive-streams.org/) (Verified 27 Nov 2026). Specification foundation for asynchronous backpressure and explicit demand-driven pulling.

<a id="ref-24-6"></a>

[6] WHATWG (n.d.) HTML Living Standard — Server-Sent Events. [https://html.spec.whatwg.org/multipage/server-sent-events.html](https://html.spec.whatwg.org/multipage/server-sent-events.html) (Verified 27 Nov 2026). Standard for HTTP streaming event framing and reconnection.

<a id="ref-24-7"></a>

[7] Anthropic (2024) Building effective agents. Anthropic Engineering Blog, 19 Dec 2024. [https://www.anthropic.com/research/building-effective-agents](https://www.anthropic.com/research/building-effective-agents) (Verified 27 Nov 2026). Discussion of tool execution boundaries and controlled feedback loops.

<a id="ref-24-8"></a>

[8] Eddy W (Ed.) (2022) Transmission Control Protocol (TCP). IETF RFC 9293, Aug 2022. [https://datatracker.ietf.org/doc/html/rfc9293](https://datatracker.ietf.org/doc/html/rfc9293) (Verified 27 Nov 2026). Classical transport-layer principles for window-based flow control and backpressure stability.
