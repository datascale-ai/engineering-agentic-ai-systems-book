# Chapter 25: Multimodal Interaction and Real-Time Coordination

## Abstract

Multimodal coordination asks whether observations from different sources describe the same interaction. This chapter distinguishes temporal alignment, semantic binding, and eligibility to act. Clock skew, network jitter, and incremental revisions motivate a common event contract and a six-state turn model for receipt inspection. Twenty discrete-event simulations compare reference resolution, interruption, degradation, and latency within the limits of timestamp-based evidence.

## Keywords

Multimodal interaction · Dual-clock alignment · Jitter buffer · Semantic endpoint detection · Coreference resolution · Graceful degradation

[Perception and environment interaction in Chapter 21](../part5/ch21_perception_environment.md), [session state and event logs in Chapter 23](ch23_sessions_events_state.md), and [streaming buffers and out-of-band cancellation in Chapter 24](ch24_streaming_interrupts.md) jointly determine when multimodal evidence can inform a decision.

## 25.1 Temporal and semantic alignment of multimodal evidence

### 25.1.1 Where fusion takes place

Modalities can interact at the level of features, candidate interpretations, or decisions. Joint encoding can exploit fine-grained relations between vocal emphasis and gesture, but requires comparable timing relationships during training and operation. Combining candidate objects after separate recognition preserves provenance and revisions. Exchanging only final decisions reduces communication, at the cost of discarding alternatives that another modality might have disambiguated.

The engineering trade-offs among these three layers center on traceability and error recovery. Feature-level fusion feeds raw acoustic and visual tensors into one shared encoder; when an expense amount is misread, engineers cannot easily separate microphone noise corrupting the semantic vector from camera defocus skewing digit recognition.

Decision-level fusion keeps interfaces thin yet drops confidence rankings once each modality commits independently. When speech recognition ranks “two hundred” first and “three thousand” second while the camera legibly reads “3000” on the receipt, candidate-level fusion can recover the intended amount by retaining alternative hypotheses and their timestamps while aiding post-hoc audit.

Later fusion also changes data exposure. A device can transmit locally recognized object identifiers and validity intervals without retaining complete recordings or images centrally, at the cost of losing raw-signal reinterpretation later. Choosing a retention granularity depends on which disputes must be reviewable and how long the underlying data may be held.

For enterprise assistants handling financial approvals or field compliance sign-off, candidate-level fusion is often the practical middle ground. The primary runtime path carries structured candidates, object identifiers, and dual-clock metadata, supporting lightweight auditing and cross-modal disambiguation while restricting raw audio and video to authorized compliance archives.

### 25.1.2 Timing uncertainty and reference resolution

Calibration leaves residual uncertainty. If two event estimates each carry an uncertainty of plus or minus 15 milliseconds and their centers are 20 milliseconds apart, say Event A at 100 ms spanning 85 to 115 ms and Event B at 120 ms spanning 105 to 135 ms, their intervals overlap between 105 and 115 ms. The timestamps alone cannot establish precedence. Under these bounds, center separation must exceed 30 milliseconds to guarantee order. Waiting for late arrivals can recover missing observations without shrinking calibration uncertainty.

Temporal proximity generates candidates. An object may have been selected before speech began or replaced after speech ended. Binding a reference to an object identifier and selection interval makes the interpretation testable after a refresh. When two objects fall within the uncertainty band and remain eligible, an external write warrants preserving the ambiguity and requesting confirmation rather than breaking ties arbitrarily.

The value of a waiting window depends on decisions that new evidence can change. Suppose binding a spoken reference between two candidate objects immediately has error probability 0.2. Waiting 80 milliseconds gives a one-half chance of a pointing event that resolves ambiguity, leaving the error probability unchanged otherwise. Expected error falls to 0.1. For loss $L$ per error, the delay is worth at most $0.1L$. A duplicate frame with the same arrival probability contributes no information.

Substituting concrete business stakes shows why different actions call for different waiting policies. Suppose a misbound reversible expense draft requiring downstream correction costs $L = 200$ units while an 80 ms interaction wait costs 2 units: the expected error reduction of $0.1 \times 200 = 20$ units justifies waiting. For a read-only preview where a misselection costs $L = 5$ units and can be corrected on the next turn, the expected gain of $0.1 \times 5 = 0.5$ units falls below the 2-unit delay cost, favoring immediate binding. For irreversible external writes, compare brief waiting against immediate explicit clarification rather than committing probabilistically.

This comparison applies where trade-offs are permitted on read or draft operations. A write requiring explicit reference must move to clarification if ambiguity persists at timeout instead of committing the latest frame. Window evaluation must include unresolved requests in its denominator, because accuracy restricted to completed bindings rewards policies that abandon difficult cases and hides loss of service availability.

### 25.1.3 How a visual frame arriving 70 ms late triggers a misjudgment

The following constructed scenario illustrates multimodal temporal misalignment and does not correspond to a real corporate incident. An enterprise expense-reimbursement and compliance-inspection assistant receives speech audio, camera video, uploaded policy documents, and field sensor readings from a mobile terminal. An employee holds up a phone to inspect paper receipts, panning the camera while speaking with the agent. The first version of the coordination gateway merges inputs in arrival order: when speech ends, it grabs the most recently received visual frame in memory for model inference; during playback, any microphone energy spike above a fixed threshold immediately interrupts the current utterance.

Inspecting two receipts in succession exposes three concurrent failures under this design. The inspection workflow automatically fast-tracks submission for verified claims below 300 CNY. The employee first displays an older receipt for 120 CNY captured as `frame-v1` at capture time 1000 ms and arrival time 1020 ms. At 1380 ms, the employee pans the camera to a new receipt for 480 CNY (`frame-v2`), and finishes capturing the spoken phrase “Check the expense item on the right for me” at 1400 ms. High-resolution image compression and wireless transmission take 130 ms, so `frame-v2` reaches the coordinator at 1510 ms, 70 ms after the speech transcript arrives at 1440 ms.

Processing events by arrival order, the gateway binds the spoken reference to `frame-v1` already sitting in memory and erroneously approves the claim because 120 CNY falls below the 300 CNY approval threshold. Later, while the agent reads compliance clauses aloud, the employee utters a brief acknowledgment (“uh-huh”); energy-based voice activity detection (VAD) misclassifies it as an interruption and flushes playback. When wireless jitter climbs to 240 ms, on-screen captions drift away from the spoken audio.

