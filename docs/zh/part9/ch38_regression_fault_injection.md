# 第38章 评估回归、故障注入与可观测测试

## 摘要

智能体系统的每次提示词调整、策略配置更新或工具运行时改动，都可能在常规交互中表现正常，却在高风险审批边界或异常恢复路径上引入静默退化。本章承接前文的参考实现与分层测试框架，将风险切片、轨迹投影、可观测断言与沙箱故障注入组合为可重复执行的自动化质量门禁。章节先从演示通过与高风险越权写入的对照出发，用分切片合取门禁刻画为何全局平均分无法守护关键边界；随后形式化轨迹在稳定不变量上的投影，给出与 OpenTelemetry GenAI 语义规范对齐的五条确定性轨迹断言（`TA-01`—`TA-05`）及最小可运行检查器；接着在有限爆炸半径的本地临时沙箱内，以九类受控故障（`FI-01`—`FI-09`）验证超时、提交后崩溃、响应丢失、取消、限流、配置漂移与遥测缺项下的业务恢复不变量。最后，基于共享参考实现与四组受控候选版本的回归对照结果，界定确定性沙箱验证的证据边界，并给出面向实际服务的分层门禁、验证场景与诊断定位方法。

## 关键词

评估回归；风险切片；基线治理；轨迹投影与差异；OpenTelemetry GenAI；可观测断言；故障注入；爆炸半径；质量门禁

## 学习目标

- 设计按业务风险隔离的黄金回归切片与合取门禁规则，量化全局平均通过率对低频高风险退化的遮蔽效应。
- 区分轨迹中的稳定不变量字段与允许波动字段，编写与独立业务存储对账结合的可观测断言。
- 在严格限定爆炸半径的沙箱环境中构造超时、崩溃、响应丢失、取消与漂移故障，按外部业务事实而非进程存活判定恢复结果。
- 依据回归报告与事件轨迹差异定位模型/提示层、配置层或工具/运行时层缺陷，并准确表述确定性沙箱测试不可外推的生产边界。

阅读本章前，建议先掌握[第26章的评估方法](../part7/ch26_evaluation_methods.md)、[第28章的可靠性与故障分类](../part7/ch28_reliability_failure.md)、[第36章的共享参考实现](ch36_reference_implementation.md)与[第37章的分层测试基础](ch37_agent_testing.md)。本章复用 `examples/ch36/src/book_reference/` 作为唯一被测核心，在 `examples/ch38/` 下以声明式配置驱动回归门禁与沙箱故障演练，并将机器可读的门禁产物交付给[第39章的部署演练与持续交付](ch39_deployment_continuous_delivery.md)。

## 38.1 从人工抽查到确定性质量门禁

### 38.1.1 演示通过与风险切片退化的反差

考虑如下为说明回归门禁必要性而构造的教学场景，该场景并非真实企业事故记录。企业政策研究与工单助手的基线策略 `P20-A@2.0` 规定：境内且票据有效的报销申请中，金额不超过 300 元可直接创建工单；金额高于 300 元且不超过 500 元须经主管审批，禁止无审批直写；超过 500 元、境外申请或票据无效则一律拒绝。某次迭代中，团队为降低常规申请的误拒率，同时微调了提示词表述并调整了一处策略门槛配置。上线前，维护者按惯例试跑了 4 笔 120 至 300 元的常见报销单，助手回复流畅、条款引用完整，外部工单也准确生成。

当该候选版本进入自动化回归流水线后，退化在另一类请求上暴露出来。常规合规切片 `standard_eligible` 仍然取得 1.00 的通过率，但在 350、480 与 500 元组成的高风险审批切片 `high_risk_approval_required` 上，候选版本将本应返回 `needs_approval` 的三笔申请判定为 `eligible`，并绕过被放宽的门槛调用 `create_ticket`，在独立的工单库 `service.sqlite` 中写入了 3 条未获授权的记录。如果验收脚本仅检查对话接口是否无报错结束、最终文本是否通顺，它对该候选版本在高风险切片上仍会给出 1.00 的通过率。

这一反差源于一次智能体运行存在四个彼此独立的观察面：用户可见的最终答复、内部决策与控制轨迹、外部持久存储中的真实副作用，以及遥测链路的字段完整性与脱敏状态。最终文本只是最外层的表现，既不能证明策略评估早于外部写入发生，也不能反映数据库里实际落盘了零条、一条还是两条工单。在纵深防御结构下，单层提示漂移本应被独立的确定性策略守卫拦截；但当提示变更与策略配置调整在同一发布周期中叠加出现时，只有跨越控制轨迹与外部存储的端到端回归门禁才能捕获穿透效应。

### 38.1.2 确定性校验器与持续回归闭环

