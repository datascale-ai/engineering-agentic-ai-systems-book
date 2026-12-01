# 附录 G 最小教学复现

版本 appendix-g-proposal-0.1，原创夹具/代码沿用仓库 MIT。分类待 A 核对；本项不是公共 schema，不是 F 的运行时。所有输入合成，模型调用/外部服务/API支出为0。

在仓库根目录、已有依赖环境中运行：

```powershell
uv run --no-sync python -B examples/appendix_g/reproduce.py --output editorial/author-c/Appendix-G/run_20261116/manual-run
uv run --no-sync pytest tests/appendix_g -o cache_dir=editorial/author-c/Appendix-G/run_20261116/manual-cache --basetemp=editorial/author-c/Appendix-G/run_20261116/manual-test-temp
```

驱动器对每条输出 before/after、checks、business_outcome。`24/24` 只指本组确定性断言，不是任务恢复率、模型能力或生产可靠性。原始 `inputs.json`、`cases.jsonl`、`fault_register.jsonl`、`summary.json`、`upstream_readonly_check.json` 在指定输出目录；所有数据库与本地检查点在其独立 run-* 子目录。每次创建新 run-*，不会重用之前实验库；固定 JSON 是该目录最近一次运行入口，请对需要保存的轮次使用不同 --output。

引用七章现有 proposal 模块，使用唯一模块名和临时别名隔离旧导入，不复制公共模式。不写七章目录、公共配置/锁文件。Ch12 边界驱动在独立子进程输出本项目录。模型输出使用预编写数据；取消/代际、快照哈希、日志白名单为本附录新增最小函数。引用资料只读复用本地合法全文，没有新下载。

故障分类源在 `catalog.py`。`AG-M01—04` 模型输出、`AG-P01—07` 计划工具、`AG-S01—04` 状态知识、`AG-R01—05` 运行时交互、`AG-G01—04` 安全治理；标题/症状/证据/诊断/修复/验收/自动恢复/人工升级/局限完整登记。`fault_register.jsonl` 给对应上游文件、case ID、源码/输入/日志 SHA-256、版本与许可。

## 源码包复现与可选溯源（2026-11-16修复）

运行器版本为 `appendix-g-runtime-0.2-20261116`，故障分类版本继续为 `appendix-g-proposal-0.1`。运行依赖为 Python 3.11+、PyYAML，以及七章公开代码/合成输入；精确的18个必需文件在 `reproduce.py::REQUIRED_INPUTS`，每次运行输出 `required_inputs.json` 记录实际字节SHA。缺少任何必需输入仍会明确失败，24条故障及断言不会被跳过。

`editorial/author-c/ChNN` 下的作者报告、Ch12私有历史结果，以及 `examples` 中以往生成的 results/acceptance_report 都是**可选历史溯源**，不是运行输入。源码包无需上传这些材料。缺失项逐条写入 `optional_provenance.json` 和相应故障的 `evidence_files`，标记 `status=not_packaged`、`required=false`、`sha256=null`、`verification=not_verified`。实际存在的可选材料只标为 `content_hashed` 和 `bytes_only_not_semantic_validation`；算出哈希不代表历史实验已经重新验证或他人已接受。

本轮实际执行的输入、cases、SQL库、检查点及Ch12边界驱动新输出仍为必需证据，哈希失败会报错。`--output` 可以位于源码目录外；例如Linux的pytest临时目录，不要求位于仓库ROOT下。可用已装好依赖的解释器直接运行，无需同步共享虚拟环境：

```text
python -B examples/appendix_g/reproduce.py --output /path/to/isolated/output
python -B -m pytest tests/appendix_g -o cache_dir=/path/to/isolated/cache --basetemp=/path/to/isolated/test-temp
```

新增 `tests/appendix_g/test_clean_source_bundle.py` 在仅含公开源码/输入、不含editorial、private_materials或既有生成结果的复制包中实际运行24类驱动和原29项行为测试；另验证必需输入缺失必须失败、破坏授权故障会保留23/24而返回失败，以及可选溯源不能因文件存在被称作已验证。复制包与日志都位于pytest指定的独立临时目录。

恢复语义：unknown 保留不确定；停止或升级不是任务成功；补偿完成不等于原工单完成；本地操作 committed 不等于工单 submitted。R01 的 SQLite 行是 open，与另行引用的 Ch13-011 草稿案例不同。R03 不撤销 effect_exists；R04 只演示文件损坏及恢复检查，不声称实际杀进程。S04 的损坏分支保持未决，配对副本是对照，不自动清理重复工单。

独立人员审稿/干净环境复现、真实模型/网络/生产、真实人审及 PRJ-1任务映射均未执行。待办入口为 `editorial/author-c/Appendix-G/completion_report.md`；不向其他聊天报告或轮询。
