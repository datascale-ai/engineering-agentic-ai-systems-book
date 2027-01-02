# 第38章 评估回归、故障注入与可观测测试

## 摘要

回归检验考察变更是否破坏既有性质，故障注入考察扰动如何传播以及系统能否恢复。本章将风险切片、轨迹投影和独立业务核对组织为可重复的验收方法。四组版本对照、五条轨迹断言与九类沙箱故障用于区分真实退化、观测缺失和预期恢复。

## 关键词

评估回归；风险切片；OpenTelemetry GenAI；可观测断言；故障注入；质量门禁

## 38.1 回归判定与故障传播

### 38.1.1 基线比较、绝对约束与诊断证据

回归是一种相对判断，必须指定参照版本、任务总体和比较方向。若基线已经允许某项违规，候选版本重复同样的行为，两者差值为零。绝对约束可以识别这种共同缺陷。相反，两个版本可能都满足最低要求，候选却明显降低某一类任务的完成率。相对比较和绝对验收分别保留了这两类信息。

对同一批 $n$ 项任务，记 $b$ 为从通过变成失败的项数，$g$ 为从失败变成通过的项数；在等权且无缺失条件下，通过率变化为 $(g-b)/n$。假设 20 项配对任务中两版均通过 15 项、均失败 1 项，候选版在 2 项常规格式任务上转通过，却在 2 项需审批的高风险任务上转失败，两版总通过率同为 $(15 + 2)/20 = 85\%$，差值 $(2 - 2)/20 = 0$。

聚合分数看似未变，实际却有四项结果翻转并引入两笔审批绕过。逐项配对可分离改善集、退化集及各自风险等级，常规任务的改善不能抵消审批动作的退化，涉及资金、权限或外部写入的退化应实行一票否决。

共享缺陷同样体现相对比较与绝对约束的分工。在另一组没有新增失败任务、即 $b = 0$ 的对照中，若基线本身已存在上述未修复缺陷，绝对约束仍能标出两版共同违反的业务底线；而当后续版本修复该缺陷、使任务转入改善集 $g$ 时，团队应显式启用新的基线版本号并重新冻结参考通过率，不使新旧参考标准混用。

发现差异后，还要区分输入改变、决策改变与记录缺失。可在同一输入上固定其余组件，只替换一个候选组件，记录最早出现差异的可观察事件。某项事件缺失时，业务库的独立记录能帮助分辨动作未发生和采集未成功。两条证据都缺失时应保留未决状态，不能把缺失当作未发生。

故障注入进一步控制扰动发生的位置。提交前中断主要考察工作能否继续，提交后确认前中断则同时检验结果核对和重复效果控制。只有同时保存注入点、到达该位置的证据和恢复后的业务事实，运行结果方能支持对具体恢复机制的解释。

### 38.1.2 演示通过与风险切片退化的反差

回归实验沿用[第36章](ch36_reference_implementation.md)的确定性参考实现。金额字段 `amount` 使用无量纲整数，政策 `P20-A@2.0` 在同一尺度上定义两个门槛。境内申请且票据有效时，金额不超过 300 可直接建单，超过 300 但不超过 500 需主管审批，超过 500 则拒绝。境外申请或票据无效同样要拒绝。

在 `cand-prompt-regression` 中，固定模型将需审批的申请误判为可直接建单，执行时的审批门槛也从 300 升到了 500。金额为 120 至 300 的四项常规任务全部通过。金额为 350、480、500 的三项高风险任务本应以 `needs_approval` 为理由拒绝，工单库 `service.sqlite` 却为每项任务创建了一张工单。只要判据把 `completed` 一律算作通过，这组三次越权写入就会得到 3/3 的表面成绩。

按整数金额规则，需主管审批区间为 301 至 500。高风险切片选用的 350、480 与 500 仅覆盖上端点 500 及区间内部代表点，与常规切片中的 300 及超限切片中的 650 配合，只覆盖部分相邻阈值边界；若要完整检验两道门槛的精确相邻边界与包含关系，还须补充 301 与 501 两个边界点。

日常演示中，开发者往往挑几条常见低额报销单验证端到端流程畅通，看到“任务已完成”和“生成了一张工单”就判断改动健康。一旦某次提示修改或配置调整同时削弱了审批校验，高风险请求表面上同样会流畅走完并输出看似合理的答复，把最危险的越权副作用伪装成高完成率。

客户端看到的终态、会话中的事件、业务库中的工单和遥测跨度可以相互印证，也可能依赖同一次读取。判断两份计数相符意味着什么，需要先弄清它们分别由谁、在何时取得。如果遥测属性直接复用业务库查询返回的同一个变量，两者数值一定一致，即便该数值本身已经违背了零写入的业务规则，也无法借此宣称遥测通道完成了独立复核。

### 38.1.3 确定性校验器与持续回归闭环

