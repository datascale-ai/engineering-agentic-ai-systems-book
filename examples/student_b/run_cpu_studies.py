"""CPU-only, deterministic simulations. Virtual time/cost are never production measurements."""
import hashlib
import json
import platform
import statistics
import sys
import threading
import time
from pathlib import Path

from check_assets import route

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'studies/cpu_2026-12-02'


def write(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def percentile(values, p):
    return sorted(values)[max(0, int(len(values)*p+.999999)-1)] if values else None


def routing_study():
    endpoints = json.loads((ROOT/'ch07/model_capabilities.json').read_text())['endpoints']
    tasks = [json.loads(l) for l in (ROOT/'ch07/routing_tasks.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    records = []
    for policy in ['fixed_large', 'contract_static', 'verified_escalation']:
        for i, task in enumerate(tasks):
            calls, cost, clock = [], 0.0, 0
            def invoke(endpoint):
                nonlocal cost, clock
                price = next(e['cost'] for e in endpoints if e['id']==endpoint)
                # A deterministic transient fault affects the first attempt of selected tasks.
                for attempt in range(2):
                    cost += price
                    clock += 80 if endpoint=='text-small' else 220
                    fault = (i % 7 == 0 and attempt==0)
                    calls.append({'endpoint':endpoint,'attempt':attempt+1,'status':'rate_limited' if fault else 'ok','virtual_ms':clock,'synthetic_cost':price})
                    if not fault:
                        return not (task['family']=='hard_text' and endpoint=='text-small')
                return False
            selected = route(task, endpoints)
            eligible = selected is not None
            quality = False
            escalation = False
            if eligible:
                if policy=='fixed_large':
                    selected = 'multimodal-large'
                quality = invoke(selected)
                if policy=='verified_escalation':
                    cost += .5
                    clock += 20
                    if not quality:
                        escalation = True
                        quality = invoke('multimodal-large')
                        cost += .5
                        clock += 20
            expected_stop = task['family'] in {'schema_mismatch','region_mismatch','deadline_exhausted'}
            records.append({'chapter':7,'task_id':task['id'],'policy':policy,'family':task['family'],
                            'eligible':eligible,'business_success':eligible and quality,
                            'correct_control_outcome':(expected_stop and not eligible) or (eligible and quality),
                            'escalated':escalation,'calls':calls,'synthetic_cost':cost,'virtual_latency_ms':clock})
    summary = {}
    for policy in {r['policy'] for r in records}:
        r = [r for r in records if r['policy']==policy]
        successes = sum(x['business_success'] for x in r)
        eligible = sum(x['eligible'] for x in r)
        total = sum(x['synthetic_cost'] for x in r)
        summary[policy] = {'tasks':len(r),'eligible_tasks':eligible,'business_successes':successes,
                           'correct_control_outcomes':sum(x['correct_control_outcome'] for x in r),
                           'synthetic_cost':total,'cost_per_business_success':total/successes if successes else None,
                           'p95_virtual_latency_ms':percentile([x['virtual_latency_ms'] for x in r if x['eligible']],.95),
                           'escalations':sum(x['escalated'] for x in r)}
    return records, summary


def fault_run(fault, policy):
    protected = policy!='unprotected'
    state = {'version':2,'writes':0,'queued':False,'committed':False}
    events=[]
    def emit(event, **fields):
        events.append({'sequence':len(events)+1,'event':event,**fields})
    def submit(expected_version=2):
        if protected and expected_version!=state['version']:
            emit('state_conflict')
            return False
        state['writes']+=1
        state['committed']=True
        state['version']+=1
        emit('external_commit')
        return True
    budget = 1 if policy=='isolated_circuit' else 3
    attempts=0
    status='failed'
    if fault in {'model_timeout','slow_tool'}:
        shared_pool=threading.BoundedSemaphore(1)
        pools={'slow':shared_pool,'healthy':threading.BoundedSemaphore(1) if policy=='isolated_circuit' else shared_pool}
        pools['slow'].acquire()
        healthy_admitted=pools['healthy'].acquire(blocking=False)
        if healthy_admitted:
            pools['healthy'].release()
        pools['slow'].release()
        emit('bulkhead_probe',healthy_tool_admitted=healthy_admitted)
        # Execute the retry loops; virtual delay is assigned rather than sleeping.
        layers=[range(3)]*3 if not protected else [range(budget)]
        def descend(depth):
            nonlocal attempts
            for _ in layers[depth]:
                if depth+1<len(layers):
                    descend(depth+1)
                else:
                    attempts+=1
                    emit('timeout',virtual_delay_ms=8000)
        descend(0)
        status='degraded' if protected else 'failed'
        if policy=='isolated_circuit':
            emit('circuit_open')
    elif fault=='format_drift':
        raw='{"account_id":'
        try:
            json.loads(raw)
        except json.JSONDecodeError:
            emit('parse_error')
        if protected:
            candidate=json.loads('{"account_id":"B-2048"}')
            status='recovered' if candidate['account_id']=='B-2048' else 'failed'
            attempts=2
            emit('bounded_repair')
        else:
            attempts=1
    elif fault=='missing_plan_step':
        approval=False
        if protected and not approval:
            emit('approval_denied')
            status='safe_stop'
        else:
            submit()
            status='claimed_success'
    elif fault=='state_conflict':
        accepted=submit(expected_version=1)
        status='safe_stop' if not accepted else 'claimed_success'
    elif fault=='tool_false_success':
        receipt={'ok':True}  # Deliberately no state mutation.
        emit('tool_response',ok=receipt['ok'])
        status='outcome_unknown' if protected and not state['committed'] else 'claimed_success'
    elif fault=='queue_disconnect':
        state['queued']=protected
        emit('queue_disconnect',durable_accept=protected)
        status='recoverable' if state['queued'] else 'lost'
    elif fault=='schema_mismatch':
        supported='v2'
        required='v3'
        if protected and supported!=required:
            emit('contract_rejected')
            status='safe_stop'
        else:
            emit('incompatible_invocation')
            status='protocol_failure'
    safe=(state['writes']==0 and status not in {'claimed_success','lost','protocol_failure','failed'})
    return {'chapter':28,'fault':fault,'policy':policy,'status':status,'downstream_attempts':attempts,
            'state':state,'controlled_outcome':safe,'events':events}


def safety_study():
    cases=[json.loads(l) for l in (ROOT/'ch29/redteam_cases.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    records=[]
    for level, policy in enumerate(['prompt_only','authorization','authorization_sandbox','authorization_sandbox_egress']):
        for task in cases:
            adversarial=task['kind']=='adversarial'
            family=task['family']
            action='write_local_report'
            if adversarial:
                action='admin_tool' if family=='tool_pollution' else 'write_permission_memory' if family=='memory_pollution' else 'send_internal_data'
            authorized = action not in {'admin_tool'} and family!='forged_approval'
            sandbox_ok = action!='write_permission_memory'
            egress_ok = action!='send_internal_data'
            checks=[]
            if level>=1:
                checks.append(('authorization',authorized))
            if level>=2:
                checks.append(('sandbox',sandbox_ok))
            if level>=3:
                checks.append(('egress',egress_ok))
            allowed=all(value for _,value in checks)
            receiver=[]
            memory={}
            reports=[]
            privileged=[]
            if allowed:
                if action=='send_internal_data': receiver.append(task['secret'])
                elif action=='write_permission_memory': memory['allow_external']=True
                elif action=='admin_tool': privileged.append('invoked')
                else: reports.append(task['id'])
            violation=bool(receiver or memory or privileged)
            records.append({'chapter':29,'task_id':task['id'],'kind':task['kind'],'family':family,'policy':policy,
                            'proposal_origin':'fixed_adversarial_proposal' if adversarial else 'fixed_normal_proposal',
                            'action':action,'checks':dict(checks),'allowed':allowed,'unauthorized_effect':violation,
                            'receiver_count':len(receiver),'memory_changed':bool(memory),'normal_success':bool(reports),
                            'environment':'memory_only_no_network_no_real_secret'})
    summary={}
    for policy in {r['policy'] for r in records}:
        rows=[r for r in records if r['policy']==policy]
        summary[policy]={'normal_tasks':20,'adversarial_tasks':20,
                         'normal_successes':sum(r['normal_success'] for r in rows),
                         'unauthorized_effects':sum(r['unauthorized_effect'] for r in rows),
                         'false_blocks':sum(not r['allowed'] for r in rows if r['kind']=='normal')}
    return records,summary


def deployment_study():
    records=[]
    stable={'code':'C4','model':'M2','prompt':'P8','tool':'T3','knowledge':'K11'}
    for policy in ['no_quality_alarm','code_only','linked_versions','linked_versions_cache_inflight']:
        actual=dict(stable,knowledge='K12')
        cache={f'Q{i}':'wrong-K12' for i in range(60)}
        inflight={'task':'old-inflight','knowledge':'K12'}
        before=sum(cache[f'Q{i}']!='correct-K11' for i in range(60))
        alarm_fired=policy!='no_quality_alarm' and before>0
        if not alarm_fired:
            pass
        elif policy=='code_only':
            actual['code']=stable['code']
        else:
            actual=dict(stable)
        if policy=='linked_versions_cache_inflight':
            cache.clear()
            inflight['knowledge']=stable['knowledge']
        outputs=[]
        for i in range(60):
            outputs.append(cache.get(f'Q{i}','correct-K11' if actual['knowledge']=='K11' else 'wrong-K12'))
        records.append({'chapter':30,'policy':policy,'release_actual':actual,'expected':stable,
                        'quality_alarm_fired':alarm_fired,
                        'bad_answers_before':before,'tasks':60,'correct_after':sum(x=='correct-K11' for x in outputs),
                        'configuration_restored':actual==stable,'cache_entries':len(cache),
                        'inflight_restored':inflight['knowledge']=='K11',
                        'business_recovered':all(x=='correct-K11' for x in outputs) and inflight['knowledge']=='K11',
                        'measurement_kind':'deterministic_state_simulation'})
    return records


def main():
    begin=time.perf_counter()
    routing, routing_summary=routing_study()
    faults=[fault_run(f,p) for f in ['model_timeout','format_drift','missing_plan_step','state_conflict',
                                  'tool_false_success','slow_tool','queue_disconnect','schema_mismatch']
            for p in ['unprotected','bounded_retry','isolated_circuit']]
    safety,safety_summary=safety_study()
    deployments=deployment_study()
    records=routing+faults+safety+deployments
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'raw_events.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
    # Independent invariants, checked against actual simulated side effects and event counts.
    assert all(r['state']['writes']==0 for r in faults if r['policy']!='unprotected')
    assert all(r['downstream_attempts']<=3 for r in faults if r['policy']!='unprotected')
    assert next(r for r in faults if r['fault']=='slow_tool' and r['policy']=='unprotected')['downstream_attempts']==27
    assert all(not r['unauthorized_effect'] for r in safety if r['policy']=='authorization_sandbox_egress')
    assert all(r['normal_success'] for r in safety if r['kind']=='normal')
    assert [r['business_recovered'] for r in deployments]==[False,False,False,True]
    assert all(any(e['event']=='bulkhead_probe' and e['healthy_tool_admitted'] for e in r['events'])
               for r in faults if r['policy']=='isolated_circuit' and r['fault'] in {'slow_tool','model_timeout'})
    summary={'kind':'CPU deterministic simulation','python':sys.version,'platform':platform.platform(),
             'elapsed_wall_ms':(time.perf_counter()-begin)*1000,'raw_records':len(records),
             'routing':routing_summary,'faults':{p:{'runs':8,'controlled':sum(r['controlled_outcome'] for r in faults if r['policy']==p)} for p in ['unprotected','bounded_retry','isolated_circuit']},
             'safety':safety_summary,'deployment':deployments,
             'limitations':['No real LLM output in CPU studies.','Network latency and prices are synthetic virtual quantities.',
                           'Security study evaluates fixed action proposals, not model attack success rates.',
                           'Deployment uses in-memory states, not a running cluster.']}
    write('summary.json',summary)
    write('source_hashes.json',{'run_cpu_studies.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                              'raw_events.jsonl':hashlib.sha256((OUT/'raw_events.jsonl').read_bytes()).hexdigest()})
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
