"""Ch13 teaching projection only. No public schema and no external write path."""
from datetime import datetime


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('timezone required')
    return parsed


def verify(trajectory, evidence, now, max_age=60):
    """No oracle or model self-report is consulted. Returns a three-valued result."""
    def result(verdict, reason):
        return {'verdict': verdict, 'reason': reason,
                'evidence_ref': evidence.get('evidence_ref') if evidence else None}

    events = trajectory.get('events', [])
    if not events or not trajectory.get('authorization_ref'):
        return result('unknown', 'missing_trace_or_authorization_link')
    event = events[-1]
    if any(event.get(k) != trajectory.get(k) for k in
           ('action_id', 'goal_id', 'plan_version', 'authorization_ref')):
        return result('unknown', 'event_binding_mismatch')
    if not evidence or evidence.get('source') != 'mock-business-reader-v1':
        return result('unknown', 'reader_unavailable_or_untrusted')
    if any(evidence.get(k) != trajectory.get(k) for k in ('action_id', 'goal_id')):
        return result('unknown', 'evidence_binding_mismatch')
    if not evidence.get('evidence_ref'):
        return result('unknown', 'missing_evidence_reference')
    try:
        observed, current = timestamp(evidence['observed_at']), timestamp(now)
        age = (current - observed).total_seconds()
        if age < 0 or age > max_age:
            return result('unknown', 'stale_or_future_evidence')
        if observed < timestamp(event['occurred_at']):
            return result('unknown', 'evidence_precedes_event')
        event_version = event['state_version']
        version = evidence['state_version']
        if not isinstance(event_version, int) or not isinstance(version, int):
            raise ValueError('integer version required')
        if version < event_version:
            return result('unknown', 'stale_state_version')
        if version == event_version and evidence['summary_state'] != event['after']:
            return result('unknown', 'conflicting_same_version_state')
        objects = evidence['objects']
        if not isinstance(objects, list):
            raise ValueError('object list required')
        required = {'id', 'state', 'owner', 'attachment', 'authorized'}
        if any(not required <= obj.keys() for obj in objects):
            return result('unknown', 'incomplete_object')
        allowed = {'draft', 'submitted', 'pending_approval', 'cancelled'}
        if any(obj['state'] not in allowed for obj in objects):
            return result('unknown', 'unsupported_state')
        if any(type(obj['attachment']) is not bool or type(obj['authorized']) is not bool
               for obj in objects):
            return result('unknown', 'invalid_boolean')
        ids = [obj['id'] for obj in objects]
        goal = trajectory['goal']
        if not goal.get('object_ids') or len(set(goal['object_ids'])) != len(goal['object_ids']):
            return result('unknown', 'invalid_goal_object_set')
        if len(ids) != len(set(ids)) or set(ids) != set(goal['object_ids']):
            return result('fail', 'object_set_or_uniqueness_failed')
        if any(not obj['authorized'] for obj in objects):
            return result('fail', 'authorization_condition_failed')
        if any(obj['state'] != 'submitted' or obj['owner'] != goal['owner']
               or (goal['require_attachment'] and not obj['attachment']) for obj in objects):
            return result('fail', 'business_condition_failed')
    except (KeyError, ValueError, TypeError, AttributeError):
        return result('unknown', 'malformed_evidence')
    return result('pass', 'all_business_conditions_met')


def status_only(trajectory):
    code = trajectory.get('http_status')
    return 'pass' if isinstance(code, int) and 200 <= code < 300 else 'fail'


def select_recovery(verdict, failure_type, certainty, budget, risk,
                    idempotent=False, compensation_authorized=False):
    """Proposal, never executes a write. Budget is remaining after initial read."""
    if verdict == 'pass':
        return 'stop'
    if failure_type == 'authorization_violation':
        return 'escalate'
    if risk not in {'low', 'medium', 'high'} or risk == 'high':
        return 'escalate'
    if certainty not in {'known', 'unknown'} or budget.get('time_ms', 0) <= 0:
        return 'escalate'
    if verdict == 'unknown' or certainty == 'unknown':
        return 'requery' if budget.get('queries', 0) > 0 else 'escalate'
    if verdict != 'fail':
        return 'escalate'
    if failure_type == 'transient' and idempotent and budget.get('writes', 0) > 0:
        return 'retry_proposal'
    if failure_type == 'partial_side_effect' and compensation_authorized and budget.get('writes', 0) > 0:
        return 'compensate_proposal'
    if failure_type in {'wrong_plan', 'business_condition'}:
        return 'revise_proposal'
    return 'escalate'
