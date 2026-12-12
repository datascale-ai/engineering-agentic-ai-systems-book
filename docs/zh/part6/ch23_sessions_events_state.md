# 第23章 会话、事件与状态机

## 摘要

长时交互智能体常跨越网络重连、人工审批挂起、进程重启与数据模式演进，仅保存非结构化聊天文本或覆盖写入当前状态快照，难以在故障后可靠重建权威业务事实。本章从断连重发导致工单重复创建且旧快照诱发二次提交的教学场景出发，将长会话建模为显式状态机与追加式事件日志，严格分离命令意图、已持久化事件、物化状态与检查点快照。章节依次阐述六态生命周期与禁止转换守卫、以权威序号为核心的事件协议、无副作用的确定性归约器、同键异载荷冲突检测与读时模式升级，并推导客户端缺口缓冲规则以及快照间隔与恢复延迟之间的量化权衡。随后，通过 3 条业务会话与 20 种重连及投递异常变体的对照实验，分析状态一致率、副作用零重复保证以及单日志模拟的证据边界，最后给出面向实际服务的持久化选型、验证场景与运行诊断方法。

## 关键词

会话生命周期；事件溯源；显式状态机；确定性归约器；快照与增量重放；重连协调；命令幂等；模式演进

## 学习目标

- 区分命令、不可变事件、物化状态与快照四类对象，说明聊天文本与覆盖式快照在重连和崩溃场景下失效的结构性原因。
- 设计包含合法迁移、终态不可逆守卫与外部副作用隔离的显式会话状态机，识别并阻断非法状态跃迁。
- 运用单调权威序号、命令幂等冲突判定、读时模式升级与快照加尾部重放，分析快照间隔对存储写放大与恢复延迟的影响。
- 根据重放对照实验与运行诊断信号界定单日志模拟证据的适用范围，并为不同寿命与审计要求的服务选择持久化模式。

阅读本章前，建议先掌握[第12章的外部行动与幂等语义](../part3/ch12_action_execution.md)、[第14章的业务状态与工作记忆](../part4/ch14_state_working_memory_context.md)以及[第22章的执行运行时](ch22_orchestration_runtime.md)。本章聚焦跨轮次、跨中断的持久化会话契约与确定性恢复，下一章[第24章](ch24_streaming_interrupts.md)则进一步讨论单轮次内的流式分片、输出代次失效与实时打断。

## 23.1 从断连重发到权威状态

### 23.1.1 断连重发与旧快照导致的重复建单

下面是构造的教学场景。企业政策研究与工单助手支持员工发起一笔 250 元的境内差旅报销会话。业务要求用户在移动网络切换、刷新页面或等待主管审批数小时后重新打开会话时，既能看到准确的当前进度，又能保证外部工单系统不会重复建单。初版实现将对话消息写入聊天记录表，并定时把当前会话对象覆盖写入一份 JSON 快照；设计者假定客户端未收到回执时重发请求，或重连时读取最新快照，即可恢复一致状态。

故障发生在一次基站切换中。前端发出“创建工单”请求后，服务端成功调用外部工单接口生成 `TK-1001`，但在回执发回前端之前网络连接断开。客户端超时重连，自动重新发送同一请求；服务端未维护按客户端命令标识索引的幂等账本，将其当作新申请再次调用工单接口，创建了重复工单 `TK-1002`。随后，另一服务副本在恢复界面时读取到尚未刷新的旧快照，页面仍显示“尚未提交”，员工据此手动发起了第三次提交。

把客户端发出的请求时间线与服务端已确认的业务事实并排对照，可以看到三个结构性缺口。第一，系统混淆了“客户端想要执行的意图”与“服务端已经持久完成的事实”，重发请求失去了去重与回执复用依据。第二，快照未绑定服务端分配的单调权威序号，接收方无法判断手头快照领先还是落后于最新事件。第三，会话进度仅由零散布尔字段和末尾对话文本推断，缺乏显式状态机在终态或审批挂起期拦截非法写入。

**可靠恢复的前提，是把可重放的事实日志与可丢弃的查询视图分开维护。** 对应的架构修复沿四条边界展开：在入口建立按 `command_id` 索引并校验载荷摘要的命令幂等账本；以服务端分配单调递增序号的追加式事件日志作为唯一事实源；为每份快照标记确切的 `last_sequence`，重连时拒绝向旧水位回退并强制拉取尾部增量事件；用不含外部 I/O 的纯函数归约器重建状态。后文第23.5节的对照实验将检验这套边界在 20 种中断、缺口、乱序、重复与跨版本故障下的收敛行为。

### 23.1.2 与上下游章节的职责分工及对象边界

本书将状态相关职责划分到三个层次：[第14章](../part4/ch14_state_working_memory_context.md)界定业务状态字段的语义、来源与摘要边界；本章解决这些状态如何经由命令、事件、显式状态机与快照实现持久化与一致恢复；[第24章](ch24_streaming_interrupts.md)处理单个交互轮次内的毫秒级流式输出与打断清理。对于外部工具写入、超时未知与补偿语义，本章直接衔接[第12章](../part3/ch12_action_execution.md)的行动契约与[第22章](ch22_orchestration_runtime.md)的执行生命周期。

