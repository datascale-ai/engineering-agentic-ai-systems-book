# Chapter 25: Multimodal Interaction and Real-Time Coordination

## Abstract

When an agent simultaneously ingests text, speech, camera frames, uploaded files, and external sensor readings, encoding overhead, network jitter, and incremental transcript revisions violate the assumption that what occurs earlier arrives earlier. These timing inversions cause spoken references to bind to stale frames, brief backchannel cues to trigger false interruptions, delayed drafts to overwrite finalized text, and expired sensor readings to drive automated writes. Starting from a temporal-misalignment scenario in multimodal expense inspection, this chapter defines `mm-event-v1`, a unified event contract spanning five modalities, and develops a dual-clock skew and transit-delay decomposition, a bounded jitter reordering window, monotonic version fencing, and freshness guards. It then compares cascaded real-time pipelines with full-duplex end-to-end pipelines and specifies a six-state turn-taking state machine incorporating semantic endpoint detection, adaptive interruption routing, and controlled degradation. Finally, a controlled discrete-event simulation of 20 cases across five common misalignment categories quantifies the trade-offs among temporal alignment, turn accuracy, degradation resilience, and coordination latency, states the evidence boundary separating simulated timestamps from live hardware media pipelines, and outlines architecture selection, verification scenarios, and operational diagnostics for deployed services.

## Keywords

Multimodal interaction · Real-time coordination · Dual-clock alignment · Jitter buffer · Version fencing · Semantic endpoint detection · Adaptive interruption · Coreference resolution · Graceful degradation

Before reading this chapter, familiarity with [perception and environment interaction in Chapter 21](../part5/ch21_perception_environment.md), [session state and event logs in Chapter 23](ch23_sessions_events_state.md), and [streaming buffers and out-of-band cancellation in Chapter 24](ch24_streaming_interrupts.md) is helpful. This chapter first derives multimodal timing and coordination mechanisms, then presents a minimal coordinator implemented with the Python standard library alongside a 20-case synthetic misalignment comparison, and concludes with deployment choices and diagnostic workflows for live real-time services.

## 25.1 From multimodal inputs to temporal misalignment

### 25.1.1 How a visual frame arriving 70 ms late triggers a misjudgment

The following constructed scenario illustrates multimodal temporal misalignment and does not correspond to a real corporate incident. An enterprise expense-reimbursement and compliance-inspection assistant receives speech audio, camera video, uploaded policy documents, and field sensor readings from a mobile terminal. An employee holds up a phone to inspect paper receipts, panning the camera while speaking with the agent. The first version of the coordination gateway merges inputs in arrival order: when speech ends, it grabs the most recently received visual frame in memory for model inference; during playback, any microphone energy spike above a fixed threshold immediately interrupts the current utterance.

Inspecting two receipts in succession exposes three concurrent failures under this design. The employee first displays an older receipt for 120 CNY captured as `frame-v1` (capture time `1000 ms`, arrival time `1020 ms`). At `1380 ms`, the employee pans the camera to a new receipt for 480 CNY (`frame-v2`) and speaks at `1400 ms`: “Check the expense item on the right for me.” High-resolution image compression and wireless transmission take `130 ms`, so `frame-v2` reaches the coordinator at `1510 ms`—`70 ms` after the speech transcript arrives at `1440 ms`. Processing events by arrival order, the gateway binds the spoken reference to `frame-v1` already sitting in memory and erroneously approves the claim because 120 CNY falls below the 300 CNY approval threshold. Later, while the agent reads compliance clauses aloud, the employee utters a brief acknowledgment (“uh-huh”); energy-based voice activity detection (VAD) misclassifies it as an interruption and flushes playback. When wireless jitter climbs to `240 ms`, on-screen captions drift further away from the spoken audio.

