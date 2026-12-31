# Ch02 三路对照的合成输入与本地回放

`fixtures.jsonl` 给出 20 项原始教学输入，按[表 2.11](../../docs/zh/part1/ch02_from_llms_to_agents.md#tab-2-11) 分为 4、5、4、3、2、2 项。每项带三路预写候选及结果信号。脚本只在本地推进事件、记录无效请求、应用调用上限及结果未知规则。

```sh
uv run --python 3.12 --frozen python examples/ch02/replay.py --output output/ch02/llm_loop_comparison.jsonl
```

每项任务输出单轮、固定流程、有界反馈三条记录，共 60 条。若固定路径在失效接口时结束，轨迹保留原始失败。结果未知时只记录只读查证和停止，脚本无传输层和外部写入。完整学习目标还需要真实模型和独立环境判定器，当前回放统计量只描述预写候选和本地控制过程。

- [失效目录](model_failure_catalog.md)给出反例、定位与验收。
- [回放记录](llm_loop_comparison.jsonl)对应本目录夹具和脚本，未填入凭据、运行时钟、费用或模型评分。