As Oviatt noted in multimodal interaction research, parallel input streams can depend on one another, and their relative timing shapes how a system interprets them [6](#ref-25-6). When a user says “this one,” speech and video travel over separate paths, so network arrival order can diverge from physical capture order.

Placing all four input streams on a shared timeline of physical capture timestamps and coordinator receive timestamps exposes three structural flaws. First, the gateway treats network arrival order as physical causal order, allowing an earlier-arriving stale frame to mask a slower-moving new frame. Second, incremental speech transcription and asynchronous document parsing lack monotonic version fencing, permitting delayed drafts or outdated file outputs to overwrite finalized state. Third, the system neither separates brief backchannel feedback from genuine barge-in during overlapping speech nor enters an explicit degraded state when packets drop, video stalls, or sensor readings expire.

These three flaws are independent, so fixing only one leaves systematic failures active. Adding a jitter buffer to absorb the 70 ms visual lag without adding version fencing still allows a delayed older policy file to overwrite a newer rule. Similarly, fixing backchannel interruption detection while keeping arrival-order binding still binds new spoken questions to stale receipts. Multimodal coordination therefore requires a coordinated state contract rather than isolated patches.

### 25.1.4 Responsibilities of perception, flow control, and multimodal coordination

Three mechanisms provide the context for multimodal coordination. [Chapter 21](../part5/ch21_perception_environment.md) describes the observation–action loop in a software interface, simulator or physical environment. [Chapter 23](ch23_sessions_events_state.md) establishes durable session logs, state versions and checkpoints. [Chapter 24](ch24_streaming_interrupts.md) covers queue watermarks, generation fencing (`generation_id`) and out-of-band cancellation for text and audio streams.

The coordinator connects streaming transport to planning and tool execution. It aligns heterogeneous inputs on a common time base and commits them to a shared version of state. It distinguishes the end of a turn from a genuine interruption. If a modality fails, it must preserve the session and specify which writes are still permitted. Neural network training for speech recognition, speech synthesis, or visual encoders lies outside the scope of this chapter.

Keeping this boundary explicit prevents neighboring layers from violating each other's invariants. Streaming transport delivers bytes by generation and flushes buffers on cancel, but cannot know whether a delayed transcript draft crossed an expense approval threshold. Session state reduces committed events into durable checkpoints, assuming the upstream coordinator has already filtered expired sensor readings and misordered visual frames. Pushing alignment, semantic binding, and degradation into application instructions or tool adapters erodes auditable boundaries under impaired networks and overlapping turns.

## 25.2 Multimodal event contracts and dual-clock shared state

### 25.2.1 A unified event schema across five modalities

Production multimodal agents routinely coordinate five input classes: text, speech, vision, uploaded files, and external sensors. Text incurs negligible encoding delay and carries explicit submission boundaries. Speech passes through framing, endpointing, and incremental transcription, emitting multiple revisions for the same utterance. Camera frames vary substantially in size and latency with resolution, compression, and link bandwidth. Document parsing runs as an asynchronous long-running job whose older and newer versions may finish out of order. Sensor readings in industrial or warehouse inspection lose physical validity if delivered too late.

To allow a coordinator to process all five channels under uniform rules, this section defines the shared event schema `mm-event-v1`, using JSON Schema Draft 2020-12 to constrain field types, enumerations, and required properties [8](#ref-25-8); cross-chapter schema correspondences appear in [Appendix C](../appendix_c_schemas.md). Table 25.1 lists the core field groups and their runtime validation invariants.

<a id="tab-25-1"></a>

**Table 25.1** Core fields of the shared multimodal event schema (`schema_version: mm-event-v1`)

| Field group | Core fields | Type and constraints | Engineering semantics and validation invariants |
| --- | --- | --- | --- |
| Schema and identity | `schema_version`, `session_id`, `event_id` | Constant string `mm-event-v1` and non-empty identifiers | Identifies contract version, parent session, and globally unique event for deduplication and audit replay |
| Modality and source | `modality`, `source_id` | Enum `text`/`audio`/`vision`/`file`/`sensor` | Distinguishes channel type and physical device (e.g., `mic-0`, `cam-0`); separate devices carry independent clock skew |
| Dual-clock fields | `event_time_ms`, `receive_time_ms` | Non-negative integers (ms) | Cross-modal alignment and coreference use calibrated `event_time_ms` rather than `receive_time_ms` (together with `turn_id` and `ref_target_id`); jitter and freshness depend on their difference |
| Turn and generation | `turn_id`, `generation_id` | Non-empty string and positive integer | Inherits identity fences from Chapters 23 and 24 to block late media frames from expired turns or obsolete output generations |
| Chunking and revision | `chunk_id`, `revision`, `is_final` | Non-empty identifier, positive integer, and boolean | Advances each chunk or file monotonically by `(is_final, revision)`, rejecting late lower-version overwrites |
| Reference and governance | `state_version`, `ref_target_id`, `privacy_class`, `payload` | Positive integer, nullable reference, privacy-tier enum, and payload object | Binds the target object and shared state version explicitly; governs retention and redaction of raw media by privacy tier |

Schema validation verifies structural conformance alone; it guarantees neither cross-device clock agreement nor business-object validity. If capture sources stamp events with uncalibrated local wall clocks, records that pass `mm-event-v1` validation can still diverge by hundreds of milliseconds during cross-modal alignment. Dual-clock fields therefore must pair with skew estimation and explicit reordering rules.

The identifier fields in Table 25.1 also separate transport deduplication from semantic ordering. The globally unique `event_id` blocks duplicate network deliveries at ingress so retransmissions are not counted twice, whereas `chunk_id`, `is_final`, and `revision` order content updates within a logical utterance or document so semantic state advances monotonically.

Maintaining clock-skew models per `source_id` is equally essential. Even on a single mobile device, a Bluetooth headset microphone and an onboard camera often run on independent hardware oscillators and buffering pipelines, so sharing one session-level skew estimate still leaves tens to hundreds of milliseconds of cross-modal drift. Binding skew estimates to each capture source allows rapid reconvergence when peripherals switch or reconnect.

### 25.2.2 Dual-clock decomposition and bounded jitter reordering windows

Let an event $e$ be produced by capture source $s$ at local clock reading $t_{\mathrm{event}}(e)$ and arrive at the coordinator at coordinator clock reading $t_{\mathrm{recv}}(e)$. Let $\Delta_{\mathrm{skew},s}$ denote the instantaneous clock offset in milliseconds of the coordinator clock relative to source $s$ (distinct from clock-rate drift or frequency skew; positive when the coordinator runs ahead of source $s$, negative when it lags behind), and let $d_{\mathrm{net}}(e) \ge 0$ denote the total inbound delay from capture completion to coordinator ingress. The two timestamps satisfy

$$
t_{\mathrm{recv}}(e) = t_{\mathrm{event}}(e) + \Delta_{\mathrm{skew},s} + d_{\mathrm{net}}(e),
\qquad
d_{\mathrm{net}}(e) = d_{\mathrm{enc}}(e) + d_{\mathrm{prop}}(e) + d_{\mathrm{jit}}(e).
\tag{25.1}
$$

Equation (25.1) decomposes total inbound delay into encoding and front-end inference time $d_{\mathrm{enc}}(e)$, baseline propagation delay $d_{\mathrm{prop}}(e)$, and variable delay from queueing and retransmission $d_{\mathrm{jit}}(e)$. In RTP, Sender Reports pair an RTP media-clock timestamp with an NTP wall-clock timestamp sampled at the same instant so receivers can relate the time bases of distinct media streams [4](#ref-25-4) (RFC 3550, §6.4.1). Measuring round-trip time (RTT) alone does not identify the clock offset between two devices.

The four timestamps in the Network Time Protocol exchange [9](#ref-25-9) give a useful estimate. The source sends at local time $t_1$. The coordinator receives at $t_2$ and replies at $t_3$ on its own clock. The source receives the reply at $t_4$. With common units, negligible drift during the exchange, and symmetric propagation delays, the estimated offset is $\hat{\Delta}_{\mathrm{skew},s}=[(t_2-t_1)+(t_3-t_4)]/2$. Adding it to a source timestamp gives the estimated coordinator time $\hat{t}_{\mathrm{event}}(e)$.

Asymmetric links leave a systematic residual in this estimate. If true uplink delay is $d_0 + \delta$ and downlink delay is $d_0$, then $t_2 - t_1 = \Delta_{\mathrm{skew},s} + d_0 + \delta$ and $t_3 - t_4 = \Delta_{\mathrm{skew},s} - d_0$, averaging to $\hat{\Delta}_{\mathrm{skew},s} = \Delta_{\mathrm{skew},s} + \delta / 2$. When the uplink is 40 ms slower than the downlink, the offset estimate is biased high by 20 ms. Whenever actual network transit is shorter than that bias, $t_{\mathrm{recv}}(e)-\hat{t}_{\mathrm{event}}(e)$ turns negative, signaling calibration error and path asymmetry rather than negative physical transit time.

Cross-modal reordering arises because $d_{\mathrm{enc}}$ and $d_{\mathrm{jit}}$ differ substantially across modalities. Even when $\Delta_{\mathrm{skew},s}=0$, a high-resolution image incurring $d_{\mathrm{net}}=130\text{ ms}$ paired with a subsequent speech transcript taking $d_{\mathrm{net}}=40\text{ ms}$ produces an inversion where $\hat{t}_{\mathrm{event}}(v_2) < \hat{t}_{\mathrm{event}}(a_1)$ yet $t_{\mathrm{recv}}(v_2) > t_{\mathrm{recv}}(a_1)$.

The coordinator absorbs such inversions with a **bounded jitter reordering window** $W_{\mathrm{jit}}$ constrained in both capacity and hold time. A real-time event enters the reordering buffer only if $t_{\mathrm{recv}}(e) - \hat{t}_{\mathrm{event}}(e) \le W_{\mathrm{jit}}$, and exits in calibrated event-time order once the coordinator clock reaches its release instant $\hat{t}_{\mathrm{event}}(e) + W_{\mathrm{jit}}$. This yields an explicit trade-off between late-drop rate and buffer hold latency:

$$
P_{\mathrm{late}}(W_{\mathrm{jit}}) = \Pr\!\bigl(d_{\mathrm{net}}(e) > W_{\mathrm{jit}}\bigr),
\qquad
L_{\mathrm{hold}}(e) = \max\!\bigl(0,\; W_{\mathrm{jit}} - d_{\mathrm{net}}(e)\bigr).
\tag{25.2}
$$

Equation (25.2) assumes an accurate offset. Let $\varepsilon_s=\hat{\Delta}_{\mathrm{skew},s}-\Delta_{\mathrm{skew},s}$ be the residual error. The coordinator sees an apparent delay $\hat d=d_{\mathrm{net}}(e)-\varepsilon_s$. A frame with $\hat d>W_{\mathrm{jit}}$ misses the cutoff. Otherwise the coordinator waits $W_{\mathrm{jit}}-\hat d$ before release. For an admitted event released on schedule, the actual capture-to-release time is therefore $W_{\mathrm{jit}}+\varepsilon_s$. A positive offset error of 20 ms can make a late frame appear timely while adding 20 ms to the physical wait.

Widening $W_{\mathrm{jit}}$ monotonically lowers $P_{\mathrm{late}}$ and reduces missed alignments while pushing normal release toward $W_{\mathrm{jit}}$; narrowing $W_{\mathrm{jit}}$ shortens initial response at the cost of dropping frames in tail jitter. The examples in this chapter use 60 to 150 ms and a 150 ms cap as illustrative voice–vision settings; production values must be calibrated against workload deadlines and measured jitter distributions.

Adaptive window sizing must enforce both time and independent buffer-capacity caps. Implementations commonly set $W_{\mathrm{jit}} = \min(W_{\max},\; d_{\mathrm{base}} + k\,J)$ from baseline delay $d_{\mathrm{base}}$ and smoothed jitter $J$, while managing release deadlines of already-enqueued events when resizing so shrinking the window does not cause out-of-order release. During a sudden 240 ms wireless spike, the cap stops the buffer from expanding indefinitely and hands the fault off to the degradation state machine in Sect. 25.4 rather than stalling the conversation.

Buffer capacity should also be partitioned by modality or capture source. If a high-frame-rate camera stream and sparse speech transcripts share one unpartitioned buffer, a burst of queued video frames arriving after link jitter can fill the buffer and evict critical speech events. Dedicated per-modality quotas paired with dropping non-key video frames under overload protect speech and control events from starvation.

**Example 25.1. How the reordering window and clock skew alter coreference.** In the receipt sequence from Sect. 25.1.3, `frame-v1` is captured at `et=1000 ms` and arrives at `rt=1020 ms` ($d_{\mathrm{net}}=20\text{ ms}$). The next frame, `frame-v2`, is captured at `et=1380 ms` and arrives at `rt=1510 ms` ($d_{\mathrm{net}}=130\text{ ms}$). Speech capture for `a1` ends at `et=1400 ms`. Its transcript arrives at `rt=1440 ms` ($d_{\mathrm{net}}=40\text{ ms}$). Assume first that clocks are calibrated ($\Delta_{\mathrm{skew}}=0$).

Under a narrow window $W_{\mathrm{jit}} = 80\text{ ms}$, `a1` waits only $L_{\mathrm{hold}}(a_1) = 80 - 40 = 40\text{ ms}$ and releases for fusion at 1480 ms. Because `frame-v2` has not yet arrived, only the old frame `frame-v1` is visible. When `frame-v2` reaches the coordinator at 1510 ms, its $d_{\mathrm{net}} = 130\text{ ms} > 80\text{ ms}$ triggers a late drop, resulting in either misbinding to the old receipt or a forced clarification request.

Under $W_{\mathrm{jit}} = 150\text{ ms}$, `frame-v2` arrives at 1510 ms satisfying $130\text{ ms} \le 150\text{ ms}$, is admitted, waits 20 ms, and commits to state at 1530 ms. Meanwhile `a1` waits 110 ms and releases at 1550 ms. Both frames are now present, and `a1` resolves accurately to `frame-v2` by turn identity and smallest event-time separation $|1380 - 1400| = 20\text{ ms}$.

If the mobile camera clock runs 200 ms ahead of the coordinator without calibration ($\Delta_{\mathrm{skew}} = -200\text{ ms}$ in Eq. (25.1)), `frame-v2` carries `et=1580 ms`. Raw subtraction gives `rt - et = 1510 - 1580 = -70 ms`, a nonsensical negative transit time, and places `frame-v2` 180 ms after the 1400 ms utterance on the timeline. Applying the estimated offset $\hat{\Delta}_{\mathrm{skew}} = -200\text{ ms}$ recovers $\hat{t}_{\mathrm{event}} = 1380\text{ ms}$ and restores correct ordering and coreference.

### 25.2.3 Version fencing, semantic alignment, and the shared timeline view

Returning out-of-order frames to the physical timeline accomplishes temporal alignment; determining which state object an utterance actually refers to requires semantic alignment. Two scenarios highlight the difference. First, a user finishes speaking “Explain this clause” at 3050 ms and scrolls the shared screen to `clause-4.2` at 3150 ms, while the speech transcript arrives at the server at 3180 ms, still within the 150 ms real-time window. Semantic alignment must resolve back to `clause-3.1`, the view active at 3050 ms within the same turn, instead of binding automatically to the newly scrolled screen.

Second, incremental speech transcription or asynchronous document parsing can deliver a newer revision before a retransmitted older one. A finalized transcript with `revision=2, is_final=true` (“Do not submit; save as draft only”) arrives first, followed 40 ms later by a stale draft with `revision=1, is_final=false` (“Submit the draft directly”); similarly, parsing for `policy.pdf@v2` can complete before delayed results for `v1` return.

To preserve both monotonic revision progression and cross-modal reference accuracy, the coordinator tracks a committed version tuple $(f^*_k, r^*_k)$ for each revision stream keyed by chunk or file identifier $k$, where $f \in \{0, 1\}$ denotes `is_final` and $r \in \mathbb{Z}^+$ denotes `revision`. A new event $e$ is accepted only if it advances this tuple in lexicographic order. For a speech event $a$ carrying a visual referent within turn $\tau_a$, the coordinator selects the candidate target $v^*(a)$ from the same-turn visual set $\mathcal{V}(\tau_a)$ that minimizes calibrated event-time distance within a maximum alignment tolerance $\Delta_{\max}$:

$$
\bigl(f(e),\, r(e)\bigr) >_{\mathrm{lex}} \bigl(f^*_k,\, r^*_k\bigr),
\qquad
v^*(a) = \arg\min_{v \in \mathcal{V}(\tau_a),\; |\hat{t}_{\mathrm{event}}(v) - \hat{t}_{\mathrm{event}}(a)| \le \Delta_{\max}} \bigl|\hat{t}_{\mathrm{event}}(v) - \hat{t}_{\mathrm{event}}(a)\bigr|.
\tag{25.3}
$$

The lexicographic fence on the left of Eq. (25.3) admits successive drafts ($(0,1) \to (0,2)$) and a final transcript that supersedes a draft ($(0,1) \to (1,2)$). It rejects a late draft after finalization ($(0,1) \le_{\mathrm{lex}} (1,2)$) and a repeated final version ($(1,2) \le_{\mathrm{lex}} (1,2)$). An explicit `ref_target_id` such as `policy.pdf` binds to the highest accepted revision of that object.

The tolerance bound $\Delta_{\max}$ on the right prevents a video outage from falling back without notice to a screenshot captured several seconds earlier: when the candidate set is empty, the coordinator triggers clarification or degradation rather than guessing a target. Keeping $\Delta_{\max}$ finite also caps misbinding radius across screen transitions, preventing historical frames outside the tolerance window from binding automatically once connectivity recovers.

In shared-screen and user-interface inspections, discrete video frames alone are often insufficient to pinpoint object identity during scrolling. When the client also emits structured viewport-lifecycle events carrying each visible object's identifier, object version, and visibility interval, semantic alignment can check two conditions jointly: temporal proximity to the speech event and unbroken object visibility across the spoken span. If an object scrolled off screen or changed version before the utterance finished, the coordinator prompts the user to reconfirm. Figure 25.1 contrasts arrival-order misbinding to the stale frame against dual-clock event-time and version-fenced fusion on a shared physical timeline.

![Dual-clock comparison diagram contrasting Event time on the left with Receive time on the right for frame-v1, frame-v2, and Speech t2. Crossing arrows show that frame-v2 is captured just before the spoken turn yet arrives after it, so event-time matching binds speech to frame-v2 whereas arrival-order fusion mistakenly selects frame-v1. Side-by-side summary boxes explain both outcomes above a bottom Shared state box that pairs frame-v2 with transcript revision 1, keeps the newer policy document version, and enforces sensor freshness bounds.](../../images/ch25/fig-25-01-multimodal-shared-timeline-en.svg)

<a id="fig-25-1"></a>

**Fig. 25.1** Shared dual-clock timeline for speech, vision, files, and sensors. The dashed red path shows arrival-order fusion misbinding the spoken reference to the pre-switch frame `frame-v1`; the solid green path shows turn matching, calibrated event time ($\Delta = 20\text{ ms}$), and monotonic version fencing merging the late-arriving `frame-v2`, speech transcript, and document version into a single shared state version

### 25.2.4 Minimal multimodal coordinator and invariant checks

Listing 25.1 presents a minimal multimodal coordinator using only the Python 3.11+ standard library, turning Eqs. (25.1)–(25.3) and the sensor freshness guard of Sect. 25.4.1 into executable invariants. The implementation separates admission rules across three channel classes: real-time audio and video streams pass through the bounded jitter reordering window $W_{\mathrm{jit}}$; asynchronous file parsing bypasses real-time window drops and is arbitrated by the monotonic version fence; and sensor readings are checked at ingress by the freshness guard.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class MMEvent:
    event_id: str
    modality: str          # "vision" | "audio" | "file" | "sensor"
    turn_id: str
    chunk_id: str
    event_time_ms: int     # Capture-source local event timestamp
    receive_time_ms: int   # Coordinator receive timestamp
    revision: int = 1
    is_final: bool = True
    object_id: str = ""
    clock_skew_ms: int = 0 # Estimated coordinator clock offset relative to source

    @property
    def calibrated_et(self) -> int:
        return self.event_time_ms + self.clock_skew_ms

class MultimodalCoordinator:
    def __init__(
        self,
        jitter_window_ms: int = 150,
        max_align_ms: int = 200,
        sensor_fresh_ms: int = 2000,
    ) -> None:
        self.jitter_window_ms = jitter_window_ms
        self.max_align_ms = max_align_ms
        self.sensor_fresh_ms = sensor_fresh_ms
        self._buffer: list[MMEvent] = []
        self.late_drops: list[str] = []
        self.stale_rejects: list[str] = []
        self.committed: dict[str, MMEvent] = {}
        self.visions: list[MMEvent] = []
```

Concatenate the blocks in order, retaining class indentation. The first block defines the event record and three separate coordinator thresholds: a jitter reordering window for real-time media, a maximum alignment tolerance limiting maximum temporal separation for cross-modal binding, and a freshness ceiling rejecting stale sensor telemetry. Before any comparison runs, each event shifts its source-local timestamp onto the coordinator time base by adding the estimated clock offset, preventing uncalibrated endpoint clocks from entering downstream ordering.

Tracing one visual frame across capture, arrival, and binding shows how misalignment and expiry occur at distinct stages. Suppose a frame is captured at calibrated time 100 ms, arrives at the coordinator at 140 ms, waits inside a 150 ms reordering window until release at 250 ms, binds semantically to speech at 260 ms, and reaches an external write after tool planning at 420 ms.

That single frame is 40 ms old on receipt, 150 ms old at release, 160 ms old at binding, and 320 ms old when the write executes. If the display switched to another receipt at 210 ms or the backend approval service canceled the claim in the meantime, passing a 40 ms freshness check at ingress does not establish validity at binding or action time. Admission checks therefore cannot replace pre-action state verification.

```python
    def _apply_revision(self, event: MMEvent) -> bool:
        prev = self.committed.get(event.chunk_id)
        if prev is not None and (int(event.is_final), event.revision) <= (
            int(prev.is_final),
            prev.revision,
        ):
            return False
        self.committed[event.chunk_id] = event
        if event.modality == "vision":
            self.visions.append(event)
        return True

    def ingest(self, event: MMEvent) -> bool:
        age = event.receive_time_ms - event.calibrated_et
        if event.modality == "sensor":
            if age >= self.sensor_fresh_ms:
                self.stale_rejects.append(event.event_id)
                return False
            return self._apply_revision(event)
        if event.modality == "file":
            return self._apply_revision(event)
        if age > self.jitter_window_ms:
            self.late_drops.append(event.event_id)
            return False
        self._buffer.append(event)
        return True
```

The second block separates admission rules across the three modality classes. Sensor readings bypass the jitter buffer and compute physical age at ingress as receive time minus calibrated event time, recording readings at or above the freshness cap in `stale_rejects`. Asynchronous file parses can run for seconds and would be dropped improperly by a real-time window, so they go directly to the lexicographic version fence by finality and revision. Real-time audio and video must satisfy the jitter cutoff before entering the reordering buffer, with overdue frames logged in `late_drops`.

The example uses one `(is_final, revision)` tuple for both speech chunks and documents. A production coordinator needs separate fields for business document versions and revisions within a stream. Once a chunk is final, it should accept no further drafts. A second issue concerns negative ages. Clock error or path asymmetry can make `receive_time_ms` earlier than `calibrated_et`. A reading from the apparent future passes an upper-bound test alone. Such a reading should suspend automatic writes and trigger resynchronization.

With calibrated clocks and a still-valid target, a wider reordering window can admit a frame delayed by network jitter. Under the fixed release rule, extending the window also delays the release of frames that arrived on time.

Longer buffering leaves a systematic clock offset unchanged. It also leaves the uncertainty from asymmetric path delays intact. If the object can move or be replaced after capture, waiting longer increases the age of the observation at binding time and may make a stale reference more likely.

```python
    def flush_ready(self, now_ms: int) -> list[MMEvent]:
        ready = [
            e for e in self._buffer if e.calibrated_et + self.jitter_window_ms <= now_ms
        ]
        self._buffer = [
            e for e in self._buffer if e.calibrated_et + self.jitter_window_ms > now_ms
        ]
        ready.sort(key=lambda e: (e.calibrated_et, int(e.is_final), e.revision))
        return [e for e in ready if self._apply_revision(e)]

    def resolve_visual_target(self, speech: MMEvent) -> str | None:
        same_turn = [v for v in self.visions if v.turn_id == speech.turn_id]
        pool = same_turn if same_turn else self.visions
        candidates = [
            v
            for v in pool
            if abs(v.calibrated_et - speech.calibrated_et) <= self.max_align_ms
        ]
        if not candidates:
            return None
        best = min(candidates, key=lambda v: abs(v.calibrated_et - speech.calibrated_et))
        return best.object_id
```

The third block separates temporal release from semantic target resolution. Flushing releases only buffered events whose calibrated event time plus jitter window has reached the coordinator clock, sorting ready events deterministically by calibrated event time, finality, and revision before applying the version fence so interim and final packets arriving in the same millisecond commit predictably.

Visual target resolution first filters frames sharing the speech turn, enforces the maximum alignment tolerance, and picks the candidate nearest in calibrated event time. The example simplifies both cross-turn fallback and frame selection.

First, cross-turn fallback: Eq. (25.3) enforces same-turn binding by default, whereas the snippet falls back to all stored visual frames within tolerance when no same-turn frame exists. That fallback is an explicit read-only policy and must not authorize an external write without reconfirming current object identity and permissions.

Second, visual revision pruning and near-ties: the snippet appends every admitted visual frame without pruning superseded revisions of the same logical visual slot, whereas production replaces by logical slot or filters superseded revisions before `min()`. If two valid same-turn visual frames fall inside the calibration uncertainty overlap band from Sect. 25.1.2, `min()` still picks whichever nominal timestamp difference is smaller (breaking only exact ties by list order) and cannot flag measurement ambiguity; write-capable workflows should detect near-ties and request explicit clarification.

```python
def demonstrate() -> None:
    # 1. Dual-clock reordering and skew calibration: camera runs 200 ms fast (skew=-200);
    #    frame-v2 arrives 70 ms after the speech event.
    coord = MultimodalCoordinator(jitter_window_ms=150, max_align_ms=200)
    v1 = MMEvent("v1", "vision", "t1", "frame-v1", 1000, 1020, 1, True, "item-old-right")
    a1 = MMEvent("a1", "audio", "t2", "utt-t2", 1400, 1440, 1, True, "speech-t2")
    v2 = MMEvent("v2", "vision", "t2", "frame-v2", 1580, 1510, 2, True, "item-new-right", -200)
    assert coord.ingest(v1) and coord.ingest(a1) and coord.ingest(v2)
    coord.flush_ready(1550)
    assert coord.resolve_visual_target(a1) == "item-new-right"

    # 2. Narrow-window trade-off: with W_jit=80 ms, frame-v2 exceeds the window and is dropped;
    #    the coordinator refuses to fall back to the stale frame.
    narrow = MultimodalCoordinator(jitter_window_ms=80, max_align_ms=200)
    assert narrow.ingest(v1) and narrow.ingest(a1) and not narrow.ingest(v2)
    narrow.flush_ready(1480)
    assert narrow.late_drops == ["v2"] and narrow.resolve_visual_target(a1) is None

    # 3. Monotonic version fence: finalized text and newer file block delayed older revisions.
    a_final = MMEvent("a7-f", "audio", "t3", "c7", 7000, 7110, 2, True, "action-draft")
    a_stale = MMEvent("a7-p", "audio", "t3", "c7", 7005, 7145, 1, False, "action-submit")
    assert coord.ingest(a_final)
    coord.flush_ready(7150)
    assert coord.ingest(a_stale) and coord.flush_ready(7160) == []
    assert coord.committed["c7"].object_id == "action-draft"

    f_v2 = MMEvent("f18-v2", "file", "t4", "policy.pdf", 18200, 18260, 2, True, "policy-pdf-v2")
    f_v1 = MMEvent("f18-v1", "file", "t3", "policy.pdf", 17800, 18310, 1, True, "policy-pdf-v1")
    assert coord.ingest(f_v2) and not coord.ingest(f_v1)
    assert coord.committed["policy.pdf"].object_id == "policy-pdf-v2"

    # 4. Sensor freshness guard: physical capture age of 4200 ms (>=2000 ms) is rejected at ingress.
    stale_sensor = MMEvent("sn19", "sensor", "t5", "temp-0", 15000, 19200, 1, True, "temp-4.2C")
    assert not coord.ingest(stale_sensor) and coord.stale_rejects == ["sn19"]

if __name__ == "__main__":
    demonstrate()
```

*Listing 25.1 Minimal coordinator implementing dual-clock jitter reordering, monotonic version fencing, and event-time coreference resolution. Requires Python 3.11 or later; uses only the standard library to verify timing and version invariants.*

The fourth block runs four deterministic test scenarios verifying these invariants; for brevity, the test driver enqueues and flushes out of arrival order, whereas an online runtime interleaves ingestion and clock-driven release monotonically. The first simulates a camera running 200 ms fast whose new frame arrives 70 ms after speech; after offset calibration and release under a 150 ms window, speech binds accurately to the new receipt. The second shrinks the window to 80 ms, confirming that the late frame enters `late_drops` and that `max_align_ms` returns `None` rather than binding the older receipt without notice.

The third verifies lexicographic version fencing across both asynchronous streams: a stale speech draft arriving 35 ms after a finalized transcript is ignored, and an older policy document parse returning after version 2 is rejected at ingress. The fourth constructs a cold-chain temperature reading 4,200 ms old on receipt, verifying that the sensor freshness guard blocks admission and records it in `stale_rejects`.

The scope boundaries of this minimal coordinator remain explicit: it assumes each event already carries an accurate skew estimate and omits periodic two-way synchronization, per-source adaptive jitter tracking, durable event-log replay, pre-action authoritative state verification, and live audio–video codecs. In a deployed service, those duties belong respectively to the transport control protocol, the session event store of Chapter 23, business-state interfaces, and the media engine.

## 25.3 Real-time pipelines and multimodal turn taking

### 25.3.1 Engineering trade-offs between cascaded and full-duplex end-to-end pipelines

The integration patterns in LiveKit Agents [1](#ref-25-1) and the frame-processing architecture of Pipecat [3](#ref-25-3) illustrate a useful distinction. A pipeline may expose an intermediate text representation or process speech end to end. Either topology can support full-duplex interaction. For instance, a cascade can combine streaming ASR, streaming TTS and barge-in. A **cascaded real-time pipeline** chains endpoint detection, streaming automatic speech recognition (ASR), large language model inference, and streaming text-to-speech (TTS). Its main strength is transparency: the intermediate text representation allows deterministic inspection of structured tool arguments before execution and reuses existing permission checks, audit logs, and regression suites.

The cost is serial accumulation of first-packet latency across stages, coupled with firm commit gating on incremental transcripts. In a typical turn, combining 200–350 ms of endpoint wait, 100–150 ms of streaming ASR finalization, 250–400 ms to first language-model token, and 100–150 ms to first synthesized audio chunk places time to first audio in the 650–1,050 ms range.

Relaxing write gates to shave off a hundred milliseconds invites costly errors. If speech is initially transcribed as “reimburse 200 CNY” and revised 130 ms later to “reimburse 3,000 CNY,” crossing the 300 CNY approval threshold, the runtime must not invoke a write tool on an interim draft with `is_final=false`. A safer compromise separates side effects: interim drafts may warm read-only retrieval caches that can be discarded on revision, whereas write actions wait for a finalized transcript and explicit permission checks.

A **full-duplex end-to-end pipeline** feeds encoded audio and video streams directly into a native multimodal model and streams encoded audio directly back. Removing intermediate transcription and standalone synthesis can reduce time to first audio and preserve paralinguistic cues such as intonation, stress, and hesitation. Without an explicit transcript, however, auditors have a harder time matching verbatim user requests against executed tool arguments; realized latency and bandwidth consumption also depend strongly on the model, codec, and network path.

Under either topology, the shared state version, tool permission guards, and the out-of-band cancellation bus from Chapter 24 must reside in an external controlled coordinator; approval boundaries and write authority must not be delegated implicitly to an end-to-end media model. Whenever a native multimodal model proposes an external tool call, the coordinator maps structured arguments into an auditable summary, runs permission and freshness checks, and requests spoken or UI confirmation when required before forwarding to the executor.

### 25.3.2 Semantic endpoint detection and adaptive interruption

In full-duplex interaction, the system must decide when the user has finished speaking (end of turn, EOT) and whether a sound during playback signals a request to take the floor. Voice activity detection (VAD) can identify a pause. Its duration alone cannot establish whether the speaker is about to add a qualification or a correction. The **semantic turn detector** in LiveKit Agents can use conversational context to estimate whether a turn has ended [2](#ref-25-2). Endpoint detection informs when to respond. Transcript finality determines which revision the coordinator can use.

In `MM25-09`, the user asks about domestic travel, pauses for 450 ms, and corrects the request to overseas travel. That pause falls short of a 500 ms continuous-silence threshold. The coordinator receives the draft at 9,080 ms and the final transcript at 9,580 ms. The 500 ms gap between arrivals cannot establish the length of the spoken pause on its own. Acting on the draft selects the domestic rules. Waiting for `is_final=true` allows the coordinator to use the correction. This case supplies transcript events directly and tests revision selection. It runs neither an acoustic nor a semantic endpoint detector.

A second frequent failure arises during overlapping speech while the agent is speaking. Skantze's review examines how lexical content, prosody, and gaze serve as turn-taking cues and how systems handle user interruptions [7](#ref-25-7). A short “uh-huh” may be a backchannel encouraging the speaker to continue, or it may precede a takeover of the floor; surface words or a brief energy burst alone cannot justify flushing playback. Following LiveKit's adaptive interruption handling [2](#ref-25-2), the coordinator should not destroy the active output generation immediately upon detecting external input during playback; instead, it transitions into an `overlapping` observation state and routes the signal according to Table 25.2.

The duration of the overlap observation window is itself a design trade-off. If set too short, brief backchannels and coughs trigger cancellation before classification finishes, raising false-interruption rates. If set too long, genuine barge-in waits tens to hundreds of milliseconds before playback halts, worsening perceived double-talk.

In practice, coordinators gently duck outbound volume upon entering `overlapping` to provide immediate acoustic feedback while evaluating echo-reference correlation and incremental tokens inside a bounded window. Correlating microphone input against active playback audio identifies speaker echo residuals so the agent does not cancel its own voice, whereas explicit UI stop clicks or submitted text messages bypass the `overlapping` window and trigger out-of-band cancellation immediately because no acoustic ambiguity exists.

<a id="tab-25-2"></a>

**Table 25.2** Classification and routing of overlapping audio and cross-modal preemption during playback

| Overlapping input category | Typical signal characteristics | State-machine action | Coordination with Chapter 24 cancellation bus |
| --- | --- | --- | --- |
| Backchannel feedback | Short tokens (e.g., “uh-huh,” “got it”), low intent to seize the floor, brief duration | Resume `speaking` after brief observation in `overlapping` | Do not increment `generation_id`; retain queued playback and in-flight tools |
| Transient ambient noise (noise burst) | Cough, keyboard strike, or impact impulse without valid speech transcription | Filter out and resume `speaking`; briefly duck playback volume if needed | Do not trigger cancellation; log noise event for acoustic threshold tuning |
| Genuine speech barge-in | Explicit control phrase (“stop”), complete new intent, or sustained valid speech exceeding decision window | Exit `speaking` immediately and enter a new `listening` turn | Broadcast cancellation frame on out-of-band bus, increment `generation_id`, and flush outbound queue |
| Explicit text or UI preemption | User clicks Stop or submits a new text message mid-playback | Highest-priority preemption; halt current playback and accept the new command | Synthesize out-of-band interrupt synchronously; flush prior generation before starting the new turn |
| Speaker echo leakage (AEC residual) | Residual acoustic signal strongly correlated with currently playing outbound audio | Suppress via echo-reference correlation; prohibit self-interruption | Never trigger cancellation; emit audio front-end alert if residual remains elevated |

Combining semantic endpoint detection, overlap classification, and the degradation transitions of Sect. 25.4 produces the six-state multimodal turn state machine in Fig. 25.2: `idle`, `listening`, `thinking/acting`, `speaking`, `overlapping`, and `degraded`. In implementation, `degraded` tracks the underlying turn phase via a substate or orthogonal flag so the session can continue handling text turns during degradation and return to the right phase upon recovery.

When input arrives during playback, the coordinator enters `overlapping`. A backchannel cue or brief noise returns it to `speaking` without changing the generation. A confirmed interruption or an explicit request to switch to a new text turn activates the out-of-band cancellation bus from Chapter 24. The coordinator advances `generation_id`, stops the old stream and clears queued output before returning to `listening`. An external write that has already committed remains in effect, and the coordinator must retain its audit record.

Recovery obligations differ substantially depending on whether barge-in arrives during `speaking` or during `thinking/acting`. Interrupting playback flushes outbound audio and caption buffers and advances `generation_id` without touching external business state. When barge-in arrives while an external write tool is in flight without confirmation, the coordinator must follow the write semantics of Chapters 22 and 24: mark the operation outcome-unknown, pause dependent steps, and reconcile actual business state by action-level idempotency key before acting on the user's new turn.

![During playback, backchannel cues or noise let speech continue. An interruption cancels old output and restarts listening. Audio loss prompts a switch to text, video loss to speech and files, and audiovisual drift to captions. Stale sensor data blocks writes pending manual review.](../../images/ch25/fig-25-02-multimodal-turn-fsm-en.svg)

<a id="fig-25-2"></a>

**Fig. 25.2** Multimodal turn state machine with overlap classification and graceful degradation. The diagram shows transition guards across `idle`, `listening`, `thinking/acting`, `speaking`, `overlapping`, and `degraded`; during playback, `overlapping` separates backchannel or noise recovery from genuine barge-in preemption, while modality faults or excessive synchronization drift explicitly transition the session into `degraded` for bounded continued service

## 25.4 Media synchronization, graceful degradation, and capture privacy

### 25.4.1 Freshness guards and audiovisual synchronization error bounds

A bounded jitter buffer absorbs ordinary network fluctuations, yet it cannot compensate indefinitely for link congestion, peripheral disconnect, or backlogged edge sensors. Drawing on RTP's exponentially smoothed interarrival jitter estimation [4](#ref-25-4), the coordinator monitors two explicit safety bounds: the physical freshness of state-bearing modalities (sensor readings and static visual context) and the relative presentation synchronization error across continuous media tracks (audio, captions, and video). Let $t_{\mathrm{now}}$ be the coordinator's decision instant, $\hat{t}_{\mathrm{event}}$ the calibrated capture time, and $t_{\mathrm{play}}$ the presentation timestamp. Normal operation requires both bounds to hold:

$$
\mathrm{age}(x, t_{\mathrm{now}}) = t_{\mathrm{now}} - \hat{t}_{\mathrm{event}}(x) < \tau_{\mathrm{fresh}}(m),
\qquad
\Delta_{\mathrm{AV}} = \bigl|\bigl(t_{\mathrm{play}}(v) - t_{\mathrm{play}}(a)\bigr) - \bigl(\hat{t}_{\mathrm{event}}(v) - \hat{t}_{\mathrm{event}}(a)\bigr)\bigr| < \tau_{\mathrm{sync}}.
\tag{25.4}
$$

The first inequality in Eq. (25.4) establishes that freshness must be measured from capture time $\hat{t}_{\mathrm{event}}(x)$ rather than arrival time $t_{\mathrm{recv}}(x)$ and recomputed before action. If a cold-chain temperature and humidity reading sits queued in an edge gateway for 4.2 s before reaching the coordinator, arrival time makes it look brand new, yet its physical age exceeds $\tau_{\mathrm{fresh}}(\text{sensor}) = 2000\text{ ms}$; the system must not authorize automated warehouse release or trigger a write tool from that reading. Even if a reading arrives 1,500 ms old and passes admission, waiting another 800 ms in planning or approval queues pushes action-time age to 2,300 ms and requires fresh capture or manual verification.

The second inequality tracks playback drift $\Delta_{\mathrm{AV}}$ between audio and video relative to their original capture offset. Consider a constructed playback example: video frame $v$ and audio packet $a$ are captured together ($\hat{t}_{\mathrm{event}}(v) - \hat{t}_{\mathrm{event}}(a) = 0\text{ ms}$), audio plays at 2,100 ms, and video renders late at 2,250 ms after decoder lag, giving $\Delta_{\mathrm{AV}} = |(2250 - 2100) - 0| = 150\text{ ms} \ge 120\text{ ms}$.

Once measured drift reaches $\tau_{\mathrm{sync}} = 120\text{ ms}$, stretching the jitter buffer further only worsens conversational stalls. A safer response switches to captions-first mode (`captions_first_av_resync`), prioritizing lightweight text captions tagged with `turn_id` so amounts and clause numbers stay accurate while audiovisual sync points realign smoothly in the background without abruptly cutting mid-sentence speech.

These two boundaries carry asymmetric failure costs and therefore adopt different fault postures. Continuous-media synchronization errors govern perceptual smoothness: dropping an occasional late video frame produces a brief visual freeze while accurate captions keep business content intact. Physical freshness guards govern preconditions for external writes: admitting one expired sensor reading or stale receipt image can authorize an improper financial payout or cold-chain release, so freshness guards must fail closed.

### 25.4.2 Modality-loss graceful degradation matrix and recovery criteria

A multimodal system should neither abort an entire session because one peripheral disconnects nor degrade without notifying the user so they assume the agent still sees live video or current sensor readings. Table 25.3 specifies trigger thresholds, target degradation modes, fallback safety actions, user-visible disclosures, and hysteretic recovery criteria across six modality faults.

Hysteresis prevents rapid mode oscillation when link quality fluctuates near a boundary. If audiovisual drift entered and exited degradation at the same 120 ms threshold, jitter alternating between 115 ms and 125 ms would flip the interface back and forth every second and add resync stutter. Table 25.3 triggers at 120 ms and requires $\Delta_{\mathrm{AV}} < 60\text{ ms}$ across three consecutive windows before restoring normal mode, exiting degradation only once link stability holds. Under concurrent modality faults, full real-time media disconnect takes precedence over partial degradation, ASR timeouts trigger `text_only` alongside uplink packet loss, and recovery verifies each failed modality's criterion independently.

Recovery after video loss in `audio_plus_file` enforces a matching state-coherence rule. After 3 s of continuous frame drops, freezing the stale frame and disabling implicit visual coreference prevents the model from binding a fresh “this one” utterance to an image captured fifteen seconds earlier. When the camera reconnects, a partial delta packet is insufficient to lift degradation; the client must deliver a complete decoded keyframe carrying a refreshed calibrated timestamp before implicit visual referencing resumes.

<a id="tab-25-3"></a>

**Table 25.3** Graceful degradation and recovery matrix for modality failures

| Failed modality and fault signal | Trigger threshold | Degradation mode | Fallback path and safety action | User-visible notification | Recovery criterion (with hysteresis) |
| --- | --- | --- | --- | --- | --- |
| Uplink audio packet loss or ASR timeout | Packet loss $\ge 20\%$ for 2 s continuously | `text_only` | Preserve session and `state_version`; switch to text input | Explicitly inform user that voice is unstable, text mode is active, and draft state is preserved | Packet loss below 5% for 5 s continuously plus user confirmation to resume |
| Video frame drops or camera disconnect | Continuous frame loss $\ge 3\text{ s}$ | `audio_plus_file` | Freeze stale visual frame and disable implicit visual coreference; fall back to speech plus static file upload | Notify user that video is interrupted, old-frame referencing is disabled, and file upload is available | Receipt of a fresh complete keyframe with updated calibrated event time |
| Audiovisual synchronization drift | $\Delta_{\mathrm{AV}} \ge 120\text{ ms}$ | `captions_first_av_resync` | Realign jitter buffer and deliver captions first keyed by `turn_id` | Inform user of network jitter and that captions will lead playback | $\Delta_{\mathrm{AV}} < 60\text{ ms}$ across 3 consecutive measurement windows |
| Stale sensor reading | $\mathrm{age} \ge 2000\text{ ms}$ | `sensor_stale_manual_check` | Block automated write tools and automatic approval; route to manual on-site inspection | Inform user that sensor data has expired and automated execution is paused | Receipt of a fresh, validated sensor reading |
| Delayed older file-parse result | Lower `revision` received for same `file_id` | `version_fence_drop` | Retain only the highest revision in shared state; discard stale packet with audit record | Keep active filename and version continuously visible in the UI | No state transition needed; single-event fence drop logged for audit |
| Full real-time media disconnect | Audio and video disconnected $\ge 5\text{ s}$ | `text_only` | Trigger Chapter 23 snapshot catch-up and continue draft work in the durable text session | Notify user that live audio/video disconnected and the session has switched to durable text | Real-time media transport restored and heartbeat probe succeeds |

The durations and recovery windows in Table 25.3 specify conditions for a live system. The offline replay reads a packet loss rate of 28% in `MM25-14` and a dropped-frame flag in `MM25-15`. These events test the choice of fallback mode. Establishing that packet loss persisted for 2 s or video was unavailable for 3 s requires a sequence of timestamped observations, as does testing recovery.

**Example 25.2. State gating when a stale sensor reading and a delayed older file arrive in sequence.** During a warehouse compliance inspection session, an operator uploads an updated compliance checklist `policy.pdf@v2` at `et=18200 ms` (`rt=18260 ms`). Fifty milliseconds later, at `rt=18310 ms`, an asynchronous parse job for the older `policy.pdf@v1` (`et=17800 ms`) finishes and returns late. Then, at `rt=19200 ms`, the coordinator receives a cold-chain temperature reading `sn19` whose physical capture timestamp is `et=15000 ms`.

The coordinator evaluates two guards in turn. First, for the delayed `policy.pdf@v1`, Eq. (25.3) compares `(1, 1) <= (1, 2)`, executes `version_fence_drop`, logs the rejection for audit, and keeps `v2` as the active checklist. Second, for `sn19`, Eq. (25.4) gives $\mathrm{age} = 19200 - 15000 = 4200\text{ ms} \ge 2000\text{ ms}$. The guard triggers `sensor_stale_manual_check`. The turn moves from `thinking/acting` to `degraded`, blocking the write that would certify and release the shipment. The notice reads “The temperature reading is 4.2 seconds old. Automatic release is paused pending manual review.” An arrival-order baseline would both overwrite `v2` with `v1` and treat the 4.2 s expired reading as live data to authorize release.

### 25.4.3 Capture permissions and multimodal privacy minimization

Speech, video, and document images frequently contain personally identifiable and biometric information. The W3C Media Capture and Streams specification distinguishes three distinct track properties that are not mutually exclusive: source availability (`muted`), application-level track control (`enabled`), and lifecycle state (`readyState`) [5](#ref-25-5). When a user mutes the microphone inside an application UI, client code often toggles `enabled` to `false`, which is distinct from browser-level permission revocation; listening exclusively for a `mute` event misses that in-app control change. Likewise, when an application calls `stop()` directly on a camera track, cleanup logic cannot wait for an `ended` event to clear local buffers.

Track-state transitions must tie directly into coordinator cache invalidation and state gating. As soon as a user disables the camera or a track terminates, the client emits a modality-revocation event and the coordinator freezes and purges cached frame references for that modality, preventing later spoken turns from binding implicitly to pre-revocation images. Pending write actions that depended on that visual context must escalate to clarification or human confirmation rather than executing on leftover frames from a closed stream.

Aligned with the governance controls in [Chapter 29](../part7/ch29_security_safety_alignment.md), the coordinator verifies capture authorization before ingestion, displays persistent active-capture indicators throughout the session, and enforces retention rules tied to `privacy_class`.

Routine operational logs and troubleshooting traces retain only redacted extractions, object digests, dual-clock metadata, and degradation codes, keeping raw audio waveforms and unredacted receipt images out of general log pipelines. Audit workflows that genuinely require raw media require separate approval, dedicated encryption, access-controlled isolated storage, and automated expiration at the shortest legal retention window.

Shared offices and warehouse floors also introduce bystander privacy risks. While an employee holds up a phone to verify a receipt, the microphone can capture nearby colleagues' private conversations and a wide-angle lens can pick up unrelated employee badges or neighboring shipping labels. Applying near-field voice isolation, foreground receipt region-of-interest cropping, and background-frame dropping on the client device before transmission limits incidental capture from ever entering server-side storage domains.

## 25.5 Controlled comparison: discrete-event simulation of misaligned multimodal interaction

### 25.5.1 Experimental questions, 20 synthetic cases, and policy settings

The controlled discrete-event simulation in this section runs a fixed fixture to test two quantitative questions. First, whether combining dual-clock event-time alignment, monotonic version fencing, adaptive interruption routing, and explicit degradation eliminates the systematic errors of arrival-order fusion across object association accuracy, turn-decision accuracy, and degradation success rate. Second, what synchronization-error and response-latency trade-offs these mechanisms introduce across normal alignment, incremental transcript revision, and link-fault conditions.

The fixture comprises 20 original synthetic multimodal interaction cases (`MM25-01` through `MM25-20`) spanning text, speech, vision, files, and sensors across five high-frequency misalignment and fault categories. All 20 cases run on the identical fixture under two coordination policies. The baseline `arrival_order_fusion` orders events by `receive_time_ms`, binds to the most recently received object, commits eagerly on interim transcripts, treats any overlapping audio during playback as an interruption, and performs no degradation checks.

The coordinated policy `turn_ref_time_fusion` operates within a bounded 150 ms post-arrival wait window (extended to a 260 ms AV-resync window in `MM25-16`), aligns jointly by `turn_id`, `ref_target_id`, and calibrated `event_time_ms`, enforces monotonic version fencing, filters backchannel and noise, and triggers degradation according to the thresholds in Table 25.3. Table 25.4 summarizes the case composition and policy rules.

Dividing the 20 cases into five thematic subsets instead of testing image lag alone ties each safeguard to an isolated failure mode. Slice 1 targets dual-clock reordering and scroll backtracking, Slice 2 targets finalization gating and revision fencing, Slice 3 tests overlap classification, Slice 4 exercises weak-network and disconnect degradation, and Slice 5 verifies asynchronous file-version conflicts and sensor freshness. This layout allows ablation tests to disable one guard at a time and observe exactly which failure class reappears.

<a id="tab-25-4"></a>

**Table 25.4** Composition of the 20 synthetic multimodal cases in Sect. 25.5 and comparison of the two coordination policies

| Case category (case IDs) | Count | Injected timing or fault pattern | `arrival_order_fusion` behavior | `turn_ref_time_fusion` behavior |
| --- | ---: | --- | --- | --- |
| Stale image with new speech (`MM25-01`–`MM25-05`) | 5 | New frame arrives 70 ms after speech, dual-receipt reordering, scroll misalignment, normal sync, delayed old-frame retransmission | Binds to the visual frame arriving most recently before speech | Resolves by same turn and minimum `event_time_ms` gap within 150 ms window |
| Incremental transcript revision (`MM25-06`–`MM25-09`) | 4 | “300” revised to “3,000,” stale draft arrives 40 ms after final, ID revision, 450 ms spoken pause before negation (500 ms inter-arrival gap) | Commits eagerly on first draft or allows delayed older revision to overwrite | Waits for `is_final=true`, selects lexicographically highest revision, rejects stale draft |
| Overlapping speech and preemption (`MM25-10`–`MM25-13`) | 4 | Backchannel “uh-huh,” genuine barge-in, background cough noise, explicit text preemption during playback | Treats every overlapping sound as an interruption | Triggers barge-in only on genuine speech or explicit text; resumes playback on backchannel and noise |
| Packet loss, jitter, and degradation (`MM25-14`–`MM25-17`) | 4 | 28% audio packet loss, 3 s video frame loss, 230 ms AV drift, full real-time media disconnect | No degradation detection; stalls across delayed/dropped streams until final arrival | Detects threshold crossing, switches to fallback path, bounds residual drift (using a 260 ms AV-resync window in `MM25-16`) |
| File and sensor fusion (`MM25-18`–`MM25-20`) | 3 | Delayed parse of older `policy.pdf@v1`, sensor reading 4200 ms stale, normal three-modality fusion | Selects last-arriving non-audio object, ignoring version and staleness | Binds by `ref_target_id` and highest `revision`; routes stale sensor to manual review |

### 25.5.2 Aggregate and per-category simulation results

Table 25.5 reports aggregate measurements and per-category slices for both policies across all 20 synthetic cases (43 input events in total, all passing `mm-event-v1` schema validation). Two implementation differences separate the 20-case simulation harness from the analytical model in Sect. 25.2.

First, Eq. (25.2) and Listing 25.1 admit an event if $t_{\mathrm{recv}} - \hat{t}_{\mathrm{event}} \le 150\text{ ms}$ and release it at $\hat{t}_{\mathrm{event}} + 150\text{ ms}$. The 20-case harness uses a different clock. The `turn_ref_time_fusion` policy advances by `receive_time_ms` and waits until `t_trigger + 150 ms` at most, releasing earlier if the same-turn visual frame arrives. Case `MM25-16` also has a 260 ms window for audiovisual resynchronization. These are two distinct admission and wait policies: in `MM25-01`, event-time release falls at 1550 ms, whereas the trigger-arrival cutoff falls at 1590 ms with early release at 1510 ms.

Second, both the coordination response-latency rows and the synchronization-error summary rows in Table 25.5 use slice- and policy-specific scoring rules rather than a single physical formula. The `arrival_order_fusion` policy starts the latency clock at capture (`event_time_ms`) on slices 2, 4 and 5. It omits the 15 ms processing cost on slices 2 and 4 and includes the 4,200 ms sensor age in `MM25-19`. The `turn_ref_time_fusion` policy adds 15 ms to the elapsed time since the trigger or fallback arrived. For slice 3 and for slice 4 cases without resynchronization, it uses the capture time of the healthy fallback as its starting point.

For synchronization error, Table 25.5 aggregates heterogeneous quantities (media skew, revision arrival span, sensor age, and rule-defined zero for held or rejected items), functioning as a policy-specific temporal discrepancy score rather than a single physical media-sync metric; production evaluations should report each physical error and rejection count separately. Likewise, object association accuracy scores reference and state-selection correctness across no-object, overlap, and disconnect cases. Comparing end-to-end speed across coordinators in production requires aligning both policies to the same user-trigger origin and business-deliverable endpoint while keeping refusals and human escalations in the denominator.

<a id="tab-25-5"></a>

**Table 25.5** Aggregate and per-category simulation measurements across 20 misaligned multimodal cases (all 43 events conform to `mm-event-v1`)

| Evaluation scope / metric | `arrival_order_fusion` (arrival order) | `turn_ref_time_fusion` (online dual-clock, 150 ms window) | Mechanism explanation |
| --- | ---: | ---: | --- |
| **Overall: Object association accuracy** | 11 / 20 (55.0%) | 20 / 20 (100.0%) | Dual-clock event time and version fencing eliminate misbinding and stale overwrites |
| **Overall: Turn-decision errors** | 11 / 20 | 0 / 20 | Filters backchannel and noise, waits for final transcripts, degrades explicitly on faults |
| **Overall: Modality-failure degradation success rate** | 0 / 5 | 5 / 5 | Covers packet loss, frame loss, high AV drift, full disconnect, and stale sensor (5 cases) |
| **Overall: Mean synchronization error (ms)** | 587.75 | 21.75 | Simulated aggregate under slice- and policy-specific scoring rules (e.g., held stale sensor and final-committed transcripts score 0 ms under the coordinator) |
| **Overall: Maximum synchronization error (ms)** | 4,200.0 | 60.0 | Simulated maximum under each policy's scoring rules: baseline fuses the 4.2 s expired sensor, whereas the coordinator holds it (scored 0 ms) and caps fused-case residual at 60.0 ms |
| **Overall: Mean coordination response latency (ms)** | 493.25 | 77.25 | Descriptive mean under each policy's own timing convention (not a unified speedup metric; see note above) |
| Slice 1: Stale image + new speech (5 cases) — correct / errors / mean latency | 2/5 / 0/5 / 15.00 ms | 5/5 / 0/5 / 29.00 ms | Only `MM25-01` waits 70 ms inside the 150 ms window for the new frame; the other 4 decide on arrival |
| Slice 2: Incremental revision (4 cases) — correct / errors / mean latency | 0/4 / 4/4 / 87.50 ms | 4/4 / 0/4 / 205.00 ms | Baseline commits early drafts or suffers stale overwrites on all 4; coordinator waits for `is_final` before committing (the two latency columns use different timing origins) |
| Slice 3: Overlapping speech (4 cases) — correct / errors / mean latency | 4/4 / 2/4 / 41.25 ms | 4/4 / 0/4 / 41.25 ms | Baseline falsely interrupts on backchannel `MM25-10` and cough `MM25-12`; routing adds no extra wait |
| Slice 4: Packet loss and jitter (4 cases) — correct / degraded / mean latency | 3/4 / 0/4 / 1,120.00 ms | 4/4 / 4/4 / 92.50 ms | Baseline binds `missing-frame` in `MM25-15` and stalls on disconnects; fallback switches instead of blocking (measured from trigger/fallback origin) |
| Slice 5: File and sensor (3 cases) — correct / degraded / mean latency | 2/3 / 0/1 / 1,598.33 ms | 3/3 / 1/1 / 15.00 ms | Baseline is overwritten by old file in `MM25-18` and misses 4.2 s stale sensor in `MM25-19` |

The baseline `arrival_order_fusion` selected the correct object in 11 of 20 cases. The relevant events arrived in order in `MM25-04` and `MM25-20`. In `MM25-02`, frames arrived out of order, but the target frame `v1` arrived at 2,560 ms, just before the speech event at 2,570 ms. The nine binding errors involved a stale image and new speech (three), transcript revisions (four), a dropped video frame (one), and an older file overwriting a newer one (one).

Turn decisions are scored separately. Four of the 11 errors involved transcript revisions. In `MM25-06`, `MM25-08`, and `MM25-09`, the baseline acted on a draft too early. In `MM25-07` it accepted an older draft 40 ms after receiving the final transcript. The first three cases require waiting for a final transcript. The fourth requires rejecting a stale revision after finalization. The remaining seven errors comprised two false interruptions in response to a backchannel or cough, four failures to switch to a fallback during link faults, and one failure to refer a stale sensor reading for human review.

The timing origins in Table 25.5 determine which comparisons are meaningful. In Slice 1, `frame-v2` arrives 70 ms late in `MM25-01`, within the 150 ms jitter window. The other four cases incur no wait. The mean across the five cases therefore rises by 70/5 = 14 ms, from 15.00 ms to 29.00 ms. If the new frame arrives 10,000 ms late, the coordinator stops waiting at the 150 ms cutoff.

Each case in Slice 2 supplies revisions of one audio chunk. The coordinator selects the highest revision marked as final. Without a final transcript, the offline evaluator reports an incomplete input and cannot score a draft as a committed transcript. The intervals from first arrival to final arrival in `MM25-06` through `MM25-09` are 130, 0, 130, and 500 ms. Their mean of 190.00 ms plus 15 ms of fixed processing overhead gives 205.00 ms. The baseline measures from capture of the first packet to selection of a revision and excludes that overhead. Its mean is 87.50 ms. Subtracting the two means would misstate the cost of waiting for the final transcript.

In Slices 4 and 5, the coordinator switches to a working modality or sets aside an expired reading. It records 92.50 ms and 15.00 ms, respectively, against 1,120.00 ms and 1,598.33 ms for the baseline. In `MM25-19`, the baseline includes the 4,200 ms that elapsed before the sensor reading arrived. The coordinator counts just 15 ms of processing. The overall means of 493.25 ms and 77.25 ms describe the respective runs. Estimating an end-to-end speedup requires the same start and end points for both policies.

The scoring rules also affect synchronization error. The baseline and coordinator average 587.75 ms and 21.75 ms, respectively, with maxima of 4,200 ms and 60 ms. In `MM25-19`, the baseline subtracts capture time from receipt time and records 4,200 ms. The coordinator rejects the expired reading and scores zero. In Slice 2, the baseline counts the interval between first and last arrival, whereas the coordinator scores zero after accepting the final transcript. A zero in either case reflects the scoring convention and says nothing about clock synchronization between devices.

Building a directly comparable latency benchmark for production coordinators requires fixing one shared start and end boundary: start at the physical instant the user finishes expressing intent, and stop when the system emits a business-safe decision or an explicit clarification prompt. Benchmark reports should present misbinding rates, false-interruption rates, clarification rates, and P50/P95 latencies together so fast incorrect outputs cannot masquerade as lower latency.

### 25.5.3 Evidence boundaries and scope of interpretation

The 20-case discrete-event simulation runs on a fixed dual-clock fixture where all 43 test events pass `mm-event-v1` schema validation. Although `turn_ref_time_fusion` advances online by `receive_time_ms` and enforces bounded post-arrival wait cutoffs (150 ms jitter window and 260 ms AV-resync window in `MM25-16`), single-step processing overhead uses a fixed 15 ms step (with the per-slice measurement origins disclosed in Sect. 25.5.2) and includes no real audio hardware, media codecs, or wall-clock measurements across carrier networks.

The coordinator met the expected object or state choice in all 20 cases and made zero turn-decision errors. The cases include deliberate holds and fallbacks, so a correct decision sometimes consists of declining to bind an object. The test supplies timestamps, revision numbers, overlap labels, and fault signals. It establishes how the coordinator behaves on those inputs. It leaves open how well a live recognizer would infer them.

These results cannot support claims of 100% live speech recognition accuracy, visual comprehension precision, or noise-immune barge-in performance. Four physical and algorithmic error sources absent from the simulation must be evaluated before live deployment: first, acoustic echo cancellation (AEC) residual and room reverberation that can trigger self-interruption; second, streaming ASR word error rates across accents and domain terminology alongside classification errors in the semantic EOT model itself.

Third, nonstationary jitter induced by real WebRTC congestion control, video picture loss indication (PLI) requests, and adaptive bitrate shifts; and fourth, uncalibrated endpoint clock drift and operating-system scheduling jitter. These live media metrics must be measured separately on real hardware and impaired networks alongside [benchmarking and capacity planning in Chapter 27](../part7/ch27_benchmarking_capacity.md) and [canary rollout and continuous delivery in Chapter 39](../part9/ch39_deployment_continuous_delivery.md), and reported in separate columns from discrete-logic simulation results.

In deployed environments, these four error sources interact and amplify one another. When a wireless link enters congestion, rising uplink queueing delay causes two simultaneous degradations: it pushes high-resolution visual frames beyond the reordering window $W_{\mathrm{jit}}$, raising late drops, while breaking uplink–downlink delay symmetry and inflating clock-offset estimation bias. If the encoder triggers keyframe retransmission at the same time, large burst packets further delay speech frames and distort semantic endpointing. Pre-launch testing should therefore apply bandwidth limits, acoustic reverberation, and clock drift jointly on an impaired-network testbed rather than varying one factor in isolation.

## 25.6 Applying multimodal coordination to deployed services

### 25.6.1 Selecting a pipeline architecture by latency budget and audit requirements

Production multimodal services should match their media topology to end-to-end latency budgets, tool side-effect risk, and compliance audit obligations rather than forcing every workload into a single pattern. Table 25.6 compares four common architectural patterns and their operational costs.

<a id="tab-25-6"></a>

**Table 25.6** Architectural patterns for real-time multimodal coordination and their applicability conditions

| Architectural pattern | Typical interaction profile and suitable scenarios | Core strengths | Main costs and required companion mechanisms |
| --- | --- | --- | --- |
| Cascaded real-time pipeline (VAD→ASR→LLM→TTS) | High-audit voice workflows such as financial approvals, expense compliance, and ticket filing | Transparent intermediate text, deterministic policy and tool checks, straightforward regression testing | Serial accumulation of first-packet delay; must fence interim drafts via `is_final` and `revision` |
| Full-duplex native multimodal chain | Conversational coaching, low-latency live support, dialogues emphasizing prosody and rapid barge-in | Eliminates intermediate conversions and preserves paralinguistic cues such as intonation | High bandwidth and compute cost, weaker step-level auditability; still requires external permission guards and out-of-band cancellation |
| Hybrid dual-path coordination architecture | Enterprise assistants pairing live voice/video UX with strictly governed backend write tools | Low-latency full-duplex media plane paired with deterministic state-machine control over writes | Must synchronize `turn_id`, `generation_id`, and `state_version` across the media session and tool state |
| Near-real-time event fusion gateway | Industrial inspection and remote QA combining audio, snapshots or files, and sensor telemetry | Does not require full-duplex speech; permits wider buffering windows and strict freshness verification | Must control clock skew, asynchronous file-version overwrites, and offline-reconnect snapshot catch-up |

These patterns can share a deployment. The runtime in [Chapter 22](ch22_orchestration_runtime.md) limits concurrency and enforces deadlines for visual encoding, document parsing and tool calls. The log in [Chapter 23](ch23_sessions_events_state.md) persists `state_version` and recovery checkpoints. Watermarks and cancellation in [Chapter 24](ch24_streaming_interrupts.md) govern pending playback and isolate late callbacks. The coordinator supplies clock alignment, versioned references, turn arbitration and fallback when an input channel fails.

In a hybrid dual-path architecture, the primary invariant to maintain explicitly is identity synchronization between the media session and the backend write control plane. If a user barges into a full-duplex voice stream to start a new turn, advancing `generation_id` and switching to a new frame on the media plane while the backend control plane still submits the prior turn's expense ticket under an older `state_version`, the system produces a cross-turn write error.

Each write-tool invocation should therefore carry the active `turn_id`, `state_version`, and target object version so the state machine can verify that the turn remains uncanceled and the target unchanged. A reconnecting gateway also needs a rule for buffered observations. Suppose a field tablet uploads photographs and temperature readings after ten seconds offline. The photographs can enter the audit archive. A reading older than the two-second limit is historical evidence only and cannot trigger automatic release.

Capacity bounds are quantified in [Chapter 27](../part7/ch27_benchmarking_capacity.md), security and permission auditing connect to [Chapter 29](../part7/ch29_security_safety_alignment.md) and [Chapter 30](../part7/ch30_production_governance.md), and open-world embodied real-time collaboration is left to [Chapter 35](../part8/ch35_open_problems.md).

### 25.6.2 Deriving verification scenarios from service objectives

Before launching a multimodal coordination service, translate each service objective into fault-injection acceptance scenarios that can be exercised independently, so a single average latency number cannot conceal stale-frame misbinding, false interruptions, or silent failures. Table 25.7 maps five core service objectives to design mechanisms, fault injections, and primary observables.

<a id="tab-25-7"></a>

**Table 25.7** Multimodal service objectives, coordination mechanisms, and verification inputs

| Service objective | Core design mechanism | Inputs or fault injection to apply | Primary measurements |
| --- | --- | --- | --- |
| Prevent stale-object misbinding under vision–speech reordering | Dual-clock skew calibration, bounded jitter reordering, and `event_time_ms` matching | Inject 50–150 ms visual delay, screen scrolling, stale-frame retransmission, and ±500 ms endpoint clock skew | Object association accuracy, out-of-window late-drop rate, count of stale-frame misbindings |
| Prevent version rollback in incremental transcripts and async files | Lexicographic `(is_final, revision)` fence and final-transcript write gate | Construct transcript revisions crossing approval thresholds, stale drafts arriving after final text, and delayed older file parses | Count of audited low-version drops, count of write calls triggered from drafts (target: 0) |
| Resist backchannel interference while responding rapidly to genuine barge-in | Semantic EOT, six-state `overlapping` routing, and Chapter 24 out-of-band cancellation | Alternate backchannel cues, cough bursts, clear spoken barge-in, and UI text preemption during playback | Backchannel false-interruption rate, P95 visible stop latency on genuine barge-in, stale-generation leak count |
| Degrade safely under weak networks, frame loss, and stale sensors | Degradation and hysteretic recovery matrix (Table 25.3) and freshness guards | Inject 25% audio packet loss, 4 s video blackout, 240 ms AV drift, and 4 s expired sensor packets | Degradation trigger latency, visibility of user notifications, audit records of blocked writes on stale data |
| Enforce privacy minimization across capture and logs | Capture authorization checks, track-state linkage, and redacted structured logging | Mute or revoke camera permission mid-session; audit runtime logs and stored traces | Implicit references to stale frames after revocation (target: 0), scan findings for raw media leakage in logs |

Validation across weak networks and real hardware benefits from a two-tier protocol: run deterministic discrete-event fixtures in continuous regression to verify zero logic regressions in state transitions, version fencing, and degradation guards, then run a live audio–video testbed through a network impairment emulator (injecting loss, delay, and jitter) to measure acoustic barge-in latency, echo self-trigger rates, and video reconnection times.

Release acceptance gates should treat core safety invariants as hard vetoes rather than weighted averages. In Table 25.7, a single write from an interim draft, a stale reference after track revocation or automatic approval based on an expired sensor reading blocks release. Late drops and false interruptions from backchannels need explicit rate limits, either overall or at P95 over sessions or time windows. These rates belong alongside the fraction of successful fallbacks under network impairment.

When executing acceptance tests on a live impaired-network testbed, extend single-fault checks into stepped stress profiles across repeated trials: step uplink packet loss from 0% to 25%, uplink one-way delay from 20 ms to 200 ms, and endpoint clock skew across ±500 ms while checking two criteria jointly. Every write-safety veto must remain at zero violations throughout the sweep, and hysteretic recovery must cap mode transitions per fault episode so the client interface does not flicker rapidly between normal and degraded states.

### 25.6.3 Using operational signals to diagnose multimodal synchronization and turn faults

Production incidents in multimodal services typically present compound symptoms; inspecting model output text alone cannot separate faults in media transport, clock calibration, audio front-ends, or the turn state machine. Operational telemetry should correlate capture timestamps, coordinator receive timestamps, jitter-buffer hold times, version-fence drops, overlap classifications, and active degradation modes along the shared `(session_id, turn_id, generation_id)` key. Table 25.8 lists five recurring signal patterns and their diagnostic paths.

<a id="tab-25-8"></a>

**Table 25.8** Common multimodal operational signals and diagnostic paths

| Observed operational signal pattern | Explanations to verify first | Further diagnostic evidence to collect |
| --- | --- | --- |
| `late_drops` climbs steadily and object coreference triggers frequent clarification | Jitter window $W_{\mathrm{jit}}$ is too narrow, endpoint clock skew is uncalibrated, or uplink bandwidth is congested | Per-`source_id` quantiles of $t_{\mathrm{recv}} - \hat{t}_{\mathrm{event}}$ (checking for negative values), two-way skew estimates, and encoded frame sizes |
| Playback repeatedly cuts off on the agent's own voice or room noise, spiking cancellation logs | Acoustic echo cancellation failed, VAD energy threshold is too low, or `overlapping` routing is disabled | Audio echo-reference correlation over the 500 ms preceding cancellation, overlap classification distribution, and `speech_type` logs |
| Agent interrupts after a half-second pause and users repeatedly correct prior utterances | Fixed silence threshold used instead of semantic EOT, or pause tolerance window is too short | `is_final` revision trajectories around cutoffs, pause-duration distributions, and rate of subsequent negation corrections |
| Screen appears static while the model keeps referencing a receipt from several seconds ago | Video frame loss failed to trigger `audio_plus_file` freeze, or track `enabled`, `muted`, and `readyState` checks are missing | $\mathrm{age}(v, t_{\mathrm{now}})$ of the latest keyframe, track lifecycle events, and configured $\Delta_{\max}$ tolerance |
| Degradation mode oscillates rapidly between `text_only` and normal operation | Recovery criteria lack hysteresis, or single-frame jitter spikes trigger mode switches | Sliding-window time series of packet loss and $\Delta_{\mathrm{AV}}$, frequency of `degraded` entries/exits, and state dwell-time distribution |

When triaging live faults, verify the time base and state guards before widening the jitter buffer or complicating prompts. If a class of mobile endpoints runs 400 ms ahead of coordinator time, stretching $W_{\mathrm{jit}}$ to 500 ms slows interaction for every healthy user without fixing the cross-device timeline inversion. Assigning each operational signal to a concrete clock, buffer, version, or turn layer keeps multimodal real-time behavior predictable under variable networks and hardware.

Using the telemetry slices in Table 25.8 alongside independent clock and transport telemetry, operators can separate endpoint clock offset from uplink bandwidth congestion. Under uncalibrated clock offset, the distribution of $t_{\mathrm{recv}} - \hat{t}_{\mathrm{event}}$ for the affected `source_id` exhibits a persistent location shift (positive or negative) independent of frame byte size. Under uplink congestion, the same difference develops a heavy positive tail whose spikes track large video keyframes and rising queue variance even before packet loss climbs. Separating these signatures with independent clock probes and transport metrics determines whether to repair synchronization or adjust bitrates and degradation thresholds instead of tuning the wrong parameter.

Multiple agents may agree on the same visual frame while still relying on a single stale observation. For instance, two agents may both read “pending approval” from a screenshot even though the backend service canceled the request moments after capture. Systems must record frame capture time, coordinator receive time, and the final state verification prior to action separately; adding more votes does not narrow that gap. [Chapter 20](../part5/ch20_collective_reasoning.md) examines correlation among judgments, and [Chapter 21](../part5/ch21_perception_environment.md) examines re-observation after environment changes.

Diagnosing misaligned samples benefits from controlled factor isolation. First hold capture times fixed while varying arrival order to test whether the reordering window covers observed network inversions. Next hold arrival order fixed while varying calibration bias to test whether the common time base introduces systematic shifts. If neither perturbation changes the outcome while swapping object identifiers or revision numbers does, the defect more likely lies in semantic binding, cross-turn fallback, or version fencing, preventing engineers from masking clock faults with wider buffers.

## Chapter summary

Real-time multimodal coordination turns heterogeneous capture streams into shared context governed by a common time base, version fences, and explicit turn states. Addressing clock skew, transport reordering, incremental revisions, overlapping speech, and partial modality loss, this chapter defined the five-modality `mm-event-v1` schema and separated temporal alignment from semantic alignment through dual-clock delay decomposition, bounded jitter reordering windows, lexicographic version fencing, and freshness guards.

On that foundation, it contrasted cascaded and full-duplex pipelines and specified a six-state turn state machine integrating semantic endpoint detection, adaptive interruption routing, and transparent graceful degradation. The 20-case discrete-event comparison in Sect. 25.5 demonstrated the structural gains of these controls across reordered coreference, transcript revision, overlapping speech, link impairment, and file/sensor fusion, exposed the latency trade-off between bounded alignment waits and rapid fault degradation, and drew a firm evidence boundary between timestamped logic simulation and live hardware media paths.

This chapter completes Part VI's four-layer runtime infrastructure: asynchronous execution runtimes (Chapter 22), durable sessions and event state (Chapter 23), streaming backpressure and out-of-band interruption (Chapter 24), and real-time multimodal coordination (Chapter 25). Part VII turns next to systematic evaluation, capacity planning, and safety and reliability governance for agentic systems.

## References

<a id="ref-25-1"></a>

[1] LiveKit (n.d.) LiveKit Agents Architecture: Multimodal Pipelines and Real-Time Transport. [https://docs.livekit.io/agents/](https://docs.livekit.io/agents/). Accessed 27 Nov 2026. Open-source engineering reference on architectural trade-offs between cascaded voice pipelines and full-duplex model chains.

<a id="ref-25-2"></a>

[2] LiveKit (n.d.) Turn detection and interruptions (`TurnHandlingOptions`). [https://docs.livekit.io/agents/logic/turns/](https://docs.livekit.io/agents/logic/turns/). Accessed 29 Dec 2026. Engineering basis for semantic endpoint detection, backchannel filtering, and false-interruption recovery.

<a id="ref-25-3"></a>

[3] Pipecat (n.d.) Pipeline & Frame Processing. [https://docs.pipecat.ai/pipecat/learn/pipeline](https://docs.pipecat.ai/pipecat/learn/pipeline). Accessed 29 Dec 2026. Engineering reference for frame-processing real-time multimodal pipelines and transport orchestration.

<a id="ref-25-4"></a>

[4] Schulzrinne H, Casner S, Frederick R, Jacobson V (2003) RTP: A Transport Protocol for Real-Time Applications. IETF RFC 3550, July 2003. [https://datatracker.ietf.org/doc/html/rfc3550](https://datatracker.ietf.org/doc/html/rfc3550). Accessed 29 Dec 2026. Standard specification for media capture timestamps, synchronization sources, and jitter-buffer estimation.

<a id="ref-25-5"></a>

[5] W3C (n.d.) Media Capture and Streams (`MediaStreamTrack`, Media Flow and Life-cycle). [https://www.w3.org/TR/mediacapture-streams/](https://www.w3.org/TR/mediacapture-streams/). Accessed 29 Dec 2026. Browser specification distinguishing track `muted`, `enabled`, and `readyState` lifecycle transitions.

<a id="ref-25-6"></a>

[6] Oviatt S (1999) Ten Myths of Multimodal Interaction. Communications of the ACM 42(11):74–81. <https://doi.org/10.1145/319382.319398>. Foundational empirical evidence on cross-modal temporal interdependence and parallel input interpretation.

<a id="ref-25-7"></a>

[7] Skantze G (2021) Turn-taking in Conversational Systems and Human-Robot Interaction: A Review. Computer Speech & Language 67:101178. <https://doi.org/10.1016/j.csl.2020.101178>. Comprehensive review of lexical, prosodic, and visual turn-taking cues, backchannels, and user interruptions.

<a id="ref-25-8"></a>

[8] JSON Schema (2022) JSON Schema Validation: A Vocabulary for Structural Validation of JSON (Draft 2020-12, §6). [https://json-schema.org/draft/2020-12/json-schema-validation](https://json-schema.org/draft/2020-12/json-schema-validation). Accessed 29 Dec 2026. Structural validation standard underlying the `mm-event-v1` shared multimodal event contract.

<a id="ref-25-9"></a>

[9] Mills D, Martin J (Ed.), Burbank J, Kasch W (2010) Network Time Protocol Version 4: Protocol and Algorithms Specification. IETF RFC 5905, Sect. 8. [https://www.rfc-editor.org/rfc/rfc5905.html#section-8](https://www.rfc-editor.org/rfc/rfc5905.html#section-8). Accessed 29 Dec 2026. Standard method for estimating clock offset and propagation-asymmetry bounds from round-trip timestamps.
