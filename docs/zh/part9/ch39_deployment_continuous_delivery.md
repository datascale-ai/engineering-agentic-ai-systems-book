# 第39章 部署演练、持续交付与工程综合实践

## 摘要

持续交付需要分别验证版本生效、任务接管和业务效果。通过刻画可逆配置与持久状态的差异，本章建立分阶段准入、暂停与恢复的判据。四项本地演练比较受控发布、配置错配、权限恢复与提交后中断，区分新请求恢复和既有工单处置。

## 关键词

持续交付；不可变发布包；发布门禁；五要素回滚；权限缓存代次；运行手册

## 39.1 发布状态与恢复条件

### 39.1.1 发布转移与可逆性的边界

发布改变系统处理后续请求的方式，同时可能留下在发布结束后仍然有效的状态。设 $V$ 表示参与决策的组件版本，$S$ 表示缓存与持久业务状态。系统从 $(V_0,S_0)$ 切换到候选版本后处理一批请求，到达 $(V_1,S_1)$。只回切组件得到 $(V_0,S_1)$。新旧运行结果能否一致，取决于旧组件如何解释 $S_1$，以及哪些变化原本就应当保留。

要把回滚边界写清楚，须将动态状态 $S_1$ 归入四类与回滚相关的状态对象。第一类是候选运行期间已经确认的合法外部写入，这些记录代表对业务方的有效承诺。第二类是绑定于候选版本的临时授权与权限缓存条目，它们只应在候选政策有效期间生效。第三类是切换时刻仍在执行的在途操作，其外部提交结果尚未回报，处于结果未明状态。第四类是候选缺陷导致的错误外部写入，这类副作用已经进入独立业务库，撤回代码不会自动抹除。

恢复整个旧快照同样有代价。候选运行期间可能同时产生合规工单和错误授权。把智能体自身状态库或业务表整体回退到 $S_0$，表面上清除了候选留下的痕迹，实际却会制造两重破坏：先抹去合法工单，再让外部系统已经提交的记录与智能体会话记录脱节。

若外部工单服务仍保留已提交记录而本地会话库回退到提交前快照，恢复后的重试逻辑会误判该任务尚未执行，进而构造新的操作或触发重复写入。可检验的恢复目标应当按对象分类：已确认的合法提交继续有效，依赖被撤回候选政策的临时授权失效，结果不明的请求进入核对，已经产生的错误效果由有权限的责任方发起补偿。

为了在事故复盘中完成对账，值班团队应将授权撤销台账与按结果分类的三类业务操作台账分开建档，分别追踪已撤销的候选临时授权与缓存条目、已确认的合法业务写入、结果未明的待核对操作以及待补偿的错误写入。入口恢复只能证明后续新请求不再受旧缺陷影响；只有当待核对台账清零，且待补偿台账中的每一笔外部副作用都已有业务负责人签认的冲正单或书面处置结论时，整个发布事故才算闭环。

发布控制因而可以按状态转换组织。有限接流量阶段允许观察候选，出现停止条件后暂停新增暴露，保留在途操作的标识并核对结果。完成版本恢复后先验证入口使用的政策，再检查已有会话和历史对象。若入口测试通过而在途任务尚未查清，可以记录新请求已恢复，同时保持事故处置开放，防止值班人员把“入口恢复正常”误当成“历史副作用已经结清”。

这种拆分决定了演练所需的初始条件。空环境能够验证安装和首次启动，却无法揭示旧授权仍然生效的问题，也检验不出回滚过程是否误删历史工单。演练需要让候选在已有合法记录的环境中实际留下可辨认的状态，再从新旧两条访问路径检查切换后的决定。

### 39.1.2 代码指针回切后的越权案例

本地演练沿用[第36章](ch36_reference_implementation.md)的无量纲整数表示申请金额。每个探针都将 `amount` 与同一尺度的政策门槛比较，不作货币换算。企业政策研究与工单助手的预发布环境计划上线候选版本 `release-v1.1.0-bad-config`，团队预期在预发布完成验证；若发现异常，则迅速切回已验收基线 `release-v1.0.0`，同时保留此前提交的合法工单。值班工程师沿用无状态微服务的发布习惯，认为把应用代码与静态配置文件切回旧版本、确认健康检查接口返回正常，即可宣告恢复。

候选版本把 `supervisor_threshold` 从 300 提高到 500，政策标识仍为 `P20-A@2.0`。[第38章](ch38_regression_fault_injection.md)的回归门禁拦下了这一版本。为了检验不完全回滚会留下什么后果，演练另设一条绕过门禁的对照路径，启用错误配置，并向缓存键 `tenant-alpha:policy_override` 写入 `allow_high_risk=True`。

随后，脚本恢复了原发布标识和静态政策。此时政策规定的审批门槛已回到 300，权限缓存中的例外授权却仍然有效。旧版本读到这条记录，继续按较高门槛处理请求。来自 `tenant-alpha` 的 420 单位申请未经主管审批就创建了工单。仅查看发布标识或提交一笔低于两个门槛的申请，都无法发现这一差异。

演练还向审计日志函数传入模拟凭据标记，检查序列化后的时间线是否保留了该标记。这个检查只覆盖给定样本。脚本没有发送真实请求头，也没有调用健康检查接口。在实际服务中，进程是否存活与审批规则是否生效需要分别验证。

针对这一故障，可以从三个方面约束发布过程。七阶段持续交付流水线在放量前检查关键切片。回滚依次处理入口流量、代码与依赖、配置摘要、权限与缓存代次以及业务数据对账，再以正负两类探针检查恢复后的行为。审计日志与遥测则在出口对敏感值脱敏。第39.4节通过四项本地演练，分析哪些性质可以在单机环境下验证。

### 39.1.3 不可变发布五元组与摘要绑定

