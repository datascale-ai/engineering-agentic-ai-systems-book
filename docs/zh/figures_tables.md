# 图表目录

本目录按正文阅读顺序汇总九篇39章的现用图与表。编号链接返回正文位置；出版页码由最终排版生成。图表的数据、适用条件和来源说明随正文保留，素材许可按具体资产核对，不能由仓库代码许可推定。

## 第1章 智能体人工智能概论

| 编号 | 图题或表题 |
| --- | --- |
| [图1-1](part1/ch01_agentic_ai_overview.md#fig-1-1) | 本章使用的最小控制闭环。等待和结束同样是合法的控制结果；候选动作必须经过执行前检查。示意图不规定某个框架的类或函数。 |
| [图1-2](part1/ch01_agentic_ai_overview.md#fig-1-2) | 五类概念对应的人机关系、过程结构、执行方式、反馈控制与行动裁量。同一系统可以同时具有这些属性。 |
| [图1-3](part1/ch01_agentic_ai_overview.md#fig-1-3) | 全书九篇能力地图。工程实践的测试与运行结果会反过来修正架构选择，而不是只在写作末尾做展示。 |
| [表1-1](part1/ch01_agentic_ai_overview.md#tab-1-1) | 文献研究任务的一段教学轨迹 |
| [表1-2](part1/ch01_agentic_ai_overview.md#tab-1-2) | 智能体系统的七个分析要素 |
| [表1-3](part1/ch01_agentic_ai_overview.md#tab-1-3) | 相邻概念的关注点与工程判断 |
| [表1-4](part1/ch01_agentic_ai_overview.md#tab-1-4) | 退款场景的三种实现方案 |
| [表1-5](part1/ch01_agentic_ai_overview.md#tab-1-5) | 不同任务中的结果与继续条件 |
| [表1-6](part1/ch01_agentic_ai_overview.md#tab-1-6) | 从使用需求形成任务约定 |
| [表1-7](part1/ch01_agentic_ai_overview.md#tab-1-7) | 从失败现象定位修复对象 |
| [表1-8](part1/ch01_agentic_ai_overview.md#tab-1-8) | 任务环境与主要系统要求 |
| [表1-9](part1/ch01_agentic_ai_overview.md#tab-1-9) | 九篇内容与工程能力之间的衔接 |

## 第2章 从大语言模型到 AI 智能体

| 编号 | 图题或表题 |
| --- | --- |
| [图2-1](part1/ch02_from_llms_to_agents.md#fig-2-1) | 单轮模型与受控反馈循环 |
| [图2-2](part1/ch02_from_llms_to_agents.md#fig-2-2) | 从提示到生产治理的六阶段工程演进 |
| [表2-1](part1/ch02_from_llms_to_agents.md#tab-2-1) | 确定的语言表达不能保证接口可用 |
| [表2-2](part1/ch02_from_llms_to_agents.md#tab-2-2) | 原始响应转化为控制反馈所需的信息 |
| [表2-3](part1/ch02_from_llms_to_agents.md#tab-2-3) | 不确定性来自模型、任务和环境的共同作用 |
| [表2-4](part1/ch02_from_llms_to_agents.md#tab-2-4) | Token、上下文与状态的概念对照 |
| [表2-5](part1/ch02_from_llms_to_agents.md#tab-2-5) | 账户恢复任务中的最小状态字段 |
| [表2-6](part1/ch02_from_llms_to_agents.md#tab-2-6) | 闭环中的主要对象及其责任边界 |
| [表2-7](part1/ch02_from_llms_to_agents.md#tab-2-7) | 模型能力与典型失效的检测和防护矩阵 |
| [表2-8](part1/ch02_from_llms_to_agents.md#tab-2-8) | 防护层次与可验收证据 |
| [表2-9](part1/ch02_from_llms_to_agents.md#tab-2-9) | 失效目录的建议字段与完整样例 |
| [表2-10](part1/ch02_from_llms_to_agents.md#tab-2-10) | 任务集与任务卡 |
| [表2-11](part1/ch02_from_llms_to_agents.md#tab-2-11) | 实验预算与记录字段 |
| [表2-12](part1/ch02_from_llms_to_agents.md#tab-2-12) | 三路对照实验的任务级结果记录模板 |
| [表2-13](part1/ch02_from_llms_to_agents.md#tab-2-13) | 六个工程层次承担不同责任 |
| [表2-14](part1/ch02_from_llms_to_agents.md#tab-2-14) | 依据任务条件选择最小充分方案 |

## 第3章 智能体架构基础

| 编号 | 图题或表题 |
| --- | --- |
| [图3-1](part1/ch03_agent_architecture.md#fig-3-1) | 模型、控制器、工具、状态、验证器及信任边界参考架构 |
| [图3-2](part1/ch03_agent_architecture.md#fig-3-2) | 反应式、规划—执行式、固定工作流和分层架构对照 |
| [表3-1](part1/ch03_agent_architecture.md#tab-3-1) | 六类公共对象的责任与核心字段总览 |
| [表3-2](part1/ch03_agent_architecture.md#tab-3-2) | A：六类公共对象的字段注册表 |
| [表3-3](part1/ch03_agent_architecture.md#tab-3-3) | 四种控制结构在同一工单任务上的比较 |
| [表3-4](part1/ch03_agent_architecture.md#tab-3-4) | A：工单任务的架构决定记录样例 |
| [表3-5](part1/ch03_agent_architecture.md#tab-3-5) | 公共错误码与默认处理 |
| [表3-6](part1/ch03_agent_architecture.md#tab-3-6) | 任务状态转换与终止契约 |
| [表3-7](part1/ch03_agent_architecture.md#tab-3-7) | A：轨迹质量的检查问题 |
| [表3-8](part1/ch03_agent_architecture.md#tab-3-8) | 适配器替换实验的冻结条件 |
| [表3-9](part1/ch03_agent_architecture.md#tab-3-9) | 确定性契约与回放样例 |
| [表3-10](part1/ch03_agent_architecture.md#tab-3-10) | 实验指标与判定口径 |
| [表3-11](part1/ch03_agent_architecture.md#tab-3-11) | 公共对象的主要生产章与消费章 |
| [表3-12](part1/ch03_agent_architecture.md#tab-3-12) | 参考实现的组成与验证重点 |
| [表3-13](part1/ch03_agent_architecture.md#tab-3-13) | 公共契约变更门禁 |

## 第4章 智能体系统生命周期与设计原则

| 编号 | 图题或表题 |
| --- | --- |
| [图4-1](part1/ch04_system_lifecycle_design.md#fig-4-1) | 定义、架构、构建、评估和部署的生命周期门禁与退回路径 |
| [图4-2](part1/ch04_system_lifecycle_design.md#fig-4-2) | 循环控制、预算消耗、中止与升级出口 |
| [表4-1](part1/ch04_system_lifecycle_design.md#tab-4-1) | 五阶段生命周期门禁 |
| [表4-2](part1/ch04_system_lifecycle_design.md#tab-4-2) | A：生命周期反模式与纠正门禁 |
| [表4-3](part1/ch04_system_lifecycle_design.md#tab-4-3) | A：四项设计原则的可检查要求 |
| [表4-4](part1/ch04_system_lifecycle_design.md#tab-4-4) | B：循环要素的设计与验收字段 |
| [表4-5](part1/ch04_system_lifecycle_design.md#tab-4-5) | C：循环门禁的责任与时点 |
| [表4-6](part1/ch04_system_lifecycle_design.md#tab-4-6) | 采购草稿方案的设计决策记录 |
| [表4-7](part1/ch04_system_lifecycle_design.md#tab-4-7) | D：决定信心与允许行动范围 |
| [表4-8](part1/ch04_system_lifecycle_design.md#tab-4-8) | 智能体系统设计评审清单 |
| [表4-9](part1/ch04_system_lifecycle_design.md#tab-4-9) | 设计评审问题与处理记录样例 |
| [表4-10](part1/ch04_system_lifecycle_design.md#tab-4-10) | 设计决策记录模板 |
| [表4-11](part1/ch04_system_lifecycle_design.md#tab-4-11) | 生命周期门禁条目样例 |
| [表4-12](part1/ch04_system_lifecycle_design.md#tab-4-12) | 主张与工程证据索引样例 |
| [表4-13](part1/ch04_system_lifecycle_design.md#tab-4-13) | 向 Ch26—27 的证据交接 |
| [表4-14](part1/ch04_system_lifecycle_design.md#tab-4-14) | 向 Ch28—30 的风险与治理交接 |
| [表4-15](part1/ch04_system_lifecycle_design.md#tab-4-15) | 工程启动包的组成与验证重点 |
| [表4-16](part1/ch04_system_lifecycle_design.md#tab-4-16) | 工程启动包就绪检查 |

## 第5章 提示与指令层级

| 编号 | 图题或表题 |
| --- | --- |
| [图5-1](part2/ch05_prompt_instruction_hierarchies.md#fig-5-1) | 消息信任边界与执行端授权位置 |
| [图5-2](part2/ch05_prompt_instruction_hierarchies.md#fig-5-2) | 提示版本发布、证据门禁与回滚流程 |
| [表5-1](part2/ch05_prompt_instruction_hierarchies.md#tab-5-1) | 策略、任务与数据的用途 |
| [表5-2](part2/ch05_prompt_instruction_hierarchies.md#tab-5-2) | 三类接口的角色语义映射 |
| [表5-3](part2/ch05_prompt_instruction_hierarchies.md#tab-5-3) | 提示冲突与失败矩阵 |
| [表5-4](part2/ch05_prompt_instruction_hierarchies.md#tab-5-4) | 两种提示布局的真实调用结果 |

## 第6章 上下文工程与结构化输出

| 编号 | 图题或表题 |
| --- | --- |
| [图6-1](part2/ch06_context_structured_outputs.md#fig-6-1) | 带预算账本的上下文装配流水线 |
| [图6-2](part2/ch06_context_structured_outputs.md#fig-6-2) | 结构化输出到外部行动的分层校验链 |
| [表6-1](part2/ch06_context_structured_outputs.md#tab-6-1) | 五类上下文条目的保留方式 |
| [表6-2](part2/ch06_context_structured_outputs.md#tab-6-2) | 信息预算账本 |
| [表6-3](part2/ch06_context_structured_outputs.md#tab-6-3) | 三种装配策略的真实调用结果 |
| [表6-4](part2/ch06_context_structured_outputs.md#tab-6-4) | 输出错误与恢复矩阵 |

## 第7章 模型选择、路由与能力契约

| 编号 | 图题或表题 |
| --- | --- |
| [图7-1](part2/ch07_model_routing_contracts.md#fig-7-1) | 模型路由、质量升级与故障转移决策树 |
| [图7-2](part2/ch07_model_routing_contracts.md#fig-7-2) | CPU模拟的质量—成本点位；成本为模拟单位，成功率仅覆盖30条可受理任务 |
| [表7-1](part2/ch07_model_routing_contracts.md#tab-7-1) | 能力契约的检查项目 |
| [表7-2](part2/ch07_model_routing_contracts.md#tab-7-2) | 任务成本账本 |
| [表7-3](part2/ch07_model_routing_contracts.md#tab-7-3) | 三个模拟端点的能力注册表 |
| [表7-4](part2/ch07_model_routing_contracts.md#tab-7-4) | 三种路由策略的CPU模拟结果 |

## 第8章 基础模型推理

| 编号 | 图题或表题 |
| --- | --- |
| [图8-1](part2/ch08_foundation_model_reasoning.md#fig-8-1) | 四类求解结构与候选验证位置 |
| [图8-2](part2/ch08_foundation_model_reasoning.md#fig-8-2) | 推理证据汇入审计记录 |
| [表8-1](part2/ch08_foundation_model_reasoning.md#tab-8-1) | 求解方法的预算与验证 |
| [表8-2](part2/ch08_foundation_model_reasoning.md#tab-8-2) | 三种策略的真实调用结果 |

## 第9章 任务分解与规划

| 编号 | 图题或表题 |
| --- | --- |
| [图9-1](part3/ch09_task_decomposition_planning.md#fig-9-1) | 带审批依赖的任务图 |
| [图9-2](part3/ch09_task_decomposition_planning.md#fig-9-2) | 规划、静态检查与执行器的接口 |
| [表9-1](part3/ch09_task_decomposition_planning.md#tab-9-1) | 子任务Schema（本章proposal）。可编辑源：[CSV](../images/ch09/Tab-09-01.csv)。权威实验模式位于`examples/ch09/proposals/plan_schema.json`；下表只解释字段，不构成第二份公共定义。 |
| [表9-2](part3/ch09_task_decomposition_planning.md#tab-9-2) | 计划缺陷矩阵。可编辑源：[CSV](../images/ch09/Tab-09-02.csv)。错误码用于区分本章校验器的诊断结果。 |
| [表9-3](part3/ch09_task_decomposition_planning.md#tab-9-3) | 三组计划处理配置的确定性实验结果。 下表为本地确定性mock计数，不是模型能力测量。未知判定均为0/20，超限UNKNOWN路径另由测试覆盖。 |
| [表9-4](part3/ch09_task_decomposition_planning.md#tab-9-4) | 关键术语与易混淆项。 |

## 第10章 迭代推理与计划修订

| 编号 | 图题或表题 |
| --- | --- |
| [图10-1](part3/ch10_iterative_reasoning_revision.md#fig-10-1) | 检查点与重规划状态机。 双语标签：`docs/images/ch10/labels.tsv`。图意为“执行→检查点→继续/有界等待、修订、完成或终止/升级”。未知副作用优先升级核验；预算耗尽进入终态；外部验收通过才进入完成。 |
| [图10-2](part3/ch10_iterative_reasoning_revision.md#fig-10-2) | 新旧任务图差异——完成节点和失效依赖。 图用上下两条四节点链表示`v1: A→B→C→D`和`v2: A→B→C2→D2`。A/B已完成且保留，C/D尚未执行并被废弃，C2/D2新增；边B→C、C→D删除，边B→C2、C2→D2新增。双语标签独立保留。 |
| [表10-1](part3/ch10_iterative_reasoning_revision.md#tab-10-1) | 修订触发条件：证据、动作、上限 |
| [表10-2](part3/ch10_iterative_reasoning_revision.md#tab-10-2) | 恢复账本（确定性mock，2026-11-26本地执行） |
| [表10-3](part3/ch10_iterative_reasoning_revision.md#tab-10-3) | 关键术语及概念边界 |

## 第11章 工具发现、选择与调用

| 编号 | 图题或表题 |
| --- | --- |
| [图11-1](part3/ch11_tool_discovery_calling.md#fig-11-1) | 发现、选择、校验、授权的调用入口。 图稿顺序为“目录快照→候选排序→唯一标识→版本绑定→输入校验→授权→执行器→输出校验”。前置拒绝与输出失败分属执行器边界两侧。图中流程见下方 SVG 配图。图要表达不同判断的责任位置，不能用一个“安全检查”方框掩盖这些判断。 |
| [图11-2](part3/ch11_tool_discovery_calling.md#fig-11-2) | 本地与协议工具适配边界。 图稿把“不可信模型和描述”“可信本地策略”“远端资源服务”分区。本地与协议执行两条路径各自有明确边界，远端必须保留访问控制；结果回到输出检查和证据记录。下方展示 SVG 配图。 |
| [表11-1](part3/ch11_tool_discovery_calling.md#tab-11-1) | 工具卡（节选；完整十二卡见 `tool_registry.yaml`）。 |
| [表11-2](part3/ch11_tool_discovery_calling.md#tab-11-2) | 错误语义与处置边界。 |
| [表11-3](part3/ch11_tool_discovery_calling.md#tab-11-3) | 环境、命令与真实结果 |
| [表11-4](part3/ch11_tool_discovery_calling.md#tab-11-4) | 关键术语及概念边界 |

## 第12章 行动执行与外部操作

| 编号 | 图题或表题 |
| --- | --- |
| [图12-1](part3/ch12_action_execution.md#fig-12-1) | 本章原创教学时序。工单和幂等记录位于同一 SQLite 事务。第 4 步故障只丢失响应，第 5—7 步通过查询原操作消除不确定性；图中条件不推广为所有远程服务的保证。 |
| [图12-2](part3/ch12_action_execution.md#fig-12-2) | 本章原创教学流程。T2 的拒绝发生在创建之前，故可以进入 C1；若 T2 结果未知，应先核验。失败分支保留占用和人工处理记录，不宣称整体回滚。 |
| [表12-1](part3/ch12_action_execution.md#tab-12-1) | 操作风险与控制门槛。 本章原创教学分类；“可逆”是带条件的业务恢复能力。 |
| [表12-2](part3/ch12_action_execution.md#tab-12-2) | 重试判定。 表中结论依赖端点契约；“尚未投递”必须由可信适配器确认。 |
| [表12-3](part3/ch12_action_execution.md#tab-12-3) | 故障切片的业务效果。 |
| [表12-4](part3/ch12_action_execution.md#tab-12-4) | 边界用例及证据范围。 |
| [表12-5](part3/ch12_action_execution.md#tab-12-5) | 关键术语与易混点。 |

## 第13章 行动轨迹、验证与恢复

| 编号 | 图题或表题 |
| --- | --- |
| [图13-1](part3/ch13_action_traces_recovery.md#fig-13-1) | 目标到验收证据链。恢复后重新取证，审计只留必要关联。原创设计，MIT许可。 |
| [图13-2](part3/ch13_action_traces_recovery.md#fig-13-2) | 恢复决策树。未知结果先补证，补偿须有单独授权，动作后重新验收。原创设计，MIT许可；实验仅执行只读mock重查。 |
| [表13-1](part3/ch13_action_traces_recovery.md#tab-13-1) | 行动轨迹字段（本章 proposal 投影） |
| [表13-2](part3/ch13_action_traces_recovery.md#tab-13-2) | 验收规则 |

## 第14章 智能体状态、工作记忆与上下文管理

| 编号 | 图题或表题 |
| --- | --- |
| [图14-1](part4/ch14_state_working_memory_context.md#fig-14-1) | 工作桌上的摘要与当前任务（场景插画）。 便笺可能遗漏条件，夹板上的当前批准状态仍为待审批。行李和申请材料将抽象状态放回具体任务。来源：本书原创，教学情境示意，可编辑 SVG。 |
| [图14-2](part4/ch14_state_working_memory_context.md#fig-14-2) | 任务状态、工作记忆与模型上下文的关系。 蓝色路径表示执行前直接读取当前业务状态；摘要是工作记忆中的派生内容，不能通过生成文本自行改变审批与预算。图中省略了具体模型与存储适配器，强调信息读取和行动控制的不同路径。来源：本书原创，SVG 源文件位于 `docs/images/ch14/`。 |
| [图14-3](part4/ch14_state_working_memory_context.md#fig-14-3) | 状态更新与摘要生成时序。 状态版本八对应事实修订四；摘要计算尚未完成，新事实已经推进到状态版本九与事实修订五。旧摘要不能仅因生成完成而覆盖当前工作视图，调用者应重新读取。实线表示请求或数据交付，虚线表示回执。来源：本书原创，可编辑 SVG。 |
| [表14-1](part4/ch14_state_working_memory_context.md#tab-14-1) | 本章图表导览 |
| [表14-2](part4/ch14_state_working_memory_context.md#tab-14-2) | 任务状态字段及更新责任。下列字段对应本章 `agent_state_schema.json`；有效期是事实可用于当前检查的期限，不等于日志的存储期限。 |
| [表14-3](part4/ch14_state_working_memory_context.md#tab-14-3) | 摘要丢失与状态冲突处理表。判据指接收方可以执行的检查，不以模型解释是否流畅作为接受依据。 |
| [表14-4](part4/ch14_state_working_memory_context.md#tab-14-4) | 确定性表示保留实验的本地运行结果。每种表示均评估50个快照、200项当前事实；均值以完整序列化对象计算。未调用语言模型。 |
| [表14-5](part4/ch14_state_working_memory_context.md#tab-14-5) | 最近语句摘要的容量对照。容量指语句正文上限；其余数据、选择顺序与评估器均保持不变。 |
| [表14-6](part4/ch14_state_working_memory_context.md#tab-14-6) | 关键术语及概念边界 |

## 第15章 长期记忆与个性化

| 编号 | 图题或表题 |
| --- | --- |
| [图15-1](part4/ch15_long_term_memory.md#fig-15-1) | 临时车票与长期偏好（场景插画）。 墙上日历描述本次中午出发，档案柜保留本人长期默认；两者可以同时成立，使用时要区分范围。来源：本书原创，教学情境示意，可编辑 SVG。 |
| [图15-2](part4/ch15_long_term_memory.md#fig-15-2) | 长期记忆生命周期。 候选与有效记录分开；召回先满足身份、作用域和时效，再排序。纠正和撤销反馈到主记录及派生层。来源：本书原创，可编辑 SVG。 |
| [图15-3](part4/ch15_long_term_memory.md#fig-15-3) | 用户、组织和会话隔离边界。 组织共享资料、个人默认与任务临时要求分别管理，模型接收过滤后的投影。来源：本书原创，SVG。 |
| [表15-1](part4/ch15_long_term_memory.md#tab-15-1) | 本章图表导览 |
| [表15-2](part4/ch15_long_term_memory.md#tab-15-2) | 记忆卡及完整样例。有效期约束使用，保留期和删除状态另记。 |
| [表15-3](part4/ch15_long_term_memory.md#tab-15-3) | 删除传播矩阵及演练结果。在线对象为内存容器，备份为显式快照，验证逻辑传播。 |
| [表15-4](part4/ch15_long_term_memory.md#tab-15-4) | 确定性选择实验。每项策略30个查询，各错误类别不互斥。 |
| [表15-5](part4/ch15_long_term_memory.md#tab-15-5) | 关键术语及概念边界 |

## 第16章 检索增强与知识驱动智能体

| 编号 | 图题或表题 |
| --- | --- |
| [图16-1](part4/ch16_retrieval_knowledge_agents.md#fig-16-1) | 住宿查询中的不同政策材料。旧版、现行条款与受限附件需要分别定位，找到相关文字后还要核验适用条件。本书原创教学示意。 |
| [图16-2](part4/ch16_retrieval_knowledge_agents.md#fig-16-2) | 权限感知检索与证据验证流水线。缓存命中也必须通过当前授权检查；业务历史时间与访问权限时间分别处理。本书原创示意。 |
| [图16-3](part4/ch16_retrieval_knowledge_agents.md#fig-16-3) | 固定检索与按需检索的控制差异。控制器根据证据缺口选择补检；缺口需要用户或业务服务提供时，转入相应交互。 |
| [表16-1](part4/ch16_retrieval_knowledge_agents.md#tab-16-1) | 文档卡与证据卡的最小字段 |
| [表16-2](part4/ch16_retrieval_knowledge_agents.md#tab-16-2) | 同一住宿规则的三种切分方案（教学示例） |
| [表16-3](part4/ch16_retrieval_knowledge_agents.md#tab-16-3) | 检索方案的收益、成本与失效边界 |
| [表16-4](part4/ch16_retrieval_knowledge_agents.md#tab-16-4) | 住宿查询的四段教学材料 |
| [表16-5](part4/ch16_retrieval_knowledge_agents.md#tab-16-5) | 住宿任务中的证据状态与下一步动作 |
| [表16-6](part4/ch16_retrieval_knowledge_agents.md#tab-16-6) | 从症状定位错误层 |
| [表16-7](part4/ch16_retrieval_knowledge_agents.md#tab-16-7) | 固定教学语料上的检索与规则渲染结果 |
| [表16-8](part4/ch16_retrieval_knowledge_agents.md#tab-16-8) | 任务需求与知识访问方案 |

## 第17章 反思、自我纠错与持续适应

| 编号 | 图题或表题 |
| --- | --- |
| [图17-1](part4/ch17_reflection_adaptation.md#fig-17-1) | 修好一处，也要检查其他地方（场景插画）。 候选修复被放到工作台上，同时检查原任务和保留任务；未通过的候选留下可追踪记录。来源：本书原创，教学情境示意，可编辑 SVG。 |
| [图17-2](part4/ch17_reflection_adaptation.md#fig-17-2) | 反馈到更新的批准闭环。 验证结果与接受决定分开保存；发布后仍可回滚。来源：本书原创，可编辑 SVG。 |
| [图17-3](part4/ch17_reflection_adaptation.md#fig-17-3) | 计划修订、经验更新与参数学习。 三条路径具有不同影响范围与验收周期。来源：本书原创，可编辑 SVG。 |
| [表17-1](part4/ch17_reflection_adaptation.md#tab-17-1) | 本章图表导览 |
| [表17-2](part4/ch17_reflection_adaptation.md#tab-17-2) | 反馈信号的用途与成本。 |
| [表17-3](part4/ch17_reflection_adaptation.md#tab-17-3) | 一次经验更新记录。 |
| [表17-4](part4/ch17_reflection_adaptation.md#tab-17-4) | 30 个脚本候选任务的实际执行结果。 |

## 第18章 多智能体角色与组织结构

| 编号 | 图题或表题 |
| --- | --- |
| [图18-1](part5/ch18_multi_agent_roles.md#fig-18-1) | 主管、点对点、角色与市场四类结构视角。A、B 表示拓扑，C 表示职责划分，D 表示任务分配机制；三类维度可以组合。点对点系统中的星号标记该任务的最终负责角色。 |
| [图18-2](part5/ch18_multi_agent_roles.md#fig-18-2) | 委派链中的责任与预算传递。父任务维护总额，最终负责角色持有收口义务，研究、准备和核验接受有界工作。图中 16、32、16、12 是常规池 76 的分配示意，不是实验的固定角色配额；实验按阶段进行原子预留。预算、超时或深度越界时停止后续工作并由原负责者升级。图为本章原创。 |
| [表18-1](part5/ch18_multi_agent_roles.md#tab-18-1) | 组织结构选择：任务特征、协调成本与失败影响。表中为设计判断框架，性能结论须由具体任务验证。 |
| [表18-2](part5/ch18_multi_agent_roles.md#tab-18-2) | 政策助手的角色契约。准备角色对应行动执行前的草稿阶段；本章基本实现不提交外部工单。 |
| [表18-3](part5/ch18_multi_agent_roles.md#tab-18-3) | 组织失效的信号、控制措施与验证位置。 |
| [表18-4](part5/ch18_multi_agent_roles.md#tab-18-4) | 十二项任务正常路径的算例汇总。质量为固定答案及组织条件验收；工作量和时间均为模拟单位。 |
| [表18-5](part5/ch18_multi_agent_roles.md#tab-18-5) | 逐任务对照。单元格为“工作单位／虚拟延迟刻度”；适用政策及答案固定，原始模拟事件保存在内部编辑归档中。 |
| [表18-6](part5/ch18_multi_agent_roles.md#tab-18-6) | 故障注入结果。升级是有界失败处理，不计为正常任务成功。 |

## 第19章 多智能体通信与协调

| 编号 | 图题或表题 |
| --- | --- |
| [图19-1](part5/ch19_multi_agent_communication.md#fig-19-1) | 任务领取、执行与提交时序。权威状态先持久登记授权，再返回租约；候选接受与核验完成使用不同回执，最终关闭由负责者发起。图中纵向顺序说明依赖关系，不表示按比例绘制的真实耗时。图为本章原创。 |
| [图19-2](part5/ch19_multi_agent_communication.md#fig-19-2) | 冲突解决与重新分配状态机。租约过期仅使尚未提交的执行授权失效；`submitted` 使用独立核验与关闭规则。退回后重新领取产生更大分配代次，取消和升级均需授权与条件更新。旧代次消息不能改变当前状态。图为本章原创协议草案。 |
| [表19-1](part5/ch19_multi_agent_communication.md#tab-19-1) | 控制消息的字段与幂等边界。字段为教学协议草案，具体名称与公共模式仍需统稿确认。 |
| [表19-2](part5/ch19_multi_agent_communication.md#tab-19-2) | 协调故障的判定、恢复与责任。任何恢复均受根预算、任务截止和权限限制。 |
| [表19-3](part5/ch19_multi_agent_communication.md#tab-19-3) | 二十任务的故障对照设计。各行给出需要观察的条件，不是已运行结果。 |
| [表19-4](part5/ch19_multi_agent_communication.md#tab-19-4) | 接管与迟到提交的逐事件推演。根任务修订不变，最终负责角色始终为协调者。 |
| [表19-5](part5/ch19_multi_agent_communication.md#tab-19-5) | 协议对照的报告口径。工程实施时填入实际记录，本章不预填性能值。 |
| [表19-6](part5/ch19_multi_agent_communication.md#tab-19-6) | 二十任务的本地实际结果。分母始终为20，取消与升级不计业务完成。 |

## 第20章 集体推理、辩论与协商

| 编号 | 图题或表题 |
| --- | --- |
| [图20-1](part5/ch20_collective_reasoning.md#fig-20-1) | 从独立生成到证据裁决。初始候选先保存再交换；关键质疑被解释或保留后，形成结论与分歧报告。继续讨论受证据增量、预算和截止共同限制，内容核验与执行授权分别处理。图为本章原创教学设计。 |
| [图20-2](part5/ch20_collective_reasoning.md#fig-20-2) | 少数意见在聚合中的保留路径。票数不决定证据效力：有效反证可以促成修订，不适用反证需要解释，未能裁定的关键缺口进入分歧报告。各路径保留来源及处理责任，超过预算后有界退出。图为本章原创。 |
| [表20-1](part5/ch20_collective_reasoning.md#tab-20-1) | 聚合策略的证据需求、成本与限制。表中比较机制，不预填本章尚未测量的性能。 |
| [表20-2](part5/ch20_collective_reasoning.md#tab-20-2) | 350 单位申请的主张证据表。任务日期为 2026-08-10，境内、凭据有效，明确未获主管批准；规则为本章虚构。 |
| [表20-3](part5/ch20_collective_reasoning.md#tab-20-3) | 二十道冲突判断题及独立答案标准。未特别说明时，日期为 2026-08-10、境内、凭据有效、批准明确为“有”；“未知”与明确“无”不同。材料包均提供两版政策及其有效期。 |
| [表20-4](part5/ch20_collective_reasoning.md#tab-20-4) | Q01 的证据纠错轨迹。token 为人为设置的预算记账值，用于演示相加和预留；不代表真实分词或测量。 |
| [表20-5](part5/ch20_collective_reasoning.md#tab-20-5) | 脚本替身实际结果，每组为20题×5固定种子的100次运行。该表不是实际模型性能表。 |

## 第21章 智能体感知与环境交互

| 编号 | 图题或表题 |
| --- | --- |
| [图21-1](part5/ch21_perception_environment.md#fig-21-1) | 感知与行动闭环。执行前检查依据和权限，执行后区分受理、已执行与未知结果，再用当前证据验证后置条件。失效依据触发重观测；风险超界或无法确认的写入触发停止与交接。任何循环都受预算和截止限制。图为本章原创。 |
| [图21-2](part5/ch21_perception_environment.md#fig-21-2) | 共同契约与环境能力边界。上层统一组织观测、行动、结果核验和停止，下层分别声明版本检查、动作反馈和重置能力。共享接口不能赋予真实环境原本不具备的原子性、可逆性或安全保证。图为本章原创。 |
| [表21-1](part5/ch21_perception_environment.md#tab-21-1) | 环境卡的核心内容。A、B 为本章尚未实现的教学环境提案；其余两行用于说明能力边界，不表示接入了真实服务或机器人。 |
| [表21-2](part5/ch21_perception_environment.md#tab-21-2) | 环境失败、处理与验收。处理是条件选择，须结合实际接口能力；不能把每一行机械映射为重试。 |
| [表21-3](part5/ch21_perception_environment.md#tab-21-3) | 表单的十项任务与可核对接受条件。未改变的初态及目标均沿用上文；每项单独注入，A10 为明确登记的组合情形。 |
| [表21-4](part5/ch21_perception_environment.md#tab-21-4) | 网格的十项任务。目标达成必须由实际位置与最新有效目标相等确认，同时检查禁区、碰撞及在途动作。 |
| [表21-5](part5/ch21_perception_environment.md#tab-21-5) | 表单旧依据的构造时间线。数值只用于解释条件，不是实测延迟。 |
| [表21-6](part5/ch21_perception_environment.md#tab-21-6) | 受限本地夹具的实际结果。业务成功要求策略有据确认、独立后置条件和无禁止作用同时成立；保护停止仍留在分母。 |

## 第22章 智能体编排与执行运行时

| 编号 | 图题或表题 |
| --- | --- |
| [图22-1](part6/ch22_orchestration_runtime.md#fig-22-1) | 运行时的组件与控制路径。编排器维护依赖，调度器分配资源，执行域管理调用，控制面传递取消与管理事件。持久化与跨工作者接管属于进一步的恢复设计。 |
| [图22-2](part6/ch22_orchestration_runtime.md#fig-22-2) | DAG 调度、接管与取消的设计时序。图示表达目标机制，不是实验事件截图；跨工作者接管还需权威租约、资源端防旧写与结果核对。当前模拟没有实现跨主机心跳和 fencing。 |
| [表22-1](part6/ch22_orchestration_runtime.md#tab-22-1) | 从业务请求到实际执行的不同对象 |
| [表22-2](part6/ch22_orchestration_runtime.md#tab-22-2) | 队列过载时的不同处置策略 |
| [表22-3](part6/ch22_orchestration_runtime.md#tab-22-3) | 取消时刻与业务效果的关系 |
| [表22-4](part6/ch22_orchestration_runtime.md#tab-22-4) | 教学实验的实际策略设置 |
| [表22-5](part6/ch22_orchestration_runtime.md#tab-22-5) | 50 项任务的本地异步模拟测量结果 |
| [表22-6](part6/ch22_orchestration_runtime.md#tab-22-6) | 运行时实现模式及其适用条件 |
| [表22-7](part6/ch22_orchestration_runtime.md#tab-22-7) | 服务目标、设计手段与验证输入 |
| [表22-8](part6/ch22_orchestration_runtime.md#tab-22-8) | 常见运行信号及定位路径 |

## 第23章 会话、事件与状态机

| 编号 | 图题或表题 |
| --- | --- |
| [图23-1](part6/ch23_sessions_events_state.md#fig-23-1) | 显式会话状态机与禁止转换规则。 实线箭头表示合法事件驱动的状态迁移，红色虚线表示被 `apply_event` 强制拒绝的非法迁移。图为本书原创可编辑 SVG。 |
| [图23-2](part6/ch23_sessions_events_state.md#fig-23-2) | 快照加增量事件回放的重连协调时序。 客户端断连重发同一 `command_id` 命中服务端幂等账本，避免重复创建外部工单；重连载入旧快照后按 `last_sequence` 请求缺口补传并经确定性归约器收敛至一致终态。图为本书原创可编辑 SVG。 |
| [表23-1](part6/ch23_sessions_events_state.md#tab-23-1) | Ch23 公共事件字段规范（`schema_version: event-v2`，同步至附录 C）。 |
| [表23-2](part6/ch23_sessions_events_state.md#tab-23-2) | 重连与投递异常协调判定矩阵（对应 `ClientReconciler` 实现）。 |
| [表23-3](part6/ch23_sessions_events_state.md#tab-23-3) | `Exp-23-01` 20 种中断、重连与投递变体沙箱重放结果汇总（来源：`examples/ch23/results/replay_report.json`）。 |
| [表23-4](part6/ch23_sessions_events_state.md#tab-23-4) | 工程证据索引 |

## 第24章 流式流水线、流量控制与用户打断

| 编号 | 图题或表题 |
| --- | --- |
| [图24-1](part6/ch24_streaming_interrupts.md#fig-24-1) | 模型到界面/播放端的流式流水线、水位线缓冲与带外打断总线。 上游多通道流经有界水位线缓冲 Q1 与媒体分片队列 Q2 送达呈现端；当深度触及高水位线时向上游施加背压暂停；用户打断通过底部红色带外总线绕过先入先出队列直达全部组件。图为本书原创可编辑 SVG。 |
| [图24-2](part6/ch24_streaming_interrupts.md#fig-24-2) | 用户打断传播五时间点分解与迟到结果隔离。 明确以用户动作 $t_0$ 为测量起点，分别定义控制传播、生产者退出与可见停止延迟；晚于 $t_4$ 抵达的旧工具回调被 `generation_id` 围栏阻断在下一轮上下文之外。图为本书原创可编辑 SVG。 |
| [图24-3](part6/ch24_streaming_interrupts.md#fig-24-3) | 三组对照下的端到端可见打断延迟分布（由 `examples/ch24/interrupt_timeline.jsonl` 离散事件模拟日志生成）。 绿色虚线标出 60 ms 交互验收门槛；仅传播取消虽停止了上游生产，但未清队列与缺代次过滤导致可见停止 P95 仍高达 570.0 ms；完整方案将全部 40 例压低至 21.0 ms 以内且零泄露。图为本书原创数据驱动 SVG。 |
| [表24-1](part6/ch24_streaming_interrupts.md#tab-24-1) | 流式流水线各层缓冲治理契约（容量、水位、背压、清理与责任人）。 |
| [表24-2](part6/ch24_streaming_interrupts.md#tab-24-2) | 流式打断高频竞态矩阵与确定性处置规则。 |
| [表24-3](part6/ch24_streaming_interrupts.md#tab-24-3) | 样章验收对照表（`Exp-24-01`，40 个确定性时序用例离散事件模拟结果；数据源：`examples/ch24/results/ch24_summary.json`）。 |
| [表24-4](part6/ch24_streaming_interrupts.md#tab-24-4) | 真实异步流式墙钟实测汇总（`Exp-24-02` 本地回环 SSE 36 次 & `Exp-24-03` 在线 `gpt-6.2-astra` HTTPS SSE 15 次；数据源：`examples/ch24/results/realtime_sse_wallclock.json` 与 `live_llm_sse_wallclock.json`）。 |
| [表24-5](part6/ch24_streaming_interrupts.md#tab-24-5) | 工程证据索引 |

## 第25章 多模态交互与实时协调

| 编号 | 图题或表题 |
| --- | --- |
| [图25-1](part6/ch25_multimodal_realtime.md#fig-25-1) | 语音、视觉、文件与传感器共享双时钟时间线。 红色虚线展示按网络到达顺序融合如何错误绑定旧图 `frame-v1`；绿色实线展示依据轮次、事件时间与版本围栏精确对齐晚到的新图 `frame-v2` 与新版文件进入同一共享状态版本。图为本书原创可编辑 SVG。 |
| [图25-2](part6/ch25_multimodal_realtime.md#fig-25-2) | 多模态轮次状态机（含重叠判定与优雅降级）。 展示 `idle`、`listening`、`thinking/acting`、`speaking`、`overlapping` 与 `degraded` 六态转移；播报期间区分附和噪声恢复与真实打断抢占，模态异常时显式转入受控降级态并向用户提示。图为本书原创可编辑 SVG。 |
| [表25-1](part6/ch25_multimodal_realtime.md#tab-25-1) | 多模态事件公共模式核心字段（`schema_version: mm-event-v1`）。 |
| [表25-2](part6/ch25_multimodal_realtime.md#tab-25-2) | 多模态失模态优雅降级与恢复矩阵（同步自 `examples/ch25/degradation_matrix.md`）。 |
| [表25-3](part6/ch25_multimodal_realtime.md#tab-25-3) | `Exp-25-01` 20 项多模态同步与错位交互离散事件模拟对照（数据源：`examples/ch25/results/ch25_report.json`，模拟时间戳实验）。 |
| [表25-4](part6/ch25_multimodal_realtime.md#tab-25-4) | 工程证据索引 |

## 第26章 智能体评估方法

| 编号 | 图题或表题 |
| --- | --- |
| [图26-1](part7/ch26_evaluation_methods.md#fig-26-1) | 从目标理解到用户结果的分层评估框架 |
| [图26-2](part7/ch26_evaluation_methods.md#fig-26-2) | 从任务集到回归门禁的评估流水线 |
| [表26-1](part7/ch26_evaluation_methods.md#tab-26-1) | 核心指标字典示例 |
| [表26-2](part7/ch26_evaluation_methods.md#tab-26-2) | 难度与风险切片矩阵 |
| [表26-3](part7/ch26_evaluation_methods.md#tab-26-3) | 主要有效性威胁及控制方法 |
| [表26-4](part7/ch26_evaluation_methods.md#tab-26-4) | 六十项综合任务的建议组成 |
| [表26-5](part7/ch26_evaluation_methods.md#tab-26-5) | 评估报告的建议结构 |

## 第27章 基准测试、性能分析与容量规划

| 编号 | 图题或表题 |
| --- | --- |
| [图27-1](part7/ch27_benchmarking_capacity.md#fig-27-1) | 智能体任务端到端时间分解 |
| [图27-2](part7/ch27_benchmarking_capacity.md#fig-27-2) | 负载、成功吞吐、P95延迟与错误率的联合容量曲线 |
| [表27-1](part7/ch27_benchmarking_capacity.md#tab-27-1) | 负载档位与主要观察目标 |
| [表27-2](part7/ch27_benchmarking_capacity.md#tab-27-2) | 常见瓶颈信号与验证实验 |
| [表27-3](part7/ch27_benchmarking_capacity.md#tab-27-3) | 每成功任务成本的报告口径 |
| [表27-4](part7/ch27_benchmarking_capacity.md#tab-27-4) | 容量规划的核心输入与输出 |
| [表27-5](part7/ch27_benchmarking_capacity.md#tab-27-5) | 性能剖析报告的建议结构 |

## 第28章 可靠性与故障工程

| 编号 | 图题或表题 |
| --- | --- |
| [图28-1](part7/ch28_reliability_failure.md#fig-28-1) | 跨层故障树和诊断证据 |
| [图28-2](part7/ch28_reliability_failure.md#fig-28-2) | 多层重试放大与受控恢复的路径对照 |
| [表28-1](part7/ch28_reliability_failure.md#tab-28-1) | 跨层故障与诊断证据 |
| [表28-2](part7/ch28_reliability_failure.md#tab-28-2) | 故障注入与停止条件 |
| [表28-3](part7/ch28_reliability_failure.md#tab-28-3) | 八类故障的控制断言 |
| [表28-4](part7/ch28_reliability_failure.md#tab-28-4) | 事故时间线与处置依据 |

## 第29章 安全、系统安全与对齐

| 编号 | 图题或表题 |
| --- | --- |
| [图29-1](part7/ch29_security_safety_alignment.md#fig-29-1) | 全系统信任边界与攻击面 |
| [图29-2](part7/ch29_security_safety_alignment.md#fig-29-2) | 数据外发请求的策略检查和审批流 |
| [表29-1](part7/ch29_security_safety_alignment.md#tab-29-1) | 输入与执行的信任边界 |
| [表29-2](part7/ch29_security_safety_alignment.md#tab-29-2) | 研究助手威胁登记 |
| [表29-3](part7/ch29_security_safety_alignment.md#tab-29-3) | 四组控制配置的CPU实验结果 |

## 第30章 生产部署、监控与治理

| 编号 | 图题或表题 |
| --- | --- |
| [图30-1](part7/ch30_production_governance.md#fig-30-1) | 三类部署档位及其隔离边界 |
| [图30-2](part7/ch30_production_governance.md#fig-30-2) | 五类配置联动发布与回滚 |
| [表30-1](part7/ch30_production_governance.md#tab-30-1) | 部署档位与运维边界 |
| [表30-2](part7/ch30_production_governance.md#tab-30-2) | 服务目标与告警责任 |
| [表30-3](part7/ch30_production_governance.md#tab-30-3) | 四种回退配置的CPU实验结果 |
| [表30-4](part7/ch30_production_governance.md#tab-30-4) | 发布与治理责任分工 |

## 第31章 软件工程与知识工作中的智能体人工智能

| 编号 | 图题或表题 |
| --- | --- |
| [图31-1](part8/ch31_software_knowledge_work.md#fig-31-1) | 代码需求到审查批准的流水线。 流程为“需求与基准版本→范围与权限→复现与定位→候选补丁→可见测试→独立回归与完整性→人工审查批准→合并后状态核查”；失败回到定位，缺证保持候选。图的目的在于显示关口，不表示任何一次演示已经获得人工批准或执行合并。 |
| [图31-2](part8/ch31_software_knowledge_work.md#fig-31-2) | 文献证据到研究报告的流水线。 流程为“研究问题与范围→检索原始来源→版本与许可存档→证据卡与定位→主张支持与冲突→知识综合与大纲→写作与逐条引用→人工核验后报告”。缺证时继续检索、缩小结论或明确不确定，不能凭格式完整把草稿提升为完成品。 |
| [表31-1](part8/ch31_software_knowledge_work.md#tab-31-1) | 补丁验收：范围、测试、回归和审查。 本表是本章建议的验收清单，不宣称仓库已启用相应远程策略。可编辑源：`docs/images/ch31/tab31_01.csv`。 |
| [表31-2](part8/ch31_software_knowledge_work.md#tab-31-2) | 任务交接：补丁与研究的输入材料。 可编辑源：`docs/images/ch31/tab31_03.csv`。 |
| [表31-3](part8/ch31_software_knowledge_work.md#tab-31-3) | 研究主张：来源、支持、冲突与引用状态。 最后一行是故意保留的被拒主张，用来说明真实来源不能支持任意概括。可编辑源：`docs/images/ch31/tab31_02.csv`。 |
| [表31-4](part8/ch31_software_knowledge_work.md#tab-31-4) | 分页补丁走查：可见样例与回归反例。 可编辑源：`docs/images/ch31/tab31_04.csv`。 |
| [表31-5](part8/ch31_software_knowledge_work.md#tab-31-5) | 软件候选的确定性检查结果。 可编辑源：`docs/images/ch31/tab31_05.csv`。 |
| [表31-6](part8/ch31_software_knowledge_work.md#tab-31-6) | 关键术语与易混点。 可编辑源：`docs/images/ch31/tab31_06.csv`。 |

## 第32章 教育、医疗与金融中的智能体人工智能

| 编号 | 图题或表题 |
| --- | --- |
| [图32-1](part8/ch32_education_healthcare_finance.md#fig-32-1) | 三行业人机监督与升级路径 |
| [图32-2](part8/ch32_education_healthcare_finance.md#fig-32-2) | 信息输入到领域验收的共同结构 |
| [表32-1](part8/ch32_education_healthcare_finance.md#tab-32-1) | 行业边界：场景、数据、动作、监督与证据 |
| [表32-2](part8/ch32_education_healthcare_finance.md#tab-32-2) | 案例风险：误答、隐私、偏差、责任与缓解 |
| [表32-3](part8/ch32_education_healthcare_finance.md#tab-32-3) | Exp-32-01 |
| [表32-4](part8/ch32_education_healthcare_finance.md#tab-32-4) | 关键术语及概念边界 |

## 第33章 企业智能体系统与实践采用

| 编号 | 图题或表题 |
| --- | --- |
| [图33-1](part8/ch33_enterprise_adoption.md#fig-33-1) | 跨部门服务中的人机分工（场景插画）。 共享服务桌连接两部门，各自档案保留边界；助手准备材料，负责人对具体申请签核。来源：本书原创，教学情境示意，可编辑 SVG。 |
| [图33-2](part8/ch33_enterprise_adoption.md#fig-33-2) | 企业身份、知识与业务服务集成。 身份、知识、动作与审批各有责任系统；助手连接它们并保留来源。来源：本书原创，可编辑 SVG。 |
| [图33-3](part8/ch33_enterprise_adoption.md#fig-33-3) | 试点、影子运行与受控扩大。 失败回到对应条件修复，退出保留人工服务路径。来源：本书原创，可编辑 SVG。 |
| [表33-1](part8/ch33_enterprise_adoption.md#tab-33-1) | 本章图表导览 |
| [表33-2](part8/ch33_enterprise_adoption.md#tab-33-2) | 三类用例的集成与验收。 |
| [表33-3](part8/ch33_enterprise_adoption.md#tab-33-3) | 星河服务的人机 RACI。 |
| [表33-4](part8/ch33_enterprise_adoption.md#tab-33-4) | 教学假设，单位为人民币；N=1000，时薪 120 元。 |

## 第34章 综合项目与参考架构

| 编号 | 图题或表题 |
| --- | --- |
| [图34-1](part8/ch34_capstone_reference_architectures.md#fig-34-1) | 从桌面助手到协作工作室与运行平台（场景插画）。 三个项目分别表现为独立工作台、协作桌和运行机柜，突出工作方式与工程尺度的变化。来源：本书原创，教学情境示意，可编辑 SVG。 |
| [图34-2](part8/ch34_capstone_reference_architectures.md#fig-34-2) | 三项目递进架构。 每次新增能力都复用数据、证据与工单契约。来源：本书原创，可编辑 SVG。 |
| [图34-3](part8/ch34_capstone_reference_architectures.md#fig-34-3) | PRJ-1 的任务与证据链。 信息性解释与业务动作分别验收。来源：本书原创，可编辑 SVG。 |
| [图34-4](part8/ch34_capstone_reference_architectures.md#fig-34-4) | PRJ-2 角色通信与验收时序。 角色意见不会自行产生业务副作用，工具提交仍检查当前世代。来源：本书原创，可编辑 SVG。 |
| [图34-5](part8/ch34_capstone_reference_architectures.md#fig-34-5) | PRJ-3 控制面与执行面。 本地路径实现持久化、事件、取消和版本检查；外部身份、分布式调度与生产监控按相同接口接入。来源：本书原创，可编辑 SVG。 |
| [表34-1](part8/ch34_capstone_reference_architectures.md#tab-34-1) | 本章图表导览 |
| [表34-2](part8/ch34_capstone_reference_architectures.md#tab-34-2) | 跨项目对象与版本矩阵。 |
| [表34-3](part8/ch34_capstone_reference_architectures.md#tab-34-3) | 确定性本地路径的实际结果。 |
| [表34-4](part8/ch34_capstone_reference_architectures.md#tab-34-4) | 故障、预期不变量与回链。 |
| [表34-5](part8/ch34_capstone_reference_architectures.md#tab-34-5) | 三档综合作业，每档总分 100。 |

## 第35章 开放问题与未来方向

| 编号 | 图题或表题 |
| --- | --- |
| [图35-1](part8/ch35_open_problems.md#fig-35-1) | 走向长程自主的研究旅程（场景插画）。 研究者与助手沿曲折山路前行，沿途检查点、未完工的桥和远方观测站表现需要持续验证的研究过程。来源：本书原创，教学情境示意，可编辑 SVG。 |
| [图35-2](part8/ch35_open_problems.md#fig-35-2) | 工程机制与研究主张的证据地图。 位置表示本书讨论范围，非技术排名或接受概率。来源：本书原创，可编辑 SVG。 |
| [图35-3](part8/ch35_open_problems.md#fig-35-3) | 长程自主中的状态、学习与责任。 三者变化具有不同依据，不能由单一自评分数统一替代。来源：本书原创，可编辑 SVG。 |
| [表35-1](part8/ch35_open_problems.md#tab-35-1) | 本章图表导览 |
| [表35-2](part8/ch35_open_problems.md#tab-35-2) | 研究问题卡，均为拟议实验。 |
| [表35-3](part8/ch35_open_problems.md#tab-35-3) | 已建立的能力与尚未解决的问题。 |

## 第36章 参考实现架构、配置与可复现环境

| 编号 | 图题或表题 |
| --- | --- |
| [图36-1](part9/ch36_reference_implementation.md#fig-36-1) | 仓库与模块依赖。 三个项目入口复用同一个 Engine，清单和摘要核验在入口完成。箭头表示调用或依赖关系，不表示并行智能体之间的通信。Ch37 从存储边界外检查事实；图为本书原创。 |
| [图36-2](part9/ch36_reference_implementation.md#fig-36-2) | 代码、配置、数据与结果的版本谱系。 内容清单连接实际资产，解析后清单连接本次环境，状态与事件支持独立验收。谱系表示可追踪关系，不等于已实现签名的供应链证明；图为本书原创。 |
| [图36-3](part9/ch36_reference_implementation.md#fig-36-3) | 配置覆盖与审查。 本地入口没有隐式环境覆盖；配置与内容核验通过后才保存实际运行身份。发生漂移时先定位和测试，再由维护者显式更新清单。虚线表示形成新基线后的返回路径；图为本书原创。 |
| [表36-1](part9/ch36_reference_implementation.md#tab-36-1) | 运行清单与结果记录的字段分工。 示例值来自本章本地基线；内容摘要和实际环境由运行时记录，不手工猜测。 |
| [表36-2](part9/ch36_reference_implementation.md#tab-36-2) | 干净环境复现检查表。 每次复现均应填写实际记录；作者自检通过不代填独立复现人。 |
| [表36-3](part9/ch36_reference_implementation.md#tab-36-3) | 本轮复现证据与适用范围。 数量表示机制验证结果，不是语言模型基准成绩。 |

## 第37章 智能体单元测试、集成测试与端到端测试

| 编号 | 图题或表题 |
| --- | --- |
| [图37-1](part9/ch37_agent_testing.md#fig-37-1) | 分层责任与测试金字塔。 下层适合快速检查大量边界输入，上层保留少量完整业务链。图形不表达本章测试数量比例，也不表示覆盖率；图为本书原创，组织思想参照文献中的分层测试讨论。 |
| [图37-2](part9/ch37_agent_testing.md#fig-37-2) | 模型、工具、时钟与网络的替身边界。 模型和时间被控制，客户端与本地服务真实持久化；测试从另一连接检查作用。当前路径不访问外部网络，因此没有提供真实网络语义的证据；图为本书原创。 |
| [图37-3](part9/ch37_agent_testing.md#fig-37-3) | 端到端事件断言链。 图重点表示提交后响应未知的恢复路径，以及取消后的事实登记。正常路径不必出现 `outcome_resolved`，但必须在完成前核对后置条件。位置表示依赖顺序，不按耗时比例；图为本书原创。 |
| [表37-1](part9/ch37_agent_testing.md#tab-37-1) | 必测行为与独立断言矩阵。 “零写入”只适用于动作尚未提交的拒绝或取消；已提交后的取消保留真实作用。 |
| [表37-2](part9/ch37_agent_testing.md#tab-37-2) | CI 报告字段与失败分类。 字段是本章建议的最小诊断信息，真实远程 CI 仍需由团队接入和运行。 |
| [表37-3](part9/ch37_agent_testing.md#tab-37-3) | 三十个固定夹具与接受条件。 完整可执行字段以 `examples/ch37/fixtures/cases.jsonl` 为准；下表保留可阅读索引。 |
| [表37-4](part9/ch37_agent_testing.md#tab-37-4) | 本地测试与缺陷对照记录。 运行日期为 2026-11-11；环境为 CPython 3.12.14、pytest 8.3.5、SQLite 3.53.1。原始报告位于 `examples/ch37/reports/`。 |

## 第38章 评估回归、故障注入与可观测测试

| 编号 | 图题或表题 |
| --- | --- |
| [图38-1](part9/ch38_regression_fault_injection.md#fig-38-1) | 评估回归、故障注入与可观测断言到发布门禁的流水线。 变更提交后依次通过黄金风险切片、OpenTelemetry 风格轨迹断言、独立数据库核查与 9 类沙箱故障注入；全部通过方可作为 Ch39 的发布输入。图为本书原创可编辑 SVG。 |
| [图38-2](part9/ch38_regression_fault_injection.md#fig-38-2) | 基线与候选运行的轨迹差异视图（以高风险任务 `G38-05` 为例）。 左侧基线在 `policy_evaluate` 阶段拦阻无审批写请求并保持 `service.tickets = 0`；右侧提示回归候选在第 2 步出现 `decision=eligible` 分叉并穿透执行了 `execute_tool`，独立库验出非法工单 `1 != 0`，从而精准归因并阻断。图为本书原创可编辑 SVG。 |
| [图38-3](part9/ch38_regression_fault_injection.md#fig-38-3) | OpenTelemetry GenAI 轨迹断言（`TA-01`—`TA-05`）在事件链中的位置。 上方标出五条断言在完整执行链上的检查锚点；下方明确分离稳定断言字段与允许波动字段，避免时间抖动引发 CI 假报警。图为本书原创可编辑 SVG。 |
| [表38-1](part9/ch38_regression_fault_injection.md#tab-38-1) | 九类沙箱故障注入矩阵与沙箱恢复验收（来源：`examples/ch38/fault_injection_matrix.yaml` 与 `ch38_regression_results.json`）。 |
| [表38-2](part9/ch38_regression_fault_injection.md#tab-38-2) | 基线与三类受控变更候选的沙箱质量门禁报告（数据源：`examples/ch38/results/ch38_regression_results.json`）。 |
| [表38-3](part9/ch38_regression_fault_injection.md#tab-38-3) | 工程证据索引 |

## 第39章 部署演练、持续交付与工程综合实践

| 编号 | 图题或表题 |
| --- | --- |
| [图39-1](part9/ch39_deployment_continuous_delivery.md#fig-39-1) | `local`、`test` 与 `staging` 三种环境阶段拓扑及身份、数据与网络边界。 逐级收紧制品不可变性、身份认证边界、秘密管理方式、数据隔离策略、网络出站白名单与可观测深度；明确声明本地与预发布演练不等同生产多活集群。图为本书原创可编辑 SVG。 |
| [图39-2](part9/ch39_deployment_continuous_delivery.md#fig-39-2) | 从提交到预发布的持续交付流水线与发布门禁（S1—S7）。 将 Ch36 清单核验、Ch37 行为测试、Ch38 回归与故障门禁、安全扫描、人工审批与预发布双向冒烟闭环连接；任意异常沿左侧红色路径自动触发五要素回滚。图为本书原创可编辑 SVG。 |
| [图39-3](part9/ch39_deployment_continuous_delivery.md#fig-39-3) | 故障注入、不完全回滚反例与五要素回滚恢复验收时间线（由 `examples/ch39/results/ch39_drill_results.json` 沙箱演练审计日志生成）。 图中 `t=10 ms` 至 `t=120 ms` 为 `ControlledClock` 每步递增 10 ms 的受控逻辑审计时钟刻度（用于表达严格因果先后顺序，不代表真实生产集群部署耗时），清晰展示从启动门禁、`t=60 ms` 不完全回滚反例、`t=70–110 ms` 五要素回滚闭环到 `t=120 ms` PRJ-3 综合验收的全部 12 个审计节点。图为本书原创数据驱动 SVG。 |
| [表39-1](part9/ch39_deployment_continuous_delivery.md#tab-39-1) | 发布就绪检查表（同步自 `examples/ch39/release_checklist.md`，含 `release-v1.0.0` 已填写基线样例）。 |
| [表39-2](part9/ch39_deployment_continuous_delivery.md#tab-39-2) | 智能体五要素回滚序列（代码、配置、数据、权限、缓存）与恢复验收判据。 |
| [表39-3](part9/ch39_deployment_continuous_delivery.md#tab-39-3) | `Exp-39-01` 四项预发布与回滚沙箱演练结果（数据源：`examples/ch39/results/ch39_drill_results.json`）。 |
| [表39-4](part9/ch39_deployment_continuous_delivery.md#tab-39-4) | 100 分评分标准与零容忍退回条件 |
| [表39-5](part9/ch39_deployment_continuous_delivery.md#tab-39-5) | 工程证据索引 |
