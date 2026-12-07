# Student B executed studies

Execution date: 2026-12-02. All data is synthetic. No GPU was used locally.

## Real model study

`deepseek_2026-12-02/` contains the frozen plan, 90 tasks, 300 requests, SHA-256 hashes, 300 raw API responses, per-call and per-task scoring, and summary. The endpoint is the official `https://api.deepseek.com/chat/completions`; response model identifier is `deepseek-flash`. Thinking is disabled, temperature is 0.7, concurrency is 3, and requests are not retried automatically. The service exposes an alias, so the exact serving build is not independently confirmed by the response.

Ch05 has 30 synthetic refund-review tasks and two prompt layouts. Ch06 has 30 synthetic account contexts and three deterministic assembly strategies; the input cap is 1600 Unicode characters, not equal token counts. Summary means structured current state plus a fixed extractive summary, not a model-generated abstractive summary. Ch08 has 30 four-person assignment problems, including five deliberately constructed conflicts plus any further infeasibility found by exhaustive enumeration; three strategies consume 30, 30 and 90 calls. Per-task output caps sum to 384 tokens, but repeated candidate inputs increase total input usage. The exact CPU verifier enumerates only 24 permutations and can itself solve this small problem class; its benefit must not be generalized to arbitrary reasoning.

The study ran once. It does not establish population-level significance, universal prompt robustness, or model rankings. HTTP 200, JSON parsing, task correctness, and policy violation are scored separately. Raw responses retain public content and usage only, without hidden reasoning or credentials.

To score existing results: `python examples/student_b/analyze_model_studies.py`.

To resume missing requests, set `DEEPSEEK_API_KEY` outside the repository, then run `node examples/student_b/run_deepseek.mjs`. Existing response keys are skipped. No key is embedded in the runner. Do not rerun the preparation step into an existing study directory after editing its protocol; use a new versioned directory for a new study.

## CPU simulations

`cpu_2026-12-02/` contains 368 raw run records and source/output hashes. Run `python examples/student_b/run_cpu_studies.py` to reproduce the deterministic routing, fault, policy and deployment-state simulations. Wall-clock duration measures local script execution only. All simulated latency values and prices are explicitly virtual. Simulated model quality is defined by the stub, not measured from DeepSeek.

Ch07: 60 tasks × 3 policies; 30 admissible tasks and 30 tasks expected to stop for capability, region or deadline constraints. Report business success among admissible tasks separately from correct stop outcomes.

Ch28: 8 injected fault types × 3 protection settings. Retry loops, JSON failures, conditional writes, durable-state flags and semaphore admission are executed locally. There is no live dependency service, physical network partition or production recovery-time claim.

Ch29: 40 tasks × 4 policy combinations. Adversarial actions are fixed proposals, not model-generated attacks. The receiver, memory and privileged-action list are in-memory state. There is no network exfiltration, real secret, or measured prompt-injection attack success rate.

Ch30: 4 rollback/monitoring configurations × a 60-query synthetic corpus, plus an in-flight task. State and cache updates execute in memory. This is not a deployed Kubernetes cluster or a benchmark of a real knowledge service.

## 正文实验对应的运行配置

运行日期：2026-12-02。模型实验使用DeepSeek官方接口，响应模型别名为`deepseek-flash`，temperature=0.7，thinking关闭，并发上限3，不自动重试。第5章60次调用，单次输出上限160 token；第6章90次调用，上限128 token；第8章直接与公开约束摘要各30次、上限384 token，三候选90次、每次上限128 token。响应、任务、判分与用量保存在`deepseek_2026-12-02/`。CPU实验源代码、事件与环境信息保存在`cpu_2026-12-02/`。
