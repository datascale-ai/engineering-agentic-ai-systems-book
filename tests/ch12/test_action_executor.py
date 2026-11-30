"""Business invariants checked through SQL and files, separate from executor output."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys

import pytest

ENTRY = Path(__file__).resolve().parents[2] / "examples/ch12/action_executor.py"
spec = importlib.util.spec_from_file_location("ch12_private_executor", ENTRY)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)


def action(key="k", tenant="t", payload=None):
    return m.Action("a", tenant, "task", key, payload or {"title": "original"})


def count(store):
    with store.connect() as db:
        return db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]


def execute(api, a, **kwargs):
    return m.ActionExecutor(api, m.Budget(base_delay_s=0), clock=lambda: 0).execute(
        a, m.Grant(a.tenant, a.fingerprint(), 100, a.key), **kwargs)


def test_timeout_after_commit_is_verified_without_duplicate(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    r = execute(m.LocalTicketAPI(store, ["after_commit"]), action())
    assert (r.status, r.writes, r.queries) == ("committed", 1, 1)
    assert count(store) == 1


def test_blind_baseline_really_produces_duplicate(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    r = m.blind_retry(m.LocalTicketAPI(store, ["after_commit"]), action())
    assert r.writes == 2
    assert count(store) == 2


def test_same_key_different_payload_rejected_even_after_lost_response(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    store.create(action(), "k")
    r = execute(m.LocalTicketAPI(store), action(payload={"title": "changed"}))
    assert r.status == "rejected"
    with pytest.raises(m.KeyConflict):
        store.query(action(payload={"title": "changed"}))
    assert count(store) == 1


def test_parallel_duplicate_and_restart_share_durable_key(tmp_path):
    path = tmp_path / "t.sqlite"
    store = m.TicketStore(path)
    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = list(pool.map(lambda _: store.create(action(), "k"), range(12)))
    reopened = m.TicketStore(path)
    assert len(set(ids + [reopened.create(action(), "k")])) == 1
    assert count(reopened) == 1


def test_key_scope_allows_distinct_tenants(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    store.create(action(tenant="t1"), "k")
    store.create(action(tenant="t2"), "k")
    assert count(store) == 2


def test_key_and_effect_roll_back_together(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    with pytest.raises(RuntimeError):
        store.create(action(), "k", fail_inside_transaction=True)
    assert count(store) == 0
    assert store.query(action())[0] == "not_committed"
    store.create(action(), "k")
    assert count(store) == 1


def test_unavailable_query_stays_unknown_and_does_not_replay(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    r = execute(m.LocalTicketAPI(store, ["after_commit"], query_failures=10), action())
    assert (r.status, r.writes, r.queries) == ("unknown", 1, 2)
    assert count(store) == 1  # observer knows more than the timed-out client


def test_pre_dispatch_failure_obeys_write_budget(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    r = execute(m.LocalTicketAPI(store, ["before_send"] * 10), action())
    assert (r.status, r.writes, r.queries) == ("not_committed", 3, 0)
    assert count(store) == 0


def test_authorization_binds_payload_and_tenant(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    original = action()
    modified = action(payload={"title": "other"})
    r = m.ActionExecutor(m.LocalTicketAPI(store), clock=lambda: 0).execute(
        modified, m.Grant("t", original.fingerprint(), 100, original.key))
    assert r.writes == 0
    assert count(store) == 0


def test_cancellation_before_dispatch_does_not_write(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    r = execute(m.LocalTicketAPI(store), action(), cancelled=lambda: True)
    assert r.writes == 0
    assert count(store) == 0


def test_cancel_after_commit_does_not_undo_effect(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    r = execute(m.LocalTicketAPI(store, ["after_commit"]), action(), cancelled=lambda: count(store) > 0)
    assert r.status == "committed"
    assert count(store) == 1


def test_deadline_stops_future_dispatch(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    now = [0.0]
    api = m.LocalTicketAPI(store, ["before_send"] * 10)
    def wait(_):
        now[0] += 100
    a = action()
    r = m.ActionExecutor(api, clock=lambda: now[0], wait=wait).execute(a, m.Grant("t", a.fingerprint(), 1000, a.key))
    assert (r.status, r.writes) == ("not_committed", 1)
    assert count(store) == 0


def test_compensation_failure_remains_visible_and_later_release_is_idempotent(tmp_path):
    path = tmp_path / "ledger.sqlite"
    fail = m.saga_reservation(path, "s", compensation_fails=True)
    assert (fail["state"], fail["outstanding_units"]) == ("manual_review", 10)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT state FROM saga_log").fetchone()[0] == "manual_review"
        assert db.execute("SELECT state FROM reservations").fetchone()[0] == "reserved"
    assert m.saga_reservation(path, "s")["outstanding_units"] == 0
    assert m.saga_reservation(path, "s")["outstanding_units"] == 0


def test_file_export_restricts_path_and_fixed_job_reads_snapshot(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    store.create(action(), "k")
    with pytest.raises(ValueError):
        m.export_snapshot(store, tmp_path, "../escape.json")
    path = m.export_snapshot(store, tmp_path)
    assert len(json.loads(path.read_text(encoding="utf-8"))) == 1
    assert m.run_fixed_job(tmp_path) == {"ticket_rows": 1}


@pytest.mark.parametrize("payload", [{"title": "x" * 201}, {"title": "ok", "command": "other"}])
def test_action_input_limits(payload):
    with pytest.raises(ValueError):
        action(payload=payload)


def test_query_can_recover_within_budget(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    r = execute(m.LocalTicketAPI(store, ["after_commit"], query_failures=1), action())
    assert (r.status, r.writes, r.queries) == ("committed", 1, 2)
    assert count(store) == 1


def test_identical_parameters_may_have_two_authorized_intents(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    first = store.create(action(key="one"), "one")
    second = store.create(action(key="two"), "two")
    assert first != second
    assert count(store) == 2


def test_lost_key_record_invalidates_duplicate_suppression(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    store.create(action(), "k")
    with store.connect() as db:
        db.execute("DELETE FROM operations")
    store.create(action(), "k")
    assert count(store) == 2


def test_paired_backup_preserves_key_and_effect(tmp_path):
    from contextlib import closing
    store = m.TicketStore(tmp_path / "origin.sqlite")
    original = store.create(action(), "k")
    with closing(store.connect()) as src, closing(sqlite3.connect(tmp_path / "copy.sqlite")) as dst:
        src.backup(dst)
    restored = m.TicketStore(tmp_path / "copy.sqlite")
    assert restored.create(action(), "k") == original
    assert count(restored) == 1


def test_expired_grant_stops_dispatch(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    a = action()
    r = m.ActionExecutor(m.LocalTicketAPI(store), clock=lambda: 10).execute(a, m.Grant("t", a.fingerprint(), 9, a.key))
    assert r.writes == 0
    assert count(store) == 0


def test_grant_cannot_be_reused_for_a_new_intent_key(tmp_path):
    store = m.TicketStore(tmp_path / "t.sqlite")
    original, other = action(key="approved"), action(key="another")
    grant = m.Grant(original.tenant, original.fingerprint(), 100, original.key)
    executor = m.ActionExecutor(m.LocalTicketAPI(store), clock=lambda: 0)
    assert executor.execute(original, grant).status == "committed"
    assert executor.execute(other, grant).writes == 0
    assert count(store) == 1
