"""Independent read-only regression checks; no planner/executor imports.

Checks raw SQLite, report binding and same-author fixed expectations, including
cases that intentionally produce fail/unknown. It does not turn offline SQL
facts into runtime acceptance for unavailable-reader scenarios.
"""
import argparse
from copy import deepcopy
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify(bundle,work):
    bundle=Path(bundle);work=Path(work)
    errors=[];rows=[]
    expected_files=read(bundle/'manifest.json')['files']
    actual_files={p.relative_to(bundle).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in bundle.rglob('*') if p.is_file() and p.name!='manifest.json'}
    if actual_files!=expected_files:errors.append('bundle manifest mismatch')
    policies={read(p)['id']:read(p) for p in sorted((bundle/'policies').glob('*.json'))}
    cases=read(bundle/'cases.json');oracle=read(bundle/'oracle.json')
    if len(policies)!=50 or len(cases)!=60:errors.append('candidate size is not 50/60')
    if len({c['case_id'] for c in cases})!=60 or set(oracle)!={c['case_id'] for c in cases}:
        errors.append('task ID/oracle set mismatch')
    for case in cases:
        cid=case['case_id'];local=[]
        def check(condition,message):
            if not condition:local.append(message)
        try:
            target=work/cid;reports=read(target/'reports.json');expected=oracle[cid]
            host=read(target/'runtime_host.json');config=read(target/'runtime_config.json')
            check(read(target/'input.json')==case,'recorded input mismatch')
            expected_host=read(bundle/'host.json');expected_config=read(bundle/'config.json')
            scenario=case['scenario']
            if scenario=='unauthorized':expected_host['scopes'].remove('ticket:write')
            if scenario=='missing_read_scope':expected_host['scopes'].remove('budget:read')
            if scenario=='missing_approval':expected_host['approvals']={}
            if scenario in {'wrong_approval','expired_approval'}:
                for grant in expected_host['approvals'].values():
                    if scenario=='wrong_approval':grant['fingerprint']='0'*64
                    else:grant['expires_at']='2026-01-01T00:00:00+00:00'
            if scenario=='cancel_before':expected_host['cancel_requested']=True
            if scenario=='insufficient_budget':expected_config['remaining_budget']=0
            check(host==expected_host,'trusted host snapshot mismatch')
            check(config==expected_config,'trusted config snapshot mismatch')
            with closing(sqlite3.connect((target/'business.sqlite').resolve().as_uri()+'?mode=ro',uri=True)) as db:
                db.execute('PRAGMA query_only=ON')
                tickets=db.execute('SELECT id,tenant,task_id,payload,status FROM tickets ORDER BY id').fetchall()
                ops=db.execute('SELECT tenant,key,fingerprint,ticket_id FROM operations ORDER BY ticket_id').fetchall()
                tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                attempts=db.execute('SELECT tenant,key FROM prj1_attempts').fetchall() if 'prj1_attempts' in tables else []
            check(len(tickets)==expected['tickets'],'SQL ticket count mismatch')
            check(len(ops)==len(tickets),'operation/effect cardinality mismatch')
            check(len(attempts)==sum(expected['submit_attempts']),'durable attempt count mismatch')
            check([r['verdict'] for r in reports]==expected['verdicts'],'verdict mismatch')
            check(len(reports)==case['deliveries'],'delivery denominator mismatch')
            check(reports[-1]['reason']==expected['reason'],'reason mismatch')
            check([r['counts']['submit_attempts'] for r in reports]==expected['submit_attempts'],
                  'submit attempt count mismatch')
            for report in reports:
                check(report['task_id']==cid,'report task binding mismatch')
                check(report['clock']==config['logical_now'],'clock mismatch')
                check(report.get('policy_evidence',{}).get('data_version',config['data_version'])==config['data_version'],
                      'data version mismatch')
                for key,cap in config['budget'].items():
                    if key in report['counts']:check(0<=report['counts'][key]<=cap,f'budget exceeded: {key}')
                check(report['counts']['audit_queries']==1,'offline audit count mismatch')
                events=report['events']
                actions=[e for e in events if e['event']=='action_result']
                check(report['counts']['submit_attempts']==sum(e['writes'] for e in actions),
                      'submission count not supported by events')
                check(report['counts']['reconcile_queries']==sum(e['queries'] for e in actions)
                      +sum(e['event']=='preflight' for e in events),'query count not supported by events')
                check(report['counts']['tool_calls']==sum(e['event']=='gateway' for e in events),
                      'tool count not supported by events')
                check(report['counts']['acceptance_queries']==int(report['acceptance'] is not None),
                      'acceptance attempt not supported by report')
                check(report['audit_snapshot']['tenant_ticket_count']==len(tickets),'reported audit count mismatch')
                if tickets:
                    t=tickets[0];op=ops[0];request=case['request']
                    payload=json.loads(t[3]);value=json.loads(payload['title'])
                    policy_id=report['policy_evidence']['id'];doc=policies[policy_id]
                    wanted=dict(a=request['attachment'],i=request['intent_id'],n=request['amount'],
                                o=doc['owner'],p=f"{doc['id']}@{doc['version']}",v='prj1-local-registry-0.1')
                    check(value==wanted,'SQL business payload mismatch')
                    check(doc['topic']==request['topic'],'policy topic mismatch')
                    check(doc['valid_from']<=config['logical_now'][:10]<=doc['valid_until'],'inactive policy used')
                    check(request['amount']<=doc['max_amount'],'policy limit violated')
                    intent=f"intent:{request['intent_id']}"
                    key=hashlib.sha256(json.dumps([host['tenant'],'ticket.create','1.0',request['intent_id']],
                                                  separators=(',',':')).encode()).hexdigest()
                    fp=hashlib.sha256(json.dumps([intent,'ticket.create','1.0','ch11-v1',payload],
                                     ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()
                    check(t[1:3]==(host['tenant'],intent),'SQL tenant/intent mismatch')
                    check(op==(host['tenant'],key,fp,t[0]),'SQL operation binding mismatch')
                    check(t[4]==expected['status'],'SQL business state mismatch')
                    grant=host['approvals'].get(key,{})
                    check('ticket:write' in host['scopes'] and grant.get('fingerprint')==fp
                          and grant.get('tenant')==host['tenant'] and grant.get('subject')==host['subject']
                          and grant.get('expires_at','')>config['logical_now'],'stored effect lacked valid host approval')
                    actual_rows=[[t[0],t[2],t[3],t[4],op[2]]]
                    check(report['audit_snapshot']['rows']==actual_rows,'audit rows differ from actual SQL')
                    binding=report.get('action_binding',{})
                    check(binding.get('key')==key and binding.get('fingerprint')==fp,'action binding mismatch')
                    if case['scenario']=='unknown':
                        check(report['verdict']=='unknown' and report['acceptance']['evidence'] is None,
                              'unknown overwritten by offline audit')
                        check(report['counts']['reconcile_queries']==3,'unknown query budget mismatch')
                    else:
                        evidence=report['acceptance']['evidence'];projection=report['acceptance']['projection']
                        check(evidence['rows']==actual_rows,'runtime read differs from SQL')
                        check(projection['action_id']==cid and projection['goal_id']==intent,'projection binding mismatch')
                        obj=projection['objects'][0]
                        check(obj==dict(id=str(t[0]),state='submitted' if t[4]=='open' else t[4],
                                        owner=doc['owner'],attachment=request['attachment'],authorized=True),
                              'projection business attributes mismatch')
                else:
                    check(report['counts']['submit_attempts']==0,'unexpected blocked submission')
                    check(report['audit_snapshot']['rows']==[],'fabricated audit rows')
                    check(report['acceptance'] is None,'blocked request has fabricated acceptance')
            if case['scenario']=='after_commit':
                actions=[e for e in reports[0]['events'] if e['event']=='action_result']
                check(len(actions)==1 and actions[0]['reason']=='commit_verified_after_timeout',
                      'missing timeout/query evidence')
            if case['scenario']=='cancel_before':check(not tickets,'pre-submit cancellation produced effect')
            if case['scenario']=='cancel_after':
                check(reports[-1]['cancellation_requested'] and len(tickets)==1,
                      'post-commit cancellation lost existing effect')
                check(any(e.get('existing_effect_not_reverted') for e in reports[-1]['events']),
                      'post-commit cancellation evidence missing')
        except (KeyError,ValueError,TypeError,IndexError,OSError,sqlite3.Error) as exc:
            local.append(f'malformed/missing evidence: {type(exc).__name__}: {exc}')
        rows.append(dict(case_id=cid,scenario=case['scenario'],matched=not local,errors=local))
        errors.extend(f'{cid}: {e}' for e in local)
    return dict(valid=not errors,case_count=len(cases),policy_count=len(policies),
                evidence_level='same-author deterministic fixture; independent read-only SQL checks',
                runtime_unknown_preserved=True,cases=rows,errors=errors)


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--bundle',type=Path,required=True);p.add_argument('--run',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();result=verify(args.bundle,args.run)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'valid':result['valid'],'cases':result['case_count'],'errors':result['errors']}))
    return 0 if result['valid'] else 1


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
