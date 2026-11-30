# 状态、记忆、知识与项目接口

| 接口及版本 | 定义文件 | 生产方与使用方 | 兼容边界与检查 |
| --- | --- | --- | --- |
| `agent-state-draft-0.1` | `examples/ch14/agent_state_schema.json` | Ch14 状态服务，Ch15/17/34 使用状态与依据语义 | 当前事实与派生摘要分开。审批限制和条件写入见 `tests/test_ch14_state.py`。 |
| `memory-record-1.0` | `examples/ch15/memory_record_schema.json` | Ch15 存储，Ch17 经验、Ch34 个性化扩展 | 会话记忆须带会话标识。验证当前版本、撤销与恢复见 `test_d_remaining.py` 的记忆测试。 |
| `original-policies-0.1` 文档卡 | `examples/ch16/document_card.json` | Ch16 接入，Ch34 检索，附录 E 可登记来源版本 | 文档标识、修订、片段、数据域和有效区间共同确定适用性。运行 `audit_evidence.py` 核对输出与原文。 |
| `1.0` 证据卡 | `examples/ch16/evidence_card.json` | Ch16 证据打包，Ch17/20/31/34 引用或验收 | 证据必须在当时主体可访问的有效版本中。Ch34 当前共享内核以紧凑字典传递片段和原文，核验服务重读主体与时间。 |
| `project-handoff-1.0` | `examples/d_shared/message_schema.json` | Ch34 研究角色，核验、执行与平台消费 | 任务、世代、接收者、预算、发布版需同时满足。运行 `tests/test_d_remaining.py` 的角色交接及取消测试。 |

D 维护上述教材接口。变更前记录受影响的生产方、消费方、迁移方式及验证结果。跨篇采用由对应维护人复核。