这一分层与多项工业工程实践相互印证。事件溯源模型主张以不可变事件序列而非就地覆写作为状态真相源[1](#ref-23-1)。Temporal 的持久化执行引擎将工作流逻辑约束为确定性历史重放，而把外部 I/O 隔离在活动边界内[2](#ref-23-2)；LangGraph 则以 `thread_id` 为作用域在每个超步落盘状态检查点[3](#ref-23-3)。Anthropic 在长程智能体工程总结中指出，仅依赖对话上下文窗口难以跨越长时中断，必须将进度固化为结构化状态工件[4](#ref-23-4)；DeepSeek Harness 也将事件流与推理循环解耦为独立模块，使审计、断点续跑与离线回放共享同一事件协议[5](#ref-23-5)。这些方案在持久化粒度上各有取舍，但共同守住一条底线：状态重建必须与外部副作用解耦，回放绝不能重新触发已提交的外部写入。

为避免实现中再次混淆意图、事实与缓存，表23-1界定了会话持久化中的四类核心对象。

<a id="tab-23-1"></a>

*表23-1　会话持久化中的四类核心对象*

| 对象 | 语义性质 | 可变性与真相地位 | 核心标识 | 故障与重连时的处置 |
| --- | --- | --- | --- | --- |
| 命令 | 外部发起的待审意图 | 可被拒收、校验失败或幂等去重，非事实源 | `command_id`、载荷摘要 | 命中既有回执则直接返回，同键异载荷则报错冲突 |
| 事件 | 已持久化确认的客观事实 | 追加只读、严禁就地改写，纠错须追加新事件 | `event_id`、权威 `sequence` | 作为唯一事实源，供全量重放、缺口补传与审计 |
| 物化状态 | 截至某序号归约出的当前视图 | 内存或只读查询投影，可随时从日志重建 | `session_id`、`last_sequence` | 按连续序号推进，不直接作为跨节点同步依据 |
| 快照 | 物化状态在确切序号处的只读缓存 | 派生加速工件，非真相源，可安全丢弃重算 | `session_id`、`last_sequence` | 仅在水位不低于本地状态时载入，随后强制追齐尾事件 |

将这四类对象分离后，每一层的故障责任随之明确：入口层负责命令校验与幂等，存储层负责事件原子追加与单调定序，归约层负责纯内存状态推演，而快照仅承担缩短恢复延迟的缓存职责。

## 23.2 会话生命周期与显式状态机

### 23.2.1 六种互斥状态与禁止转换守卫

依赖 `is_done` 布尔标志或末尾自然语言消息推断会话进度，在人工审批挂起、工具调用结果未知或用户中途取消时极易产生歧义。本章定义六种互斥会话状态，划分为三个非终态与三个终态：

- `created`：会话已建档并绑定 `session_id` 与初始模式版本，尚未启动任何执行轮次。
- `running`：当前存在活跃轮次（`turn_id`），允许执行受控推理与已授权工具调用；写操作须先记录意图事件，再在远端确认后追加提交事件。
- `paused`：会话因人工审批、外部回调或用户补充信息而挂起；执行槽已按[第22章](ch22_orchestration_runtime.md)的规则释放，恢复检查点已持久化。
- `completed`：业务目标通过独立后置验收条件后正常结束。
- `cancelled`：用户或控制面主动取消；本地算力已释放，但此前已经提交的外部副作用仍保留在状态与事件账本中，不因取消而被抹除。
- `failed`：因不可恢复错误、预算耗尽或契约违背而终止，保留完整事件链供故障定位。

显式状态机的工程价值不仅在于刻画正常流程，更在于用硬守卫阻断非法迁移。图23-1用实线表示合法事件驱动的迁移，用红色虚线标出归约器必须抛出异常拒绝的四类禁止转换：第一，禁止未经执行轮次与独立验收直接从 `created` 跃迁至 `completed`；第二，终态域（`completed`、`cancelled`、`failed`）对外封闭，任何已结束会话不得重新激活回到 `running`，后续新需求必须开启新会话并显式引用父会话标识；第三，禁止在 `cancelled` 之后被迟到的工具成功回报翻转为 `completed`，迟到事实只能记录到独立审计或补偿轨迹中；第四，禁止从 `failed` 静默覆盖为 `completed`。

![显式会话状态机与禁止转换规则](../../images/ch23/fig-23-01-session-fsm.svg)

<a id="fig-23-1"></a>

*图23-1　显式会话状态机与禁止转换规则。实线箭头表示合法事件驱动的状态迁移，红色虚线表示被归约器强制拒绝的非法跃迁；终态一旦确立即进入不可逆封闭域。*

在具体实现中，合法迁移表将上述规则收敛为离散查表。例如 `created` 仅接受 `turn_started`、`session_cancelled` 与 `session_failed`；`running` 允许在轮次内处理 `turn_started`、`tool_intent_recorded`、`tool_effect_committed`、`turn_completed`，或经由 `approval_requested` 与 `session_paused` 转入 `paused`，或经由三个终态事件结束；`paused` 仅允许经由 `approval_granted`、`session_resumed` 恢复至 `running`，或经由取消、失败事件结束；三个终态的出边集合均为空集。

### 23.2.2 公共事件协议与标识符分工

重连与恢复故障多源于标识符混用。例如，将进程重连后的新连接号写入 `session_id` 会割裂历史日志；将客户端本地时间戳当作事件先后顺序，则会因设备时钟偏斜破坏状态机转移前提。本章定义的 `event-v2` 事件包络采用 JSON Schema Draft 2020-12 规范进行结构约束[7](#ref-23-7)，在事件唯一性与生产者命名空间上参照 CloudEvents 1.0.2 约定[6](#ref-23-6)，其跨章字段映射登记于[附录C](../appendix_c_schemas.md)。

完整的事件包络包含 9 个必填字段（`schema_version`、`session_id`、`turn_id`、`event_id`、`sequence`、`event_type`、`occurred_at_ms`、`producer`、`payload`）与 3 个可空关联字段（`command_id`、`correlation_id`、`causation_id`），并在模式校验中禁止未声明的附加属性，以防止隐式字段悄悄进入生产链路。表23-2汇总了核心标识与时间字段的权威生成方及禁用边界。

<a id="tab-23-2"></a>

*表23-2　公共会话事件字段规范（`event-v2`，与附录C对应）*

| 字段名 | 类型与约束 | 权威生成方 | 核心职责 | 禁止混用边界 |
| --- | --- | --- | --- | --- |
| `session_id` | 非空字符串，最长 128 | 会话入口服务 | 标识完整持久会话及其独立事件流分区 | 不得在断连重连或进程重启时重新生成 |
| `turn_id` | 非空字符串，最长 128 | 会话协调器 | 标识会话内的一次用户—智能体交互轮次 | 不替代 `session_id`，不等同于[第24章](ch24_streaming_interrupts.md)的 `generation_id` |
| `event_id` | 非空字符串，最长 128 | 事件生产者 | 在 `producer` 命名空间内唯一标识单条事实[6](#ref-23-6) | 重投递同一事件保持不变；不同事实禁止复用 |
| `sequence` | 正整数，从 1 起递增 | 权威事件存储 | 单会话内严格连续全序，决定归约与补传水位 | 绝不由客户端时钟或并发工作线程自行编号 |
| `schema_version` | `event-v1` 或 `event-v2` | 事件生产者 | 显式声明事件载荷版本，供读时升级器路由 | 遇到未知主版本不得静默忽略或猜填字段 |
| `command_id` | 可空字符串 | 客户端或触发源 | 标识触发本事件的命令，支撑服务端去重回执 | 命令属待审意图，不可替代已落盘事件的 `event_id` |
| `occurred_at_ms` | 非负整数 (ms) | 权威服务端时钟 | 审计时间线、审批超时与阶段耗时观测 | 绝不作为分布式状态排序的唯一依据 |
| `causation_id` / `correlation_id` | 可空字符串 | 权威服务端 | 串联直接前因事件与全链路追踪上下文 | 仅作诊断与审计关联，不构成工具执行授权 |

在事件类型枚举上，协议固定覆盖 12 类生命周期事实：`session_created`、`turn_started`、`tool_intent_recorded`、`tool_effect_committed`、`approval_requested`、`approval_granted`、`session_paused`、`session_resumed`、`turn_completed`、`session_completed`、`session_cancelled` 与 `session_failed`。其中写操作被刻意拆分为“意图落盘”与“提交确认”两条独立事件：前者在调用远端工具前登记 `operation_id` 与载荷摘要，后者在取得外部凭证（如工单号 `ticket_id`）后固化结果。这种拆分使崩溃恢复能够区分“尚未提交的在途意图”与“已确认的外部事实”。

## 23.3 确定性归约、命令幂等与模式演进

### 23.3.1 确定性归约器与快照等价不变式

事件溯源要求当前状态完全由初始状态与有序事件流决定[1](#ref-23-1)。令 $S_0$ 为会话初始状态，$E_{1..n}=[e_1, e_2, \dots, e_n]$ 为单会话内按权威序号严格连续排列的事件序列，$\upsilon(\cdot)$ 为无副作用的读时模式升级函数，$\delta(\cdot,\cdot)$ 为纯函数状态转移规则，则第 $k$ 步物化状态及快照等价不变式可写为：

$$
S_k = \delta\bigl(S_{k-1},\, \upsilon(e_k)\bigr), \qquad
\forall m \in \{0, 1, \dots, n\}:\;
\mathrm{reduce}\bigl(S_m,\, [e_{m+1}, \dots, e_n]\bigr) \equiv \mathrm{reduce}\bigl(S_0,\, [e_1, \dots, e_n]\bigr).
\tag{23.1}
$$

式（23.1）中的等价号 $\equiv$ 作用于核心业务状态（包含当前状态名、已应用序号、已完成轮次、在途意图集合、已提交副作用集合、审批状态与已见事件集合），而不包含与历史加载路径相关的纯诊断计数（例如某次重放过程中触发了多少次 `event-v1` 升级）。只要这一不变式成立，系统便可在任意时刻丢弃并重建快照，或在任意合法检查点上恢复执行，而不会引入路径依赖的状态漂移。

沿用 Temporal 对确定性工作流的核心约束[2](#ref-23-2)，函数 $\delta$ 内部严禁读取系统墙钟、生成随机数或 UUID、遍历无序哈希映射产生依赖运行时的输出，也严禁发起任何网络或工具调用。所有非确定性结果——包括外部工单编号、审批人标识、工具失败原因与服务端时间戳——都必须在首次在线执行时生成并冻结到事件载荷中。后续无论因进程重启、客户端重连还是离线回归测试重放多少次，归约器都只消费不可变载荷推演内存状态，从结构上保证合法重放绝不会重复触发外部副作用。

### 23.3.2 命令幂等与同键异载荷冲突判定

确定性归约保证了“重放事件”不重复调用工具，但客户端断连后重新提交的是待审命令，尚未转化为既成事件。若服务端入口缺乏幂等判定，同一笔报销提交会被接受两次并追加两组不同的写事件，归约器忠实重放日志后仍会看到两张工单。

设客户端提交命令 $(\mathrm{cmd}, h)$，其中 $\mathrm{cmd}$ 为命令标识 `command_id`，$h = \mathrm{digest}(\mathrm{payload})$ 为规范化序列化载荷的密码学摘要；设 $R$ 为服务端持久化的命令回执账本，$\mathcal{T}=\{\mathrm{completed}, \mathrm{cancelled}, \mathrm{failed}\}$ 为终态集合。服务端入口对命令的裁决规则应满足：

$$
\mathrm{Handle}(\mathrm{cmd}, h, S) =
\begin{cases}
\mathrm{ReplayReceipt}(R[\mathrm{cmd}]), & \mathrm{cmd} \in R \;\land\; R[\mathrm{cmd}].h = h, \\
\mathrm{RejectConflict}, & \mathrm{cmd} \in R \;\land\; R[\mathrm{cmd}].h \neq h, \\
\mathrm{RejectTerminal}, & \mathrm{cmd} \notin R \;\land\; S.\mathrm{status} \in \mathcal{T}, \\
\mathrm{CommitAndRecord}(\mathrm{cmd}, h), & \text{其他情形}.
\end{cases}
\tag{23.2}
$$

式（23.2）四个分支的求值顺序具有明确的语义含义。首先检查 $\mathrm{cmd} \in R$：若该命令此前已成功落盘且重试载荷摘要与历史记录完全一致，即使会话随后已进入终态，服务端仍应幂等返回原始回执，使断连客户端能够平滑确认结果；若命令键相同但载荷摘要不同，则说明客户端错误复用了旧幂等键来提交新参数，系统必须显式抛出冲突错误，而不是静默返回旧工单或覆盖写入（参见[附录C](../appendix_c_schemas.md)对“同身份异内容”的强制检查）。只有对于从未登记过的新命令，才继续检查当前会话是否已落入终态集合 $\mathcal{T}$：一旦进入终态，任何新写入命令都应以 `terminal_session` 拒收。

**例23-1：审批暂停、断连重发与同键异载荷冲突的逐事件推演。** 考虑跨城差旅报销会话 `S23-02-approval`（报销金额 480 元）：

1. 服务端依次追加 `seq=1`（`session_created`）与 `seq=2`（`turn_started`，`t1`），状态由 `created` 转为 `running`。
2. 金额超过自动审批阈值，服务端追加 `seq=3`（`approval_requested`，`apr-201`），状态转为 `paused` 并写入快照 $S_3$（`last_sequence=3`，`approval_pending=true`），随后释放计算资源。
3. 数小时后主管 `mgr-01` 批准，服务端加载 $S_3$ 并追加 `seq=4`（`approval_granted`，`t2`），状态恢复为 `running`。
4. 客户端提交写命令 `cmd-5`（`op-s2-1`，载荷摘要 `h = sha256:bbb2`）。服务端先追加 `seq=5`（`tool_intent_recorded`），调用外部工单服务生成 `TK-1001`，再追加 `seq=6`（`tool_effect_committed`），保存回执 `R[cmd-5] = (seq=6, h=sha256:bbb2)` 与快照 $S_6$。
5. 若回执返回前断连，客户端以相同 `cmd-5` 与 `sha256:bbb2` 重发：命中式（23.2）第一分支，服务端直接返回既有回执，外部工单调用次数保持为 1。
6. 若客户端在修改金额为 680 元（新摘要 $h' \neq h$）后错误复用了 `cmd-5`：命中第二分支，服务端立即拒绝并报错，避免把 480 元的旧工单误当作 680 元新请求的成功回执。
7. 会话完成 `seq=7`（`turn_completed`）与 `seq=8`（`session_completed`）进入终态后，若网络滞后送来一条新的迟到写命令 `cmd-late-99`：命中第三分支，服务端返回 `terminal_session` 拒收，外部工单保持唯一。

### 23.3.3 读时模式升级与最小可运行归约实现

长生命周期系统不可避免地经历事件格式演进。以本章的跨版本场景为例，`event-v1` 尚未包含 `command_id`、`correlation_id` 与 `causation_id` 三个追踪字段，且工单提交载荷使用旧字段名 `ticket_ref`；升级到 `event-v2` 后，追踪字段被纳入标准包络，工单标识统一更名为 `ticket_id`。若直接原地改写历史事件表，会破坏不可变日志的审计证据链与哈希校验；若在归约器内部到处散落 `if version == "event-v1"` 分支，状态迁移逻辑又会迅速膨胀。

事件溯源系统通常在读取边界引入无副作用的读时模式升级器（upcaster）[8](#ref-23-8)：磁盘上的原始事件逐字节保持不动，读取路径先将 `event-v1` 确定性地映射为 `event-v2`（补齐默认可空字段并重命名 `ticket_ref` 为 `ticket_id`），归约器本身只面向最新模式编写；遇到未注册的主版本则立即抛出异常，拒绝静默忽略。

代码清单23-1给出一个自包含的最小实现，涵盖状态机守卫、读时模式升级、确定性归约、快照增量重放以及式（23.2）的命令幂等与同键异载荷冲突检测。

```python
from copy import deepcopy
import hashlib
import json

ALLOWED = {
    "created": {"turn_started": "running", "session_cancelled": "cancelled", "session_failed": "failed"},
    "running": {
        "turn_started": "running", "tool_intent_recorded": "running", "tool_effect_committed": "running",
        "approval_requested": "paused", "session_paused": "paused", "turn_completed": "running",
        "session_completed": "completed", "session_cancelled": "cancelled", "session_failed": "failed",
    },
    "paused": {
        "approval_granted": "running", "session_resumed": "running",
        "session_cancelled": "cancelled", "session_failed": "failed",
    },
    "completed": {}, "cancelled": {}, "failed": {},
}
TERMINAL = {"completed", "cancelled", "failed"}

class StateTransitionError(ValueError):
    pass

class IdempotencyConflictError(ValueError):
    pass

def payload_digest(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

def upcast_event(raw_event: dict) -> dict:
    ev = deepcopy(raw_event)
    version = ev.get("schema_version")
    if version == "event-v1":
        ev["schema_version"] = "event-v2"
        ev.setdefault("command_id", None)
        ev.setdefault("correlation_id", ev["session_id"])
        ev.setdefault("causation_id", None)
        if "ticket_ref" in ev["payload"] and "ticket_id" not in ev["payload"]:
            ev["payload"]["ticket_id"] = ev["payload"].pop("ticket_ref")
        return ev
    if version == "event-v2":
        return ev
    raise ValueError(f"unsupported schema_version: {version}")

def initial_state(session_id: str) -> dict:
    return {
        "session_id": session_id, "status": "created", "last_sequence": 0,
        "pending_intents": {}, "committed_effects": {}, "seen_event_ids": [],
    }

def apply_event(state: dict, raw_event: dict) -> dict:
    ev = upcast_event(raw_event)
    dedup_key = f"{ev.get('producer', 'session-authority')}:{ev['event_id']}"
    if dedup_key in state["seen_event_ids"] or ev["sequence"] <= state["last_sequence"]:
        return state
    if ev["sequence"] != state["last_sequence"] + 1:
        raise ValueError(f"sequence gap: expected {state['last_sequence'] + 1}, got {ev['sequence']}")
    nxt = deepcopy(state)
    etype, payload = ev["event_type"], ev["payload"]
    if etype == "session_created":
        if state["last_sequence"] != 0:
            raise StateTransitionError("duplicate session_created")
        nxt["status"] = "created"
    else:
        if etype not in ALLOWED[state["status"]]:
            raise StateTransitionError(f"forbidden transition: {state['status']} + {etype}")
        nxt["status"] = ALLOWED[state["status"]][etype]
    if etype == "tool_intent_recorded":
        nxt["pending_intents"][payload["operation_id"]] = payload["tool"]
    elif etype == "tool_effect_committed":
        op_id = payload["operation_id"]
        nxt["pending_intents"].pop(op_id, None)
        nxt["committed_effects"][op_id] = payload["ticket_id"]
    nxt["last_sequence"] = ev["sequence"]
    nxt["seen_event_ids"].append(dedup_key)
    return nxt

def replay_from_snapshot(session_id: str, events: list[dict], snapshot: dict | None = None) -> dict:
    state = deepcopy(snapshot) if snapshot is not None else initial_state(session_id)
    tail = sorted((e for e in events if e["sequence"] > state["last_sequence"]), key=lambda e: e["sequence"])
    for ev in tail:
        state = apply_event(state, ev)
    return state

def check_command(
    receipts: dict[str, tuple[str, dict]], status: str, command_id: str, payload: dict
) -> dict | None:
    digest = payload_digest(payload)
    if command_id in receipts:
        saved_digest, receipt = receipts[command_id]
        if saved_digest != digest:
            raise IdempotencyConflictError(f"payload mismatch for {command_id}")
        return {"deduplicated": True, **receipt}
    if status in TERMINAL:
        return {"deduplicated": False, "accepted": False, "reason": "terminal_session"}
    return None

def demonstrate() -> None:
    sid = "S23-demo"
    events = [
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e1", "sequence": 1, "event_type": "session_created", "payload": {}},
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e2", "sequence": 2, "event_type": "turn_started", "payload": {}},
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e3", "sequence": 3, "event_type": "tool_intent_recorded", "payload": {"operation_id": "op-1", "tool": "create_ticket"}},
        {"schema_version": "event-v1", "session_id": sid, "event_id": "e4", "sequence": 4, "event_type": "tool_effect_committed", "payload": {"operation_id": "op-1", "ticket_ref": "TK-1001"}},
        {"schema_version": "event-v2", "session_id": sid, "event_id": "e5", "sequence": 5, "event_type": "session_completed", "payload": {"verified": True}},
    ]
    snap3 = replay_from_snapshot(sid, events[:3])
    full_state, tail_state = replay_from_snapshot(sid, events), replay_from_snapshot(sid, events, snap3)
    assert full_state == tail_state
    assert full_state["committed_effects"] == {"op-1": "TK-1001"} and not full_state["pending_intents"]
    assert "ticket_ref" in events[3]["payload"]

    receipts = {"cmd-3": (payload_digest({"op": "op-1", "amount": 250}), {"accepted": True, "ticket_id": "TK-1001"})}
    assert check_command(receipts, "running", "cmd-3", {"op": "op-1", "amount": 250})["deduplicated"] is True
    assert check_command(receipts, "completed", "cmd-late", {"op": "op-2"})["reason"] == "terminal_session"
    for call, exc in (
        (lambda: check_command(receipts, "running", "cmd-3", {"op": "op-1", "amount": 480}), IdempotencyConflictError),
        (lambda: apply_event(full_state, {"schema_version": "event-v2", "session_id": sid, "event_id": "e6", "sequence": 6, "event_type": "turn_started", "payload": {}}), StateTransitionError),
    ):
        try:
            call()
            raise AssertionError(f"expected {exc.__name__}")
        except exc:
            pass

if __name__ == "__main__":
    demonstrate()
```

*代码清单23-1　最小确定性会话归约器、读时升级、命令幂等冲突检测与快照增量重放。Python 3.11+ 标准库实现；断言同时检验快照等价性、原始日志不可变性、同键异载荷拒绝与终态跃迁拦截。*

代码清单23-1将四个核心不变式收束在纯内存函数内：全量重放与 `snap3` 增量重放输出完全相等；原始 `events[3]` 中的旧字段 `ticket_ref` 未被就地修改；相同 `cmd-3` 携带相同载荷时命中幂等回执，携带变更金额时抛出 `IdempotencyConflictError`；已进入 `completed` 终态后，迟到写命令返回 `terminal_session`，强行注入 `turn_started` 事件则触发 `StateTransitionError`。

同时必须明确该最小实现未覆盖的工程边界：`apply_event` 与 `check_command` 运行在单进程内存中，不包含事务性持久化日志、并发写入锁或跨进程租约，也未模拟“外部工单已创建、本地提交事件尚未落盘时进程崩溃”的半提交恢复路径。生产系统须将命令回执表与事件追加置于同一数据库事务中，并在检测到遗留的 `pending_intents` 时先按 `operation_id` 向外部服务核查真实提交状态。

## 23.4 客户端重连协调与快照间隔权衡

### 23.4.1 单调序号推进与缺口缓冲规则

真实网络通道天然伴随重传、丢包缺口与乱序到达。若客户端收到跳过前序序号的事件便直接更新界面，不仅会遗漏中间的审批或提交事实，还可能因状态机前提未满足而抛出虚假异常；若重连时直接用本地或远端缓存的旧快照覆盖较高水位的内存视图，则会出现界面时间倒流并诱发用户重复提交。

稳健的客户端协调器坚持服务端权威原则，维护二元组 $(S, B)$：其中 $S$ 为截至连续序号 $S.\mathrm{seq}$ 的本地物化状态，$B$ 为按 `sequence` 索引的乱序暂存缓冲。每当收到事件 $e$ 时，协调器按如下规则动作：

$$
\mathrm{Action}(e, S, B) =
\begin{cases}
\mathrm{IgnoreDup}, & e.\mathrm{seq} \le S.\mathrm{seq} \;\lor\; e.\mathrm{id} \in S.\mathrm{seen}, \\
\mathrm{ApplyAndDrain}\bigl(\delta(S, \upsilon(e)),\, B\bigr), & e.\mathrm{seq} = S.\mathrm{seq} + 1, \\
\mathrm{Buffer}(B \cup \{e\}) \;\land\; \mathrm{Backfill}(S.\mathrm{seq}), & e.\mathrm{seq} > S.\mathrm{seq} + 1.
\end{cases}
\tag{23.3}
$$

其中 $\mathrm{ApplyAndDrain}$ 在应用完 $e$ 后持续检查 $S.\mathrm{seq}+1$ 是否已存在于缓冲 $B$ 中，若有则依次弹出并连续归约直至再次遇到边界；$\mathrm{Backfill}(S.\mathrm{seq})$ 向权威服务端请求序号严格大于 $S.\mathrm{seq}$ 的缺失区间。对快照载入则施加单调水位守卫：仅当候选快照满足 $S_{\mathrm{snap}}.\mathrm{seq} \ge S.\mathrm{seq}$ 时才允许替换本地视图，且替换后立即发起 $\mathrm{Backfill}(S_{\mathrm{snap}}.\mathrm{seq})$ 追齐尾部增量。图23-2展示了断连重发、幂等去重、载入旧快照与缺口补传协同工作的完整时序。

![快照加增量事件回放的重连协调时序](../../images/ch23/fig-23-02-snapshot-replay-reconnect.svg)

<a id="fig-23-2"></a>

*图23-2　快照加增量事件回放的重连协调时序。客户端断连重发同一命令命中服务端幂等账本，避免重复创建外部工单；重连载入旧快照后按权威序号请求缺口补传并经确定性归约器收敛至一致终态。*

实际部署中，乱序缓冲 $B$ 同样应当设有容量上限（例如最多暂存数十条待补帧或限定等待时限）：若长期离线导致缺口跨度过大，继续在内存缓冲中积压推送帧不如清空 $B$ 并直接从服务端拉取最新快照加尾部增量，从而保持客户端内存有界。表23-3汇总了六类重连与投递异常的可观测信号与判定规则。

<a id="tab-23-3"></a>

*表23-3　客户端重连与投递异常协调判定矩阵*

| 异常场景 | 可观测信号 | 客户端与服务端判定规则 | 最终状态与安全保证 |
| --- | --- | --- | --- |
| 重复命令重发 | 同一 `command_id` 再次抵达服务端 | 核对载荷摘要一致后直接返回既有回执；摘要冲突则拒收报错 | 外部工具零重复调用，工单唯一 |
| 重复事件投递 | 到达序号不大于 `last_sequence` 或 `(producer, event_id)` 已见 | 客户端按 `(producer, event_id)` 幂等丢弃并递增重复忽略计数 | 本地物化状态不变，且不同生产者同号事件不误吞 |
| 序号缺口 | 到达序号大于 `last_sequence + 1` | 禁止跳跃应用；先暂存至 `buffer`，立即向权威服务端请求补传 | 补齐缺失序号后按严格顺序排出缓冲 |
| 乱序到达 | 靠后序号先于前序事件抵达 | 自动进入缺口缓冲，待前序补齐后依序连续归约 | 消除乱序引发的虚假状态机异常 |
| 过期快照覆盖 | 待载入快照序号小于当前状态序号 | 拒绝向低水位倒退；若快照水位不低于当前值，载入后强制拉取尾事件 | 消除界面时间倒流诱发重复提交的风险 |
| 历史模式升级 | 补传或重放流中包含 `event-v1` 记录 | 读取入口经确定性升级器无损转为 `event-v2` 并保留原始日志 | 跨版本快照与新尾事件一致收敛 |

### 23.4.2 快照间隔、存储写放大与恢复延迟的权衡

快照并非越密越好。假设一条会话累计产生 $N$ 条事件，平均单条事件大小为 $b_e$，平均单份序列化快照大小为 $b_s$，加载一份快照耗时 $t_s$，单条事件执行读时升级与归约耗时 $t_r$。若按固定步长每隔 $K$ 条事件生成一份快照（$1 \le K \le N$），且历史快照全量保留，则累计存储占用、最坏情况恢复时间与均匀故障分布下的期望恢复时间近似满足：

$$
\mathrm{Bytes}(N, K) = N b_e + \left\lfloor \frac{N}{K} \right\rfloor b_s,
\qquad
T_{\mathrm{rec}}^{\max}(K) = t_s + (K - 1)\, t_r,
\qquad
\mathbb{E}[T_{\mathrm{rec}}(K)] \approx t_s + \frac{K - 1}{2}\, t_r.
\tag{23.4}
$$

式（23.4）揭示了两个互补的约束：缩短 $K$ 会线性降低尾部重放延迟，但快照写入量按 $1/K$ 增长；而当尾部重放时间 $(K-1)t_r$ 已经远小于快照读取本身耗时 $t_s$ 时，继续加密快照几乎不再缩短恢复延迟，反而显著放大写入 I/O。即便在线存储通过清理旧快照将常驻快照空间压缩到 $O(b_s)$，每条事件分摊的快照写放大仍与 $b_s / K$ 成正比。

**例23-2：长会话的快照间隔选型计算。** 设一条长程研究与审批会话最终产生 $N=1{,}000$ 条事件，平均每条事件 $b_e=1\,\mathrm{KB}$，每份物化状态快照 $b_s=40\,\mathrm{KB}$，读取并反序列化快照耗时 $t_s=12\,\mathrm{ms}$，单条事件升级加归约耗时 $t_r=0.4\,\mathrm{ms}$。比较三种配置：

- **不设快照（全量重放）**：存储仅为事件日志 $1{,}000\,\mathrm{KB}$，但每次冷恢复须重放全部 1,000 条事件，耗时 $1{,}000 \times 0.4 = 400\,\mathrm{ms}$。
- **高频快照（$K=5$）**：共产生 $\lfloor 1000/5 \rfloor = 200$ 份快照，累计快照写入量达 $8{,}000\,\mathrm{KB}$，总写入 $9{,}000\,\mathrm{KB}$（为事件日志的 9 倍）；最坏恢复时间为 $12 + 4 \times 0.4 = 13.6\,\mathrm{ms}$，期望约 $12.8\,\mathrm{ms}$，绝大部分耗时已落在 $t_s$ 上，高频落盘收益有限。
- **均衡快照（$K=50$）**：共产生 20 份快照，累计快照写入 $800\,\mathrm{KB}$，总写入 $1{,}800\,\mathrm{KB}$（仅为日志的 1.8 倍）；最坏恢复时间为 $12 + 49 \times 0.4 = 31.6\,\mathrm{ms}$，期望约 $21.8\,\mathrm{ms}$，相比全量重放降低超过一个数量级，且写放大可控。

在实际服务中，除按固定步长 $K$ 落盘外，通常还叠加**事件驱动检查点**：每当会话因 `approval_requested` 或 `session_paused` 进入长时挂起，或刚提交高价值外部副作用时，立即触发一次快照写入，使数小时后的恢复都能以接近 $t_s$ 的开销起步。

## 23.5 对照实验：重放一致性与故障恢复

### 23.5.1 实验设计与 20 种故障变体

第23.5节的重放与恢复对照实验在本地确定性环境中检验事件日志加快照方案的收敛性与副作用隔离效果。实验构造 3 条覆盖不同业务路径的完整会话：

1. `S23-01-standard`（标准建单）：5 条命令生成 6 条 `event-v2` 事件（写命令拆分为 `seq=3` 的 `tool_intent_recorded` 与 `seq=4` 的 `tool_effect_committed`），在序号 3 和 6 保存快照，最终完成并生成 1 条外部工单 `TK-1001`。
2. `S23-02-approval`（审批暂停与恢复）：7 条命令生成 8 条 `event-v2` 事件，在 `seq=3` 因 `approval_requested` 进入 `paused` 并写入检查点，`seq=4` 经审批恢复后在 `seq=5`—`6` 完成工单写入并保存快照，最终生成 1 条外部工单。
3. `S23-03-schema-upgrade`（跨版本升级）：5 条命令生成 6 条事件，前 4 条为 `event-v1`（缺少追踪字段且提交载荷使用 `ticket_ref`），后 2 条为 `event-v2`，用于检验读时模式升级与跨版本重放。

在此基础上，实验构造 `V23-01` 至 `V23-20` 共 20 种中断、重连与投递异常变体，并按循环顺序映射到上述 3 条基础会话（`S23-01-standard` 与 `S23-02-approval` 各 7 项，`S23-03-schema-upgrade` 6 项），故障类别汇总于表23-4。

<a id="tab-23-4"></a>

*表23-4　第23.5节重放与恢复对照实验的故障类别与覆盖变体*

| 故障类别 | 变体编号与测试场景 | 重点检验的机制 |
| --- | --- | --- |
| 正常投递与冷重启 | `V23-01`（顺序投递）、`V23-11`（审批暂停期重连）、`V23-17`（全量冷重启） | 基础全序归约与暂停检查点恢复 |
| 重复与迟到写命令 | `V23-02`（写后断连重发）、`V23-03`（同一写命令重复 3 次）、`V23-19`（双次抖动重连）、`V23-13`（终态后迟到写命令） | 服务端命令幂等账本与终态写守卫 |
| 缺口、乱序与重复风暴 | `V23-04`（丢 `seq=2`）、`V23-05`（丢 `seq=4`）、`V23-06`（尾事件倒序）、`V23-07`（相邻事件互换）、`V23-10`（全事件双倍风暴）、`V23-16`（快照后缺口加重复） | 客户端缺口检测、乱序缓冲、权威补传与事件去重 |
| 旧快照恢复与防倒退 | `V23-08`（由 `seq=3` 快照恢复）、`V23-09`（终态后旧快照覆写尝试）、`V23-18`（旧版本快照冷重启）、`V23-20`（审批会话快照加尾重放） | 快照水位单调守卫与尾部增量追齐 |
| 生命周期与跨版本边界 | `V23-12`（跨版本全量重放）、`V23-14`（提交后取消不撤销事实）、`V23-15`（终态复活非法跃迁） | 读时模式升级、取消语义与显式状态机禁止表 |

实验将本章实现的 `events_plus_snapshots` 方案与实际执行的 `chat_text_only` 基线（`NaiveChatTextBaseline`，无命令幂等账本、无权威序号与缺口补传、无快照水位守卫、无 `event-v1` 读时升级、无终态状态机保护）并排对照。对于 `events_plus_snapshots`，每个变体都端到端执行权威服务端、确定性归约器、模式升级器与客户端协调器，并检查四项独立验收条件：客户端协调终态、权威服务端终态、从零全量重放终态以及从首个快照（`seq=3`）加尾重放终态在核心状态字段（不含 `schema_migrations` 统计项）上完全一致；外部工单账本中重复副作用数为 0；非法状态迁移与终态后迟到写命令被明确拦截；历史 `event-v1` 记录在不修改原始日志的前提下无损收敛。`chat_text_only` 则在同一组 20 项故障流上实际运行，统计其最终核心状态与权威真值的一致数以及真实产生的重复工单数。

### 23.5.2 结果：状态一致率与副作用零重复

表23-5汇总了 20 项故障变体的对照测量结果。

<a id="tab-23-5"></a>

*表23-5　20 种中断、重连与投递变体的重放对照测量结果*

| 评价维度 | `chat_text_only`（仅存聊天文本基线） | `events_plus_snapshots`（本章方案） | 机制解释 |
| --- | ---: | ---: | --- |
| 终态一致变体数（共 20 项） | 3 / 20 (15%) | 20 / 20 (100%) | 文本历史缺少单调序号、缺口补传、读时升级与快照水位 |
| 重复外部副作用统计 | 6 次（4 项变体受影响） | 0 次（全部 20 项均为 1 笔工单） | 命令幂等账本与终态写守卫拦截重复提交 |
| 序号缺口与乱序修复（5 项） | 0 / 5 | 5 / 5（均检出缺口并收敛） | 缺口暂存缓冲并向权威服务端拉取补传 |
| 重复事件风暴过滤（`V23-10`） | 不支持 | 过滤 6 条重复投递，终态不变 | 按 `(producer, event_id)` 与 `last_sequence` 幂等丢弃 |
| 旧快照追齐与倒退拦截（4 项） | 不支持 | 4 / 4 协调成功（含 `V23-09` 防覆写） | 快照水位守卫拒绝回退并拉取尾事件 |
| 跨版本 `v1` 至 `v2` 重放（6 项） | 不支持 | 6 / 6 一致收敛（每项升级 4 条事件） | 读时模式升级器隔离载荷字段差异 |
| 终态复活拦截（`V23-15`） | 无守卫 | 抛出 `StateTransitionError` 拦截 | 显式状态机终态封闭域 |

实验数据从三个具体路径揭示了协议各层的作用机制。第一，在 5 项缺口与乱序变体（`V23-04`—`V23-07` 与 `V23-16`）中，客户端均准确检出 `gaps_detected = 1`，并在补传追齐后将随后迟到的重复推送帧安全丢弃（例如 `V23-04`、`V23-05`、`V23-07` 各自过滤 3 条、`V23-06` 过滤 4 条、`V23-16` 过滤 1 条已应用事件），而全事件双倍投递风暴 `V23-10` 则过滤了全部 6 条重复事件。这说明缺口补传与事件幂等去重必须配合使用：一旦客户端通过权威补传追齐到最新序号，传输层滞留的旧帧必然变为重复事件，由去重规则无痛吸收。

第二，三类边界变体清晰验证了业务语义守卫的价值。在 `V23-14`（提交后取消）中，工单 `TK-1001` 落盘后会话收到取消命令，最终状态严格落入 `cancelled`（8 条事件），同时 `committed_effects` 仍完整保留 `TK-1001` 证据，外部副作用计数为 1——这与[第22章](ch22_orchestration_runtime.md)表22-3的原则一致：取消负责停止后续动作，绝不能伪造“已提交写入从未发生”的假象。在 `V23-13` 中，会话达到 `completed` 后抵达的延迟写命令 `cmd-late-99` 被直接返回 `terminal_session` 拒收；在 `V23-15` 中，强行向已完结会话注入 `turn_started` 事件被显式状态机抛出 `StateTransitionError` 拦截。

第三，实际执行的对照基线 `chat_text_only` 仅在无故障顺序投递（`V23-01`）、顺序投递的提交后取消（`V23-14`）与干净的全量冷重启（`V23-17`）三项场景下保持核心状态一致（3/20，15%），并在 4 项写命令重发或终态后迟到写入场景（`V23-02`、`V23-03`、`V23-13`、`V23-19`）中真实产生 6 次重复外部工单写入（其中 `V23-03` 的三次重发直接产生 3 张多余工单，`V23-02`/`V23-13`/`V23-19` 各产生 1 张）。

### 23.5.3 实验范围与未覆盖的分布式边界

严谨解读表23-5需要同时说明本次对照实验的适用边界与未验证环节：

1. **基线模型性质**：`chat_text_only` 虽已在全部 20 项变体上真实执行，但仍属离线确定性教学基线，并未接入真实大语言模型或具体业务数据库，因此 3/20 与 6 次重复副作用反映的是架构机制缺失带来的结构性风险，不能直接外推为特定线上系统的事故概率。
2. **变体与基础会话的循环映射**：20 项变体按循环序号配对 3 条基础会话，因此 `event-v1` 至 `event-v2` 的读时升级与混合版本恢复完整验证于全部 6 项 `S23-03-schema-upgrade` 变体（`V23-03`、`V23-06`、`V23-09`、`V23-12`、`V23-15`、`V23-18`，每项升级 4 条旧版本事件，其中 `V23-18` 验证旧快照加新尾事件重放）；而 `V23-20` 依循环索引配对在全 `event-v2` 的审批会话上，实际验证的是审批会话的快照加尾重放（`stale_snapshots_reconciled = 1`，迁移计数为 0）。
3. **写中崩溃窗口与同键异载荷**：本次对照实验中的外部工单系统由进程内账本模拟，服务端幂等表按 `command_id` 索引；实验未注入“远端工单已创建、本地 `tool_effect_committed` 落盘前进程崩溃”的半提交故障，也未在 20 项变体中单独测试同键异载荷篡改。前者需要结合外部接口幂等键与启动时反查核对（见[第12章](../part3/ch12_action_execution.md)与[第22章](ch22_orchestration_runtime.md)），后者则应按式（23.2）与代码清单23-1在入口层强制校验载荷摘要。
4. **单权威内存日志的分布式局限**：实验运行于单进程、单一权威日志与同步补传通道之上，未覆盖磁盘写前日志（WAL）刷盘故障、多数据中心主从复制延迟引起的陈旧读、超长历史流的冷热归档分层，以及隐私合规删除场景下不可变事件日志与加密粉碎的协同。相关跨进程存储与删除合规问题分别在[第15章](../part4/ch15_long_term_memory.md)、[第29章](../part7/ch29_security_safety_alignment.md)、[第36章](../part9/ch36_reference_implementation.md)与[第38章](../part9/ch38_regression_fault_injection.md)进一步讨论。

## 23.6 将会话状态机与事件日志用于实际服务

### 23.6.1 根据会话寿命与审计要求选择持久化模式

把本章协议引入实际服务时，不需要对所有场景一概部署最重的分布式事件平台。架构选型应首先回答三个问题：会话是否跨越进程重启与数小时人工等待，业务是否包含不可逆的外部写操作，以及合规或回归评测是否要求按完整时间线重放。表23-6比较了五种常见持久化模式及其适用条件。

<a id="tab-23-6"></a>

*表23-6　会话持久化与检查点模式及其适用条件*

| 持久化模式 | 适合的会话工作负载 | 核心机制与必须承担的代价 |
| --- | --- | --- |
| 内存状态 + 对话历史缓存 | 秒级只读问答，允许刷新页面后重新计算 | 实现最简，但进程重启丢失进度，不适合携带外部写入 |
| 关系型当前状态表 + 幂等回执表 | 单步或浅层工具写入、无须完整时间线回放 | 借助行锁与唯一索引防重复提交，但难以审计历史中间态与重演回归 |
| 关系型追加事件表 + 周期快照 | 中小规模长会话、人工审批暂停、需要强审计回放 | 对 `(session_id, sequence)` 建唯一主键，回执与事件同事务提交；需维护快照清理与模式升级 |
| 持久化工作流或检查点引擎 | 复杂多分支编排、跨天审批与定时器唤醒 | 如 Temporal 确定性历史重放[2](#ref-23-2)或 LangGraph 线程检查点[3](#ref-23-3)；需遵守引擎确定性与版本路由约束 |
| 分区日志流 + 独立物化投影 | 高吞吐多租户、多读视图与长期冷热归档 | 读写解耦扩展性强，但引入最终一致读延迟、跨区复制与归档索引运维成本 |

对于多数企业级智能体服务，“关系型追加事件表 + 周期快照”是最稳健的起步模式。落地时有三条关键数据库纪律：第一，在事件表上建立 `(session_id, sequence)` 唯一约束，借数据库原子冲突检测防止双写分叉，并配合[第22章](ch22_orchestration_runtime.md)的执行代次拒绝旧工作者写入；第二，将 `(session_id, command_id, payload_digest, receipt)` 幂等回执表与事件追加放在同一个本地事务中提交，避免出现“事件已写但回执丢了”的裂口；第三，当隐私法规要求删除特定用户数据时，可采用**加密粉碎**（crypto-shredding）策略——将含个人敏感信息的载荷字段用主体专属密钥加密后写入不可变事件，删除请求到来时销毁对应密钥，从而在不破坏事件序号连续性与结构审计链的前提下使敏感数据不可恢复（安全与删除传播边界见[第15章](../part4/ch15_long_term_memory.md)与[第29章](../part7/ch29_security_safety_alignment.md)）。

从全书系统集成视角看，本章事件与状态机协议在[附录C](../appendix_c_schemas.md)中形成中枢交接：向上承接[第3章](../part1/ch03_agent_architecture.md)的 `Event` 语义、[第14章](../part4/ch14_state_working_memory_context.md)的业务状态字段以及[第19章](../part5/ch19_multi_agent_communication.md)的多智能体消息关联；向下为[第22章](ch22_orchestration_runtime.md)提供持久化状态契约，为[第24章](ch24_streaming_interrupts.md)界定 `session_id` 与 `turn_id` 作用域，并在[第36章](../part9/ch36_reference_implementation.md)的跨进程参考实现与[第38章](../part9/ch38_regression_fault_injection.md)的轨迹回放回归测试中落地检验。

### 23.6.2 从可靠性目标反推恢复验证场景

上线前的验收不应只测“网络畅通时能跑通”，而应把每一项状态一致性承诺映射为可独立施压的故障输入与核对指标。表23-7给出了五类基础验证场景。

<a id="tab-23-7"></a>

*表23-7　会话可靠性目标、设计手段与验证输入*

| 服务可靠性目标 | 核心设计手段 | 应施加的故障输入 | 主要核对观察量 |
| --- | --- | --- | --- |
| 断连重发零重复外部写入 | 服务端 `command_id` 幂等账本与外部 `operation_id` 核对 | 写提交后丢弃回执，客户端连续重发 2—3 次同一命令 | 外部服务真实记录数、服务端去重计数与原回执一致性 |
| 防止客户端误用幂等键静默错写 | 式（23.2）的同键异载荷摘要校验 | 复用已提交的 `command_id` 但修改关键业务参数重发 | 冲突拒绝错误码、外部记录未变更与审计告警记录 |
| 缺口与乱序到达下客户端收敛 | 单调序号推进、有界乱序缓冲与权威补传 | 丢弃中间序号、反转尾部事件顺序、双倍重放推送流 | `gaps_detected`、`duplicates_ignored` 及终态状态摘要 |
| 崩溃重启与模式升级后无副作用恢复 | 读时模式升级、确定性归约与快照加尾重放 | 以旧版本快照冷重启并追齐新版本尾事件，监控工具桩 | 外部工具二次调用数为 0、快照重放与全量重放核心状态字段一致 |
| 终态封闭与取消后事实留存 | 显式状态机禁止迁移表与两阶段写事件 | 在 `tool_effect_committed` 后取消；在 `completed` 后注入新写命令或重启事件 | 终态准确为 `cancelled` 且保留工单凭证；非法跃迁与迟到写均被拒收 |

在持续集成中，每当事件载荷发生版本升级，都应把历史版本的真实脱敏轨迹纳入回归集，同时校验“全量重放”与“各快照水位增量重放”结果一致，防止某次代码修改悄悄打破式（23.1）的等价不变式。

### 23.6.3 从运行信号定位状态不一致故障

当线上出现界面卡滞、重复工单或恢复报错时，仅有接口 HTTP 状态码往往不足以区分根因。服务可观测日志应持续关联 `session_id`、`turn_id`、`command_id`、`sequence` 与 `schema_version` 五类维度，并按表23-8的信号组合逐层排查。

<a id="tab-23-8"></a>

*表23-8　会话状态异常的常见运行信号及定位路径*

| 观察到的运行信号组合 | 需要优先验证的根因假设 | 应进一步采集的证据 |
| --- | --- | --- |
| 外部系统出现重复工单，但事件日志仅记录 1 条 `tool_effect_committed` | 写中崩溃窗口重试未先按 `operation_id` 反查，或客户端重发时生成了新的 `command_id` | 外部工单创建时间、客户端请求 `command_id` 列表与 `pending_intents` 遗留记录 |
| 入口频繁出现幂等冲突报错（同键异载荷） | 前端重试逻辑未在用户编辑参数后刷新 `command_id`，或代理层缓存误复用请求头 | 冲突前后的载荷摘要、请求来源版本与界面交互操作日志 |
| 客户端缺口补传率飙升且乱序缓冲频繁触顶 | 服务端多副本读延迟导致推送落后于主库，或推送通道分区路由失衡 | 主从复制延迟、事件推送顺序、缺口补传区间长度与快照重载次数 |
| 离线校验发现快照增量重放与全量重放状态摘要不一致 | 归约器意外引入非确定性操作（时钟、随机数、无序迭代），或快照序列化遗漏字段 | 逐序号比对分歧点 `sequence`、触发事件载荷及对应代码版本 |
| 审批挂起数小时后恢复报 `StateTransitionError` 或版本不支持 | 暂停期间服务滚动升级变更了状态机迁移表或移除了旧版读时升级路径 | 挂起快照的 `schema_version`、部署发布记录与事件流中的版本切换边界 |

表23-8中的各项解释均须结合具体事件轨迹核实，避免凭单一指标盲目扩容或重置会话。把排障落到“命令入口、事件定序、归约逻辑、外部核对”四个明确层次，才能保证修复措施不破坏既有审计证据。

## 本章小结

长时交互智能体的状态可靠性来自严格的职责分离：以显式状态机和终态不可逆守卫约束生命周期边界，以权威单调序号的追加式事件日志作为唯一事实源，将待审命令、既成事件、物化视图与派生快照彻底区分。借助无外部 I/O 的确定性归约器、同键异载荷命令幂等校验以及读时模式升级器，系统能够在断连重发、进程重启与跨版本演进中同时守住终态一致与外部副作用零重复两条底线。

在客户端与服务化落地层面，单调水位守卫与缺口缓冲使非可靠传输收敛到服务端权威状态，固定步长与关键节点相结合的快照策略则平衡了存储写放大与恢复延迟。第23.5节的对照实验在单权威日志范围内验证了 20 种中断与投递异常下的确定性收敛，同时也明确了写中崩溃窗口、跨区复制延迟与合规删除等需要在生产存储层补齐的边界。下一章[第24章](ch24_streaming_interrupts.md)将视角从跨轮次持久化转向单个交互轮次内部，讨论流式令牌输出、代次失效与实时用户打断的工程控制。

## 参考文献

<a id="ref-23-1"></a>

[1] Fowler M. *Event Sourcing*. martinfowler.com, Dec 2005: [https://martinfowler.com/eaaDev/EventSourcing.html](https://martinfowler.com/eaaDev/EventSourcing.html)（核验：2026-11-27）。事件溯源、状态重放与快照重建的基础理论来源。

<a id="ref-23-2"></a>

[2] Temporal Technologies. *Deterministic Constraints and Event History Replay*. Temporal Documentation: [https://docs.temporal.io/workflow-definition](https://docs.temporal.io/workflow-definition)（核验：2026-11-27）。确定性重放约束与将非确定性副作用隔离在 Activity 中的工业实践。

<a id="ref-23-3"></a>

[3] LangChain / LangGraph. *Persistence, Checkpointers, and Threads (`thread_id`)*. Documentation: [https://langchain-ai.github.io/langgraph/concepts/persistence/](https://langchain-ai.github.io/langgraph/concepts/persistence/)（核验：2026-11-27）。用于对照超步检查点快照与基于事件的回放模型差异。

<a id="ref-23-4"></a>

[4] Anthropic. *Effective harnesses for long-running agents*. Anthropic Engineering Blog, Nov 2025: [https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)（核验：2026-11-27）。阐述跨会话结构化 JSON 状态工件相对于非结构化文本历史在防状态漂移上的优势。

<a id="ref-23-5"></a>

[5] DeepSeek-AI. *DeepSeek Harness (`dsh`)*. GitHub Repository: [https://github.com/deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)（核验：2026-11-27）。参考其会话事件日志与推理核心解耦的插件化组织方式。

<a id="ref-23-6"></a>

[6] Cloud Native Computing Foundation (CNCF). *CloudEvents Specification v1.0.2*. [https://cloudevents.io/](https://cloudevents.io/)（核验：2026-11-28）。参考 `(source, id)` 唯一标识命名空间与重投递去重约定。

<a id="ref-23-7"></a>

[7] JSON Schema Specification Draft 2020-12: [https://json-schema.org/draft/2020-12/schema](https://json-schema.org/draft/2020-12/schema)（核验：2026-11-27）。用于规范本章会话事件的结构与字段校验。

<a id="ref-23-8"></a>

[8] Young G. *Versioning in an Event Sourced System*. Leanpub, 2017. 事件溯源系统中不可变日志与读时 Upcaster 模式演进的经典实践。
