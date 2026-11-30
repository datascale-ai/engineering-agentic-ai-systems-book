"""Bounded single-agent teaching loop using deterministic planning and two tools."""
from pathlib import Path
import json

from . import VERSION
from .adapters import (Gateway, TicketStore, WriteAdapter, action_for, choose,
                       final_checkpoint, host_context, make_plan, registry, MAPPING_VERSION)
from .business_reader import accept, snapshot
from .policy import PolicyError, retrieve

HERE = Path(__file__).resolve().parent


def run(request, host, db_path: Path, config, fault='none', *, policy_root=None):
    if config['budget'] != dict(tool_calls=2, submit_attempts=1, reconcile_queries=3,
                                acceptance_queries=1, durable_attempts_per_intent=1):
        raise ValueError('unsupported local budget version')
    db_path.parent.mkdir(parents=True, exist_ok=True)
    store = TicketStore(db_path)
    events = []
    counts = dict(tool_calls=0, submit_attempts=0, reconcile_queries=0,
                  acceptance_queries=0, audit_queries=0)
    report = dict(version=VERSION, task_id=request.get('task_id') if isinstance(request, dict) else None, events=events,
                  counts=counts, clock=config['logical_now'], clock_kind='fixed_teaching_clock',
                  evidence_level='deterministic_mock_and_real_local_sqlite',
                  plan=None, acceptance=None)
    action = None

    def finish(verdict, reason):
        report.update(verdict=verdict, reason=reason, checkpoint=final_checkpoint(verdict))
        report['cancellation_requested'] = bool(host.get('cancel_requested'))
        # Offline audit evidence is separate from the reader visible to the agent.
        # In unknown cases this must not be fed back as runtime success.
        report['audit_snapshot'] = snapshot(db_path, host['tenant'], action.key if action else '')
        counts['audit_queries'] += 1
        report['limits'] = config['budget']
        assert counts['tool_calls'] <= 2 and counts['submit_attempts'] <= 1
        assert counts['reconcile_queries'] <= 3 and counts['acceptance_queries'] <= 1
        return report

    if (not isinstance(request, dict) or
            not {'task_id', 'intent_id', 'topic'} <= request.keys() or
            any(not isinstance(request[k], str) or not 1 <= len(request[k]) <= 40
                for k in ('task_id', 'intent_id', 'topic'))):
        return finish('fail', 'invalid_request_identity')
    if not {'amount', 'attachment'} <= request.keys():
        return finish('fail', 'missing_condition')
    if set(request) - {'task_id', 'intent_id', 'topic', 'amount', 'attachment'}:
        return finish('fail', 'unsupported_request_fields')
    if type(request['amount']) is not int or request['amount'] < 0 or type(request['attachment']) is not bool:
        return finish('fail', 'invalid_condition_type')
    try:
        # Trusted host adapter argument, never a field supplied by the request.
        policy = retrieve(Path(policy_root) if policy_root is not None else HERE / 'fixtures/policies',
                          request['topic'], config['logical_now'][:10])
    except PolicyError as exc:
        events.append({'event': 'retrieval', 'reason': str(exc)})
        return finish('unknown', str(exc))
    report['policy_evidence'] = dict(id=policy['id'], version=policy['version'], text=policy['text'],
                                   data_version=config['data_version'])
    events.append({'event': 'retrieval', 'document': policy['id'], 'version': policy['version']})
    if request['amount'] > policy['max_amount'] or not request['attachment']:
        return finish('fail', 'policy_conditions_not_met')
    plan, trusted, validation = make_plan(request['task_id'])
    report.update(plan=plan, plan_validation=validation, trusted_plan_model=trusted)
    if validation['status'] != 'VALID_UNDER_MODEL':
        return finish('fail', 'invalid_plan')
    action = action_for(request, policy, host['tenant'])
    report['action_binding'] = dict(key=action.key, fingerprint=action.fingerprint(),
                                    tenant=action.tenant, intent_task_id=action.task_id)
    writer = WriteAdapter(store, action, host, config['logical_now'], fault, counts, events)
    gateway = Gateway(registry(), {'budget.check': lambda args: {'remaining': config['remaining_budget']},
                                    'ticket.create': writer})

    def call(query, mode, arguments, version='1.0'):
        context = host_context(host, mode)
        tid = choose(gateway, query, context)
        events.append({'event': 'tool_selection', 'mode': mode, 'tool_id': tid})
        if tid is None:
            return {'code': 'DENIED_OR_UNAVAILABLE', 'executor_reached': False, 'result': None}
        counts['tool_calls'] += 1
        result = gateway.call(dict(call_id=f"{request['task_id']}:{tid}", tool_ref=tid,
                                   tool_version=version, registry_version=gateway.registry_version,
                                   arguments=arguments), context)
        events.append({'event': 'gateway', **result})
        return result

    budget_result = call('check budget amount', 'read', {'amount': request['amount']})
    if budget_result['code'] != 'OK':
        return finish('fail', budget_result['code'])
    if budget_result['result']['remaining'] < request['amount']:
        return finish('fail', 'insufficient_budget')
    args = action.payload if fault != 'bad_params' else {'title': action.payload['title'], 'scope': 'admin'}
    outcome = call('create approval ticket', 'write', args, '0.0' if fault == 'bad_version' else '1.0')
    if outcome['code'] != 'OK':
        return finish('unknown' if outcome.get('executor_reached') else 'fail', outcome['code'])
    if outcome['result']['state'] in {'blocked', 'rejected', 'not_committed'}:
        return finish('fail', outcome['result']['reason'])
    desired = {'o': policy['owner'], 'a': request['attachment'],
               'p': f"{policy['id']}@{policy['version']}", 'n': request['amount'],
               'i': request['intent_id'], 'v': MAPPING_VERSION}
    counts['acceptance_queries'] += 1
    acceptance = accept(db_path, action, desired, config['logical_now'], host,
                        outcome_unknown=fault == 'unknown')
    if (outcome['result']['state'] == 'unknown' and acceptance['verdict'] == 'fail'
            and acceptance['reason'] == 'expected_one_intent_object'):
        acceptance.update(verdict='unknown', reason='outcome_unresolved_with_attempt_cap')
    report['acceptance'] = acceptance
    events.append({'event': 'independent_acceptance', 'verdict': acceptance['verdict'],
                   'reason': acceptance['reason']})
    return finish(acceptance['verdict'], acceptance['reason'])
