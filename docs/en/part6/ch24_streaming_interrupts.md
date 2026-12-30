# Chapter 24: Streaming Pipelines, Flow Control, and User Interrupts

## Abstract

Streaming allows users to receive part of a response while generation continues. Two questions then arise. How much output is waiting for presentation, and which fragments still belong to the active turn? Production and consumption rates govern the backlog. Turn state and commit boundaries determine whether a fragment remains eligible for use. This chapter derives the relation between queue depth and drain time and examines watermark backpressure, out-of-band cancellation, and generation checks.

A voice assistant illustrates why residual audio and late tool results require different responses. Five timestamps distinguish the end of user-visible output from producer exit. Forty deterministic simulations, local loopback measurements, and live streaming calls provide distinct evidence about event timing, connection behavior, and service response.

## Keywords

Streaming pipelines · Backpressure · User interrupts · Out-of-band cancellation propagation · Generation fencing · Visible stop latency

## 24.1 Streaming computation and incremental interaction

### 24.1.1 Units of generation, transmission, and commitment

Streaming lets a downstream stage process part of its input while the rest is still arriving. During response generation, the model completes a token, the client receives a message, and the user sees text at three distinct instants. Even at a constant decoding rate, a gateway that batches small messages or a client that waits for a full sentence changes when the user first sees content. The endpoint of a time-to-first-token (TTFT) measurement determines which part of the wait it explains. Model output, client receipt, and screen presentation call for separate timestamps.

Consider a constructed multi-hop breakdown: suppose model decoding emits the first token at 180 ms, an intermediate proxy buffers four tokens before flushing (adding 45 ms), network transit takes 25 ms, and the client waits 40 ms to assemble a synthesis-ready clause. Server-side TTFT reads 180 ms, while the time to first synthesis-ready clause reaches $180 + 45 + 25 + 40 = 290$ ms before speech synthesis and device startup begin. Monitoring only the model egress hides 110 ms of downstream delay.

A pipeline consists of processing stages and the channels between them. Each stage can change both the representation and the number of items. A decoder emits tokens, a protocol parser reconstructs events from bytes, a segmenter groups text fragments into sentences, and a synthesizer converts each sentence into multiple audio blocks. A network packet may contain part of one event or several events. Rates and queue depths become comparable only after the input and output units at each stage have been specified.

Whether a stage can act early depends on what later input could change. An append-only display can usually show characters as soon as they have been decoded. A speech synthesizer may benefit from waiting for punctuation to place a pause. Even when a prefix of a structured call parses successfully, subsequent input may alter the meaning of the request. The executor needs a reliable end-of-call signal and must check the scope of the operation against the complete arguments. A common transport can thus support consumers with distinct waiting requirements.

A **commit boundary** marks the point at which a stage releases a result for use and loses the ability to retract it unilaterally. The boundary depends on the operation. An application can erase text from the screen, but a user may already have acted on it. A remote service may have changed a record before the client reads the response. Discarding a fragment locally establishes only that local processing of the fragment has stopped.

Streaming has at least three points of commitment. A display can clear a message, but the user may already have read it. Once audio frames pass to a nonretractable device buffer, playback follows the hardware clock. An external database commit has business consequences. Reversing those consequences may require a compensating operation. Engineering designs must name each channel's commit boundary before optimizing latency.

### 24.1.2 Pipeline concurrency and control signals

Pipeline stages can work on different fragments at the same time. Suppose two stages take 10 ms and 30 ms per fragment, respectively, with one output per input. In the absence of queueing and transport overhead, the first fragment still needs 40 ms to traverse both stages. With a continuous supply of work, the second stage then finishes a fragment every 30 ms. For $n$ fragments, serial processing takes $40n$ ms and pipelined processing takes $40+30(n-1)$ ms. At $n=10$, serial execution takes 400 ms while pipelined execution takes 310 ms, saving 90 ms; overlap reduces total batch time while leaving the first fragment on the full path through both stages.

This calculation assumes concurrent stages, fixed service times, and sufficient input to keep the downstream stage supplied. If the second stage needs the entire batch before it can start, the benefit of overlap within that batch disappears. If the first stage runs continuously at peak rate, unfinished work accumulates between the stages. A larger buffer absorbs short bursts. The slower stage still limits sustained throughput.

A data channel carries content for consumption in order. A control channel carries demand, pause requests, and cancellations. Pausing generally preserves queued data for later use, whereas canceling a turn may invalidate its entire backlog. If a stop request must wait behind the content it invalidates, control delay peaks precisely when a prompt response matters most.

Scheduling control signals separately reduces that wait while creating a cross-channel ordering problem: a cancellation can overtake in-flight data fragments from the same turn, so each receiver must maintain a monotonic turn or generation identifier to reject stale fragments arriving after cancellation.

Granularity also changes the wait for initial output. Suppose fragments arrive every $\Delta t = 20$ ms and the sender batches $k = 4$ per call. The fragments wait 60, 40, 20, and 0 ms, respectively, adding $(k - 1)\Delta t / 2 = 30$ ms on average. With fixed call overhead, batching reduces call count to $1/k$, or one quarter, so batch size trades off call overhead and throughput within the interactive latency budget. This calculation assumes uninterrupted arrivals; a lone final fragment can wait indefinitely without a flush timer or end signal.

Revisable transcripts impose a separate semantic constraint. Provisional text can appear with a revision identifier. Incomplete tool arguments reaching a flush deadline can only be staged downstream. Displayed text admits replacement, while executing the arguments may cause an external effect. Transport latency and eligibility to act therefore require separate conditions.

### 24.1.3 Four incremental stream classes and commit boundaries

