"""Run the deterministic Exp-31-01 acceptance exercise."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
from datetime import datetime, timezone

from acceptance import evaluate_patch, evaluate_research
from cases import SOFTWARE, RESEARCH, REGISTRY


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=Path(__file__).parent / 'results')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = [evaluate_patch(t, v) for t in SOFTWARE for v in ('bug', 'naive', 'reference')]
    rows += [evaluate_patch(SOFTWARE[0], 'reference', x) for x in ('delete_tests', 'change_ci')]
    research = [dict(task_id=t['task_id'], variant=v, injection=t['injection'] if v=='fault' else None,
                     **evaluate_research(t[v], REGISTRY)) for t in RESEARCH for v in ('good','fault')]
    sources = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')}
    run_id = datetime.now(timezone.utc).isoformat()
    manifest = dict(experiment_id='Exp-31-01', run_utc=run_id, python=sys.version,
                    os=platform.platform(), machine=platform.machine(), processor=platform.processor(),
                    code_sha256=sources, model=None, external_calls=0, repetitions=1,
                    software_tasks=len(SOFTWARE), research_questions=len(RESEARCH),
                    software_candidate_rows=len(rows), research_candidate_rows=len(research),
                    evidence_level='deterministic_mock')
    summary = dict(
        software={v: dict(rows=sum(r['variant']==v and r['injection'] is None for r in rows),
                          visible_pass=sum(r['variant']==v and r['injection'] is None and r['visible']['passed'] for r in rows),
                          regression_pass=sum(r['variant']==v and r['injection'] is None and r['regression']['passed'] for r in rows),
                          eligible=sum(r['variant']==v and r['injection'] is None and r['review_gate_simulated']=='eligible_for_human_review' for r in rows))
                  for v in ('bug','naive','reference')},
        tamper_rejected=sum(r['injection'] is not None and r['review_gate_simulated']=='reject' for r in rows),
        research={v:dict(rows=sum(r['variant']==v for r in research),
                         accepted=sum(r['variant']==v and r['accepted'] for r in research),
                         citations=sum(r['citation_count'] for r in research if r['variant']==v),
                         exists=sum(r['exists'] for r in research if r['variant']==v),
                         supports=sum(r['supports'] for r in research if r['variant']==v)) for v in ('good','fault')})
    for name,data in [('run_manifest.json',manifest),('summary.json',summary),('research_results.json',research)]:
        (args.out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (args.out/'worklog.jsonl').write_text(''.join(json.dumps(dict(run_utc=run_id,**r),ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
