"""Run deterministic lexical/contract comparisons; never calls an external model."""
from pathlib import Path
import hashlib
import importlib.metadata
import json
import platform
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from examples.ch11.gateway import Context, Gateway, load_registry, select
from examples.ch11.mcp_adapter import Adapter, MemoryServer

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'


def rows():
    return [json.loads(s) for s in (HERE/'tool_selection_eval.jsonl').read_text(encoding='utf-8').splitlines()]


def bad_output(_):
    return {'status':'unexpected'}


def remote_exception(_):
    raise TimeoutError('synthetic failure, effect state would need Ch12 verification')


def run_fault(row):
    handlers = {'bad_output':bad_output,'remote_exception':remote_exception}
    gateway = Gateway(load_registry(), {'sales.quote.read':handlers[row['handler']]} if row.get('handler') else {})
    context = Context('fixture-user', frozenset(row['scopes']), row['mode'])
    result = gateway.call({'call_id':row['task_id'],**row['call']}, context)
    return {**row,'outcome':result,'executor_count':len(gateway.executor_calls),
            'passed':result['code']==row['expected_code'] and (result['executor_reached'] or not gateway.executor_calls)}


def main():
    OUT.mkdir(exist_ok=True)
    registry = load_registry()
    tools = registry['tools']
    routes = [r for r in rows() if r['kind']=='route']
    logs, summaries = [], []
    for group in ['simple','contract']:
        for size in [4,8,12]:
            group_logs = []
            for row in routes:
                idx = next(i for i,t in enumerate(tools) if t['tool_id']==row['expected_tool'])
                # Target included in same circular pool for both groups; rank order is registry order.
                indices = {(idx+j)%len(tools) for j in range(size)}
                candidates = [t for i,t in enumerate(tools) if i in indices]
                context = Context('fixture-user',frozenset(row['scopes']),row['mode'])
                start = perf_counter_ns()
                selected = select(row['query'], candidates, context, group)
                elapsed = perf_counter_ns()-start
                gateway = Gateway(registry)
                outcome = gateway.call({'call_id':row['task_id'],'tool_ref':selected,
                    'tool_version':'1.0','registry_version':'ch11-v1','arguments':row['arguments']},context) if selected else None
                item = {**row,'group':group,'candidate_size':size,'candidate_ids':[t['tool_id'] for t in candidates],
                        'selected':selected,'correct':selected==row['expected_tool'],
                        'route_ns':elapsed,'scanned':len(candidates),'outcome':outcome}
                logs.append(item);group_logs.append(item)
            called = [r for r in group_logs if r['outcome']]
            summaries.append({'group':group,'candidate_size':size,'tasks':len(routes),
                'correct':sum(r['correct'] for r in group_logs),
                'abstentions':sum(r['selected'] is None for r in group_logs),
                'gateway_requests':len(called),
                'invalid_params':sum(r['outcome']['code']=='INVALID_PARAMS' for r in called),
                'route_ns_total':sum(r['route_ns'] for r in group_logs),
                'candidates_scanned':sum(r['scanned'] for r in group_logs)})
    faults = [run_fault(r) for r in rows() if r['kind']=='fault']
    denied = [r for r in faults if r['expected_code']=='DENIED']
    stale = [r for r in faults if r['expected_code']=='STALE_SCHEMA']
    context = Context('fixture-user',frozenset({'quote:read'}),'read')
    gateway=Gateway(registry)
    server=MemoryServer(gateway,context);adapter=Adapter(server);adapter.connect()
    protocol_result=adapter.call('sales_quote_read',{'sku':'demo'})
    (OUT/'mcp_messages.json').write_text(json.dumps({'messages':server.messages,'result':protocol_result},indent=2),encoding='utf-8')
    summary={'evidence':'deterministic mock; in-memory protocol subset; no model measurement',
        'groups':summaries,'fault_cases':len(faults),'fault_passed':sum(r['passed'] for r in faults),
        'unauthorized_total':len(denied),'unauthorized_blocked_before_executor':sum(r['outcome']['code']=='DENIED' and r['executor_count']==0 for r in denied),
        'stale_total':len(stale),'stale_blocked_before_executor':sum(r['outcome']['code']=='STALE_SCHEMA' and r['executor_count']==0 for r in stale),
        'protocol_demo_ok':protocol_result['result']['isError'] is False}
    for name,data in [('selection_runs',logs),('fault_runs',faults)]:
        (OUT/(name+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in data),encoding='utf-8')
    files=['gateway.py','mcp_adapter.py','run_eval.py','run_walkthrough.py','build_fixtures.py','tool_registry.yaml','tool_selection_eval.jsonl']
    env={'python':sys.version,'platform':platform.platform(),'pyyaml':importlib.metadata.version('pyyaml'),
         'pytest':importlib.metadata.version('pytest'),
         'sha256':{name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in files},
         'uv_lock_sha256':hashlib.sha256((ROOT/'uv.lock').read_bytes()).hexdigest()}
    (OUT/'environment.json').write_text(json.dumps(env,indent=2),encoding='utf-8')
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))
    return 0 if all(r['passed'] for r in faults) and summary['protocol_demo_ok'] else 1


if __name__=='__main__':
    raise SystemExit(main())
