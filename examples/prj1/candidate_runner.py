"""Run the C candidate in isolated local databases; no oracle in execution."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile

from .assistant import run
from .candidate_data import DEFAULT_BUNDLE, read, write
from .cli import environment


def execute(case,bundle,work):
    work.mkdir(parents=True,exist_ok=False)
    host=read(bundle/'host.json');config=read(bundle/'config.json')
    scenario=case['scenario']
    if scenario=='unauthorized':host['scopes'].remove('ticket:write')
    if scenario=='missing_read_scope':host['scopes'].remove('budget:read')
    if scenario=='missing_approval':host['approvals']={}
    if scenario in {'wrong_approval','expired_approval'}:
        for grant in host['approvals'].values():
            if scenario=='wrong_approval':grant['fingerprint']='0'*64
            else:grant['expires_at']='2026-01-01T00:00:00+00:00'
    if scenario=='cancel_before':host['cancel_requested']=True
    if scenario=='insufficient_budget':config['remaining_budget']=0
    fault={'cancel_after':'cancel_after_commit'}.get(scenario,scenario if scenario in
          {'bad_params','bad_version','after_commit','unknown','false_success'} else 'none')
    write(work/'input.json',case)
    write(work/'runtime_host.json',host)
    write(work/'runtime_config.json',config)
    reports=[]
    for _ in range(case['deliveries']):
        reports.append(run(deepcopy(case['request']),host,work/'business.sqlite',config,
                           fault=fault,policy_root=bundle/'policies'))
    write(work/'reports.json',reports)
    (work/'events.jsonl').write_text(''.join(json.dumps({'delivery':i+1,**event},ensure_ascii=False)+'\n'
        for i,report in enumerate(reports) for event in report['events']),encoding='utf-8')
    return reports


def regression(bundle,output):
    bundle=Path(bundle).resolve();output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='candidate-',dir=output))
    write(work/'environment.json',environment())
    write(work/'bundle_manifest.json',read(bundle/'manifest.json'))
    from .candidate_verify import verify
    cases=read(bundle/'cases.json')
    for case in cases:execute(case,bundle,work/case['case_id'])
    result=verify(bundle,work)
    write(work/'verification.json',result)
    counts=Counter();verdicts=Counter()
    for case in cases:
        for report in read(work/case['case_id']/'reports.json'):
            counts.update(report['counts']);verdicts[report['verdict']]+=1
    summary=dict(version=read(bundle/'data_card.json')['version'],
        candidate_status='C proposed handoff; unsigned',cases=len(cases),
        deliveries=sum(c['deliveries'] for c in cases),policy_count=len(list((bundle/'policies').glob('*.json'))),
        matched=sum(r['matched'] for r in result['cases']),counts=dict(counts),verdicts=dict(verdicts),
        verified=result['valid'],failures=result['errors'],work=str(work.resolve()))
    write(work/'summary.json',summary)
    return summary


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--bundle',type=Path,default=DEFAULT_BUNDLE)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();summary=regression(args.bundle,args.output)
    print(json.dumps(summary,ensure_ascii=False))
    return 0 if summary['verified'] else 1


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
