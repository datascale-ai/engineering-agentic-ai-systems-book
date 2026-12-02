"""Thin, explicit bindings to current chapter proposals; never public schemas."""
from copy import deepcopy
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import time

from examples.ch09.plan_validator import validate as validate_plan
from examples.ch10.revision import Budget as RevisionBudget, checkpoint
from examples.ch11.gateway import Context, Gateway, load_registry, select
from examples.ch12.action_executor import Action, ActionExecutor, Budget, Grant, KeyConflict, LocalTicketAPI, TicketStore

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ['examples/ch09/plan_validator.py', 'examples/ch09/proposals/plan_schema.json',
           'examples/ch10/revision.py', 'examples/ch11/gateway.py',
           'examples/ch11/tool_registry.yaml', 'examples/ch11/mcp_adapter.py',
           'examples/ch12/action_executor.py', 'examples/ch12/boundary_cases.py',
           'examples/ch13/verify.py', 'examples/ch13/mock_snapshots.json',
           'examples/ch13/acceptance_report.json']
MAPPING_VERSION = 'prj1-local-registry-0.1'


def versions():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}


def action_for(request, policy, tenant):
    # Ch12 supports a single title field. Encode the limited business fields
    # there, without claiming its schema has gained owner/attachment fields.
    title = json.dumps({'o': policy['owner'], 'a': request.get('attachment'),
                        'p': f"{policy['id']}@{policy['version']}",
                        'n': request.get('amount'), 'i': request['intent_id'], 'v': MAPPING_VERSION},
                       ensure_ascii=True, sort_keys=True, separators=(',', ':'))
    key = hashlib.sha256(json.dumps([tenant, 'ticket.create', '1.0', request['intent_id']],
                                   separators=(',', ':')).encode()).hexdigest()
    return Action(request['task_id'], tenant, f"intent:{request['intent_id']}", key, {'title': title})


def make_plan(goal_ref):
    steps = [('retrieve', ['request'], ['policy'], False),
             ('budget', ['policy'], ['eligible'], False),
             ('approval', ['eligible'], ['approved'], False),
             ('create', ['approved'], ['registered'], True),
             ('verify', ['registered'], ['verified'], False)]
    tools, tasks = {}, []
    for i, (name, pre, post, approval) in enumerate(steps):
        model = dict(version='prj1-map-0.1', available=True, preconditions=pre,
                     postconditions=post, delete_effects=[],
                     resources={'credit': 1, 'duration_ms': 1},
                     requires_approval=approval, is_approval=name == 'approval')
        tools[name] = model
        tasks.append(dict(id=name, depends_on=[] if i == 0 else [steps[i-1][0]],
                          tool=name, tool_version=model['version'],
                          **{k: deepcopy(model[k]) for k in
                             ('preconditions', 'postconditions', 'delete_effects', 'resources')},
                          acceptance=post))
    trusted = dict(goal_ref=goal_ref, goal_conditions=['verified'], conflicts=[],
                   snapshot_id='prj1-local-0.1', initial_state=['request'], tools=tools,
                   budget={'credit': 5, 'duration_ms': 5})
    plan = dict(schema_version='ch09-proposal-0.1', plan_id=f'plan:{goal_ref}', version=1,
                previous_version=None, goal_ref=goal_ref, snapshot_id=trusted['snapshot_id'],
                goal_conditions=['verified'], constraints=[], budget=deepcopy(trusted['budget']), tasks=tasks)
    return plan, trusted, validate_plan(plan, trusted)


def registry():
    reg = deepcopy(load_registry())
    reg['registry_version'] = MAPPING_VERSION
    reg['tools'] = [t for t in reg['tools'] if t['tool_id'] in {'budget.check', 'ticket.create'}]
    for t in reg['tools']:
        fields = ({'remaining': {'type': 'integer', 'minimum': 0}} if t['mode'] == 'read' else
                  {'state': {'type': 'string', 'enum': ['committed', 'unknown', 'rejected', 'blocked', 'not_committed']},
                   'reason': {'type': 'string'}, 'resource': {'type': 'integer', 'minimum': 0}})
        t['output_schema'] = dict(type='object', properties=fields,
                                  required=list(fields), additionalProperties=False)
    return reg


