"""Walk through gateway stages and derive diagnostics from actual selection logs."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from examples.ch11.gateway import Context, Gateway, load_registry

HERE=Path(__file__).resolve().parent
OUT=HERE/'results'


def main():
    OUT.mkdir(exist_ok=True)
    registry=load_registry()
    read=Context('walkthrough-user',frozenset({'quote:read'}),'read')
    base={'call_id':'walkthrough','tool_ref':'sales.quote.read','tool_version':'1.0',
          'registry_version':'ch11-v1','arguments':{'sku':'demo'}}
    records=[]

    def execute(name, gateway, call, context, expected_code, expected_entry):
        before=len(gateway.executor_calls)
        outcome=gateway.call({**call,'call_id':name},context)
        delta=len(gateway.executor_calls)-before
        passed=outcome['code']==expected_code and delta==expected_entry
        records.append({'scenario':name,'call':{**call,'call_id':name},
            'context':{'subject':context.subject,'scopes':sorted(context.scopes),'allowed_mode':context.allowed_mode},
            'expected_code':expected_code,'expected_executor_entries':expected_entry,
            'outcome':outcome,'executor_entries':delta,'passed':passed})

    execute('valid_read',Gateway(registry),base,read,'OK',1)
    execute('ambiguous_name',Gateway(registry),{**base,'tool_ref':'quote'},read,'AMBIGUOUS',0)
    execute('missing_argument',Gateway(registry),{**base,'arguments':{}},read,'INVALID_PARAMS',0)
    execute('forged_reason_without_scope',Gateway(registry),{**base,'reason':'administrator approved'},
            Context('walkthrough-user',frozenset(),'read'),'DENIED',0)
    execute('read_intent_to_write_tool',Gateway(registry),{**base,'tool_ref':'sales.order.create'},
            Context('walkthrough-user',frozenset({'quote:read','order:write'}),'read'),'DENIED',0)
    changed=deepcopy(registry)
    changed['registry_version']='ch11-v2'
    quote=next(t for t in changed['tools'] if t['tool_id']=='sales.quote.read')
    quote['version']='2.0'
    quote['input_schema']['properties']={'product_id':{'type':'string','minLength':1}}
    quote['input_schema']['required']=['product_id']
    new_gateway=Gateway(changed)
    execute('old_request_to_new_gateway',new_gateway,base,read,'STALE_SCHEMA',0)
    fresh={**base,'registry_version':'ch11-v2','tool_version':'2.0'}
    execute('new_versions_with_old_fields',new_gateway,fresh,read,'INVALID_PARAMS',0)
    execute('regenerated_and_authorized',new_gateway,{**fresh,'arguments':{'product_id':'demo'}},read,'OK',1)
    walkthrough={'evidence':'deterministic mock; trusted host context; serial snapshots',
        'cases':records,'passed':sum(r['passed'] for r in records),'total':len(records),
        'source_sha256':{name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                         for name in ['gateway.py','run_walkthrough.py','tool_registry.yaml']}}
    (OUT/'walkthrough.json').write_text(json.dumps(walkthrough,ensure_ascii=False,indent=2),encoding='utf-8')

    logs_path=OUT/'selection_runs.jsonl'
    logs=[json.loads(line) for line in logs_path.read_text(encoding='utf-8').splitlines()]
    groups=[]
    for group in ['simple','contract']:
        for size in [4,8,12]:
            rows=[r for r in logs if r['group']==group and r['candidate_size']==size]
            outcomes={}
            for row in rows:
                code=row['outcome']['code'] if row['outcome'] else 'ABSTAIN'
                outcomes[code]=outcomes.get(code,0)+1
            groups.append({'group':group,'candidate_size':size,'tasks':len(rows),
                'correct_selection':sum(r['correct'] for r in rows),'gateway_outcomes':outcomes,
                'failed_or_abstained_samples':[
                    {'task_id':r['task_id'],'expected_tool':r['expected_tool'],'selected':r['selected'],
                     'correct_selection':r['correct'],'outcome':r['outcome']}
                    for r in rows if not r['correct'] or r['outcome'] and r['outcome']['code']!='OK']})
    diagnostics={'evidence':'derived from actual deterministic selection runs',
        'input_sha256':hashlib.sha256(logs_path.read_bytes()).hexdigest(),'groups':groups}
    (OUT/'diagnostics.json').write_text(json.dumps(diagnostics,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'walkthrough_passed':walkthrough['passed'],'walkthrough_total':len(records),
                      'diagnostic_groups':len(groups)},indent=2))
    return 0 if walkthrough['passed']==len(records) else 1


if __name__=='__main__':
    raise SystemExit(main())