As Oviatt noted in multimodal interaction research, parallel input streams can depend on one another, and their relative timing shapes how a system interprets them [6](#ref-25-6). When a user says “this one,” speech and video travel over separate paths, so network arrival order can diverge from physical capture order. Placing all five input streams on a shared timeline of physical capture timestamps and coordinator receive timestamps exposes three structural flaws. First, the gateway treats network arrival order as physical causal order, allowing an earlier-arriving stale frame to mask a slower-moving new frame. Second, incremental speech transcription and asynchronous document parsing lack monotonic version fencing, permitting delayed drafts or outdated file outputs to overwrite finalized state. Third, the system neither separates brief backchannel feedback from genuine barge-in during overlapping speech nor enters an explicit degraded state when packets drop, video stalls, or sensor readings expire.

### 25.1.2 Responsibilities of perception, flow control, and multimodal coordination

Within the architectural layers of this book, [Chapter 21](../part5/ch21_perception_environment.md) examines the observation–action loop between an agent and a software interface, simulator, or embodied environment; [Chapter 23](ch23_sessions_events_state.md) establishes durable session event logs, state versions, and checkpoint recovery contracts; and [Chapter 24](ch24_streaming_interrupts.md) defines high/low buffer watermarks, output generation fencing (`generation_id`), and an out-of-band cancellation bus for single and mixed audio–text streams. This chapter sits above streaming transport and below business planning and tool execution, addressing three upstream coordination questions: how heterogeneous inputs align onto a common time base and commit to a single shared state version; how the system determines when a user turn ends or when incoming activity constitutes a genuine interruption; and how the system maintains session continuity and write safety visibly when one modality degrades or fails. Neural network training for speech recognition, speech synthesis, or visual encoders lies outside the scope of this chapter.

## 25.2 Multimodal event contracts and dual-clock shared state

### 25.2.1 A unified event schema across five modalities

Production multimodal agents routinely coordinate five input classes: text, speech, vision, uploaded files, and external sensors. Text incurs negligible encoding delay and carries explicit submission boundaries. Speech passes through framing, endpointing, and incremental transcription, emitting multiple revisions for the same utterance. Camera frames vary sharply in size and latency with resolution, compression, and link bandwidth. Document parsing runs as an asynchronous long-running job whose older and newer versions may finish out of order. Sensor readings in industrial or warehouse inspection lose physical validity if delivered too late.

To allow a coordinator to process all five channels under uniform rules, this section defines the shared event schema `mm-event-v1`, using JSON Schema Draft 2020-12 to constrain field types, enumerations, and required properties [8](#ref-25-8); cross-chapter schema correspondences appear in [Appendix C](../appendix_c_schemas.md). Table 25.1 lists the core field groups and their runtime validation invariants.

<a id="tab-25-1"></a>

**Table 25.1** Core fields of the shared multimodal event schema (`schema_version: mm-event-v1`)

| Field group | Core fields | Type and constraints | Engineering semantics and validation invariants |
| --- | --- | --- | --- |
| Schema and identity | `schema_version`, `session_id`, `event_id` | Constant string `mm-event-v1` and non-empty identifiers | Identifies contract version, parent session, and globally unique event for deduplication and audit replay |
| Modality and source | `modality`, `source_id` | Enum `text`/`audio`/`vision`/`file`/`sensor` | Distinguishes channel type and physical device (e.g., `mic-0`, `cam-0`); separate devices carry independent clock skew |
| Dual-clock fields | `event_time_ms`, `receive_time_ms` | Non-negative integers (ms) | Cross-modal alignment and coreference rely solely on calibrated `event_time_ms`; jitter and freshness depend on their difference |
| Turn and generation | `turn_id`, `generation_id` | Non-empty string and positive integer | Inherits identity fences from Chapters 23 and 24 to block late media frames from expired turns or obsolete output generations |
| Chunking and revision | `chunk_id`, `revision`, `is_final` | Non-empty identifier, positive integer, and boolean | Advances each chunk or file monotonically by `(is_final, revision)`, rejecting late lower-version overwrites |
| Reference and governance | `state_version`, `ref_target_id`, `privacy_class`, `payload` | Positive integer, nullable reference, privacy-tier enum, and payload object | Binds the target object and shared state version explicitly; governs retention and redaction of raw media by privacy tier |

Schema validation verifies structural conformance alone; it guarantees neither cross-device clock agreement nor business-object validity. If capture sources stamp events with uncalibrated local wall clocks, records that pass `mm-event-v1` validation can still diverge by hundreds of milliseconds during cross-modal alignment. Dual-clock fields therefore must pair with skew estimation and explicit reordering rules.

### 25.2.2 Dual-clock decomposition and bounded jitter reordering windows

Let an event $e$ be produced by capture source $s$ at local clock reading $t_{\mathrm{event}}(e)$ and arrive at the coordinator at coordinator clock reading $t_{\mathrm{recv}}(e)$. Let $\Delta_{\mathrm{skew},s}$ denote the offset of the coordinator clock relative to source $s$ (positive when the coordinator clock runs ahead of source $s$, negative when it lags behind), and let $d_{\mathrm{net}}(e) \ge 0$ denote the total inbound delay from capture completion to coordinator ingress. The two timestamps satisfy

$$
t_{\mathrm{recv}}(e) = t_{\mathrm{event}}(e) + \Delta_{\mathrm{skew},s} + d_{\mathrm{net}}(e),
\qquad
d_{\mathrm{net}}(e) = d_{\mathrm{enc}}(e) + d_{\mathrm{prop}}(e) + d_{\mathrm{jit}}(e).
\tag{25.1}
$$

Equation (25.1) decomposes total inbound delay into encoding and front-end inference time $d_{\mathrm{enc}}(e)$, baseline propagation delay $d_{\mathrm{prop}}(e)$, and variable delay from queueing and retransmission $d_{\mathrm{jit}}(e)$. In RTP, Sender Reports pair an RTP media-clock timestamp with an NTP wall-clock timestamp sampled at the same instant so receivers can relate the time bases of distinct media streams [4](#ref-25-4) (RFC 3550, §6.4.1). Measuring round-trip time (RTT) alone does not identify the clock offset between two devices.

For example, suppose a capture source sends a synchronization request at local time $t_1$, the coordinator receives it at coordinator time $t_2$ and replies at $t_3$, and the source receives the reply at local time $t_4$. Provided both endpoints use the same time units, clock drift over the exchange is negligible, and uplink and downlink propagation delays are roughly symmetric, the coordinator can estimate the offset as $\hat{\Delta}_{\mathrm{skew},s} = [(t_2-t_1)+(t_3-t_4)]/2$ and convert event timestamps to $\hat{t}_{\mathrm{event}}(e) = t_{\mathrm{event}}(e) + \hat{\Delta}_{\mathrm{skew},s}$. If the uplink is 40 ms slower than the downlink, the offset estimate is biased high by 20 ms. In that situation, $t_{\mathrm{recv}}(e)-\hat{t}_{\mathrm{event}}(e)$ can turn negative—a signal to inspect calibration error rather than a physical negative transit time.

Cross-modal reordering arises because $d_{\mathrm{enc}}$ and $d_{\mathrm{jit}}$ differ substantially across modalities. Even when $\Delta_{\mathrm{skew},s}=0$, a high-resolution image incurring $d_{\mathrm{net}}=130\text{ ms}$ paired with a subsequent speech transcript taking $d_{\mathrm{net}}=40\text{ ms}$ produces an inversion where $\hat{t}_{\mathrm{event}}(v_2) < \hat{t}_{\mathrm{event}}(a_1)$ yet $t_{\mathrm{recv}}(v_2) > t_{\mathrm{recv}}(a_1)$. The coordinator absorbs such inversions with a **bounded jitter reordering window** $W_{\mathrm{jit}}$ constrained in both capacity and hold time. A real-time event enters the reordering buffer only if $t_{\mathrm{recv}}(e) - \hat{t}_{\mathrm{event}}(e) \le W_{\mathrm{jit}}$, and exits in calibrated event-time order once the coordinator clock reaches its release instant $\hat{t}_{\mathrm{event}}(e) + W_{\mathrm{jit}}$. This yields an explicit trade-off between late-drop rate and buffer hold latency:

$$
P_{\mathrm{late}}(W_{\mathrm{jit}}) = \Pr\!\bigl(d_{\mathrm{net}}(e) > W_{\mathrm{jit}}\bigr),
\qquad
L_{\mathrm{hold}}(e) = \max\!\bigl(0,\; W_{\mathrm{jit}} - d_{\mathrm{net}}(e)\bigr).
\tag{25.2}
$$

For every event admitted on time ($d_{\mathrm{net}}(e) \le W_{\mathrm{jit}}$), inbound transit delay plus buffer hold time equals $d_{\mathrm{net}}(e) + L_{\mathrm{hold}}(e) = W_{\mathrm{jit}}$. Widening $W_{\mathrm{jit}}$ monotonically lowers $P_{\mathrm{late}}$ and reduces missed cross-modal alignments, while linearly delaying the release of every normally arriving frame up to $W_{\mathrm{jit}}$. Narrowing $W_{\mathrm{jit}}$ shortens initial response time at the cost of dropping visual frames caught in tail jitter. Interactive voice–vision systems commonly configure $W_{\mathrm{jit}}$ between `60` and `150 ms`, adjusting it gently from smoothed jitter estimates under a hard upper bound that prevents unbounded buffer growth.

**Example 25.1. How the jitter reordering window and uncalibrated clock skew alter coreference.** Continuing the receipt sequence from Sect. 25.1.1: `frame-v1` is captured at `et=1000 ms` and arrives at `rt=1020 ms` ($d_{\mathrm{net}}=20\text{ ms}$); `frame-v2` is captured at `et=1380 ms` and arrives at `rt=1510 ms` ($d_{\mathrm{net}}=130\text{ ms}$); speech event `a1` occurs at `et=1400 ms` and arrives at `rt=1440 ms` ($d_{\mathrm{net}}=40\text{ ms}$). Assume clocks are calibrated ($\Delta_{\mathrm{skew}}=0$):

- Under a narrow window $W_{\mathrm{jit}} = 80\text{ ms}$, `a1` waits only $L_{\mathrm{hold}}(a_1) = 80 - 40 = 40\text{ ms}$ and is released for fusion at `1480 ms`. Because `frame-v2` has not yet arrived, only the old frame `frame-v1` is visible. When `frame-v2` reaches the coordinator at `1510 ms`, its $d_{\mathrm{net}} = 130\text{ ms} > 80\text{ ms}$ triggers a late drop, resulting in either misbinding to the old receipt or a forced clarification request.
- Under $W_{\mathrm{jit}} = 150\text{ ms}$, `frame-v2` arrives at `1510 ms` satisfying $130\text{ ms} \le 150\text{ ms}$, is admitted, waits `20 ms`, and commits to state at `1530 ms`. Meanwhile `a1` waits `110 ms` and releases at `1550 ms`. Both frames are now present, and `a1` resolves accurately to `frame-v2` by turn identity and smallest event-time separation $|1380 - 1400| = 20\text{ ms}$.
- If the mobile camera clock runs `200 ms` ahead of the coordinator without calibration ($\Delta_{\mathrm{skew}} = -200\text{ ms}$ in Eq. (25.1)), `frame-v2` carries `et=1580 ms`. Raw subtraction gives `rt - et = 1510 - 1580 = -70 ms`, a nonsensical negative transit time, and places `frame-v2` `180 ms` after the `1400 ms` utterance on the timeline. Applying the estimated offset $\hat{\Delta}_{\mathrm{skew}} = -200\text{ ms}$ recovers $\hat{t}_{\mathrm{event}} = 1380\text{ ms}$ and restores correct ordering and coreference.

### 25.2.3 Version fencing, semantic alignment, and the shared timeline view

Returning out-of-order frames to the physical timeline accomplishes **temporal alignment**; determining which state object an utterance actually refers to requires **semantic alignment**. Two scenarios highlight the difference. First, a user asks “Explain this clause” at `3050 ms` and scrolls the shared screen to `clause-4.2` at `3500 ms`, while the speech transcript arrives at the server only at `3550 ms`. Semantic alignment must resolve back to `clause-3.1`, the view active at `3050 ms` within the same turn, instead of blindly binding to the newly scrolled screen. Second, incremental speech transcription or asynchronous document parsing can deliver a newer revision before a retransmitted older one: a finalized transcript with `revision=2, is_final=true` (“Do not submit; save as draft only”) arrives first, followed `40 ms` later by a stale draft with `revision=1, is_final=false` (“Submit the draft directly”); similarly, parsing for `policy.pdf@v2` can complete before delayed results for `v1` return.

To preserve both monotonic revision progression and cross-modal reference accuracy, the coordinator tracks a committed version tuple $(f^*_k, r^*_k)$ for each revision stream keyed by chunk or file identifier $k$, where $f \in \{0, 1\}$ denotes `is_final` and $r \in \mathbb{Z}^+$ denotes `revision`. A new event $e$ is accepted only if it strictly advances this tuple in lexicographic order. For a speech event $a$ carrying a visual referent within turn $\tau_a$, the coordinator selects the candidate target $v^*(a)$ from the same-turn visual set $\mathcal{V}(\tau_a)$ that minimizes calibrated event-time distance within a maximum alignment tolerance $\Delta_{\max}$:

$$
\bigl(f(e),\, r(e)\bigr) >_{\mathrm{lex}} \bigl(f^*_k,\, r^*_k\bigr),
\qquad
v^*(a) = \arg\min_{v \in \mathcal{V}(\tau_a),\; |\hat{t}_{\mathrm{event}}(v) - \hat{t}_{\mathrm{event}}(a)| \le \Delta_{\max}} \bigl|\hat{t}_{\mathrm{event}}(v) - \hat{t}_{\mathrm{event}}(a)\bigr|.
\tag{25.3}
$$

The lexicographic fence on the left of Eq. (25.3) covers four routine boundaries at once: successive interim revisions advance ($(0,1) \to (0,2)$); a final transcript supersedes an interim draft ($(0,1) \to (1,2)$); late drafts arriving after finalization ($(0,1) \le_{\mathrm{lex}} (1,2)$) and duplicate deliveries ($(1,2) \le_{\mathrm{lex}} (1,2)$) are rejected idempotently; and an explicit `ref_target_id` (such as `policy.pdf`) binds directly to the highest fenced revision of that object. The tolerance bound $\Delta_{\max}$ on the right prevents a video outage from silently falling back to a screenshot captured several seconds earlier: when the candidate set is empty, the coordinator must trigger clarification or degradation rather than guess a target. Figure 25.1 contrasts arrival-order misbinding to the stale frame against dual-clock event-time and version-fenced fusion on a shared physical timeline.

![Shared dual-clock timeline across speech, vision, file, and sensor streams, contrasting arrival-order misbinding to frame-v1 with event-time alignment and version fencing to frame-v2](../../images/ch25/fig-25-01-multimodal-shared-timeline-en.svg)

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
            if age > self.sensor_fresh_ms:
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

    # 4. Sensor freshness guard: physical capture age of 4200 ms (>2000 ms) is rejected at ingress.
    stale_sensor = MMEvent("sn19", "sensor", "t5", "temp-0", 15000, 19200, 1, True, "temp-4.2C")
    assert not coord.ingest(stale_sensor) and coord.stale_rejects == ["sn19"]


if __name__ == "__main__":
    demonstrate()
```

*Listing 25.1 Minimal coordinator implementing dual-clock jitter reordering, monotonic version fencing, and event-time coreference resolution. Requires Python 3.11 or later; uses only the standard library to verify timing and version invariants.*

This minimal implementation verifies four invariants: after skew calibration, the late-arriving `frame-v2` binds accurately within a `150 ms` window; shrinking the window to `80 ms` records the timed-out visual frame in `late_drops` while `max_align_ms` prevents silent fallback to the stale frame; finalized transcripts and newer document parses reject delayed older revisions; and expired sensor readings fail closed at ingress. Its scope boundaries are equally clear: the listing implements neither periodic two-way clock synchronization, durable event-log replay, nor live audio–video decoding. In a deployed service, those responsibilities belong respectively to the transport control protocol, the session event store of Chapter 23, and the media engine.

## 25.3 Real-time pipelines and multimodal turn taking

### 25.3.1 Engineering trade-offs between cascaded and full-duplex end-to-end pipelines

Drawing on the model integration patterns of LiveKit Agents [1](#ref-25-1) and the frame-processing architecture of Pipecat [3](#ref-25-3), this chapter distinguishes two pipeline designs according to whether speech passes through an explicit intermediate text layer. A **cascaded real-time pipeline** chains endpoint detection, streaming automatic speech recognition (ASR), large language model inference, and streaming text-to-speech (TTS). Its main strength is transparency: the intermediate text representation allows deterministic inspection of structured tool arguments before execution and reuses existing permission checks, audit logs, and regression suites. The cost is serial accumulation of first-packet latency across stages, coupled with strict commit gating on incremental transcripts. For example, if speech is initially transcribed as “reimburse 300 CNY” and revised `130 ms` later to “reimburse 3,000 CNY,” crossing an approval threshold, the runtime must never invoke a write tool on an interim draft with `is_final=false`.

A **full-duplex end-to-end pipeline** feeds encoded audio and video streams directly into a native multimodal model and streams encoded audio directly back. Removing intermediate transcription and standalone synthesis can reduce time to first audio and preserve paralinguistic cues such as intonation, stress, and hesitation. Without an explicit transcript, however, auditors have a harder time matching verbatim user requests against executed tool arguments; realized latency and bandwidth consumption also depend strongly on the model, codec, and network path. Under either topology, **the shared state version, tool permission guards, and the out-of-band cancellation bus from Chapter 24 must reside in an external controlled coordinator**; approval boundaries and write authority must never be delegated implicitly to an end-to-end media model.

### 25.3.2 Semantic endpoint detection and adaptive interruption

In full-duplex interaction, turn management hinges on two boundary decisions: determining whether the user has finished speaking (end-of-turn, EOT), and deciding whether audio or interface activity arriving during playback represents a genuine interruption. Acoustic endpointing based solely on a fixed silence duration (such as cutting off after `500 ms` of silence) routinely barges in while a user pauses to think. For instance, if an employee says “Check... not domestic, overseas travel” and a `450 ms` pause triggers premature truncation, the agent can begin retrieving under the opposite intent (“check domestic travel”). To mitigate this, open-source frameworks such as LiveKit Agents layer a lightweight **semantic turn detector** on top of acoustic VAD [2](#ref-25-2), using syntactic completeness and conversational context to lengthen the hold window on unfinished clauses or hesitations and close the turn promptly on complete questions or imperatives.

A second frequent failure arises during **overlapping speech** while the agent is speaking. Skantze's review examines how lexical content, prosody, and gaze serve as turn-taking cues and how systems handle user interruptions [7](#ref-25-7). A short “uh-huh” may be a **backchannel** encouraging the speaker to continue, or it may precede a takeover of the floor; surface words or a brief energy burst alone cannot justify flushing playback. Following LiveKit's **adaptive interruption handling** [2](#ref-25-2), the coordinator should not destroy the active output generation immediately upon detecting external input during playback; instead, it transitions into an `overlapping` observation state and routes the signal according to Table 25.2.

<a id="tab-25-2"></a>

**Table 25.2** Classification and routing of overlapping audio and cross-modal preemption during playback

| Overlapping input category | Typical signal characteristics | State-machine action | Coordination with Chapter 24 cancellation bus |
| --- | --- | --- | --- |
| Backchannel feedback | Short tokens (e.g., “uh-huh,” “got it”), low intent to seize the floor, brief duration | Resume `speaking` after brief observation in `overlapping` | Do not increment `generation_id`; retain queued playback and in-flight tools |
| Transient ambient noise (noise burst) | Cough, keyboard strike, or impact impulse without valid speech transcription | Filter out and resume `speaking`; briefly duck playback volume if needed | Do not trigger cancellation; log noise event for acoustic threshold tuning |
| Genuine speech barge-in | Explicit control phrase (“stop”), complete new intent, or sustained valid speech exceeding decision window | Exit `speaking` immediately and enter a new `listening` turn | Broadcast cancellation frame on out-of-band bus, increment `generation_id`, and flush outbound queue |
| Explicit text or UI preemption | User clicks Stop or submits a new text message mid-playback | Highest-priority preemption; halt current playback and accept the new command | Synthesize out-of-band interrupt synchronously; flush prior generation before starting the new turn |
| Speaker echo leakage (AEC residual) | Residual acoustic signal strongly correlated with currently playing outbound audio | Suppress via echo-reference correlation; prohibit self-interruption | Never trigger cancellation; emit audio front-end alert if residual remains elevated |

Combining semantic endpoint detection, overlap classification, and the degradation transitions of Sect. 25.4 produces the six-state multimodal turn state machine in Fig. 25.2: `idle`, `listening`, `thinking/acting`, `speaking`, `overlapping`, and `degraded`. The diagram separates two core loops during playback: backchannel cues and transient noise follow the dashed path back to `speaking` without disturbing the active generation, whereas confirmed barge-in or explicit text preemption invokes the Chapter 24 out-of-band cancellation bus to flush pending buffers, increment `generation_id`, and enter a new `listening` turn. If an external write tool has already committed before the interruption arrives, the state machine observes the irreversibility boundary of Chapter 24: it stops further playback and preserves the committed audit record rather than rewriting a persisted side effect as unexecuted.

![Six-state multimodal turn state machine covering idle, listening, thinking/acting, speaking, overlapping, and degraded states with adaptive interruption routing and graceful degradation](../../images/ch25/fig-25-02-multimodal-turn-fsm-en.svg)

<a id="fig-25-2"></a>

**Fig. 25.2** Multimodal turn state machine with overlap classification and graceful degradation. The diagram shows transition guards across `idle`, `listening`, `thinking/acting`, `speaking`, `overlapping`, and `degraded`; during playback, `overlapping` separates backchannel or noise recovery from genuine barge-in preemption, while modality faults or excessive synchronization drift explicitly transition the session into `degraded` for bounded continued service

## 25.4 Media synchronization, graceful degradation, and capture privacy

### 25.4.1 Freshness guards and audiovisual synchronization error bounds

A bounded jitter buffer absorbs ordinary network fluctuations, yet it cannot compensate indefinitely for link congestion, peripheral disconnect, or backlogged edge sensors. Drawing on RTP's exponentially smoothed interarrival jitter estimation [4](#ref-25-4), the coordinator monitors two explicit safety bounds: the **physical freshness** of state-bearing modalities (sensor readings and static visual context) and the **relative presentation synchronization error** across continuous media tracks (audio, captions, and video). Let $t_{\mathrm{now}}$ be the coordinator's decision instant, $\hat{t}_{\mathrm{event}}$ the calibrated capture time, and $t_{\mathrm{play}}$ the presentation timestamp. Normal operation requires both bounds to hold:

$$
\mathrm{age}(x, t_{\mathrm{now}}) = t_{\mathrm{now}} - \hat{t}_{\mathrm{event}}(x) \le \tau_{\mathrm{fresh}}(m),
\qquad
\Delta_{\mathrm{AV}} = \bigl|\bigl(t_{\mathrm{play}}(v) - t_{\mathrm{play}}(a)\bigr) - \bigl(\hat{t}_{\mathrm{event}}(v) - \hat{t}_{\mathrm{event}}(a)\bigr)\bigr| \le \tau_{\mathrm{sync}}.
\tag{25.4}
$$

The first inequality in Eq. (25.4) establishes that freshness must be measured from capture time $\hat{t}_{\mathrm{event}}(x)$ rather than arrival time $t_{\mathrm{recv}}(x)$. If a cold-chain temperature and humidity reading sits queued in an edge gateway for `4.2 s` before reaching the coordinator, arrival time makes it look brand new, yet its physical age far exceeds $\tau_{\mathrm{fresh}}(\text{sensor}) = 2000\text{ ms}$; the system must never authorize automated warehouse release or trigger a write tool from that reading. The second inequality tracks playback drift $\Delta_{\mathrm{AV}}$ between audio and video relative to their original capture offset. Once measured drift reaches $\tau_{\mathrm{sync}} = 120\text{ ms}$, stretching the jitter buffer further only worsens conversational stalls. A safer response switches to **captions-first mode** (`captions_first_av_resync`), prioritizing text captions tagged with the exact `turn_id` so critical business facts stay accurate while audiovisual sync points reset in the background.

### 25.4.2 Modality-loss graceful degradation matrix and recovery criteria

A multimodal system should neither abort an entire session because one peripheral disconnects nor degrade silently so users assume the agent still sees live video or current sensor readings. Table 25.3 specifies trigger thresholds, target degradation modes, fallback safety actions, user-visible disclosures, and hysteretic recovery criteria across six modality faults. Each recovery criterion requires sustained compliance tighter than the entry threshold to prevent rapid mode oscillation when link quality hovers near the boundary.

<a id="tab-25-3"></a>

**Table 25.3** Graceful degradation and recovery matrix for modality failures

| Failed modality and fault signal | Trigger threshold | Degradation mode | Fallback path and safety action | User-visible notification | Recovery criterion (with hysteresis) |
| --- | --- | --- | --- | --- | --- |
| Uplink audio packet loss or ASR timeout | Packet loss $\ge 20\%$ for `2 s` continuously | `text_only` | Preserve session and `state_version`; switch to text input | Explicitly inform user that voice is unstable, text mode is active, and draft state is preserved | Packet loss below `5%` for `5 s` continuously plus user confirmation to resume |
| Video frame drops or camera disconnect | Continuous frame loss $\ge 3\text{ s}$ | `audio_plus_file` | Freeze stale visual frame and disable implicit visual coreference; fall back to speech plus static file upload | Notify user that video is interrupted, old-frame referencing is disabled, and file upload is available | Receipt of a fresh complete keyframe with updated calibrated event time |
| Audiovisual synchronization drift | $\Delta_{\mathrm{AV}} \ge 120\text{ ms}$ | `captions_first_av_resync` | Realign jitter buffer and deliver captions first keyed by `turn_id` | Inform user of network jitter and that captions will lead playback | $\Delta_{\mathrm{AV}} < 60\text{ ms}$ across `3` consecutive measurement windows |
| Stale sensor reading | $\mathrm{age} \ge 2000\text{ ms}$ | `sensor_stale_manual_check` | Block automated write tools and automatic approval; route to manual on-site inspection | Inform user that sensor data has expired and automated execution is paused | Receipt of a fresh, validated sensor reading |
| Delayed older file-parse result | Lower `revision` received for same `file_id` | `version_fence_drop` | Retain only the highest revision in shared state; discard stale packet with audit record | Keep active filename and version continuously visible in the UI | No state transition needed; single-event fence drop logged for audit |
| Full real-time media disconnect | Audio and video disconnected $\ge 5\text{ s}$ | `text_only` | Trigger Chapter 23 snapshot catch-up and continue draft work in the durable text session | Notify user that live audio/video disconnected and the session has switched to durable text | Real-time media transport restored and heartbeat probe succeeds |

**Example 25.2. State gating when a stale sensor reading and a delayed older file arrive in sequence.** During a warehouse compliance inspection session, an operator uploads an updated compliance checklist `policy.pdf@v2` at `et=18200 ms` (`rt=18260 ms`). Fifty milliseconds later, at `rt=18310 ms`, an asynchronous parse job for the older `policy.pdf@v1` (`et=17800 ms`) finishes and returns late. Then, at `rt=19200 ms`, the coordinator receives a cold-chain temperature reading `sn19` whose physical capture timestamp is `et=15000 ms`. The coordinator evaluates two guards in turn. First, for the delayed `policy.pdf@v1`, Eq. (25.3) compares `(1, 1) <= (1, 2)`, executes `version_fence_drop`, logs the rejection for audit, and keeps `v2` as the active checklist. Second, for `sn19`, Eq. (25.4) yields $\mathrm{age} = 19200 - 15000 = 4200\text{ ms} > 2000\text{ ms}$, triggering `sensor_stale_manual_check`: the turn state machine transitions from `thinking/acting` to `degraded`, blocks the write tool that would automatically mark the shipment compliant and release it, and displays an explicit notice (“Temperature reading is 4.2 s stale; automatic release has been paused and routed to manual review”). An arrival-order baseline would both overwrite `v2` with `v1` and treat the 4.2 s expired reading as live data to authorize release.

### 25.4.3 Capture permissions and multimodal privacy minimization

Speech, video, and document images frequently contain personally identifiable and biometric information. The W3C Media Capture and Streams specification distinguishes between a track whose source is temporarily unable to supply data (`muted`), a track disabled by the application (`enabled=false`), and a terminated track (`readyState=ended`) [5](#ref-25-5). When a user mutes the microphone inside an application UI, code often toggles only `enabled`; listening exclusively for a `mute` event misses that user action. Likewise, when an application calls `stop()` directly on a track, cleanup logic cannot rely on an `ended` event firing.

Aligned with the governance controls in [Chapter 29](../part7/ch29_security_safety_alignment.md), the coordinator verifies capture authorization before ingestion, exposes active capture indicators throughout the session, and stops referencing cached frames or audio buffers as soon as user action or track state changes. Routine operational logs retain only redacted extractions, object digests, timing metadata, and `privacy_class` labels. Any audit workflow that genuinely requires retaining raw audio or video requires separate approval, encryption, and isolated storage.

## 25.5 Controlled comparison: discrete-event simulation of misaligned multimodal interaction

### 25.5.1 Experimental questions, 20 synthetic cases, and policy settings

The controlled discrete-event simulation in this section runs a fixed fixture to test two quantitative questions. First, whether combining dual-clock event-time alignment, monotonic version fencing, adaptive interruption routing, and explicit degradation eliminates the systematic errors of arrival-order fusion across object association accuracy, turn-decision accuracy, and degradation success rate. Second, what synchronization-error and response-latency trade-offs these mechanisms introduce across normal alignment, incremental transcript revision, and link-fault conditions.

The fixture comprises 20 original synthetic multimodal interaction cases (`MM25-01` through `MM25-20`) spanning text, speech, vision, files, and sensors across five high-frequency misalignment and fault categories. All 20 cases run on the identical fixture under two coordination policies: `arrival_order_fusion` (orders events by `receive_time_ms`, binds to the most recently received object, commits eagerly on interim transcripts, treats any overlapping audio during playback as an interruption, and performs no degradation checks) and `turn_ref_time_fusion` (aligns jointly by `turn_id`, `ref_target_id`, and calibrated `event_time_ms`, enforces monotonic version fencing, filters backchannel and noise, and triggers degradation according to the thresholds in Table 25.3). Table 25.4 summarizes the case composition and policy rules.

<a id="tab-25-4"></a>

**Table 25.4** Composition of the 20 synthetic multimodal cases in Sect. 25.5 and comparison of the two coordination policies

| Case category (case IDs) | Count | Injected timing or fault pattern | `arrival_order_fusion` behavior | `turn_ref_time_fusion` behavior |
| --- | ---: | --- | --- | --- |
| Stale image with new speech (`MM25-01`–`MM25-05`) | 5 | New frame arrives `70 ms` after speech, dual-receipt reordering, scroll misalignment, normal sync, delayed old-frame retransmission | Binds to the visual frame arriving most recently before speech | Resolves by same turn and minimum `event_time_ms` gap within `150 ms` window |
| Incremental transcript revision (`MM25-06`–`MM25-09`) | 4 | “300” revised to “3,000,” stale draft arrives `40 ms` after final, ID revision, `450 ms` pause before negation | Commits eagerly on first draft or allows delayed older revision to overwrite | Waits for `is_final=true`, selects lexicographically highest revision, rejects stale draft |
| Overlapping speech and preemption (`MM25-10`–`MM25-13`) | 4 | Backchannel “uh-huh,” genuine barge-in, background cough noise, explicit text preemption during playback | Treats every overlapping sound as an interruption | Triggers barge-in only on genuine speech or explicit text; resumes playback on backchannel and noise |
| Packet loss, jitter, and degradation (`MM25-14`–`MM25-17`) | 4 | `28%` audio packet loss, `3 s` video frame loss, `240 ms` AV drift, full real-time media disconnect | No degradation detection; blocks waiting until timeout (`260 ms`) | Detects threshold crossing, switches to fallback path, bounds residual drift with jitter buffer |
| File and sensor fusion (`MM25-18`–`MM25-20`) | 3 | Delayed parse of older `policy.pdf@v1`, sensor reading `4200 ms` stale, normal three-modality fusion | Selects last-arriving non-audio object, ignoring version and staleness | Binds by `ref_target_id` and highest `revision`; routes stale sensor to manual review |

### 25.5.2 Aggregate and per-category simulation results

Table 25.5 reports aggregate measurements and per-category slices for both policies across all 20 synthetic cases (43 input events in total, all passing strict `mm-event-v1` schema validation). Under `turn_ref_time_fusion`, execution advances online by `receive_time_ms` and enforces a hard jitter-buffer cutoff at $W_{\mathrm{jit}} = 150\text{ ms}$. Synchronization error and coordination response latency are calculated directly from each event's dual-clock differences plus a uniform single-step processing baseline of `15 ms`, without fixed per-category constants.

<a id="tab-25-5"></a>

**Table 25.5** Aggregate and per-category simulation measurements across 20 misaligned multimodal cases (all 43 events conform to `mm-event-v1`)

| Evaluation scope / metric | `arrival_order_fusion` (arrival order) | `turn_ref_time_fusion` (online dual-clock, 150 ms window) | Mechanism explanation |
| --- | ---: | ---: | --- |
| **Overall: Object association accuracy** | 11 / 20 (55.0%) | 20 / 20 (100.0%) | Dual-clock event time and version fencing eliminate misbinding and stale overwrites |
| **Overall: Turn-decision errors** | 11 / 20 | 0 / 20 | Filters backchannel and noise, waits for final transcripts, degrades explicitly on faults |
| **Overall: Modality-failure degradation success rate** | 0 / 5 | 5 / 5 | Covers packet loss, frame loss, high AV drift, full disconnect, and stale sensor (5 cases) |
| **Overall: Mean synchronization error (ms)** | 587.75 | 21.75 | Measured timing gap after eliminating stale frame/file misbinding and 4.2 s expired sensor data |
| **Overall: Maximum synchronization error (ms)** | 4,200.0 | 60.0 | Stale sensors and dropped frames no longer fuse silently; residual error stays within dual-clock bounds |
| **Overall: Mean coordination response latency (ms)** | 493.25 | 77.25 | Normal cases wait selectively within the 150 ms window; fault cases degrade promptly rather than stalling |
| Slice 1: Stale image + new speech (5 cases) — correct / errors / mean latency | 2/5 / 0/5 / 15.00 ms | 5/5 / 0/5 / 29.00 ms | Only `MM25-01` waits 70 ms inside the 150 ms window for the new frame; the other 4 decide on arrival |
| Slice 2: Incremental revision (4 cases) — correct / errors / mean latency | 0/4 / 4/4 / 87.50 ms | 4/4 / 0/4 / 205.00 ms | Baseline commits early drafts or suffers stale overwrites on all 4; waiting for `is_final` adds 117.5 ms |
| Slice 3: Overlapping speech (4 cases) — correct / errors / mean latency | 4/4 / 2/4 / 41.25 ms | 4/4 / 0/4 / 41.25 ms | Baseline falsely interrupts on backchannel `MM25-10` and cough `MM25-12`; routing adds no extra wait |
| Slice 4: Packet loss and jitter (4 cases) — correct / degraded / mean latency | 3/4 / 0/4 / 1,120.00 ms | 4/4 / 4/4 / 92.50 ms | Baseline binds `missing-frame` in `MM25-15` and stalls on disconnects; degradation sharply lowers delay |
| Slice 5: File and sensor (3 cases) — correct / degraded / mean latency | 2/3 / 0/1 / 1,598.33 ms | 3/3 / 1/1 / 15.00 ms | Baseline is overwritten by old file in `MM25-18` and misses 4.2 s stale sensor in `MM25-19` |

The per-category breakdown exposes engineering trade-offs that aggregate averages hide. First, `arrival_order_fusion` still achieves 11/20 (55.0%) object association accuracy only because some cases involve no temporal inversion (such as normally synchronized `MM25-04` and `MM25-20`) or happen to deliver a reordered frame right before speech arrives (in `MM25-02`, `v1` arrives at `2560 ms` and speech arrives at `2570 ms`). Once genuine reordering, screen scrolling, retransmission, transcript revision, or delayed file parsing enters the stream, the naive strategy fails systematically: 3 failures in stale-image cases, 4 in incremental transcript revision, 1 in video frame loss, and 1 in delayed file overwrite—9 object association errors in total. The 11 turn-decision errors stem from 4 premature draft commits, 2 false interruptions on backchannel and cough noise, 4 link faults stalling without degradation, and 1 expired sensor reading not routed to manual inspection.

Second, coordination response latency shifts in **opposite directions across normal and fault slices**. On alignment and revision cases, `turn_ref_time_fusion` pays a deliberate, measurable waiting cost in exchange for accurate coreference and transcript completeness: in Slice 1, waiting `70 ms` inside the `150 ms` jitter window for `frame-v2` in `MM25-01` raises mean coordination latency from `15.00 ms` to `29.00 ms` (if a new frame were delayed past the `150 ms` cutoff—for instance by `10,000 ms`—the coordinator would release at the cutoff rather than block indefinitely); in Slice 2, waiting for actual `is_final` delivery (such as the `500 ms` pause before negation in `MM25-09`) raises mean latency from `87.50 ms` to `205.00 ms`. On packet-loss, frame-loss, and stale-sensor slices, however, promptly switching to healthy modalities or suspending stale readings (`92.50 ms` and `15.00 ms`) avoids multi-second stalls caused by blocking on disconnected streams or expired packets. Across all 20 cases, this lowers overall mean coordination latency from `493.25 ms` to `77.25 ms` and cuts mean synchronization error from `587.75 ms` to `21.75 ms` (maximum error drops from `4,200.0 ms` to `60.0 ms`).

### 25.5.3 Evidence boundaries and scope of interpretation

Bounding the scope of these results keeps local simulation findings from being misread as production service guarantees. The 20-case discrete-event simulation runs on a fixed dual-clock fixture (all 43 test events validated strictly against `mm-event-v1`). Although `turn_ref_time_fusion` advances online by `receive_time_ms` and enforces the `150 ms` jitter-buffer cutoff, single-step processing overhead uses a uniform `15 ms` baseline and includes no real audio hardware, media codecs, or wall-clock measurements across carrier networks. Consequently, the `20/20 (100.0%)` object association accuracy and `0/20` turn-decision errors in Table 25.5 establish only one conclusion: given accurate event timestamps, revision numbers, overlap labels, and fault signals with jitter inside the configured buffer window, the online coordinator, version fence, and degradation state machine deterministically eliminate the structural errors of arrival-order fusion.

These results **cannot** support claims of 100% live speech recognition accuracy, visual comprehension precision, or noise-immune barge-in performance. Four physical and algorithmic error sources absent from the simulation must be evaluated before live deployment: first, acoustic echo cancellation (AEC) residual and room reverberation that can trigger self-interruption; second, streaming ASR word error rates across accents and domain terminology alongside classification errors in the semantic EOT model itself; third, nonstationary jitter induced by real WebRTC congestion control, video picture loss indication (PLI) requests, and adaptive bitrate shifts; and fourth, uncalibrated endpoint clock drift and operating-system scheduling jitter. These live media metrics must be measured separately on real hardware and impaired networks alongside [benchmarking and capacity planning in Chapter 27](../part7/ch27_benchmarking_capacity.md) and [canary rollout and continuous delivery in Chapter 39](../part9/ch39_deployment_continuous_delivery.md), and reported in separate columns from discrete-logic simulation results.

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

Deployed services frequently combine these patterns and integrate directly with the preceding layers of Part VI: the asynchronous execution runtime in [Chapter 22](ch22_orchestration_runtime.md) bounds concurrency and deadlines across visual encoding, document parsing, and multi-tool calls; the durable event log in [Chapter 23](ch23_sessions_events_state.md) persists shared `state_version` checkpoints for disconnect recovery; the high/low buffer watermarks and out-of-band cancellation bus in [Chapter 24](ch24_streaming_interrupts.md) flush pending playback queues within tens of milliseconds on genuine barge-in and isolate late tool callbacks; and the coordination layer of this chapter supplies clock alignment, versioned coreference, turn arbitration, and modality-loss degradation. Capacity bounds are quantified in [Chapter 27](../part7/ch27_benchmarking_capacity.md), security and permission auditing connect to [Chapter 29](../part7/ch29_security_safety_alignment.md) and [Chapter 30](../part7/ch30_production_governance.md), and open-world embodied real-time collaboration is left to [Chapter 35](../part8/ch35_open_problems.md).

### 25.6.2 Deriving verification scenarios from service objectives

Before launching a multimodal coordination service, translate each service objective into fault-injection acceptance scenarios that can be exercised independently, so a single average latency number cannot conceal stale-frame misbinding, false interruptions, or silent failures. Table 25.7 maps five core service objectives to design mechanisms, fault injections, and primary observables.

<a id="tab-25-7"></a>

**Table 25.7** Multimodal service objectives, coordination mechanisms, and verification inputs

| Service objective | Core design mechanism | Inputs or fault injection to apply | Primary measurements |
| --- | --- | --- | --- |
| Prevent stale-object misbinding under vision–speech reordering | Dual-clock skew calibration, bounded jitter reordering, and `event_time_ms` matching | Inject `50–150 ms` visual delay, screen scrolling, stale-frame retransmission, and `±500 ms` endpoint clock skew | Object association accuracy, out-of-window late-drop rate, count of stale-frame misbindings |
| Prevent version rollback in incremental transcripts and async files | Lexicographic `(is_final, revision)` fence and final-transcript write gate | Construct transcript revisions crossing approval thresholds, stale drafts arriving after final text, and delayed older file parses | Count of audited low-version drops, count of write calls triggered from drafts (target: 0) |
| Resist backchannel interference while responding rapidly to genuine barge-in | Semantic EOT, six-state `overlapping` routing, and Chapter 24 out-of-band cancellation | Alternate backchannel cues, cough bursts, clear spoken barge-in, and UI text preemption during playback | Backchannel false-interruption rate, P95 visible stop latency on genuine barge-in, stale-generation leak count |
| Degrade safely under weak networks, frame loss, and stale sensors | Degradation and hysteretic recovery matrix (Table 25.3) and freshness guards | Inject `25%` audio packet loss, `4 s` video blackout, `240 ms` AV drift, and `4 s` expired sensor packets | Degradation trigger latency, visibility of user notifications, audit records of blocked writes on stale data |
| Enforce privacy minimization across capture and logs | Capture authorization checks, track-state linkage, and redacted structured logging | Mute or revoke camera permission mid-session; audit runtime logs and stored traces | Implicit references to stale frames after revocation (target: 0), scan findings for raw media leakage in logs |

Validation across weak networks and real hardware benefits from a two-tier protocol: run deterministic discrete-event fixtures in continuous regression to verify zero logic regressions in state transitions, version fencing, and degradation guards, then run a live audio–video testbed through a network impairment emulator (injecting loss, delay, and jitter) to measure acoustic barge-in latency, echo self-trigger rates, and video reconnection times.

### 25.6.3 Using operational signals to diagnose multimodal synchronization and turn faults

Production incidents in multimodal services typically present compound symptoms; inspecting model output text alone cannot separate faults in media transport, clock calibration, audio front-ends, or the turn state machine. Operational telemetry should correlate capture timestamps, coordinator receive timestamps, jitter-buffer hold times, version-fence drops, overlap classifications, and active degradation modes along the shared `(session_id, turn_id, generation_id)` key. Table 25.8 lists five recurring signal patterns and their diagnostic paths.

<a id="tab-25-8"></a>

**Table 25.8** Common multimodal operational signals and diagnostic paths

| Observed operational signal pattern | Explanations to verify first | Further diagnostic evidence to collect |
| --- | --- | --- |
| `late_drops` climbs steadily and object coreference triggers frequent clarification | Jitter window $W_{\mathrm{jit}}$ is too narrow, endpoint clock skew is uncalibrated, or uplink bandwidth is congested | Per-`source_id` quantiles of $t_{\mathrm{recv}} - \hat{t}_{\mathrm{event}}$ (checking for negative values), two-way skew estimates, and encoded frame sizes |
| Playback repeatedly cuts off on the agent's own voice or room noise, spiking cancellation logs | Acoustic echo cancellation failed, VAD energy threshold is too low, or `overlapping` routing is disabled | Audio echo-reference correlation over the `500 ms` preceding cancellation, overlap classification distribution, and `speech_type` logs |
| Agent interrupts after a half-second pause and users repeatedly correct prior utterances | Fixed silence threshold used instead of semantic EOT, or pause tolerance window is too short | `is_final` revision trajectories around cutoffs, pause-duration distributions, and rate of subsequent negation corrections |
| Screen appears static while the model keeps referencing a receipt from several seconds ago | Video frame loss failed to trigger `audio_plus_file` freeze, or track `enabled`, `muted`, and `readyState` checks are missing | $\mathrm{age}(v, t_{\mathrm{now}})$ of the latest keyframe, track lifecycle events, and configured $\Delta_{\max}$ tolerance |
| Degradation mode oscillates rapidly between `text_only` and normal operation | Recovery criteria lack hysteresis, or single-frame jitter spikes trigger mode switches | Sliding-window time series of packet loss and $\Delta_{\mathrm{AV}}$, frequency of `degraded` entries/exits, and state dwell-time distribution |

When triaging live faults, verify the time base and state guards before widening the jitter buffer or complicating prompts. If a class of mobile endpoints runs `400 ms` ahead of coordinator time, stretching $W_{\mathrm{jit}}$ to `500 ms` slows interaction for every healthy user without fixing the cross-device timeline inversion. Assigning each operational signal to a concrete clock, buffer, version, or turn layer keeps multimodal real-time behavior predictable under variable networks and hardware.

Multiple members reaching unanimous agreement on the same visual frame can still rely on a single stale observation. For instance, two agents may both read “pending approval” from a screenshot even though the backend service canceled the request moments after capture. Systems must record frame capture time, coordinator receive time, and the final state verification prior to action separately; adding more votes never narrows that gap. [Chapter 20](../part5/ch20_collective_reasoning.md) examines correlation among judgments, and [Chapter 21](../part5/ch21_perception_environment.md) examines re-observation after environment changes.

## Chapter summary

Real-time multimodal coordination turns heterogeneous capture streams into shared context governed by a common time base, version fences, and explicit turn states. Addressing clock skew, transport reordering, incremental revisions, overlapping speech, and partial modality loss, this chapter defined the five-modality `mm-event-v1` schema and separated temporal alignment from semantic alignment through dual-clock delay decomposition, bounded jitter reordering windows, lexicographic version fencing, and freshness guards. On that foundation, it contrasted cascaded and full-duplex pipelines and specified a six-state turn state machine integrating semantic endpoint detection, adaptive interruption routing, and transparent graceful degradation.

The 20-case discrete-event comparison in Sect. 25.5 demonstrated the structural gains of these controls across reordered coreference, transcript revision, overlapping speech, link impairment, and file/sensor fusion, exposed the latency trade-off between bounded alignment waits and rapid fault degradation, and drew a sharp evidence boundary between timestamped logic simulation and live hardware media paths. This chapter completes Part VI's four-layer runtime infrastructure—asynchronous execution runtimes (Chapter 22), durable sessions and event state (Chapter 23), streaming backpressure and out-of-band interruption (Chapter 24), and real-time multimodal coordination (Chapter 25). Part VII turns next to systematic evaluation, capacity planning, and safety and reliability governance for agentic systems.

## References

<a id="ref-25-1"></a>

[1] LiveKit (n.d.) LiveKit Agents Architecture: Multimodal Pipelines and Real-Time Transport. [Official documentation](https://docs.livekit.io/agents/). Accessed 27 Nov 2026. Open-source engineering reference on architectural trade-offs between cascaded voice pipelines and full-duplex model chains.

<a id="ref-25-2"></a>

[2] LiveKit (n.d.) Turn Detection and Adaptive Interruption Handling (`TurnHandlingOptions`). [LiveKit documentation](https://docs.livekit.io/agents/build/turns/). Accessed 27 Nov 2026. Engineering basis for semantic endpoint detection, backchannel filtering, and false-interruption recovery.

<a id="ref-25-3"></a>

[3] Pipecat (n.d.) [Pipeline & Frame Processing](https://docs.pipecat.ai/guides/learn/pipeline).

<a id="ref-25-4"></a>

[4] Schulzrinne H, Casner S, Frederick R, Jacobson V (2003) RTP: A Transport Protocol for Real-Time Applications. IETF RFC 3550, July 2003. <https://datatracker.ietf.org/doc/html/rfc3550>. Accessed 27 Nov 2026. Standard specification for media capture timestamps, synchronization sources, and jitter-buffer estimation.

<a id="ref-25-5"></a>

[5] W3C (n.d.) [Media Capture and Streams](https://www.w3.org/TR/mediacapture-streams/). MediaStreamTrack, Media Flow and Life-cycle.

<a id="ref-25-6"></a>

[6] Oviatt S (1999) Ten Myths of Multimodal Interaction. Communications of the ACM 42(11):74–81. <https://doi.org/10.1145/319382.319398>.

<a id="ref-25-7"></a>

[7] Skantze G (2021) Turn-taking in Conversational Systems and Human-Robot Interaction: A Review. Computer Speech & Language 67:101178. <https://doi.org/10.1016/j.csl.2020.101178>.

<a id="ref-25-8"></a>

[8] JSON Schema (2022) [JSON Schema Validation: A Vocabulary for Structural Validation of JSON](https://json-schema.org/draft/2020-12/json-schema-validation). Draft 2020-12, §6.
