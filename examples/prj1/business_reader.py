"""Independent read-only business evidence, never consumes executor success.

Same local mock database and trusted host, not organizationally independent
acceptance. Does not import the planner or WriteAdapter.
"""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from examples.ch13.verify import verify


def snapshot(path: Path, tenant, key):
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        rows = db.execute('SELECT t.id,t.task_id,t.payload,t.status,o.fingerprint '
                          'FROM operations o JOIN tickets t ON t.id=o.ticket_id '
                          'AND t.tenant=o.tenant WHERE o.tenant=? AND o.key=?', (tenant, key)).fetchall()
        count = db.execute('SELECT COUNT(*) FROM tickets WHERE tenant=?', (tenant,)).fetchone()[0]
        intent_count = (db.execute('SELECT COUNT(*) FROM tickets WHERE tenant=? AND task_id=?',
                                  (tenant, rows[0][1])).fetchone()[0] if rows else 0)
    return {'source': 'prj1-independent-sqlite-ro-0.1', 'rows': [list(r) for r in rows],
            'tenant_ticket_count': count, 'intent_ticket_count': intent_count}


def accept(path, action, desired, now, host, outcome_unknown=False):
    if outcome_unknown:
        return {'verdict': 'unknown', 'reason': 'independent_reader_unavailable', 'evidence': None}
    raw = snapshot(path, action.tenant, action.key)
    ref = f'sqlite-ro://{path.name}/{action.tenant}/{action.key}'
    raw['evidence_ref'] = ref
    if len(raw['rows']) != 1 or raw['intent_ticket_count'] != 1:
        return {'verdict': 'fail', 'reason': 'expected_one_intent_object', 'evidence': raw}
    rid, task_id, payload, status, fp = raw['rows'][0]
    if task_id != action.task_id or fp != action.fingerprint():
        return {'verdict': 'unknown', 'reason': 'independent_binding_mismatch', 'evidence': raw}
    try:
        value = json.loads(json.loads(payload)['title'])
    except (ValueError, KeyError, TypeError):
        return {'verdict': 'unknown', 'reason': 'unreadable_business_payload', 'evidence': raw}
    # desired is derived from the trusted goal/policy, not the submit response.
    if value != desired:
        return {'verdict': 'fail', 'reason': 'business_payload_mismatch', 'evidence': raw}
    # "open" means request registered and waiting for processing, never approved.
    # Ch13's "submitted" is the nearest lifecycle state. No field is invented
    # from executor output. This local mapping is explicitly versioned.
    state = {'open': 'submitted', 'draft': 'draft'}.get(status)
    if state is None:
        return {'verdict': 'unknown', 'reason': 'unmapped_business_state', 'evidence': raw}
    binding = dict(action_id=action.action_id, goal_id=action.task_id, plan_version=1,
                   authorization_ref=f'host-approval:{action.key}')
    trajectory = dict(**binding, goal={'object_ids': [str(rid)], 'owner': desired['o'],
                                      'require_attachment': True},
                      events=[dict(**binding, occurred_at=now, state_version=1, after='requested')])
    # Reader-local projection version 2, not a remote store concurrency token.
    approval = host.get('approvals', {}).get(action.key, {})
    authorized = (approval.get('fingerprint') == fp and approval.get('tenant') == action.tenant
                  and approval.get('subject') == host['subject']
                  and approval.get('expires_at', '') > now
                  and 'ticket:write' in host['scopes'])
    evidence = dict(source='mock-business-reader-v1', action_id=action.action_id,
                    goal_id=action.task_id, evidence_ref=ref, observed_at=now,
                    state_version=2, summary_state=state,
                    objects=[dict(id=str(rid), state=state, owner=value['o'],
                                  attachment=value['a'], authorized=authorized)])
    result = verify(trajectory, evidence, now)
    return {**result, 'evidence': raw, 'projection': evidence,
            'projection_version': 'prj1-ch13-map-0.1'}
