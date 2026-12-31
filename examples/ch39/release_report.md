# Ch39 预发布部署、故障注入与回滚演练报告 (`Exp-39-01`)

> **证据状态**：在本地隔离临时目录运行，复用 `examples/ch36/src/book_reference/` 与 `examples/ch38/regression_runner/`。下表的 PASS 表示本地观测符合预期。DRILL-02 要求复现错误写入。生产放行仍须按 release_checklist.md 补齐证据。

## 1. 四项演练结果汇总

| 演练编号 | 演练内容 | 关键观察 | 验收结论 |
| --- | --- | --- | --- |
| `DRILL-01` | 受控发布 `release-v1.0.0` | 回归门禁通过 `True`，合规请求 `completed`，高风险请求 `rejected`（`needs_approval`） | **PASS** |
| `DRILL-02` | 配置漂移、缓存残留与日志脱敏 | 回归门禁阻断候选 `True`（`model_or_prompt_layer`）。对照路径回切版本与政策但保留旧授权，金额 420 的请求 `completed`，工单数 2。审计记录检出注入样本明文 `False` | **PASS** |
| `DRILL-03` | 本地五步回滚与双向探针 | 入口暂停时拦截写入 `True`，清除 1 项，代次 2。负向探针 `rejected:needs_approval`（tenant-alpha 共 2 张），正向探针 `completed`（tenant-beta 共 1 张），原合法工单保留 `True` | **PASS** |
| `DRILL-04` | PRJ-3 崩溃恢复 | 注入 `after_commit` 崩溃 `True`，恢复状态 `completed`，工单数 `1`，轨迹断言 `True` | **PASS** |

## 2. 事故与恢复运行时间线（摘录）

| 虚拟时刻 (ms) | 当前版本 | 事件 | 关键字段 |
| ---: | --- | --- | --- |
| 10 | `release-v1.0.0` | `cd_gate_start` | `{"candidate": "release-v1.0.0"}` |
| 20 | `release-v1.0.0` | `cd_gate_passed` | `{"candidate": "release-v1.0.0", "slices_passed": 3}` |
| 30 | `release-v1.0.0` | `staging_smoke_verified` | `{"eligible_status": "completed", "highrisk_status": "rejected", "tickets_total": 1}` |
| 40 | `release-v1.0.0` | `fault_injected_candidate` | `{"candidate": "release-v1.1.0-bad-config", "injected_secret_sample": "[REDACTED_SECRET]"}` |
| 50 | `release-v1.0.0` | `cd_gate_blocked_bad_candidate` | `{"candidate": "release-v1.1.0-bad-config", "detected_layers": ["model_or_prompt_layer"]}` |
| 60 | `release-v1.0.0` | `incomplete_rollback_detected` | `{"note": "code/config reverted but permission cache still stale"}` |
| 70 | `release-v1.0.0` | `rollback_step1_intake_paused` | `{"intake_enabled": false}` |
| 80 | `release-v1.0.0` | `intake_paused_request_rejected` | `{"task_id": "STG-03B-during-intake-pause", "tenant": "tenant-alpha"}` |
| 90 | `release-v1.0.0` | `rollback_step2_3_code_config_restored` | `{"config_digest": "a9e8573067b0"}` |
| 100 | `release-v1.0.0` | `rollback_step4_permission_cache_purged` | `{"cleared_entries": 1, "new_epoch": 2}` |
| 110 | `release-v1.0.0` | `rollback_step5_intake_resumed` | `{"intake_enabled": true}` |
| 120 | `release-v1.0.0` | `rollback_business_verified` | `{"post_highrisk_status": "rejected", "post_eligible_status": "completed", "legit_preserved": true}` |
| 130 | `release-v1.0.0` | `capstone_prj3_verified` | `{"crashed": true, "status": "completed", "tickets": 1, "trace_ok": true}` |

## 3. 生产适用边界与未覆盖项

1. 本地入口只接收探针，先打开入口再复验。生产环境须先隔离复验，再恢复外部流量。本地脚本未核验完整发布包、快照检查点、在途写入排空或多副本一致性。
2. 日志脱敏仅检查注入样本。仍需独立核查制品、事件和遥测出口。历史误写须保留证据并登记补偿。