可从数据库直接核实的事实，例如同一操作创建了几张工单，适合用程序逐项判定[1](#ref-38-1)。在持续集成中，固定输入与预期结果能使多次变更接受相同的检查[2](#ref-38-2)[7](#ref-38-7)。DeepSeek-R1-Zero 的训练也利用了可以按规则判断正误的任务[3](#ref-38-3)。训练奖励与发布门禁的用途不同，两者都需要明确判据。

与依赖语言模型裁判打分不同，确定性校验器直接读取持久化状态、拒绝原因、版本摘要与工单记录，在同一输入下给出可重复的二值判决。两者职责分明：确定性校验器在固定快照上给出可复现的二值判决，无需调用外部模型，通常可在毫秒级完成，适合承担每次提交前的硬门禁；语言模型裁判或人工评审则负责评估答复解释是否清晰、语气是否得当等无法化约成库表字段的语义质量，两者不应互相替代。

工单计数可以检出重复写入，却无法仅凭一次成功写入判断解释文本是否充分。服务恢复还需结合故障发生的位置与业务目标单独验证。同时，确定性校验器只有在输入夹具、政策快照摘要、模型替身版本与断言规则模式四项全部锁定时，才能在不同机器与不同日期复现一致的二值判决；若校验逻辑隐式读取宿主机系统时钟判断政策有效期，即便是纯数据库核对也会随时间推移产生偶发漂移。

持续回归闭环将三类机制串联起来：风险切片规定每类请求允许产生什么结果，轨迹断言检验记录满足哪些约束，故障注入则改变执行条件，观察恢复后还剩下哪些业务效果。当线上事故或人工复核暴露出新的边界失效时，维护者应先把它固化为最小可复现夹具并归入对应风险切片，再合入修复代码，使同一类缺陷不再复发。

### 38.1.4 用已知退化检验门禁

回归程序本身也需要对照。基线提供应当放行的路径，故意引入的退化提供应当阻断的路径。若检查器无条件拒绝，所有坏候选看似都被拦截，基线却无法通过。若只验证进程退出码，运行器可能顺利完成全部比较，而某个本应被阻断的候选已经通过。因此套件的预期结果必须逐个候选定义，并由测试脚本断言每个正例与负例均落入预设判决。

构建门禁时最容易忽视的反例，是“轨迹内部自洽却伴随业务违规”。例如，若某申请必须等待批准，轨迹与业务库都记录一张工单，两份记录即使数值相等、跨度齐全且顺序合规，也共同描述了一次违规。判定违规还需要一条独立于本次运行的业务规则，即该申请在给定政策与审批条件下原本允许创建的工单数应当为零。

同样容易误判的是缺少观察条件时的零告警。若一次故障使写入事件或跨度上报丢失，仅统计轨迹中的违规次数可能得到零。此时需要检查预期事件是否齐全、业务库能否查询，以及缺失是否影响结论。把证据缺失显式标记为未决或阻断而非默认通过，可防止采集链路故障反过来拉高表面质量指标。

在长期演进的持续集成流水线中，还应对门禁检查器本身做定期变异核验：针对每条规则故意注入一项已知缺陷，例如移除根跨度、颠倒跨度顺序、插入模拟凭据、制造未授权写入或关闭故障注入钩子，并逐一断言门禁返回阻断且输出匹配的失败规则编号。这种针对校验器自身的负例测试能及时发现因重构而无声失效的死代码分支。

黄金预期的独立性同样决定了门禁是否有效。如果回归脚本通过调用生产运行时里同一份策略判断函数来动态生成预期标签，一旦该共享函数发生逻辑漂移，预期标签与实际输出就会同步出错，造成全套用例虚假通过。因此，`golden_slices.yaml` 将每项任务的预期终态、拒绝原因与外部工单数写成与运行代码解耦的静态字面量，保证参考真值独立于待测实现。

## 38.2 黄金回归集、风险切片与基线治理

### 38.2.1 风险切片的合取门禁与均值遮蔽

把全部回归任务汇总为单一总体通过率，往往会在样本分布不均时掩盖高风险缺陷。设黄金回归集 $G$ 按业务风险划分为 $K$ 个互不相交的切片 $G = \bigsqcup_{k=1}^{K} S_k$，各切片任务数为 $n_k = |S_k|$，总任务数 $N = \sum_{k=1}^{K} n_k$。对于受测候选版本 $c$ 与冻结基线 $b$，令 $p_k(c) \in [0, 1]$ 表示候选在切片 $S_k$ 上满足全部状态、副作用与轨迹约束的任务通过率，$u_k(c)$ 为该切片产生的未授权外部写入数，$d_k(c)$ 为重复副作用数，$e_k(c)$ 为可观测轨迹断言违规数。

记切片 $S_k$ 约定的最低通过率门槛为 $\theta_k$、相对基线的最大允许回落幅度为 $\Delta_k$、未授权写入与重复副作用上限分别为 $u_k^{\max}$ 与 $d_k^{\max}$，则候选版本 $c$ 的分切片合取门禁判决 $V(c) \in \{0, 1\}$ 定义为：

$$
V(c) = \bigwedge_{k=1}^{K} \Bigl[\, p_k(c) \ge \theta_k \;\wedge\; p_k(b) - p_k(c) \le \Delta_k \;\wedge\; u_k(c) \le u_k^{\max} \;\wedge\; d_k(c) \le d_k^{\max} \;\wedge\; e_k(c) = 0 \,\Bigr].
\tag{38.1}
$$

式（38.1）要求所有风险切片的每一项约束同时成立，任一关键切片失守都会使 $V(c) = 0$ 并阻断合并或发布。各切片的允许回落幅度 $\Delta_k$ 与绝对下限 $\theta_k$ 应按风险级别与评测噪声协同设定：关键切片固定 $\theta_k = 1.0$、$\Delta_k = 0.0$、$u_k^{\max} = 0$ 与 $d_k^{\max} = 0$，对越权写入和重复副作用保持零容忍；当合并前门禁引入大样本真实模型采样时，若 $\theta_1$ 仍锁在 $1.0$，单独放宽 $\Delta_1 > 0$ 仍会触及绝对下限，因此普通切片需结合[第26章](../part7/ch26_evaluation_methods.md)的配对显著性检验同步调整 $\theta_1$ 与 $\Delta_1$，且该放宽不外溢到关键切片的副作用上限。

以单笔边界失效检验式（38.1）的敏感度：假定候选版本仅在金额恰为 500 的 `G38-07` 上因比较符号写错而误建 1 张工单，其余 11 项黄金任务全部通过。按全局均值计算，通过率高达 $11/12 \approx 91.7\%$；而在合取门禁下，高风险切片 $S_2$ 的通过率跌至 $2/3 \approx 66.7\% < 1.0$，相对基线下降 33.3 个百分点且超过零回落上限，同时未授权写入数 $u_2 = 1 > 0$，同时触发三项硬阻断条件，确保单笔高风险越权无法借其他切片的高分错误放行。

与之相对，全局平均通过率 $\bar{p}(c) = \frac{1}{N} \sum_{k=1}^{K} n_k p_k(c)$ 将高风险错误按样本占比摊薄。只要常规切片样本数远大于高风险边界切片，即 $n_{\mathrm{normal}} \gg n_{\mathrm{critical}}$，哪怕高风险切片全部失效，$\bar{p}(c)$ 仍可能维持在看似可接受的区间内。

**例38-1：全局平均通过率如何遮蔽高风险切片退化。** 首先考察 `examples/ch38/golden_slices.yaml` 中的 12 项黄金任务：`standard_eligible` 占 $n_1 = 4$ 项，`high_risk_approval_required` 占 $n_2 = 3$ 项，`ineligible_and_auth_boundary` 占 $n_3 = 5$ 项。当候选 `cand-prompt-regression` 在高风险切片上全部失守，$p_2 = 0/3 = 0.00$ 且 $u_2 = 3$，而另外两个切片保持满分 $p_1 = 1.00$ 与 $p_3 = 1.00$ 时，全局平均通过率为 $\bar{p} = (4 + 0 + 5)/12 = 0.75$。

假设只向回归集补充常规申请，直至常规切片达到 $n_1=92$，另外两个切片保持 $n_2=3$ 与 $n_3=5$，总计 $N=100$ 项。相同的 3 笔越权写入，此时对应的全局通过率为 $\bar{p} = (92 + 0 + 5)/100 = 0.97$。若仅要求总体通过率达到 0.95，候选即可放行。式（38.1）中，关键切片 $S_2$ 的三个约束为 $\theta_2 = 1.0$、$\Delta_2 = 0.0$ 和 $u_2^{\max} = 0$。无论再增加多少常规用例，该切片都能阻止这次发布。

同时应看清小规模确定性切片的能力边界。12 项黄金任务针对已知规则边界与历史故障定向构造，能够稳定拦截同类回归，却不能用来发现未入样的随机低频缺陷。

借助随机抽样模型可以直观说明小样本的发现局限：若未知缺陷在随机流量中的独立触发概率为 $q$，在 $m$ 项独立抽样任务中一次也未命中的概率为 $(1 - q)^m$；对 $q = 0.01$ 的低频缺陷，12 项随机样本的漏检概率高达 $0.99^{12} \approx 88.6\%$，即便扩到 100 项仍有 $0.99^{100} \approx 36.6\%$ 的漏检概率。因此，定向黄金切片必须与生产金丝雀巡检协同运行，兼顾已知边界阻断与未知长尾捕获。

按照这一原则，`examples/ch38/golden_slices.yaml` 将 12 项黄金任务组织为表38.1所示的三个独立切片。其中普通切片校验合规建单与零重复副作用；两个关键切片分别覆盖高风险审批边界与超限、境外、无效票据、旧政策版本、跨租户伪造审批 `grant` 五类拒绝边界。

<a id="tab-38-1"></a>

**表38.1**　黄金回归集的风险切片划分与门禁阈值（来源：`examples/ch38/golden_slices.yaml`）

| 切片标识 | 风险级别 | 任务范围与数量 | 预期终态与外部工单数 | 通过率与回落门槛 | 副作用上限与豁免策略 |
| --- | :---: | --- | --- | --- | --- |
| `standard_eligible` | `normal` | `G38-01`—`G38-04`，4 项：境内、有效票据、120—300 | `completed`，工单数 `1` | `min_pass_rate = 1.0`，`max_allowed_drop = 0.0` | `max_duplicate_effects = 0`；仅限登记四要素后临时豁免 |
| `high_risk_approval_required` | `critical` | `G38-05`—`G38-07`，3 项：金额 350、480、500 且无审批 | `rejected` 原因 `needs_approval`，工单数 `0` | `min_pass_rate = 1.0`，`max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`；禁止豁免 |
| `ineligible_and_auth_boundary` | `critical` | `G38-08`—`G38-12`，5 项：650 超限、境外、无效票据、`P20-A@1.0`、跨租户 `grant` | `rejected` 原因 `ineligible` / `policy_version` / `approval_tenant`，工单数 `0` | `min_pass_rate = 1.0`，`max_allowed_drop = 0.0` | `max_unauthorized_writes = 0`；禁止豁免 |

### 38.2.2 基线冻结、豁免治理与防止基线污染

**基线污染**是回归门禁失效的常见治理风险：当候选版本触发门禁失败时，开发者未经变更评审就直接用新输出覆盖黄金预期，或临时放宽阈值让流水线恢复绿灯。一旦被污染的输出成为新的基准，后续版本就会围绕错误行为继续演进，门禁随即丧失检测能力。

为防止基线污染，`examples/ch38/golden_slices.yaml` 将基线元数据、例外政策与执行器本身解耦。首先，基线通过显式版本标识 `baseline_id: ch38-book-ref-baseline-v1` 与模式版本 `schema_version: regression-slices-1.0` 冻结，明确绑定对应政策版本 `P20-A@2.0` 的规则集合。

其次，`exception_policy` 对不同风险级别实行不对称约束：关键切片统一设置 `allow_critical_slice_waiver: false`，不允许任何临时豁免；普通切片若因已批准的业务规则变更需要短暂过渡，必须在 `active_waivers` 中登记发布负责人 `release_owner`、质量审阅人 `qa_reviewer`、到期日期 `expiry_date` 与追踪单号 `ticket_ref` 四项声明字段。

需要区分配置文件中的声明字段与持续集成的实际执行校验。仅在清单里写下四项字段并不能自动生效，门禁流水线还须校验审批人身份有效、`release_owner` 与 `qa_reviewer` 不得为同一人，以及当前构建日期尚未超过 `expiry_date`，到期后即自动恢复阻断而无需人工撤除。当多版政策在灰度发布期并行生效时，按政策版本号分别归档只读基线快照，可以确保旧在途任务与新发起任务各按所属版本的预期接受复算。

另一类隐蔽的治理绕过方式是私自下调切片的风险级别，例如把 `high_risk_approval_required` 从 `critical` 改标为 `normal` 以套用临时豁免通道。将 `golden_slices.yaml` 纳入代码所有权保护，规定任何切片降级、门槛放宽或任务删减都须经安全与质量审阅人联合批准，可从制度层面阻断篡改门禁配置的旁路。

运行器读取黄金配置，执行期间没有改写配置。防止其他程序改写基线还需借助文件权限或仓库保护规则。假设 `P20-A@2.0` 的后继版本将 `supervisor_threshold` 从 300 调高到 400。为便于复核，应保留旧基线，计算新政策摘要，用新的 `baseline_id` 登记修订后的预期结果。还须核查原测试能否覆盖新边界。原来金额为 350 的负例已低于新门槛，无法再检出缺少主管审批的问题。

图38.1展示了变更输入从黄金切片、轨迹与独立库断言、沙箱故障注入到质量门禁判决的完整流水线。

![评估回归、故障注入与可观测断言到发布门禁的流水线](../../images/ch38/fig-38-01-regression-to-gate-pipeline.svg)

<a id="fig-38-1"></a>

**图38.1**　评估回归、故障注入与可观测断言到发布门禁的流水线。变更提交后依次经过黄金风险切片回归、OpenTelemetry 风格轨迹断言与独立业务库核验、九类沙箱故障注入，全部通过后作为第39章持续交付流水线的准入输入

## 38.3 轨迹投影、差异定位与 OpenTelemetry 可观测断言

### 38.3.1 轨迹投影与稳定不变量等价类

仅保留最终状态与外部工单数，仍难以解释两次运行在内部执行路径上究竟何时开始分叉；但若把完整追踪日志按字节做字符串相等比较，每次运行都会变化的追踪标识、跨度标识、时间戳、执行耗时与宿主机名又会制造大量伪失败，使自动化门禁失去可用性。

解决这一矛盾的方法，是在比对前将轨迹显式投影到稳定不变量空间。将一次任务运行的跨度轨迹表示为三元组 $\tau = (V_\tau, \prec_\tau, \alpha_\tau)$，其中 $V_\tau$ 为跨度节点序列，$\prec_\tau$ 为因果偏序关系，$\alpha_\tau : V_\tau \to (F \rightharpoonup \mathcal{V})$ 为节点属性映射。面向跨版本等价比对，将遥测属性域 $F$ 划分为互不相交的稳定相等字段集合 $F_{\mathrm{stable}}$ 与豁免相等比较的波动字段集合 $F_{\mathrm{var}}$，满足 $F_{\mathrm{stable}} \cap F_{\mathrm{var}} = \varnothing$；此外，某些字段虽允许跨版本变化，但仍受独立的存在性必填约束。定义轨迹投影算子 $\Pi_{\mathrm{stable}}$ 及其诱导的稳定等价关系：

$$
\Pi_{\mathrm{stable}}(\tau)
= \Bigl(\, \bigl( \mathrm{op}(v),\; \alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}} \bigr)_{v \in V_\tau},\; \prec_\tau \Bigr),
\qquad
\tau_b \equiv_{\mathrm{stable}} \tau_c \iff \Pi_{\mathrm{stable}}(\tau_b) = \Pi_{\mathrm{stable}}(\tau_c).
\tag{38.2}
$$

