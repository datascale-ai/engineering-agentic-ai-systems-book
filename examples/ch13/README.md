# Ch13 确定性教学实验

从仓库根目录运行：

```powershell
uv run python examples/ch13/run_experiment.py
uv run pytest tests/ch13
```

默认输出 acceptance_report.json；另存报告可用 `--output editorial/author-c/Ch13/logs/reproduce.json`。无模型、无外部请求、无真实写入。输入是原创20条固定轨迹，oracle单独保存；mock reader与验证器分离，但数据与标签由同作者编制，不是独立验收。

文件：trajectory_examples.jsonl目标/行动/事件投影；mock_snapshots.json只读业务快照；oracle.jsonl预设标签；verify.py三值验证与恢复建议；run_experiment.py驱动/指标/哈希；recovery_decision_tree.md恢复路径。本章全部接口为teaching proposal，等待F/A公共定义，不能用作全书schema。

已运行结果、环境、SHA-256、逐条证据与查询数见acceptance_report.json；写入恢复未执行。输入原创，随仓库MIT；引用全文不在本目录，不公开上传。

正文配图采用 SVG，位于 docs/images/ch13/illustrator_20261116/。
