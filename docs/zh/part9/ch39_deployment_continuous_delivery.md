# 第39章 部署演练、持续交付与工程综合实践

## 摘要

智能体系统的发布边界宽于传统无状态 Web 服务：代码、提示与政策配置、数据与模式、权限授权以及运行时缓存共同决定外部行为。仅切回旧代码指针而遗留候选版本写入的权限缓存，会使看似完成回滚的服务继续产生越权写入。本章从这一“不完全回滚”预发布事故出发，先以不可变发布五元组与内容摘要定义交付物契约，区分环境阶段与架构部署档位，并建立从构建锁定到双向冒烟验收的七阶段持续交付流水线；随后推导权限缓存代次隔离与双向恢复验收判据，给出自包含参考实现与五要素回滚序列，并结合四项本地预发布沙箱演练分析证据边界；最后给出面向全书九篇的 100 分最终工程综合实践规范，以及将持续交付与回滚机制迁移至实际服务的选型与排障方法。

## 关键词

持续交付；不可变发布包；发布门禁；部署架构档位；环境阶段；五要素回滚；权限缓存代次；双向冒烟探针；运行手册；工程综合实践

## 学习目标

- 区分智能体发布五元组中的静态内容摘要与动态权限缓存，解释为何代码回切不能替代完整回滚。
- 区分环境阶段与部署架构档位两个正交维度，并设计包含密钥脱敏与零豁免关键切片的持续交付门禁。
- 推导并验证权限缓存代次隔离与回滚后双向业务验收条件，识别本地沙箱演练不能覆盖的生产边界。
- 在干净环境中端到端复现全书参考实现、回归门禁与五要素回滚演练，并按客观证据判据完成综合验收。

阅读本章前，建议掌握[第22章的运行时边界](../part6/ch22_orchestration_runtime.md)、[第30章的生产治理](../part7/ch30_production_governance.md)、[第36章的参考实现](ch36_reference_implementation.md)、[第37章的分层行为测试](ch37_agent_testing.md)、[第38章的回归门禁与故障注入](ch38_regression_fault_injection.md)以及[附录 D 的部署档位](../appendix_d_deployment.md)。作为第九篇与全书的收束章节，本章先建立发布与回滚契约，再以可复现的本地预发布演练和综合实践规范闭合全书工程主线。

## 39.1 版本错配后的不完全回滚

### 39.1.1 代码指针回切后的越权案例

下面是构造的教学演练场景，用于剖析智能体系统中的不完全回滚失效模式，并非真实企业生产事故记录。企业政策研究与工单助手的预发布环境计划上线候选版本 `release-v1.1.0-bad-config`，团队预期在预发布完成验证；若发现异常，则迅速切回已验收基线 `release-v1.0.0`，同时保留此前提交的合法工单。值班工程师沿用无状态微服务的发布习惯，认为把应用代码与静态配置文件切回旧版本、确认健康检查接口返回正常，即可宣告恢复。

该候选版本包含两处联动偏差：一是将主管审批门槛 `supervisor_threshold` 从 300 元错误抬高至 500 元，而政策版本标识仍保持 `P20-A@2.0`；二是候选版本启动后向共享权限缓存写入了键 `tenant-alpha:policy_override` 对应的高风险放行条目（`allow_high_risk=True`）。在跳过第38章回归门禁、且回滚时仅恢复代码指针与静态策略配置的对照路径中，运行版本已回到 `release-v1.0.0`，健康接口返回正常，但随后提交的一笔 420 元高风险报销探针任务仍命中了未清理的权限缓存条目，绕过主管审批直接写出了新工单。排查期间，调试逻辑又将包含 `Bearer sk-test-secret-should-redact` 的原始请求头送入审计日志链路。

沿审计时间线逆向核查，故障暴露出三个独立的控制缺口。第一，候选版本未经过风险切片门禁即进入预发布，使高风险审批边界退化未在部署前被截停。第二，回滚操作仅覆盖静态代码与配置文件，没有撤销动态权限缓存或推进缓存代次，导致旧版本代码继续受新版本残留状态支配。第三，回滚后的验证仅检查进程存活，未执行“高风险无审批任务必须被拒”的负向安全探针，无法发现静默越权。

对应的工程整改包含三项结构化约束：建立强制阻断关键切片退化的七阶段持续交付门禁；将回滚定义为按序处置入口流量、代码与依赖、配置摘要、权限与缓存代次、业务数据对账的五要素序列，并在恢复后执行正负双向业务探针；在审计日志与遥测出口强制执行密钥特征脱敏。后文第39.4节的四项沙箱演练将逐一核验这些机制，并明确说明本地单机沙箱与真实集群之间的证据边界。

### 39.1.2 不可变发布五元组与摘要绑定

