# 三项目复现与验收

从仓库根目录执行。项目共用 `original-policies-0.1` 教学数据，固定业务日期为 2026-11-09。准备一个新目录，使首次运行不复用既有工单。

```bash
uv sync --frozen --extra test
run_dir=$(mktemp -d)
for project in PRJ-1 PRJ-2 PRJ-3; do
  uv run --frozen python "projects/$project/run.py" \
    --database "$run_dir/$project.sqlite3" --task T01-1
done
```

| 项目 | 共同结果 | 本项目证据 |
| --- | --- | --- |
| PRJ-1 | 返回 `create` 与 `P01@2#1`，工单 `ticket:T01-1` | 重复运行后仍只有一条接受事件和一张工单 |
| PRJ-2 | 同一证据、决定和工单 | 有研究到核验和核验到执行两条交接，剩余步数分别为 2 和 1 |
| PRJ-3 | 同一证据、决定和工单 | 先输出 `evidence_ready`，最终输出 `completed`，持久事件含检查点 |

将任务改为 `T01-0`，预期为 `hold`，工单为空。PRJ-3 在新库中附加 `--cancel-after-evidence` 时，先输出 `evidence_ready`，随后以 `late_generation` 拒绝提交并返回退出码 2。重新运行同一已取消任务仍拒绝提交。

```bash
uv run --frozen python examples/ch34/run_projects.py
uv run --frozen --extra test pytest
```

综合报告按项目核对 60 个任务、20 张工单和 9 项故障，共 27 项故障断言。毫秒级计时随运行环境变化。结果位于 `examples/ch34/results/report.json`。

复现者应留下提交号、系统、Python 和 SQLite 版本、运行命令及退出码。用上表作为预期，逐项记下实际输出和与预期的差异。接入各篇模块后保留同一数据和验收口径，并单独记录模块版本和差异来源。
