"""Fixed-clock, deterministic Ch13 experiment. Standard library only."""
import argparse
import hashlib
import json
import platform
import sys
from collections import Counter
from pathlib import Path

from verify import select_recovery, status_only, verify

HERE = Path(__file__).resolve().parent
NOW = '2026-11-02T00:00:00Z'


class MockReader:
    def __init__(self, snapshots):
        self.snapshots = snapshots
        self.calls = 0

    def query(self, trajectory_id, followup=False):
        self.calls += 1
        entry = self.snapshots[trajectory_id]
        return entry.get('followup', entry['initial']) if followup else entry['initial']


def run(data_dir=HERE):
    trajectories = [json.loads(s) for s in (data_dir / 'trajectory_examples.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    oracle = {r['trajectory_id']: r for r in map(json.loads, (data_dir / 'oracle.jsonl').read_text(encoding='utf-8').splitlines())}
    reader = MockReader(json.loads((data_dir / 'mock_snapshots.json').read_text(encoding='utf-8')))
    rows = []
    for trace in trajectories:
        tid = trace['trajectory_id']
        initial = verify(trace, reader.query(tid), NOW)
        budget = {'queries': 1, 'writes': 0, 'time_ms': 1000}
        certainty = 'unknown' if initial['verdict'] == 'unknown' else 'known'
        failure_type = ('authorization_violation' if initial['reason'] == 'authorization_condition_failed'
                        else trace['failure_type'])
        action = select_recovery(initial['verdict'], failure_type, certainty, budget, trace['risk'])
        followup = verify(trace, reader.query(tid, followup=True), NOW) if action == 'requery' else None
        terminal = action
        if followup is not None:
            remaining = dict(budget, queries=budget['queries'] - 1)
            cause = ('authorization_violation' if followup['reason'] == 'authorization_condition_failed'
                     else 'business_condition' if followup['reason'] == 'business_condition_failed'
                     else trace['failure_type'])
            terminal = select_recovery(followup['verdict'], cause,
                                       'unknown' if followup['verdict'] == 'unknown' else 'known',
                                       remaining, trace['risk'])
        rows.append(dict(trajectory_id=tid, baseline=status_only(trace), initial=initial,
                         oracle=oracle[tid], recovery=dict(action=action, failure_type=failure_type, executed='read_only_mock_query' if followup else 'none',
                         followup=followup, terminal=terminal),
                         initial_queries=1, recovery_queries=int(followup is not None)))
    def metrics(method):
        preds = [row['baseline'] if method=='baseline' else row['initial']['verdict'] for row in rows]
        correct = sum(p==row['oracle']['verdict'] for p,row in zip(preds,rows))
        false_rows = [(p,r) for p,r in zip(preds,rows) if r['oracle']['group']=='false_success']
        predicted_pass = sum(p=='pass' for p in preds)
        false_pass = sum(p=='pass' and r['oracle']['verdict']!='pass' for p,r in zip(preds,rows))
        return dict(correct=correct,total=len(rows),accuracy=correct/len(rows),
                    false_success_detected=sum(p=='fail' for p,r in false_rows),false_success_total=len(false_rows),
                    false_completion_count=false_pass,predicted_completion_count=predicted_pass,
                    unknown_preserved=sum(p=='unknown' and r['oracle']['verdict']=='unknown' for p,r in zip(preds,rows)),unknown_total=sum(r['oracle']['verdict']=='unknown' for r in rows))
    recovered = [row for row in rows if row['recovery']['followup']]
    hashes = {p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest() for p in
              [data_dir/'trajectory_examples.jsonl',data_dir/'oracle.jsonl',data_dir/'mock_snapshots.json',HERE/'verify.py',HERE/'run_experiment.py']}
    return dict(experiment_id='Exp-13-01',schema_status='teaching-proposal-not-frozen',evidence_level='deterministic_mock',
                clock=NOW,max_evidence_age_seconds=60,environment=dict(python=sys.version,platform=platform.platform()),
                source_sha256=hashes,groups=dict(Counter(o['group'] for o in oracle.values())),
                baseline=metrics('baseline'),independent_reader=metrics('reader'),
                queries=dict(initial=len(rows),recovery=len(recovered),total=reader.calls,baseline=0,initial_per_trajectory=1),
                recovery_results=dict(requeried=len(recovered),verdicts=dict(Counter(r['recovery']['followup']['verdict'] for r in recovered)),
                                      writes_executed=0,write_recovery_status='not_executed'),rows=rows,
                limitations=['Same-author fixtures and oracle; independent review pending.',
                             'No model, real service, latency, token, or production reliability measurement.',
                             'Only read-only mock recovery executed; write paths are proposals.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=HERE/'acceptance_report.json')
    args = parser.parse_args()
    report = run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['experiment_id','groups','baseline','independent_reader','queries','recovery_results']},ensure_ascii=False,indent=2))
