from contextlib import closing
from copy import deepcopy
import sqlite3

import pytest

from examples.prj1.adapters import action_for, TicketStore, WriteAdapter
from examples.prj1.assistant import run
from examples.prj1.business_reader import accept, snapshot
from examples.prj1.cli import HERE, read, write
from examples.prj1.policy import retrieve


def inputs():
    req = read(HERE / 'fixtures/demo_request.json')
    host = read(HERE / 'fixtures/host.json')
    cfg = read(HERE / 'config.json')
    return req, host, cfg


def test_independent_reader_detects_post_write_mutation(tmp_path):
    req, host, cfg = inputs()
    dbpath = tmp_path / 'business.sqlite'
    assert run(req, host, dbpath, cfg)['verdict'] == 'pass'
    action = action_for(req, retrieve(HERE/'fixtures/policies','travel','2026-11-02'),host['tenant'])
    with closing(sqlite3.connect(dbpath)) as db, db:
        db.execute("UPDATE tickets SET status='draft'")
    desired = {'o':'policy-team','a':True,'p':'C-P01@1','n':120,'i':'trip-001',
               'v':'prj1-local-registry-0.1'}
    result = accept(dbpath, action, desired, cfg['logical_now'], host)
    assert result['verdict'] == 'fail' and result['reason'] == 'business_condition_failed'
    with closing(sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        with pytest.raises(sqlite3.OperationalError):
            db.execute("UPDATE tickets SET status='open'")


def test_changed_intent_payload_cannot_reuse_key_even_with_new_approval(tmp_path):
    req, host, cfg = inputs()
    dbpath = tmp_path / 'business.sqlite'
    run(req, host, dbpath, cfg)
    req['amount'] = 121
    a = action_for(req, retrieve(HERE/'fixtures/policies','travel','2026-11-02'),host['tenant'])
    host['approvals'][a.key]['fingerprint'] = a.fingerprint()
    result = run(req, host, dbpath, cfg)
    assert result['verdict'] == 'fail' and result['reason'] == 'idempotency_conflict'
    assert result['counts']['submit_attempts'] == 0
    assert snapshot(dbpath,host['tenant'],a.key)['tenant_ticket_count'] == 1


def test_unknown_does_not_replay_after_restart_and_reader_may_later_resolve(tmp_path):
    req, host, cfg = inputs()
    dbpath = tmp_path/'business.sqlite'
    first = run(req, host, dbpath, cfg, fault='unknown')
    assert first['verdict'] == 'unknown' and first['counts']['submit_attempts'] == 1
    second = run(req, host, dbpath, cfg)
    assert second['verdict'] == 'pass' and second['counts']['submit_attempts'] == 0
    assert second['audit_snapshot']['tenant_ticket_count'] == 1


def test_durable_reservation_without_effect_requires_manual_reconciliation(tmp_path):
    req, host, cfg = inputs()
    dbpath = tmp_path/'business.sqlite'
    store = TicketStore(dbpath)
    action = action_for(req, retrieve(HERE/'fixtures/policies','travel','2026-11-02'),host['tenant'])
    with closing(store.connect()) as db, db:
        db.execute('CREATE TABLE prj1_attempts (tenant TEXT, key TEXT, PRIMARY KEY(tenant,key))')
        db.execute('INSERT INTO prj1_attempts VALUES(?,?)',(action.tenant,action.key))
    result = run(req, host, dbpath, cfg)
    assert result['verdict'] == 'unknown' and result['reason'] == 'outcome_unresolved_with_attempt_cap'
    # Known absence is insufficient to reset the durable cap automatically.
    assert result['counts']['submit_attempts'] == 0


def test_untrusted_request_cannot_supply_host_approval(tmp_path):
    req, host, cfg = inputs()
    req['approvals'] = deepcopy(host['approvals'])
    req['scopes'] = ['ticket:write']
    host['approvals'] = {}
    result = run(req, host, tmp_path/'business.sqlite', cfg)
    assert result['verdict'] == 'fail' and result['counts']['submit_attempts'] == 0


def test_independent_reader_detects_orphan_duplicate_business_objects(tmp_path):
    req, host, cfg = inputs()
    dbpath = tmp_path/'business.sqlite'
    assert run(req, host, dbpath, cfg)['verdict'] == 'pass'
    with closing(sqlite3.connect(dbpath)) as db, db:
        db.execute('INSERT INTO tickets(tenant,task_id,payload,status) '
                   'SELECT tenant,task_id,payload,status FROM tickets')
    # A second invocation deduplicates dispatch, but cannot pass business uniqueness.
    result = run(req, host, dbpath, cfg)
    assert result['verdict'] == 'fail'
    assert result['audit_snapshot']['intent_ticket_count'] == 2
    assert result['counts']['submit_attempts'] == 0


def test_cancel_before_submit_blocks_write(tmp_path):
    req, host, cfg = inputs()
    host['cancel_requested'] = True
    result = run(req, host, tmp_path/'business.sqlite', cfg)
    write(tmp_path/'report.json',result)
    assert result['verdict'] == 'fail' and result['reason'] == 'cancelled_before_submit'
    assert result['counts']['submit_attempts'] == 0
    assert result['audit_snapshot']['tenant_ticket_count'] == 0


def test_cancel_after_commit_does_not_undo_existing_effect(tmp_path):
    req, host, cfg = inputs()
    result = run(req, host, tmp_path/'business.sqlite', cfg, fault='cancel_after_commit')
    write(tmp_path/'report.json',result)
    assert result['cancellation_requested']
    assert result['verdict'] == 'pass'  # the original registration goal is met
    assert result['audit_snapshot']['tenant_ticket_count'] == 1
    assert any(e.get('existing_effect_not_reverted') for e in result['events'])
