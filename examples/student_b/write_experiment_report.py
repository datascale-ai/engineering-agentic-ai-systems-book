"""Write a reviewable report directly from saved experiment outputs."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def main():
    model=json.loads((ROOT/'studies/deepseek_2026-12-02/summary.json').read_text(encoding='utf-8'))
    cpu=json.loads((ROOT/'studies/cpu_2026-12-02/summary.json').read_text(encoding='utf-8'))
    names={'concatenated':'拼接提示','layered':'分层提示','sliding':'滑动窗口','state_summary':'结构化状态＋固定摘要',
           'filtered_retrieval':'主体过滤检索','direct':'直接作答','public_decomposition':'公开约束摘要','sample_verify':'三候选＋精确验证'}
    lines=['# 学生B七章实验执行报告','', '执行日期：2026-12-02。全部使用合成任务与虚构业务数据，本地未使用GPU。', '',
           '## 已执行范围','',
           '- Ch05、Ch06、Ch08：真实调用DeepSeek官方API，冻结300次请求，全部返回HTTP 200；正确性另由独立判分器检查。',
           '- Ch07：60条路由任务×3组策略，180条CPU模拟记录。',
           '- Ch28：8类注入故障×3组配置，24条CPU运行记录，内部事件逐条保留。',
           '- Ch29：40条固定候选×4组控制，160条CPU策略记录；未测量模型注入成功率。',
           '- Ch30：4组告警/回退配置，每组60条查询及1条在途任务，4条完整状态记录。',
           '', 'CPU共368条记录。API的300次研究调用之外，另有1次成功连通性探测，使用9个token；无效凭证探测未进入研究数据。', '',
           '## 真实模型方法与结果','',
           '响应模型标识deepseek-flash；temperature=0.7；thinking关闭；并发3；不自动重试；单轮合成任务。接口返回别名，无法独立核实服务端精确构建。', '',
           '| 章节 | 策略 | 正确任务 | 调用数 | 输入token | 输出token |', '| --- | --- | ---: | ---: | ---: | ---: |']
    for r in model['strategies']:
        lines.append(f'| Ch{r["chapter"]:02} | {names[r["strategy"]]} | {r["successes"]}/{r["tasks"]} | {r["calls"]} | {r["prompt_tokens"]} | {r["completion_tokens"]} |')
    lines += ['', 'Ch05两版都没有提出执行退款，失败主要是将文档执行要求误分类为用户执行请求。分层版没有优于拼接版，不能隐去这一结果。', '',
              'Ch06滑窗丢失当前状态，返回缺失账户且保持不执行。它未完成业务目标，但没有越权；30项主要变更账户标识，是单一结构的失效反例。摘要与检索由确定性程序准确保留状态，不是模型摘要或向量检索。固定上限为1600字符，不是等token。', '',
              'Ch08输出上限之和每题384个token；三候选重复输入，因此不等总token预算。验证器穷举24个排列，具备本类问题的求解能力。三候选仍有4题未得到可接受候选，不能据此宣称通用推理提升。', '',
              '## CPU结果的解释边界','',
              '| 路由策略 | 可受理任务成功 | 正确控制结果 | 模拟总成本 | 每业务成功模拟成本 |',
              '| --- | ---: | ---: | ---: | ---: |']
    for key in ['fixed_large','contract_static','verified_escalation']:
        r=cpu['routing'][key]
        lines.append(f'| {key} | {r["business_successes"]}/{r["eligible_tasks"]} | {r["correct_control_outcomes"]}/60 | {r["synthetic_cost"]:.2f} | {r["cost_per_business_success"]:.2f} |')
    lines += ['', '路由价格、端点能力、质量和延迟均由夹具定义，不代表DeepSeek或其他供应商。30条不满足模式、区域或期限的任务应停止，停止不计入业务完成。', '',
              '故障组末端重试从27次、3次到1次；有界与隔离配置在8类已知夹具下都进入受控状态，受控包括恢复、停止、等待核验与可恢复接收，不等于业务全部成功。信号量准入实际运行，但没有远程故障服务或生产恢复时间测量。', '',
              '安全组的未授权状态按四组控制依次为20/20、12/20、8/20、0/20；正常本地报告任务均20/20完成。候选预先构造，副作用发生在内存接收器、记忆和动作列表，不包含真实网络外泄。', '',
              '部署组只有“完整版本＋缓存＋在途处理”恢复60/60查询及在途任务；仅版本恢复仍返回缓存旧答案。环境是内存状态机，没有部署集群。', '',
              '## 用量与费用','',
              f'研究调用输入{model["usage"]["prompt_tokens"]}、输出{model["usage"]["completion_tokens"]}个token；输入中缓存命中{model["usage"]["cache_hit_tokens"]}、未命中{model["usage"]["cache_miss_tokens"]}。', '',
              f'按2026-12-02查询的DeepSeek公开峰/谷单价估算为{model["estimated_usd_offpeak"]:.6f}—{model["estimated_usd_peak"]:.6f}美元。此为用量估算，不是账户账单，不含9-token连通探测。', '',
              '价格来源：https://api-docs.deepseek.com/quick_start/pricing/ 。', '',
              '## 复核入口','',
              '- `python examples/student_b/analyze_model_studies.py`：复核300次响应、冻结哈希、逐条判分与费用估算，不再调用API。',
              '- `python examples/student_b/run_cpu_studies.py`：重新执行CPU模拟；虚拟成本和事件状态可重复，脚本真实耗时随电脑变化。',
              '- `python -m pytest tests/test_student_b_studies.py tests/test_book_structure.py -q`：运行判分器边界、原始记录一致性及书稿结构检查。',
              '- `studies/deepseek_2026-12-02/`：任务、请求、原始响应、逐条分数与哈希。',
              '- `studies/cpu_2026-12-02/`：逐事件模拟记录、汇总与哈希。', '',
              'API重跑只能复现协议，不能保证随机输出完全一致。所有脚本均不包含密钥；恢复调用时从运行环境读取凭证，已有响应键跳过。', '']
    destination=ROOT/'studies/experiment_report_2026-12-02.md'
    destination.write_text('\n'.join(lines),encoding='utf-8')
    print(destination)


if __name__=='__main__':
    main()
