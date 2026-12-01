# Ch11：工具发现与调用入口（proposal）

这是隔离教学实现，不是全书已冻结接口。无模型、网络、凭证或真实业务副作用。输入为原创12工具和27条任务；含恶意描述、同名工具及停用工具，仅用于故障验证。

从仓库根目录执行：

```powershell
uv run --extra test python examples/ch11/run_eval.py
uv run --extra test python examples/ch11/run_walkthrough.py
uv run pytest tests/ch11 -o cache_dir=examples/ch11/.pytest_cache
```

`build_fixtures.py` 可重新生成原创输入，评估不会改写输入。`tool_registry.yaml` 是12张完整卡，`tool_selection_eval.jsonl` 为12路由+15故障。`gateway.py` 实现本地注册、唯一解析、目录/工具版本、受限schema、可信Context授权、显式处理器与输出校验。`mcp_adapter.py` 是固定2025-06-18内存JSON-RPC形状适配，无传输/OAuth/SDK合规声明。

实际运行结果写入 `results/`：72行路由记录、15行故障、汇总、环境/hash、MCP消息。耗时会随每次运行变化；分子分母可重新计算。两组都经过同一授权门：simple是词重叠首名；contract在相同分数前过滤可信模式/scope/active，并平分拒选。这不是语义检索实验，也不是LLM能力测量。

`run_walkthrough.py` 实际执行8条逐关调用与字段迁移，生成 `walkthrough.json`；另从当前路由日志生成 `diagnostics.json`，并列每组网关结果与选择失败。当前本章35项测试；MCP只声明已实现的tools能力，不声明列表变化通知，成功结果的JSON文本与structuredContent等价。

解释限制：目标恒在候选池；参数由夹具给定；停用目标仍计入选择准确率。12候选时两组都为11/12，contract修正报价误选但错误替换legacy工具；不得把该结果宣传为总体性能提升。当前设计故意保留此失败供课堂讨论。

Gateway是固定单进程快照，新版本使用新Gateway。没有原子热更/撤权/资源ACL/真实身份验证/远程超时实现；timeout和cost只是卡片声明。支持的schema子集见代码，未知关键字拒注册。结果仅为mock_ok，不能作为业务验收或exactly-once证据。


本章代码、合成工具卡及任务为原创贡献，沿用仓库根目录 MIT LICENSE；第三方依赖为仓库固定的 PyYAML 6.0.2、pytest 8.3.5，文档构建使用仓库现有 MkDocs 依赖；实际解析版本与锁文件摘要见 environment.json。外部论文/规范不因引用而转为仓库MIT授权。未新增依赖或修改锁文件。

正文配图采用 SVG，位于 docs/images/ch11/illustrator_20261116/。
