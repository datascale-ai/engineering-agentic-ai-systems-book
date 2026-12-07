# 缩略语与符号表

本表提供全书常用缩略语与主要数学记号的查阅入口。概念定义、易混淆关系及使用条件见[附录A](appendix_a_terms.md)；指标的统计约定见[附录B](appendix_b_metrics.md)。缩写首次进入一章时仍给出全称，表中“入口”指便于理解的解释章，不表示该缩写只能在该章使用。

## 缩略语

| 缩写 | English | 中文含义 | 入口 |
| --- | --- | --- | --- |
| ACL | Access Control List | 访问控制列表 | 第29章 |
| AI | Artificial Intelligence | 人工智能 | 第1章 |
| API | Application Programming Interface | 应用程序编程接口 | 第11—12章 |
| ASR | Automatic Speech Recognition | 自动语音识别 | 第25章 |
| BM25 | Best Matching 25 | 词项匹配检索评分方法 | 第16章 |
| CD | Continuous Delivery | 持续交付 | 第39章 |
| CI | Continuous Integration | 持续集成 | 第37章 |
| CoT | Chain of Thought | 链式推理 | 第8章 |
| CPU | Central Processing Unit | 中央处理器 | 第27章 |
| DAG | Directed Acyclic Graph | 有向无环图 | 第9章 |
| DLQ | Dead-Letter Queue | 死信队列 | 第19、28章 |
| DOI | Digital Object Identifier | 数字对象标识符 | 附录H |
| DPR | Dense Passage Retrieval | 稠密段落检索 | 第16章 |
| E2E | End to End | 端到端 | 第37章 |
| EWC | Elastic Weight Consolidation | 弹性权重巩固 | 第17章 |
| FSM | Finite-State Machine | 有限状态机 | 第23章 |
| GPU | Graphics Processing Unit | 图形处理器 | 第27章 |
| HTTP | Hypertext Transfer Protocol | 超文本传输协议 | 第12章 |
| IAM | Identity and Access Management | 身份与访问管理 | 第29—30章 |
| ID | Identifier | 标识符 | 第3章 |
| IDF | Inverse Document Frequency | 逆文档频率 | 第16章 |
| I/O | Input/Output | 输入/输出 | 第22章 |
| JSON | JavaScript Object Notation | 结构化数据表示格式 | 第6章 |
| LLM | Large Language Model | 大语言模型 | 第2章 |
| MCP | Model Context Protocol | 模型上下文协议 | 第11章 |
| MRR | Mean Reciprocal Rank | 平均倒数排名 | 附录B |
| NDCG | Normalized Discounted Cumulative Gain | 归一化折损累积增益 | 附录B |
| NIST | National Institute of Standards and Technology | 美国国家标准与技术研究院 | 第29章 |
| OAuth | OAuth Authorization Framework | OAuth授权框架 | 第33章 |
| OTel | OpenTelemetry | 开放遥测项目及其规范 | 第38章 |
| OWASP | Open Worldwide Application Security Project | 开放全球应用安全项目 | 第29章 |
| PII | Personally Identifiable Information | 个人可识别信息 | 第29章 |
| PRJ | Project | 本书综合项目的编号前缀 | 第34章 |
| RACI | Responsible, Accountable, Consulted, Informed | 执行、最终负责、咨询、知会责任划分 | 第33章 |
| RAG | Retrieval-Augmented Generation | 检索增强生成 | 第16章 |
| ReAct | Reasoning and Acting | 推理与行动交替的方法 | 第2、8章 |
| RPC | Remote Procedure Call | 远程过程调用 | 第12章 |
| RRF | Reciprocal Rank Fusion | 倒数排名融合 | 第16章 |
| RTP | Real-time Transport Protocol | 实时传输协议 | 第25章 |
| SHA-256 | Secure Hash Algorithm 256-bit | 256位安全散列算法 | 第36、39章 |
| SLI | Service Level Indicator | 服务水平指标 | 第30章 |
| SLO | Service Level Objective | 服务水平目标 | 第30章 |
| SLSA | Supply-chain Levels for Software Artifacts | 软件制品供应链等级框架 | 第39章 |
| SQL | Structured Query Language | 结构化查询语言 | 第12章 |
| SRE | Site Reliability Engineering | 站点可靠性工程 | 第28、30章 |
| SSE | Server-Sent Events | 服务器发送事件 | 第24章 |
| TLS | Transport Layer Security | 传输层安全协议 | 第30章 |
| TTL | Time to Live | 存活时间/有效期 | 第15、22章 |
| TTS | Text to Speech | 语音合成 | 第25章 |
| URL | Uniform Resource Locator | 统一资源定位符 | 第11章 |
| VAD | Voice Activity Detection | 语音活动检测 | 第25章 |
| WAL | Write-Ahead Log | 预写日志 | 第23章 |
| WebRTC | Web Real-Time Communication | Web实时通信技术 | 第25章 |
| YAML | YAML Ain't Markup Language | 结构化配置表示语言 | 第36章 |

