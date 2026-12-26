# 英文稿交叉审阅意见 · 第 18–21、36、37 章及附录 C

学生 B · 2026-12-26 · [审阅版本 57dd8c3](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/tree/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca)

对照中文稿后，建议优先核对下面标出的 8 处。主要涉及实验结论能推到哪一步、租约何时失效，以及测试预期值从哪里来。附录 C 的事件样例通过了校验，只有一处表头措辞供参考。

各条都附有中英文原文链接。引文中的英文是建议写法，供负责章节的同学取舍。

### Ch18　多智能体角色与组织结构

#### 优先核对 · 答案标签的用途　[英文 L327](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch18_multi_agent_roles.md#L327) · [中文 L327](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch18_multi_agent_roles.md#L327)

英文只说这些标签作为验收输入，省去了“不能用于估计政策判断准确率”。读者需要知道，这里测的是组织流程能否传递并核验给定结果。建议在表 18.5 的说明后补一句。

> Because the expected decisions are supplied in advance, these cases cannot be used to estimate how accurately the system interprets policy.

#### 建议 · 批次耗时　[英文 L329](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch18_multi_agent_roles.md#L329) · [中文 L329](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch18_multi_agent_roles.md#L329)

“Its total time measures a sequential batch” 重复前句，未交代为什么要说明串行运行。建议替换末句。

> The batch time cannot be used to estimate throughput for concurrent root tasks.

#### 建议 · 保留可手算的输入　[英文 L404](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch18_multi_agent_roles.md#L404) · [中文 L404](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch18_multi_agent_roles.md#L404)

英文只保留最慢一路的 16，读者无法在本段复算总工作量 54。建议改写前三句。

> For T12, the three reads take 12, 14, and 16 ticks. With three independent read-only slots, a single agent can start all three at once. The last read finishes at tick 16. The remaining steps take 4 + 3 + 4 + 1 ticks in sequence, so delivery takes 28 ticks while total work remains 54 units.

### Ch19　多智能体通信与协调

#### 优先核对 · 租约到期时能否提交　[英文 L389](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch19_multi_agent_communication.md#L389) · [中文 L389](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch19_multi_agent_communication.md#L389)

