# Ch12 本地行动与副作用实验

原创教学代码/数据，随仓库 MIT 许可。Python >=3.11，运行仅需标准库；测试使用仓库 pytest。所有Action/状态均为ch12-proposal-v0.2私有提案，不导出公共schema。

从仓库根目录运行：

```powershell
uv run --no-sync python examples/ch12/run_experiment.py --output editorial/author-c/Ch12/runs/revision02
uv run --no-sync python examples/ch12/boundary_cases.py --output editorial/author-c/Ch12/runs/revision02
uv run --no-sync python examples/ch12/verify_evidence.py --report editorial/author-c/Ch12/runs/revision02/results.json
uv run --no-sync pytest tests/ch12 -q -o cache_dir=editorial/author-c/Ch12/pytest-cache
```

`--no-sync`使用已经准备好的仓库环境，避免多章并行改写共享虚拟环境；若尚未安装依赖，应先按仓库README配置。不要用全局clean删除输出。每次实验在输出目录创建新的run-*数据库目录，results.json指向最近一次运行；重复执行不会清空已有数据库。完整数据库和原始stdout留在本章editorial，不上传第三方全文。

输入：idempotency_cases.jsonl，5个原创本地任务，每组7次投递。与共享60任务集无关，不冒充D/A冻结的数据。blind组故意不携带键和不查询；idempotent_query组同键重投递，超时先查询。故障包括提交后响应丢失、重复投递、提交前未发送与查询不可用。Exp-12-02另运行两条模拟额度流程（补偿成功/失效）。独立业务SQL读回计数，非仅执行器自报成功。

预期检查：blind组会多建工单；控制组每意图1张，但查询不可用样本保留unknown；C1失效保留10单位和manual_review。精确结果、版本、命令、分母见本章experiment_card.md和results.json，不把它解释为模型成功率。

Exp-12-03另有6条边界输入，输出boundary_results.json：查询恢复、同参不同意图、陈旧读误分类、键记录丢失、配对备份/失配备份、跨投递预算重置。记录丢失只注入新实验库，不提供生产清理功能。verify_evidence.py以只读SQL核对10个原始组别样本和2条Saga分支；篡改报告预期拒绝。本文来源为本地参考证据，非D独立复现。

边界：LocalTicketAPI是本地方法API，故障由脚本异常模拟，不是真实网络；SQLite/文件/固定子进程是真实本地适配器。固定程序不接受用户代码，cwd不提供OS级沙箱。数据库事务不覆盖文件或远程服务。未测试断电、跨进程协调、TTL、多区域或真实HTTP。Saga只演示已知T2拒绝后的C1分支，不是完整生产协调器。