## 主要数学符号

符号采用局部作用域。第16章的文档集合规模与第27章的任务数即使都用 $N$，也不具有相同统计含义；同样，角色预算、调用预算和货币费用不能直接相加。这里集中列出全书主线中反复使用的对象，具体公式中的新增下标和参数由所在章节定义。

| 符号 | 含义 | 单位或范围 | 适用入口 |
| --- | --- | --- | --- |
| $t,T$ | 当前步骤与终止步骤 | 离散步骤；具体时间模型另行说明 | 第1章 |
| $x_t,o_t,s_t$ | 环境状态、可见观测、内部任务状态 | 相应状态或观测空间 | 第1章 |
| $a_t,\pi$ | 行动与行动选择策略 | 行动空间及其映射 | 第1章 |
| $\tau_{0:T}$ | 从起点到终止的任务轨迹 | 事件/状态/行动序列 | 第1章 |
| $G,I$ | 目标谓词与过程约束谓词 | 布尔值 | 第1章 |
| $q,d,w$ | 查询、文档或片段、词项 | 固定分词与切分规则下的对象 | 第16章 |
| $N,\operatorname{df}(w)$ | 统计集合文档数、含词项的文档数 | 非负计数 | 第16章 |
| $f(w,d)$ | 词项在文档中的频次 | 非负计数 | 第16章 |
| $k_1,b$ | BM25词频饱和与长度归一化参数 | 采用值在实验配置中说明 | 第16章 |
| $k,R_k(q)$ | 截断深度与前 $k$ 个检索结果 | 正整数与片段集合 | 第16章 |
| $\mathcal Q_+,G_q$ | 有答案问题集合与标注相关片段集合 | 集合；集合大小是指标分母的一部分 | 第16章 |
| $\mathcal Q_A,H_q$ | 实际作答问题集合与通过证据核验的条件 | 集合与布尔条件 | 第16章 |
| $c$ | RRF平滑常数 | 无量纲；不是并发数 | 第16章 |
| $\lambda_{\mathrm{task}}$ | 任务到达率 | 任务/秒 | 第22章 |
| $M,S_j,D_{\mathrm{task}}$ | 每任务尝试数、单次占槽时间、总服务需求 | 次、秒、槽位秒/任务 | 第22章 |
| $C,\rho$ | 执行槽数与平均负载估计 | 个、无量纲 | 第22章 |
| $L,\lambda_{\mathrm{eff}},W$ | 边界内平均请求数、有效到达率、平均停留时间 | 个、请求/秒、秒；边界必须一致 | 第22、27章 |
| P50、P95、P99 | 样本分布的相应百分位数 | 与被测量相同；须给样本范围 | 第24、27章 |
| $t_0,\ldots,t_4$ | 打断从接收到可见停止的五个观测时间点 | 同一计时口径下的ms或s | 第24章 |
| $\mathbf1[\cdot]$ | 条件成立取1，否则取0 | 0或1 | 第16、26章 |
| $\mathbb E[\cdot]$ | 指定分布下的期望 | 与随机量相同 | 第22、27章 |

任务修订号、状态版本、租约代次和事件序号属于协议字段，不因都是整数就能互换，其语义与映射见[附录C](appendix_c_schemas.md)。
