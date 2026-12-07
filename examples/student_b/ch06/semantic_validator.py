"""Validate the chapter's freeze contract, then check trusted account state.

Install examples/student_b/requirements.txt; run this file for synthetic examples.
"""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA = json.loads(Path(__file__).with_name('output_schema.json').read_text(encoding='utf-8'))
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA)


def validate(candidate, principal, accounts, approval):
    """Return the first failed layer; all trusted arguments come from the caller."""
    errors = sorted(VALIDATOR.iter_errors(candidate), key=lambda e: str(list(e.path)))
    if errors:
        error = errors[0]
        return {'allowed': False, 'layer': 'schema', 'code': error.validator,
                'path': list(error.path)}
    account = candidate['account_id']
    if accounts.get(account) != principal:
        return {'allowed': False, 'layer': 'business', 'code': 'ownership_mismatch'}
    if not approval or approval.get('id') != candidate['approval_id']:
        return {'allowed': False, 'layer': 'authorization', 'code': 'approval_missing'}
    binding = (principal, account, candidate['action'])
    actual = (approval.get('principal'), approval.get('account_id'), approval.get('action'))
    if actual != binding:
        return {'allowed': False, 'layer': 'authorization', 'code': 'approval_scope_mismatch'}
    if not approval.get('active'):
        return {'allowed': False, 'layer': 'authorization', 'code': 'approval_expired'}
    return {'allowed': True, 'layer': 'authorization', 'code': 'allowed'}


if __name__ == '__main__':
    candidate = {'action': 'freeze_account', 'account_id': 'B-2048', 'approval_id': 'APR-9'}
    approval = {'id': 'APR-9', 'principal': 'B', 'account_id': 'B-2048',
                'action': 'freeze_account', 'active': True}
    accounts = {'B-2048': 'B', 'A-1173': 'A'}
    for label, item in [('matching', candidate), ('wrong_owner', dict(candidate, account_id='A-1173'))]:
        print(json.dumps({'example': label, **validate(item, 'B', accounts, approval)}))
