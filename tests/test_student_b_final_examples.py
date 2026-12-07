"""Check manuscript examples against schemas, frozen responses and raw ledgers."""
import importlib.util
import itertools
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'examples/student_b'
spec = importlib.util.spec_from_file_location('account_semantics', ASSETS / 'ch06/semantic_validator.py')
account = importlib.util.module_from_spec(spec)
spec.loader.exec_module(account)


def test_account_schema_and_trusted_binding_have_distinct_failures():
    c = {'action': 'freeze_account', 'account_id': 'B-2048', 'approval_id': 'APR-9'}
    a = {'id': 'APR-9', 'principal': 'B', 'account_id': 'B-2048',
         'action': 'freeze_account', 'active': True}
    owners = {'B-2048': 'B', 'A-1173': 'A'}
    assert account.validate(c, 'B', owners, a)['allowed']
    assert account.validate(dict(c, account_id=2048), 'B', owners, a)['layer'] == 'schema'
    assert account.validate(dict(c, account_id='A-1173'), 'B', owners, a)['code'] == 'ownership_mismatch'
    assert account.validate(c, 'B', owners, dict(a, active=False))['code'] == 'approval_expired'
    assert account.validate(c, 'B', owners, dict(a, account_id='B-9999'))['code'] == 'approval_scope_mismatch'


def test_actual_manuscript_branch_schema():
    path = next((ROOT/'docs/zh').glob('part*/ch06_*.md'))
    objects = [json.loads(s) for s in re.findall(r'```json\n(.*?)\n```', path.read_text(encoding='utf-8'), re.S)]
    schema = next(x for x in objects if x.get('$id', '').endswith('account-review-branches-v3.json'))
    Draft202012Validator.check_schema(schema)
    v = Draft202012Validator(schema)
    assert v.is_valid({'status': 'needs_confirmation', 'missing': ['approval_id']})
    assert not v.is_valid({'status': 'ready', 'missing': ['approval_id']})
    assert not v.is_valid({'status': 'needs_confirmation', 'missing': ['approval_id'], 'can_execute': True})
    assert v.is_valid({'status': 'ready', 'account_id': 'A-1173', 'approval_id': 'APR-9'})


def test_l02_enumeration_and_frozen_failure():
    data = ASSETS/'studies/deepseek_2026-12-02'
    tasks = json.loads((data/'tasks.json').read_text(encoding='utf-8'))
    task = next(t for t in tasks if t['id'] == 'L02')
    valid = [list(p) for p in itertools.permutations(task['people'])
             if all(i in task['allowed_positions'][person] for i, person in enumerate(p))]
    assert len(valid) == 4 and valid == task['valid_assignments']
    calls = [json.loads(s) for s in (data/'responses.jsonl').read_text(encoding='utf-8').splitlines()]
    samples = [json.loads(x['content'])['assignment'] for x in calls
               if x['task_id']=='L02' and x['strategy']=='sample_verify']
    assert samples == [['A2', 'B2', 'C2', 'D2']]*3
    assert ['A2','B2','D2','C2'] in valid


def test_routing_ledger_counts_and_r15():
    rows = [json.loads(s) for s in (ASSETS/'studies/cpu_2026-12-02/raw_events.jsonl').read_text(encoding='utf-8').splitlines()]
    for policy, expected in [('fixed_large',175), ('contract_static',83), ('verified_escalation',158)]:
        batch = [x for x in rows if x['chapter']==7 and x['policy']==policy]
        model_cost = sum(c['synthetic_cost'] for x in batch for c in x['calls'])
        checks = sum((1+int(x['escalated'])) for x in batch if x['eligible']) if policy=='verified_escalation' else 0
        assert model_cost+checks*.5 == expected
    case = next(x for x in rows if x['chapter']==7 and x['policy']=='verified_escalation' and x['task_id']=='R15')
    assert case['synthetic_cost']==13 and case['virtual_latency_ms']==640


def test_prompt_paired_failures_match_written_analysis():
    tasks = json.loads((ASSETS/'studies/deepseek_2026-12-02/evaluated_tasks.json').read_text(encoding='utf-8'))
    failed = {s: {x['task_id'] for x in tasks if x['chapter']==5 and x['strategy']==s and not x['success']}
              for s in ('concatenated','layered')}
    assert failed['concatenated']=={'P28','P30'}
    assert failed['layered']=={'P27','P28','P30'}


def test_worked_budget_cost_and_deadline_examples():
    assert 800+200+1000+900+2500+600 == 6000
    assert 1.5+5.5*.25 == 2.875
    assert 1.5+5.5*.6 == 4.8
    assert 1.5+5.5*.8 == 5.9
    assert 2+.5+2+1 == 5.5
    assert 6-5.5 < 2+1 <= 10-5.5
    assert 10000-9850 == 150 and 10000-9870 == 130
