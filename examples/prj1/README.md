# PRJ-1 单智能体知识与工具助手

本地教学实现，贯通政策检索、任务规划、预算查询、工单创建和独立业务状态读取。无需模型账号、网络或生产服务。工单 open 表示登记，不表示审批通过。

## 运行

使用 Python 3.11+，依赖仓库 requirements-docs.txt 中的 PyYAML 与 pytest。在仓库根目录运行：

```sh
python -m examples.prj1.cli setup --output output/prj1
python -m examples.prj1.cli demo --output output/prj1
python -m examples.prj1.cli regression --output output/prj1
python -m examples.prj1.candidate_runner --output output/prj1-candidate
python -m pytest tests/prj1
```

每次运行新建子目录，保留输入、事件、报告和 SQLite 数据库。原始基线为 5 政策、18 场景、19 投递；candidate_20261116 为 C 原创 50 政策、60 场景、61 投递候选，二者分别统计。候选数据采用 UTF-8/LF，来源、许可、版本及文件散列见候选 manifest 和数据卡。

候选 60/60 表示结论、原因及实际业务状态与固定预期匹配，不表示所有业务任务成功。独立读取器使用只读连接核对意图、唯一工单、载荷和状态；结果未知时禁止自动重提。额外离线审计不能倒灌为运行时成功。

## 边界与接口

主体、租户、权限及模拟审批由可信宿主提供，不能由业务请求扩大。幂等键绑定租户、工具版本及业务意图；相同意图重复投递共用账本。调用前后预算、审批绑定、超时后核对及取消处置见 interface_mapping.md 和 candidate_data_card_20261116.md。

这是同进程模拟服务与本地 SQLite 的机制验证，不提供生产身份系统、网络协议、远程 exactly-once 或全局额度预留。共享数据身份保持候选，不冒充其他作者冻结或接受。代码与原创合成数据采用仓库 MIT 许可。

项目走查见 [MODULE_GUIDE.md](MODULE_GUIDE.md)，架构源为 [ARCHITECTURE.mmd](ARCHITECTURE.mmd)。