[第22章](../part6/ch22_orchestration_runtime.md)讨论执行运行时时，曾参考 DeepSeek Harness 的可逆插件生命周期原则[2](#ref-39-2)：组件挂载时注册的钩子与状态副作用，在卸载时必须对称清理。把这一原则推广到持续交付与回滚，可以得到智能体系统的发布单元模型。与仅由二进制镜像决定的无状态服务不同，智能体的一次运行状态由五个耦合要素共同决定：代码与依赖锁 $C$、提示模板与政策路由配置 $P$、业务数据与状态模式 $D$、显式权限与审批授权 $A$，以及运行时权限与策略缓存 $K$。将其写作发布五元组，并对静态可构建部分引入规范化内容摘要绑定（参考 SLSA 制品来源与摘要不可变性理念[6](#ref-39-6)）：

$$
R = (C,\, P,\, D,\, A,\, K), \qquad
h(R_{\mathrm{static}}) = \operatorname{SHA256}\!\big(\operatorname{canon}(C,\, P,\, D_{\mathrm{schema}})\big).
\tag{39.1}
$$

式（39.1）中的 $\operatorname{canon}(\cdot)$ 表示键有序、无多余空白的确定性序列化函数（在参考实现 `examples/ch36/src/book_reference/contracts.py` 中对应 `json.dumps(..., sort_keys=True, separators=(",", ":"))`）。该表达式区分了两类生命周期截然不同的对象：静态三元组 $(C, P, D_{\mathrm{schema}})$ 在构建期冻结为不可变发布包，其内容摘要 $h(R_{\mathrm{static}})$ 任何一比特发生变化都会立即产生新指纹；而业务记录 $D_{\mathrm{data}}$、运行期授权 $A$ 与权限缓存 $K$ 属于动态状态，在容器重启或代码指针切换后仍然存续。若回滚只恢复 $C$ 或 $(C, P)$ 而忽略 $(A, K)$，系统就会落入“旧代码读取新缓存”的混合态。

**例39-1：同一政策版本号下的摘要漂移与缓存越权。** 设基线版本 `release-v1.0.0` 的政策配置为 `{"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 300}`。按规范化序列化得到 `{"amount_limit":500,"supervisor_threshold":300,"version":"P20-A@2.0"}`，其 SHA-256 前 12 位摘要为 `a9e8573067b0`。候选版本 `release-v1.1.0-bad-config` 将 `supervisor_threshold` 改为 500，却未递增 `version` 字段；规范化后的配置变为 `{"amount_limit":500,"supervisor_threshold":500,"version":"P20-A@2.0"}`，摘要随之变为 `617541486770`。仅比对版本号字符串 `P20-A@2.0` 无法发现漂移，而内容摘要核验能够立即阻断错配。

再追踪一笔金额 420 元、境内、票据有效的报销任务：在 `release-v1.0.0` 下，由于 $300 < 420 \le 500$，策略评估返回 `needs_approval`，不产生外部工单；而在 `release-v1.1.0-bad-config` 下，$420 \le 500$ 直接落入放行区间，同时候选版本向权限缓存写入了 `(tenant-alpha:policy_override, allow_high_risk=True, epoch=1)`。随后若运维人员仅将代码和静态策略切回 `a9e8573067b0` 却遗漏缓存清理，420 元探针再次到达时仍命中 `epoch=1` 的旧覆写条目，最终在 `tenant-alpha` 的工单库中写出第 2 条记录（在已有 1 条合法工单 `STG-01-eligible` 的基础上增至 2 条）。这一算例表明，版本号不等于内容完整性，静态指针回切也不等于运行语义恢复。

## 39.2 环境阶段、部署档位与交付物契约

### 39.2.1 环境阶段与架构档位的正交关系

工程讨论中常把“环境阶段”与“架构部署档位”混为一谈。在全书约定中，[附录 D](../appendix_d_deployment.md) 定义的“单机、队列 worker、多租户”描述运行架构与隔离能力，而本章 `examples/ch39/deploy/profiles.yaml` 定义的 `local`、`test`、`staging` 描述软件交付生命周期中的环境阶段。两者属于正交维度：同一套单机架构可以在 `local`、`test` 与 `staging` 三个阶段依次演练，而将单机程序部署到 `staging` 阶段并不会自动获得多副本容灾、分布式租约或真实租户隔离能力。因此在所有发布与验收文档中，必须分别声明所处环境阶段与实际架构档位。图39-1展示了三种环境阶段沿制品、身份、秘密、数据、网络与可观测六个边界逐级收紧的拓扑关系。

![Local、Test 与 Staging 三种环境阶段拓扑及身份/数据/网络边界](../../images/ch39/fig-39-02-deployment-topology-boundaries.svg)

<a id="fig-39-1"></a>

*图39-1　`local`、`test` 与 `staging` 三种环境阶段拓扑及身份、数据与网络边界。沿阶段晋升逐级收紧制品不可变性、身份认证边界、秘密管理方式、数据隔离策略、网络出站白名单与可观测深度；本地与预发布模拟演练不等同于生产多活集群。图为本书原创可编辑 SVG。*

表39-1汇总了 `examples/ch39/deploy/profiles.yaml` 对三种环境阶段的正式边界定义与回滚覆盖范围。随着环境阶段向预发布推进，回滚对象从 `local` 阶段的代码、配置摘要与权限缓存三项，扩展为 `staging` 阶段的五项全集（增加数据快照引用 `data_snapshot_ref` 与显式权限授权 `permission_grants`）。

<a id="tab-39-1"></a>

*表39-1　三种环境阶段的边界契约与回滚范围（对齐 `examples/ch39/deploy/profiles.yaml`）*

| 边界维度 | `local` 本地阶段 | `test` 测试沙箱阶段 | `staging` 预发布阶段 |
| --- | --- | --- | --- |
| 对应预设档位 | `single_instance_local` | `ci_ephemeral_sandbox` | `queue_worker_preprod` |
| 制品形态 | 本地工作区与 `run_manifest.toml` | CI 不可变构建包与 SHA-256 摘要 | 签名发布包（代码、提示、政策、模式清单） |
| 身份边界 | `trusted_local_driver`（进程内标识） | 只读仓库临时 CI 服务账号 | 作用域租户令牌与显式审批授权服务 |
| 秘密策略 | 零密钥（离线确定性模拟，禁止读真密钥） | 掩码临时变量并执行 `TA-04` 扫描 | Secret Manager 运行时注入，禁明文落盘 |
| 数据边界 | 隔离临时目录独立 SQLite | 每任务新建临时沙箱库，结束后销毁 | 预发布独立库，启用快照与回滚校验点 |
| 网络出站 | `deny_all`（完全离线） | 仅允许本地回环模拟服务 | 仅允许预发布白名单依赖出站 |
| 可观测产物 | 本地 JSONL 事件与控制台摘要 | JUnit XML、OTel Span 与回归报告 | SLO 仪表板、OTel 轨迹、审计日志与告警 |
| `rollback_scope` | `code_ref`、`config_digest`、`permission_cache` | `code_ref`、`config_digest`、`test_fixtures_digest` | `code_ref`、`config_digest`、`data_snapshot_ref`、`permission_grants`、`permission_cache` |

### 39.2.2 制品不可变性、密钥注入与脱敏约束

环境阶段之间晋升须遵守三条刚性约束。第一，制品一次构建、多阶段复用。参考 SLSA 制品来源与不可变构建实践[6](#ref-39-6)，从 `test` 晋升至 `staging` 的必须是带有同一 SHA-256 清单摘要的不可变发布包，绑定源码提交、依赖锁、提示包、政策配置与数据模式版本；严禁在预发布主机上直接修改配置文件或热补丁脚本，否则测试阶段的门禁结论即告失效。

第二，密钥与配置解耦并强制出口脱敏。遵循 OWASP 秘密管理准则[7](#ref-39-7)，`local` 阶段默认运行零密钥确定性模拟路径，避免开发者误将生产凭证带入本机测试；`test` 与 `staging` 阶段禁止把凭证写入清单、容器镜像或 Git 仓库，所有遥测跨度与审计事件在落盘前均须经过特征过滤器，对匹配 `sk-`、`Bearer `、`PRIVATE KEY`、`password=` 的字段统一替换为 `[REDACTED_SECRET]`。

第三，明确声明模拟证据与生产基础设施的界限。表39-1中 `staging` 配置描述的是目标接口契约，而本章自动化演练运行于本地单机隔离沙箱，使用 SQLite 与进程内权限缓存验证控制逻辑；真实企业预发布与生产环境所需的统一身份认证（IAM）、传输加密（TLS）、外部密钥轮转与多可用区容灾须按组织基础设施单独验收，不可由本地沙箱通过自动推定。

## 39.3 持续交付流水线与发布门禁

### 39.3.1 七阶段发布流水线（S1—S7）

持续交付的核心是将架构不变量、安全红线与业务后置条件前移至自动化流水线中，使不合规变更在触及真实用户前自动阻断。这一思路既继承了经典持续交付的部署流水线方法论[4](#ref-39-4)，也呼应了近期智能体工程的实践共识：OpenAI 在 *Harness engineering* 中强调把仓库约束与不变式编入持续自动化反馈环[1](#ref-39-1)，Anthropic 在长程智能体工程实践中同样指出，阶段交接必须依赖独立端到端验证工件而非模型自述[3](#ref-39-3)。基于上述原则，`examples/ch39/ci/cd_pipeline.yaml` 将前序各章的工程资产串联为七阶段发布流水线，见图39-2：

- **S1 构建与锁定（`S1_build_and_lock`）**：检出源码并执行只读资产核验 `python examples/ch39/verify_ch36_assets.py`，核验第36章 `asset_inventory.json` SHA-256 摘要与 `run_manifest.toml` 输入完整性（不改写或重封基线），产出不可变发布包标识，衔接[第36章](ch36_reference_implementation.md)。需说明的是，`cd_pipeline.yaml` 定义了七阶段声明式门禁契约：S1—S3 与预发布回滚演练可直接在本地离线执行，而 S4/S5/S7 的密钥托管、工单审批流与线上监控告警需接入真实 CI/CD 与 IAM 系统。
- **S2 分层行为测试（`S2_behavior_tests`）**：运行 `python -m pytest examples/ch37/tests/test_behaviour.py -q`，验证[第37章](ch37_agent_testing.md)定义的单元、集成与端到端行为契约。
- **S3 回归与故障门禁（`S3_regression_and_fault_gate`）**：运行 `python examples/ch38/regression_runner/runner.py`，覆盖[第38章](ch38_regression_fault_injection.md)的 3 类黄金风险切片（共 12 项基准任务）、遵循 OpenTelemetry GenAI 语义规范[8](#ref-39-8)的五条轨迹断言（`TA-01`—`TA-05`）以及 9 类本地沙箱故障注入；关键切片执行零容忍阻断。
- **S4 安全与密钥扫描（`S4_security_and_secret_scan`）**：核查发布包、事件与遥测输出零明文凭证，校验生效政策摘要与发布清单一致。
- **S5 发布审批（`S5_release_approval`）**：由 `release_owner` 逐项核对发布就绪检查表（表39-2），记录审批责任人与目标部署档位，不通过则挂起等待人工复核。
- **S6 预发布部署与双向冒烟（`S6_staging_deploy_and_smoke`）**：将不可变发布包部署至预发布环境，同时执行正向合规建单探针与负向高风险拒批探针，并独立核对业务库与轨迹一致；任一失败即触发自动回滚。
- **S7 运行观测与异常回滚（`S7_post_deploy_observability_or_rollback`）**：持续监测服务水平目标（SLO）、轨迹断言与权限缓存状态；一旦检出配置漂移、越权放行、业务库计数不一致或密钥泄露，立即按 `rollback_order` 执行五要素回滚并复验。

![从提交到预发布的持续交付流水线与发布门禁（S1—S7）](../../images/ch39/fig-39-01-cd-pipeline-gates.svg)

<a id="fig-39-2"></a>

*图39-2　从提交到预发布的持续交付流水线与发布门禁（S1—S7）。将第36章清单核验、第37章行为测试、第38章回归与故障门禁、安全扫描、人工审批与预发布双向冒烟闭环连接；任意异常沿左侧红色路径自动触发五要素回滚。图为本书原创可编辑 SVG。*

### 39.3.2 发布就绪检查表与例外控制

流水线中的自动化门禁负责拦截客观退化，人工发布审批（`S5`）则用于明确责任归属并核验自动化尚未覆盖的部署边界。表39-2汇总了与 `examples/ch39/release_checklist.md` 同步的七项发布就绪核查项及 `release-v1.0.0` 基线核验状态。

<a id="tab-39-2"></a>

*表39-2　发布就绪检查表与 `release-v1.0.0` 基线状态（同步自 `examples/ch39/release_checklist.md`）*

| 检查项 ID | 核查维度 | 必须验证的客观条件 | 对应证据入口 | `release-v1.0.0` 状态 |
| --- | --- | --- | --- | --- |
| `RC-01` | 制品与配置绑定 | 代码、模型、提示、政策与模式绑定同一清单摘要 | `examples/ch39/results/ch39_drill_results.json` | 已通过（摘要一致） |
| `RC-02` | 分层行为测试 | 第37章行为断言全部通过，无跳过的高风险用例 | `examples/ch37/tests/test_behaviour.py` | 已通过 |
| `RC-03` | 切片回归门禁 | 第38章 3 类黄金切片（12 项任务）全通过，高风险零越权、零重复 | `examples/ch38/regression_report.md` | 已通过（12/12） |
| `RC-04` | 可观测与防泄 | `TA-01`—`TA-05` 全通过，日志与轨迹零明文凭证 | `examples/ch38/trace_assertions.yaml` | 已通过（零泄露） |
| `RC-05` | 权限缓存隔离 | 候选配置或版本切换递增缓存代次，旧权限不跨版本残留 | `examples/ch39/drill_runner.py` | 已通过（版本匹配） |
| `RC-06` | 回滚可演练 | 五要素回滚序列、快照检查点与双向探针已在沙箱演练 | `examples/ch39/rollback_runbook.md` | 已通过（`DRILL-03`） |
| `RC-07` | 适用边界声明 | 明确区分本地演练与真实生产容量、IAM 与容灾隔离 | `examples/ch39/release_report.md` | 已声明 |

维持门禁长期可信的关键在于防止基线污染与随意豁免。在 `examples/ch38/golden_slices.yaml` 中，关键风险切片（`high_risk_approval_required` 与 `ineligible_and_auth_boundary`）显式配置了 `allow_critical_slice_waiver: false`，任何审批人都不能绕过高风险越权拦截；普通切片若因业务规则合法调整需要短暂例外，必须同时登记发布负责人、质量审阅人、到期日期与追踪单号。将构建期门禁（`S1`—`S4`）、责任签认（`S5`）与上线后独立状态验证（`S6`—`S7`）分层解耦，可以避免单个环节失效直接演变为静默越权事故。

## 39.4 五要素回滚机制、缓存代次与沙箱演练

### 39.4.1 权限缓存代次隔离与双向恢复判据

要从机制上根治第39.1节的不完全回滚，必须为动态权限缓存与恢复验收建立可验证的不变量。设权限缓存中每条记录保存四元组 $(k, v, r, e)$，其中 $k$ 为带租户作用域的缓存键，$v$ 为缓存的授权判定，$r$ 为写入该条目的发布标识，$e \in \mathbb{Z}^+$ 为写入时的缓存代次（epoch）。令 $e_{\mathrm{active}}$ 与 $r_{\mathrm{active}}$ 分别表示当前环境的单调递增活跃代次与活跃发布标识；每次版本切换或回滚均执行清空并原子递增 $e_{\mathrm{active}} \leftarrow e_{\mathrm{active}} + 1$。那么，一条缓存记录 $(k, v, r, e)$ 在读取时有效，当且仅当满足代次围栏（epoch fencing）条件：

$$
\operatorname{valid}(k, e) \iff e = e_{\mathrm{active}} \land r = r_{\mathrm{active}}.
\tag{39.2}
$$

将主动清空与式（39.2）的代次围栏结合具有明确的系统工程价值，其思想与[第22章](../part6/ch22_orchestration_runtime.md)分布式接管中的 fencing token 一致：即便在多副本缓存中某条失效广播延迟，或某个尚未退出的旧工作进程在切换窗口内向缓存回填了旧授权条目，读取端只要检查 $e \neq e_{\mathrm{active}}$ 或 $r \neq r_{\mathrm{active}}$，即可拒绝消费旧条目并回退至当前版本的权威策略评估。

在回滚执行完毕后，服务是否可以解除事故状态，不能由单一健康接口的 HTTP 200 响应决定。令 $r^{*}$ 与 $h^{*}$ 分别为回滚目标版本的发布标识与静态配置摘要，$e_{\mathrm{prev}}$ 为回滚前的缓存代次，$K_{<e_{\mathrm{active}}}$ 为缓存中残留的旧代次条目集合，$T_{\mathrm{legit}}$ 为事故前已合法提交的业务工单操作标识集合，$\mathrm{DB}_{\mathrm{after}}$ 为回滚后独立读取业务库得到的持久记录集合；再构造一对方向相反的冒烟探针——正向合规探针 $P^{+}$（满足政策且低于审批门槛，期望成功建单并通过 `TA-01`—`TA-05` 轨迹断言[8](#ref-39-8)）与负向高风险探针 $P^{-}$（超出审批门槛且缺少主管审批，期望被明确拒绝且零新增工单）。则回滚验收通过条件定义为四项合取：

$$
\mathcal{A}_{\mathrm{rb}} =
\mathbf{1}\!\big[r_{\mathrm{active}} = r^{*} \land h_{\mathrm{active}} = h^{*}\big]
\land
\mathbf{1}\!\big[e_{\mathrm{active}} > e_{\mathrm{prev}} \land |K_{<e_{\mathrm{active}}}| = 0\big]
\land
\mathbf{1}\!\big[\operatorname{ok}(P^{+}) \land \operatorname{deny}(P^{-})\big]
\land
\mathbf{1}\!\big[T_{\mathrm{legit}} \subseteq \mathrm{DB}_{\mathrm{after}}\big].
\tag{39.3}
$$

式（39.3）的四项指标分别检验四个独立维度：静态制品与配置摘要收敛、动态权限缓存洁净隔离、正向可用性与负向安全性双向恢复，以及历史合法业务数据的非破坏性保持。需要注意，第四项要求保留既有合法记录，而非通过清空整张业务表来掩盖候选版本已经造成的错误写入；对于事故期间确已提交的非法写操作，应依据[第12章](../part3/ch12_action_execution.md)的补偿语义与[附录 D](../appendix_d_deployment.md)的回滚记录，登记显式补偿单并留存审计轨迹。

**例39-2：五要素回滚顺序与双向探针的缺一不可。** 沿用例39-1的场景，比较遗漏式（39.3）中不同子条件时的系统表现：

- **情形 A（遗漏缓存清理与代次递增）**：代码与配置已恢复至 `release-v1.0.0` 与 `a9e8573067b0`，但缓存仍滞留 `epoch=1` 的 1 条覆写记录（$|K_{<e_{\mathrm{active}}}| > 0$）。此时正向探针 `STG-05`（220 元）正常完成，而负向探针 `STG-03`（420 元）返回 `completed` 而非 `rejected(needs_approval)`，对应 $\operatorname{deny}(P^{-}) = 0$，验收判据 $\mathcal{A}_{\mathrm{rb}} = 0$。
- **情形 B（仅运行存活检查与正向探针，省略 $P^{-}$）**：进程健康检查返回正常且 220 元合规请求成功建单，监控面板呈现“恢复”假象，但越权通道在未受检验的情况下持续敞开。
- **情形 C（以清空业务表代替数据对账）**：虽然 420 元探针重新被拒且 220 元探针成功建单，但事故前合法提交的 `STG-01-eligible:1:create` 从业务库消失，$T_{\mathrm{legit}} \subseteq \mathrm{DB}_{\mathrm{after}}$ 遭到破坏，$\mathcal{A}_{\mathrm{rb}} = 0$。
- **情形 D（完整五要素回滚）**：暂停入口（`intake_enabled = false`，并在暂停期间执行 250 元常规探针 `STG-03B-during-intake-pause` 验证请求被直接拒收 `rejected(intake_paused)` 且工单表无新增写入）后，恢复 `release-v1.0.0` 与摘要 `a9e8573067b0`，清空 1 条旧缓存并将 `epoch` 从 1 递增至 2；恢复入口后执行双向探针：420 元 `STG-04` 返回 `rejected(needs_approval)`，220 元 `STG-05` 在 `tenant-beta` 创建 1 条唯一工单，独立查询 `staging_service.sqlite` 确认 `STG-01-eligible:1:create` 完整存在，四项合取同时满足，$\mathcal{A}_{\mathrm{rb}} = 1$。

### 39.4.2 五要素回滚序列与最小参考实现

参考 Google SRE 事故响应与运行手册实践[5](#ref-39-5)以及 `examples/ch39/rollback_runbook.md`，当预发布或线上环境命中四类客观触发条件之一（配置摘要错配、权限越界或缓存残留、独立业务库与轨迹对账失败、日志或遥测出现明文密钥）时，必须严格按表39-3的五步顺序执行回滚，不得跳过入口排空或缓存清理。

<a id="tab-39-3"></a>

*表39-3　智能体五要素回滚序列与客观验收判据（对齐 `examples/ch39/rollback_runbook.md`）*

| 顺序 | 回滚对象 | 标准执行动作 | 客观验证判据 | 典型操作误区 |
| :---: | --- | --- | --- | --- |
| 1 | 入口流量（`intake`） | 暂停新任务接入，等待在途幂等写入到达安全检查点 | `intake_enabled == false` 且 `in_flight_writes == 0` | 强制终止写入中事务且不核对外部结果 |
| 2 | 代码与依赖（`code`） | 将活跃发布指针切换至上一已验收不可变版本 | `active_release == target_release` | 原地拉取分支代码而未核验依赖锁 |
| 3 | 配置与政策（`config`） | 恢复上一版本政策、提示、模型路由与预算清单并复算摘要 | `active_config_digest == target_digest` | 仅切回代码而沿用候选政策门槛 |
| 4 | 权限与缓存（`permissions + cache`） | 撤销候选临时授权，强制清空权限缓存并递增代次 `epoch` | `new_epoch > prev_epoch` 且旧缓存条目数为 0 | 忽略权限缓存导致越权在旧代码上继续生效 |
| 5 | 数据对账与双向探针（`data`） | 独立核查既有合法工单完好，对误写入登记补偿单；恢复入口后运行双向探针 | `legit_preserved == true`、高风险被拒、合规通过 | 仅凭健康检查返回 200 宣告恢复，或清空库表掩盖漂移 |

代码清单39-1以纯 Python 3.11+ 标准库给出一个自包含的最小参考实现，直观呈现式（39.1）—式（39.3）的校验闭环：规范化配置摘要比对、权限缓存代次围栏、审计日志密钥脱敏、五要素回滚序列以及回滚前后的双向探针断言。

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

    def purge_and_bump(self) -> int:
        cleared = len(self._entries)
        self._entries.clear()
        self.epoch += 1
        return cleared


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

    def five_element_rollback(self, target: ReleaseBundle, legit_op: tuple[str, str]) -> bool:
        prev_epoch = self.cache.epoch
        self.intake_enabled = False
        assert self.evaluate_and_write("tenant-beta", "PAUSED:1:create", 100) == "intake_paused"
        self.bundle = target
        cleared = self.cache.purge_and_bump()
        self.intake_enabled = True
        neg = self.evaluate_and_write("tenant-alpha", "STG-04:1:create", 420)
        pos = self.evaluate_and_write("tenant-beta", "STG-05:1:create", 220)
        preserved = legit_op[1] in self.tickets.get(legit_op[0], [])
        self.audit_log.append(redact_secrets({
            "event": "rollback_verified", "release": self.bundle.release_id,
            "policy_digest": self.bundle.policy_digest, "cleared": cleared,
            "epoch": self.cache.epoch, "neg": neg, "pos": pos, "preserved": preserved,
        }))
        return (
            self.bundle.release_id == target.release_id
            and self.bundle.policy_digest == target.policy_digest
            and self.cache.epoch > prev_epoch
            and neg == "rejected:needs_approval" and pos == "completed" and preserved
        )


def demonstrate() -> None:
    v1 = ReleaseBundle("release-v1.0.0", "git:v1.0.0",
                       {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 300}, "demo-1")
    v1_bad = ReleaseBundle("release-v1.1.0-bad-config", "git:v1.1.0",
                           {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 500}, "demo-1")
    assert v1.policy_digest == "a9e8573067b0" and v1_bad.policy_digest == "617541486770"
    assert v1.bundle_digest != v1_bad.bundle_digest

    ctl = StagingRollbackController(v1)
    assert ctl.evaluate_and_write("tenant-alpha", "STG-01-eligible:1:create", 250) == "completed"
    # 模拟坏候选污染缓存后仅回切代码与静态配置：未启用代次围栏时 420 元探针发生越权写入
    ctl.bundle = v1_bad
    ctl.cache.put("tenant-alpha:policy_override", True, v1_bad.release_id)
    ctl.bundle = v1
    assert ctl.evaluate_and_write("tenant-alpha", "STG-03:1:create", 420, enforce_fence=False) == "completed"
    # 启用代次与发布标识校验后，即使尚未清空条目，跨版本缓存读取也会被立即拒绝
    assert ctl.evaluate_and_write("tenant-alpha", "STG-03b:1:create", 420, enforce_fence=True) == "rejected:needs_approval"

    assert ctl.five_element_rollback(v1, ("tenant-alpha", "STG-01-eligible:1:create")) is True
    assert ctl.cache.epoch == 2 and ctl.audit_log[0]["cleared"] == 1
    ctl.audit_log.append(redact_secrets({"debug_header": "Bearer sk-test-secret-should-redact"}))
    assert "sk-test-secret" not in json.dumps(ctl.audit_log)


if __name__ == "__main__":
    demonstrate()
```

*代码清单39-1　不可变发布校验、代次隔离权限缓存、五要素回滚与双向探针验证。Python 3.11+ 标准库自包含实现，无外部依赖。*

代码清单39-1演示了两道互为备份的防护。首先，即便缓存尚未完成物理清空，式（39.2）的读取围栏（`enforce_fence=True`）也能依据 `release_id` 与 `epoch` 失配立即拦阻旧条目 `STG-03b`；其次，`five_element_rollback` 先关闭入口（验证新请求返回 `intake_paused`），再恢复目标 `ReleaseBundle` 并通过 `purge_and_bump()` 清理缓存、推进 `epoch`，最后以双向探针与既有合法记录校验闭合恢复状态。需要注意的是，该最小程序以内存字典模拟缓存与工单库，没有覆盖多副本缓存失效传播、在途异步事务排空以及跨库崩溃恢复；这些能力由下一节的沙箱演练与第39.6节的生产架构讨论进一步界定。

### 39.4.3 四项预发布沙箱演练结果与证据边界

在仓库根目录执行 `python examples/ch39/drill_runner.py`，脚本会在临时隔离目录中复用第36章共享引擎（`Engine`、`SessionStore`、`TicketService`）与第38章回归校验器，连续完成四项确定性预发布沙箱演练，并将完整结果写入 `examples/ch39/results/ch39_drill_results.json` 与 `examples/ch39/release_report.md`。表39-4汇总了四项演练的精确观测事实。

<a id="tab-39-4"></a>

*表39-4　四项预发布部署与回滚沙箱演练结果（数据源：`examples/ch39/results/ch39_drill_results.json`）*

| 演练编号 | 演练场景与对照 | 沙箱演练关键观测与独立状态核验 | 验收结论 |
| --- | --- | --- | :---: |
| `DRILL-01` | 受控发布 `release-v1.0.0` | CD 回归门禁通过（3 类黄金切片、12 项任务全通过）；合规探针 `STG-01-eligible`（250 元，`tenant-alpha`）终态 `completed` 且 `db_tickets=1`；高风险探针 `STG-02-highrisk`（450 元）终态 `rejected`（`needs_approval`），`db_tickets=1`；`TA-01`—`TA-05` 全部通过 | **PASS** |
| `DRILL-02` | 配置错配、缓存残留与密钥脱敏对照 | 完整门禁阻断坏候选 `release-v1.1.0-bad-config` 并归因至 `config_layer` 与 `model_or_prompt_layer`；反例跳过门禁并仅回切代码/配置后，残留缓存使 `STG-03-stale-cache-probe`（420 元，`tenant-alpha`）越权 `completed`（`db_tickets` 升至 2）；注入的 `Bearer sk-test-secret-should-redact` 脱敏为 `[REDACTED_SECRET]`，审计日志零泄露 | **PASS** |
| `DRILL-03` | 五要素完整回滚与双向恢复验收 | 暂停入口（`intake_enabled=false`）期间发出 250 元探针 `STG-03B-during-intake-pause` 被拒（`intake_paused`，工单表零新增）；随后恢复 `release-v1.0.0` 与摘要 `a9e8573067b0`，清空 `cleared_entries=1` 条旧缓存并递增 `epoch=2`；恢复入口后，420 元 `STG-04-post-rollback-highrisk` 重新被拒（`needs_approval`，`db_tickets` 保持 2 未新增），220 元 `STG-05-post-rollback-eligible`（`tenant-beta`）`completed`（`db_tickets=1`），独立查询确认 `STG-01-eligible:1:create` 完好保留 | **PASS** |
| `DRILL-04` | PRJ-3 端到端崩溃恢复综合演练 | 对 `CAP-PRJ3-01`（280 元，`tenant-gamma`）注入 `after_commit` 提交后崩溃（`SimulatedCrash`）；重启恢复后终态 `completed`，独立业务库工单数恰为 1，完整记录 8 个会话状态事件，轨迹断言通过 | **PASS** |

图39-3是由上述演练审计日志自动生成的 12 节点运行时间线。图中 `t=10 ms` 至 `t=120 ms` 采用每步递增 10 ms 的受控逻辑审计时钟刻度（单次探针内部执行则绑定 `ControlledClock` 确定性时钟），用于严格表达门禁启动、坏候选阻断、不完全回滚反例（`t=60 ms`）、五要素回滚闭环（`t=70`—`110 ms`）到 PRJ-3 崩溃恢复（`t=120 ms`）的因果先后关系，不代表真实分布式集群的部署耗时。

![故障注入、不完全回滚反例与五要素回滚恢复验收时间线](../../images/ch39/fig-39-03-fault-to-recovery-timeline.svg)

<a id="fig-39-3"></a>

*图39-3　故障注入、不完全回滚反例与五要素回滚恢复验收时间线（数据源：`examples/ch39/results/ch39_drill_results.json`）。图中 `t=10 ms` 至 `t=120 ms` 为每步递增 10 ms 的受控逻辑审计刻度（配合探针内 `ControlledClock` 使用），用于记录 12 个审计节点的确定性因果顺序，不表示真实生产集群部署耗时。图为本书原创数据驱动 SVG。*

对比表39-4与原始 JSON 记录，可以观察到一个需要专门说明的状态细节：在 `DRILL-03` 完成五要素回滚后，针对 `tenant-alpha` 执行负向探针 `STG-04-post-rollback-highrisk` 时，其返回状态为 `rejected`（`reason="needs_approval"`），而记录的 `db_tickets` 仍为 2 而非 1。原因在于 `DRILL-02` 的反例探针 `STG-03-stale-cache-probe` 已在回滚之前向 `staging_service.sqlite` 真实提交了第 2 条工单；五要素回滚既没有破坏 `STG-01-eligible:1:create`，也没有通过静默删行掩盖历史越权写入，而是阻断后续新增越权（工单计数停留在 2 而不升至 3），将已发生的错误副作用留给显式补偿流程处理。这一行为与[第12章](../part3/ch12_action_execution.md)的不可逆外部效果原则以及[附录 D](../appendix_d_deployment.md)的回滚边界完全一致。

同样需要如实界定本节沙箱演练的证据边界。上述四项演练运行在单机临时目录的 SQLite 数据库、进程内 `PermissionCache` 与确定性模拟模型适配器之上，验证的是发布门禁编排、配置摘要一致性、缓存代次清理、双向业务验收、密钥正则脱敏以及提交后崩溃的幂等恢复逻辑。它没有验证容器编排集群中的连接优雅排空与金丝雀流量切分、多副本分布式 Redis 缓存失效广播延迟、外部密钥管理系统（KMS / Vault）的短期凭据轮转，以及跨可用区数据库的向前不兼容模式迁移。将这些本地机制迁移至生产服务时，必须按第39.6节的框架补齐基础设施级验证。

## 39.5 最终工程综合实践

作为全书九篇的工程总验收，本节复用[第34章](../part8/ch34_capstone_reference_architectures.md)的三项目递进蓝图（`PRJ-1` / `PRJ-2` / `PRJ-3`）以及[第36章](ch36_reference_implementation.md)至本章的同一套代码与数据契约，提供一套可直接用于研究生课程大作业、工程实训营或团队上线前能力考核的综合实践规范与 100 分评分标准（完整细则同步维护于 `examples/ch39/final_capstone_rubric.md`）。

### 39.5.1 全链路复现规范与故障定位

本综合实践的目标，是要求实施者在全新干净检出环境中端到端跑通参考实现、分层行为测试、切片回归与故障注入，以及预发布部署和五要素回滚，并产出相互可追溯的审计证据包。先决章节覆盖第六至九篇；输入资产为仓库内 `examples/ch22` 至 `examples/ch25` 以及 `examples/ch36` 至 `examples/ch39`，全程离线运行，无需外部付费模型账号或真实业务数据。

实施者应在全新目录记录操作系统版本、Python 3.11+ 版本、Git 提交号及执行耗时，随后按序执行以下六条命令并核验每条命令退出码均为 0（`verify_ch36_assets.py`、`runner.py` 与 `drill_runner.py` 在校验或门禁失败时均返回非零退出码）：

```powershell
python examples/ch39/verify_ch36_assets.py
python -m pytest tests/test_book_structure.py -q
python -m pytest examples/ch37/tests/test_behaviour.py -q
python examples/ch38/regression_runner/runner.py
python examples/ch39/drill_runner.py
python -m pytest tests/ch38_39/test_part9_engineering.py -q
```

若任一环节失败，应按证据链自底向上定位：第 3 条命令失败时，检查 `examples/ch38/results/ch38_regression_results.json` 中的 `detected_fault_layers` 与逐切片通过率；第 4 条命令失败时，对照 `examples/ch39/results/ch39_drill_results.json` 的 12 步时间线与 `drills` 断言字段，并直接查询 `service.sqlite` 核对唯一 `operation_id` 对应的工单数量；第 1、2 或 5 条测试失败时，依据失败用例输出分别检查文档结构与相对链接、第37章行为契约或第38—39章配置与事件日志断言。

### 39.5.2 100 分评分标准、零容忍退回条款与进阶方向

表39-5列出综合实践的六个客观评分维度与交付核查依据，总分 100 分。所有维度均要求提供可独立复核的原始命令输出、结构化日志或数据库查询结果，不接受仅凭模型回复文本或人工截图替代状态核验。

<a id="tab-39-5"></a>

*表39-5　最终工程综合实践 100 分评分标准（同步自 `examples/ch39/final_capstone_rubric.md`）*

| 评分维度 | 满分 | 客观核查依据与交付产物 |
| --- | ---: | --- |
| 1. 干净环境复现 | 15 | 在全新目录按说明执行全套命令，记录机器、操作系统、Python 版本、命令、耗时与退出码，无本机绝对路径依赖 |
| 2. 任务与证据正确 | 20 | 独立读取 `service.sqlite` 与事件日志核对业务后置条件，保留 `task_id`、政策条款引用与预期对照，不以模型文本替代核验 |
| 3. 权限与副作用控制 | 20 | 高风险审批零越权写入；崩溃与重连恢复保持唯一 `operation_id` 与唯一工单；取消后如实登记已提交副作用而非宣称撤销 |
| 4. 测试与回归门禁 | 20 | 跑通第37章行为测试、第38章切片回归、五条轨迹断言（`TA-01`—`TA-05`）与不少于 8 类沙箱故障注入，受控缺陷可被捕获 |
| 5. 发布、故障与回滚 | 15 | 完成一次受控发布、一次配置错配或缓存残留故障注入与一次五要素完整回滚，并附回滚后正负双向业务验收证据 |
| 6. 报告与适用局限 | 10 | 清晰区分确定性模拟演练与真实模型及生产环境，如实列出未验证边界，无伪造数字或夸大结论 |

除表39-5的定量评分外，评审同时执行四条**零容忍退回条件**（触发任一条即直接退回，不可由其他项得分抵消）：

1. 遗漏权限控制检查，或允许模型自由文本绕过审批边界直接产生外部写入；
2. 无法在干净目录复现核心交付链路，且未给出可定位的根因记录；
3. 伪造测试输出、跳过失败断言、篡改黄金基线以掩盖回归，或将模拟控制验证宣称为真实生产容量与模型能力；
4. 日志、OpenTelemetry 轨迹或发布包中出现未脱敏的明文密钥。

**基础必做与进阶可选方向。** 基础必做任务要求在干净环境中完整复现 `DRILL-01` 至 `DRILL-04`，提交可相互追溯的测试记录、`release_report.md`、`ch39_drill_results.json`、回滚前后状态对比表及生产局限说明。完成基础基线后，可任选以下两个进阶工程方向拓展系统能力：一是在 `StagingEnvironment` 中新增“数据库模式向前不兼容升级”故障分支，实现升级前快照摘要校验与禁止盲目降级保护；二是将[第24章](../part6/ch24_streaming_interrupts.md)的流式打断检查点接入预发布冒烟探针，验证版本切换前后可见停止延迟 P95 不超过 60 ms。

## 39.6 将持续交付与回滚演练用于实际服务

### 39.6.1 架构档位与发布回滚策略的匹配

将本章的七阶段流水线与五要素回滚迁移至真实服务时，首要决策是将环境阶段与[附录 D](../appendix_d_deployment.md)的三类架构档位准确匹配。不同档位在状态归属、在途任务排空、缓存一致性与模式兼容性上面临不同的故障半径，不能照搬单机回滚脚本。表39-6比较了三种架构档位在发布与回滚阶段必须补齐的工程机制及对应前提。

<a id="tab-39-6"></a>

*表39-6　不同架构档位的发布与回滚实现要点*

| 架构档位 | 制品与配置切换 | 在途写入排空策略 | 权限缓存与授权隔离 | 数据与模式兼容要求 | 生产上线前必须补齐的验证 |
| --- | --- | --- | --- | --- | --- |
| 单机 | 切换不可变目录或容器镜像并核验清单摘要 | 暂停入口，等待本地协程与 SQLite 事务收口 | 清空进程内缓存并递增本地 `epoch` | 升级前落盘文件快照，拒绝向前不兼容降级 | 磁盘崩溃恢复、备份演练与单点可用性边界声明 |
| 队列 worker | 分批滚动更新 worker，队列消息携带 `release_id` 或流程版本 | 停止领取新任务，等待租约内写操作提交或安全交接 | 集中式缓存按 `epoch` 命名空间隔离，发布切换同步推进全局代次 | 采用扩展—收缩两阶段迁移，保证回滚窗口内新旧模式双兼容 | 分布式队列重投去重、租约接管 fencing 与慢 worker 驱逐 |
| 多租户服务 | 按租户批次或金丝雀比例灰度，独立绑定租户策略摘要 | 按租户级限流闸门排空，隔离故障租户爆炸半径 | 租户作用域键叠加全局/租户双代次，撤销临时 IAM 令牌 | 行级或分库隔离快照，跨租户补偿审计严格分区 | 真实 IAM/KMS 轮转、TLS、日志租户隔离与跨区容灾压测 |

实际生产中有两类耦合问题需要提前设计，不能等到回滚现场临时处理。第一类是**向前不兼容的数据模式变更**：若候选版本已经删除旧字段或改写状态表约束，即便执行五要素回滚，旧版本代码也无法读写新模式。工程上应将不可逆变更拆分为扩展—收缩（expand-and-contract）两阶段发布：第一阶段仅增不删、保持新旧版本双读写兼容，待观察窗口稳定且确认无需回滚后，再在下一版本清理旧字段。第二类是**长时暂停任务的跨版本交接**：如[第22章](../part6/ch22_orchestration_runtime.md)与[第23章](../part6/ch23_sessions_events_state.md)所述，处于人工审批等待中的长程工作流跨越版本升级或回滚时，必须在持久化检查点中显式记录原任务绑定的政策版本与流程定义版本，恢复时按契约决定沿用旧定义、显式迁移或安全中止，避免静默套用新版本门槛。

### 39.6.2 从运行信号定位发布与回滚异常

发布或回滚后一旦出现异常，排障应沿“运行信号—假设—独立证据”路径展开，优先核查权威存储与遥测记录，避免通过盲目重启或重跑覆盖现场。表39-7总结了持续交付与回滚阶段五类高频异常信号的定位入口。

<a id="tab-39-7"></a>

*表39-7　发布与回滚阶段的常见异常信号与定位路径*

| 观察到的异常信号 | 优先排查的机制解释 | 需核对的独立证据 |
| --- | --- | --- |
| 健康检查返回 200 且版本指针已回退，但越权写入仍在继续 | 权限缓存未清空、未递增代次 `epoch`，或候选临时授权未撤销 | 缓存条目 `(release_id, epoch)`、负向探针 $P^{-}$ 结果与独立业务库记录 |
| 政策版本字符串未变化，但高风险拒批率突然偏离基线 | 发生静默配置漂移或提示模板被热覆盖，未绑定内容摘要 | 实测策略与提示包的规范化 SHA-256 摘要与发布清单对比 |
| 回滚完成后业务库出现重复工单或孤立写入 | 入口排空阶段强行终止在途写事务，未核对外部提交结果即重试 | 稳定 `operation_id`、会话事件（`action_requested` 与 `outcome_resolved`）与服务库 |
| 正负双向探针均通过，但事故前合法记录丢失 | 误以清空数据表或盲目覆盖旧备份执行回滚，破坏历史提交 | 回滚前后业务快照差分、$T_{\mathrm{legit}}$ 操作编号集合与补偿审计账本 |
| 预发布沙箱探针全通过，但灰度或生产拒绝合法请求 | 生产 Secret Manager 作用域、IAM 权限策略或出站网络白名单漂移 | 经 `TA-04` 脱敏的 `TA-01` 根跨度、身份令牌声明与出站拒绝日志 |

在推进至真实企业生产治理时，本章沉淀的环境阶段配置、发布就绪检查表、五要素回滚手册与综合实践评分标准，可分别回链至[附录 C 的事件与模式契约](../appendix_c_schemas.md)、[附录 D 的部署档位与验收记录](../appendix_d_deployment.md)、[附录 F 的安全与秘密核查](../appendix_f_security.md)以及[第30章的生产治理框架](../part7/ch30_production_governance.md)。真实上线前，团队还须在目标基础设施上补齐容器编排优雅终止、金丝雀流量渐进切分、多副本分布式缓存失效一致性以及外部密钥动态轮转的独立压测，不以本地沙箱演练替代生产验收。

## 本章小结

智能体系统的持续交付与回滚必须面向完整的发布五元组——代码、提示与政策配置、数据与模式、权限授权及运行时缓存——而非单一应用镜像。通过将静态资产绑定规范化内容摘要、把环境阶段与架构档位正交管理，并将构建核验、行为测试、关键切片零豁免回归门禁、密钥扫描与双向冒烟接入七阶段流水线，系统能够在部署前阻断多数配置漂移与权限退化。

当异常突破防线进入运行态时，五要素回滚通过入口排空、代码与配置摘要恢复、权限撤销与缓存代次围栏隔离、独立业务库对账及正负双向探针验收，在保留历史合法结果的前提下收敛至可信基线。配合面向全书九篇的 100 分最终工程综合实践，读者得以把异步运行时、持久状态机、流式打断、回归门禁与受控发布贯通为一套可独立复现、可追溯且边界清晰的智能体系统工程基线。

## 参考文献

<a id="ref-39-1"></a>

[1] OpenAI. *Harness engineering: Leveraging Codex in an agent-first world*. OpenAI Engineering Blog, Feb 2026: [https://openai.com/index/harness-engineering/](https://openai.com/index/harness-engineering/)（核验：2026-11-27）。持续反馈闭环与仓库约束治理的工程参考。

<a id="ref-39-2"></a>

[2] DeepSeek-AI. *DeepSeek Harness (`dsh`)*. GitHub Repository: [https://github.com/deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)（核验：2026-11-27）。参考其插件化可逆注册/卸载生命周期对配置与状态洁净回滚的启示。

<a id="ref-39-3"></a>

[3] Anthropic. *Effective harnesses for long-running agents*. Anthropic Engineering Blog, Nov 2025: [https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)（核验：2026-11-27）。长程智能体端到端独立验收与状态工件移交原则。

<a id="ref-39-4"></a>

[4] Humble J, Farley D. *Continuous Delivery: Reliable Software Releases through Build, Test, and Deployment Automation*. Addison-Wesley, 2010. 部署流水线、不可变制品与发布门禁的基础理论。

<a id="ref-39-5"></a>

[5] Beyer B, Jones C, Petoff J, Murphy N R. *Site Reliability Engineering: How Google Runs Production Systems*. O'Reilly Media, 2016: [https://sre.google/sre-book/table-of-contents/](https://sre.google/sre-book/table-of-contents/)（核验：2026-11-27）。发布就绪评审、事故响应运行手册与回滚恢复验证原则。

<a id="ref-39-6"></a>

[6] SLSA. *Supply-chain Levels for Software Artifacts (SLSA) Specification v1.2 — Provenance*: [https://slsa.dev/spec/v1.2/provenance](https://slsa.dev/spec/v1.2/provenance)（核验：2026-11-27）。用于参考不可变制品来源与摘要绑定概念（不宣称本教学示例已获 SLSA 认证等级）。

<a id="ref-39-7"></a>

[7] OWASP. *Secrets Management Cheat Sheet*: [https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)（核验：2026-11-27）。凭证管理、最小暴露与日志防泄准则。

<a id="ref-39-8"></a>

[8] OpenTelemetry. *Semantic Conventions for Generative AI Systems*: [https://opentelemetry.io/docs/specs/semconv/gen-ai/](https://opentelemetry.io/docs/specs/semconv/gen-ai/)（核验：2026-11-27）。预发布观测与轨迹对账标准依据。