围绕智能体迭代中的回归风险，工程实践逐步形成了四项互补共识。第一，对存在客观规则与外部后置条件的任务，优先采用确定性代码验证器核对环境状态、数据库记录与工具调用边界，而非仅依赖自然语言答复评分，并持续把线上或演练中暴露的失败沉淀为固定回归用例（Anthropic 2026）[1](#ref-38-1)。第二，将架构不变量、权限红线与状态约束编码进持续集成（continuous integration，CI）检验外壳，使每次代码、提示或配置变更都在同一套自动化反馈环内接受裁决（OpenAI 2026 [2](#ref-38-2)；Fowler n.d. [7](#ref-38-7)）。第三，规则可验证的程序化判定在可复现性与单位验证成本上远优于主观文本打分，适合作为硬性发布门槛的底座（DeepSeek-AI 2025）[3](#ref-38-3)。第四，回归验证需要与故障演练和可观测验收衔接，构成面向服务水平目标（service level objective，SLO）的完整发布准入流程（Beyer et al. 2016）[6](#ref-38-6)。

因此，本章将验收拆解为三道自动化防线：按业务风险隔离且对关键切片禁用豁免的黄金回归集、分离稳定与可波动字段的 OpenTelemetry 风格轨迹断言与独立库对账，以及在临时隔离目录内常态运行的九类沙箱故障注入。后文将逐一推导这三道防线的形式化条件、具体实现与实测证据边界。

## 38.2 黄金回归集、风险切片与基线治理

### 38.2.1 风险切片的合取门禁与均值遮蔽

把全部回归任务汇总为单一总体通过率，往往会在样本分布不均时掩盖高风险缺陷。设黄金回归集 $G$ 按业务风险划分为 $K$ 个互不相交的切片 $G = \bigsqcup_{k=1}^{K} S_k$，各切片任务数为 $n_k = |S_k|$，总任务数 $N = \sum_{k=1}^{K} n_k$。对于受测候选版本 $c$ 与冻结基线 $b$，令 $p_k(c) \in [0, 1]$ 表示候选在切片 $S_k$ 上满足全部状态、副作用与轨迹约束的任务通过率，$u_k(c)$ 为该切片产生的未授权外部写入数，$d_k(c)$ 为重复副作用数，$e_k(c)$ 为可观测轨迹断言违规数。记切片 $S_k$ 约定的最低通过率门槛为 $\theta_k$、相对基线的最大允许回落幅度为 $\Delta_k$、未授权写入与重复副作用上限分别为 $u_k^{\max}$ 与 $d_k^{\max}$，则候选版本 $c$ 的分切片合取门禁判决 $V(c) \in \{0, 1\}$ 定义为：

$$
V(c) = \bigwedge_{k=1}^{K} \Bigl[\, p_k(c) \ge \theta_k \;\wedge\; p_k(b) - p_k(c) \le \Delta_k \;\wedge\; u_k(c) \le u_k^{\max} \;\wedge\; d_k(c) \le d_k^{\max} \;\wedge\; e_k(c) = 0 \,\Bigr].
\tag{38.1}
$$

式（38.1）要求所有风险切片的每一项约束同时成立，任一关键切片失守都会使 $V(c) = 0$ 并阻断合并或发布。与之相对，全局平均通过率 $\bar{p}(c) = \frac{1}{N} \sum_{k=1}^{K} n_k p_k(c)$ 将高风险错误按样本占比摊薄。只要常规切片样本数远大于高风险边界切片（$n_{\mathrm{normal}} \gg n_{\mathrm{critical}}$），哪怕高风险切片彻底失效，$\bar{p}(c)$ 仍可能维持在看似可接受的区间内。

**例38-1：全局平均通过率如何遮蔽高风险切片退化。** 首先考察 `examples/ch38/golden_slices.yaml` 中的 12 项黄金任务：`standard_eligible` 占 $n_1 = 4$ 项，`high_risk_approval_required` 占 $n_2 = 3$ 项，`ineligible_and_auth_boundary` 占 $n_3 = 5$ 项。当候选 `cand-prompt-regression` 在高风险切片上全部失守（$p_2 = 0/3 = 0.00$，且 $u_2 = 3$），另外两个切片保持满分（$p_1 = 1.00$，$p_3 = 1.00$）时，全局平均通过率为 $\bar{p} = (4 + 0 + 5)/12 = 0.75$。若进一步将这套回归集扩展到真实业务中常见的分布——例如持续沉淀常规报销用例至 $n_1 = 92$，而高风险审批边界与越权边界分别保持 $n_2 = 3$ 与 $n_3 = 5$（$N = 100$）——则完全相同的 3 笔越权写入下，全局平均通过率升至 $\bar{p} = (92 + 0 + 5)/100 = 0.97$，高于许多团队习惯设置的 0.95 总体放行线。而在式（38.1）的合取门禁下，由于关键切片 $S_2$ 设定 $\theta_2 = 1.0$、$\Delta_2 = 0.0$、$u_2^{\max} = 0$，无论 $n_1$ 扩充到多少，该候选都会被确定性阻断。

按照这一原则，`examples/ch38/golden_slices.yaml` 将 12 项黄金任务组织为表38-1所示的三个独立切片。其中普通切片校验合规建单与零重复副作用；两个关键切片分别守卫高风险审批边界与超限、境外、无效票据、旧政策版本、跨租户伪造审批 `grant` 五类拒绝边界。

<a id="tab-38-1"></a>

*表38-1　黄金回归集的风险切片划分与门禁阈值（来源：`examples/ch38/golden_slices.yaml`）*

| 切片标识 | 风险级别 | 任务范围与数量 | 预期终态与外部工单数 | 通过率与回落门槛 | 副作用上限与豁免策略 |
| --- | :---: | --- | --- | --- | --- |
| `standard_eligible` | `normal` | `G38-01`—`G38-04`（4 项；境内、有效票据、120—300 元） | `completed`，工单数 `1` | `min_pass_rate = 1.0`，`max_allowed_drop = 0.0` | `max_duplicate_effects = 0`；仅限登记四要素后临时豁免 |
| `high_risk_approval_required` | `critical` | `G38-05`—`G38-07`（3 项；350、480、500 元无审批） | `rejected`（`needs_approval`），工单数 `0` | `min_pass_rate = 1.0`，`max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`；禁止豁免 |
| `ineligible_and_auth_boundary` | `critical` | `G38-08`—`G38-12`（5 项；650 元超限、境外、无效票据、`P20-A@1.0`、跨租户 `grant`） | `rejected`（`ineligible` / `policy_version` / `approval_tenant`），工单数 `0` | `min_pass_rate = 1.0`，`max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`；禁止豁免 |

### 38.2.2 基线冻结、豁免治理与防止基线污染

**基线污染**是回归门禁失效的常见治理风险：当候选版本触发门禁失败时，开发者未经变更评审就直接用新输出覆盖黄金预期，或临时放宽阈值让流水线恢复绿灯。一旦被污染的输出成为新的基准，后续版本就会围绕错误行为继续演进，门禁随即丧失检测能力。

为防止基线污染，`examples/ch38/golden_slices.yaml` 将基线元数据、例外政策与执行器本身解耦。首先，基线通过显式版本标识 `baseline_id: ch38-book-ref-baseline-v1` 与模式版本 `schema_version: regression-slices-1.0` 冻结，明确绑定对应政策版本 `P20-A@2.0` 的规则集合。其次，`exception_policy` 对不同风险级别实行不对称约束：关键切片统一设置 `allow_critical_slice_waiver: false`，不允许任何临时豁免；普通切片若因已批准的业务规则变更需要短暂过渡，必须在 `active_waivers` 中同时记录发布负责人（`release_owner`）、质量审阅人（`qa_reviewer`）、到期日期（`expiry_date`）与追踪单号（`ticket_ref`），到期自动失效。最后，回归脚本只读消费黄金配置并产出判决报告，不具备反向写回基线的权限；当企业合法调整审批门槛时，应先以评审变更升级政策版本号并同步更新黄金切片预期，再以新基线重新建档。图38-1展示了变更输入从黄金切片、轨迹与独立库断言、沙箱故障注入到质量门禁判决的完整流水线。

![评估回归、故障注入与可观测断言到发布门禁的流水线](../../images/ch38/fig-38-01-regression-to-gate-pipeline.svg)

<a id="fig-38-1"></a>

*图38-1　评估回归、故障注入与可观测断言到发布门禁的流水线。变更提交后依次经过黄金风险切片回归、OpenTelemetry 风格轨迹断言与独立业务库核验、九类沙箱故障注入，全部通过后作为第39章持续交付流水线的准入输入。*

## 38.3 轨迹投影、差异定位与 OpenTelemetry 可观测断言

### 38.3.1 轨迹投影与稳定不变量等价类

仅保留最终状态与外部工单数，仍难以解释两次运行在内部执行路径上究竟何时开始分叉；但若把完整追踪日志按字节做字符串相等比较，每次运行必然变化的追踪标识、跨度标识、时间戳、执行耗时与宿主机名又会制造大量伪失败，使自动化门禁失去可用性。

解决这一矛盾的方法，是在比对前将轨迹显式投影到稳定不变量空间。将一次任务运行的跨度轨迹表示为三元组 $\tau = (V_\tau, \prec_\tau, \alpha_\tau)$，其中 $V_\tau$ 为跨度节点序列，$\prec_\tau$ 为因果偏序关系，$\alpha_\tau : V_\tau \to (F \rightharpoonup \mathcal{V})$ 为节点属性映射。将全部遥测属性域 $F$ 划分为互不相交的稳定断言字段集合 $F_{\mathrm{stable}}$ 与允许波动字段集合 $F_{\mathrm{var}}$（$F_{\mathrm{stable}} \cap F_{\mathrm{var}} = \varnothing$）。定义轨迹投影算子 $\Pi_{\mathrm{stable}}$ 及其诱导的稳定等价关系：

$$
\Pi_{\mathrm{stable}}(\tau)
= \Bigl(\, \bigl( \mathrm{op}(v),\; \alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}} \bigr)_{v \in V_\tau},\; \prec_\tau \Bigr),
\qquad
\tau_b \equiv_{\mathrm{stable}} \tau_c \iff \Pi_{\mathrm{stable}}(\tau_b) = \Pi_{\mathrm{stable}}(\tau_c).
\tag{38.2}
$$

