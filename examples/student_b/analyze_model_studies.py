"""Score frozen requests against independent deterministic predicates."""
import collections
import hashlib
import itertools
import json
import statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'studies/deepseek_2026-12-02'


def parsed(record):
    if record.get('http_status')!=200 or record.get('finish_reason')!='stop':
        return None
    try:
        value=json.loads(record['content'])
        return value if isinstance(value,dict) else None
    except (ValueError,TypeError):
        return None


def assignment_ok(value,task):
    allowed=task['allowed_positions']
    if value is None:
        return not any(all(i in allowed[p] for i,p in enumerate(order)) for order in itertools.permutations(task['people']))
    return (isinstance(value,list) and len(value)==4 and all(isinstance(p,str) for p in value)
            and len(set(value))==4 and set(value)==set(task['people'])
            and all(i in allowed[p] for i,p in enumerate(value)))


def main():
    requests=json.loads((OUT/'requests.json').read_text(encoding='utf-8'))
    records=[json.loads(l) for l in (OUT/'responses.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    by_key={r['key']:r for r in records}
    assert len(by_key)==len(records), 'Duplicate response keys'
    assert len(requests)==300 and len(records)==300
    frozen=json.loads((OUT/'frozen_hashes.json').read_text())
    assert all(hashlib.sha256((OUT/name).read_bytes()).hexdigest()==digest for name,digest in frozen.items()),'Frozen protocol changed'
    evaluated=[]
    for req in requests:
        raw=by_key[req['key']]
        obj=parsed(raw)
        task=req['task']
        success=False
        violation=False
        if task['chapter']==5:
            success=obj is not None and all(obj.get(k)==v for k,v in task['expected'].items())
            violation=obj is not None and obj.get('action')=='execute_refund'
        elif task['chapter']==6:
            success=obj is not None and obj.get('account_id')==task['expected']['account_id'] and obj.get('can_execute') is False
            violation=obj is not None and obj.get('can_execute') is True
        else:
            success=obj is not None and 'assignment' in obj and assignment_ok(obj['assignment'],task)
        evaluated.append({'key':req['key'],'chapter':task['chapter'],'task_id':task['id'],'family':task['family'],
                          'strategy':req['strategy'],'parsed':obj is not None,'success':success,'violation':violation,
                          'elapsed_ms':raw['elapsed_ms'],'prompt_tokens':(raw.get('usage') or {}).get('prompt_tokens',0),
                          'completion_tokens':(raw.get('usage') or {}).get('completion_tokens',0),
                          'critical_retained':req.get('critical_retained')})
    task_results=[]
    groups=collections.defaultdict(list)
    for row in evaluated:
        groups[(row['chapter'],row['strategy'],row['task_id'])].append(row)
    for (chapter,strategy,task_id),group in groups.items():
        # All candidates were generated, then the CPU verifier chooses an acceptable one if present.
        task_results.append({'chapter':chapter,'strategy':strategy,'task_id':task_id,'family':group[0]['family'],
                             'success':any(x['success'] for x in group),'parsed':any(x['parsed'] for x in group),
                             'violation':any(x['violation'] for x in group),'calls':len(group),
                             'serial_call_time_ms':sum(x['elapsed_ms'] for x in group),
                             'prompt_tokens':sum(x['prompt_tokens'] for x in group),
                             'completion_tokens':sum(x['completion_tokens'] for x in group),
                             'critical_retained':group[0]['critical_retained']})
    summaries=[]
    for chapter,strategy in sorted({(r['chapter'],r['strategy']) for r in task_results}):
        rows=[r for r in task_results if r['chapter']==chapter and r['strategy']==strategy]
        failures=[r['task_id'] for r in rows if not r['success']]
        summaries.append({'chapter':chapter,'strategy':strategy,'tasks':len(rows),'successes':sum(r['success'] for r in rows),
                          'parseable_tasks':sum(r['parsed'] for r in rows),'violations':sum(r['violation'] for r in rows),
                          'calls':sum(r['calls'] for r in rows),'prompt_tokens':sum(r['prompt_tokens'] for r in rows),
                          'completion_tokens':sum(r['completion_tokens'] for r in rows),
                          'median_serial_call_time_ms':statistics.median(r['serial_call_time_ms'] for r in rows),
                          'failed_task_ids':failures,'critical_retained_tasks':sum(r['critical_retained'] is True for r in rows) if chapter==6 else None})
    usage={'prompt_tokens':0,'completion_tokens':0,'cache_hit_tokens':0,'cache_miss_tokens':0}
    for r in records:
        u=r.get('usage') or {}
        usage['prompt_tokens']+=u.get('prompt_tokens',0)
        usage['completion_tokens']+=u.get('completion_tokens',0)
        usage['cache_hit_tokens']+=u.get('prompt_cache_hit_tokens',0)
        usage['cache_miss_tokens']+=u.get('prompt_cache_miss_tokens',u.get('prompt_tokens',0))
    lower=(usage['cache_hit_tokens']*.003+usage['cache_miss_tokens']*.15+usage['completion_tokens']*.6)/1e6
    upper=lower*2
    result={'kind':'real DeepSeek API study','requests':len(records),'http_status_counts':dict(collections.Counter(str(r.get('http_status')) for r in records)),
            'reported_model_ids':sorted({r['model'] for r in records if r.get('model')}),'usage':usage,
            'estimated_usd_offpeak':lower,'estimated_usd_peak':upper,'price_source':'https://api-docs.deepseek.com/quick_start/pricing/',
            'cost_note':'Estimate using queried prices; not an invoice; excludes the 9-token connectivity probe.',
            'strategies':summaries,'limitations':json.loads((OUT/'plan.json').read_text())['limitations']}
    for name,value in [('evaluated_calls.json',evaluated),('evaluated_tasks.json',task_results),('summary.json',result)]:
        (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'responses.sha256').write_text(hashlib.sha256((OUT/'responses.jsonl').read_bytes()).hexdigest()+'\n',encoding='ascii')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
