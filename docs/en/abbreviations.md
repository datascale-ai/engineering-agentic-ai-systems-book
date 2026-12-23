# Abbreviations and Symbols

[Appendix A](appendix_a_terms.md) defines the terms in context. [Appendix B](appendix_b_metrics.md) gives measurement conventions. The locations below point to representative discussions.

## Abbreviations

| Abbreviation | Expansion | Chapter or appendix |
| --- | --- | --- |
| ACL | Access Control List | 29 |
| AI | Artificial Intelligence | 1 |
| API | Application Programming Interface | 11–12 |
| ASR | Automatic Speech Recognition | 25 |
| BM25 | Best Matching 25 | 16 |
| CD | Continuous Delivery | 39 |
| CI | Continuous Integration | 37 |
| CoT | Chain of Thought | 8 |
| CPU | Central Processing Unit | 27 |
| DAG | Directed Acyclic Graph | 9 |
| DLQ | Dead-Letter Queue | 19, 28 |
| DOI | Digital Object Identifier | Appendix H |
| DPR | Dense Passage Retrieval | 16 |
| E2E | End to End | 37 |
| EWC | Elastic Weight Consolidation | 17 |
| FSM | Finite-State Machine | 23 |
| GPU | Graphics Processing Unit | 27 |
| HTTP | Hypertext Transfer Protocol | 12 |
| IAM | Identity and Access Management | 29–30 |
| ID | Identifier | 3 |
| IDF | Inverse Document Frequency | 16 |
| I/O | Input/Output | 22 |
| JSON | JavaScript Object Notation | 6 |
| LLM | Large Language Model | 2 |
| MCP | Model Context Protocol | 11 |
| MRR | Mean Reciprocal Rank | Appendix B |
| NDCG | Normalized Discounted Cumulative Gain | Appendix B |
| NIST | National Institute of Standards and Technology | 29 |
| OAuth | OAuth Authorization Framework | 33 |
| OTel | OpenTelemetry | 38 |
| OWASP | Open Worldwide Application Security Project | 29 |
| PII | Personally Identifiable Information | 29 |
| PRJ | Project | 34, 36 |
| RACI | Responsible, Accountable, Consulted, Informed | 33 |
| RAG | Retrieval-Augmented Generation | 16 |
| ReAct | Reasoning and Acting | 2, 8 |
| RPC | Remote Procedure Call | 12 |
| RRF | Reciprocal Rank Fusion | 16 |
| RTP | Real-time Transport Protocol | 25 |
| SHA-256 | Secure Hash Algorithm 256-bit | 36, 39 |
| SLI | Service Level Indicator | 30 |
| SLO | Service Level Objective | 30 |
| SLSA | Supply-chain Levels for Software Artifacts | 39 |
| SQL | Structured Query Language | 12 |
| SRE | Site Reliability Engineering | 28, 30 |
| SSE | Server-Sent Events | 24 |
| TLS | Transport Layer Security | 30 |
| TTL | Time to Live | 15, 22 |
| TTS | Text to Speech | 25 |
| URL | Uniform Resource Locator | 11 |
| VAD | Voice Activity Detection | 25 |
| WAL | Write-Ahead Log | 23 |
| WebRTC | Web Real-Time Communication | 25 |
| YAML | YAML Ain't Markup Language | 36 |

## Symbols

Notation is local to each chapter. A document count and a task count may both be denoted by $N$. Their populations and units differ.

| Symbol | Meaning | Chapter |
| --- | --- | --- |
| $t,T$ | Current step and terminal step, in discrete steps | 1 |
| $x_t,o_t,s_t$ | Environment state, observation and internal task state | 1 |
| $a_t,\pi$ | Action and action selection policy | 1 |
| $\tau_{0:T}$ | Sequence of events, states and actions through termination | 1 |
| $G,I$ | Goal predicate and process constraint predicate, both Boolean | 1 |
| $q,d,w$ | Query, document or passage, and term under fixed segmentation rules | 16 |
| $N,\operatorname{df}(w)$ | Corpus size and document frequency, in documents | 16 |
| $f(w,d)$ | Number of occurrences of the term in the document | 16 |
| $k_1,b$ | BM25 term frequency saturation and length normalization parameters | 16 |
| $k,R_k(q)$ | Retrieval depth and the set of top-ranked items at that depth | 16 |
| $\mathcal Q_+,G_q$ | Answerable queries and the relevant passages for a query | 16 |
| $\mathcal Q_A,H_q$ | Answered queries and the condition for verified evidence | 16 |
| $c$ | Reciprocal rank fusion smoothing constant | 16 |
| $\lambda_{\mathrm{task}}$ | Task arrival rate in tasks per second | 22 |
| $M,S_j,D_{\mathrm{task}}$ | Attempts per task, slot holding time per attempt in seconds and total slot-seconds per task | 22 |
| $C,\rho$ | Number of execution slots and estimated mean utilization | 22 |
| $L,\lambda_{\mathrm{eff}},W$ | Mean number in the system, effective arrivals per second and mean time in seconds within the same boundary | 22, 27 |
| P50, P95, P99 | Sample percentiles in the units of the measured quantity | 24, 27 |
| $t_0,\ldots,t_4$ | Five timestamps from interruption to visible cessation, measured on a consistent time base | 24 |
| $\mathbf1[\cdot]$ | Indicator function with value one when the condition holds and zero otherwise | 16, 26 |
| $\mathbb E[\cdot]$ | Expectation under the specified distribution, in the units of the random variable | 22, 27 |

Task revisions, state versions, lease generations and event sequence numbers have distinct meanings even when all four are integers. See [Appendix C](appendix_c_schemas.md) for example mappings.