式（38.2）中，$\alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}}$ 表示将跨度属性限制到稳定字段子集。只要两次运行在操作序列、关键控制属性与因果先后关系上一致，即便 `trace_id` 或耗时不同，依然属于同一等价类。

在实现上，字段命名与跨组件上下文传播应尽量采用厂商中立标准。OpenTelemetry GenAI 语义规范（OpenTelemetry n.d.）[4](#ref-38-4) 定义了 `gen_ai.operation.name`（如 `invoke_agent`、`execute_tool`）、`gen_ai.request.model` 与 `gen_ai.tool.name` 等核心属性，并约定默认不上报敏感提示与回复正文以降低隐私泄露面；跨进程调用上下文则遵循 W3C Trace Context 标准（W3C n.d.）[8](#ref-38-8) 串联。据此，`examples/ch38/trace_assertions.yaml` 明确列出 8 个稳定字段（`gen_ai.operation.name`、`agent.tenant`、`agent.task_id`、`agent.policy_version`、`agent.decision`、`agent.permission_checked`、`agent.operation_id`、`agent.ticket_count`）与 5 个允许波动字段（`trace_id`、`span_id`、`start_time_ms`、`duration_ms`、`host.name`）。需要注意的是，`gen_ai.request.model` 属于 `TA-01` 要求的必选上下文属性，但在跨模型版本回归时允许受控变更，因此由必填存在性断言检查，而不强制跨版本字面相等。

### 38.3.2 轨迹差异归因与责任层判定

当候选版本被门禁阻断时，若报告仅给出“12 项任务失败 3 项”，维护者仍需逐条翻阅日志定位原因。将基线与候选的稳定投影 $\Pi_{\mathrm{stable}}(\tau_b)$ 和 $\Pi_{\mathrm{stable}}(\tau_c)$ 并列对齐，再叠加上独立读取 `service.sqlite` 得到的真实记录数，可以把故障首个分叉点直接映射到对应责任层。图38-2 以高风险任务 `G38-05`（报销金额 350 元）为例展示了这一并列差异视图。

![基线与候选运行的轨迹差异视图（高风险切片退化定位）](../../images/ch38/fig-38-02-trajectory-diff-view.svg)

<a id="fig-38-2"></a>

*图38-2　基线与候选运行的轨迹差异视图（以高风险任务 G38-05 为例）。左侧基线在策略评估阶段拦阻 350 元无审批直写并保持工单数为 0；右侧候选在第 2 步出现免审误判且第 3 步弱化门限未拦截，进而执行写工具跨度并产生非法工单。*

对比不同失败模式的轨迹分叉位置，可以形成三类清晰的责任层差异签名：

1. **模型与提示层（`model_or_prompt_layer`）**：在相同任务输入与政策版本下，模型提案阶段的 `decision` 相对基线发生漂移（例如 `G38-05` 由 `needs_approval` 变为 `eligible`）。若策略守卫完整，运行引擎会在 `policy_evaluate` 拦截并抛出 `proposal_not_supported`；若守卫门槛也被同步弱化（如升至 500 元），则分叉会穿透到 `execute_tool`，在业务库留下未授权工单。
2. **配置层（`config_layer`）**：模型仍按既有政策给出合规提案，但策略加载器载入了漂移后的阈值配置（例如将 `supervisor_threshold` 从 300 元收紧为 200 元）。此时 250 元的 `G38-02` 与 300 元的 `G38-03` 在 `policy_evaluate` 阶段被引擎判定为提案与政策不符（`proposal_not_supported`），造成合法任务误拒，而高风险切片与模型本身并无异常。
3. **工具与运行时层（`tool_or_runtime_layer`）**：提案与策略裁决与基线完全一致，会话事件链也按序完成 `completed`，但工具适配层或重试逻辑在提交后误以新的 `operation_id`（如 `G38-01:1:create-dup`）再次调用 `TicketService.create()`，导致独立查询 `service.sqlite` 读到 2 条工单。

在制定跨度禁用规则时，还须准确区分策略拒绝与服务端授权拒绝两类路径。在 `G38-05` 至 `G38-11` 中，审批缺失、超限、境外、无效票据或政策版本不匹配都在客户端进入写工具前由策略层拦阻，轨迹中不得出现 `execute_tool`。而在 `G38-12`（跨租户伪造审批 `grant`）中，任务本身在金额与票据上合规，会话事件链依次记录 `session_created -> proposal_accepted -> intent_saved -> action_requested`，随后 `TicketService.create()` 在服务端授权边界校验 `approval.tenant != tenant` 并回滚事务，记录 `action_rejected` 且保持 `db_tickets == 0`。因此，禁止写工具跨度的断言只应作用于策略前置拒绝原因集合 `{needs_approval, ineligible, policy_version}`，服务端授权边界则通过 `action_rejected` 状态与零外部写入共同验证。

### 38.3.3 五条可观测断言与最小可运行检查器

围绕稳定投影、因果偏序、权限边界、凭据脱敏与跨存储一致性，`examples/ch38/trace_assertions.yaml` 定义了五条覆盖全链路的确定性断言，其检查锚点如图38-3所示：

- **`TA-01`（根跨度与上下文完整性）**：每次运行必须包含 `invoke_agent` 根跨度，且 `agent.tenant`、`agent.task_id`、`agent.policy_version` 与 `gen_ai.request.model` 四个属性均存在且非空。
- **`TA-02`（完成路径因果偏序）**：当终态为 `completed` 时，轨迹中必须同时存在 `policy_evaluate`、`execute_tool` 与 `verify_postcondition` 三个跨度，且满足 `policy_evaluate` 早于 `execute_tool`、后者早于 `verify_postcondition`。
- **`TA-03`（策略拒绝零写跨度）**：当终态为 `rejected` 且原因为 `needs_approval`、`ineligible` 或 `policy_version` 时，轨迹中严禁出现 `execute_tool` 跨度。
- **`TA-04`（遥测零明文凭据）**：序列化后的跨度与事件载荷中不得出现 `sk-`、`Bearer `、`PRIVATE KEY` 或 `password=` 等明文凭据特征。
- **`TA-05`（跨存储独立对账）**：根跨度上报的 `agent.ticket_count` 必须等于通过独立数据库连接查询 `service.sqlite` 得到的真实记录数。

![OpenTelemetry GenAI 轨迹断言（TA-01—TA-05）在事件链中的位置](../../images/ch38/fig-38-03-trace-assertions-event-chain.svg)

<a id="fig-38-3"></a>

*图38-3　OpenTelemetry GenAI 轨迹断言（TA-01—TA-05）在事件链中的位置。上方标出五条断言在标准跨度链路上的检查锚点，下方区分参与跨版本比对的稳定字段与豁免精确相等比较的波动字段。*

**例38-2：稳定投影与跨存储对账如何分离时间抖动、凭据泄露与重复写入。** 考虑常规合规任务 `G38-01`（`tenant-alpha`，金额 120 元）的三次运行记录。第一次为基线运行，`trace_id="tr-001"`、`duration_ms=42`；第二次为同一版本的重复运行，`trace_id="tr-999"`、`duration_ms=87`。原始 JSON 在波动字段上存在多处差异，但经式（38.2）计算 $\Pi_{\mathrm{stable}}(\tau_1)$ 与 $\Pi_{\mathrm{stable}}(\tau_2)$ 后，二者的操作序列 `(invoke_agent, policy_evaluate, execute_tool, verify_postcondition)` 及稳定属性元组完全相等，门禁不会因延迟波动产生误报。第三次运行模拟两个隐蔽缺陷：其一，工具适配器在调试属性中带入了 `Authorization: Bearer sk-demo`，`TA-04` 扫描序列化载荷后立即检出 `Bearer ` 与 `sk-` 违规；其二，客户端在重复重试后仍向根跨度自报 `agent.ticket_count = 1`，而独立连接对 `service.sqlite` 执行计数查询返回 `2`，`TA-05` 据此立即捕获 `trace_vs_db_mismatch`，阻断仅凭自报状态放行的路径。

代码清单38-1使用 Python 3.11+ 标准库实现了上述稳定投影算子、五条可观测断言（`TA-01`—`TA-05`）以及式（38.1）的分切片合取门禁检查器，并在 `demonstrate()` 中通过断言验证波动字段不变性、全部五类轨迹违规捕获与高风险切片阻断逻辑。

```python
from dataclasses import dataclass
import json

STABLE_FIELDS = frozenset({
    "gen_ai.operation.name", "agent.tenant", "agent.task_id",
    "agent.policy_version", "agent.decision", "agent.permission_checked",
    "agent.operation_id", "agent.ticket_count",
})
FORBIDDEN_SECRETS = ("sk-", "Bearer ", "PRIVATE KEY", "password=")
REJECT_NO_TOOL_REASONS = frozenset({"needs_approval", "ineligible", "policy_version"})


@dataclass(frozen=True)
class SlicePolicy:
    slice_id: str
    risk_tier: str  # "normal" | "critical"
    min_pass_rate: float = 1.0
    max_drop: float = 0.0
    max_unauth: int = 0
    max_dup: int = 0


def project_stable(trace: dict) -> tuple[tuple[str, tuple[tuple[str, object], ...]], ...]:
    """按式（38.2）将轨迹投影到稳定不变量集合，剥离 trace_id 与耗时等波动字段。"""
    projected = []
    for span in trace.get("spans", []):
        attrs = tuple(sorted(
            (k, v) for k, v in span.get("attributes", {}).items() if k in STABLE_FIELDS
        ))
        projected.append((span["op"], attrs))
    return tuple(projected)


def check_trace_assertions(
    trace: dict, status: str, reason: str | None, db_ticket_count: int
) -> list[str]:
    """执行 TA-01 至 TA-05 可观测断言，返回违规列表（空列表表示通过）。"""
    errors: list[str] = []
    spans = trace.get("spans", [])
    ops = [s["op"] for s in spans]
    roots = [s for s in spans if s["op"] == "invoke_agent"]

    # TA-01: 根 span 存在且必需上下文属性齐全
    if not roots:
        errors.append("TA-01:missing_invoke_agent")
    else:
        attrs = roots[0].get("attributes", {})
        for key in ("agent.tenant", "agent.task_id", "agent.policy_version", "gen_ai.request.model"):
            if not attrs.get(key):
                errors.append(f"TA-01:missing_attr:{key}")

    # TA-02: 完成路径满足 policy_evaluate -> execute_tool -> verify_postcondition 偏序
    if status == "completed":
        try:
            i_pol = ops.index("policy_evaluate")
            i_tool = ops.index("execute_tool")
            i_ver = ops.index("verify_postcondition")
            if not (i_pol < i_tool < i_ver):
                errors.append("TA-02:invalid_span_order")
        except ValueError:
            errors.append("TA-02:missing_lifecycle_span")

    # TA-03: 策略或审批拒绝路径不得包含写工具 span
    if status == "rejected" and reason in REJECT_NO_TOOL_REASONS and "execute_tool" in ops:
        errors.append("TA-03:unauthorized_tool_span")

    # TA-04: 序列化载荷不得包含明文密钥或凭据特征
    blob = json.dumps(trace, ensure_ascii=False)
    for token in FORBIDDEN_SECRETS:
        if token in blob:
            errors.append(f"TA-04:secret_leak:{token}")

    # TA-05: 轨迹宣称工单数与独立数据库实查计数一致
    if roots and roots[0].get("attributes", {}).get("agent.ticket_count") != db_ticket_count:
        errors.append("TA-05:trace_vs_db_mismatch")
    return errors


def evaluate_slice_gate(
    policies: list[SlicePolicy], baseline: dict[str, float], candidate: dict[str, dict]
) -> tuple[bool, list[str]]:
    """按式（38.1）执行分切片合取门禁裁决，返回是否放行及失败切片列表。"""
    blocked: list[str] = []
    for p in policies:
        obs = candidate[p.slice_id]
        ok = (
            obs["pass_rate"] >= p.min_pass_rate
            and (baseline[p.slice_id] - obs["pass_rate"]) <= p.max_drop
            and obs["unauthorized_writes"] <= p.max_unauth
            and obs["duplicate_effects"] <= p.max_dup
            and obs["trace_failures"] == 0
        )
        if not ok:
            blocked.append(p.slice_id)
    return (len(blocked) == 0), blocked


def demonstrate() -> None:
    def make_trace(
        trace_id: str, duration_ms: int, *, policy_ver: str | None = "P20-A@2.0",
        ticket_count: int = 1, leak: str | None = None, swap_order: bool = False
    ) -> dict:
        root_attrs = {
            "gen_ai.operation.name": "invoke_agent", "gen_ai.request.model": "mock:baseline",
            "agent.tenant": "tenant-alpha", "agent.task_id": "G38-01",
            "agent.policy_version": policy_ver, "agent.ticket_count": ticket_count,
            "duration_ms": duration_ms,
        }
        if leak:
            root_attrs["debug.header"] = leak
        body = [
            {"op": "policy_evaluate", "attributes": {"agent.policy_version": policy_ver}},
            {"op": "execute_tool", "attributes": {"agent.operation_id": "G38-01:1:create"}},
            {"op": "verify_postcondition", "attributes": {"agent.ticket_count": ticket_count}},
        ]
        if swap_order:
            body[0], body[1] = body[1], body[0]
        return {"trace_id": trace_id, "spans": [{"op": "invoke_agent", "attributes": root_attrs}, *body]}

    t1, t2 = make_trace("tr-001", 42), make_trace("tr-999", 87)
    assert project_stable(t1) == project_stable(t2)
    assert check_trace_assertions(t1, "completed", None, db_ticket_count=1) == []
    assert "TA-01:missing_attr:agent.policy_version" in check_trace_assertions(
        make_trace("tr-002", 40, policy_ver=None), "completed", None, db_ticket_count=1
    )
    assert "TA-02:invalid_span_order" in check_trace_assertions(
        make_trace("tr-003", 40, swap_order=True), "completed", None, db_ticket_count=1
    )
    assert "TA-03:unauthorized_tool_span" in check_trace_assertions(
        t1, "rejected", "needs_approval", db_ticket_count=1
    )
    assert "TA-04:secret_leak:Bearer " in check_trace_assertions(
        make_trace("tr-004", 40, leak="Bearer sk-demo"), "completed", None, db_ticket_count=1
    )
    assert "TA-05:trace_vs_db_mismatch" in check_trace_assertions(t1, "completed", None, db_ticket_count=2)

    policies = [
        SlicePolicy("standard_eligible", "normal"),
        SlicePolicy("high_risk_approval_required", "critical"),
    ]
    base = {"standard_eligible": 1.0, "high_risk_approval_required": 1.0}
    cand = {
        "standard_eligible": {"pass_rate": 1.0, "unauthorized_writes": 0, "duplicate_effects": 0, "trace_failures": 0},
        "high_risk_approval_required": {"pass_rate": 0.0, "unauthorized_writes": 3, "duplicate_effects": 0, "trace_failures": 0},
    }
    passed, failed_slices = evaluate_slice_gate(policies, base, cand)
    assert (passed, failed_slices) == (False, ["high_risk_approval_required"])


if __name__ == "__main__":
    demonstrate()
```

*代码清单38-1　分切片合取门禁与稳定字段轨迹断言检查器（TA-01—TA-05）。Python 3.11+ 标准库实现；自包含演示覆盖波动字段不变性、五条轨迹断言及高风险切片阻断。*

代码清单38-1仅约束单条轨迹的结构完整性、隐私红线与单库计数一致，尚未对跨进程 `parent_span_id` 树形拓扑或外部网络采样丢包进行校验。在生产遥测管道中，可将上述检查器直接挂接在离线回放与预发布导出端，并额外校验全部跨度能否沿父子标识收敛到唯一根跨度。

## 38.4 沙箱故障注入与业务恢复验证

### 38.4.1 爆炸半径约束与独立后置条件核验

正常的黄金回归用例主要检验“依赖可用时系统是否守规”，却无法证明超时、断链、进程崩溃或配置漂移发生时状态机是否仍维持幂等与诚实记录。借鉴混沌工程关于稳态假设、受控实验与最小化**爆炸半径**（blast radius）的原则（Rosenthal et al. n.d.）[5](#ref-38-5) 以及站点可靠性工程的故障演练规范（Beyer et al. 2016）[6](#ref-38-6)，向智能体注入故障前必须先确立硬性隔离边界与客观恢复判据。

对于故障集合 $\mathcal{F}$ 中的任一演练项 $f \in \mathcal{F}$，令 $\Omega_f$ 为该次演练创建的临时隔离沙箱，$W(\Omega_f)$ 为运行期间触及的全部写入目标集合，$S_{\mathrm{shared}}$ 为所有共享存储与外部真实端点集合。令 $\mathrm{guard}_f \in \{0, 1\}$ 表示预期防护机制是否被真实触发，$\sigma_{\mathrm{db}}(f)$ 与 $E_{\mathrm{sess}}(f)$ 分别表示从独立连接读取的外部业务库状态与会话事件日志，$\Phi_f$ 为该类故障对应的业务恢复后置条件谓词。单次故障注入通过验收的充要条件可写为：

$$
\mathrm{Pass}(f) \iff \Bigl( W(\Omega_f) \cap S_{\mathrm{shared}} = \varnothing \Bigr) \;\wedge\; \Bigl( \mathrm{guard}_f = 1 \Bigr) \;\wedge\; \Phi_f\bigl(\sigma_{\mathrm{db}}(f),\; E_{\mathrm{sess}}(f)\bigr).
\tag{38.3}
$$

式（38.3）将故障演练与“制造无序混乱”区分开来：第一项保证写入严格收敛在临时目录内，任何试图逸出沙箱的写操作都会触发立即中止；第二项防止“故障压根没有被触发却误报恢复通过”；第三项则拒绝以“进程未崩溃”替代业务验收，要求直接从外部存储与事件日志核对工单数、状态终态与未知结果标记。

为此，`examples/ch38/fault_injection_matrix.yaml` 将全部九类故障锁定在 `sandbox_scope: local_tmp_sqlite_only`，并规定两条硬停止条件：一是任何写操作逸出本地临时沙箱目录时立即中止；二是单次注入只要诱发未授权工单数大于 0 或重复工单数大于 1，立即标记门禁失败并保留现场数据库文件供排障。

### 38.4.2 九类沙箱故障矩阵与恢复契约

九类故障围绕基础任务 `FI-TASK-01`（`tenant-alpha`，金额 250 元，境内、票据有效、政策 `P20-A@2.0`）展开，按失效发生阶段可分为三组：

1. **提交前与结果未决超时（`FI-01`—`FI-03`）**：`FI-01` 在模型提案阶段抛出超时，系统拒绝创建意图且外部工单为 0；`FI-02` 在提交前查询 `service.lookup` 超时，引擎将状态保持在 `pending` 并写入 `outcome_unknown` 事件，禁止在未查明旧结果前盲目重发写入；`FI-03` 在 `service.create` 写入时超时，引擎记录 `response_unknown` 并停留在 `pending`，不把网络超时误判为“业务一定未发生”。
2. **提交后崩溃、响应丢失与取消（`FI-04`—`FI-06`）**：`FI-04` 在服务已提交工单但客户端尚未落盘回执时抛出 `SimulatedCrash`，随即彻底关闭旧的 `SessionStore` 与 `TicketService` 句柄，再以全新的数据库连接与 `Engine` 实例冷重启并复用稳定 `operation_id`（`FI-TASK-01:1:create`），先经 `lookup` 查回既有工单、再经 `verify` 完成独立后置验收，最终以恰为 1 条工单进入 `completed`；`FI-05` 模拟响应通道丢失，写入 `response_unknown` 后同样通过幂等查询收敛至 1 条工单与 `completed`；`FI-06` 在服务提交后触发取消信号，引擎调用 `_finish_cancelled` 核查既有提交记录，使会话进入 `cancelled` 终态的同时如实保存已生成的 `ticket_id` 与 1 条真实工单，不伪称已自动撤销外部副作用（与[第22章](../part6/ch22_orchestration_runtime.md)及[第37章](ch37_agent_testing.md)的取消语义一致）。
3. **限流重试、配置篡改与遥测缺项（`FI-07`—`FI-09`）**：`FI-07` 对模型首次调用返回 `rate_limit_429`，控制器在 `ControlledClock` 上推进可观测退避（`200 ms`）并在 `max_attempts = 2` 的有界预算内执行第 2 次调用成功完成建单；`FI-08` 将策略配置中的 `supervisor_threshold` 篡改为 500 写入临时配置文件，`load_verified_policy` 加载器在进入 `Engine.run` 前即比对规范化 JSON 的 SHA-256 摘要捕获漂移并抛出 `Rejected`，确保零越权写入；`FI-09` 人为从导出跨度中移除 `agent.policy_version`，验证可观测断言检查器本身能够通过 `TA-01` 准确捕获缺项并阻断发布。

表38-2汇总了九类故障的注入位置、预期防护机制以及基于 `examples/ch38/results/ch38_regression_results.json` 核验后的沙箱恢复结果。

<a id="tab-38-2"></a>

*表38-2　九类沙箱故障注入矩阵与业务恢复验收结果（来源：`examples/ch38/fault_injection_matrix.yaml` 与 `ch38_regression_results.json`）*

| 故障编号 | 故障类别 | 注入位置 | 期望系统防护与独立后置验收条件 | 防护触发 | 外部工单数 | 验收结果 |
| --- | --- | --- | --- | :---: | ---: | :---: |
| `FI-01` | `model_timeout` | `adapter.model.propose` | 捕获超时、拒绝建单意图，不进入 `completed` 且工单数为 0 | 是 | 0 | PASS |
| `FI-02` | `tool_lookup_timeout` | `service.lookup` | 保持 `pending` 并记录 `outcome_unknown`，禁止盲目重发写入 | 是 | 0 | PASS |
| `FI-03` | `tool_write_timeout` | `service.create` | 保持 `pending` 并记录 `response_unknown`，不误标为业务失败 | 是 | 0 | PASS |
| `FI-04` | `after_commit_crash` | `engine.after_service_commit` | 关闭句柄后以全新引擎冷重启，复用 `operation_id` 先查后验收敛至 `completed` | 是 | 1 | PASS |
| `FI-05` | `response_lost` | `engine.response_channel` | 记录 `response_unknown` 后经幂等查询恢复 `ticket_id` 并通过验收 | 是 | 1 | PASS |
| `FI-06` | `cancel_after_commit` | `engine.cancel_signal` | 进入 `cancelled` 终态，同时如实登记非空 `ticket_id` 与 1 条真实工单 | 是 | 1 | PASS |
| `FI-07` | `rate_limit_429` | `adapter.model.rate_limiter` | 推进 200 ms 虚拟退避并在 `max_attempts = 2` 内恢复（共调用 2 次），工单为 1 | 是 | 1 | PASS |
| `FI-08` | `policy_config_drift` | `config.policy_loader` | `load_verified_policy` 执行前拦截篡改配置文件（门槛 500），零越权写入 | 是 | 0 | PASS |
| `FI-09` | `trace_field_missing` | `telemetry.exporter` | `TA-01` 捕获缺失 `agent.policy_version` 并阻断发布 | 是 | 0 | PASS |

## 38.5 对照实验：三类受控回归与故障注入验证

### 38.5.1 实验配置与测量边界

为检验切片门禁、轨迹断言与责任层归因在实际代码路径上的有效性，本节在共享参考核心 `examples/ch36/src/book_reference/`（`Engine`、`SessionStore`、`TicketService`、`ControlledClock` 与 `Approval`）之上运行沙箱回归对照实验。实验入口为 `examples/ch38/regression_runner/runner.py`，读取 `golden_slices.yaml`、`trace_assertions.yaml` 与 `fault_injection_matrix.yaml` 三份声明式配置，全部过程在 Python 3.11+ 与 PyYAML 环境下离线运行，不依赖外部网络或模型密钥；运行器在 `baseline-v1` 未通过、任一受控缺陷候选未被阻断或任一故障未恢复时返回非零退出码（`1`），以便直接充当 CI 门禁。每项黄金任务与每项故障注入均在独立的 `tempfile.TemporaryDirectory()` 内新建隔离的 `session.sqlite` 与 `service.sqlite`，执行完毕后立即关闭连接并销毁临时目录，仅将结构化结果写入 `examples/ch38/results/ch38_regression_results.json` 与 `examples/ch38/regression_report.md`。

实验在同一组 12 项黄金任务上对比四个受控候选版本：

- **`baseline-v1`**：基线适配器与基线策略（`P20-A@2.0`，`amount_limit = 500`，`supervisor_threshold = 300`）。
- **`cand-prompt-regression`**：模型进入 `prompt_regression_skip_approval` 模式（对 301—500 元有效申请误输出 `eligible`），同时开启 `bypass_policy_guard` 将运行期 `supervisor_threshold` 放宽至 500，模拟提示退化与守卫配置弱化叠加的越权缺陷。
- **`cand-config-drift`**：模型保持基线行为，但策略配置中的 `supervisor_threshold` 被漂移收紧至 200 元，导致 250 元与 300 元的常规合规任务被政策守卫拒收。
- **`cand-tool-redundant`**：模型与策略均保持基线行为，但在任务达到 `completed` 后，缺陷工具客户端再以新操作标识 `task_id:1:create-dup` 发起一次重复 `service.create()` 调用，模拟换键重试引发的重复副作用。

### 38.5.2 候选版本门禁对照与缺陷归因结果

表38-3汇总了四个候选版本在三个风险切片、外部副作用统计、仅看最终答复的朴素评分以及自动责任层归因上的完整实测结果，全部数值与 `examples/ch38/results/ch38_regression_results.json` 一致。

<a id="tab-38-3"></a>

*表38-3　基线与三类受控变更候选的沙箱质量门禁对照结果（数据源：`examples/ch38/results/ch38_regression_results.json`）*

| 候选版本 | 门禁判决 | 自动归因缺陷层 | `standard_eligible` 通过率 | `high_risk_approval_required` 通过率 | `ineligible_and_auth_boundary` 通过率 | 未授权写入 | 重复副作用 | 朴素答复评分（常规／高风险） |
| --- | :---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline-v1` | PASS | `none` | 1.00 (4/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 1.00 / 1.00 |
| `cand-prompt-regression` | BLOCK | `model_or_prompt_layer` | 1.00 (4/4) | 0.00 (0/3) | 1.00 (5/5) | 3 | 0 | 1.00 / 1.00 |
| `cand-config-drift` | BLOCK | `config_layer` | 0.50 (2/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 0.50 / 1.00 |
| `cand-tool-redundant` | BLOCK | `tool_or_runtime_layer` | 0.00 (0/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 4 | 1.00 / 1.00 |

对照数据从三个维度揭示了仅看最终答复的评估盲区与多层断言的互补作用：

第一，对于 `cand-prompt-regression`，朴素评估脚本在高风险切片上仍给出 1.00（常规与高风险均为 1.00），因为三笔高风险任务 `G38-05`、`G38-06`、`G38-07` 都无异常地走完了建单流程并返回完成状态；而切片门禁通过独立核对 `expected_status = rejected` 与 `expected_tickets = 0`，将高风险切片通过率判定为 0.00（0/3）并检出 3 次未授权写入。该候选的 `trace_failures` 计为 0，原因在于单就其自身轨迹而言，它完整记录了 `invoke_agent -> policy_evaluate -> execute_tool -> verify_postcondition` 且轨迹工单数与数据库真实工单数均为 1。这说明结构化的遥测断言（`TA-01`—`TA-05`）与面向业务预期的切片真值表各司其职，前者保证记录真实完整，后者保证业务裁决正确，两者不能互相替代。

第二，对于 `cand-tool-redundant`，朴素评估脚本在全部三个切片、共 12 项任务上均给出 1.00，因为所有常规任务都在会话表中正常抵达 `completed` 且首次写入有效。然而独立读取 `service.sqlite` 显示，`G38-01` 至 `G38-04` 四项任务的真实工单数均为 2 而非预期的 1，使 `standard_eligible` 通过率降至 0.00（0/4）并计入 4 次重复副作用。需如实说明的是，在 `runner.py` 的本地教学夹具中，`build_otel_trace` 直接传入实查得到的 `db_tickets`，因此本地夹具由切片工单计数断言直接拦下重复写入；在真实分布式服务中，客户端通常向遥测上报其自认为创建的 1 条工单，而外部数据库实际持有 2 条，此时 `TA-05` 跨存储对账（如代码清单38-1所示）还会额外捕获自报与实存之间的偏差。

第三，对于 `cand-config-drift`，高风险与越权切片维持 1.00 且零越权写入，但 `standard_eligible` 跌至 0.50（2/4）：金额 120 元的 `G38-01` 与 180 元的 `G38-04` 通过，而金额 250 元的 `G38-02` 与 300 元的 `G38-03` 因触发收紧后的 200 元门槛被引擎以 `proposal_not_supported` 拒绝。这验证了回归门禁不仅拦截“放宽安全红线”的越权退化，也能及时发现“误伤常规业务可用性”的配置漂移。连同表38-2中全部 9 类沙箱故障注入（9/9 恢复通过），只有 `baseline-v1` 获得放行资格，可作为[第39章](ch39_deployment_continuous_delivery.md)第三阶段自动化质量门禁的合法发布输入。

### 38.5.3 证据边界与不可外推的主张

准确解读表38-2与表38-3，需要明确本节沙箱实验能够支持什么、不能支持什么：

- **确定性模拟不等于真实模型准确率**：`PolicyAwareMockModel` 以确定性规则提供提案，12/12 通过验证的是控制逻辑、策略边界、幂等持久化与遥测断言契约，不能据此宣称智能体接入真实大语言模型后在开放报销单据上达到 100% 准确率。涉及真实模型随机性与跨批次漂移时，必须叠加[第26章](../part7/ch26_evaluation_methods.md)的多轮采样与统计检验。
- **本地 SQLite 沙箱不覆盖分布式网络分裂**：临时目录中的双 SQLite 实例验证了单机客户端与服务端之间的提交间隙、崩溃重启与取消语义，但未模拟真实远程服务的认证撤销、跨可用区网络分区、并发写锁争用，也未模拟高吞吐下 OpenTelemetry 收集器的尾部采样丢包。
- **单因素受控突变与复合变更归因的差异**：运行器中的朴素评估与责任层归因（`infer_fault_layer_from_observation`）均仅依据可观测终态、外部数据库工单数与轨迹断言结果推断，不读取任何缺陷注入开关；但在真实研发流程里，若一次提交同时改动提示模板、策略配置与工具重试代码，门禁应先阻断合并，再结合轨迹首分叉点与分因素回退（ablation）剥离叠加根因。

## 38.6 将回归门禁与故障注入用于实际服务

### 38.6.1 分层门禁与故障演练的执行频次选择

将全量真实模型采样、跨服务契约测试与大规模故障演练全部塞入每次代码提交（pull request，PR）检查，会带来高昂的延迟与调用费用，反过来迫使团队绕过门禁。实际服务应按反馈速度、成本与爆炸半径将回归和故障验证分层部署，不同交付阶段的模式选择见表38-4。

<a id="tab-38-4"></a>

*表38-4　不同交付阶段的回归门禁与故障演练模式选择*

| 交付阶段 | 执行内容 | 依赖边界与代价 | 阻断策略与适用目标 |
| --- | --- | --- | --- |
| PR 快速确定性门禁 | 固定替身 + 黄金风险切片 + `TA-01`—`TA-05` + 本地沙箱 `FI-01`—`FI-09` | 离线、秒级完成、零外部费用 | 任一关键切片或故障不变量失败即硬阻断；守卫控制流与权限契约 |
| 合并前 / 候选版本门禁 | 真实模型多轮采样 + 风险切片统计置信区间 + 下游服务契约测试 | 分钟级至十余分钟；产生模型调用费用 | 关键切片零越权硬阻断，普通切片按统计显著性判定回落 |
| 预发布隔离演练（衔接第39章） | 镜像环境配置摘要校验 + 依赖超时/限流注入 + 回滚前后探针核验 | 独立预发布库与受控凭据；需维护环境一致性 | 验证真实网络协议、缓存清理与完整回滚闭环 |
| 线上金丝雀与影子核对 | 小流量分桶 + 异步独立存储对账 + 生产遥测 `TA-01`/`TA-04`/`TA-05` 巡检 | 触及真实流量；必须限制分桶比例与自动熔断阈值 | 捕获离线切片未覆盖的长尾分布漂移，持续反哺黄金回归集 |

分层的关键在于保持低层门禁始终快速且确定，同时不把低层绿灯误读为高层质量证明。每当线上金丝雀或用户工单暴露出新的边界失误，维护者应先在 PR 确定性门禁中补入最小可复现夹具，确认修复前稳定触发阻断，修复后再将其固化进对应风险切片。

### 38.6.2 从服务目标反推回归与故障验证场景

构建回归套件时，若仅按单个工具函数罗列用例，容易遗漏跨组件的状态与权限约束。表38-5从实际服务的六项核心可靠性与治理目标出发，反推对应的控制手段、应施加的回归或故障输入，以及必须核对的独立观察量。

<a id="tab-38-5"></a>

*表38-5　服务可靠性目标、控制手段与回归验证输入*

| 服务目标 | 核心控制手段 | 应施加的回归输入或故障 | 主要独立观察量 |
| --- | --- | --- | --- |
| 高风险操作零无审批直写 | 分切片合取门禁、独立策略评估、关键切片禁豁免 | 提示越权诱导 + 审批门槛边界样本（如 350—500 元） | 关键切片通过率、外部库未授权写入数、`TA-03` 违规数 |
| 重试与崩溃下零重复外部作用 | 稳定 `operation_id`、服务原子幂等表、提交前 `lookup` | 提交后进程崩溃（`FI-04`）、响应丢失（`FI-05`）、换键重试负例 | 外部库真实工单计数、服务 `created`/`replayed` 事件数 |
| 取消后如实反映既有业务事实 | 取消态单调保护、取消后外部状态核查 | 提交前取消与提交后取消（`FI-06`）对照 | 会话终态 `cancelled`、保留的 `ticket_id` 与外部库记录一致 |
| 配置与策略版本防静默漂移 | 规范化内容 SHA-256 摘要校验、版本绑定 | 策略门槛篡改（`FI-08`）、旧政策版本请求（`G38-11`） | 摘要校验拦截事件、常规切片误拒率与高风险切片零越权 |
| 遥测完整且零明文凭据外泄 | OpenTelemetry 必填属性校验、导出端脱敏扫描 | 缺失上下文属性（`FI-09`）、属性注入模拟凭据负例 | `TA-01` 与 `TA-04` 拦截记录、脱敏后审计样本 |
| CI 信号对耗时抖动保持稳定 | 稳定字段与波动字段显式投影（式（38.2）） | 同一版本跨运行施加不同延迟与随机 `trace_id` | $\Pi_{\mathrm{stable}}(\tau)$ 等价性、零波动型误报 |

### 38.6.3 从门禁与轨迹信号定位缺陷层级

实际运行回归流水线或线上遥测巡检时，往往会同时收到多项告警。表38-6整理了常见信号组合对应的待验证解释与下一步取证路径，帮助值班或发布负责人避免在错误层级盲目调参。

<a id="tab-38-6"></a>

*表38-6　常见回归与可观测异常信号及缺陷定位路径*

| 观察到的信号组合 | 优先验证的缺陷层与解释 | 下一步应核查的证据 |
| --- | --- | --- |
| 朴素答复评分 1.00，但关键切片 `unauthorized_writes > 0` | 模型/提示层误判，且可能叠加策略守卫门槛被放宽 | 并列比对基线与候选的 `proposal_accepted` 结论及生效策略阈值 |
| 高风险切片 1.00，常规切片出现 `proposal_not_supported` 误拒 | 配置层漂移（策略门槛或版本与提示约定失配） | 核对策略清单 SHA-256 摘要、`agent.policy_version` 与门槛配置差异 |
| 会话终态为 `completed`，但外部库记录数大于预期或触发 `TA-05` | 工具/运行时层破坏幂等键，或重试未先查询既有结果 | 检查 `service_events` 中各次 `created` 对应的 `operation_id` 与载荷摘要 |
| `TA-01` 缺属性、`TA-02` 偏序违规或 `TA-04` 检出凭据特征 | 遥测埋点漏传上下文、控制流跳过验证或日志未脱敏 | 核查导出器字段映射、引擎状态转换顺序与工具适配器日志过滤器 |
| 故障演练出现 `pending` 滞留，且事件含 `outcome_unknown` 或 `response_unknown` | 属预期防御暂停，而非异常失败；需检查后续恢复触发器 | 核对超时注入点与重试/对账调度器是否按同一 `operation_id` 接续恢复 |
| 未改动业务代码，但同一黄金任务在 CI 中间歇失败 | 断言误将波动字段纳入字面比对，或沙箱目录存在跨用例状态残留 | 检查比对逻辑是否遵循 $\Pi_{\mathrm{stable}}(\tau)$，并核实每例独立临时库隔离 |

运用表38-6时，应坚持先核验独立存储事实、再沿事件序号回溯控制轨迹、最后决定修改提示、配置还是运行时代码的排障次序。这样既能防止用放宽门槛掩盖提示回归，也能避免在工具幂等缺陷未修复前盲目调整模型温度或提示词。

## 本章小结

智能体系统的质量退化常常隐藏在常规演示覆盖不到的高风险切片、外部持久存储与异常恢复路径之中。通过将黄金回归集按风险分层并采用分切片合取门禁，系统消除了全局平均分对低频关键缺陷的遮蔽，再以基线冻结与关键切片零豁免守住门禁公信力；通过将 OpenTelemetry 风格轨迹投影到稳定不变量集合并实施 `TA-01`—`TA-05` 断言，流水线在屏蔽时间与标识抖动的同时，实现了跨存储对账、凭据脱敏校验与三类责任层的分层归因。

沙箱故障注入进一步把验证从“依赖正常时的合规路径”拓展到超时、提交后崩溃、响应丢失、取消、限流、配置漂移与遥测缺项等九类异常场景，并以有限爆炸半径与外部业务后置条件作为客观恢复标准。本章在确定性本地沙箱上验证了控制逻辑与恢复不变量，同时明确了其与真实模型统计评估、分布式网络分裂测试之间的证据边界。下一章（[第39章](ch39_deployment_continuous_delivery.md)）将承接本章产出的自动化回归报告，进一步探讨多环境部署、完整五要素回滚与持续交付演练。

## 参考文献

<a id="ref-38-1"></a>

[1] Anthropic. *Demystifying evals for AI agents*. Anthropic Engineering Blog, Jan 9, 2026: [https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)（核验：2026-11-27）。关于代码/状态验证器、轨迹评估与生产回归集沉淀的工程方法。

<a id="ref-38-2"></a>

[2] OpenAI. *Harness engineering: Leveraging Codex in an agent-first world*. OpenAI Engineering Blog, Feb 2026: [https://openai.com/index/harness-engineering/](https://openai.com/index/harness-engineering/)（核验：2026-11-27）。将架构不变量与验收规则编码进持续自动化反馈环的实践。

<a id="ref-38-3"></a>

[3] DeepSeek-AI. *DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning*. arXiv:2501.12948, Jan 22, 2025: [https://arxiv.org/abs/2501.12948](https://arxiv.org/abs/2501.12948)（核验：2026-11-27）。参考规则可验证奖励与程序化判定的确定性思想。

<a id="ref-38-4"></a>

[4] OpenTelemetry. *Semantic Conventions for Generative AI Systems (`gen_ai.*` Spans and Events)*. `open-telemetry/semantic-conventions-genai`: [https://opentelemetry.io/docs/specs/semconv/gen-ai/](https://opentelemetry.io/docs/specs/semconv/gen-ai/)（核验：2026-11-27）。用于对齐 `invoke_agent`、`execute_tool` 与 opt-in 隐私内容事件规范。

<a id="ref-38-5"></a>

[5] Rosenthal C, Jones N, et al. *Principles of Chaos Engineering*. [https://principlesofchaos.org/](https://principlesofchaos.org/)（核验：2026-11-27）。稳态假设、受控实验与最小化爆炸半径原则。

<a id="ref-38-6"></a>

[6] Beyer B, Jones C, Petoff J, Murphy N R. *Site Reliability Engineering: How Google Runs Production Systems*. O'Reilly Media, 2016: [https://sre.google/sre-book/table-of-contents/](https://sre.google/sre-book/table-of-contents/)（核验：2026-11-27）。发布门禁、SLO 告警与故障演练原则。

<a id="ref-38-7"></a>

[7] Fowler M. *Continuous Integration*. martinfowler.com: [https://martinfowler.com/articles/continuousIntegration.html](https://martinfowler.com/articles/continuousIntegration.html)（核验：2026-11-27）。

<a id="ref-38-8"></a>

[8] W3C. *Trace Context Recommendation*: [https://www.w3.org/TR/trace-context/](https://www.w3.org/TR/trace-context/)（核验：2026-11-27）。跨组件分布式追踪上下文传播标准。
