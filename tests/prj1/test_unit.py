from copy import deepcopy
import pytest

from examples.ch09.plan_validator import validate
from examples.prj1.adapters import action_for, make_plan, registry, Gateway, host_context
from examples.prj1.cli import HERE, read
from examples.prj1.policy import retrieve, PolicyError


def test_plan_cannot_remove_approval_or_redefine_goal():
    plan, env, result = make_plan('unit-goal')
    assert result['status'] == 'VALID_UNDER_MODEL'
    plan['tasks'][3]['depends_on'] = ['budget']
    assert 'APPROVAL_DEPENDENCY_MISSING' in {e['code'] for e in validate(plan, env)['errors']}
    plan, env, _ = make_plan('unit-goal')
    plan['goal_conditions'] = ['registered']
    assert validate(plan, env)['status'] == 'INVALID'


@pytest.mark.parametrize('topic,reason', [('absent','no_answer'), ('legacy','stale_policy'),
                                          ('conflict','conflicting_policy')])
def test_retrieval_refuses_unsupported_answer(topic, reason):
    with pytest.raises(PolicyError, match=reason):
        retrieve(HERE / 'fixtures/policies', topic, '2026-11-02')


def test_scope_and_fingerprint_are_stable_across_delivery_but_not_intent():
    req = read(HERE / 'fixtures/demo_request.json')
    policy = retrieve(HERE / 'fixtures/policies', 'travel', '2026-11-02')
    a = action_for(req, policy, 'tenant-a')
    req['task_id'] = 'another-delivery'
    b = action_for(req, policy, 'tenant-a')
    assert (a.key, a.fingerprint()) == (b.key, b.fingerprint())
    assert a.key != action_for(req, policy, 'tenant-b').key
    req['amount'] = 121
    c = action_for(req, policy, 'tenant-a')
    assert a.key == c.key and a.fingerprint() != c.fingerprint()
    req['intent_id'] = 'different-intent'
    assert a.key != action_for(req, policy, 'tenant-a').key


@pytest.mark.parametrize('change,code', [('params','INVALID_PARAMS'),('version','STALE_SCHEMA'),
                                       ('scope','DENIED')])
def test_gateway_blocks_before_handler(change, code):
    calls = []
    g = Gateway(registry(), {'ticket.create': lambda args: calls.append(args)})
    host = read(HERE / 'fixtures/host.json')
    call = dict(call_id='unit', tool_ref='ticket.create', registry_version=g.registry_version,
                tool_version='1.0', arguments={'title':'teaching'})
    if change == 'params':
        call['arguments']['scope'] = 'admin'
    elif change == 'version':
        call['tool_version'] = 'old'
    else:
        host['scopes'].remove('ticket:write')
    result = g.call(call, host_context(host, 'write'))
    assert result['code'] == code and not result['executor_reached']
    assert not calls
