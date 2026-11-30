# Ch17 反思与候选接受

`uv run --frozen python examples/ch17/run_adaptation.py`。
30个合成失败，三类，最多两个脚本候选；同候选比较不更新、自评、独立验证。
`decide()` 实际执行不同规则，`validate()` 对输入输出测试，未使用模型。
报告区分修复、保留集总错误和新增错误。新增错误的分母是原规则判对的 50 个保留输入。

五个第一候选只拟合暴露输入，外部保留集将其拒绝。第二候选按设计有效，故30/30不代表现实模型修复率。
自评分固定通过，用于观察错误裁判如何影响更新。

## Exp-17-02 模型反思对照

准备 30 个规则修复任务及协议，无需端点。

```bash
uv run --frozen python examples/ch17/model_reflection.py
```

实际实验使用支持 Chat Completions 接口的端点。将包含版本的模型名和服务地址分别设为 `BOOK_LLM_MODEL` 与 `BOOK_LLM_BASE_URL`。端点如需认证，在本地设置 `BOOK_LLM_API_KEY`。从仓库根目录执行：

```bash
uv run --frozen python examples/ch17/model_reflection.py --run --output-dir output/ch17/reflection-run-01
```

保留原始规则的组消耗 0 次调用。两种修订策略各有 2 轮上限，每轮最多 2 次调用，总计最多 240 次。默认单次输出上限 512 token，输出总上限 122,880 token。输入用量随模型分词与反馈长度变化，实际用量以端点报告为准。

逐条日志保存提示、响应、规则、停止原因与最终保留集判定。测试反馈组只读修复集与验证集，保留集用于选定之后的评分。服务错误单列，出现服务错误的运行应保留日志并另选目录重跑。协议准备状态见 `model_protocol.json`。
