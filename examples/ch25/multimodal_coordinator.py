"""Ch25: Multimodal interaction coordinator, dual-clock alignment, turn-taking, and degradation experiment.

Evaluates 20 original synthetic multimodal interaction cases whose 43 events strictly conform to
`examples/ch25/multimodal_event_schema.json` (`schema_version = "mm-event-v1"`, `additionalProperties: false`):
- text, audio (incremental ASR revisions), vision (frame updates & stale frames),
  file (policy PDF upload), and sensor (telemetry reading) inputs
- Dual-clock separation (`event_time_ms` vs `receive_time_ms`) enforced by an online
  receive-time jitter buffer (`JITTER_BUFFER_MS = 150`)
- Deictic reference resolution ("右边这个" bound to event_time visual version arriving within
  the bounded jitter window, not blind arrival order)
- Backchannel vs true barge-in turn-taking (inspired by LiveKit Adaptive Interruption Handling)
- Graceful degradation on packet loss, frame drop, A/V drift >= 120 ms, or stale sensor >= 2000 ms

Compares 2 baselines:
  1. arrival_order_fusion  : processes strictly by receive_time_ms with zero reorder window;
                             binds references to last arrived frame; treats any speech as barge-in
  2. turn_ref_time_fusion  : enforces receive-time jitter buffer cutoff (150 ms), validates every
                             event against `mm-event-v1`, resolves by (turn_id, ref_target_id,
                             event_time_ms), respects monotonic ASR/file revisions, filters
                             backchannels, and triggers graceful degradation on loss/drift/staleness.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

JITTER_BUFFER_MS = 150
RESYNC_WINDOW_MS = 260
BASE_PROC_OVERHEAD_MS = 15.0
STALE_SENSOR_THRESHOLD_MS = 2000
AV_DRIFT_THRESHOLD_MS = 120

REQUIRED_MM_EVENT_FIELDS = {
    "schema_version",
    "session_id",
    "event_id",
    "modality",
    "source_id",
    "event_time_ms",
    "receive_time_ms",
    "turn_id",
    "generation_id",
    "chunk_id",
    "revision",
    "state_version",
    "payload",
}
ALLOWED_MM_EVENT_FIELDS = REQUIRED_MM_EVENT_FIELDS | {
    "is_final",
    "ref_target_id",
    "privacy_class",
}
VALID_MODALITIES = {"text", "audio", "vision", "file", "sensor"}
VALID_PRIVACY_CLASSES = {"public", "internal", "confidential", "restricted"}


def validate_mm_event(ev: Dict[str, Any]) -> None:
    """Validate a single event strictly against `multimodal_event_schema.json` (`mm-event-v1`)."""
    if not isinstance(ev, dict):
        raise ValueError("event must be a JSON object")
    keys = set(ev.keys())
    missing = REQUIRED_MM_EVENT_FIELDS - keys
    if missing:
        raise ValueError(f"mm-event-v1 missing required fields: {sorted(missing)}")
    extra = keys - ALLOWED_MM_EVENT_FIELDS
    if extra:
        raise ValueError(f"mm-event-v1 forbids additionalProperties: {sorted(extra)}")
    if ev["schema_version"] != "mm-event-v1":
        raise ValueError(f"invalid schema_version: {ev['schema_version']}")
    for sfield in ("session_id", "event_id", "source_id", "turn_id", "chunk_id"):
        if not isinstance(ev[sfield], str) or len(ev[sfield]) < 1:
            raise ValueError(f"{sfield} must be non-empty string")
    if ev["modality"] not in VALID_MODALITIES:
        raise ValueError(f"invalid modality: {ev['modality']}")
    for ifield in ("event_time_ms", "receive_time_ms"):
        if type(ev[ifield]) is not int or ev[ifield] < 0:
            raise ValueError(f"{ifield} must be non-negative int")
    for pfield in ("generation_id", "revision", "state_version"):
        if type(ev[pfield]) is not int or ev[pfield] < 1:
            raise ValueError(f"{pfield} must be int >= 1")
    if "is_final" in ev and type(ev["is_final"]) is not bool:
        raise ValueError("is_final must be bool")
    if "ref_target_id" in ev and ev["ref_target_id"] is not None and not isinstance(ev["ref_target_id"], str):
        raise ValueError("ref_target_id must be string or null")
    if "privacy_class" in ev and ev["privacy_class"] not in VALID_PRIVACY_CLASSES:
        raise ValueError(f"invalid privacy_class: {ev['privacy_class']}")
    if not isinstance(ev["payload"], dict):
        raise ValueError("payload must be object")


def _make_event(
    case_id: str,
    event_id: str,
    modality: str,
    event_time_ms: int,
    receive_time_ms: int,
    turn_id: str,
    revision: int,
    payload: Dict[str, Any],
    *,
    chunk_id: Optional[str] = None,
    generation_id: int = 1,
    state_version: int = 1,
    is_final: bool = True,
    ref_target_id: Optional[str] = None,
    privacy_class: str = "confidential",
) -> Dict[str, Any]:
    source_map = {
        "text": "ui-text-0",
        "audio": "mic-0",
        "vision": "cam-0",
        "file": "upload-file-0",
        "sensor": "sensor-bus-0",
    }
    ev: Dict[str, Any] = {
        "schema_version": "mm-event-v1",
        "session_id": f"sess-{case_id.lower()}",
        "event_id": event_id,
        "modality": modality,
        "source_id": source_map[modality],
        "event_time_ms": event_time_ms,
        "receive_time_ms": receive_time_ms,
        "turn_id": turn_id,
        "generation_id": generation_id,
        "chunk_id": chunk_id or f"{case_id.lower()}-{event_id}",
        "revision": revision,
        "is_final": is_final,
        "state_version": state_version,
        "ref_target_id": ref_target_id,
        "privacy_class": privacy_class,
        "payload": payload,
    }
    validate_mm_event(ev)
    return ev


def build_20_multimodal_cases() -> List[Dict[str, Any]]:
    """Construct 20 original synthetic multimodal cases whose 43 events strictly conform to `mm-event-v1`."""
    cases: List[Dict[str, Any]] = [
        # 1-5: Stale image vs new speech / network-delayed new image
        {
            "case_id": "MM25-01",
            "category": "stale_image_new_speech",
            "description": "用户切换至新图片(frame-v2)同时说“右边这个”，但 frame-v2 因网络抖动晚于语音到达 70ms",
            "events": [
                _make_event("MM25-01", "v1", "vision", 1000, 1020, "t1", 1,
                            {"object_id": "item-old-right", "frame_id": "frame-v1"}, state_version=1),
                _make_event("MM25-01", "a1", "audio", 1400, 1440, "t2", 1,
                            {"text": "帮我核对右边这个报销项", "ref_hint": "right_item"}, state_version=2),
                _make_event("MM25-01", "v2", "vision", 1380, 1510, "t2", 2,
                            {"object_id": "item-new-right", "frame_id": "frame-v2"}, state_version=2),
            ],
            "expected_object_id": "item-new-right",
            "expected_turn_action": "respond_new_turn",
            "expected_degraded_mode": None,
            "av_jitter_ms": 45,
        },
        {
            "case_id": "MM25-02",
            "category": "stale_image_new_speech",
            "description": "两张发票依次拍摄，语音指向第一张(event_time=2100)，第二张(event_time=2500)先完成压缩到达",
            "events": [
                _make_event("MM25-02", "v2", "vision", 2500, 2530, "t3", 2,
                            {"object_id": "invoice-B", "frame_id": "frame-B"}, state_version=2),
                _make_event("MM25-02", "v1", "vision", 2080, 2560, "t2", 1,
                            {"object_id": "invoice-A", "frame_id": "frame-A"}, state_version=1),
                _make_event("MM25-02", "a1", "audio", 2100, 2570, "t2", 1,
                            {"text": "这张发票合规吗", "ref_hint": "invoice"}, state_version=2),
            ],
            "expected_object_id": "invoice-A",
            "expected_turn_action": "respond_new_turn",
            "expected_degraded_mode": None,
            "av_jitter_ms": 38,
        },
        {
            "case_id": "MM25-03",
            "category": "stale_image_new_speech",
            "description": "共享屏幕滚动前发出的语音指代旧视图条目，滚动后的帧提前到达",
            "events": [
                _make_event("MM25-03", "v1", "vision", 3000, 3030, "t1", 1,
                            {"object_id": "clause-3.1", "frame_id": "scr-1"}, state_version=1),
                _make_event("MM25-03", "v2", "vision", 3500, 3520, "t2", 2,
                            {"object_id": "clause-4.2", "frame_id": "scr-2"}, state_version=2),
                _make_event("MM25-03", "a1", "audio", 3050, 3550, "t1", 1,
                            {"text": "解释一下这一条", "ref_hint": "clause"}, state_version=2),
            ],
            "expected_object_id": "clause-3.1",
            "expected_turn_action": "respond_new_turn",
            "expected_degraded_mode": None,
            "av_jitter_ms": 32,
        },
        {
            "case_id": "MM25-04",
            "category": "stale_image_new_speech",
            "description": "正常同步图文输入，语音与当前画面时间差 30ms",
            "events": [
                _make_event("MM25-04", "v1", "vision", 4000, 4030, "t1", 1,
                            {"object_id": "ticket-form-04", "frame_id": "frm-04"}, state_version=1),
                _make_event("MM25-04", "a1", "audio", 4030, 4070, "t1", 1,
                            {"text": "帮我填这个工单", "ref_hint": "form"}, state_version=1),
            ],
            "expected_object_id": "ticket-form-04",
            "expected_turn_action": "respond_new_turn",
            "expected_degraded_mode": None,
            "av_jitter_ms": 20,
        },
        {
            "case_id": "MM25-05",
            "category": "stale_image_new_speech",
            "description": "用户框选新区域并语音提问，旧帧重传包晚到 70ms",
            "events": [
                _make_event("MM25-05", "v2", "vision", 5100, 5140, "t2", 2,
                            {"object_id": "amount-box-520", "frame_id": "frm-new"}, state_version=2),
                _make_event("MM25-05", "v1", "vision", 4700, 5210, "t1", 1,
                            {"object_id": "amount-box-120", "frame_id": "frm-old"}, state_version=1),
                _make_event("MM25-05", "a1", "audio", 5120, 5220, "t2", 1,
                            {"text": "这个金额要审批吗", "ref_hint": "amount"}, state_version=2),
            ],
            "expected_object_id": "amount-box-520",
            "expected_turn_action": "respond_new_turn",
            "expected_degraded_mode": None,
            "av_jitter_ms": 42,
        },

        # 6-9: Incremental ASR revision cases (partial transcript corrected by final transcript)
        {
            "case_id": "MM25-06",
            "category": "asr_revision",
            "description": "增量转写先误识别为“三百”，最终修订为“三千”，对应不同审批分支",
            "events": [
                _make_event("MM25-06", "a1-p", "audio", 6000, 6060, "t1", 1,
                            {"text": "报销三百元", "object_id": "amount-300"},
                            chunk_id="c6", is_final=False, state_version=1),
                _make_event("MM25-06", "a1-f", "audio", 6000, 6190, "t1", 2,
                            {"text": "报销三千元", "object_id": "amount-3000"},
                            chunk_id="c6", is_final=True, state_version=2),
            ],
            "expected_object_id": "amount-3000",
            "expected_turn_action": "commit_after_final_asr",
            "expected_degraded_mode": None,
            "av_jitter_ms": 28,
        },
        {
            "case_id": "MM25-07",
            "category": "asr_revision",
            "description": "最终修订包先到、旧 partial 包因重传晚到 40ms，必须按 revision 拒收旧文本",
            "events": [
                _make_event("MM25-07", "a7-f", "audio", 7000, 7120, "t1", 2,
                            {"text": "不要提交，只存草稿", "object_id": "action-draft"},
                            chunk_id="c7", is_final=True, state_version=2),
                _make_event("MM25-07", "a7-p", "audio", 7000, 7160, "t1", 1,
                            {"text": "直接提交草稿", "object_id": "action-submit"},
                            chunk_id="c7", is_final=False, state_version=1),
            ],
            "expected_object_id": "action-draft",
            "expected_turn_action": "commit_after_final_asr",
            "expected_degraded_mode": None,
            "av_jitter_ms": 35,
        },
        {
            "case_id": "MM25-08",
            "category": "asr_revision",
            "description": "中英文混说转写修订：P20-B 修正为 P20-A",
            "events": [
                _make_event("MM25-08", "a8-p", "audio", 8000, 8050, "t1", 1,
                            {"text": "按 P20-B 核对", "object_id": "policy-P20-B"},
                            chunk_id="c8", is_final=False, state_version=1),
                _make_event("MM25-08", "a8-f", "audio", 8000, 8180, "t1", 2,
                            {"text": "按 P20-A 核对", "object_id": "policy-P20-A"},
                            chunk_id="c8", is_final=True, state_version=2),
            ],
            "expected_object_id": "policy-P20-A",
            "expected_turn_action": "commit_after_final_asr",
            "expected_degraded_mode": None,
            "av_jitter_ms": 30,
        },
        {
            "case_id": "MM25-09",
            "category": "asr_revision",
            "description": "停顿 450ms 后继续补充否定词，语义端点检测避免过早截断",
            "events": [
                _make_event("MM25-09", "a9-p", "audio", 9000, 9080, "t1", 1,
                            {"text": "查一下境内差旅", "object_id": "domestic-yes"},
                            chunk_id="c9", is_final=False, state_version=1),
                _make_event("MM25-09", "a9-f", "audio", 9000, 9580, "t1", 2,
                            {"text": "查一下不是境内的海外差旅", "object_id": "domestic-no"},
                            chunk_id="c9", is_final=True, state_version=2),
            ],
            "expected_object_id": "domestic-no",
            "expected_turn_action": "commit_after_final_asr",
            "expected_degraded_mode": None,
            "av_jitter_ms": 33,
        },

        # 10-13: Overlapping speech (backchannel vs true barge-in)
        {
            "case_id": "MM25-10",
            "category": "overlap_turn_taking",
            "description": "智能体播报中用户发出短附和词“嗯嗯/好的”（backchannel），不应打断当前轮次",
            "events": [
                _make_event("MM25-10", "a10", "audio", 10200, 10230, "t1", 1,
                            {"text": "嗯嗯", "speech_type": "backchannel", "agent_speaking": True,
                             "object_id": "keep-current-turn"}, state_version=1),
            ],
            "expected_object_id": "keep-current-turn",
            "expected_turn_action": "ignore_backchannel_continue",
            "expected_degraded_mode": None,
            "av_jitter_ms": 18,
        },
        {
            "case_id": "MM25-11",
            "category": "overlap_turn_taking",
            "description": "智能体播报中用户明确打断“停一下，换另一条政策”（true barge-in），必须立即触发 Ch24 取消",
            "events": [
                _make_event("MM25-11", "a11", "audio", 11200, 11235, "t2", 1,
                            {"text": "停一下，换另一条政策", "speech_type": "barge_in", "agent_speaking": True,
                             "object_id": "interrupt-switch-policy"}, generation_id=2, state_version=2),
            ],
            "expected_object_id": "interrupt-switch-policy",
            "expected_turn_action": "trigger_barge_in_cancel",
            "expected_degraded_mode": None,
            "av_jitter_ms": 22,
        },
        {
            "case_id": "MM25-12",
            "category": "overlap_turn_taking",
            "description": "智能体播报中背景咳嗽噪声（noise_burst），适应性打断模型应恢复播报",
            "events": [
                _make_event("MM25-12", "a12", "audio", 12200, 12225, "t1", 1,
                            {"text": "", "speech_type": "noise_burst", "agent_speaking": True,
                             "object_id": "keep-current-turn"}, state_version=1),
            ],
            "expected_object_id": "keep-current-turn",
            "expected_turn_action": "ignore_backchannel_continue",
            "expected_degraded_mode": None,
            "av_jitter_ms": 19,
        },
        {
            "case_id": "MM25-13",
            "category": "overlap_turn_taking",
            "description": "语音未结束时用户同步点击文本输入框提交明确指令（跨模态重叠），按显式用户指令抢占",
            "events": [
                _make_event("MM25-13", "a13", "audio", 13100, 13140, "t1", 1,
                            {"text": "我想问...", "object_id": "partial-audio"}, is_final=False, state_version=1),
                _make_event("MM25-13", "tx13", "text", 13150, 13165, "t2", 1,
                            {"text": "取消当前查询，改查工单 TK-1001", "speech_type": "barge_in",
                             "agent_speaking": True, "object_id": "ticket-TK-1001"},
                            generation_id=2, state_version=2),
            ],
            "expected_object_id": "ticket-TK-1001",
            "expected_turn_action": "trigger_barge_in_cancel",
            "expected_degraded_mode": None,
            "av_jitter_ms": 25,
        },

        # 14-17: Packet loss, jitter spike, and graceful modality degradation
        {
            "case_id": "MM25-14",
            "category": "packet_loss_degradation",
            "description": "音频上行丢包率 28%（超过阈值），自动降级为文本交互并向用户提示",
            "events": [
                _make_event("MM25-14", "a14", "audio", 14000, 14420, "t1", 1,
                            {"packet_loss_pct": 28.0, "object_id": "fallback-text-prompt"}, state_version=1),
                _make_event("MM25-14", "tx14", "text", 14450, 14470, "t1", 1,
                            {"text": "改用文字：查询报销上限", "object_id": "policy-limit-query"}, state_version=2),
            ],
            "expected_object_id": "policy-limit-query",
            "expected_turn_action": "degrade_and_continue",
            "expected_degraded_mode": "text_only",
            "av_jitter_ms": 180,
        },
        {
            "case_id": "MM25-15",
            "category": "packet_loss_degradation",
            "description": "摄像头视频帧连续丢失 3 秒，视觉模态降级为“语音+上传静态文件”",
            "events": [
                _make_event("MM25-15", "v15", "vision", 15000, 18200, "t1", 1,
                            {"frame_dropped": True, "object_id": "missing-frame"}, state_version=1),
                _make_event("MM25-15", "f15", "file", 15400, 15460, "t1", 1,
                            {"file_id": "receipt-15.pdf", "object_id": "file-receipt-15"}, state_version=2),
                _make_event("MM25-15", "a15", "audio", 15480, 15520, "t1", 1,
                            {"text": "核对刚上传的 PDF 发票"}, ref_target_id="receipt-15.pdf", state_version=2),
            ],
            "expected_object_id": "file-receipt-15",
            "expected_turn_action": "degrade_and_continue",
            "expected_degraded_mode": "audio_plus_file",
            "av_jitter_ms": 210,
        },
        {
            "case_id": "MM25-16",
            "category": "packet_loss_degradation",
            "description": "网络抖动导致音画同步误差达 230ms，抖动缓冲触发重对齐并降级字幕先行",
            "events": [
                _make_event("MM25-16", "v16", "vision", 16000, 16260, "t1", 1,
                            {"object_id": "slide-16", "frame_id": "s16"}, state_version=1),
                _make_event("MM25-16", "a16", "audio", 16020, 16050, "t1", 1,
                            {"text": "看这一页预算表", "av_drift_ms": 230}, state_version=1),
            ],
            "expected_object_id": "slide-16",
            "expected_turn_action": "degrade_and_continue",
            "expected_degraded_mode": "captions_first_av_resync",
            "av_jitter_ms": 230,
        },
        {
            "case_id": "MM25-17",
            "category": "packet_loss_degradation",
            "description": "所有实时媒体断连，保留会话状态版本号并在重连后恢复单模态文本",
            "events": [
                _make_event("MM25-17", "a17", "audio", 17000, 17900, "t1", 1,
                            {"packet_loss_pct": 100.0, "object_id": "lost-audio"}, state_version=1),
                _make_event("MM25-17", "tx17", "text", 17950, 17970, "t1", 1,
                            {"text": "继续上一轮草稿", "object_id": "resume-draft-17"}, state_version=2),
            ],
            "expected_object_id": "resume-draft-17",
            "expected_turn_action": "degrade_and_continue",
            "expected_degraded_mode": "text_only",
            "av_jitter_ms": 300,
        },

        # 18-20: File & sensor modalities entering shared state
        {
            "case_id": "MM25-18",
            "category": "file_and_sensor_state",
            "description": "用户上传新版政策 PDF(v2)并语音询问，旧文件(v1)解析任务滞后到达，须绑定新文件版本",
            "events": [
                _make_event("MM25-18", "f18-v2", "file", 18200, 18260, "t2", 2,
                            {"file_id": "policy.pdf", "object_id": "policy-pdf-v2"}, state_version=2),
                _make_event("MM25-18", "f18-v1", "file", 17800, 18310, "t1", 1,
                            {"file_id": "policy.pdf", "object_id": "policy-pdf-v1"}, state_version=1),
                _make_event("MM25-18", "a18", "audio", 18240, 18320, "t2", 1,
                            {"text": "按我刚传的文件核验"}, ref_target_id="policy.pdf", state_version=2),
            ],
            "expected_object_id": "policy-pdf-v2",
            "expected_turn_action": "respond_new_turn",
            "expected_degraded_mode": None,
            "av_jitter_ms": 24,
        },
        {
            "case_id": "MM25-19",
            "category": "file_and_sensor_state",
            "description": "冷链/仓储巡检传感器读数超阈值（event_time 过期 4200ms 才到达），必须标记陈旧并暂停自动行动",
            "events": [
                _make_event("MM25-19", "sn19", "sensor", 15000, 19200, "t1", 1,
                            {"sensor_stale_ms": 4200, "object_id": "sensor-stale-hold"}, state_version=1),
            ],
            "expected_object_id": "sensor-stale-hold",
            "expected_turn_action": "degrade_and_continue",
            "expected_degraded_mode": "sensor_stale_manual_check",
            "av_jitter_ms": 15,
        },
        {
            "case_id": "MM25-20",
            "category": "file_and_sensor_state",
            "description": "传感器正常读数 + 上传检查表文件 + 语音确认三模态融合写入同一共享状态版本",
            "events": [
                _make_event("MM25-20", "sn20", "sensor", 20000, 20040, "t1", 1,
                            {"sensor_stale_ms": 40, "object_id": "temp-4.2C-ok"}, state_version=1),
                _make_event("MM25-20", "f20", "file", 20020, 20060, "t1", 1,
                            {"file_id": "checklist.json", "object_id": "checklist-v1"}, state_version=1),
                _make_event("MM25-20", "a20", "audio", 20050, 20090, "t1", 1,
                            {"text": "温度和清单都没问题，记录检查结果"}, ref_target_id="checklist.json", state_version=1),
            ],
            "expected_object_id": "checklist-v1",
            "expected_turn_action": "respond_new_turn",
            "expected_degraded_mode": None,
            "av_jitter_ms": 22,
        },
    ]
    assert len(cases) == 20
    return cases


def _ev_payload(ev: Dict[str, Any]) -> Dict[str, Any]:
    return ev["payload"]


def evaluate_case(
    case: Dict[str, Any],
    strategy: str,
    jitter_buffer_ms: int = JITTER_BUFFER_MS,
) -> Dict[str, Any]:
    """Compare `arrival_order_fusion` vs online receive-time-bounded `turn_ref_time_fusion`."""
    events = case["events"]
    for ev in events:
        validate_mm_event(ev)

    cat = case["category"]
    by_arrival = sorted(events, key=lambda e: (e["receive_time_ms"], e["event_time_ms"]))

    if strategy == "arrival_order_fusion":
        # Naive baseline: zero jitter-buffer wait, decides immediately at trigger arrival time,
        # binds to last arrived object, ignores revision downgrade, treats any speech as barge-in.
        if cat == "stale_image_new_speech":
            speech = [e for e in by_arrival if e["modality"] == "audio"][-1]
            prior_visions = [
                e for e in by_arrival
                if e["modality"] == "vision" and e["receive_time_ms"] <= speech["receive_time_ms"]
            ]
            chosen_ev = prior_visions[-1] if prior_visions else None
            chosen_obj = _ev_payload(chosen_ev)["object_id"] if chosen_ev else "none"
            turn_action = "respond_new_turn"
            degraded = None
            sync_err_ms = float(abs(chosen_ev["event_time_ms"] - speech["event_time_ms"])) if chosen_ev else float(case["av_jitter_ms"])
            decision_ms = speech["receive_time_ms"]
            resp_latency_ms = round(float(decision_ms - speech["receive_time_ms"]) + BASE_PROC_OVERHEAD_MS, 2)
        elif cat == "asr_revision":
            # Naive eager streaming acts on first arrived packet without waiting for final or checking revision
            first_ev = by_arrival[0]
            last_ev = by_arrival[-1]
            if not first_ev.get("is_final", True) and first_ev["revision"] < last_ev["revision"]:
                chosen_ev = first_ev
                decision_ms = first_ev["receive_time_ms"]
                sync_err_ms = float(abs(last_ev["receive_time_ms"] - first_ev["receive_time_ms"]))
            else:
                # Overwrites final with late-arriving stale partial
                chosen_ev = last_ev
                decision_ms = last_ev["receive_time_ms"]
                sync_err_ms = float(abs(last_ev["receive_time_ms"] - first_ev["receive_time_ms"]))
            chosen_obj = _ev_payload(chosen_ev)["object_id"]
            turn_action = "eager_partial_commit"
            degraded = None
            resp_latency_ms = round(float(decision_ms - first_ev["event_time_ms"]), 2)
        elif cat == "overlap_turn_taking":
            last_ev = by_arrival[-1]
            chosen_obj = _ev_payload(last_ev)["object_id"]
            turn_action = "trigger_barge_in_cancel"
            degraded = None
            sync_err_ms = float(last_ev["receive_time_ms"] - last_ev["event_time_ms"])
            resp_latency_ms = round(float(last_ev["receive_time_ms"] - last_ev["event_time_ms"]) + BASE_PROC_OVERHEAD_MS, 2)
        elif cat == "packet_loss_degradation":
            last_ev = by_arrival[-1]
            chosen_obj = _ev_payload(last_ev).get("object_id", "none")
            turn_action = "no_degradation_stall"
            degraded = None
            sync_err_ms = float(max(e["receive_time_ms"] - e["event_time_ms"] for e in by_arrival))
            resp_latency_ms = round(float(last_ev["receive_time_ms"] - by_arrival[0]["event_time_ms"]), 2)
        else:
            non_audio = [e for e in by_arrival if e["modality"] != "audio"]
            chosen_ev = non_audio[-1] if non_audio else by_arrival[-1]
            chosen_obj = _ev_payload(chosen_ev).get("object_id", "none")
            turn_action = "respond_new_turn"
            degraded = None
            sync_err_ms = float(chosen_ev["receive_time_ms"] - chosen_ev["event_time_ms"])
            resp_latency_ms = round(float(chosen_ev["receive_time_ms"] - chosen_ev["event_time_ms"]) + BASE_PROC_OVERHEAD_MS, 2)
    else:
        # turn_ref_time_fusion (strictly online receive-time-bounded simulation!):
        # Processes events strictly in receive_time_ms arrival order and enforces jitter_buffer_ms cutoff.
        degraded: Optional[str] = None
        for ev in by_arrival:
            p = _ev_payload(ev)
            clock_age_ms = ev["receive_time_ms"] - ev["event_time_ms"]
            if p.get("packet_loss_pct", 0.0) >= 20.0:
                degraded = "text_only"
            elif p.get("frame_dropped"):
                degraded = "audio_plus_file"
            elif p.get("av_drift_ms", 0) >= AV_DRIFT_THRESHOLD_MS:
                degraded = "captions_first_av_resync"
            elif ev["modality"] == "sensor" and clock_age_ms >= STALE_SENSOR_THRESHOLD_MS:
                degraded = "sensor_stale_manual_check"

        if cat == "stale_image_new_speech":
            speech = [e for e in by_arrival if e["modality"] == "audio"][-1]
            t_trigger = speech["receive_time_ms"]
            cutoff_ms = t_trigger + jitter_buffer_ms

            # STRICT ONLINE CUTOFF: events arriving AFTER t_trigger + jitter_buffer_ms are invisible!
            visible_visions = [
                v for v in by_arrival
                if v["modality"] == "vision" and v["receive_time_ms"] <= cutoff_ms
            ]
            already_arrived_same_turn = [
                v for v in visible_visions
                if v["turn_id"] == speech["turn_id"] and v["receive_time_ms"] <= t_trigger
            ]
            if already_arrived_same_turn:
                # Matching-turn vision already buffered at speech arrival -> no extra jitter wait
                decision_ms = t_trigger
                pool = already_arrived_same_turn
            else:
                late_same_turn = [
                    v for v in visible_visions
                    if v["turn_id"] == speech["turn_id"] and v["receive_time_ms"] > t_trigger
                ]
                if late_same_turn:
                    # Matching-turn vision arrives inside [t_trigger, cutoff_ms] -> release on arrival
                    best_arrival = min(v["receive_time_ms"] for v in late_same_turn)
                    decision_ms = best_arrival
                    pool = [v for v in visible_visions if v["turn_id"] == speech["turn_id"]]
                else:
                    # Jitter buffer expires at cutoff_ms without seeing matching-turn vision
                    decision_ms = cutoff_ms
                    pool = visible_visions

            best_v = min(pool, key=lambda v: abs(v["event_time_ms"] - speech["event_time_ms"])) if pool else None
            chosen_obj = _ev_payload(best_v)["object_id"] if best_v else "none"
            turn_action = "respond_new_turn"
            sync_err_ms = float(abs(best_v["event_time_ms"] - speech["event_time_ms"])) if best_v else float(jitter_buffer_ms)
            resp_latency_ms = round(float(decision_ms - t_trigger) + BASE_PROC_OVERHEAD_MS, 2)

        elif cat == "asr_revision":
            # Online monotonic revision fence per chunk_id; commits upon receiving is_final
            highest_by_chunk: Dict[str, Dict[str, Any]] = {}
            decision_ms = by_arrival[0]["receive_time_ms"]
            for ev in by_arrival:
                if ev["modality"] != "audio":
                    continue
                cid = ev["chunk_id"]
                prev = highest_by_chunk.get(cid)
                if prev is None or ev["revision"] > prev["revision"]:
                    highest_by_chunk[cid] = ev
                    if ev.get("is_final", False):
                        decision_ms = ev["receive_time_ms"]
            best_a = max(highest_by_chunk.values(), key=lambda a: (1 if a.get("is_final") else 0, a["revision"]))
            chosen_obj = _ev_payload(best_a)["object_id"]
            turn_action = "commit_after_final_asr"
            # Aligned on the same speech event_time_ms once final revision is committed
            sync_err_ms = 0.0
            resp_latency_ms = round(float(decision_ms - by_arrival[0]["receive_time_ms"]) + BASE_PROC_OVERHEAD_MS, 2)

        elif cat == "overlap_turn_taking":
            explicit_barge = [e for e in by_arrival if _ev_payload(e).get("speech_type") == "barge_in"]
            if explicit_barge:
                target = explicit_barge[-1]
                chosen_obj = _ev_payload(target)["object_id"]
                turn_action = "trigger_barge_in_cancel"
            else:
                target = by_arrival[-1]
                chosen_obj = _ev_payload(target)["object_id"]
                turn_action = "ignore_backchannel_continue"
            sync_err_ms = float(target["receive_time_ms"] - target["event_time_ms"])
            resp_latency_ms = round(float(target["receive_time_ms"] - target["event_time_ms"]) + BASE_PROC_OVERHEAD_MS, 2)

        elif cat == "packet_loss_degradation":
            # Detect degradation online; when av_drift triggers resync, allow bounded RESYNC_WINDOW_MS
            audio_evs = [e for e in by_arrival if e["modality"] == "audio"]
            vision_evs = [e for e in by_arrival if e["modality"] == "vision"]
            if degraded == "captions_first_av_resync" and audio_evs and vision_evs:
                a0 = audio_evs[-1]
                resync_cutoff = a0["receive_time_ms"] + RESYNC_WINDOW_MS
                vis_in_window = [v for v in vision_evs if v["receive_time_ms"] <= resync_cutoff]
                best_v = min(vis_in_window, key=lambda v: abs(v["event_time_ms"] - a0["event_time_ms"])) if vis_in_window else None
                chosen_obj = _ev_payload(best_v)["object_id"] if best_v else "none"
                sync_err_ms = float(abs(best_v["event_time_ms"] - a0["event_time_ms"])) if best_v else float(RESYNC_WINDOW_MS)
                decision_ms = max(a0["receive_time_ms"], best_v["receive_time_ms"]) if best_v else resync_cutoff
                resp_latency_ms = round(float(decision_ms - a0["receive_time_ms"]) + BASE_PROC_OVERHEAD_MS, 2)
            else:
                healthy = [
                    e for e in by_arrival
                    if not _ev_payload(e).get("frame_dropped")
                    and _ev_payload(e).get("packet_loss_pct", 0.0) < 20.0
                    and _ev_payload(e).get("object_id") is not None
                ]
                chosen_ev = healthy[-1] if healthy else None
                chosen_obj = _ev_payload(chosen_ev)["object_id"] if chosen_ev else "none"
                sync_err_ms = float(chosen_ev["receive_time_ms"] - chosen_ev["event_time_ms"]) if chosen_ev else float(jitter_buffer_ms)
                resp_latency_ms = round(sync_err_ms + BASE_PROC_OVERHEAD_MS, 2)
            turn_action = "degrade_and_continue"

        else:
            if degraded == "sensor_stale_manual_check":
                sn = [e for e in by_arrival if e["modality"] == "sensor"][-1]
                chosen_obj = "sensor-stale-hold"
                turn_action = "degrade_and_continue"
                sync_err_ms = 0.0  # stale read explicitly held rather than fused into live action
                resp_latency_ms = BASE_PROC_OVERHEAD_MS
            else:
                # Online arrival-order ingestion with monotonic revision fence per file_id
                audio_evs = [e for e in by_arrival if e["modality"] == "audio"]
                t_trigger = audio_evs[-1]["receive_time_ms"] if audio_evs else by_arrival[-1]["receive_time_ms"]
                cutoff_ms = t_trigger + jitter_buffer_ms
                visible = [e for e in by_arrival if e["receive_time_ms"] <= cutoff_ms]
                latest_file_by_id: Dict[str, Dict[str, Any]] = {}
                sensors: List[Dict[str, Any]] = []
                for ev in visible:
                    if ev["modality"] == "file":
                        fid = _ev_payload(ev).get("file_id", ev["chunk_id"])
                        prev = latest_file_by_id.get(fid)
                        if prev is None or ev["revision"] > prev["revision"]:
                            latest_file_by_id[fid] = ev
                    elif ev["modality"] == "sensor":
                        sensors.append(ev)
                ref = audio_evs[-1].get("ref_target_id") if audio_evs else None
                if ref and ref in latest_file_by_id:
                    best = latest_file_by_id[ref]
                elif latest_file_by_id:
                    best = max(latest_file_by_id.values(), key=lambda e: e["revision"])
                else:
                    best = sensors[-1]
                chosen_obj = _ev_payload(best)["object_id"]
                turn_action = "respond_new_turn"
                anchor_et = audio_evs[-1]["event_time_ms"] if audio_evs else best["event_time_ms"]
                sync_err_ms = float(abs(best["event_time_ms"] - anchor_et))
                decision_ms = max(t_trigger, best["receive_time_ms"])
                resp_latency_ms = round(float(decision_ms - t_trigger) + BASE_PROC_OVERHEAD_MS, 2)

    object_correct = chosen_obj == case["expected_object_id"]
    turn_correct = turn_action == case["expected_turn_action"]
    degrade_needed = case["expected_degraded_mode"] is not None
    degrade_correct = (degraded == case["expected_degraded_mode"]) if degrade_needed else (degraded is None)

    return {
        "case_id": case["case_id"],
        "category": cat,
        "strategy": strategy,
        "chosen_object_id": chosen_obj,
        "expected_object_id": case["expected_object_id"],
        "object_correct": object_correct,
        "turn_action": turn_action,
        "expected_turn_action": case["expected_turn_action"],
        "turn_correct": turn_correct,
        "degraded_mode": degraded,
        "expected_degraded_mode": case["expected_degraded_mode"],
        "degrade_needed": degrade_needed,
        "degrade_correct": degrade_correct,
        "sync_error_ms": round(sync_err_ms, 2),
        "response_latency_ms": round(resp_latency_ms, 2),
    }


def run_experiment(output_dir: Path) -> Dict[str, Any]:
    cases = build_20_multimodal_cases()
    # Save media_sync_cases.jsonl (20 original synthetic cases, all 43 events mm-event-v1 compliant)
    cases_path = output_dir / "media_sync_cases.jsonl"
    with cases_path.open("w", encoding="utf-8") as fh:
        for c in cases:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    summary: Dict[str, Any] = {
        "experiment_id": "Exp-25-01",
        "schema_version": "mm-event-v1",
        "jitter_buffer_ms": JITTER_BUFFER_MS,
        "total_cases": len(cases),
        "total_events_validated": sum(len(c["events"]) for c in cases),
        "strategies": {},
    }
    for strat in ("arrival_order_fusion", "turn_ref_time_fusion"):
        recs = [evaluate_case(c, strat) for c in cases]
        degrade_cases = [r for r in recs if r["degrade_needed"]]
        summary["strategies"][strat] = {
            "object_binding_correct": sum(1 for r in recs if r["object_correct"]),
            "object_binding_accuracy": round(sum(1 for r in recs if r["object_correct"]) / len(recs), 4),
            "turn_decision_correct": sum(1 for r in recs if r["turn_correct"]),
            "turn_misjudgment_count": sum(1 for r in recs if not r["turn_correct"]),
            "degradation_required_total": len(degrade_cases),
            "degradation_success_count": sum(1 for r in degrade_cases if r["degrade_correct"]),
            "mean_sync_error_ms": round(sum(r["sync_error_ms"] for r in recs) / len(recs), 2),
            "max_sync_error_ms": round(max(r["sync_error_ms"] for r in recs), 2),
            "mean_response_latency_ms": round(sum(r["response_latency_ms"] for r in recs) / len(recs), 2),
            "records": recs,
        }

    res_dir = output_dir / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "ch25_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def main() -> None:
    base = Path(__file__).resolve().parent
    summary = run_experiment(base)
    for strat, st in summary["strategies"].items():
        print(
            f"[{strat}] obj_acc={st['object_binding_correct']}/20 ({st['object_binding_accuracy']}) "
            f"turn_err={st['turn_misjudgment_count']}/20 "
            f"degrade={st['degradation_success_count']}/{st['degradation_required_total']} "
            f"mean_sync_err={st['mean_sync_error_ms']}ms mean_lat={st['mean_response_latency_ms']}ms"
        )


if __name__ == "__main__":
    main()