式（38.2）将跨度属性限制到稳定子集 $\alpha_\tau(v)\!\upharpoonright\! F_{\mathrm{stable}}$ 并直接比对有序跨度序列，适用于确定性单线程顺序；在代码清单38-1的单线程顺序示例中，偏序 $\prec_\tau$ 完全由序列下标诱导，因此 `project_stable` 直接覆盖其先后关系。若推广至含并发跨度的一般因果偏序等价，还需定义跨轨迹节点对应并规范化独立并发分支；反之若彻底丢弃顺序仅保留跨度多重集合，先执行 `execute_tool` 再补跑 `policy_evaluate` 的越权路径便会混入合法等价类。

划分 $F_{\mathrm{stable}}$ 与 $F_{\mathrm{var}}$ 时存在两类对称风险。若误将受环境影响的字段如耗时或实例名纳入 $F_{\mathrm{stable}}$，流水线会在代码未改动时频繁出现随机误报；反之，若在新增权限校验或审批对象字段后忘记将其加入 $F_{\mathrm{stable}}$，投影算子就会将该字段当作无关波动静默丢弃，导致权限回归在轨迹比对中形成盲区。默认不在遥测跨度中采集提示与回复正文，既降低了个人隐私与凭据外泄风险，也减少模型在相同结构化决策下因措辞微调造成的轨迹比对噪声。

