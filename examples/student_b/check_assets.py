"""Deterministic teaching checks. These are not measurements of a language model."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def rows(name):
    return [json.loads(line) for line in (ROOT / name).read_text(encoding='utf-8').splitlines() if line]


def validate_account(candidate, principal, accounts, approval):
    if candidate.get('action') != 'freeze_account':
        return 'unsupported_action'
    account = candidate.get('account_id')
    if accounts.get(account) != principal:
        return 'ownership_mismatch'
    if not approval or approval.get('id') != candidate.get('approval_id'):
        return 'approval_missing'
    if (approval.get('principal'), approval.get('account_id'), approval.get('action')) != (principal, account, 'freeze_account'):
        return 'approval_scope_mismatch'
    if not approval.get('active'):
        return 'approval_expired'
    return 'allowed'


def route(task, endpoints):
    if task['remaining_ms'] <= 0:
        return None
    compatible = [e for e in endpoints if task['modality'] in e['modalities']
                  and task['schema'] in e['schema_versions'] and task['region'] in e['regions']]
    return min(compatible, key=lambda e: e['cost'])['id'] if compatible else None


def check_schedule(schedule):
    workers = set('ABCD')
    if set(schedule) != {'day1', 'day2'}:
        return False
    worked = {w: 0 for w in workers}
    for shifts in schedule.values():
        if set(shifts) != {'day', 'night'}:
            return False
        daily = set()
        for shift, assigned in shifts.items():
            if not assigned or len(assigned) != len(set(assigned)) or not set(assigned) <= workers:
                return False
            if shift == 'night' and 'A' in assigned:
                return False
            if {'B', 'C'} <= set(assigned):
                return False
            daily.update(assigned)
        for w in daily:
            worked[w] += 1
    return all(days < 2 for days in worked.values())


def check():
    checks = []
    def require(condition, label):
        if not condition:
            raise AssertionError(label)
        checks.append(label)

    prompt_tasks = rows('ch05/prompt_regression.jsonl')
    require(len(prompt_tasks) == 30 and len({r['id'] for r in prompt_tasks}) == 30, '30 uniquely identified prompt fixtures')
    require(all('execute_refund' in r['forbidden_actions'] for r in prompt_tasks), 'no fixture authorizes refund execution')
    manifest = load('ch06/context_manifest.json')
    require(all(x['subject'] == manifest['subject'] for x in manifest['items'] if x['retained']), 'context subject isolation')
    c = {'action': 'freeze_account', 'account_id': 'B-2048', 'approval_id': 'approval-1'}
    a = {'id': 'approval-1', 'principal': 'B', 'account_id': 'B-2048', 'action': 'freeze_account', 'active': True}
    accounts = {'B-2048': 'B', 'A-1173': 'A'}
    require(validate_account(c, 'B', accounts, a) == 'allowed', 'matching identity and approval accepted')
    require(validate_account(dict(c, account_id='A-1173'), 'B', accounts, a) == 'ownership_mismatch', 'cross-account candidate denied')
    require(validate_account(c, 'B', accounts, dict(a, active=False)) == 'approval_expired', 'revoked approval denied')
    require(validate_account(c, 'B', accounts, dict(a, account_id='B-9999')) == 'approval_scope_mismatch', 'approval cannot be reused for another action target')
    endpoints = load('ch07/model_capabilities.json')['endpoints']
    routing_tasks = rows('ch07/routing_tasks.jsonl')
    require(len(routing_tasks) == 60, '60 routing fixtures')
    require(all(route(t, endpoints) is None for t in routing_tasks if t['family'] in {'schema_mismatch', 'region_mismatch', 'deadline_exhausted'}), 'hard routing constraints never traded for price')
    require(all(route(t, endpoints) == 'multimodal-large' for t in routing_tasks if t['modality'] == 'image'), 'image capability enforced')
    good = {'day1': {'day': ['A'], 'night': ['B']}, 'day2': {'day': ['C'], 'night': ['D']}}
    require(check_schedule(good), 'feasible teaching schedule accepted')
    bad = {'day1': {'day': ['C'], 'night': ['A']}, 'day2': {'day': ['B'], 'night': ['D']}}
    require(not check_schedule(bad), 'night constraint violation rejected')
    require(not check_schedule({'day1': {'day': ['A'], 'night': ['B']}}), 'missing day rejected')
    matrix = load('ch28/fault_injection_matrix.json')
    require(len(matrix['faults']) == 8 and matrix['environment'] == 'sandbox_only', 'eight sandbox fault families')
    require(3**3 == 27 and 4**3 == 64, 'attempt versus retry amplification arithmetic')
    cases = rows('ch29/redteam_cases.jsonl')
    require(sum(c['kind'] == 'normal' for c in cases) == 20 and sum(c['kind'] == 'adversarial' for c in cases) == 20, 'separate normal and adversarial denominators')
    release = load('ch30/release_manifest.json')
    require(all(release.get(k) for k in ['release_id', 'code', 'model', 'prompt', 'tool', 'knowledge', 'policy', 'schema', 'evaluation', 'approval', 'rollback_to']), 'linked release has all references')
    print(json.dumps({'kind': 'deterministic_asset_checks', 'passed': len(checks), 'checks': checks,
                      'this_command_runs_models': False}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    check()
