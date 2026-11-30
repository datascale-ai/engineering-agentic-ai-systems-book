# PRJ-1 薄适配与待对接

状态：本项目私有映射，NOT FROZEN。原定义仍在来源目录；没有复制新的权威schema。精确源文件SHA-256在本项source_versions.json；每次CLI运行environment.json也记录当时版本，复现应先核对。

| 来源/当前版本 | 本项消费/转换 | 不能推断的结论 |
|---|---|---|
| Ch09 plan_validator.py + proposals/plan_schema.json；ch09-proposal-0.1 | make_plan输出retrieve→budget→approval→create→verify的串行DAG及独立可信环境；plan_id=task_id，goal_ref=task_id | 抽象审批节点不发放批准；VALID_UNDER_MODEL不是实际成功；credit=5/duration_ms=5是抽象标量 |
| Ch10 revision.py；ch10-proposal-v0 | 仅checkpoint，pass→ACCEPT，unknown→ESCALATE；fail返回CONTINUE但本项直接终止，不循环 | 不执行修订、不重放写、不声称恢复运行时已集成 |
| Ch11 tool_registry.yaml；ch11-v1 | 深拷贝取budget.check和ticket.create，输入/权限/版本原样保留；局部注册表版本prj1-local-registry-0.1；输出分别remaining和state/reason/resource | 原卡输出mock_ok只证明形状，不能满足实际状态；本项局部输出不是公共API变更 |
| Ch11 gateway.py | select contract过滤mode/scopes/active，再Gateway.call校验版本/封闭参数/宿主Context；网关executor_reached只代表到达本项处理器 | 处理器收到调用不等于Ch12发出写；需counts.submit_attempts和action_result |
| Ch11 mcp_adapter.py；2025-06-18消息形状demo | 已检查但不接入；直接本地方法调用 | 没有HTTP/MCP网络、OAuth或SDK合规实测 |
| Ch12 Action / ch12-proposal-v0.2 | task_id映射intent:ID；tenant由宿主，key=SHA256(tenant,tool,toolversion,intent)；payload只含title，title内a/i/n/o/p/v编码附件/意图/点数/组/政策/局部注册表版本 | 没给原Action新增字段；Action仍带ch11-v1，局部版本另在参数中受指纹绑定 |
| Ch12 Grant/Executor/Store | 宿主批准核tenant/subject/指纹/键/过期时间后签短时执行grant；持久单次尝试预留；max_writes=1,max_queries=2,timeout_s=5 | 不能绕过上层审批；不是实际身份服务、远程exactly-once或全局事务 |
| Ch12 LocalTicketAPI | 同进程故障after_commit/query_failures；实际效果写本项SQLite | 不是实际网络超时；不覆盖断电/机器故障/远程缓存读 |
| Ch13 verify.py | business_reader另开只读连接，核意图唯一性/指纹/实际载荷/状态，再映射open→submitted,draft→draft；source标签只作本地验证器入口 | source字符串不是认证凭证；独立代码读路径不是独立组织/人类审稿 |
| Ch13 证据字段 | action_id=本次task_id，goal_id=intent:ID；state_version=2是读取投影，observed_at固定教学时钟；owner/attachment取真实数据库载荷，authorized由宿主批准重新核对 | 投影版本不是业务并发token；不能据此证明生产证据新鲜度 |
| Ch13 mock_snapshots/acceptance_report | 仅盘点其字段与局限，不当作PRJ-1验收数据；select_recovery写恢复不调用 | 既有章节mock结果不是本项独立复现或D接受证据 |

`business_reader`对比可信目标派生的desired，不读规划器完成标记或执行器resource作为成功条件。查询不可用返回unknown；运行结束的audit_snapshot是离线诊断，不允许反向覆盖unknown。工具返回committed但行状态draft，最终仍fail。

当前没有完整框架、队列、真实模型、自动审批、权限热更新、分布式预算或补偿执行器。数据正式接口、全书状态语义、F公共证据格式均待提供后映射。跨作者待办登记在G0/completion_report；无主动消息发送或接口冻结。
