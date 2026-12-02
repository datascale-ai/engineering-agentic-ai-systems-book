import json
from pathlib import Path
import subprocess
import sys

import pytest

from examples.prj1.cli import HERE, execute_case, read

CASES = read(HERE / 'fixtures/cases.json')
ORACLE = read(HERE / 'fixtures/oracle.json')


@pytest.mark.parametrize('case', CASES, ids=[c['case_id'] for c in CASES])
def test_fixed_scenario_business_assertions(case, tmp_path):
    reports = execute_case(case, tmp_path)
    expected = ORACLE[case['case_id']]
    assert [r['verdict'] for r in reports] == expected['verdicts']
    assert reports[-1]['reason'] == expected['reason']
    assert reports[-1]['audit_snapshot']['tenant_ticket_count'] == expected['tickets']
    if case['case_id'] == 'C-T10':
        assert reports[0]['counts']['submit_attempts'] == 1
        assert any(e.get('event') == 'action_result' and
                   e['reason'] == 'commit_verified_after_timeout' for e in reports[0]['events'])
    if case['case_id'] == 'C-T11':
        assert [r['counts']['submit_attempts'] for r in reports] == [1,0]
    if case['case_id'] == 'C-T12':
        assert reports[0]['acceptance']['evidence'] is None
        assert reports[0]['counts']['reconcile_queries'] == 3
        assert reports[0]['counts']['submit_attempts'] == 1
    if case['case_id'] == 'C-T13':
        assert any(e.get('event') == 'gateway' and e.get('result',{}).get('state') == 'committed'
                   for e in reports[0]['events'])
        assert reports[0]['audit_snapshot']['rows'][0][3] == 'draft'
    if expected['tickets'] == 0:
        assert all(r['counts']['submit_attempts'] == 0 for r in reports)


def test_demo_cli_has_independent_evidence(tmp_path):
    result = subprocess.run([sys.executable,'-B','-m','examples.prj1.cli','demo','--output',str(tmp_path)],
                            text=True,encoding='utf-8',capture_output=True)
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    report = read(Path(summary['work'])/'report.json')
    assert report['verdict'] == 'pass'
    assert report['acceptance']['evidence']['source'] == 'prj1-independent-sqlite-ro-0.1'