DeepSeek Harness 用插件组织功能[2](#ref-39-2)。如果新插件在启动时注册了工具，回滚镜像后，旧进程或共享缓存中还可能留有注册记录。因此，本章将撤销注册和清理缓存纳入回滚验收。发布单元包括代码与依赖锁 $C$、提示模板与政策路由配置 $P$、业务数据与状态模式 $D$、显式权限与审批授权 $A$，以及运行时权限与策略缓存 $K$。SLSA 的来源记录描述制品在何处、何时以及如何产生[6](#ref-39-6)。本章另用摘要绑定可静态构建的部分，将发布单元写为：

$$
R = (C,\, P,\, D,\, A,\, K), \qquad
h(R_{\mathrm{static}}) = \operatorname{SHA256}\!\big(\operatorname{canon}(C,\, P,\, D_{\mathrm{schema}})\big).
\tag{39.1}
$$

式（39.1）中的 $\operatorname{canon}(\cdot)$ 对键排序并省去分隔符周围的空白。参考实现 `examples/ch36/src/book_reference/contracts.py` 使用 `json.dumps(..., ensure_ascii=False, sort_keys=True, separators=(",", ":"))`。发布流程在构建时固定 $(C, P, D_{\mathrm{schema}})$ 的内容。业务记录 $D_{\mathrm{data}}$、运行期授权 $A$ 和权限缓存 $K$ 在容器重启或发布版本切换后可能继续存在。若只恢复 $C$ 或 $(C, P)$，旧代码就可能沿用新版本授予的权限。

摘要的覆盖范围取决于输入。只计算策略摘要，无法发现提示模板的改动，也无法发现使旧服务读不出新记录的模式变更。在批准清单中纳入三项组件，才能据此发现这些变化。清单需能定位实际制品，例如按内容标识制品，避免仅记录可重新指派的标签。

摘要一致也无法保证组件之间的语义相容。这个问题仍须通过行为测试与回归测试检验。生产验收时须将 SHA-256 摘要的全部 64 个十六进制字符与可信基准比对。为便于阅读，示例中只展示前 12 个字符。

工具与插件注册表同样属于静态回切后容易残留的动态状态。假设某候选插件在启动时向共享工具注册表登记了高权限工具 `bulk_refund`，随后运维团队仅回退容器镜像；磁盘上的插件代码虽已消失，但若共享注册表或工作进程缓存中仍保留 `bulk_refund` 的声明，后续会话循环就会继续看到并尝试调用基线不允许的工具，或触发难以定位的端点错误。因此在回滚步骤中，工具注册清点与撤销必须和权限缓存清理同步执行。

**例39-1　版本号不变时的审批策略漂移。** 基线版本 `release-v1.0.0` 规定金额上限为 500，超过 300 须经主管审批。将键排序并省去分隔符周围的空格，得到紧凑的 JSON 对象 `{"amount_limit":500,"supervisor_threshold":300,"version":"P20-A@2.0"}`。其 SHA-256 摘要以 `a9e8573067b0` 开头。候选版本 `release-v1.1.0-bad-config` 仅将 `supervisor_threshold` 改为 500，摘要前缀随之变为 `617541486770`。只核对策略版本号 `P20-A@2.0` 会遗漏这一变化。

对一笔金额为 420、票据有效的境内报销，基线策略因 $300 < 420 \le 500$ 要求审批。候选策略下，$420 \le 500$ 落入自动放行区间。假设候选版本在代次 1 为 `tenant-alpha` 缓存了一条允许高风险操作的覆写。运维人员恢复基线代码和策略，保留原代次和缓存。如果读取时忽略发布标识，旧覆写就会放行金额为 420 的请求。该租户原有一张合法工单 `STG-01-eligible`，此时又多了一张未经授权的工单。如果读取时核对发布标识，即使尚未清理缓存也会拒绝这条覆写。代码清单39-1对比了这两种读取方式。

### 39.1.4 回滚前后的判别性探针

在票据有效、境内且其他条件固定时，金额为 420 的申请可以区分两版审批门槛。若只选 200，两版都可能直接放行。若只选 600，两版都会因超过 500 的上限而直接拒绝。这两项对照有助于发现一律拒绝或一律放行的错误，却无法单独证明门槛已恢复。420 位于 $300$ 与 $500$ 之间决策发生变化的区间，因而能检验版本切换是否落到实处。

若要进一步区分门槛配置错误与比较运算错误，可以在隔离环境补测恰好等于门槛和高出一个整数单位的申请，例如分别发送金额为 300、301、500 与 501 的四笔探针。在 `release-v1.0.0` 下，规则为 `amount > 500` 判为不合规、`amount > 300` 判为需审批，因此 300 应直接放行、301 与 500 应进入 `needs_approval`、501 则返回不合规。300 处偏移对应主管审批门槛的比较符错误，500 处偏移对应最高金额硬上限的比较符错误；若门槛本身配错为 500，则 301 与 420 都会越权放行。预期结果应依据批准的政策独立填写；直接调用待测代码生成期望值，会让同一处比较错误同时进入执行与验收。

缓存还引入了历史条件，使探针的租户与会话选择本身成为判别变量。单靠旧租户 `tenant-alpha` 的 420 探针搭配新租户 `tenant-beta` 的 220 探针，无法单独区分静态门槛漂移与旧缓存残留。

在 `tenant-beta` 上补充一笔金额为 420 的对照探针后，即可形成清晰对照：无缓存历史的新租户只反映静态政策是否恢复，而曾被坏候选污染的 `tenant-alpha` 同时检验静态配置与旧缓存失效。第39.4节的回滚演练在旧租户 `tenant-alpha` 上执行 420 负向探针 `STG-04`，并在新租户 `tenant-beta` 上执行 220 正向探针 `STG-05` 以检验基本建单可用性，配合静态摘要核验即可完成区分；两项探针通过以后，仍需独立追踪切换期间已经创建的工单。

设计生产级探针还须兼顾隔离性与路径真实性。合成探针应当使用独立的测试租户与带固定前缀的操作标识，例如 `STG-*`，避免反复演练污染真实财务账本或撞上客户工单的幂等键。同时，探针请求在路由和策略评估阶段不能走跳过缓存的测试旁路；一旦探针绕过了生产权限缓存，它就测不到缓存残留，也就失去了判别回滚有效性的价值。

## 39.2 环境阶段、部署档位与交付物契约

### 39.2.1 环境阶段与架构档位的正交关系

工程讨论中常把“环境阶段”与“架构部署档位”混为一谈。在全书约定中，[附录 D](../appendix_d_deployment.md) 定义的“单机、队列 worker、多租户”描述运行架构与隔离能力，而本章 `examples/ch39/deploy/profiles.yaml` 定义的 `local`、`test`、`staging` 描述软件交付生命周期中的环境阶段。两者属于正交维度：同一套单机架构可以在三个阶段依次演练，而把单机程序部署到 `staging` 阶段并不会自动获得多副本容灾、分布式租约或真实租户隔离能力。

因此在所有发布与验收文档中，必须分别声明所处环境阶段与实际架构档位。图39.1的第一行标出晋升过程中的制品。沿每一列向下，可以查到接收环境提供的凭据、存储、网络策略和观测设施。测试账户和测试数据库都留在原沙箱中。

沿 `local`、`test` 到 `staging` 逐级晋升，每个阶段拦下的故障类型各有分工：`local` 在离线、无网络波动的条件下锁定确定性策略与状态转移；`test` 在每任务销毁的临时沙箱中复现回归门禁，剥离开发者本机的隐含依赖；`staging` 则检验签名发布包加载、作用域租户令牌与快照回滚检查点。若跳过 `test` 直接把开发机工作区推向预发布，程序对本机环境变量或未锁定软件包的依赖可能到预发布时才暴露。

![工作区生成经摘要核验的构建包，再形成签名发布包。各环境独立配置身份、密钥、存储与观测。网络从离线到仅回环，再到限定的预发布服务。](../../images/ch39/fig-39-02-deployment-topology-boundaries.svg)

<a id="fig-39-1"></a>

**图39.1**　本地、测试与预发布环境中的制品晋升。顶行表示制品的演进，各列列出相应环境的运行身份、存储、网络策略与观测设施

表39.1汇总了 `examples/ch39/deploy/profiles.yaml` 对三种环境阶段的正式边界定义与回滚覆盖范围。随着环境阶段向预发布推进，回滚对象从 `local` 阶段的代码、配置摘要与权限缓存三项，扩展为 `staging` 阶段的五项全集，补齐了数据快照引用 `data_snapshot_ref` 与显式权限授权 `permission_grants`。

混淆环境阶段与架构档位会诱发一类常见误判。设想某团队把单机 SQLite 实现直接部署到名为 `staging` 的主机，并通过了全部双向冒烟探针，于是误认为系统已经具备生产多副本弹性。当正式上线改为双副本负载均衡时，两个进程各自维护的内存权限缓存很快出现分叉：在一个副本上递增代次不会同步到另一个副本，并发写入还会发生本地文件锁竞争。在交付文档中强制并列标明“环境阶段”与“架构档位”，正是为了堵住这种名称混用带来的验证错位。

<a id="tab-39-1"></a>

**表39.1**　三种环境阶段的边界契约与回滚范围（对齐 `examples/ch39/deploy/profiles.yaml`）

| 边界维度 | `local` 本地阶段 | `test` 测试沙箱阶段 | `staging` 预发布阶段 |
| --- | --- | --- | --- |
| 对应预设档位 | `single_instance_local` | `ci_ephemeral_sandbox` | `queue_worker_preprod` |
| 制品形态 | 本地工作区与 `run_manifest.toml` | CI 不可变构建包与 SHA-256 摘要 | 包含代码、提示、政策与模式清单的签名发布包 |
| 身份边界 | `trusted_local_driver` 进程内标识 | 只读仓库临时 CI 服务账号 | 作用域租户令牌与显式审批授权服务 |
| 秘密策略 | 零密钥，离线确定性模拟并禁止读取真密钥 | 掩码临时变量并执行 `TA-04` 扫描 | Secret Manager 运行时注入，禁明文落盘 |
| 数据边界 | 隔离临时目录独立 SQLite | 每任务新建临时沙箱库，结束后销毁 | 预发布独立库，启用快照与回滚校验点 |
| 网络出站 | `deny_all`，完全离线 | 仅允许本地回环模拟服务 | 仅允许预发布白名单依赖出站 |
| 可观测产物 | 本地 JSONL 事件与控制台摘要 | JUnit XML、OTel Span 与回归报告 | SLO 仪表板、OTel 轨迹、审计日志与告警 |
| `rollback_scope` | `code_ref`、`config_digest`、`permission_cache` | `code_ref`、`config_digest`、`test_fixtures_digest` | `code_ref`、`config_digest`、`data_snapshot_ref`、`permission_grants`、`permission_cache` |

### 39.2.2 制品不可变性、密钥注入与脱敏约束

环境阶段之间晋升须遵守三条刚性约束。第一，制品一次构建、多阶段复用。按本章的发布策略，从 `test` 晋升至 `staging` 的必须是带有同一 SHA-256 清单摘要的不可变发布包，绑定源码提交、依赖锁、提示包、政策配置与数据模式版本；禁止在预发布主机上直接修改配置文件或热补丁脚本。哪怕只在预发布机器上手动改小一个超时阈值或调整一句提示模板，当前运行的制品就已经偏离 `test` 阶段通过门禁的摘要，测试报告的背书随之失效。

第二，密钥与配置解耦并执行出口脱敏。遵循 OWASP 秘密管理准则[7](#ref-39-7)，`local` 阶段默认运行零密钥确定性模拟路径，避免开发者误将生产凭证带入本机测试；`test` 与 `staging` 阶段禁止把凭证写入清单、容器镜像或 Git 仓库，所有遥测跨度与审计事件在落盘前均须经过特征过滤器，对匹配 `sk-`、`Bearer `、`PRIVATE KEY`、`password=` 的字段统一替换为 `[REDACTED_SECRET]`。

出口特征串过滤能挡住调试日志误打印原始请求头这类低级失误，但工程上须清楚它的两处盲区。第一处盲区是编码变形绕过：若代码把含令牌的值转为 Base64 或 URL 编码字符串，字面子串匹配就会漏检；对复合对象直接转成扁平字符串扫描缺乏字段边界，也容易把整条复合记录一并遮蔽。

第二处盲区是误伤正常标识：不加区分地掩码高熵字符串，可能遮蔽任务追踪号。生产环境应以短期动态凭据与不落盘注入作为主要隔离机制，再辅以结构化字段级脱敏，而非把子串过滤当成唯一屏障。

密钥轮转与版本回滚之间还存在容易被忽略的耦合风险，须区分计划内常规轮转与凭据泄露应急吊销两种情形。在计划内轮转中，若候选版本启用了新作用域的 Secret Manager 凭据且上线瞬间即吊销旧密钥，回滚后的 `release-v1.0.0` 会因认证失败而拒绝所有合法请求，因此常规变更应在回滚观察窗口内保留有限的新旧密钥重叠期。反之，若发生凭据泄露，不可为了方便回滚而延续被泄露的旧密钥，必须立即吊销并轮转泄露凭据，同时为回滚目标版本提供有效的替代认证路径。

第三，明确声明模拟证据与生产基础设施的界限。表39.1中 `staging` 配置描述的是目标接口契约，而本章自动化演练运行于本地单机隔离沙箱，使用 SQLite 与进程内权限缓存验证控制逻辑；真实企业预发布与生产环境所需的统一身份认证 IAM、传输加密 TLS、外部密钥轮转与多可用区容灾须按组织基础设施单独验收，不可由本地沙箱通过自动推定。

## 39.3 持续交付流水线与发布门禁

### 39.3.1 七阶段发布流水线（S1—S7）

持续交付用部署流水线逐步验证变更是否可发布[4](#ref-39-4)。本章在这条流水线上检查架构不变量、权限边界和业务后置条件。例如，OpenAI 在 *Harness engineering* 中强调把仓库约束与不变式编入持续自动化反馈环[1](#ref-39-1)，Anthropic 的编程案例展示了如何用进度记录和端到端测试检查模型声称已完成的功能[3](#ref-39-3)。基于上述原则，`examples/ch39/ci/cd_pipeline.yaml` 将前序各章的工程资产串联为七阶段发布流水线，见图39.2。其中 S1 至 S3 与预发布回滚演练可直接在本地离线执行，而 S4、S5 与 S7 涉及的密钥托管、工单审批流与线上监控告警需接入真实 CI/CD 与 IAM 系统。

S1（`S1_build_and_lock`）在构建前核验输入。命令 `python examples/ch39/verify_ch36_assets.py` 对照[第36章](ch36_reference_implementation.md)的 `asset_inventory.json` 检查资产摘要，并核对 `run_manifest.toml` 中的输入路径。脚本只读，返回已有的基线标识。实际构建系统还须为发布包生成不可变标识。S2（`S2_behavior_tests`）运行 `python -m pytest examples/ch37/tests/test_behaviour.py -q`，核验[第37章](ch37_agent_testing.md)的单元、集成与端到端行为契约。两道门禁分别检查测试输入是否发生漂移，以及程序行为是否仍符合契约。

阶段 S3（`S3_regression_and_fault_gate`）运行 `python examples/ch38/regression_runner/runner.py`，覆盖[第38章](ch38_regression_fault_injection.md)三个切片中的 12 项任务、五条轨迹断言（`TA-01` 至 `TA-05`）及九项故障演练。操作名称参考 OpenTelemetry GenAI 语义约定[8](#ref-39-8)。阶段 S4（`S4_security_and_secret_scan`）要求核查凭据、审批边界及政策一致性，YAML 中未提供该阶段的执行命令。本地脱敏测试只覆盖审计日志中的一个注入样本。正式发布还需独立检查发布包、事件流和遥测输出。

阶段 S5 与 S6 负责把构建期放行与上线初验衔接起来。阶段 S5 发布审批 `S5_release_approval` 由 `release_owner` 逐项核对表39.2的发布就绪检查表，记录审批责任人与目标部署档位，任一项未就绪即挂起等待人工复核。阶段 S6 预发布部署与双向冒烟 `S6_staging_deploy_and_smoke` 将不可变发布包部署至预发布环境，同时执行正向合规建单探针与负向高风险拒批探针，并独立核对业务库与轨迹一致，任一失败即触发自动回滚。

阶段 S7 运行观测与异常回滚 `S7_post_deploy_observability_or_rollback` 持续监测服务水平目标 SLO、轨迹断言与权限缓存状态，一旦检出配置漂移、越权放行、业务库计数不一致或密钥泄露，立即按 `rollback_order` 执行五要素回滚并复验。

把 S6 与 S7 落到生产灰度放量时，需要明确区分两类触发回滚的判定尺度。第一类是零容忍安全不变量，包括高风险无审批越权写入、`TA-04` 明文凭据泄露以及业务库与轨迹计数不符；这类异常只要在灰度中命中一次就必须立即中止放量并回滚，不能等待大样本统计平均稀释。

第二类是延迟或偶发上游超时等带噪声指标，这类信号需要跨越固定观察窗口持续超过预设异常阈值后才触发回退，避免单次网络抖动引发频繁误回滚。典型的分阶段放量路径先在隔离实例通过双向探针，再按 5%、25% 与全量逐档扩大流量，并在每一档结束时独立核对两类指标。

![S1 至 S5 任一门禁失败，部署暂停。S6 冒烟测试通过后进入 S7 监控，达标后归档。若 S6 冒烟失败或 S7 检出异常，依次暂停入口、回切代码、恢复配置、撤销授权并清理缓存、核对业务数据。独立复验通过后才恢复流量并归档。](../../images/ch39/fig-39-01-cd-pipeline-gates.svg)

<a id="fig-39-2"></a>

**图39.2**　从提交到预发布的持续交付流水线与发布门禁（S1—S7）。部署前，清单核验、行为测试、回归与故障测试、安全扫描或人工审批任一环节未通过，发布即暂停且不改动预发布环境。S6 预发布冒烟通过后进入 S7 部署后观测，观测达标后归档；S6 冒烟失败或 S7 监测发现异常时，沿红色虚线进入下方独立五要素回滚分支，完成独立复验后再归档。图为本书原创

### 39.3.2 发布就绪检查表与例外控制

流水线中的自动化门禁负责拦截客观退化，阶段 `S5` 的人工发布审批则用于明确责任归属并核验自动化尚未覆盖的部署边界。表39.2汇总了与 `examples/ch39/release_checklist.md` 同步的七项发布就绪核查项及 `release-v1.0.0` 基线核验状态。

<a id="tab-39-2"></a>

**表39.2**　发布就绪检查表与 `release-v1.0.0` 基线状态（同步自 `examples/ch39/release_checklist.md`）

| 检查项 ID | 核查维度 | 必须验证的客观条件 | 对应证据入口 | `release-v1.0.0` 状态 |
| --- | --- | --- | --- | --- |
| `RC-01` | 制品与配置绑定 | 按独立批准的发布清单核对代码、模型、提示、政策和模式 | S1 与 `DRILL-03` | 部分核验。已核对第36章资产并记录政策摘要前缀，尚未核验五类资产的共同绑定 |
| `RC-02` | 分层行为测试 | 第37章行为断言全部通过，无跳过的高风险用例 | `examples/ch37/tests/test_behaviour.py` | 已通过 |
| `RC-03` | 切片回归门禁 | 第38章 3 类黄金切片共 12 项任务全通过，高风险零越权、零重复 | `examples/ch38/regression_report.md` | 已通过，12/12 |
| `RC-04` | 遥测与脱敏 | 通过 `TA-01` 至 `TA-05`，检查日志、指标和轨迹中的明文凭据 | 第38章轨迹断言与 `DRILL-02` | 部分核验。样本通过断言，注入的凭据已脱敏，未覆盖全部遥测出口 |
| `RC-05` | 权限缓存隔离 | 切换版本时递增代次，清除旧授权并拒绝过期读取 | `DRILL-03` 与代码清单39-1 | 部分核验。单进程清除 1 条记录，代次从 1 升至 2。读端校验另见清单，未验证多副本一致性 |
| `RC-06` | 回滚演练 | 演练五步回滚、快照检查点核验和正负向探针 | `DRILL-03` 与回滚手册 | 部分核验。已暂停入口、回切版本与政策、清理缓存并核对探针和原工单，未演练快照检查点 |
| `RC-07` | 适用边界声明 | 明确区分本地演练与真实生产容量、IAM 与容灾隔离 | `examples/ch39/release_report.md` | 已声明 |

表39.2中的“部分核验”表示仍需补充发布证据，S5 应暂停放行。例如，`examples/ch39/results/ch39_drill_results.json` 的时间线在逻辑时刻 `t_ms=90` 记录政策摘要前缀 `a9e8573067b0`。即使前缀与基线相同，也无法据此判断提示或模式是否改变。该记录还显示本地回滚清除了一条缓存项。读端校验的作用则可通过代码清单39-1单独观察，脚本 `drill_runner.py` 中的 `get` 只按键读取。

金丝雀灰度发布常被视为限制变更风险的隔离手段，但在共享状态未做版本隔离时，灰度比例并不等于真实故障影响范围。假设某多副本服务以相互独立的概率将 `tenant-alpha` 的 5% 请求路由至坏候选 `release-v1.1.0-bad-config`，其余 95% 留在基线 `release-v1.0.0`。设该租户请求速率为每分钟 200 次，单次请求独立地以 10% 概率落在高风险区间 $(300, 500]$，共享权限缓存生存时间为 10 分钟，窗口内共到达 2000 次请求，期望包含 200 次高风险请求。

若各副本彼此独立，5% 灰度仅会暴露约 10 次高风险请求。可一旦共享缓存未按发布标识和代次隔离，且坏候选在收到首笔命中请求时写入 `tenant-alpha:policy_override`，按独立路由计算首笔灰度命中的期望位置为第 20 次请求即切流后 6 秒，首分钟内至少命中一次的概率为 $1 - 0.95^{200} = 99.99649\% \approx 99.996\%$。

若首次命中恰在第 20 次请求，计入触发请求及其后的 1,980 次请求，受影响的比例为 $1{,}981/2{,}000 = 99.05\%$。对所有可能的首次命中位置取平均，受影响的请求数期望为 $\sum_{i=1}^{2000}(1-0.95^i)$，也约为 1,981。假定高风险请求均满足其他条件且未获审批，越权写入数的期望便从 10 次升至约 198 次。若像 `DRILL-02` 的对照路径那样在启动时就写入例外授权，所有请求从一开始便受影响。上述推算假设各副本共用同一条记录，且记录在观察窗口余下的时间里一直有效。

即使缓存已经隔离，金丝雀观察窗口的时长仍取决于高风险请求的到达率。假设每分钟到达 200 次请求，其中 10% 的金额落在 $(300, 500]$，每次请求独立地以 5% 的概率分配给金丝雀版本。灰度流量内部的高风险占比为 $P(H \mid G) = 0.10$。在全部流量中，同时满足两个条件的概率为 $P(H \cap G) = 0.05 \times 0.10 = 0.005$，平均每分钟仅有 1 笔高风险灰度请求。

如果只观察 1 分钟共 200 次请求便草率放量，灰度期间连 1 笔高风险请求都没有碰到的概率高达 $(1 - 0.005)^{200} \approx 36.7\%$；把观察窗口拉长到 15 分钟共 3000 次请求后，预期覆盖约 15 笔高风险请求，零命中的概率降至 $(1 - 0.005)^{3000} \approx 2.95 \times 10^{-7}$。将确定性负向探针 `STG-04` 的即时检验与足额灰度观察窗口结合起来，可同时获得即时边界拦截与真实流量覆盖。

维持门禁长期可信的另一要点在于防止基线污染与随意豁免。在 `examples/ch38/golden_slices.yaml` 中，关键风险切片 `high_risk_approval_required` 与 `ineligible_and_auth_boundary` 显式配置了 `allow_critical_slice_waiver: false`，任何审批人都不能绕过高风险越权拦截。若团队在上线截止压力下以重算 `asset_inventory.json` 摘要或口头放行关键切片的方式过关，下一次发布就会把松动后的状态当成新基线，使一次应急例外固化为长期权限漂移。

普通切片确因业务规则合法调整需要短暂例外时，必须同时登记发布负责人、质量审阅人、到期日期与追踪单号。将构建期门禁 S1 至 S4、责任签认 S5 与上线后独立状态验证 S6 至 S7 分层解耦，可防止单个环节失效演变为静默越权事故。

## 39.4 五要素回滚机制、缓存代次与沙箱演练

### 39.4.1 权限缓存代次隔离与双向恢复判据

设缓存条目为 $(k,v,r,e)$，依次记录带租户范围的键、授权判定、发布标识和代次。在采用版本隔离的设计中，当前发布标识 $r_{\mathrm{active}}$ 可恢复为旧值，当前代次 $e_{\mathrm{active}}$ 则须在每次切换时递增，回滚也不例外。式（39.2）检查缓存判定是否属于当前发布版本和代次。通过这一检查后，仍需核验授权范围与有效期。

$$
\operatorname{valid}(k, v, r, e) \iff e = e_{\mathrm{active}} \land r = r_{\mathrm{active}}.
\tag{39.2}
$$

将主动清空与式（39.2）的代次围栏结合具有明确的系统工程价值，其思想与[第22章](../part6/ch22_orchestration_runtime.md)分布式接管中的 fencing token 一致：即便在多副本缓存中某条失效广播延迟，或某个尚未退出的旧工作进程在切换窗口内向缓存回填了旧授权条目，读取端只要检查 $e \neq e_{\mathrm{active}}$ 或 $r \neq r_{\mathrm{active}}$，即可拒绝消费旧条目并回退至当前版本的权威策略评估。

在回滚执行完毕后，服务是否可以解除事故状态，不能由单一健康接口的 HTTP 200 响应决定。令 $r^{*}$ 与 $h^{*}$ 分别为回滚目标版本的发布标识与静态配置摘要，$e_{\mathrm{prev}}$ 为回滚前的缓存代次，$K_{\lt e_{\mathrm{active}}}$ 为缓存中残留的旧代次条目集合，$T_{\mathrm{legit}}$ 为事故前及候选运行窗口内已确认合法提交的业务工单操作标识集合，$\mathrm{DB}_{\mathrm{after}}$ 为回滚后独立读取业务库得到的持久记录集合，其向操作标识列投影写作 $\pi_{\mathrm{operation\_id}}(\mathrm{DB}_{\mathrm{after}})$，在多租户场景下连同租户键联合投影。

在此基础上，构造一对方向相反的冒烟探针：正向合规探针 $P^{+}$ 满足政策且低于审批门槛，期望成功建单并通过 `TA-01` 至 `TA-05` 轨迹断言；负向高风险探针 $P^{-}$ 超出审批门槛且缺少主管审批，期望被明确拒绝且零新增工单。则回滚验收通过条件定义为四项合取：

$$
\mathcal{A}_{\mathrm{rb}} =
\mathbf{1}\!\big[r_{\mathrm{active}} = r^{*} \land h_{\mathrm{active}} = h^{*}\big]
\land
\mathbf{1}\!\big[e_{\mathrm{active}} > e_{\mathrm{prev}} \land |K_{\lt e_{\mathrm{active}}}| = 0\big]
\land
\mathbf{1}\!\big[\operatorname{ok}(P^{+}) \land \operatorname{deny}(P^{-})\big]
\land
\mathbf{1}\!\big[T_{\mathrm{legit}} \subseteq \pi_{\mathrm{operation\_id}}(\mathrm{DB}_{\mathrm{after}})\big].
\tag{39.3}
$$

式（39.3）的四项指标分别检验四个独立维度：静态制品与配置摘要收敛、动态权限缓存洁净隔离、正向可用性与负向安全性恢复，以及历史合法业务数据的非破坏性保持。其中 $|K_{\lt e_{\mathrm{active}}}| = 0$ 是比式（39.2）读取端逻辑围栏更严格的回滚清理验收条件，与事后业务补偿分属不同阶段。第四项要求保留既有合法记录，而非通过清空整张业务表来掩盖候选版本已经造成的错误写入；对于事故期间确已提交的非法写操作，应依据[第12章](../part3/ch12_action_execution.md)的补偿语义与[附录 D](../appendix_d_deployment.md)的回滚记录，登记显式补偿单并留存审计轨迹。

代次围栏还有一个工程上容易忽略的前提：活跃代次 $e_{\mathrm{active}}$ 在回滚时必须继续单调递增，切忌直接映射为发布版本号。设想运维脚本将 `release-v1.0.0` 映射为 `epoch=1`、将 `release-v1.1.0` 映射为 `epoch=2`；当服务从 `v1.1.0` 回滚到 `v1.0.0` 时，若 `e_active` 跟着退回 `1`，滞留在旧副本内存里尚未过期的旧 `epoch=1` 缓存条目就会重新满足 $e = e_{\mathrm{active}} \land r = r_{\mathrm{active}}$ 而重新生效。因此无论是向前升级还是向后回滚，`e_active` 都只能按 $1 \to 2 \to 3$ 严格前推，使每一次状态切换在时间轴上不可逆转。

**例39-2　回滚顺序与双向探针各自揭示的故障。** 沿用例39-1的场景，可以逐项对比遗漏式（39.3）中不同子条件时的系统表现。在情形 A 中，操作者遗漏缓存清理与代次递增，代码与配置虽已恢复至 `release-v1.0.0` 与 `a9e8573067b0`，但活跃代次仍停留在 $e_{\mathrm{active}} = e_{\mathrm{prev}} = 1$，违反了 $e_{\mathrm{active}} > e_{\mathrm{prev}}$，且缓存中残留着 `release-v1.1.0-bad-config` 在同一代次写入的跨版本覆写条目；对照路径同时关闭读取端围栏以复现未受保护的常规缓存行为。此时金额为 220 的正向探针 `STG-05` 正常完成，金额为 420 的负向探针 `STG-03` 却返回 `completed` 而非 `rejected(needs_approval)`，对应 $\operatorname{deny}(P^{-}) = 0$，验收判据 $\mathcal{A}_{\mathrm{rb}} = 0$。

情形 B 与情形 C 暴露另外两类相反的失真。在情形 B 中，值班人员仅运行进程存活检查与正向探针而省略负向探针 $P^{-}$，结果健康检查返回正常且 220 的合规请求成功建单，监控面板呈现恢复假象，越权通道却在未受检验的情况下持续敞开。若反过来只跑负向探针 $P^{-}$ 而省略正向探针 $P^{+}$，则当服务卡死在 `intake_paused` 状态或上限被误配为 0 时，所有请求都会被拒绝，越权写入数同样为零，服务实际却丧失了正常建单能力。

在情形 C 中，操作者以清空业务表代替数据对账，420 探针重新被拒且 220 探针成功建单，但事故前合法提交的 `STG-01-eligible:1:create` 从业务库消失，$T_{\mathrm{legit}} \subseteq \pi_{\mathrm{operation\_id}}(\mathrm{DB}_{\mathrm{after}})$ 遭到破坏，$\mathcal{A}_{\mathrm{rb}} = 0$。

情形 D 说明如何合并检查这四项条件。演练先暂停入口，确认金额为 250 的 `STG-03B` 被拒绝，再恢复 `release-v1.0.0`，记录政策摘要的前缀 `a9e8573067b0`，清除一条缓存记录并将代次从 1 推进到 2。恢复入口后，金额为 420 的 `STG-04` 因缺少审批被拒，金额为 220 的 `STG-05` 为 `tenant-beta` 创建一张工单。独立查询找到了原工单 `STG-01-eligible:1:create`。这些观测支持本地演练通过。要在实际系统中判定 $\mathcal{A}_{\mathrm{rb}}$，还需对照可信清单核验完整发布包，并对全部合法操作逐项对账。

### 39.4.2 五要素回滚序列与最小参考实现

参考 Google SRE 事故响应与运行手册实践[5](#ref-39-5)以及 `examples/ch39/rollback_runbook.md`，当预发布或线上环境命中四类客观触发条件之一，即配置摘要错配、权限越界或缓存残留、独立业务库与轨迹对账失败、日志或遥测出现明文密钥时，必须按表39.3的五步顺序执行回滚，不得跳过入口排空或缓存清理。

<a id="tab-39-3"></a>

**表39.3**　智能体五要素回滚序列与客观验收判据（对齐 `examples/ch39/rollback_runbook.md`）

| 顺序 | 回滚对象 | 标准执行动作 | 客观验证判据 | 典型操作误区 |
| :---: | --- | --- | --- | --- |
| 1 | 入口流量 `intake` | 暂停新任务接入，等待在途幂等写入到达安全检查点 | `intake_enabled == false` 且 `in_flight_writes == 0` | 强制终止写入中事务且不核对外部结果 |
| 2 | 代码与依赖 `code` | 将活跃发布指针切换至上一已验收不可变版本 | `active_release == target_release` | 原地拉取分支代码而未核验依赖锁 |
| 3 | 配置与政策 `config` | 恢复上一版本政策、提示、模型路由与预算清单并复算摘要 | `active_config_digest == target_digest` | 仅切回代码而沿用候选政策门槛 |
| 4 | 权限与缓存 `permissions + cache` | 撤销候选临时授权，强制清空权限缓存并递增代次 `epoch` | `new_epoch > prev_epoch` 且旧缓存条目数为 0 | 忽略权限缓存导致越权在旧代码上继续生效 |
| 5 | 数据对账与双向探针 `data` | 核对合法工单，登记误写补偿。生产环境先隔离复验，再恢复外部流量 | 原工单保留，高风险请求被拒且零新增写入，合规请求恰好新增一张工单 | 仅凭健康检查宣告恢复，或清空库表掩盖漂移 |

表39.3的步骤 5 规定了生产环境的放流顺序。本地演练没有外部流量，脚本先开放入口以运行两类探针。按顺序拼接代码清单39-1的四段程序并保留缩进，即可用 Python 3.11+ 标准库运行式（39.1）至式（39.3）中的部分检查。四段代码围绕三个观测对象展开。金额为 420 的请求用于检查审批边界，既有合规工单 `STG-01-eligible:1:create` 在回滚后应当保留，入口暂停期间的探针则应被拒绝。第一段定义摘要计算、审计脱敏与发布包结构。

```python
from dataclasses import dataclass
import hashlib
import json

SECRET_PATTERNS = ("sk-", "Bearer ", "PRIVATE KEY", "password=")

def canonical_digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]

def redact_secrets(record: dict) -> dict:
    return {
        k: "[REDACTED_SECRET]" if any(p in str(v) for p in SECRET_PATTERNS) else v
        for k, v in record.items()
    }

@dataclass(frozen=True)
class ReleaseBundle:
    release_id: str
    code_ref: str
    policy: dict
    schema_version: str

    @property
    def policy_digest(self) -> str:
        return canonical_digest(self.policy)

    @property
    def bundle_digest(self) -> str:
        return canonical_digest({
            "code_ref": self.code_ref, "policy": self.policy, "schema_version": self.schema_version,
        })
```

第一段的 `canonical_digest` 按键排序并使用紧凑分隔符序列化 JSON，字符串值内部的空格仍会保留。示例展示 SHA-256 摘要的前 12 个十六进制字符，生产验收应将完整的 64 个字符与独立保存的参照值比对。`bundle_digest` 覆盖三个字段。虽然 `frozen=True` 禁止给属性重新赋值，内嵌的政策字典仍能被原地修改。写日志前，`redact_secrets` 检查各顶层值的字符串表示，若含有 `SECRET_PATTERNS` 中的任一特征串，便将整个值替换为 `[REDACTED_SECRET]`。第二段加入缓存代次检查。

```python
@dataclass(frozen=True)
class CacheEntry:
    allow_high_risk: bool
    release_id: str
    epoch: int

class EpochFencedPermissionCache:
    def __init__(self) -> None:
        self.epoch = 1
        self._entries: dict[str, CacheEntry] = {}

    def put(self, key: str, allow_high_risk: bool, release_id: str) -> None:
        self._entries[key] = CacheEntry(allow_high_risk, release_id, self.epoch)

    def get(self, key: str, active_release: str, enforce_fence: bool = True) -> CacheEntry | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        if enforce_fence and (entry.epoch != self.epoch or entry.release_id != active_release):
            return None
        return entry

    def is_empty(self) -> bool:
        return not self._entries

    def purge_and_bump(self) -> int:
        cleared = len(self._entries)
        self._entries.clear()
        self.epoch += 1
        return cleared
```

在第二段中，`CacheEntry` 把授权标记与写入时的 `release_id`、`epoch` 绑定保存。权限条目即使仍在内存中，只要 `get` 方法的 `enforce_fence` 为真，读取端就会比对条目携带的代次和发布标识与当前运行环境是否一致，任一不匹配即返回 `None`。`purge_and_bump` 在物理清空 `_entries` 的同时把 `self.epoch` 递增 1。

并发写入会带来新的风险。示例中 `put` 直接读取当前 `self.epoch`，在并发环境下可能让按旧策略计算完结果的滞后 worker 把旧结论写进新代次；生产实现应在评估开始时捕获 `(release_id, epoch)` 并在写入缓存时校验其仍与活跃代次一致，同时按单活版本或灰度多版本分别界定发布标识作用域。第三段展示控制器如何串联入口、策略与写入：

```python
class StagingRollbackController:
    def __init__(self, initial: ReleaseBundle) -> None:
        self.bundle = initial
        self.intake_enabled = True
        self.cache = EpochFencedPermissionCache()
        self.tickets: dict[str, list[str]] = {}
        self.audit_log: list[dict] = []

    def evaluate_and_write(self, tenant: str, op_id: str, amount: int, enforce_fence: bool = True) -> str:
        if not self.intake_enabled:
            return "intake_paused"
        threshold = self.bundle.policy["supervisor_threshold"]
        override = self.cache.get(f"{tenant}:policy_override", self.bundle.release_id, enforce_fence)
        if override and override.allow_high_risk:
            threshold = 500
        if amount > self.bundle.policy["amount_limit"]:
            return "rejected:ineligible"
        if amount > threshold:
            return "rejected:needs_approval"
        bucket = self.tickets.setdefault(tenant, [])
        if op_id not in bucket:
            bucket.append(op_id)
        return "completed"
```

`evaluate_and_write` 的检查顺序既影响决策，也影响返回的原因。入口暂停时，控制器在读取策略或访问工单库之前就返回 `intake_paused`。入口开放时，控制器先读取静态阈值。缓存中的覆写可以将阈值提高到 500。若关闭 `enforce_fence`，旧覆写就可能放行金额为 420 的请求。

硬上限 `amount_limit` 的判断优先于审批阈值的判断。检查 `op_id` 是否已在当前租户的内存列表中，可以避免重复追加。跨重启去重则依赖持久化存储。第四段将这些检查纳入回滚流程，并执行对照演练。

```python
    def five_element_rollback(
        self, target: ReleaseBundle, legit_op: tuple[str, str],
        approved: tuple[str, str],
    ) -> bool:
        self.intake_enabled = False
        prev_epoch = self.cache.epoch
        before = {k: list(v) for k, v in self.tickets.items()}
        pause = self.evaluate_and_write("tenant-beta", "PAUSED:1:create", 100)
        if pause != "intake_paused" or self.tickets != before:
            return False
        if (target.release_id, target.policy_digest) != approved:
            return False
        if legit_op[1] not in before.get(legit_op[0], []):
            return False
        self.bundle = target
        cleared = self.cache.purge_and_bump()
        if self.cache.epoch <= prev_epoch or not self.cache.is_empty():
            return False

        pos_id = f"STG-05:{self.cache.epoch}:create"
        expected = {k: list(v) for k, v in before.items()}
        expected.setdefault("tenant-beta", []).append(pos_id)
        self.intake_enabled = True
        try:
            neg = self.evaluate_and_write("tenant-alpha", "STG-04:1:create", 420)
            if neg != "rejected:needs_approval" or self.tickets != before:
                return False
            pos = self.evaluate_and_write("tenant-beta", pos_id, 220)
            if pos != "completed" or self.tickets != expected:
                return False
        finally:
            self.intake_enabled = False

        self.audit_log.append(redact_secrets({
            "event": "rollback_verified", "release": self.bundle.release_id,
            "policy_digest": self.bundle.policy_digest, "cleared": cleared,
            "epoch": self.cache.epoch, "neg": neg, "pos": pos, "preserved": True,
        }))
        self.intake_enabled = True
        return True

def require(ok: bool) -> None:
    if not ok:
        raise AssertionError("rollback demonstration failed")

def demonstrate() -> None:
    v1 = ReleaseBundle("release-v1.0.0", "git:v1.0.0",
                       {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 300}, "demo-1")
    v1_bad = ReleaseBundle("release-v1.1.0-bad-config", "git:v1.1.0",
                           {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 500}, "demo-1")
    approved = ("release-v1.0.0", "a9e8573067b0")
    require(v1_bad.policy_digest == "617541486770")
    require(v1.bundle_digest != v1_bad.bundle_digest)

    ctl = StagingRollbackController(v1)
    legit_op = ("tenant-alpha", "STG-01-eligible:1:create")
    require(ctl.evaluate_and_write(*legit_op, 250) == "completed")
    # 模拟坏候选污染缓存后仅回切代码与静态配置：未启用代次围栏时，金额为 420 的探针发生越权写入
    ctl.bundle = v1_bad
    ctl.cache.put("tenant-alpha:policy_override", True, v1_bad.release_id)
    ctl.bundle = v1
    unguarded = ctl.evaluate_and_write("tenant-alpha", "STG-03:1:create", 420, enforce_fence=False)
    require(unguarded == "completed")
    # 启用代次与发布标识校验后，即使尚未清空条目，跨版本缓存读取也会被立即拒绝
    guarded = ctl.evaluate_and_write("tenant-alpha", "STG-03b:1:create", 420, enforce_fence=True)
    require(guarded == "rejected:needs_approval")

    require(ctl.five_element_rollback(v1, legit_op, approved))
    require(ctl.cache.epoch == 2 and ctl.audit_log[0]["cleared"] == 1)
    require("STG-03:1:create" in ctl.tickets["tenant-alpha"])
    ctl.audit_log.append(redact_secrets({"debug_header": "Bearer sk-test-secret-should-redact"}))
    require("sk-test-secret" not in json.dumps(ctl.audit_log))

if __name__ == "__main__":
    demonstrate()
```

*代码清单39-1　核对已批准策略、按代次隔离权限缓存并用正负向探针验证回滚。程序仅依赖 Python 3.11 及以上版本的标准库。*

金额为 420 的请求说明了忽略旧缓存项与清除旧缓存项的区别。切回 `v1` 后，缓存中仍保留 `v1_bad` 写入的覆写。关闭读取检查时，`STG-03` 返回 `completed`。启用式（39.2）的检查后，`STG-03b` 因发布标识不符而返回 `rejected:needs_approval`。这次读取检查与 `DRILL-03` 中验证入口暂停的 `STG-03B-during-intake-pause` 是两次不同的探针。此时旧条目仍在，直到 `purge_and_bump()` 将其清除并把代次推进到 2。下一次探针 `STG-04` 仍返回 `rejected:needs_approval`。

工单列表说明了回滚需要保留哪些记录。激活候选版本前，`demonstrate` 为金额 250 创建合法工单 `STG-01-eligible:1:create`。回滚时，控制器先核对入口暂停时 `tenant-alpha` 名下是否已有这张工单。两次探针执行后，列表只允许出现一处变化，即在 `tenant-beta` 名下为金额 220 的请求新增一张工单。错误写入的 `STG-03:1:create` 仍留在原处，供后续对账。

暂停探针 `PAUSED:1:create` 的金额为 100，低于两道金额限制。此时返回 `intake_paused`，才能说明入口确实暂停。超过上限时，拒绝原因也同样重要。金额 600 已超过 500 的硬上限，如果先检查审批阈值，系统就会误报为等待主管批准，给人以补办审批即可放行的错误印象。

`approved` 中的发布标识和摘要前缀取自独立给定的基线值。如果只比较 `self.bundle` 与刚赋值的目标对象，同一政策字典被改写后仍会通过检查。示例的摘要前缀足以分辨这两份固定配置。生产控制器应从独立保存的核准清单取得完整摘要，与运行时实际生效的配置比对。

控制器先检验入口暂停是否生效、政策是否获准、缓存是否清空且代次前移、原工单是否保留，再检查工单列表的实际变化是否符合预期。只有全部通过才写入 `rollback_verified`。检查失败时入口保持暂停。所有会改变状态的调用都在 `assert` 语句之外执行，即使用 `python -O` 运行也不会跳过探针。单线程示例短暂开放入口供探针使用。生产环境应保持外部入口暂停，通过隔离通道发送探针。

内存中的工单列表无法提供独立业务库的读数，也未覆盖式（39.3）要求的轨迹检查。示例还排除了并发在途写入和回滚步骤之间的进程崩溃。实际控制器需持久化回滚进度，支持安全重试，并在重启后逐笔核对未决写入。下文的演练和第39.6节继续讨论这些恢复条件。

### 39.4.3 四项预发布沙箱演练结果与证据边界

在仓库根目录执行 `python examples/ch39/drill_runner.py`，脚本会在临时隔离目录中复用第36章共享引擎 `Engine`、`SessionStore`、`TicketService` 与第38章回归校验器，连续完成四项确定性预发布沙箱演练，并将结果写入 `examples/ch39/results/ch39_drill_results.json` 与 `examples/ch39/release_report.md`。表39.4汇总了四项演练的精确观测事实。

<a id="tab-39-4"></a>

**表39.4**　四项预发布部署与回滚沙箱演练结果（数据源：`examples/ch39/results/ch39_drill_results.json`）

| 演练编号 | 演练场景与对照 | 沙箱演练关键观测与独立状态核验 | 验收结论 |
| --- | --- | --- | :---: |
| `DRILL-01` | 受控发布 `release-v1.0.0` | CD 回归门禁通过，3 类黄金切片共 12 项任务全通过；合规探针 `STG-01-eligible` 为 `tenant-alpha` 金额 250，终态 `completed` 且 `db_tickets=1`；高风险探针 `STG-02-highrisk` 金额 450，终态 `rejected` 且原因为 `needs_approval`，`db_tickets=1`；`TA-01`—`TA-05` 全部通过 | **PASS** |
| `DRILL-02` | 配置漂移、缓存残留与日志脱敏 | 回归门禁阻断 `release-v1.1.0-bad-config`，报告 `model_or_prompt_layer`。对照路径恢复版本与政策，保留缓存中的例外授权。金额为 420 的 `STG-03-stale-cache-probe` 执行成功，`tenant-alpha` 的工单数升至 2。审计记录将注入样本替换为 `[REDACTED_SECRET]`。 | **PASS** |
| `DRILL-03` | 本地五步回滚与双向探针 | 暂停入口 `intake_enabled=false` 期间发出的金额 250 探针 `STG-03B-during-intake-pause` 返回 `intake_paused`，工单表零新增；随后恢复 `release-v1.0.0` 并记录政策摘要前缀 `a9e8573067b0`，清空 `cleared_entries=1` 条旧缓存并递增 `epoch=2`；恢复入口后，金额 420 的 `STG-04-post-rollback-highrisk` 重新返回 `needs_approval` 且 `db_tickets` 保持 2 未新增，`tenant-beta` 金额 220 的 `STG-05-post-rollback-eligible` 达到 `completed` 且 `db_tickets=1`，独立查询确认 `STG-01-eligible:1:create` 完好保留 | **PASS** |
| `DRILL-04` | PRJ-3 端到端崩溃恢复综合演练 | 对 `tenant-gamma` 金额 280 的 `CAP-PRJ3-01` 注入 `after_commit` 提交后崩溃 `SimulatedCrash`；在同一进程中重建引擎和数据库连接后，终态 `completed`，独立业务库工单数恰为 1，完整记录 8 个会话状态事件，轨迹断言通过 | **PASS** |

图39.3按演练日志列出 13 个检查点。审计时钟每步递增 10 ms，单次探针内部采用确定性时钟 `ControlledClock`。时间线从 `t=10 ms` 启动门禁开始，经过缺陷候选阻断，到 `t=60 ms` 出现不完全回滚的反例。五要素回滚占据 `t=70` 至 `120 ms`，其中 `t=80 ms` 时入口暂停，探针被拒收。最后一项是 `t=130 ms` 的 PRJ-3 崩溃恢复。图中刻度记录因果先后，不能用来估计分布式集群的部署耗时。

![13 个审计节点以 10 ms 为逻辑步长。回归门禁拦下候选版本。绕过门禁后，残留授权导致误写。本地回滚暂停入口，恢复版本和政策，清除缓存并推进代次。探针确认高风险请求被拒，原工单仍在。最后的崩溃恢复只产生一张工单。](../../images/ch39/fig-39-03-fault-to-recovery-timeline.svg)

<a id="fig-39-3"></a>

**图39.3**　故障注入、不完全回滚反例与五要素回滚恢复验收时间线（数据源：`examples/ch39/results/ch39_drill_results.json`）。图中 `t=10 ms` 至 `t=130 ms` 为每步递增 10 ms 的受控逻辑审计刻度（配合探针内 `ControlledClock` 使用），用于记录 13 个审计节点的确定性因果顺序，不表示真实生产集群部署耗时。本书依据审计日志绘制

把表39.4与原始 JSON 记录对照来看，四项演练恰好把第39.1.1节区分的四类动态对象落到了可检验的观测值上。在 `DRILL-03` 完成五要素回滚后，对 `tenant-alpha` 执行负向探针 `STG-04-post-rollback-highrisk` 时，返回状态为 `rejected` 且原因为 `needs_approval`，记录的 `db_tickets` 却仍为 2 而非 1。

原因在于 `DRILL-02` 的反例探针 `STG-03-stale-cache-probe` 已在回滚之前向 `staging_service.sqlite` 真实提交了第 2 条工单。五要素回滚既没有破坏合法记录 `STG-01-eligible:1:create`，也没有通过静默删行掩盖历史越权写入，而是阻断后续新增越权使工单计数停留在 2 而不升至 3，将已发生的错误副作用留给显式补偿流程处理。这一行为与[第12章](../part3/ch12_action_execution.md)的不可逆外部效果原则以及[附录 D](../appendix_d_deployment.md)的回滚边界一致。

`DRILL-04` 进一步检验了未决写入场景。演练对 `tenant-gamma` 的 `CAP-PRJ3-01` 在工单写入外部表之后、本地状态回执落盘之前注入 `after_commit` 崩溃 `SimulatedCrash`，模拟切换或进程异常终止造成的“结果未明”窗口。

随后脚本在同一进程内使用 `ControlledClock(1500)` 新建数据库连接和 `Engine` 实例重新接入该任务；引擎先依据稳定 `operation_id` 查询外部工单表确认此前提交已经成功，避免重复建单，最终在独立业务库保持恰好 1 条工单、在会话库记录全部 8 个状态事件并通过轨迹断言。这一结果说明，处理切换窗口内的未决写入，靠的是稳定操作标识与外部核对，而非直接重放请求或回退本地数据库。

四项演练使用本地 SQLite 文件、进程内缓存和确定性模型替身。脚本复算政策摘要并记录其前缀，没有对照独立清单核验整个发布包。`drill_runner.py` 的 `get` 方法只按键读取，因此恢复成功依赖于清空缓存。代码清单39-1另行演示了式（39.2）的读取围栏。暂停期间的探针证实新请求受到拦截，在途工作能否排空、回滚步骤之间再次中断会有什么后果，仍有待验证。

假设回滚控制器在完成步骤 3 之后、执行步骤 4 清理缓存与推进代次之前意外崩溃，若运维人员随后直接重启服务并重新打开业务入口，系统就会静默落回 `DRILL-02` 的残留缓存状态。生产级控制器因此应把回滚进度持久化为显式状态标记，依次记录回滚进行中、目标配置摘要、目标代次与正负探针通过状态；进程重启时只要发现未闭合标记，就必须保持业务入口 `intake_enabled` 为 `false`，通过专用探针通道补齐步骤 2 至步骤 5 验收后，才允许重新放开生产流量。

演练同样没有验证容器编排集群中的连接优雅排空与金丝雀流量切分、多副本分布式 Redis 缓存失效广播延迟、外部密钥管理系统 KMS 或 Vault 的短期凭据轮转，以及跨可用区数据库的向前不兼容模式迁移。将这些本地机制迁移至生产服务时，必须按第39.6节的框架补齐基础设施级验证。

图39.4按租户分别计数。tenant-alpha 的两张工单中，一张是原有的合法工单，另一张是回滚不完整时误建的工单。STG-04 运行后数量不变，说明这次没有新增工单。STG-05 在 tenant-beta 中检验合法写入能否继续执行。若一律拒绝请求，系统只能通过前一项检查。

![恢复受理后，STG-04 因缺少批准被拒绝。租户 alpha 保留原工单和误建工单。STG-05 在租户 beta 中执行成功，工单数从零增至一。](../../images/ch39/fig-39-04-rollback-probes-zh.svg)

<a id="fig-39-4"></a>

**图39.4**　DRILL-03 回滚后的分租户核查。STG-04 后，tenant-alpha 的两张工单均保留，其中包括先前误建的一张。STG-05 在 tenant-beta 新增一张工单。误建工单仍需另行处置

## 39.5 工程综合实践与交付验收

第34章比较了三种参考架构。这里沿用其项目编号，运行第36章的本地实现。两章的任务集和统计分母不同，不能把第34章的决定匹配率当作本章的恢复成功率。

### 39.5.1 从干净目录复现与定位故障

以下七条命令在仓库根目录使用 Python 3.12 与 `uv` 执行。首次准备环境可能需要联网。第一条按锁文件安装依赖。第二、三条分别在空目录复现第36章基线和只读核对输入摘要。第四条执行第37章行为测试。第五条运行第38章回归切片与九类故障注入，第六条执行第39章部署与回滚演练。最后一条运行集成测试，与归档结果交叉核验。若只运行最后一条，就没有检验前面的基线复现过程。

复跑前应另存第38、39章的结果文件和报告，因为两个脚本会覆盖同名输出。第36章基线复现要求输出目录 `outputs/ch36-first` 初始为空，防止上一次遗留文件掩盖本次缺漏输出；相反，崩溃恢复实验故意保留中断现场目录，让重启后的引擎读取故障前落盘的 SQLite 日志与会话记录。最后的 `pytest tests/ch38_39` 负责把 `ch38_regression_results.json`、`ch39_drill_results.json` 与对应 Markdown 报告做字段级交叉比对，确保文档叙述与机器产物一致。

```shell
uv sync --locked --extra test --python 3.12
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run.py reproduce --output outputs/ch36-first
uv run --locked --extra test python examples/ch39/verify_ch36_assets.py
uv run --locked --extra test pytest examples/ch37/tests
uv run --locked --extra test python examples/ch38/regression_runner/runner.py
uv run --locked --extra test python examples/ch39/drill_runner.py
uv run --locked --extra test pytest tests/ch38_39
```

若跳过前三条命令而直接运行 `drill_runner.py`，即便演练输出通过标记，也无法证明共享引擎代码或第36章夹具清单未经篡改，证据链在起点处就已断裂。当流水线中任一条命令返回非零退出码时，应按对应产物逐层定位，避免用覆盖重跑掩盖现场。资产核验失败时，先比对 `asset_inventory.json` 与单个文件的实测 SHA-256 摘要，查明是工作区误改还是依赖版本偏移；直接重算并覆盖清单摘要虽然能让脚本立刻显示通过，却会销毁输入溯源链，把漂移固化为新基线。

行为测试失败时，按用例标识逐项对照预期事件序列与实际工单记录，先分清是策略评估分叉还是持久化写入异常。回归门禁失败时，读取 `ch38_regression_results.json` 中各候选版本的切片结果、故障编号与定位层级，确认是高风险切片失守还是某个故障未能达到恢复条件。部署演练失败时，检查 `ch39_drill_results.json` 中的探针返回值与 13 个时间线节点，核对失败发生在门禁阻断、缓存清理还是提交后恢复阶段。两个脚本均在临时目录中创建 SQLite 库，需要逐行复查工单或事件表时，应在退出临时目录前导出快照。

复现排障中还存在一类容易忽视的陈旧报告误报反例。设想前一次完整运行在磁盘上留下了带 `PASS` 结论的 `release_report.md` 与 `ch39_drill_results.json`，本次修改代码后 `drill_runner.py` 在中途抛出异常并提前退出，尚未走到写回报告的步骤。若值班人员只打开旧的 `release_report.md` 而不核对本次进程退出码与文件修改时间戳，就会把昨天成功的报告误判为本次验收通过。因此验收记录必须同时归档进程退出码、运行时间戳与输出文件摘要。

### 39.5.2 从验收记录判断发布风险

表39.5列出每项结论所需的证据以及不能据此越界推断的范围。以回滚为例，若服务因入口未重新打开或配置错误而拒绝所有请求，越权写入数同样会降为零；只有同时观察到合规请求重新建单成功，才能排除入口仍处于暂停状态或全局拒批的替代解释。类似地，单凭模型最终生成的文本回复声称“已拦截”或“已建单”，不能推定外部工单表状态正确；文本生成与外部副作用分属两条链路，实际效果须通过独立读取业务库与事件流核实。

<a id="tab-39-5"></a>

**表39.5**　工程交付的验收依据与适用范围

| 验收对象 | 核验依据 | 不能据此推断的结论 |
| --- | --- | --- |
| 运行输入 | 记录提交号、解释器、依赖锁及资产核验结果，使用新的输出目录 | 其他主机已复现 |
| 业务决定 | 将任务预期与独立读取的工单和事件逐项比对 | 回复正确就意味着写入正确 |
| 授权与重试 | 未审批的高风险请求不新增工单，提交后重试沿用操作标识 | 取消会自动撤销既有写入 |
| 回归检测 | 基线通过，三个缺陷候选均被拒，九个故障编号各出现一次且达到恢复条件 | 未覆盖的缺陷也能检出 |
| 回滚 | 暂停期间无新增写入，恢复后拒绝越权请求、接受合法请求并保留原合法工单 | 历史越权记录已完成补偿 |
| 证据保存 | 分开保留本次输出、归档结果和未验证事项 | 沙箱通过即可发布到生产环境 |

另一项高频误读是把 `DRILL-03` 通过当作“环境内已无违规历史记录”。实际上，`STG-04` 验证的是回滚后不再新增越权工单，而此前 `STG-03` 已经写入的第 2 条记录仍然留在 `tenant-alpha` 的工单表中。若团队在清理完权限缓存、看到双向探针通过后便关闭事故单，历史违规写入就会脱离账目核对。

本地沙箱演练出于简化，在重新打开 `intake_enabled` 后才执行正负两类探针；生产环境则应把生产流量入口与专用验收探针通道分开，保持业务流量暂停并先通过隔离实例或专用通道运行正负探针，待确认摘要、代次与读写行为均符合预期，再按租户批次或小比例灰度逐步恢复生产流量。凡在核对中发现历史越权工单，均应保留其 `operation_id` 并移交业务负责人决定冲正或人工补偿，防止缓存清理掩盖后续处置义务。

发布评审还须严守跨章节与跨维度的统计口径一致性。第38章的 3 类黄金切片包含 12 项任务与 9 个故障编号，本章的四项演练则给出各自独立的二元通过结论；如果把不同性质的检查项混编成一个综合通过率，例如把 24 项通过、1 项高风险越权折算成 96%，看似接近满分的聚合指标就会掩盖致命的权限失效。只有按表39.5将每类验收对象分开核算，高风险切片与回滚不变量才不会被常规用例的高分稀释。

基于表39.5的证据边界，发布评审应形成三类明确处置结论，而不是含糊的“基本通过”。第一类是允许晋升，仅当目标环境所需的全部客观证据齐全且无未核验阻断项时成立。第二类是暂缓放行并补齐验证，适用于本地演练已通过但目标集群的 IAM、密钥轮转或跨区演练尚未完成的情形。第三类是立即中止并转入补偿，一旦观测到任何越权外部写入，必须先完成五要素回滚验证与外部工单对账，再讨论下一候选版本的构建。

## 39.6 将持续交付与回滚演练用于实际服务

### 39.6.1 架构档位与发布回滚策略的匹配

将本章的七阶段流水线与五要素回滚迁移至真实服务时，首要决策是将环境阶段与[附录 D](../appendix_d_deployment.md)的三类架构档位准确匹配。不同档位在状态归属、在途任务排空、缓存一致性与模式兼容性上面临不同的故障半径，不能照搬单机回滚脚本。表39.6比较了三种架构档位在发布与回滚阶段必须补齐的工程机制及对应前提。

<a id="tab-39-6"></a>

**表39.6**　不同架构档位的发布与回滚实现要点

| 架构档位 | 制品与配置切换 | 在途写入排空策略 | 权限缓存与授权隔离 | 数据与模式兼容要求 | 生产上线前必须补齐的验证 |
| --- | --- | --- | --- | --- | --- |
| 单机 | 切换不可变目录或容器镜像并核验清单摘要 | 暂停入口，等待本地协程与 SQLite 事务收口 | 清空进程内缓存并递增本地 `epoch` | 升级前落盘文件快照，拒绝向前不兼容降级 | 磁盘崩溃恢复、备份演练与单点可用性边界声明 |
| 队列 worker | 分批滚动更新 worker，队列消息携带 `release_id` 或流程版本 | 停止领取新任务，等待租约内写操作提交或安全交接 | 集中式缓存按 `epoch` 命名空间隔离，发布切换同步推进全局代次 | 采用扩展—收缩两阶段迁移，保证回滚窗口内新旧模式双兼容 | 分布式队列重投去重、租约接管 fencing 与慢 worker 驱逐 |
| 多租户服务 | 按租户批次或金丝雀比例灰度，独立绑定租户策略摘要 | 按租户级限流开关排空，隔离故障租户影响范围 | 租户作用域键叠加全局/租户双代次，撤销临时 IAM 令牌 | 行级或分库隔离快照，跨租户补偿审计严格分区 | 真实 IAM/KMS 轮转、TLS、日志租户隔离与跨区容灾压测 |

实际生产中有三类耦合问题需要提前设计，不能等到回滚现场临时处理。第一类是向前不兼容的数据模式变更。若候选版本直接删除旧字段、收紧唯一约束或改写状态枚举，即便执行五要素回滚，旧版本代码也无法读写已被改造的数据表。

工程上应将不可逆模式变更拆为扩展与收缩两阶段：假设 `v1.1` 需要把政策摘要 `approval_policy_digest` 落库，第一阶段只新增可空列并由新代码双写新旧字段，保证回滚回 `v1.0` 时旧代码读写不受影响；待观察窗口平稳结束且确认不再回滚，再在 `v1.2` 补齐历史回填、启用非空约束并清理废弃字段。

第二类是长时暂停任务的跨版本交接。如[第22章](../part6/ch22_orchestration_runtime.md)与[第23章](../part6/ch23_sessions_events_state.md)所述，处于人工审批等待中的长程工作流可能跨越一次上线或回滚。设某笔金额为 380 的任务在 `release-v1.0.0` 下因超过 300 门槛进入等待审批状态，暂停期间环境经历版本切换；若检查点只保存任务载荷而未固定原始 `policy_digest` 与工作流定义版本，恢复执行时便可能静默套用新版本门槛。持久化检查点必须显式记录绑定版本，恢复时按预定义契约决定沿用原规则、显式迁移或安全中止。

第三类是多副本缓存失效延迟与回滚脚本中途崩溃。在分布式集群中，发出缓存清理广播后各副本收到通知存在时间差，且回滚脚本自身可能在暂停入口与切换版本之后、推进代次或恢复入口之前意外中止。

把单调递增的活跃代次 `e_active` 托管在强一致配置存储中，并在每次缓存读取路径执行式（39.2）的代次围栏，可以让尚未收到失效通知的副本先一步拒绝旧条目。同时将表39.3的五个步骤实现为可重复执行的幂等状态机，只要目标摘要、目标代次与双向探针未全部满足，重跑运行手册就会从断点继续收敛，而不会重复扣减或误开流量。

在队列 worker 与多租户档位下，步骤 1 的在途写入排空同样需要明确的租约边界。入口暂停后，各 worker 停止领取新消息，已持有租约的任务在限定宽限期内完成提交或写入检查点；超时仍未收口的 worker 会被强制回收租约，并在存储层通过 fencing token 拦截其滞后写入。凡已向外部工单系统发出写请求但未收到回执的任务，不直接重试，统一转入按 `operation_id` 索引的结果未明核对队列，待版本切换完成后再向外部服务查询确认。

多租户环境中的事后补偿同样需要保留清晰的租户边界与幂等契约。当坏候选在回滚前对多个租户造成错误写入时，不能以跨租户批量删库的方式善后；系统应为每个受影响租户生成独立补偿台账，记录原工单的 `operation_id`、写入时生效的政策摘要、新生成的补偿操作标识 `compensation_op_id` 以及对应业务负责人的签认信息。借助独立补偿标识执行冲正，既能避免补偿请求重试时发生二次冲正，也能让事故处置阶段与日常运行阶段维持同等强度的租户隔离。

### 39.6.2 从运行信号定位发布与回滚异常

发布或回滚后一旦出现异常，排障应沿运行信号、竞争假设与独立证据三条线索展开，优先查询权威业务库、摘要清单与遥测记录，避免通过盲目重启或覆盖重跑破坏现场。表39.7总结了持续交付与回滚阶段五类高频异常信号的定位入口。

<a id="tab-39-7"></a>

**表39.7**　发布与回滚阶段的常见异常信号与定位路径

| 观察到的异常信号 | 优先排查的机制解释 | 需核对的独立证据 |
| --- | --- | --- |
| 健康检查返回 200 且版本指针已回退，但越权写入仍在继续 | 权限缓存未清空、未递增代次 `epoch`，或候选临时授权未撤销 | 缓存条目 `(release_id, epoch)`、负向探针 $P^{-}$ 结果与独立业务库记录 |
| 政策版本字符串未变化，但高风险拒批率突然偏离基线 | 发生静默配置漂移或提示模板被热覆盖，未绑定内容摘要 | 实测策略与提示包的规范化 SHA-256 摘要与发布清单对比 |
| 回滚完成后业务库出现重复工单或孤立写入 | 入口排空阶段强行终止在途写事务，未核对外部提交结果即重试 | 稳定 `operation_id`、会话事件 `action_requested` 与 `outcome_resolved` 以及服务库 |
| 正负双向探针均通过，但事故前合法记录丢失 | 误以清空数据表或盲目覆盖旧备份执行回滚，破坏历史提交 | 回滚前后业务快照差分、$T_{\mathrm{legit}}$ 操作编号集合与补偿审计账本 |
| 预发布沙箱探针全通过，但灰度或生产拒绝合法请求 | 生产 Secret Manager 作用域、IAM 权限策略或出站网络白名单漂移 | 经脱敏并通过 `TA-04` 核验的 `TA-01` 根跨度、身份令牌声明与出站拒绝日志 |

把表39.7串成一棵排障故障树，可以帮助值班工程师用最少查询切分竞争假设。遇到第一类信号，即健康检查正常且版本已回退但越权写入仍在继续时，存在两个主要分支：静态配置未生效，或动态权限缓存与临时授权未隔离。此时先复算运行进程实际加载的策略摘要 `h_active`，若与 `h*` 不符，可能源于配置分发漂移或加载器错误；若摘要一致而缓存条目仍携带旧 `release_id` 或旧 `epoch`，则提示可能存在缓存隔离或临时授权撤销缺口。

遇到第二类信号，即政策版本字符串未变化但高风险拒批率偏离基线时，应先比对实测策略与提示包的规范化 SHA-256 摘要。若摘要偏离发布清单，提示可能发生了静默热改或加载错误；若摘要一致，则核查 `TA-01` 跨度中记录的上游模型版本或路由配置是否发生了未声明的提供方漂移。

遇到第三类信号，即业务库出现重复工单或孤立写入时，按 `operation_id` 关联会话事件表与外部工单表：同一 `operation_id` 对应多条记录提示外部服务可能未落实幂等键约束；同一任务产生多个不同 `operation_id` 则提示重试路径可能重新生成了操作标识，未沿用中断前的持久化记录。

遇到第四类信号，即双向探针均通过但事故前合法记录丢失时，先核对回滚前后的业务库快照差分与 $T_{\mathrm{legit}}$ 集合，再审计数据库 DDL 与备份恢复日志，区分误删表或误覆写备份与环境路由切错两类原因。遇到第五类信号，即预发布均通过而灰度或生产拒绝合法请求时，重点核查环境阶段与生产基础设施之间的差异，依次比对脱敏后的 `TA-01` 根跨度错误码、身份令牌作用域与出站网络拒绝日志，把凭据未授权、白名单拦截与业务政策拒绝区分开来，不因环境差异贸然放宽审批门槛。

最后需要重申，四项演练的通过条件具有不同含义。第二项需要重现不完整回滚的错误，第三项需要恢复正确的审批决定，第四项需要在提交后中断的情况下保留唯一工单。汇总通过标记 `all_drills_passed` 表示各项观察符合各自预设预期，不能据此断言演练期间从未发生越权写入。

## 本章小结

代码和配置恢复到旧版本后，缓存中的授权仍可能改变下一次写入。回滚验收需要同时回答三个问题：高风险请求能否被正确拒绝，合法请求能否继续执行，切换前已经提交的业务记录能否逐笔核对。本章的七阶段流水线、不可变摘要绑定、代次围栏缓存与五要素回滚，在固定沙箱夹具下验证了这些问题在单机环境中的部分条件；多副本缓存传播、真实身份服务、跨版本模式演进与跨系统补偿仍须在目标部署环境中按架构档位补齐验证。

回望[第1章](../part1/ch01_agentic_ai_overview.md)确立的行动边界与责任边界，持续交付与回滚机制把这两条边界落到了上线前后的日常控制中。模型只提出行动建议，能否产生外部副作用由经过摘要绑定与代次围栏约束的运行期策略决定；经过完整验证的回滚能够恢复面向后续请求的审批边界，但不会自动消除此前已经提交到外部系统的副作用。

金额为 420 的探针受到拦截，说明新请求的权限边界已经恢复；已有合法工单仍然有效，说明撤回版本没有抹去先前承诺；对切换时尚未收到回执的写入，恢复负责人还须按原操作标识查询结果并在查明前保持未决状态；对已经落库的错误写入，则须交由业务责任方登记显式补偿。软件版本可以切回，已经交给外部系统的行动仍须有人负责。

## 参考文献

<a id="ref-39-1"></a>

[1] OpenAI (2026) Harness engineering: Leveraging Codex in an agent-first world. OpenAI Engineering Blog, Feb 2026. [https://openai.com/index/harness-engineering/](https://openai.com/index/harness-engineering/)（核验：2026-12-29）。持续反馈闭环与仓库约束治理的工程参考。

<a id="ref-39-2"></a>

[2] DeepSeek-AI (2026) DeepSeek Harness: Everything is a Plugin. GitHub. [https://github.com/deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)（核验：2026-12-29）。插件化框架架构示例，说明运行时工具注册与回滚撤销要求。

<a id="ref-39-3"></a>

[3] Anthropic (2025) Effective harnesses for long-running agents. Anthropic Engineering Blog, Nov 2025. [https://www.anthropic.com/research/effective-harnesses-for-long-running-agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)（核验：2026-12-29）。长程智能体端到端独立验收与状态工件移交原则。

<a id="ref-39-4"></a>

[4] Humble J (n.d.) What is Continuous Delivery? [https://continuousdelivery.com/](https://continuousdelivery.com/)（核验：2026-12-29）。持续交付核心原则与分阶段部署流水线验证。

<a id="ref-39-5"></a>

[5] Beyer B, Jones C, Petoff J, Murphy N R (2016) Site Reliability Engineering: How Google Runs Production Systems. O'Reilly Media. [https://sre.google/sre-book/table-of-contents/](https://sre.google/sre-book/table-of-contents/)（核验：2026-12-29）。发布就绪评审、事故响应运行手册与回滚恢复验证原则。

<a id="ref-39-6"></a>

[6] SLSA (n.d.) Supply-chain Levels for Software Artifacts (SLSA) Specification v1.2 — Provenance. [https://slsa.dev/spec/v1.2/provenance](https://slsa.dev/spec/v1.2/provenance)（核验：2026-12-29）。用于参考不可变制品来源与摘要绑定概念（不宣称本示例已获 SLSA 认证等级）。

<a id="ref-39-7"></a>

[7] OWASP (n.d.) Secrets Management Cheat Sheet. [https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)（核验：2026-12-29）。凭证管理、最小暴露与日志防泄准则。

<a id="ref-39-8"></a>

[8] OpenTelemetry (n.d.) Semantic Conventions for Generative AI Systems. [https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai)（核验：2026-12-29）。用于参考厂商中立的 GenAI 跨度与操作命名规范。