“already past expiry” 对刚好到期的情况不够明确。[参考实现第 160 行](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/examples/ch36/src/book_reference/coordination.py#L160) 使用 `now >= min(job["lease_until"], job["deadline"])`。例如租约在第 6 刻到期，即使界面仍显示 leased，第 6 刻提交也应拒绝。建议替换第二句。

> Reject the submission if the authoritative clock has reached either the lease expiration time or the task deadline when the conditional update takes effect, even if the record still shows `leased`.

#### 建议 · 去重检查的对象　[英文 L299](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch19_multi_agent_communication.md#L299) · [中文 L299](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch19_multi_agent_communication.md#L299)

“A can submit an ID never seen before after B takes over” 中 before 和 after 连用，且提交的是消息。保留字段名方便读者对照协议。

> After B takes over, A may send a message with a previously unseen `message_id`. It passes the duplicate check, but A no longer holds the current grant. Check the assignment epoch, lease, task revision, and current state before accepting the submission.

#### 建议 · 重试的结果　[英文 L418](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch19_multi_agent_communication.md#L418) · [中文 L418](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch19_multi_agent_communication.md#L418)

“Candidate acceptance and closure remain single effects” 生硬，也没写清接收者该做什么。建议将末句改为操作指令。

> Do not accept the candidate a second time or restart the closure process.

### Ch20　集体推理、辩论与协商

#### 优先核对 · 理论概率与实测结果　[英文 L96](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch20_collective_reasoning.md#L96) · [中文 L96](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch20_collective_reasoning.md#L96)

第 94 行的 0.784 算得没问题，但它依赖三个判断者独立作答、每人正确率为 0.7 的假设。“The system’s gain needs actual evaluation” 容易预设一定有收益。建议保留首句，再说明这个算例的适用范围。

> The binary model therefore does not apply directly. The value 0.784 tells us what to expect under the assumptions of the example. Whether the policy assistant actually improves requires a separate evaluation.

#### 建议 · 多样性的判据　[英文 L102](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch20_collective_reasoning.md#L102) · [中文 L102](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch20_collective_reasoning.md#L102)

“Record realized differences in process” 太抽象，遗漏角色数量不能代表多样性。建议替换末句。

> Record how members actually differ in their conclusions, evidence sources, and decision procedures. Counting role names alone cannot establish diversity.

#### 建议 · 修订与权限　[英文 L242](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch20_collective_reasoning.md#L242) · [中文 L242](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch20_collective_reasoning.md#L242)

英文保留了两个字段的区别，但段首缺少本例最直接的后果。建议先补一句，再接身份和范围检查。

> Parsing a message successfully does not authorize the sender to withdraw another member’s candidate.

### Ch21　智能体感知与环境交互

#### 优先核对 · 对照实验的保护条件　[英文 L392](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch21_perception_environment.md#L392) · [中文 L392](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch21_perception_environment.md#L392)

英文保留了两组都可能没有错误作用的结果，删去了不能为了拉开差距而移除 O 组保护的要求。建议在段末补写。

> Keep the same atomic checks in both groups, even if neither produces an incorrect effect. The comparison can still show whether C recovers more tasks.

#### 建议 · 状态估计与真实位置　[英文 L394](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch21_perception_environment.md#L394) · [中文 L394](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch21_perception_environment.md#L394)

“C retains the actual position” 容易让人以为控制器能直接获得环境真值。中文说的是位置估计。“where lawful” 在这里也容易被当成法律问题。建议替换末句。

> After the failed move, C keeps its position estimate at (1,2), observes the grid again, and completes the remaining moves if the current state permits them.

#### 建议 · 明确表 21.6 分母　[英文 L434](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch21_perception_environment.md#L434) · [中文 L434](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch21_perception_environment.md#L434)

“five runs of ten tasks” 可以读成五次批量运行。直接给出每行的统计单位，与后文 10/50、5/50 对齐。

> Each row of Table 21.6 reports 50 trials for one environment and one policy. Each of the 10 tasks was run five times.

#### 建议 · 补回协议动作名　[英文 L116](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part5/ch21_perception_environment.md#L116) · [中文 L116](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part5/ch21_perception_environment.md#L116)

末句可直接点明错误记账的后果，方便读者对照接口。

> Logging every information-gathering action as a free `observe` call understates its cost and hides possible side effects.

### Ch36　参考实现架构、配置与可复现环境

#### 优先核对 · 独立验收　[英文 L167](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part9/ch36_reference_implementation.md#L167) · [中文 L167](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part9/ch36_reference_implementation.md#L167)

表格中 `inputs.expected` 一行把“独立审查预期值”变成了审查政策变化，还漏掉禁止用被测输出自动反填预期值的要求。这样做可能让错误结果成为自己的验收标准。建议替换末列。

> Review expected values independently whenever the rules change. Never populate them automatically from the output of the run under test.

#### 优先核对 · 可追溯性与 SLSA　[英文 L199](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part9/ch36_reference_implementation.md#L199) · [中文 L199](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part9/ch36_reference_implementation.md#L199)

中文明确限定了证据范围。英文保留定义，但没有明确说明本地 JSON 报告不能证明达到某个 SLSA 等级。建议在第二句后补写。

> These local JSON reports support traceability. They do not establish compliance with any SLSA level.

#### 建议 · 环境依赖　[英文 L223](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part9/ch36_reference_implementation.md#L223) · [中文 L223](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part9/ch36_reference_implementation.md#L223)

“determines standard-library SQLite version” 缺少限定词，“may need additional system requirements” 也有重复。建议分别改成下列两句。

> The Python build determines which SQLite version the standard library uses.
>
> If a live model or vector index adds system dependencies, document them alongside the baseline requirements.

### Ch37　智能体单元测试、集成测试与端到端测试

#### 优先核对 · 30 和 27 不能合并成独立样本量　[英文 L363](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part9/ch37_agent_testing.md#L363) · [中文 L363](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part9/ch37_agent_testing.md#L363)

现有英文末句只说两组测试覆盖同一状态逻辑，没有阻止读者将二者合计为 57 个独立业务任务。建议在段末补写。

> The 30 fixed cases and 27 three-step sequences exercise the same state logic in different ways. Counting them as 57 independent real-world tasks would overstate the evidence.

#### 优先核对 · 有限枚举的能力边界　[英文 L407](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part9/ch37_agent_testing.md#L407) · [中文 L407](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part9/ch37_agent_testing.md#L407)

表 37.4 末列 “Verifies declared bounded properties” 丢失了并发限制。建议让单独阅读这张表的读者也能看见边界。

> All specified properties held for the enumerated sequences. The check did not explore concurrent interleavings.

#### 建议 · 测试规模　[英文 L225](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/part9/ch37_agent_testing.md#L225) · [中文 L225](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/part9/ch37_agent_testing.md#L225)

建议补回选择场景和保留原因的要求，避免把 30 误当作通用验收门槛。

> Record the risk that motivates each additional case. The 30 cases in this suite do not set a minimum for other systems.

### 附录 C　接口、模式与事件轨迹

#### 可选 · 表头　[英文 L32](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/appendix_c_schemas.md#L32) · [中文 L32](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/appendix_c_schemas.md#L32)

“Locatable schema / version”和“Compatibility not to be assumed”不太自然。建议分别改为“Schema or version identifier”和“Compatibility limits”。

#### 已核对 · 事件样例　[英文 L94](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/en/appendix_c_schemas.md#L94) · [中文 L94](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/docs/zh/appendix_c_schemas.md#L94)

C.4 的 JSON 样例已通过仓库中的[第 23 章事件 schema](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/57dd8c35f9cb1dfd3ca07d1f357a408bc15391ca/examples/ch23/event_schema.json) 校验。第 113 行也交代了重复交付、载荷冲突、重放与外部事实的区别。建议保留这些说明。

## 本地核查

在上述版本上用 Windows 和 Python 3.12.7 直接运行第 36 章的基础复现入口，三个切片均通过。第 37 章测试目录下的 90 项 pytest 检查全部通过。这里统计的是 pytest 收集的测试项，和正文中的固定案例数、枚举序列数口径不同。

MkDocs 严格构建通过。第 18–21 章的实验按正文、表格和现有实现核对，未重新跑全套实验。