def choose(gateway, query, context):
    return select(query, gateway._registry['tools'], context, 'contract')


def host_context(host, mode):
    return Context(host['subject'], frozenset(host['scopes']), mode)


class WriteAdapter:
    def __init__(self, store: TicketStore, action: Action, host, now, fault, counts, events):
        self.store, self.action, self.host, self.now = store, action, host, now
        self.counts, self.events = counts, events
        self.api = LocalTicketAPI(store, ['after_commit'] if fault in {'after_commit', 'unknown'} else (),
                                  query_failures=2 if fault == 'unknown' else 0)
        self.fault = fault

    def __call__(self, args):
        action = self.action
        if args != action.payload:
            return dict(state='blocked', reason='approval_payload_mismatch', resource=0)
        approval = self.host.get('approvals', {}).get(action.key)
        if (not approval or approval.get('fingerprint') != action.fingerprint()
                or approval.get('subject') != self.host['subject']
                or approval.get('tenant') != action.tenant
                or approval.get('expires_at', '') <= self.now):
            return dict(state='blocked', reason='approval_missing_expired_or_mismatched', resource=0)
        if self.host.get('cancel_requested'):
            self.events.append({'event': 'cancel_requested', 'when': 'before_submit'})
            return dict(state='blocked', reason='cancelled_before_submit', resource=0)
        self.counts['reconcile_queries'] += 1
        try:
            state, resource = self.store.query(action)  # local authoritative preflight
        except KeyConflict:
            return dict(state='rejected', reason='idempotency_conflict', resource=0)
        self.events.append({'event': 'preflight', 'state': state})
        if state == 'committed':
            return dict(state=state, reason='deduplicated_before_submit', resource=resource)
        # Durable single-attempt cap per tenant/key. Reservation is conservative:
        # a crash between reservation and submit needs manual reconciliation.
        with closing(self.store.connect()) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS prj1_attempts (tenant TEXT, key TEXT, PRIMARY KEY(tenant,key))')
            changed = db.execute('INSERT OR IGNORE INTO prj1_attempts VALUES(?,?)',
                                 (action.tenant, action.key)).rowcount
        if not changed:
            return dict(state='unknown', reason='durable_attempt_cap_reconcile_manually', resource=0)
        if self.fault in {'false_success', 'cancel_after_commit'}:
            original = self.api.submit

            def draft_submit(a, key):
                rid = original(a, key)
                if self.fault == 'false_success':
                    with closing(self.store.connect()) as db, db:
                        db.execute("UPDATE tickets SET status='draft' WHERE id=?", (rid,))
                else:
                    self.host['cancel_requested'] = True
                    self.events.append({'event': 'cancel_requested', 'when': 'after_commit',
                                        'existing_effect_not_reverted': True})
                return rid
            self.api.submit = draft_submit
        result = ActionExecutor(self.api, Budget(max_writes=1, max_queries=2, timeout_s=5,
                                                 base_delay_s=0)).execute(
            action, Grant(action.tenant, action.fingerprint(), time.monotonic() + 5, action.key),
            cancelled=lambda: self.host.get('cancel_requested', False))
        # Short monotonic execution grant follows the trusted host approval check.
        self.counts['submit_attempts'] += result.writes
        self.counts['reconcile_queries'] += result.queries
        self.events.append({'event': 'action_result', **asdict(result)})
        return dict(state=result.status, reason=result.reason, resource=result.resource_id or 0)


def final_checkpoint(verdict):
    return checkpoint(RevisionBudget(remaining=5), progressed=verdict == 'pass',
                      outcome_unknown=verdict == 'unknown', goal_verified=verdict == 'pass')
