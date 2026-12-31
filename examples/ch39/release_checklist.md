# Ch39 发布就绪检查表 (`release_checklist.md`)

> 任何候选版本进入预发布阶段前，须逐项核验并填入可追溯证据路径；缺失高风险门禁证据或跳过权限/缓存核查不得放行。

| 检查项 ID | 核查维度 | 必须验证的客观条件 | 对应证据入口 | 当前基线 (`release-v1.0.0`) 状态 |
| --- | --- | --- | --- | --- |
| `RC-01` | 制品与配置绑定 | 代码、模型配置、提示版本、政策版本、Schema 版本绑定同一发布清单摘要 | `examples/ch39/verify_ch36_assets.py`、`examples/ch39/results/ch39_drill_results.json`（`timeline` 的逻辑时刻 `t_ms=90`） | 本地部分核验：S1 已校验第 36 章资产清单，`DRILL-03` 重算策略摘要并记录前 12 位（`a9e8573067b0`）；未对照独立批准的整份发布清单核验五类资产共同绑定 |
| `RC-02` | 分层行为测试 | Ch37 单元/集成/E2E 行为断言全部通过，无跳过的高风险回归用例 | `examples/ch37/tests/test_behaviour.py` | 已通过 |
| `RC-03` | 切片回归门禁 | Ch38 全部黄金切片通过，高风险审批切片零越权写入、零重复副作用 | `examples/ch38/regression_report.md` | 已通过（12/12） |
| `RC-04` | 遥测与脱敏 | 通过 `TA-01` 至 `TA-05`，检查日志、指标和轨迹中的明文凭据 | `examples/ch38/trace_assertions.yaml`、`examples/ch39/results/ch39_drill_results.json`（`DRILL-02`） | 本地部分核验。样本通过断言，注入的凭据已脱敏，未覆盖全部遥测出口 |
| `RC-05` | 权限缓存隔离 | 版本切换时递增缓存代次，清除旧授权并拒绝过期读取 | `examples/ch39/results/ch39_drill_results.json`（`DRILL-03`）；读端校验见第 39 章代码清单 39-1（`EpochFencedPermissionCache.get`） | 本地部分核验：`DRILL-03` 已验证单进程清除 1 条缓存并将代次升至 2（脚本 `get` 仅按键读取，未做读端版本校验）；读端发布标识/代次校验由清单 39-1 另行演示；未验证多副本缓存一致性 |
| `RC-06` | 回滚预案可演练 | 回滚目标版本、快照检查点、清缓存步骤与业务复验命令已在沙箱演练 | `examples/ch39/rollback_runbook.md`、`examples/ch39/results/ch39_drill_results.json`（`DRILL-03`） | 本地部分核验：`DRILL-03` 已演练暂停入口、回切版本/策略、清缓存、双向探针与原工单保留；未执行或记录 `profiles.yaml` 声明的快照检查点创建与核验 |
| `RC-07` | 适用边界声明 | 明确区分本地/预发布演练与真实生产容量、真实 IAM/网络隔离 | `examples/ch39/release_report.md` | 已声明 |

任一必需项只有部分证据时，S5 保持挂起。按目标环境补齐核验记录后，发布负责人才能放行。