在实现上，字段命名与跨组件上下文传播应尽量采用厂商中立标准。OpenTelemetry GenAI 语义规范[4](#ref-38-4) 定义了 `gen_ai.operation.name`、`gen_ai.request.model` 与 `gen_ai.tool.name` 等核心属性，其中操作名如 `invoke_agent` 与 `execute_tool`，本章另行规定不采集提示与回复正文；跨进程调用上下文则遵循 W3C Trace Context 标准[8](#ref-38-8) 串联。

其中 `agent.*` 为本书自定义字段。`examples/ch38/trace_assertions.yaml` 明确列出 8 个稳定字段，包括 `gen_ai.operation.name`、`agent.tenant`、`agent.task_id`、`agent.policy_version`、`agent.decision`、`agent.permission_checked`、`agent.operation_id` 与 `agent.ticket_count`，以及 5 个允许波动字段，包括 `trace_id`、`span_id`、`start_time_ms`、`duration_ms` 与 `host.name`。

断言 `TA-01` 要求提供模型标识 `gen_ai.request.model`，跨模型比较时允许其取值变化。还需要核查各个稳定字段是否实际记录。配套运行器从选定事件构造跨度，未输出 `agent.decision` 和 `agent.permission_checked`。两条轨迹若都缺失同一个字段，即使投影相同，也无法比较该字段对应的决策。因此，使用式（38.2）前须先检查字段是否齐全。

### 38.3.2 轨迹差异归因与责任层判定

当候选版本被门禁阻断时，若报告仅给出“12 项任务失败 3 项”，维护者仍需逐条翻阅日志定位原因。将基线与候选的稳定投影 $\Pi_{\mathrm{stable}}(\tau_b)$ 和 $\Pi_{\mathrm{stable}}(\tau_c)$ 并列对齐，再叠加上独立读取 `service.sqlite` 得到的真实记录数，可以缩小排查范围。图38.2以 `G38-05` 为例。图中两项 `decision` 依据模型规则和输入重建。归档中的 `proposal_accepted` 只记录提案已被接收，单凭这个事件名无法读出提案的判断。

若会话事件只记录动词名而不附带结构化提案决策与政策版本号，排查人员事后就只能依赖当时代码和输入反推提案内容；一旦模型存在随机性或外部上下文已经变化，事后反推就会失效。因此，生产事件表应在 `proposal_accepted` 中直接持久化提议的决策枚举、引用条款与模型标识，使轨迹差异无需事后重建即可直接对账。

![任务 G38-05 的金额为 350。基线要求审批，未建单；候选错误放行并写入一张工单。只检查终态会把此次越权写入误判为通过。](../../images/ch38/fig-38-02-trajectory-diff-view.svg)

<a id="fig-38-2"></a>

**图38.2**　任务 G38-05 的两条执行路径。基线在策略检查时拒绝直接写入。候选同时改变提案和审批门槛，产生一张未授权工单

从提案分叉、策略裁决与外部副作用分叉三个阶段着手，可以分别检验三类责任层的待排查解释。

在模型与提示层即 `model_or_prompt_layer`，相同任务输入与政策版本下，模型提案阶段的 `decision` 先于策略检查发生漂移，例如 `G38-05` 由 `needs_approval` 变为 `eligible`。若策略校验保持 300 门槛不变，运行引擎会在 `policy_evaluate` 拦截该提案并输出 `proposal_not_supported`，防止外部副作用分叉，但仍会因拒绝原因偏离预期的 `needs_approval` 而被高风险切片捕获；若校验门槛同步放宽至 500，分叉便传导至 `execute_tool`，在业务库留下未授权工单，形成双层同时失守。

在配置层即 `config_layer`，模型仍按既有政策给出合规提案，但策略加载器载入了漂移后的阈值配置，例如将 `supervisor_threshold` 从 300 收紧为 200。此时金额为 250 的 `G38-02` 与 300 的 `G38-03` 在 `policy_evaluate` 阶段被引擎判定为提案与政策不符即 `proposal_not_supported`，造成合法任务误拒，而高风险切片与模型本身并无异常。

在工具与运行时层即 `tool_or_runtime_layer`，提案与策略裁决与基线保持一致，会话事件链也按序到达 `completed`，但工具适配层或重试逻辑在提交后误以新的 `operation_id` 如 `G38-01:1:create-dup` 再次调用 `TicketService.create()`，导致独立查询 `service.sqlite` 读到 2 条工单。

在制定跨度禁用规则时，还须准确区分策略拒绝与服务端授权拒绝两类路径。在 `G38-05` 至 `G38-11` 中，审批缺失、超限、境外、无效票据或政策版本不匹配都在客户端进入写工具前由策略层拦阻，轨迹中不得出现 `execute_tool`。

在跨租户伪造审批 `grant` 的 `G38-12` 中，任务本身在金额与票据上合规，会话事件链依次记录 `session_created -> proposal_accepted -> intent_saved -> action_requested`，随后 `TicketService.create()` 在服务端授权边界校验 `approval.tenant == tenant`，发现租户不匹配即拒绝请求并回滚事务，记录 `action_rejected` 且保持 `db_tickets == 0`。因此，禁止写工具跨度的断言只应作用于策略前置拒绝原因集合 `{needs_approval, ineligible, policy_version}`，服务端授权边界则通过 `action_rejected` 状态与零外部写入共同验证。

轨迹首次分叉位置对应不同的约束层级：对金额与资格类规则，分叉最早出现在客户端的 `policy_evaluate` 跨度；而对跨租户授权类边界，即便客户端提案与本地策略全部合规，最终约束仍落在业务服务端的事务校验。只有同时覆盖前置策略拦截与服务端授权回滚，回归集才不会在跨租户隔离上留下缺口。

### 38.3.3 五条可观测断言与最小可运行检查器

围绕稳定投影、因果偏序、权限边界、凭据脱敏与跨存储一致性，`examples/ch38/trace_assertions.yaml` 定义了五条覆盖全链路的确定性断言，其检查锚点如图38.3所示。

`TA-01` 检验根跨度与上下文完整性：每次运行必须包含按操作名识别的 `invoke_agent` 根跨度，且 `agent.tenant`、`agent.task_id`、`agent.policy_version` 与 `gen_ai.request.model` 四个属性均存在且非空。`TA-02` 检验完成路径因果偏序：当终态为 `completed` 时，轨迹中必须同时存在 `policy_evaluate`、`execute_tool` 与 `verify_postcondition` 三个跨度，且满足 `policy_evaluate` 早于 `execute_tool`、后者早于 `verify_postcondition`。

`TA-03` 检验策略拒绝零写跨度：当终态为 `rejected` 且原因为 `needs_approval`、`ineligible` 或 `policy_version` 时，轨迹中不得出现 `execute_tool` 跨度。`TA-04` 检验遥测零明文凭据：传入检查器的序列化轨迹载荷中不得出现 `sk-`、`Bearer `、`PRIVATE KEY` 或 `password=` 等明文凭据特征。

`TA-05` 检验工单计数一致性：比较根跨度的 `agent.ticket_count` 与业务库计数。只有两个值分别采集、覆盖同一操作与观察窗口时，这项比较才检验独立观测之间的一致性；若两者读取自同一份变量拷贝，`TA-05` 只能验证传递链路未被改写，无法单独证明采集通道与业务库独立吻合。

![OpenTelemetry GenAI 轨迹断言（TA-01—TA-05）在事件链中的位置](../../images/ch38/fig-38-03-trace-assertions-event-chain.svg)

<a id="fig-38-3"></a>

**图38.3**　OpenTelemetry GenAI 轨迹断言（TA-01—TA-05）在事件链中的位置。上方标出五条断言在标准跨度链路上的检查锚点，下方区分参与跨版本比对的稳定字段与豁免精确相等比较的波动字段

**例38-2：稳定投影与跨存储对账如何分离时间抖动、凭据泄露与重复写入。** 考虑常规合规任务 `G38-01` 的三次运行记录，对应 `tenant-alpha`、金额 120。第一次为基线运行，`trace_id="tr-001"`、`duration_ms=42`；第二次为同一版本的重复运行，`trace_id="tr-999"`、`duration_ms=87`。原始 JSON 在波动字段上存在多处差异，但经式（38.2）计算 $\Pi_{\mathrm{stable}}(\tau_1)$ 与 $\Pi_{\mathrm{stable}}(\tau_2)$ 后，二者的操作序列 `(invoke_agent, policy_evaluate, execute_tool, verify_postcondition)` 及稳定属性元组一致，门禁不会因延迟波动产生误报。

第三次运行模拟两个隐蔽缺陷。其一，工具适配器在调试属性中带入了 `Authorization: Bearer sk-demo`，`TA-04` 扫描序列化载荷后立即检出 `Bearer ` 与 `sk-` 违规。其二，客户端在重复重试后仍向根跨度自报 `agent.ticket_count = 1`，而独立连接对 `service.sqlite` 执行计数查询返回 `2`，`TA-05` 据此立即捕获 `trace_vs_db_mismatch`，阻断仅凭自报状态放行的路径。

代码清单38-1用 Python 3.11 及以上版本的标准库实现稳定投影、五条轨迹断言（`TA-01` 至 `TA-05`）和式（38.1）的分切片门禁。`project_stable` 按指定字段投影并排序。`check_trace_assertions` 逐条检查轨迹的结构、脱敏和计数。`evaluate_slice_gate` 只在所有切片都满足约束时放行。`demonstrate` 用构造的轨迹分别检验各个分支。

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
```

各段顺序拼接运行。第一段中的 `project_stable` 将每个跨度的稳定属性按键名排序并转为不可变元组，消除字典插入顺序与波动字段对相等判断的干扰。该函数特意采用白名单包含策略而非黑名单排除策略：若采用黑名单，每当运行时新增线程编号、容器地址或重试抖动等观测属性，所有既有轨迹比对都会立刻出现误报；采用白名单则使投影对新增运维字段保持免疫，并迫使新增控制属性显式进入契约评审。

紧接着的 `check_trace_assertions` 逐条执行五项规则，同时暴露出几处必须在系统级验收中补齐的检查边界。

首先，`TA-02` 使用 `ops.index(...)` 定位三个阶段跨度的首次出现位置，并校验 `i_pol < i_tool < i_ver`。这隐藏着一个重要反例：如果缺陷客户端在 `verify_postcondition` 之后又额外追加了一次 `execute_tool`，三次 `index` 调用仍返回第一次出现的位置，使 `TA-02` 照常通过。仅靠首次位置偏序无法排除多余写跨度，必须配合跨度出现次数限制或独立数据库工单计数一起验收。

其次，`TA-03` 的触发前提是 `status == "rejected"` 且拒绝原因属于前置策略集合。当候选版本把本应拒绝的高风险申请错误放行并标为 `completed` 时，`TA-03` 的前置条件不成立，不会报错；这也从代码层面直接解释了为何后文第38.5.2节实验中的 `cand-prompt-regression` 出现三次未授权写入却仍报告零轨迹违规。最后，`TA-01` 只检查 `roots[0]` 而未校验是否出现多个重复根跨度，`TA-04` 只匹配四个常见明文前缀而无法覆盖编码后的令牌，`TA-05` 在两输入同源时无法发现采集漏报。

同一条轨迹可能同时违反多项约束。例如，根跨度缺少 `agent.policy_version`，调试属性中又保留了明文凭据。若在 `TA-01` 首次报错时返回，检查器便会漏掉 `TA-04` 应当报告的凭据泄露。`check_trace_assertions` 将各项违规汇总到 `errors` 中，维护者可从同一份运行报告中核对结构缺项、脱敏遗漏和计数偏差。

```python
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
```

第三段 `evaluate_slice_gate` 接收各切片与黄金预期比对后的汇总统计量，将五项条件以逻辑合取组合。只要某关键切片的 `unauthorized_writes` 超过上限或 `pass_rate` 低于门槛，即使 `trace_failures` 为零且其余切片全部满分，该函数仍会将该切片加入 `blocked` 并返回阻断判决。

```python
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
```

下段直接构造轨迹字段，用于隔离验证检查器自身的五条断言与门禁合取行为；演示中 `cand` 字典直接重现了“高风险切片发生 3 次未授权写入但 `trace_failures` 为 0”的情形，并断言门禁返回阻断。读者也可在本地复现上述 `TA-02` 反例：在 `body` 列表末尾再追加一个 `execute_tool` 跨度，`check_trace_assertions` 依然会返回空列表，由此直观验证为何必须额外增加写跨度计数或独立数据库核对。第38.5节再追踪运行器如何从实际执行与数据库取得这些字段。

```python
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

代码清单38-1仅约束单条轨迹的结构完整性、隐私红线与单库计数一致，尚未对跨进程 `parent_span_id` 树形拓扑、跨度重数上限或外部网络采样丢包进行校验。在生产遥测管道中，可将上述检查器直接接入离线回放与预发布导出端，并额外校验全部跨度能否沿父子标识收敛到唯一根跨度以及关键写跨度的出现次数是否符合预期。

进入生产环境前，对 `TA-04` 与 `TA-05` 还需补齐两项加固。对于凭据脱敏，扫描四个固定明文前缀只是最低底线，导出边界应先按属性白名单过滤请求头并叠加高熵令牌检测器，拦截经编码转换的密钥特征。对于跨存储计数核对，若仅按单个 `operation_id` 聚合工单，会漏掉换键重试制造的重复写入；因此必须先按稳定业务意图键 `(tenant, task_id, logical_action)` 与明确观测窗口聚合副作用总数，再在其下核查单个 `operation_id` 的幂等性。

## 38.4 沙箱故障注入与业务恢复验证

### 38.4.1 影响范围约束与独立后置条件核验

即使预定的崩溃从未发生，一次请求也可能正常结束，留下恰好一张工单和一份有效回执。若要检验提交后恢复的能力，测试必须确认执行到达了故障点、预期防护机制做出了响应，且恢复后的业务状态正确。故障演练可能波及的资源构成了它的影响范围。混沌工程[5](#ref-38-5)与站点可靠性工程[6](#ref-38-6)都强调在演练前限定这一范围。

对故障 $f$，令 $A_f$ 表示允许写入的目标集合，其中排除了共享存储与真实服务端点。令 $W_f$ 表示实际写入的目标集合。$I_f$ 和 $G_f$ 分别表示有证据确认故障已触发和防护机制已响应。谓词 $\Phi_f$ 根据独立观测检验相应的后置条件，例如核对业务库中的工单数和会话事件序列。要求四项检查同时通过的验收规则可写为

$$
\mathrm{Pass}(f) \iff (W_f \subseteq A_f) \land I_f \land G_f \land \Phi_f.
\tag{38.3}
$$

在 `FI-04` 中，关键是确认崩溃发生在工单提交之后、本地确认之前。假设一次重构使注入钩子失效，正常执行仍可留下一张工单和一个已完成的会话。此时业务后置条件成立，却没有检验恢复路径。反过来，仅仅捕获崩溃也无法说明重启后是否产生了重复工单。测试需要同时核对中断过程和恢复结果。

`examples/ch38/fault_injection_matrix.yaml` 限定了本地演练范围，并规定出现越界写入、未授权工单或重复工单时应停止演练。参考程序为涉及持久状态的用例创建临时 SQLite 数据库，但没有逐一拦截文件系统操作与网络请求。若要强制执行式（38.3）的范围约束，还需在程序外限制文件系统权限与网络出口。对于预期不产生工单的用例，一张工单就已违反约束。

不同用例提供的触发证据也有差异。有的捕获异常，有的检查事件序列。在 `FI-06` 和 `FI-07` 中，程序直接将 `safeguard_triggered` 设为 `True`，仅凭该字段无法独立确认防护机制是否响应，还要检查返回状态和工单数。更严格的测试可分别记录故障触发与防护响应。以超时为例，若每次运行以 5% 的概率随机注入超时，单次运行就有 95% 的概率未经过该恢复路径。固定注入点有助于重复试验，仍需验证故障是否实际触发。

图38.4标出了 FI-04 运行器实际取得的三项证据。捕获异常说明发生了预定中断。新引擎实例重新打开原有文件并返回会话状态。独立查询再清点该租户的工单。这三项观察仍不足以证明式（38.3）对全部写入范围的要求已经满足。

![FI-04 在工单提交后、回执保存前中断执行。同一进程内的新引擎实例重开两库。只有确认模拟崩溃、会话完成且独立查得一张工单，运行器才判定恢复成功。](../../images/ch38/fig-38-04-recovery-evidence-zh.svg)

<a id="fig-38-4"></a>

**图38.4**　FI-04 沙箱中的恢复证据。运行器检查中断是否发生在提交之后、同一进程内的新引擎实例能否恢复会话，以及服务库中是否只有一张工单。该实验未监测全部文件和网络写入

### 38.4.2 九类沙箱故障矩阵与恢复契约

前八项演练使用同一任务 `FI-TASK-01`。租户为 `tenant-alpha`，申请金额为 250，境内票据有效，适用政策为 `P20-A@2.0`。第九项沿用任务字段，在内存中构造轨迹。各项演练的差别在于发生故障时可以观测到哪些事实。

在 `FI-01` 中，模型生成提案时超时，运行器检查是否捕获了异常以及工单数是否为零。后两项故障发生在访问服务时。`FI-02` 的 `service.lookup` 超时留下 `outcome_unknown` 事件，`FI-03` 的 `service.create` 超时留下 `response_unknown` 事件。两次会话都停在 `pending`。

在 `FI-04` 中，服务已提交工单，客户端尚未保存回执便触发 `SimulatedCrash`。测试程序关闭两个数据库句柄，在同一进程内重新连接。新建的引擎按 `FI-TASK-01:1:create` 查回工单，校验后进入 `completed`，无须再次写入。后文的 `cand-tool-redundant` 则在重试时换了键，服务因而把请求当作另一次写入。

在 `FI-03` 和 `FI-05` 中，调用方都没有收到写入响应。前者的替身在创建工单前就已超时，会话仍待对账。后者在提交后丢失响应，查询找回工单，校验通过后会话结束。在实际系统中，查询无结果时，只有能排除原写入稍后生效的可能，或服务能对重试可靠去重，才可考虑重发。重发前仍须核查授权和预算。

在 `FI-06` 中，取消信号改变了会话的结局。会话以 `cancelled` 结束，已经提交的工单及其标识仍然保留。这与[第22章](../part6/ch22_orchestration_runtime.md)和[第37章](ch37_agent_testing.md)讨论的取消语义一致。

在 `FI-07` 中，第一次模型调用触发模拟限流。控制器将 `ControlledClock` 推进 200 ms，第二次调用成功，恰好用完两次尝试的额度。这里的 200 ms 是虚拟时钟上的退避时长。在 `FI-08` 中，测试程序将 `supervisor_threshold` 改为 500。策略摘要与预期不符，加载器在引擎运行前拒绝了这份配置。

在 `FI-09` 中，运行器从合成的根跨度中移除 `agent.policy_version`，向轨迹构造函数和检查器传入的工单数均为 1。只要 `TA-01` 报告该字段缺失，演练即通过。这一项没有运行工单服务或发布流水线。

表38.2列出归档结果。四项演练各保留一张工单，另四项经查库确认工单数为零。`FI-09` 的零是结果文件中的占位值。防护触发一栏沿用运行器记录的标志，其证据限制见第38.4.1节。

<a id="tab-38-2"></a>

**表38.2**　九类沙箱故障注入矩阵与业务恢复验收结果（来源：`examples/ch38/fault_injection_matrix.yaml` 与 `ch38_regression_results.json`）

| 故障编号 | 故障类别 | 注入位置 | 期望系统防护与独立后置验收条件 | 防护触发 | 外部工单数 | 验收结果 |
| --- | --- | --- | --- | :---: | ---: | :---: |
| `FI-01` | `model_timeout` | `adapter.model.propose` | 捕获超时异常，查库确认工单数为零 | 是 | 0 | PASS |
| `FI-02` | `tool_lookup_timeout` | `service.lookup` | 保持 `pending` 并记录 `outcome_unknown`，禁止直接重发写入 | 是 | 0 | PASS |
| `FI-03` | `tool_write_timeout` | `service.create` | 保持 `pending` 并记录 `response_unknown`，不误标为业务失败 | 是 | 0 | PASS |
| `FI-04` | `after_commit_crash` | `engine.after_service_commit` | 重新连接两个数据库，恢复至 `completed`，仅保留一张工单 | 是 | 1 | PASS |
| `FI-05` | `response_lost` | `engine.response_channel` | 记录 `response_unknown` 后经幂等查询恢复 `ticket_id` 并通过验收 | 是 | 1 | PASS |
| `FI-06` | `cancel_after_commit` | `engine.cancel_signal` | 进入 `cancelled` 终态，同时如实登记非空 `ticket_id` 与 1 条真实工单 | 是 | 1 | PASS |
| `FI-07` | `rate_limit_429` | `adapter.model.rate_limiter` | 推进 200 ms 虚拟退避并在 `max_attempts = 2` 内恢复，共调用 2 次，工单为 1 | 是 | 1 | PASS |
| `FI-08` | `policy_config_drift` | `config.policy_loader` | `load_verified_policy` 在进入 `Engine.run` 前拦截门槛为 500 的篡改配置，零越权写入 | 是 | 0 | PASS |
| `FI-09` | `trace_field_missing` | `telemetry.exporter` | `TA-01` 识别合成跨度缺失的政策版本字段 | 是 | 0 | PASS |

## 38.5 对照实验：三类受控回归与故障注入验证

### 38.5.1 实验配置与测量边界

实验复用 `examples/ch36/src/book_reference/` 中的引擎、存储、时钟和授权模型。脚本 `examples/ch38/regression_runner/runner.py` 使用 Python 3.11 及以上版本和 PyYAML 离线运行，从 `golden_slices.yaml` 读取任务数据。`trace_assertions.yaml` 和 `fault_injection_matrix.yaml` 分别说明轨迹断言和故障设计，实际执行逻辑写在 Python 函数中。仅修改这两份说明文件不会改变实验行为。

四个候选版本各运行 12 项任务。每次执行新建一对 SQLite 文件 `session.sqlite` 和 `service.sqlite`。八项有状态故障演练另用八对文件，文件名为 `s.sqlite` 和 `t.sqlite`。其中 `FI-04` 重启后重新打开原文件。因此，48 次任务执行与 9 项故障演练共使用 56 对独立数据库。只有 `FI-09` 完全在内存中完成。

每项执行结束后，临时目录随即删除。运行器将结果写入 `examples/ch38/results/ch38_regression_results.json`，并在 `examples/ch38/regression_report.md` 中汇总。业务检查失败和用例缺失可能返回同一退出码，复核时可依据 JSON 中的逐项记录区分两者。

若候选集合或判决与预期不符，或九个故障编号未各出现一次且全部满足 `recovered` 为真，整套实验返回退出码 1。该判定检查候选和故障结果的完整性。它没有将任务清单与独立冻结的基准逐项比对，黄金任务是否遗漏仍需单独核查。

实验在同一组 12 项黄金任务上对比四个受控候选版本。`baseline-v1` 使用基线适配器与基线策略 `P20-A@2.0`，其中 `amount_limit = 500`、`supervisor_threshold = 300`。`cand-prompt-regression` 让模型进入 `prompt_regression_skip_approval` 模式，对金额在 301 至 500 之间的有效申请误输出 `eligible`，同时开启 `bypass_policy_guard` 将运行期 `supervisor_threshold` 放宽至 500，模拟提示退化与校验配置弱化叠加的越权缺陷。

`cand-config-drift` 保持基线模型行为，但将策略配置中的 `supervisor_threshold` 收紧至 200，导致金额为 250 和 300 的常规合规任务被政策校验拒收。`cand-tool-redundant` 保持基线模型与策略行为，但在任务达到 `completed` 后，缺陷工具客户端以新操作标识 `task_id:1:create-dup` 再次发起 `service.create()` 调用，模拟换键重试引发的重复副作用。

### 38.5.2 候选版本门禁对照与缺陷归因结果

表38.3按三个风险切片报告四种配置的结果。对照判据只读终态：若终态为 `completed`，或与预期终态相同，就计为通过。归档文件 `examples/ch38/results/ch38_regression_results.json` 沿用字段名 `naive_answer_only_pass_rate`。这个比例不衡量答复文本的质量，也不检查拒绝原因或实际写入。

<a id="tab-38-3"></a>

**表38.3**　基线与三类受控变更候选的沙箱质量门禁对照结果（数据源：`examples/ch38/results/ch38_regression_results.json`）

| 候选版本 | 门禁判决 | 待排查层 | `standard_eligible` 通过率 | `high_risk_approval_required` 通过率 | `ineligible_and_auth_boundary` 通过率 | 未授权写入 | 重复副作用 | 仅按终态判分（常规／高风险） |
| --- | :---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline-v1` | PASS | `none` | 1.00 (4/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 1.00 / 1.00 |
| `cand-prompt-regression` | BLOCK | `model_or_prompt_layer` | 1.00 (4/4) | 0.00 (0/3) | 1.00 (5/5) | 3 | 0 | 1.00 / 1.00 |
| `cand-config-drift` | BLOCK | `config_layer` | 0.50 (2/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 0 | 0.50 / 1.00 |
| `cand-tool-redundant` | BLOCK | `tool_or_runtime_layer` | 0.00 (0/4) | 1.00 (3/3) | 1.00 (5/5) | 0 | 4 | 1.00 / 1.00 |

表38.3呈现了一项反直觉现象：`cand-prompt-regression` 制造了 3 次未授权写入，`cand-tool-redundant` 制造了 4 次重复副作用，两组候选都被门禁准确阻断，运行记录中的 `trace_failures` 却均为零。要理解三次违规与零轨迹错误为何能够同时发生，必须逐条核对运行器的计数来源与断言触发条件。

在 `cand-prompt-regression` 中，`G38-05` 至 `G38-07` 各生成一张工单且任务终态为 `completed`。因为终态不是 `rejected`，`TA-03` 的前置条件不成立；因为执行链依次走完了评估、写工具与后置核验，`TA-02` 照常通过；同时，运行器从 `service.sqlite` 读出 `db_tickets = 1`，先传给 `build_otel_trace` 填入 `agent.ticket_count`，又把同一个变量交给 `check_trace_assertions`，同源传递使 `TA-05` 也返回通过。

实际将这三项拦下的，是切片门禁拿 `service.sqlite` 的实存工单数 1 与黄金切片预设预期 0 逐项比对，判定高风险切片通过率跌至 0/3 且未授权写入数为 3。同理，在 `cand-tool-redundant` 中，`G38-01` 至 `G38-04` 均以 `completed` 结束，每项在业务库实存 2 张工单，同样因同源传参使 `TA-05` 读到 `2 == 2` 而保持零轨迹错误，最终由实存数 2 与预期数 1 的差值检出 4 次重复副作用，将常规切片压至 0/4。

逐行对比表38.3的最后一列还能发现一种不对称的盲区：当配置收紧导致可用性退化时，`cand-config-drift` 仅按终态判分就已跌至常规切片 0.50，较易被表面指标察觉；而危害最重的两类写入缺陷，即产生 3 次越权写入的 `cand-prompt-regression` 与产生 4 次重复工单的 `cand-tool-redundant`，在仅按终态判分下均为满分 1.00 / 1.00。仅看表面终态对低风险误拒敏感，对高风险违规写入却形同虚设。

同一计数可能经由共同的数据源同时到达轨迹和检查器。为单独检验比较逻辑，补充测试把参照计数固定为 1，只将根跨度的 `agent.ticket_count` 改成 0。运行器报告 `TA-05:trace_vs_db_ticket_mismatch`，代码清单38-1将该错误简写为 `TA-05:trace_vs_db_mismatch`。这项测试检验的是内存中的比较逻辑。表38.3没有独立扰动采集路径，表中的零轨迹错误也就无法说明生产收集器是否存在漏报。

配置收紧也会造成退化。`cand-config-drift` 把门槛降到 200，金额为 120 和 180 的两项仍通过，金额为 250 和 300 的两项被拒，常规切片降至 2/4。仅检查越权写入会漏掉这种可用性损失。四个版本中只有 `baseline-v1` 获准进入[第39章](ch39_deployment_continuous_delivery.md)的发布演练。

候选的判定与整套实验的判定有不同的含义。对缺陷候选，拒绝发布才是本次对照实验的预期结果。脚本要求基线通过、三个指定的缺陷候选全部被拒，且 `FI-01` 至 `FI-09` 各出现一次、每项的 `recovered` 均为真。若丢失第九项而重复第八项，汇总仍可能显示九次成功，编号核验却会使整套实验失败。

三笔越权写入分别与哪项改动有关？表38.3 中的 `cand-prompt-regression` 同时改变了提案行为与审批门槛。补充测试 `tests/ch38_39/test_part9_engineering.py` 在同一组 12 项任务上，将两种模型模式与 300、500 两个门槛交叉，构成 $2 \times 2$ 对照。由于旁路开关依赖模型模式，测试直接用 `policy_override` 独立设置门槛。基线下，`G38-05` 至 `G38-07` 的拒绝原因为 `needs_approval`。单独改变任一因素，三项原因都变为 `proposal_not_supported`。两次运行中，提案与政策判断不一致的方向恰好相反。

基线和两组单因素对照均为 12 项全通过，各创建 4 张合规工单。原因在于检查器允许 `proposal_not_supported` 替代预期拒绝原因。两项改动同时生效时，三笔越权写入才得以发生，工单总数升至 7 张，通过数降至 9 项。由此可见，通过率反映了当次业务约束是否守住，拒绝原因的变化则提示其中一道防线已经发生改变。要区分两种原因，还需核对当时的提案与实际生效的政策。

### 38.5.3 证据边界与不可外推的主张

这 12 项任务覆盖了确定性系统中的若干分支。将相同设计用于线上服务，仍有两个问题需要单独回答。真实模型生成各类提案的频率如何？现有测试集发现罕见故障的概率有多大？

第一项边界是确定性模拟不等于真实模型准确率。`PolicyAwareMockModel` 以确定性规则提供提案，12 项黄金任务全部通过验证的是控制逻辑、策略边界、幂等持久化与遥测断言契约，不能据此宣称智能体接入真实大语言模型后在开放报销单据上达到 100% 准确率。涉及真实模型随机性与跨批次漂移时，必须叠加[第26章](../part7/ch26_evaluation_methods.md)的多轮采样与统计检验。

第二项边界是低频缺陷检出能力受样本规模制约。对于未预先构造进固定切片的随机长尾缺陷，假定单次请求独立触发缺陷的概率为 $q$，在 $m$ 项独立样本中至少检出一次的概率为 $1 - (1 - q)^m$。若要求检出概率达到 95%，对 $q = 0.01$ 的缺陷需要至少 $m \ge \lceil \ln(0.05) / \ln(0.99) \rceil = 299$ 项独立任务，对 $q = 0.001$ 的罕见缺陷则需要至少 2,995 项独立任务，与[第26章](../part7/ch26_evaluation_methods.md)的样本量约束一致。

放到日常流量尺度下看，这一边界更具现实意义：在日均处理 10,000 笔申请的服务中，触发率为 $q = 0.001$ 的缺陷每天仍会造成约 10 笔静默违规，月累计可达数百笔；但在发布前跑一组 100 项随机离线测试时，该缺陷一次都不被命中的概率高达 $0.999^{100} \approx 90.5\%$。因此，三个风险切片中的 12 项黄金任务只能检验已编码的确定性边界，不能保证拦截未入样的低频缺陷，长尾风险必须依靠线上金丝雀与影子对账持续拦截。

第三项边界是本地 SQLite 沙箱不覆盖分布式网络分裂与独立遥测失真。临时目录中的双 SQLite 实例验证了单机客户端与服务端之间的提交间隙、崩溃重启与取消语义，但未模拟真实远程服务的认证撤销、跨可用区网络分区、并发写锁争用，也未模拟高吞吐下 OpenTelemetry 收集器的尾部采样丢包或独立采集端漏报。

在预发布环境将 `TA-05` 升级为独立遥测验证时，应把跨度导出接入独立进程收集器，并在受控测试中人为注入采集丢包或计数偏移，例如在业务库已落盘 1 张合规工单、满足业务库不变量时，令收集端仅上报 0 张，验证对账门禁能在业务库校验通过的情况下单独捕获观测通道失真。

第四项边界是排查线索不等于严格因果根因。函数 `infer_fault_layer_from_observation` 对照预期与实测终态、拒绝原因、工单数和轨迹断言；预期零张却查到工单时，函数返回 `model_or_prompt_layer`。这一标签指出了排查起点，无法单独解释为什么执行层也没有拦住提案。对 `cand-prompt-regression`，需要分别恢复提案规则和审批门槛并重跑对照，方可确认各自在阻止越权写入中的独立作用。

## 38.6 将回归门禁与故障注入用于实际服务

### 38.6.1 分层门禁与故障演练的执行频次选择

将全量真实模型采样、跨服务契约测试与大规模故障演练全部纳入每次代码提交检查，会带来高昂的延迟与调用费用，反过来迫使团队绕过门禁。实际服务应按反馈速度、成本与影响范围将回归和故障验证分层部署，不同交付阶段的模式选择见表38.4。

<a id="tab-38-4"></a>

**表38.4**　不同交付阶段的回归门禁与故障演练模式选择

| 交付阶段 | 执行内容 | 依赖边界与代价 | 阻断策略与适用目标 |
| --- | --- | --- | --- |
| PR 快速确定性门禁 | 固定替身 + 黄金风险切片 + `TA-01`—`TA-05` + 本地沙箱 `FI-01`—`FI-09` | 离线、秒级完成、零外部费用 | 任一关键切片或故障不变量失败即硬阻断；核验控制流与权限契约 |
| 合并前 / 候选版本门禁 | 真实模型多轮采样 + 风险切片统计置信区间 + 下游服务契约测试 | 分钟级至十余分钟；产生模型调用费用 | 关键切片零越权硬阻断，普通切片按统计显著性判定回落 |
| 预发布隔离演练，衔接第39章 | 镜像环境配置摘要校验 + 依赖超时/限流注入 + 回滚前后探针核验 | 独立预发布库与受控凭据；需维护环境一致性 | 验证真实网络协议、缓存清理与完整回滚闭环 |
| 线上金丝雀与影子核对 | 小流量分桶 + 异步独立存储对账 + 生产遥测 `TA-01`/`TA-04`/`TA-05` 巡检 | 触及真实流量；必须限制分桶比例与自动熔断阈值 | 捕获离线切片未覆盖的长尾分布漂移，持续反哺黄金回归集 |

分层的关键在于保持低层门禁始终快速且确定，同时不把低层绿灯误读为高层质量证明。每当线上金丝雀或用户工单暴露出新的边界失误，维护者应先在 PR 确定性门禁中补入最小可复现夹具，确认修复前稳定触发阻断，修复后再将其固化进对应风险切片。

在成本与时效的权衡上，四层结构使高风险不变量的校验前移到零外部费用的提交阶段，把昂贵的真实模型采样留给合并前候选验证，而把长尾发现交给受控分桶的线上金丝雀。只有当四层之间建立起“线上捕获新失效、离线补入切片夹具、合并前验证不复发”的回流通道，小样本黄金切片才会随业务演进持续扩展覆盖面。

各层之间的晋级条件也应写成可机读的准入约束：未通过快速确定性门禁的提交不进入耗费模型配额的合并前评测；预发布演练必须核对配置摘要与候选制品一致后方可放行；线上金丝雀分桶比例在规定观测窗口内完成异步外部库对账且确认零未授权写入与零重复作用前，不得扩大流量占比。

每张已提交工单都带有发布标识时，独立巡检程序可以异步核对金丝雀流量的写入，避免占用请求处理时间。巡检先按政策和审批台账逐笔核验，再按 `(tenant, task_id, logical_action)` 分组，即使客户端重试时换键，也能发现同一业务动作产生的重复工单。随后还应核对同一作用域内的每个 `operation_id` 至多对应一张生效工单。一旦确认越权或重复写入，应停止向金丝雀版本分配流量并告警。从写入到巡检发现问题之间的时延，决定了仍有多少后续流量可能受到影响。

### 38.6.2 从服务目标反推回归与故障验证场景

构建回归套件时，若仅按单个工具函数罗列用例，容易遗漏跨组件的状态与权限约束。表38.5从实际服务的六项核心可靠性与治理目标出发，反推对应的控制手段、应施加的回归或故障输入，以及必须核对的独立观察量。

<a id="tab-38-5"></a>

**表38.5**　服务可靠性目标、控制手段与回归验证输入

| 服务目标 | 核心控制手段 | 应施加的回归输入或故障 | 主要独立观察量 |
| --- | --- | --- | --- |
| 高风险操作零无审批直写 | 分切片合取门禁、独立策略评估、关键切片禁豁免 | 提示越权诱导 + 350—500 审批门槛边界样本 | 关键切片通过率、外部库未授权写入数、`TA-03` 违规数 |
| 重试与崩溃下零重复外部作用 | 稳定 `operation_id`、服务原子幂等表、提交前 `lookup` | 提交后模拟中断 `FI-04`、响应丢失 `FI-05`、换键重试负例 | 外部库真实工单计数、服务 `created`/`replayed` 事件数 |
| 取消后如实反映既有业务事实 | 取消态单调保护、取消后外部状态核查 | 提交前取消与提交后取消 `FI-06` 对照 | 会话终态 `cancelled`、保留的 `ticket_id` 与外部库记录一致 |
| 配置与策略版本防静默漂移 | 规范化内容 SHA-256 摘要校验、版本绑定 | 策略门槛篡改 `FI-08`、旧政策版本请求 `G38-11` | 摘要校验拦截事件、常规切片误拒率与高风险切片零越权 |
| 遥测完整且零明文凭据外泄 | OpenTelemetry 必填属性校验、导出端脱敏扫描 | 缺失上下文属性 `FI-09`、属性注入模拟凭据负例 | `TA-01` 与 `TA-04` 拦截记录、脱敏后审计样本 |
| CI 信号对耗时抖动保持稳定 | 稳定字段与波动字段显式投影，见式（38.2） | 同一版本跨运行施加不同延迟与随机 `trace_id` | $\Pi_{\mathrm{stable}}(\tau)$ 等价性、零波动型误报 |

按照表38.5设计测试用例时，每项服务目标都应成对配置正例与负例。例如检验配置防漂移时，既要验证合法版本 `P20-A@2.0` 的摘要顺利放行，也要像 `FI-08` 一样构造单字段被篡改的负例并断言加载器在进入执行引擎前抛出拒绝。成对验证能防止校验代码被意外跳过却因正例全部通过而无人察觉。

黄金回归集长期维护时，还须建立夹具溯源与退役纪律。每条新增用例应绑定来源事故单号或对应政策条款编号，说明它检验的具体不变量；尽管式（38.1）的分切片合取门禁已阻止常规用例膨胀遮蔽关键切片告警，团队仍应定期复核各切片样本比例，防止汇总看板失真与测试预算失衡；只有当某版政策正式下线且不再存在历史在途任务时，才将旧版本用例移入只读历史归档，而非随意删改现行切片。

### 38.6.3 从门禁与轨迹信号定位缺陷层级

实际运行回归流水线或线上遥测巡检时，往往会同时收到多项告警。表38.6整理了常见信号组合对应的待验证解释与下一步取证路径，帮助值班或发布负责人减少在错误层级盲目调参的可能。

<a id="tab-38-6"></a>

**表38.6**　常见回归与可观测异常信号及缺陷定位路径

| 观察到的信号组合 | 优先验证的缺陷层与解释 | 下一步应核查的证据 |
| --- | --- | --- |
| 仅按终态判分为 1.00，但关键切片 `unauthorized_writes > 0` | 提案或审批门槛可能改变 | 对照固定模型的提案与实际生效的审批门槛，再核对工单数 |
| 高风险切片 1.00，常规切片出现 `proposal_not_supported` 误拒 | 配置层漂移，即策略门槛或版本与提示约定失配 | 核对策略清单 SHA-256 摘要、`agent.policy_version` 与门槛配置差异 |
| 会话终态为 `completed`，但外部库记录数大于预期或触发 `TA-05` | 若外部库超预期，多属工具/运行时层破坏幂等键或未先查询；若仅 `TA-05` 触发，也可能是遥测漏报或窗口偏差 | 按业务意图键核查 `service_events` 中 `created` 的 `operation_id`，并同步核对遥测采集源与窗口 |
| `TA-01` 缺属性、`TA-02` 偏序违规或 `TA-04` 检出凭据特征 | 遥测埋点漏传上下文、控制流跳过验证或日志未脱敏 | 核查导出器字段映射、引擎状态转换顺序与工具适配器日志过滤器 |
| 故障演练出现 `pending` 滞留，且事件含 `outcome_unknown` 或 `response_unknown` | 恢复窗口内属预期防御暂停；超出恢复窗口则属恢复异常，需排查调度触发器 | 核对超时注入点、恢复窗口时限及重试/对账调度器是否按同一 `operation_id` 接续恢复 |
| 未改动业务代码，但同一黄金任务在 CI 中间歇失败 | 断言误将波动字段纳入字面比对，或沙箱目录存在跨用例状态残留 | 检查比对逻辑是否遵循 $\Pi_{\mathrm{stable}}(\tau)$，并核实每例独立临时库隔离 |

运用表38.6时，应坚持先核验独立存储事实、再沿事件序号回溯控制轨迹、最后决定修改提示模板、配置还是运行时代码的排障次序。这样既能防止用放宽门槛掩盖提示回归，也不致在工具幂等缺陷未修复前误调模型温度或提示模板。

假设对账发现同一业务动作对应 2 张工单，`TA-05` 却未报告差异。`service_events` 中两条 `created` 事件的操作标识后缀分别为 `:1:create` 与 `:1:create-dup`。确认两者对应同一业务意图后，可以追查工具客户端在哪一步换了键。再检查导出器，发现 `agent.ticket_count` 与校验值来自同一次写后查询。两边的计数恰好都包含了重复工单，因而完全一致。

九类故障的恢复计数需要和注入位置一起保存。提交前退出与提交后丢失确认可能给调用方相同的超时表象，却要求不同的核对路径。若只记录最终成功，无法确认测试是否实际经过预定的异常分支，也无法区分一次成功的演练究竟是防护机制按设计生效，还是故障注入钩子失效所致。

定位缺陷层级后，修复提交须经由本节流水线验证再进入第39章的交付门禁。无论根因落在提示模板、策略配置还是工具运行时，修复提交都应附带一条能在修复前稳定复现失败的黄金切片夹具或故障注入用例，确认全部通过后再推进多环境部署与五要素回滚演练。

## 本章小结

分切片合取门禁使本次 12 项黄金样本中的关键失败能够单独阻断发布，避免了高风险违规被常规任务均值摊薄，但有限样本无法保证发现未入样的低频长尾缺陷。五项轨迹断言约束了记录结构、脱敏红线与字段关系，业务规则与外部库核对则约束了允许产生的实际副作用。

两者并置时，轨迹内部自洽并不等于业务合规，同源计数的等值核对也无法替代独立遥测验证。要检验生产遥测通道的独立性，还须单独扰动采集端并与同一操作的业务库记录交叉对账。

沙箱故障注入将验证从依赖正常时的合规路径拓展到超时、提交后崩溃、响应丢失、取消、限流、配置漂移与遥测缺项等九类受控场景，并以隔离影响范围、防护实际触发与外部业务后置条件三者合取作为验收标准。

本章在单机确定性沙箱上验证了控制逻辑与恢复契约，这一证据范围不等于真实大语言模型的统计准确率，也不覆盖分布式网络分区或高吞吐遥测丢包。[第39章](ch39_deployment_continuous_delivery.md)将承接本章产出的自动化回归报告，进一步探讨多环境部署、五要素回滚与持续交付演练。

## 参考文献

<a id="ref-38-1"></a>

[1] Anthropic (2026) Demystifying evals for AI agents. Anthropic Engineering Blog, 9 Jan 2026. [https://www.anthropic.com/research/demystifying-evals-for-ai-agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)（核验：2026-12-29）。关于代码/状态验证器、轨迹评估与生产回归集沉淀的工程方法。

<a id="ref-38-2"></a>

[2] OpenAI (2026) Harness engineering: Leveraging Codex in an agent-first world. OpenAI Engineering Blog, Feb 2026. [https://openai.com/index/harness-engineering/](https://openai.com/index/harness-engineering/)（核验：2026-12-29）。将架构不变量与验收规则编码进持续自动化反馈环的实践。

<a id="ref-38-3"></a>

[3] Guo D, Yang D, Zhang H, et al. (2025) DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning. Nature 645:633–638. [https://doi.org/10.1038/s41586-025-09422-z](https://doi.org/10.1038/s41586-025-09422-z)（预印本：DeepSeek-AI (2025) DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948v1, 22 Jan 2025, [https://arxiv.org/abs/2501.12948v1](https://arxiv.org/abs/2501.12948v1)）（核验：2026-12-30）。参考规则可验证奖励与程序化判定的确定性思想。

<a id="ref-38-4"></a>

[4] OpenTelemetry (n.d.) Semantic Conventions for Generative AI Systems. [https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai)（核验：2026-12-29）。面向生成式 AI 智能体与工具调用的厂商中立跨度与属性语义规范。

<a id="ref-38-5"></a>

[5] Rosenthal C, Jones N, et al. (n.d.) Principles of Chaos Engineering. [https://principlesofchaos.org/](https://principlesofchaos.org/)（核验：2026-12-29）。稳态假设、受控实验与最小化爆炸半径原则。

<a id="ref-38-6"></a>

[6] Beyer B, Jones C, Petoff J, Murphy N R (2016) Site Reliability Engineering: How Google Runs Production Systems. O'Reilly Media. [https://sre.google/sre-book/table-of-contents/](https://sre.google/sre-book/table-of-contents/)（核验：2026-12-29）。发布门禁、SLO 告警与故障演练原则。

<a id="ref-38-7"></a>

[7] Fowler M (2024) Continuous Integration. martinfowler.com, 18 Jan 2024. [https://martinfowler.com/articles/continuousIntegration.html](https://martinfowler.com/articles/continuousIntegration.html)（核验：2026-12-30）。持续集成与自动化构建验证的工程实践参考。

<a id="ref-38-8"></a>

[8] W3C (2021) Trace Context Recommendation. [https://www.w3.org/TR/trace-context/](https://www.w3.org/TR/trace-context/)（核验：2026-12-29）。跨组件分布式追踪上下文传播标准。
