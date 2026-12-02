"""Keep real CLI rejection logs for tampered evidence; never alter the source run."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time

from .candidate_data import DEFAULT_BUNDLE,read,write


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--bundle',type=Path,default=DEFAULT_BUNDLE)
    p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    tasks=read(args.bundle/'cases.json');records=[]
    for mutation in ['projection','physical_state','approval','unknown_claim','counts']:
        work=args.output/mutation;shutil.copytree(args.run,work)
        case=next(c for c in tasks if c['scenario']==('unknown' if mutation=='unknown_claim' else 'normal'))
        target=work/case['case_id'];reports=read(target/'reports.json')
        if mutation=='projection':reports[0]['acceptance']['projection']['objects'][0]['owner']='wrong-team'
        elif mutation=='physical_state':
            with closing(sqlite3.connect(target/'business.sqlite')) as db,db:
                db.execute("UPDATE tickets SET status='draft'")
        elif mutation=='approval':
            host=read(target/'runtime_host.json');host['approvals']={};write(target/'runtime_host.json',host)
        elif mutation=='counts':reports[0]['counts']['submit_attempts']=0
        else:reports[0]['verdict']='pass'
        write(target/'reports.json',reports)
        cmd=[sys.executable,'-B','-m','examples.prj1.candidate_verify','--bundle',str(args.bundle),
             '--run',str(work),'--output',str(work/'independent_rejection.json')]
        start=time.perf_counter();proc=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8')
        (work/'verifier.stdout.txt').write_text(proc.stdout,encoding='utf-8')
        (work/'verifier.stderr.txt').write_text(proc.stderr,encoding='utf-8')
        records.append(dict(mutation=mutation,task_id=case['case_id'],args=cmd,returncode=proc.returncode,
                            expected_exit=1,seconds=time.perf_counter()-start,
                            errors=read(work/'independent_rejection.json')['errors']))
    write(args.output/'probe_results.json',records)
    print(json.dumps({'probes':len(records),'rejected':sum(r['returncode']==1 for r in records)}))
    return 0 if all(r['returncode']==1 for r in records) else 1


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');raise SystemExit(main())