[Chapter 22](ch22_orchestration_runtime.md) examines how cancellation reaches a running task. [Chapter 23](ch23_sessions_events_state.md) defines session and turn identity. Streaming adds a decision at each consumer about whether an arriving fragment remains valid. The Pipecat pipeline [3](#ref-24-3) and the LiveKit Agents cascade [4](#ref-24-4) illustrate different ways to divide processing into stages. Table 24.1 classifies four types of increments by downstream use.

The DeepSeek-R1 paper discusses how reasoning traces and final answers are generated [1](#ref-24-1), whereas the serving interface governs which fields an application actually receives. In DeepSeek Chat Completions streaming responses, depending on the model and request options, a delta object can carry `reasoning_content`, `content`, or `tool_calls` [2](#ref-24-2). Server-Sent Events (SSE) specifies how event streams are framed and parsed [6](#ref-24-6), not the order in which those fields appear. A voice system additionally synthesizes audio chunks from speakable text. Tool design requires explicit invocation conditions and argument semantics [7](#ref-24-7); this chapter permits tool execution only after argument fragments assemble into a complete payload that passes schema and authorization checks.

<a id="tab-24-1"></a>

**Table 24.1** Presentation boundaries, commit conditions, and interrupt semantics for the four incremental stream classes

| Stream class | Typical protocol payload | Presentable or executable boundary | Handling required on interrupt | Irreversible scope |
| --- | --- | --- | --- | --- |
| Internal reasoning delta | SSE `reasoning_content` | Collapsible display in a controlled UI only; never a basis for authorization or business state | Stop rendering immediately and discard unread fragments | Already displayed text only; no external write state involved |
| User-facing text chunk | SSE `content` | Incremental rendering by token or punctuation; segmented into semantic clauses for synthesis | Stop incremental rendering immediately and flush pending clause buffers | Characters already rendered on screen may already have been seen by the user |
| Structured tool-call event | SSE `tool_calls` argument fragments | Must wait for fragment closure and pass JSON parsing, schema validation, and authorization before dispatch | Discard unclosed fragments immediately and forbid execution; route dispatched calls through cancellation and outcome reconciliation | Remote write operations already committed to storage before cancellation |
| Media audio chunk | 20–40 ms synthesized audio frames | Constrained by physical time: 1 s of audio requires 1 s of playback | Abort synthesis requests and flush the pending playback queue | In-flight frames already submitted to sound-card hardware buffers (in the simulation, at most 1 frame) |

Table 24.1 specifies the minimum interface requirements shared across chapters. Consistent with structured output validation in [Chapter 6](../part2/ch06_context_structured_outputs.md) and external side-effect semantics in [Chapter 12](../part3/ch12_action_execution.md), an unclosed tool-argument stream must not trigger an external write. If streaming fragments have arrived only up to `{"op":"create_ticket","amount":350` without a closing brace when the user interrupts, the parser must invalidate the incomplete invocation in full rather than guessing missing fields or submitting a partial ticket.

Within one Server-Sent Events transport, `reasoning_content` and `content` deltas also need separate routing by downstream role. Even when an upstream endpoint emits reasoning drafts before user-facing text, reasoning increments belong only in controlled diagnostic or collapsed display paths; they must not feed speech synthesis or act as tool-authorization evidence. A syntactically complete JSON object does not, by itself, establish that the protocol has finalized the invocation; until an explicit end-of-call signal arrives, subsequent chunks can still extend or modify the payload.

### 24.1.4 Revocable output across multiple buffers

A streaming path buffers data in several places. Servers may count tokens, network stacks count bytes, and devices count sample frames. For speech interruption, synthesized segments can first be expressed in playback time and then classified by whether they can be withdrawn. Speaking rate and pauses affect the mapping from text tokens to duration, so token counts cannot be added directly to audio frame counts.

Suppose successive segments of one turn occupy 120 ms on the server, 60 ms in the client application, and 40 ms on the device. If the first two layers can flush immediately, the device still plays its committed 40 ms. If the application can only stop accepting new data and continues forwarding its queue, residual playback can reach 100 ms. Identical backlogs produce different audible results.

This calculation assumes disjoint segments, continuous playback, and immediate control. In practice the same frame can appear in both send and receive buffers, and playback advances while cancellation propagates. For example, if a 20 ms audio frame has been copied into the device receive buffer while remaining in the application send queue, summing the two buffer durations counts those 20 ms twice and overstates audible residue.

Taking the union of media time intervals within a generation avoids counting replicas twice. To measure irreversible residue, retain only non-retractable copies already committed to hardware buffers or unflushable downstream stages as intervals $[a_i, b_i)$ on the playback timeline, then truncate at the active playback cursor $t_{\mathrm{eff}}$ when cancellation takes effect and take their union $\bigcup_i [a_i, b_i) \cap [t_{\mathrm{eff}}, \infty)$.

A constructed interval calculation illustrates the difference. Suppose hardware DMA holds the non-retractable interval $[0, 40)$ ms on the playback axis, the client application queue holds $[20, 100)$ ms (where $[20, 40)$ duplicates frames already copied into DMA), and the server holds $[100, 220)$ ms. Suppose cancellation takes effect at $t_{\mathrm{eff}} = 10$ ms and flushes the server and client queues. Adding the stage lengths gives $40 + 80 + 120 = 240$ ms. Even their union, $[0, 220)$ ms, includes audio that can still be discarded. Only the hardware copy $[0, 40)$ ms is irrevocable. After excluding the part already played at 10 ms, the residual interval is $[10, 40)$ ms, or 30 ms.

## 24.2 Rate mismatch, bounded buffering, and hysteresis backpressure

### 24.2.1 Backlog model under producer–consumer rate mismatch

Production and consumption rates must use the same unit at the same queue boundary. There is no fixed conversion between generated tokens per second and audio frames played per second. For variable-duration blocks, summing their unplayed durations estimates the remaining wait at normal playback speed. With equal frame durations, the frame count suffices to describe this workload.

Let a single buffer stage have bounded capacity $B$ (in frames or chunks), offered upstream arrival rate $r_p$ (frames/s), and downstream consumption rate $r_c$ (frames/s, with per-frame consumption period $\tau_c = 1/r_c$). Over a pre-saturation interval $[0, t]$ of continuous arrivals without backpressure or proactive drops, the backlog depth $Q(t)$ evolving from initial depth $Q(0)$ and the natural drain time $T_{\mathrm{drain}}$ required after upstream input stops at time $t_s$ satisfy

$$
Q(t) = \min\!\Big(B,\;\max\big(0,\; Q(0) + (r_p - r_c)\,t\big)\Big),
\qquad
T_{\mathrm{drain}}(Q) = Q\,\tau_c = \frac{Q}{r_c}.
\tag{24.1}
$$

Once the queue reaches capacity $B$, excess arrivals must block, be rejected, or spill into another buffer; the cap in Eq. (24.1) tracks only what stays inside this stage. For an unbounded queue, Eq. (24.1) corresponds to $B \to \infty$: whenever $r_p > r_c$, both backlog depth $Q(t)$ and natural drain time $T_{\mathrm{drain}}$ grow linearly with elapsed time. Equation (24.1) assumes approximately stationary rates over a short window; three practical deviations routinely push observed latency above this baseline estimate.

First, model decoding and network framing arrive in bursts: emitting 20 chunks within 50 ms followed by a 150 ms pause matches a steady mean rate while creating transient queue spikes. Second, hidden upstream buffers defeat local clipping: capping an application queue at $B$ while overflowing excess arrivals into large or dynamically expanding OS socket buffers, or uncapped application-layer proxy queues, keeps local depth flat while end-to-end delay grows. Third, Eq. (24.1) assumes positive consumption, no further arrivals, and no flushing, excluding the remaining playback time of a frame already active on the device.

**Example 24.1. How rate mismatch pushes cancellation latency beyond half a second.** Suppose offered upstream streaming arrives at $r_p = 125$ frames/s (1 frame every 8 ms on average) and downstream speech playback consumes at $\tau_c = 35$ ms/frame ($r_c \approx 28.57$ frames/s), yielding a net backlog rate of $r_p - r_c \approx 96.43$ frames/s. With an unbounded queue, $t = 0.20$ s of continuous arrivals accumulates roughly 19.29 frames under a continuous fluid approximation (675 ms to drain), or 19 discrete whole frames requiring $19 \times 35 = 665$ ms to drain.

Even with a hard capacity limit $B = 16$ frames, the queue saturates in $16 / 96.43 \approx 0.166$ s. Suppose ingress detects Stop at $t_1 = 10$ ms on a frame boundary, with 16 frames left to play. Halting production leaves those frames in the buffer. Draining them takes $T_{\mathrm{drain}}(16) = 16 \times 35 = 560$ ms. The visible stop latency is therefore $10 + 560 = 570$ ms, as in Example 24.2.

Example 24.1 establishes a key engineering conclusion: a bounded queue alone caps memory but does not automatically eliminate drain latency. Keeping memory bounded while maintaining responsive interrupts requires designing runtime backpressure throttling and interrupt-time queue flushing as separate, coordinated mechanisms.

Buffer capacity $B$ is therefore constrained by drain limits. Keeping the 35 ms cadence of Example 24.1, raising $B$ from 16 to 64 frames absorbs a fourfold longer burst, yet without interrupt-time flushing it also quadruples saturation drain latency from $16 \times 35 = 560$ ms to $64 \times 35 = 2,240$ ms. Enlarging queue capacity protects stop responsiveness only when paired with millisecond-scale flushing on interrupt.

### 24.2.2 High/low watermark hysteresis backpressure and buffering contracts

Drawing on Transmission Control Protocol (TCP) sliding-window flow control [8](#ref-24-8) and the Reactive Streams non-blocking backpressure specification [5](#ref-24-5), when downstream consumption lags upstream output, the buffer layer should signal the producer to pause pulling, a mechanism known as *backpressure*. Using a narrow one-frame hysteresis band (for instance, pausing at 12 frames and resuming at 11 frames) causes every single consumed frame to toggle production on and off, driving upstream coroutines, socket reads, and the scheduler into high-frequency oscillation.

Production designs instead define a hysteresis band bounded by a **high watermark** $L_{\mathrm{high}}$ and a **low watermark** $L_{\mathrm{low}}$: when queue depth $q$ reaches $q \ge L_{\mathrm{high}}$, the buffer sets a pause flag and stops pulling from upstream; it stays paused until consumption drains the queue to $q \le L_{\mathrm{low}}$, at which point backpressure is released. Listing 24.1 implements lazy watermark detection on the next push, setting `paused` when the thirteenth push attempt observes depth at $L_{\mathrm{high}}$. Watermark parameters first satisfy the ordering and hysteresis constraints

$$
0 < L_{\mathrm{low}} < L_{\mathrm{high}} \le B,
\qquad
\Delta_{\mathrm{hyst}} = L_{\mathrm{high}} - L_{\mathrm{low}} \ge 1,
\qquad
T_{\mathrm{cool}} = \frac{L_{\mathrm{high}} - L_{\mathrm{low}}}{r_c} = \Delta_{\mathrm{hyst}}\,\tau_c.
\tag{24.2}
$$

In Eq. (24.2), $T_{\mathrm{cool}}$ denotes the nominal pause duration. With continuous consumption at a constant rate and no arrivals during the pause, the nominal time from the high to the low watermark is $\Delta_{\mathrm{hyst}}/r_c$ seconds. In-flight arrivals can extend it, and with discrete frames the first dequeue may follow right after the pause, so frame phase also matters.

Two additional physical timing constraints bound the watermarks. To prevent underflow, the low watermark reserve must satisfy $L_{\mathrm{low}}\tau_c \ge T_{\mathrm{resume}}$, covering the wait from releasing backpressure to receiving the first new frame. Headroom above the high watermark must cover the maximum arrivals within the pause-propagation window $T_{\mathrm{prop}}$; when upstream arrivals are bounded by a peak rate $r_p^{\max}$, this reads $B - L_{\mathrm{high}} \ge \lceil r_p^{\max} T_{\mathrm{prop}} \rceil$, whereas estimating with the mean rate $r_p$ assumes no additional burst arrives during propagation.

With $B=16$, watermarks of 12 and 4, and 24 ms per frame, the nominal drain interval is 192 ms, the reserve is 96 ms, and four slots remain free. If resumption takes 120 ms, playback may stall for about 24 ms even though the buffer did not overflow.

Multi-turn dialogue introduces an additional coupling hazard: cross-generation backpressure. The first failure mode is an inherited pause state. Suppose generation $g$ fills `Q1` to $L_{\mathrm{high}} = 12$, sets the pause flag, and clears the allow signal, after which an interrupt advances to generation $g+1$ and flushes `Q1`. If the interrupt handler fails to reset the pause flag and reopen the allow signal atomically, the new producer for generation $g+1$ stalls indefinitely on an empty queue.

The second failure mode is throttling through stale shared-queue occupancy. If downstream speech buffer `Q2` retains 12 stale frames from generation $g$ instead of flushing upon generation increment, `Q2` stays above $L_{\mathrm{low}} = 4$ and keeps applying backpressure to `Q1`. Unflushed backlog from generation $g$ then throttles generation $g+1$'s first sentence, turning single-turn flow control into cross-turn latency interference.

In a cascaded `Q1`-to-`Q2` pipeline, backpressure propagates upstream across stages. When `Q2` hits its high watermark and pauses synthesis ingestion, `Q1` keeps admitting tokens from `Q0` until `Q1` also reaches its high watermark and stalls upstream pulls. On interrupt, flushing `Q2` alone without first fencing the obsolete generation, flushing both `Q1` and `Q2` in coordinated order, and resetting both pause flags lets residual stale text in `Q1` refill `Q2` right after the flush, exposing the new generation to both mixed output and lingering backpressure.

![Streaming pipeline and out-of-band cancellation diagram. The upper Data flow and backpressure track links Producer, bounded buffer Q1 (with watermark feedback to pause and resume the producer), TTS and Q2, and Presentation. Below, a horizontal Interrupt bus carrying CancelToken bypasses both FIFO queues to signal all four stages and drive three coordinated actions—fencing old output by advancing generation, stopping the producer to free resources, and flushing both queues—above a note that already-played audio cannot be recalled and committed remote writes still need review.](../../images/ch24/fig-24-01-streaming-pipeline-buffers-en.svg)

<a id="fig-24-1"></a>

**Fig. 24.1** Streaming pipeline, watermarked buffers, and out-of-band interrupt bus from model to UI and playback sink. Upstream multi-channel streams pass through bounded watermarked buffer `Q1` and media chunk queue `Q2` to presentation sinks; hitting the high watermark applies backpressure upstream, while user interrupts travel over the lower out-of-band bus to bypass FIFO queues and reach all stages directly

As Fig. 24.1 illustrates, an end-to-end streaming chain spans multiple buffer boundaries, each requiring an explicit capacity, backpressure action, cancellation flush rule, and owning component rather than being lumped into a single opaque queue. Table 24.2 specifies the governance contract for each layer. The 320–560 ms span for 16 items in `Q2` reflects 20–35 ms application-layer synthesized audio blocks (matching the 22 ms and 35 ms cadences used in the simulation, distinct from the broader 20–40 ms range in Table 24.1 and from device-layer hardware sample frames).

<a id="tab-24-2"></a>

**Table 24.2** Buffer governance contract across stages of a streaming pipeline

| Buffer stage | Typical capacity and watermarks | Backpressure policy | Cleanup action on cancellation | Owning component |
| --- | --- | --- | --- | --- |
| Model SSE parse buffer (`Q0`) | Capacity 8 frames; high 6, low 2 | Pause reading the network socket to trigger transport-layer receive-window flow control | Close upstream stream connection and discard unclosed tool JSON fragments | Model streaming adapter |
| Text segmentation and action routing buffer (`Q1`) | Capacity 16 frames; high 12, low 4 | Set backpressure pause flag and notify upstream to pause pulling | Flush immediately by obsolete `generation_id` | Stream coordinator (this chapter) |
| Speech synthesis and audio chunk buffer (`Q2`) | Capacity 16 frames (approx. 320–560 ms of audio); high 12, low 4 | Pause feeding new clauses to the speech synthesizer | Abort synthesis requests, reset word-level timestamps, and flush pending playback queue | Media subsystem (Chapter 25) |
| Client presentation and sound-card DMA buffer | 1 to 2 frames at minimum hardware granularity | Cannot backpressure upstream; drop stale frames directly | Stop writing new frames; in the simulation, at most 1 audio frame already in sound-card DMA plays to completion | Frontend UI and playback sink |

Backpressure propagation has protocol limits. When `Q1` applies backpressure to `Q0` and pauses socket reads, TCP receive-window shrinkage does slow the remote sender [8](#ref-24-8), yet commercial LLM gateways typically enforce write timeouts or internal server-side buffers, so holding reads paused for too long can cause the server to terminate the connection. Watermark backpressure is therefore suited to absorbing transient rate fluctuations rather than suspending upstream inference connections indefinitely; if downstream stalls outlast the gateway's keepalive window, the coordinator should cancel or transition to an asynchronous job instead of relying on transport windows to stall indefinitely.

## 24.3 Out-of-band cancellation propagation, generation fencing, and race handling

### 24.3.1 Out-of-band control channel and generation-fence admission

If interrupt signals share a FIFO queue with queued audio, deeper audio backlogs delay cancellation precisely when fast stopping matters most. Pipecat assigns `InterruptionFrame` to high-priority system frames, with ordering still preserved within the same priority class, while data frames and control frames are processed sequentially in normal queues [3](#ref-24-3). LiveKit Agents provides configurable interruption policies [4](#ref-24-4). Neither mechanism by itself guarantees that every buffer stage empties at the same instant. Following the control-plane and data-plane separation in [Chapter 22](ch22_orchestration_runtime.md), this chapter invalidates the old generation first and then cancels work that can still be aborted. Even if a chunk arrives after the cancellation signal, the playback output rejects it by generation.

The `session_id` from [Chapter 23](ch23_sessions_events_state.md) alone cannot isolate old and new outputs on a low-latency stream: within one session, a user may regenerate the same turn mid-stream or preempt directly into a new turn. Every streaming chunk and asynchronous tool call must therefore be bound at creation time to an immutable identity tuple $(\texttt{session\_id},\, \texttt{turn\_id},\, \texttt{generation\_id},\, \texttt{seq},\, \texttt{channel})$, where `generation_id` is a monotonically increasing output generation counter $g \in \mathbb{Z}^+$ within the session. Whenever the out-of-band control channel accepts a stop, regeneration, or new-turn preemption request, the coordinator atomically increments the active generation $g_{\mathrm{act}}$ by 1.

Let the session's active identity be $(s_{\mathrm{act}}, g_{\mathrm{act}})$, and let any event $e$ arriving at a downstream buffer, renderer, or tool callback entry point carry source identity $(s_e, g_e)$ together with an executable completeness flag $c_e \in \{0, 1\}$. For text and audio chunks $c_e = 1$; for tool-call events, $c_e = 1$ holds only when argument fragments have closed and passed schema and authorization checks. The **generation-fence** admission predicate is defined as

$$
\mathcal{A}(e;\, s_{\mathrm{act}}, g_{\mathrm{act}})
= \mathbb{I}\!\left[\, s_e = s_{\mathrm{act}} \;\land\; g_e = g_{\mathrm{act}} \;\land\; c_e = 1 \,\right].
\tag{24.3}
$$

Equation (24.3) governs execution and commit boundaries where both active generation and completeness ($c_e = 1$) must hold; upstream staging and assembly buffers instead apply generation-only admission, holding incomplete deltas ($c_e = 0$) for the active generation while still rejecting obsolete generations. Equation (24.3) relies on two runtime preconditions: first, $g_{\mathrm{act}}$ must advance monotonically and remain consistently visible across readers and writers within the session rather than splitting across stale caches; second, no cancellable gap may separate the admission check from the downstream state write.

If a consumer passes the check at time $t$ and suspends on another coroutine or I/O operation while cancellation advances $g_{\mathrm{act}}$ at $t + \delta$, resuming directly into a write delivers stale data into the new turn. Local state can be protected by serializing the check and write in one step or by conditioning the write on the version. Cross-process commits require cooperation from the receiver. Late results stay out of the active context, while evidence of external effects remains available for reconciliation. A cancellation also carries a target generation; requests targeting an earlier generation execute as idempotent no-ops.

In production pipelines, generation fencing must guard every boundary that mutates visible or business state, including queue enqueue, audio playback submission, conversation-memory writes, and asynchronous tool callbacks, rather than sitting solely at network ingress. If any intermediate stage strips `generation_id` while segmenting text or encoding audio frames, downstream components lose the ability to reject stale chunks that had already crossed ingress before cancellation arrived.

### 24.3.2 Residual playback and late results in a voice assistant

Consider a constructed scenario. An enterprise policy assistant supports streaming text rendering, streaming speech playback, and travel-expense ticket tool calls. Product requirements call for delivering the first token and the first spoken sentence as soon as possible after a query, while letting the user click Stop or barge in at any time so stale output falls silent within tens of milliseconds and does not leak into the next answer. The initial implementation assumes that resetting the frontend button and hiding the active message bubble completes cancellation, and that backend tasks will exit automatically once the browser closes the stream connection.

A voice query exposes the flaw in that assumption. A user asks, “Look up the 2026 overseas business-travel lodging cap and draft an expense ticket.” The model begins streaming explanatory text to the speech synthesizer while issuing a slower overseas-policy lookup tool call. At 150 ms, the user realizes they named the wrong destination and immediately barges in to ask about domestic travel instead. The interface switches to “Stopped” at once, yet the speaker keeps playing eight queued audio segments, each containing several frames, for nearly a second.

After 95 ms, the stale overseas-policy tool returns. Because the backend callback entry point does not verify the turn generation, the overseas lodging cap is written directly into the active domestic-travel context, causing the new answer to cite the wrong region's limit. Hiding the UI bubble alone leaves client display state, backend inference compute, and external tool callbacks out of sync.

Comparing timestamps across the model producer, parse buffer, speech-synthesis queue, playback output, and tool callback isolates three independent failure points. First, the frontend state transition produced no cancellation signal propagating downstream, so the upstream model and speech synthesizer kept consuming compute and enqueuing new chunks. Second, an unflushed first-in, first-out (FIFO) queue sat between the producer and playback output; even if upstream production stopped, queued audio chunks still drained one by one at a fixed physical cadence. Third, asynchronous tool callbacks and streaming chunks lacked a monotonic generation identifier and admission filter, allowing late results to cross turn boundaries.

The two effects can occur independently. Flushing pending audio still allows a late lookup to change the evidence for the new turn. Checking the generation only at the tool callback leaves stale audio playing. Evaluation therefore requires both the playback time of the last old frame and a record of the results admitted to the new turn. Producer exit is a third, distinct observation, foreshadowing the three-policy comparison in Sect. 24.5.

### 24.3.3 Minimal runnable implementation: watermark backpressure, out-of-band interrupts, and generation fencing

Listing 24.1 models one session with a single producer and a single consumer on one event loop. The queue carries text. A separate path receives results from an authorized read-only policy query. A protocol adapter correlates requests, assembles messages, and sets `final` on receipt of the end event. A parseable JSON prefix alone cannot establish completeness. The receiver checks generation, completion, fields, and values without invoking a tool.

The local and upstream paths stop at different times. The synchronous `interrupt()` method advances `active_gen`, clears `accepted_results` and drains queued chunks without yielding to the event loop. The old cancellation event wakes a producer waiting under backpressure. That producer exits asynchronously when `push()` returns `False`.

```python
import asyncio
from dataclasses import dataclass
import json

@dataclass(frozen=True)
class Chunk:
    generation_id: int
    seq: int
    payload: str

class BoundedInterruptibleStream:
    def __init__(self, cap: int = 16, high: int = 12, low: int = 4) -> None:
        if not 0 < low < high <= cap:
            raise ValueError("expected 0 < low < high <= cap")
        self.queue: asyncio.Queue[Chunk] = asyncio.Queue(maxsize=cap)
        self.high, self.low = high, low
        self.active_gen = 1
        self.cancel_event = asyncio.Event()
        self.bp_allow = asyncio.Event()
        self.bp_allow.set()
        self.paused = False
        self.bp_pauses = self.bp_resumes = 0
        self.flushed = 0
        self.accepted_results: list[dict] = []
        self.stale_count = 0
```

Concatenate the blocks in order with class indentation intact. Inside `push()`, three details govern the upstream exit path: capture the current generation's cancellation event in local variable `gen_cancel` before suspending, race `bp_allow.wait()` against `gen_cancel.wait()` via `asyncio.wait(..., FIRST_COMPLETED)`, and cancel plus await both helper tasks in `finally` to prevent task leaks. Regardless of which event triggers wakeup, the post-wait guard rechecks both generation and `gen_cancel` so no stale chunk slips into the queue during a concurrent wakeup.

```python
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
            tasks = (wait_bp, wait_cancel)
            try:
                await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
            if chunk.generation_id != self.active_gen or gen_cancel.is_set():
                return False
        self.queue.put_nowait(chunk)
        return True

    async def pull(self) -> Chunk:
        chunk = await self.queue.get()
        self.queue.task_done()  # Queue tracks handoff only.
        if self.paused and self.queue.qsize() <= self.low:
            self.paused = False
            self.bp_resumes += 1
            self.bp_allow.set()
        return chunk
```

`interrupt()` serves as the atomic entry point for stopping local presentation and resetting cross-generation flow state. It first checks `target_gen` so duplicate cancels targeting obsolete generations return `False` idempotently, then increments `active_gen`, swaps in a fresh `cancel_event` while signaling only `old_cancel`, and flushes `accepted_results` along with every queued chunk. Because a suspended old producer inside `push()` captured its event in local variable `gen_cancel`, it wakes on `old_cancel` and exits at the generation recheck without disturbing the new generation; resetting `paused = False` and calling `bp_allow.set()` simultaneously keeps the next generation from deadlocking on an empty queue and prevents shallow-queue `pull()` calls from inflating `bp_resumes`.

`admit_result()` implements Eq. (24.3) as a four-stage validation check: verify generation first and increment `stale_count` on mismatch, enforce the protocol `final` flag second to reject partial prefixes, parse JSON and validate the exact key whitelist third, and verify exact runtime integer type (`type(...) is int`) fourth because Python's `bool` subclasses `int`. Extending this path to side-effecting tool dispatch requires persisting an operation identifier to an external reconciliation ledger before the network call leaves, so `interrupt()` clearing transient turn memory does not erase pending remote receipts.

```python
    def interrupt(self, target_gen: int) -> bool:
        if target_gen != self.active_gen:
            return False
        old_cancel = self.cancel_event
        self.active_gen += 1
        self.cancel_event = asyncio.Event()
        old_cancel.set()
        self.accepted_results.clear()
        while not self.queue.empty():
            self.queue.get_nowait()
            self.queue.task_done()
            self.flushed += 1
        self.paused = False
        self.bp_allow.set()
        return True

    def admit_result(self, gen: int, raw: str, *, final: bool) -> bool:
        if gen != self.active_gen:
            self.stale_count += 1
            return False
        if not final:
            return False
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return False
        if not isinstance(data, dict) or set(data) != {"policy", "limit"}:
            return False
        if data["policy"] not in ("domestic", "overseas"):
            return False
        if type(data["limit"]) is not int or data["limit"] <= 0:
            return False
        self.accepted_results.append(data)
        return True
```

The demonstration exercises watermark pausing, low-watermark resumption, structured admission filtering, and out-of-band interruption on one event loop. If only the consumer could unblock a producer via `pull()`, stopping consumption on interruption could strand the old producer indefinitely.

```python
async def demonstrate() -> None:
    stream = BoundedInterruptibleStream(cap=16, high=12, low=4)

    for seq in range(12):
        ok = await stream.push(Chunk(1, seq, f"tok-{seq}"))
        assert ok
    blocked_1 = asyncio.create_task(stream.push(Chunk(1, 12, "tok-12")))
    await asyncio.sleep(0)
    assert stream.paused and stream.bp_pauses == 1
    for _ in range(8):
        await stream.pull()
    resumed = await blocked_1
    assert resumed
    assert not stream.paused and stream.bp_resumes == 1 and stream.queue.qsize() == 5

    result = '{"policy":"overseas","limit":2200}'
    assert not stream.admit_result(1, result, final=False)
    assert not stream.admit_result(1, result[:-1], final=True)
    assert not stream.admit_result(1, '{"policy":"domestic","limit":true}', final=True)
    assert stream.admit_result(1, result, final=True)

    for seq in range(13, 20):
        ok = await stream.push(Chunk(1, seq, f"tok-{seq}"))
        assert ok
    blocked_2 = asyncio.create_task(stream.push(Chunk(1, 20, "tok-20")))
    await asyncio.sleep(0)
    assert stream.paused and stream.bp_pauses == 2
    interrupted = stream.interrupt(target_gen=1)
    assert interrupted
    accepted = await blocked_2
    assert not accepted
    assert stream.active_gen == 2 and stream.flushed == 12 and stream.queue.empty()
    assert stream.interrupt(target_gen=1) is False and stream.active_gen == 2

    assert not stream.accepted_results
    assert not stream.admit_result(1, result, final=True)
    assert stream.stale_count == 1
    current = '{"policy":"domestic","limit":600}'
    assert stream.admit_result(2, current, final=True)
    assert stream.accepted_results == [json.loads(current)]

if __name__ == "__main__":
    asyncio.run(demonstrate())
```

*Listing 24.1 Minimal asynchronous implementation of high/low watermark hysteresis backpressure, out-of-band cancellation wakeup, queue flushing, and generation fencing (Python 3.11+ standard library).*

The thirteenth push observes a depth of 12 and pauses. Eight pulls bring the queue down to the low watermark of four. The pending push resumes and raises the depth to five. During the second pause, `interrupt(target_gen=1)` advances to generation 2 and wakes the blocked push, which returns `False`. Repeating the cancellation also returns `False`. Stale results increment `stale_count`, while generation 2 results pass.

This minimal implementation relies on a single-producer precondition: `push()` does not yield between its post-wakeup generation check and `put_nowait()`, so no other coroutine can claim the remaining queue slot in between. With capacity 16 and low watermark 4, twelve slots are free upon resumption, so two waking producers alone will not immediately overflow the queue. Under broader multi-producer concurrency, however, if more waking producers contend than free slots remain, or if other writers consume the remaining headroom before a resumed coroutine calls `put_nowait()`, a subsequent non-blocking enqueue raises a queue-full exception; multi-producer implementations must therefore recheck available capacity in a loop or reserve slots atomically.

Dequeue marks handoff only. A consumer that suspends after `pull()` and before painting the UI or feeding the audio device must recheck `chunk.generation_id == active_gen` right at the presentation commit point. A consumer waiting on an empty queue can serve the next generation until the caller cancels it at session shutdown. Only transient in-memory context is cleared; durable receipts for external writes belong in a separate store. Run the assertions with Python optimization disabled. They establish no timing guarantees for network shutdown or device silence.

### 24.3.4 Four frequent race conditions and irreversible boundaries

In interactive dialogue streams, user interrupts routinely interleave with natural completion, duplicate triggers, slow tool returns, and new-turn preemptions. Table 24.3 summarizes the timing signatures, failure consequences, and deterministic handling rules for four frequent races.

<a id="tab-24-3"></a>

**Table 24.3** Four frequent streaming interrupt races and deterministic handling rules

| Race condition | Timing signature | Consequence in flawed implementations | Deterministic handling rule |
| --- | --- | --- | --- |
| Cancel–complete race (`cancel_complete_race`) | Upstream producer finishes naturally a few milliseconds before cancellation arrives | State machine throws an invalid-transition error, or stale output overwrites the new UI | Authoritative order follows the first persisted server event; if the user already stopped, record useful tail loss transparently without writing back to the new UI |
| Duplicate cancel (`duplicate_cancel`) | User clicks Stop twice in succession, or voice activity detection and the Stop button fire 12 ms apart | The second cancel kills the newly started turn or raises duplicate connection-close errors | Bind cancel commands to target `(turn_id, generation_id)`; duplicate cancels for obsolete generations return an idempotent no-op |
| Late tool callback (`late_tool_callback`) | A tool from the prior turn returns a success response 95 to 215 ms after stop | Stale data enters the active dialogue context and contaminates new-turn reasoning | Intercept obsolete generations at callback entry via Eq. (24.3); bar injection into active context, record to the audit log, and route external writes to reconciliation by original operation ID |
| Next-turn preemption (`next_turn_preempt`) | User submits a new question without clicking Stop first | Text from two turns interleaves, or two audio streams overlap | Synthesize an implicit out-of-band interrupt for the prior generation before admitting the new turn; strictly flush the old stream before starting the new one |

An engineering contract must also acknowledge two irreversible boundaries rather than making promises that physics or distributed execution cannot keep. First, chunks already painted to the screen or submitted to sound-card hardware DMA buffers (at most 1 in-flight audio frame in the simulation) before the stop request arrived are physical history; stream cancellation can only prevent unplayed queued frames from rendering.

Second, if a remote ticketing or payment interface committed to its database before cancellation arrived, stream cancellation can only halt further generation, release local connection handles, and keep the response out of the new turn. Late callbacks for dispatched external writes are barred from active turn context by generation, yet they must not end in an audit log alone: the system must retain `tool_already_committed=true`, notify the user explicitly, and route reconciliation by the original operation identifier through the compensation or manual review paths in [Chapter 12](../part3/ch12_action_execution.md) and [Chapter 13](../part3/ch13_action_traces_recovery.md).

Conflating transport stream cancellation with business compensation either drops receipts without notice, leaving orphaned tickets, or erases committed facts from the audit ledger.

In voice interfaces, duplicate cancellations and next-turn preemptions often interleave within 10 to 20 ms. Suppose a user clicks Stop and immediately speaks a new query: clicking Stop advances the active generation from $g$ to $g+1$. If the voice-activity detector's implicit preemption cancel does not carry the generation $g$ it observed and instead cancels whichever generation is currently active, it aborts the newly admitted turn $g+1$. Binding every explicit or implicit cancel command to its observed target generation keeps duplicate cancels idempotent without harming new turns.

## 24.4 Five-timestamp interrupt latency decomposition and observability definitions

### 24.4.1 Five-timestamp model from the user's physical trigger

The duration of a `cancel_token.set()` call measures local notification cost. Locating residual output requires separate observations of input detection, control handling, resource release, and presentation anchored at five timestamps starting from the user's physical action. Figure 24.2 shows one typical ordering.

Under this model, $t_0$ marks a button press or the onset of a valid voice interruption; a test that injects a stop event directly should label this proxy origin and exclude physical input detection from its latency claim. Timestamp $t_1$ marks detection at the ingress layer. Timestamp $t_2$ marks receipt by a designated control handler; a UI-only stop records local handling, an upstream component that does not receive the signal has no such timestamp, and flush completion $t_f$ at each stage is recorded separately.

Timestamp $t_3$ marks exit of the observed producer; a client reader exiting confirms only that the local loop ended rather than proving that remote inference stopped in the same millisecond. Timestamp $t_4$ marks the end of the last stale presentation within the observation window; set $t_4 = t_0$ if no stale output follows the interrupt, or report only a lower bound if playback continues past the observation window.

Within one clock domain, three latency intervals share origin $t_0$. These five anchors need not occur in numerical order: a producer can complete naturally before control arrives ($t_3 < t_2$, forming a cancel–complete race), and out-of-band flushing can silence local playback before a slow remote connection finishes tearing down ($t_4 < t_3$).

$$
\begin{aligned}
T_{\mathrm{ctrl}} &= t_2-t_0=(t_1-t_0)+(t_2-t_1), \\
T_{\mathrm{prod}} &= t_3-t_0, \\
T_{\mathrm{vis}} &= t_4-t_0.
\end{aligned}
\tag{24.4}
$$

Equation (24.4) defines the measurements. Predicting residual playback requires a service model. Suppose $t_1$ falls on a frame boundary with $Q > 0$ queued frames, no further arrivals, and uninterrupted playback at a fixed period. Natural draining gives $T_{\mathrm{vis}} = (t_1 - t_0) + Q\tau_c$. If flushing and fencing finish at $t_f$ with $d$ seconds of old audio still playing continuously, then $T_{\mathrm{vis}} = (t_f - t_0) + d$. Substituting $t_2$ for $t_f$ requires simultaneous control receipt and flush completion. The simulation allows one in-flight frame, so $d \le \tau_c$, whereas physical audio devices may buffer several frames.

A late callback extends visible latency only if it causes additional presentation; take the latest presentation end across channels. An incorrect context write still counts as leakage even if undisplayed. Report local monotonic intervals separately across hosts, and calibrate clocks with explicit uncertainty bounds before estimating one-way transit. End-to-end P95 should be computed from per-request totals, not by summing stage-level percentiles, since summing stage percentiles can either overestimate or underestimate the true end-to-end tail.

Clock-domain separation is critical across a browser, gateway, and inference host: $t_0$ and $t_4$ live on the client's monotonic clock, whereas $t_2$ and $t_3$ live on the server's monotonic clock. Subtracting raw wall-clock timestamps across hosts produces negative or distorted durations whenever clock skew reaches a few milliseconds. Production telemetry should compute $t_4 - t_0$ on the client, compute $t_3 - t_2$ on the server, and estimate control transit via correlated round-trip probes, noting that halving round-trip time estimates one-way propagation only under approximate path symmetry.

![Two-section interrupt decomposition diagram. The upper flow progresses from t0 User action through t1 Detection to t2 Cancellation, then branches to t3 Producer exit and t4 Visible stop, noting that the two endpoints can occur in either order and that full cancellation stops presentation far sooner than a UI-only stop. The lower section traces a tool callback arriving after t4, where a generation mismatch between the late reply and the current turn routes the callback to audit-only logging without entering active context.](../../images/ch24/fig-24-02-interrupt-propagation-timeline-en.svg)

<a id="fig-24-2"></a>

**Fig. 24.2** Five-timestamp decomposition of user interrupt propagation and late-result isolation. Starting from the user action at $t_0$, the timeline separates control propagation, producer exit, and visible stop latency; stale tool callbacks arriving after $t_4$ are blocked from the next turn's context by the `generation_id` fence

### 24.4.2 Worked example: latency accounting under full-watermark backpressure and late callbacks

**Example 24.2. Two stop paths with the same backlog.** Detection occurs 10 ms after interruption, just as the first of 16 queued frames begins playback. Each frame lasts 35 ms and no more arrive. With propagation alone, control arrives 18 ms after detection and the producer exits another 8 ms later. Control latency is 28 ms and producer exit latency is 36 ms, yet playback ends only after $10 + 16 \times 35 = 570$ ms.

Now let out-of-band control arrive 5 ms after detection and immediately flush the 15 waiting frames. The producer exits 4 ms later, giving latencies of 15 and 19 ms respectively. The first frame has played for 5 ms and has 30 ms left. Old audio therefore ends 45 ms after interruption. A different device or frame phase leaving only 6 ms of residual playback would give $15 + 6 = 21$ ms. The simulation statistics in Table 24.4 cannot bound latency for every device playing 35 ms frames.

Suppose the query returns 95 ms after interruption. Writing the result into the new turn without rendering it leaves playback latency unchanged but adds one leak. Rejecting it by generation leaves both measurements unchanged. Visible stopping and context isolation require separate acceptance checks.

Two additional interleavings illustrate non-monotonic orderings on the same five-timestamp axis. First, consider next-turn preemption paired with slow connection teardown: at $t_0 = 0$ ms, the user barges in while an active DMA frame has 25 ms remaining and `Q2` holds 10 queued 35 ms frames. Ingress detects speech at $t_1 = 8$ ms, and out-of-band control advances the generation and flushes all 10 queued frames at $t_2 = t_f = 13$ ms, leaving $d = 25 - 13 = 12$ ms on the active hardware frame.

By Eq. (24.4), control latency is $T_{\mathrm{ctrl}} = 13$ ms and visible stop latency is $T_{\mathrm{vis}} = 13 + 12 = 25$ ms, compared with $25 + 10 \times 35 = 375$ ms without flushing. If the local producer reader exits at $t_3 = 22$ ms, then $T_{\mathrm{prod}} = 22$ ms precedes $T_{\mathrm{vis}}$; if remote TLS socket teardown finishes separately at $t_{\mathrm{close}} = 30$ ms, connection cleanup ends 5 ms after audible silence, demonstrating why audible stop, producer exit, and remote socket close require separate timestamps.

Second, consider a cancel–complete race with reversed order. Suppose the upstream producer emits its final frame and exits at $t_3 = 4$ ms, ingress detects the user's stop at $t_1 = 6$ ms, and out-of-band control flushes at $t_2 = t_f = 11$ ms while the playing frame has 8 ms left (19 ms left at $t_0$) and `Q2` holds 3 trailing 22 ms frames. Without flushing, natural drain finishes at $19 + 3 \times 22 = 85$ ms; with out-of-band flushing, dropping those 3 trailing frames caps visible stop at $t_4 = 11 + 8 = 19$ ms while $T_{\mathrm{prod}} = 4$ ms precedes $T_{\mathrm{ctrl}} = 11$ ms.

The timestamps are informative when read with the flush log. A large gap between $T_{\mathrm{prod}}$ and a later $T_{\mathrm{vis}}$ suggests an undrained queue. The difference $T_{\mathrm{vis}} - T_{\mathrm{ctrl}}$ includes both the remaining frame time and the scheduling delay of the flush. If $t_{\mathrm{close}} - t_0 > T_{\mathrm{vis}}$, the connection closes after playback stops. When $T_{\mathrm{prod}} < T_{\mathrm{ctrl}}$, the producer has already exited by the time control arrives. Only a record of discarded frames establishes whether the tail was cut short.

## 24.5 Three-tier controlled experiments and evidence boundaries

### 24.5.1 Discrete-event simulation design and 40 deterministic test cases

Streaming interrupts involve rare races that random live load tests seldom cover systematically. This section uses a three-tier validation: a deterministic discrete-event simulation first exercises 7 timing scenarios cleanly, after which local loopback HTTP/1.1 SSE and live LLM HTTPS/TLS SSE benchmarks add operating-system wall-clock measurements.

The first tier contains 40 deterministic cases in six groups. The ten ordinary interrupts (`C24-01` through `C24-10`) occur with two to six frames queued at a 22 ms cadence. Eight backpressure cases (`C24-11` through `C24-18`) queue 14 to 16 frames at a 35 ms cadence. In the seven late-callback cases (`C24-19` through `C24-25`), the tool returns 95 to 215 ms after Stop.

Five cases (`C24-26` through `C24-30`) repeat the cancellation 12 ms later. In the next five (`C24-31` through `C24-35`), the tool has already committed the ticket and its callback is delayed by 65 ms. The final group tests two ways of ending a turn. In `C24-36` through `C24-38`, upstream generation finishes naturally at $t_0 + 4$ ms. In `C24-39` and `C24-40`, a new turn preempts the previous one and the callback arrives 80 ms late. The six groups total $10 + 8 + 7 + 5 + 5 + 5 = 40$ cases, of which $7 + 5 + 2 = 14$ include delayed tool returns matching the 14-leak denominator in Table 24.4.

Three policies run on the exact same 40 timelines, producing 120 per-case logs. The first policy, `ui_only_stop`, flips only local UI stop state without notifying upstream, flushing buffers, or filtering callbacks. The second, `cancel_propagation_only`, propagates cancellation to the upstream producer and releases handles without flushing intermediate buffers or enforcing a generation fence. The third, `cancel_plus_gen_and_flush`, combines high-priority out-of-band cancellation propagation, a monotonically increasing generation fence, and immediate flushing across all buffer stages.

A case passes only when all four acceptance criteria hold simultaneously: zero late-tool callback leakage, 100% upstream producer resource release, end-to-end visible stop latency $T_{\mathrm{vis}} \le 60.0$ ms, and idempotent duplicate cancellation. The 60.0 ms threshold is a design budget. In Table 24.4, detection and out-of-band propagation take about 15 ms at P95 under the full scheme. Allowing up to 40 ms for one in-flight frame gives 55 ms and leaves 5 ms for flushing and scheduling. This assumes a submillisecond local flush without a cross-host wait. A percentile for one component cannot establish a hard upper bound on the total.

Running all three policies on identical deterministic arrival and interrupt timelines establishes a paired comparison. Differences observed on each case reflect the policy mechanisms directly without network jitter or sampling variance across runs, providing a clean baseline for the wall-clock benchmarks that follow.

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
| Total stale chunks still rendered (frames/callbacks) | 670 | 299 | 37 (at most 1 in-flight DMA frame per case) |
| Proactively flushed or fenced items (frames/callbacks) | 0 | 0 | 262 |
| Late tool callbacks leaked into next turn | 14 | 14 | 0 |
| Upstream producer resource release rate | 0.0% | 100.0% | 100.0% |
| External side effects faithfully retained in cancel-after-commit cases | 5 / 5 | 5 / 5 | 5 / 5 |
| Cases with useful tail loss under cancel–complete race | 0 | 0 | 3 (`C24-36` to `C24-38`) |

![Combined latency distribution chart and summary table comparing UI only, Cancel only, and Full policy across 40 simulated interrupt cases per policy. Three stacked dot-and-box plots distinguish regular and backpressure cases against a dashed 60 ms limit, using an expanded horizontal scale for Full policy to show all cases finishing well below the limit while both baselines extend far past it. Below, an Acceptance and stale output table contrasts pass rates, late callback leaks, and rendered versus dropped stale items, with a footer clarifying that late leaks are already included in the stale-item totals.](../../images/ch24/fig-24-03-interrupt-tail-latency-en.svg)

<a id="fig-24-3"></a>

**Fig. 24.3** Distribution of end-to-end visible interrupt latency across the three policies (generated from the 120 discrete-event simulation logs in Sect. 24.5.1). The dashed line marks the 60 ms interactive acceptance threshold; `cancel_propagation_only` halts upstream production yet leaves visible stop P95 at 570.0 ms because queues are not flushed and no generation fence is enforced, whereas `cancel_plus_gen_and_flush` keeps all 40 cases within 21.0 ms with zero leakage

Table 24.4 illustrates the gap between producer exit and presentation ending. The second policy, `cancel_propagation_only`, reduces upstream stop P95 from 290.0 ms to 36.0 ms and achieves 100.0% resource release, yet passes only 2 of 40 cases: the two shallowest-queue cases, `C24-05` at 50.0 ms and `C24-10` at 52.0 ms.

All 38 failed cases exceeded the 60 ms visible-stop limit. In 19 cases this was the only failed check. Fourteen also leaked a late tool result into the active context, including seven late callbacks, five cancellations after commit, and two interruptions by a new turn. The remaining five failed the duplicate-cancellation check. These groups partition the failures. The latency P95 across all 40 cases was 570.0 ms, consistent with the drain calculation of $10+16\times35=570$ ms in Example 24.1.

In `C24-26` through `C24-30` the second cancellation arrives 12 ms after the first. Without a target generation it stops the new generation. Table 24.4 also distinguishes natural completion from cancellation-triggered release. The simulator sets the release flag to false for `ui_only_stop` even if the producer would eventually finish on its own.

The second policy counts 285 rendered frames and 14 late tool results together as 299 stale items. The full policy (`cancel_plus_gen_and_flush`) discards 262 items and renders 37 frames. Each of the 37 cases outside the cancellation–completion race models one frame already in flight. Its residual playback time is capped at 6 ms in the simulator. The visible-stop P95 and maximum are both 21.0 ms, matching the $15+6=21$ ms case in Example 24.2. All 40 cases pass. The totals reconcile, but the logs do not contain a per-frame identifier for matching individual items across policies.

The full scheme also exposes a clear trade-off. In the 3 cancel–complete race cases (`C24-36` to `C24-38`), upstream completed naturally at $t_0 + 4.0$ ms, yet the out-of-band flush still discarded 3 unrendered trailing frames per case, producing 3 cases of useful tail loss. For interactive voice and streaming interfaces, prioritizing rapid silence after an explicit user stop and transparently logging tail loss is generally preferable to finishing a stale reply against the user's stated intent. Across all three policies, all 5/5 cancel-after-commit cases retain complete records of committed external side effects without altering historical facts upon stream cancellation.

### 24.5.3 Real asynchronous streaming wall-clock measurements: local loopback and live LLM comparison

Discrete-event simulation tests complex races without jitter, but it does not exercise real event-loop scheduling, TCP socket aborts, or public-network Transport Layer Security (TLS) streaming. To complement it, this section adds two controlled wall-clock benchmarks recorded with `time.perf_counter()`, summarized in Table 24.5.

The first wall-clock tier is a local loopback HTTP/1.1 SSE benchmark ($n = 12$ per group, 36 runs total). A real asynchronous SSE server on `127.0.0.1` pushes 32 frames at 5 ms intervals (approximately 200 frames/s) using the DeepSeek multi-channel schema, including 3 `reasoning_content` frames, body `content` frames, and 2 `tool_calls` JSON fragments intentionally missing their closing brace. Traffic flows through a bounded `asyncio.Queue` (capacity 16, high watermark 12, low watermark 4) into a slow consumer running at 24 ms/frame (approximately 41.7 frames/s); each run triggers a mid-stream interrupt at 120 ms and injects a stale-generation asynchronous tool callback 55 ms after stop.

The archived HTTPS/TLS measurements comprise 15 server-sent event (SSE) streams, five per policy ($n = 5$). The OpenAI-compatible endpoint used the model identifier `gpt-6.2-astra` and an output limit of 140 tokens. Across the 15 calls, time to first token was 2,380.09 ms at P50 and 3,318.49 ms at P95. The client issued Stop after receiving 20 text deltas. A local consumer processed one chunk every 25 ms and the harness injected a tool callback 60 ms after Stop. Both cancellation policies called `SHUT_RDWR` to wake the blocked TLS reader. The records omit credentials and private host addresses.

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

Both wall-clock tiers exhibit the same structural ordering observed in the discrete-event simulation while adding concrete asynchronous and network behaviors. In local loopback HTTP SSE, all 36 runs achieved zero mis-executions of unclosed tool JSON fragments through closure validation. Under `ui_only_stop`, continued upstream pushing triggered 23 high-watermark backpressure pauses across the 12 runs, nearly two per run, with its 467.25 ms upstream stop P50 reflecting the backpressure-throttled local reader running until all 32 frames finished arriving and driving visible stop P95 to 618.69 ms.

Both cancellation-enabled policies recorded zero backpressure pauses before the 120 ms interrupt; skipping reasoning and unclosed tool frames lowers enqueued volume, though explaining zero pauses in full also requires checking first-frame timing and the queue-depth trace.

Even so, `cancel_propagation_only` had a producer exit P95 of 0.63 ms yet still rendered 94 stale frames across runs, holding visible stop P95 at 187.47 ms alongside 12/12 late-callback leaks. The full scheme flushed 84 queued frames immediately, left only one in-flight frame per run (12 total), reduced visible stop P95 to 8.51 ms (maximum 8.56 ms), and eliminated leakage.

In the live public-network `gpt-6.2-astra` HTTPS SSE runs, rate mismatch and network bursts widened the gap further. Under `ui_only_stop`, the client received 323 unwanted chunks after stop and rendered 357 stale chunks, pushing visible stop P95 to 2,414.25 ms (maximum 2,426.89 ms).

Under `cancel_propagation_only`, client-side socket shutdown stopped the local reader thread and reception at P95 = 2.32 ms (0 unwanted post-stop chunks), yet real model bursts left up to 17 residual chunks across the bounded queue and in-flight consumer in a single trial, raising natural-drain visible stop P95 to 439.00 ms (maximum 513.66 ms) with 5/5 late-callback leaks. At 25 ms/chunk, 17 chunks represent at most 425 ms of nominal playback, leaving an ~89 ms gap to 513.66 ms; since post-stop arrivals were zero in this arm, aggregate counts alone cannot prove the cause, and event-loop timer jitter, coroutine wakeup queueing, or pre-disconnect transit wait remain hypotheses to check against per-chunk timestamps.

The full scheme combined local TLS abort, generation advancement, and flushing of 34 queued chunks (leaving 5 single-chunk in-flight items across the 5 trials), bringing visible stop P95 down to 28.55 ms (P50 = 9.66 ms, maximum 29.44 ms) and cutting late-callback leaks to 0/5. Because live trials sample independent network bursts, total chunks observed across 5 runs naturally vary between groups (39 total under the full scheme versus 33 under upstream-abort only).

Across the five live trials of the full scheme, a single chunk still arrived inside the concurrent `SHUT_RDWR` abort window and was caught at once by the generation fence and queue flush, showing why transport teardown alone does not close the race and must work alongside logical fencing. The client read-stream exit and socket-abort latency row in Table 24.5 measures local reader-thread exit and client TLS socket closure only; it does not establish that the remote inference node or billing system ceased computation in the same millisecond.

### 24.5.4 Measurement definitions, reproducibility, and evidence boundaries

Tables 24.4 and 24.5 come from three test environments of different fidelity. Interpreting them requires observing each environment's evidence boundaries and avoiding cross-tier comparisons of raw numbers.

The first boundary concerns perception delay and clock scope. The discrete-event simulation in Sect. 24.5.1 explicitly includes 4 to 10 ms of ingress detection delay $t_1 - t_0$, giving a full-scheme control propagation P95 of 15.0 ms. Both wall-clock benchmarks in Sect. 24.5.3 trigger $t_0$ in-process without microphone capture, VAD, or browser one-way uplink delay, so in-process control propagation is only 0.03 to 0.41 ms. End-to-end voice deployments must add frontend input capture and one-way uplink delay back into the latency budget.

The second boundary concerns local injection and hardware scope. In the live `gpt-6.2-astra` runs, upstream streaming generation, TTFT, TLS socket aborts, and unwanted post-stop chunk counts reflect real public-network execution, whereas the 25 ms consumer cadence and 60 ms late callback are injected by local coroutines to keep comparisons reproducible. Neither wall-clock setup exercises real browser WebAudio scheduling, sound-card driver DMA jitter, or multi-user cluster contention.

The third boundary concerns small-sample variance and server-side billing. The live HTTPS SSE benchmark is a single-host small sample ($n = 5$ per group), and the P95 values in Table 24.5 use the linear interpolation implemented in the harness rather than estimating a stable population tail quantile. With five sorted ascending observations, linear interpolation places the 95th percentile between the fourth and fifth values via $P_{95} = 0.2\,x_{(4)} + 0.8\,x_{(5)}$, making it sensitive to the single slowest run; in Table 24.5, a single burst leaving 17 residual chunks under upstream-abort only pushed the maximum to 513.66 ms and pulled P95 up to 439.00 ms.

Public-network routing fluctuations and remote inference queueing strongly affect TTFT and burst accumulation on reruns (the TTFT range across the 15 trials exceeded 2 s); these percentiles describe this sample alone and do not constitute production SLA guarantees, and cross-run replication should follow the statistical reporting protocol in [Chapter 27](../part7/ch27_benchmarking_capacity.md).

Aborting a client TLS socket prevents subsequent reads beyond any chunk already buffered in flight and signals disconnect to the peer, whereas when the remote serving stack halts GPU decoding and how generated tokens are billed depend on the provider's disconnect-detection interval and billing terms. Extending these three tiers into a production voice SLA requires end-to-end acoustic loopback measurements, multi-tenant gateway concurrency tests, and provider-side abort telemetry.

## 24.6 Applying streaming flow control and interrupts to deployed services

### 24.6.1 Selecting streaming transport and buffering architectures by interaction pattern

In a deployed service, transport protocol and gateway topology directly determine whether backpressure can propagate upstream and whether cancellation signals can bypass queued data. Before choosing a pattern, clarify two constraints: whether the interaction requires a real-time client-to-server preemption channel, and whether reverse proxies or content delivery networks implicitly buffer small chunks. Table 24.6 compares five common streaming architecture patterns and their operational costs.

<a id="tab-24-6"></a>

**Table 24.6** Streaming transport and interrupt architecture patterns and their applicability

| Architecture pattern | Suitable interactive workload | Mechanisms and costs to specify |
| --- | --- | --- |
| HTTP SSE downlink + dedicated cancel endpoint | Text Q&A, code generation, unidirectional progress updates | Reverse proxies must explicitly disable response buffering; server must maintain an active-stream registry mapping cancel requests to upstream socket closure |
| WebSocket full-duplex framed channel | Mixed text and tool-confirmation dialogues, frequent mid-stream preemption | Application layer must prioritize control frames and bound outbound chunk sizes, yet application priority does not remove TCP head-of-line blocking on a single connection |
| WebRTC media tracks + control data channel | Real-time full-duplex voice and audiovisual dialogue, lossy networks | Supports immediate audio-track muting and packet-loss concealment, at higher operational complexity for signaling, NAT traversal, and edge media nodes |
| Cascaded streaming proxy gateway | Multi-model unification, platforms requiring centralized generation fencing and auditing | Gateway centrally assigns `generation_id`, couples downstream and upstream connection aborts, and enforces per-tenant rate limits; adds one proxy hop of latency |
| Asynchronous job + status event subscription | Long-running write tools or batch workflows | Moves lengthy execution out of the live interaction stream and pushes progress events only; interrupting the UI does not cancel the durable background job |

Protocol selection also depends on how each transport handles out-of-band control and head-of-line blocking. Under HTTP SSE paired with a dedicated cancel endpoint, client-to-server cancellation travels over a separate HTTP request path so it is logically decoupled from the downlink response stream; under HTTP/2 multiplexing over one shared TCP connection, however, logical request separation does not guarantee physical transport isolation and can still suffer connection-level congestion or TCP head-of-line blocking.

Over a single WebSocket connection sharing one TCP stream, application-level prioritization cannot eliminate TCP transport head-of-line blocking or bypass bytes already written into the kernel send buffer; prioritizing application-level cancellation messages and bounding outbound chunk sizes reduces application-level queueing delay. For lossy real-time speech, WebRTC separates media tracks from control data channels at the transport layer, trading higher signaling and edge-relay operational overhead for lower media latency.

Three deployment pitfalls occur frequently in practice and should be addressed upfront. First, reverse proxies such as Nginx or cloud gateways enable response buffering by default, holding kilobytes before flushing to the browser and defeating carefully tuned application watermarks and millisecond flushes. Streaming endpoints should explicitly disable proxy buffering in proxy configuration or response headers as the deployment requires, and verify single-frame pass-through with active probes.

Second, reconnection can replay obsolete generations. When a browser's `EventSource` reconnects after recording a non-empty last event identifier, it sends `Last-Event-ID` [6](#ref-24-6). If reconnection happens after an interrupt and the start of a new turn, resuming purely from the event cursor would replay trailing chunks from the invalidated generation; the reconnect handler must verify `generation_id` as well and advance to the current generation or terminate cleanly.

Third, horizontal scaling complicates cancel delivery. A user's HTTP cancellation request may land on a different gateway node from the one holding the active upstream connection. Deployments combine session-affinity routing with lightweight publish–subscribe broadcast to deliver out-of-band cancellation to the owning host process; because pub/sub notifications can drop transiently, the owning process should also pair them with periodic state checks against a shared active-generation store, as detailed in [Chapter 30](../part7/ch30_production_governance.md).

### 24.6.2 Deriving streaming verification scenarios from service objectives

Before shipping a streaming pipeline to production, acceptance testing cannot rely on mean TTFT or happy-path demonstrations alone. Reproducible verification inputs should target bounded memory, interrupt tail latency, race isolation, and accurate accounting for external side effects separately. Table 24.7 maps service objectives to design mechanisms and verification inputs.

<a id="tab-24-7"></a>

**Table 24.7** Streaming service objectives, design mechanisms, and verification inputs

| Service objective | Design mechanism | Input or fault to apply | Primary observables |
| --- | --- | --- | --- |
| Keep memory and backlog bounded under slow consumers | Bounded queues and high/low watermark hysteresis backpressure | Push producer-to-consumer rate ratio above 5:1 under sustained output | Queue-depth trajectory, backpressure pause/resume count, peak memory, absence of high-frequency oscillation |
| Stop quickly and cleanly on user interrupt | Out-of-band cancel bus, generation increment, and synchronized `Q1`/`Q2` flush | Trigger mid-stream interrupts under both normal flow and high-watermark saturation | Five-timestamp segment latencies, $T_{\mathrm{vis}}$ P95/P99, residual stale frame count |
| Prevent unclosed tool arguments and late callbacks from contaminating new turns | Closure-validation gate and callback-entry generation fence | Inject interrupts and delayed callbacks halfway through tool JSON output and before/after commit | Partial-tool mis-executions, late-callback leaks, audit-log completeness |
| Preserve state under duplicate cancels and next-turn preemption | Target-generation idempotent tokens and implicit stop-before-start | Issue two cancels 10 to 20 ms apart; send a new query directly without clicking Stop | New-turn survival rate, cross-turn text or audio interleaving count |
| Preserve committed external side effects faithfully | Write commit receipts and immutable event ledger | Trigger a stream interrupt immediately after a remote ticket commits to storage | `tool_already_committed` retention rate, UI disclosure, manual reconciliation entry point |

When tuning parameters iteratively, tie each observed metric to its specific control path. If reducing queue capacity lowers interrupt tail latency but causes playback stalls, check whether the remaining playback duration at the low watermark, $L_{\mathrm{low}}\tau_c$, falls below the upstream network's jitter-recovery window. Conversely, if enlarging a client-side buffer to absorb weak-network jitter, verify that the client immediately discards its local unplayed buffer upon receiving an out-of-band interrupt frame; otherwise the jitter buffer converts directly into interrupt tail latency.

To test against the cross-generation backpressure hazard analyzed earlier, include a saturation-transition test in the verification suite: drive generation 1's `Q1` to the high watermark $L_{\mathrm{high}}$ until backpressure pauses the producer, fire an out-of-band interrupt advancing to generation 2, and immediately enqueue generation 2's first chunk. Acceptance checks should verify that generation 2 presents its first chunk without waiting for generation 1's natural drain interval and that generation 1's blocked producer unwinds cleanly within the same window.

Staging environments can verify honest `tool_already_committed` retention without risking live financial writes by using a deterministic mock ticketing service with a post-commit synchronization barrier. Release the stream interrupt only after the mock ticket commits to storage, and assert both that the UI displays an explicit notice requesting manual review or compensation and that the persisted operation identifier matches the committed row in the mock store.

### 24.6.3 Locating streaming bottlenecks and interrupt anomalies from operational signals

Production logs should correlate the five timestamp anchors, instantaneous queue depth, backpressure state-transition counts, flushed frame counts, and generation-fence rejection counts by `(session_id, turn_id, generation_id)`. Recording only a single end-to-end duration cannot distinguish whether a slow stop came from failed upstream abort, unflushed queues, or reverse-proxy buffering. Table 24.8 summarizes five recurring diagnostic signal patterns and where to investigate.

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

Operational alerting should pair $T_{\mathrm{vis}}$ tail thresholds with the ratio of proactively flushed frames to rendered stale frames rather than alerting on latency alone. A spike in $T_{\mathrm{vis}}$ accompanied by zero flushes and rising stale renders points to a disconnected cancellation path or re-enabled proxy buffering, whereas steady flush counts paired with a uniform shift in residual single-frame duration point toward a client audio-driver update or changed edge chunk granularity.

Suppose a receipt for a ticket created during the prior turn arrives after the user interrupts speech playback. Presentation and business reconciliation must follow separate rules: the playback queue drops the stale turn's audio and text without injecting them into active context, while the business layer still reconciles the receipt under its original operation identifier and records the committed fact durably. Sharing a single “discard all old messages” rule across both paths keeps stale audio silent at the cost of permanently losing evidence of an already-committed write. [Appendix C](../appendix_c_schemas.md#recovery-identity) separates the distinct scopes of output generation, execution authorization, and task revision.

In the three-buffer example of Sect. 24.1.4, shortening the server queue reduces outstanding work while potentially leaving the device's 40 ms intact. To isolate audible residue, a comparison can hold the server rate fixed, vary the client's flush boundary and device submission granularity separately, and record when the last stale frame actually plays.

## Chapter summary

Streaming gains throughput by overlapping stages. First-fragment latency, sustained throughput, and residual playback after interruption depend on different conditions. Watermark backpressure limits the backlog of valid data. Cancellation changes which data remain valid. Commit boundaries determine which effects can still be withdrawn. Device output and external writes require separate measurement and reconciliation.

Across the scenarios examined in this chapter, the five timestamps exposed the gap between producer exit and the end of stale output. The three validation tiers demonstrate the effect of cancellation propagation, generation checks, and buffer cleanup within their respective scopes: the discrete-event simulation covers prescribed races, the local loopback benchmark exercises real asynchronous streams in that implementation, and the small live sample records client-side behavior against a specific endpoint.

These results do not establish identical latency across arbitrary services or devices, nor do they prove that remote inference stops the instant a client aborts its socket. Content already played and remote writes already committed still require separate handling at their respective commit boundaries. The next chapter extends these flow-control and interruption mechanisms to multimodal dual-clock synchronization and real-time interaction coordination.

## References

<a id="ref-24-1"></a>

[1] Guo D, Yang D, Zhang H, et al. (2025) DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning. Nature 645:633–638. [https://doi.org/10.1038/s41586-025-09422-z](https://doi.org/10.1038/s41586-025-09422-z). Earlier preprint: DeepSeek-AI (2025) DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948v1, 22 Jan 2025, [https://arxiv.org/abs/2501.12948v1](https://arxiv.org/abs/2501.12948v1). Accessed 30 Dec 2026. Architectural background on staged generation of reasoning chains and final answers.

<a id="ref-24-2"></a>

[2] DeepSeek (n.d.) Chat Completions API (streaming response, `choices.delta`). [https://api-docs.deepseek.com/api/create-chat-completion/](https://api-docs.deepseek.com/api/create-chat-completion/). Accessed 29 Dec 2026. Serving-interface specification for streaming `reasoning_content`, `content`, and `tool_calls` delta fields.

<a id="ref-24-3"></a>

[3] Pipecat (n.d.) Pipeline & Frame Processing. [https://docs.pipecat.ai/pipecat/learn/pipeline](https://docs.pipecat.ai/pipecat/learn/pipeline). Accessed 29 Dec 2026. Engineering reference for staged frame pipelines and high-priority system interruption frames.

<a id="ref-24-4"></a>

[4] LiveKit (n.d.) Turn detection and interruptions. [https://docs.livekit.io/agents/logic/turns/](https://docs.livekit.io/agents/logic/turns/). Accessed 29 Dec 2026. Engineering reference for cascaded real-time voice pipelines and configurable interruption policies.

<a id="ref-24-5"></a>

[5] Reactive Streams Initiative (n.d.) Reactive Streams Specification for Non-Blocking Backpressure (v1.0.4). [https://www.reactive-streams.org/](https://www.reactive-streams.org/). Accessed 27 Nov 2026. Specification foundation for asynchronous backpressure and explicit demand-driven pulling.

<a id="ref-24-6"></a>

[6] WHATWG (n.d.) HTML Living Standard — Server-Sent Events. [https://html.spec.whatwg.org/multipage/server-sent-events.html](https://html.spec.whatwg.org/multipage/server-sent-events.html). Accessed 27 Nov 2026. Standard for HTTP streaming event framing and reconnection.

<a id="ref-24-7"></a>

[7] Anthropic (2024) Building effective agents. Anthropic Engineering Blog, 19 Dec 2024. [https://www.anthropic.com/research/building-effective-agents](https://www.anthropic.com/research/building-effective-agents). Accessed 27 Nov 2026. Discussion of tool execution boundaries and controlled feedback loops.

<a id="ref-24-8"></a>

[8] Eddy W (Ed.) (2022) Transmission Control Protocol (TCP). IETF RFC 9293, Aug 2022. [https://datatracker.ietf.org/doc/html/rfc9293](https://datatracker.ietf.org/doc/html/rfc9293). Accessed 27 Nov 2026. Classical transport-layer principles for window-based flow control and backpressure stability.
