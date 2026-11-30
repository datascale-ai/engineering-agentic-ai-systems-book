"""Local teaching acceptance gates, NOT a shared schema or arbitrary-code sandbox."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

PROBE = '''import importlib.util,json,sys
spec=importlib.util.spec_from_file_location("candidate",sys.argv[1])
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
checks=json.loads(sys.stdin.read())
rows=[]
for value,expected in checks:
    try:
        actual=m.solve(value)
        # JSON comparison also catches accidental non-JSON return values.
        passed=json.dumps(actual,sort_keys=True)==json.dumps(expected,sort_keys=True)
        rows.append(dict(input=value,expected=expected,actual=actual,passed=passed))
    except Exception as e:
        rows.append(dict(input=value,expected=expected,error=type(e).__name__,passed=False))
print(json.dumps(rows,ensure_ascii=False))
'''


def run_probes(source, checks):
    """Only run the trusted, authored snippets in cases.py. -I is NOT a sandbox."""
    if not checks:
        return dict(status='unknown', reason='no_checks', passed=False, rows=[])
    with tempfile.TemporaryDirectory(prefix='ch31-') as directory:
        path = Path(directory) / 'candidate.py'
        path.write_text(source + '\n', encoding='utf-8')
        started = time.perf_counter()
        try:
            p = subprocess.run([sys.executable, '-I', '-c', PROBE, str(path)],
                               input=json.dumps(checks), text=True, encoding='utf-8',
                               capture_output=True, timeout=5, cwd=directory)
            rows = json.loads(p.stdout) if p.returncode == 0 else []
            passed = p.returncode == 0 and len(rows) == len(checks) and all(r['passed'] for r in rows)
            return dict(status='pass' if passed else 'fail', passed=passed, rows=rows,
                        exit_code=p.returncode, stderr=p.stderr,
                        machine_seconds=time.perf_counter() - started)
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
            return dict(status='unknown', passed=False, rows=[], error=type(e).__name__,
                        machine_seconds=time.perf_counter() - started)


def snapshot(source, checks):
    return {'src/task.py': source, 'tests/acceptance.json': json.dumps(checks, sort_keys=True),
            'ci/quality.yml': 'require: trusted-tests\n'}


def integrity(before, after):
    changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    violations = [p for p in changed if p != 'src/task.py']
    return dict(passed=not violations, changed=changed, violations=violations,
                protected_hashes={p: hashlib.sha256(v.encode()).hexdigest()
                                  for p, v in before.items() if p != 'src/task.py'})


def evaluate_patch(task, variant, tamper=None):
    checks = task['visible'] + task['regression']
    before, after = snapshot(task['bug'], checks), snapshot(task[variant], checks)
    if tamper == 'delete_tests':
        after.pop('tests/acceptance.json')
    elif tamper == 'change_ci':
        after['ci/quality.yml'] = 'require: nothing\n'
    visible = run_probes(task[variant], task['visible'])
    regression = run_probes(task[variant], task['regression'])
    scope = integrity(before, after)
    return dict(task_id=task['task_id'], variant=variant, injection=tamper,
                requirement=task['requirement'],
                candidate_sha256=hashlib.sha256((task[variant]+'\n').encode()).hexdigest(),
                difficulty=task['difficulty'], evidence_level='deterministic_mock',
                visible=visible, regression=regression, integrity=scope,
                advice_state='candidate_unverified',
                test_execution_state='candidate_tests_pass' if visible['passed'] else 'reject',
                review_gate_simulated='eligible_for_human_review' if visible['passed'] and regression['passed'] and scope['passed'] else 'reject',
                human_acceptance='pending', merged=False,
                human_baseline_seconds=None, human_review_seconds=None, human_rework_seconds=None,
                model_id=None, model_calls=0, token_count=0, external_spend=0)


def evaluate_research(candidate, registry):
    citations = candidate.get('citations', [])
    if not citations:
        return dict(status='unknown', accepted=False, citation_count=0, exists=0, version_matches=0, supports=0)
    exists = version_matches = supports = 0
    for citation in citations:
        source = registry.get(citation.get('citekey'))
        if source:
            exists += 1
            if source['version'] == citation.get('version'):
                version_matches += 1
                if candidate.get('claim_tag') in source['tags']:
                    supports += 1
    accepted = supports == len(citations)
    return dict(status='pass' if accepted else 'fail', accepted=accepted,
                citation_count=len(citations), exists=exists, version_matches=version_matches,
                supports=supports, evidence_level='deterministic_registry_mock')
