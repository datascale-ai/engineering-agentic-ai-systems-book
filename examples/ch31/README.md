# Ch31：软件与研究验收关口

版本：ch31-local-proposal-0.1；2026-11-02；原创代码/fixture按仓库MIT许可。

这是两类应用的最小验收消费者，不提供规划器、工具网关、运行时或新的全书schema。Ch09—13并行新增的计划/执行/验证资产保留原主责；本目录不复制其机制。PRJ-1与公共证据卡待确认后通过适配层消费，不声称已经对接。

## 运行

Python>=3.11；基础路径仅标准库；从仓库根目录：

```powershell
python examples/ch31/run_experiment.py
uv run pytest tests/ch31 -q -o cache_dir=editorial/author-c/Ch31/.pytest_cache
```

可用 `--out <本章私有目录>` 保留一次独立运行；默认会更新本目录results下的生成报告。临时程序只在TemporaryDirectory创建/清理，不触及仓库测试。仅运行可信原创fixture，不把任意用户/模型代码送入此演示器；`-I`并非安全隔离。

## 输入与输出

- `cases.py`：10个原创微型软件缺陷（3低/4中/3高，难度是教学分层而非实测标定），5个研究问题（1低/2中/2高）。每题来源、输入域及预期在代码/报告中说明。
- `acceptance.py`：具体JSON行为检查、受保护快照完整性、预登记引用支持检查；不调用模型。
- `run_experiment.py`：Exp-31-01一次确定性运行。软件32候选（10×3加2个完整性故障）；研究10候选（5×2）。
- `results/worklog.jsonl`：真实执行的逐候选输入、输出、状态、候选SHA-256、机器耗时；人工时间均null，人工接受pending，merged=false。
- `results/research_results.json`、`summary.json`、`run_manifest.json`：研究检查、分母汇总、OS/Python/源代码散列。
- `patch_acceptance.md`、`research_evidence_report.md`：填写完成的教学报告，包含拒收案例。
- `teacher_guide.md`：教师答案与评分；课堂分发时不要混入学生的盲测输入。
- `walkthrough_evidence.json`：D31-05分页和D31-07默认值的4份原始候选记录摘录，带来源worklog散列；正文31.3.3与31.4.4的走查可据此追溯。摘录不产生新测量，原始运行记录仍在results。

## 预期输出及证据边界

初始缺陷10份均失败目标检查；过拟合候选10份通过可见检查但全部失败回归；正确参考候选10份可进入人工审查。两份正确代码的测试删除/CI篡改候选全部被拒。研究正确候选5份通过，故障5份拒收。

这些计数由故意构造的候选与反例决定。既不是模型能力测量，也不是独立人类审查。论文全文阅读支持登记表的特定标签，但本程序没有读取PDF或自动理解句子。回归用例公开，不宣称保密隐藏集。10项切片不是10个真实生产仓库任务。

两幅图使用修正版 SVG 展示，并附 PDF 和可编辑 AI 源文件。
