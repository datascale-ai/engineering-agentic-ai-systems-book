"""Ch12 private proposal: deterministic transport faults, durable local effects.

No remote exactly-once guarantee. LocalTicketAPI is a method adapter, not HTTP.
Only trusted fixed code runs in run_fixed_job; cwd is not a security sandbox.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from contextlib import closing
from typing import Callable

VERSION = "ch12-proposal-v0.2"


@dataclass(frozen=True)
class Action:
    action_id: str
    tenant: str
    task_id: str
    key: str
    payload: dict
    tool_id: str = "ticket.create"
    tool_version: str = "1.0"
    registry_version: str = "ch11-v1"

    def __post_init__(self):
        for value in (self.action_id, self.tenant, self.task_id, self.key):
            if not isinstance(value, str) or not 1 <= len(value) <= 128:
                raise ValueError("identity must contain 1..128 characters")
        if (self.tool_id != "ticket.create" or self.tool_version != "1.0"
                or self.registry_version != "ch11-v1"):
            raise ValueError("unsupported local tool version")
        if (set(self.payload) != {"title"} or not isinstance(self.payload["title"], str)
                or not 1 <= len(self.payload["title"]) <= 200):
            raise ValueError("payload must contain one title of 1..200 characters")

    def fingerprint(self) -> str:
        data = [self.task_id, self.tool_id, self.tool_version, self.registry_version, self.payload]
        return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False,
                                        allow_nan=False, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Grant:
    """Trusted issuer output for teaching; never construct from model assertions."""
    tenant: str
    fingerprint: str
    expires_at: float
    action_key: str

    def permits(self, action: Action, now: float) -> bool:
        return (self.tenant == action.tenant and self.action_key == action.key
                and self.fingerprint == action.fingerprint() and now < self.expires_at)


@dataclass(frozen=True)
class Budget:
    max_writes: int = 3  # includes initial dispatch
    max_queries: int = 2
    timeout_s: float = 10.0
    base_delay_s: float = 0.01
    max_delay_s: float = 0.1

    def __post_init__(self):
        if self.max_writes < 1 or self.max_queries < 0 or self.timeout_s <= 0:
            raise ValueError("invalid budget")
        if self.base_delay_s < 0 or self.max_delay_s < 0:
            raise ValueError("negative delay")


@dataclass
class ActionResult:
    status: str
    resource_id: int | None
    writes: int
    queries: int
    reason: str
    events: list[dict] = field(default_factory=list)


class KeyConflict(Exception):
    pass


class NotSubmitted(Exception):
    """Adapter KNOWS dispatch did not start; not inferred from arbitrary IO errors."""


class AmbiguousTimeout(Exception):
    """Transport could not observe outcome; effect may already be committed."""


class TicketStore:
    def __init__(self, path: Path):
        self.path = path
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS tickets (
                  id INTEGER PRIMARY KEY AUTOINCREMENT, tenant TEXT NOT NULL,
                  task_id TEXT NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS operations (
                  tenant TEXT NOT NULL, key TEXT NOT NULL, fingerprint TEXT NOT NULL,
                  ticket_id INTEGER NOT NULL REFERENCES tickets(id),
                  PRIMARY KEY (tenant, key));
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def create(self, action: Action, key: str | None, fail_inside_transaction=False) -> int:
        # A connection per call permits independent writers; SQLite serializes them.
        db = self.connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            if key is not None:
                old = db.execute("SELECT fingerprint,ticket_id FROM operations WHERE tenant=? AND key=?",
                                 (action.tenant, key)).fetchone()
                if old:
                    if old[0] != action.fingerprint():
                        raise KeyConflict("same key, different intent")
                    db.commit()
                    return old[1]
            row = db.execute("INSERT INTO tickets(tenant,task_id,payload,status) VALUES(?,?,?,?)",
                             (action.tenant, action.task_id, json.dumps(action.payload, sort_keys=True), "open"))
            ticket_id = row.lastrowid
            if fail_inside_transaction:
                raise RuntimeError("injected failure before key record")
            if key is not None:
                db.execute("INSERT INTO operations VALUES(?,?,?,?)",
                           (action.tenant, key, action.fingerprint(), ticket_id))
            db.commit()
            return ticket_id
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def query(self, action: Action) -> tuple[str, int | None]:
        with closing(self.connect()) as db:
            row = db.execute("SELECT fingerprint,ticket_id FROM operations WHERE tenant=? AND key=?",
                             (action.tenant, action.key)).fetchone()
        if row is None:
            # Authoritative local store only. A stale remote 404 must NOT map here.
            return "not_committed", None
        if row[0] != action.fingerprint():
            raise KeyConflict("query intent mismatch")
        return "committed", row[1]


class LocalTicketAPI:
    """Scripted fault adapter. Unknown queries do not imply absence."""
    def __init__(self, store: TicketStore, faults=(), query_failures=0):
        self.store = store
        self.faults = list(faults)
        self.query_failures = query_failures
        self.service_receipts = 0

    def submit(self, action: Action, key: str | None) -> int:
        fault = self.faults.pop(0) if self.faults else "none"
        if fault == "before_send":
            raise NotSubmitted("dispatch never started")
        self.service_receipts += 1
        ticket_id = self.store.create(action, key, fault == "inside_transaction")
        if fault == "after_commit":
            raise AmbiguousTimeout("commit occurred, response lost")
        return ticket_id

    def query(self, action: Action) -> tuple[str, int | None]:
        if self.query_failures:
            self.query_failures -= 1
            return "unknown", None
        return self.store.query(action)


class ActionExecutor:
    def __init__(self, api: LocalTicketAPI, budget=Budget(), clock=time.monotonic,
                 wait=time.sleep, seed=12):
        self.api, self.budget, self.clock, self.wait = api, budget, clock, wait
        self.rng = random.Random(seed)

    def execute(self, action: Action, grant: Grant, cancelled: Callable[[], bool] = lambda: False):
        writes = queries = 0
        events = []
        deadline = self.clock() + self.budget.timeout_s
        status = "not_committed"

        def done(s, resource=None, reason=""):
            return ActionResult(s, resource, writes, queries, reason, events)

        def gate():
            if cancelled():
                return "cancel_requested"
            if not grant.permits(action, self.clock()):
                return "authorization_expired_or_mismatched"
            if self.clock() >= deadline:
                return "deadline_exhausted"
            return None

        while writes < self.budget.max_writes:
            reason = gate()
            if reason:
                return done(status, reason=reason)
            writes += 1
            events.append({"event": "dispatch", "attempt": writes, "key": action.key})
            try:
                resource = self.api.submit(action, action.key)
                return done("committed", resource, "commit_observed")
            except KeyConflict:
                return done("rejected", reason="idempotency_conflict")
            except NotSubmitted:
                status = "not_committed"
                events.append({"event": "not_submitted"})
            except AmbiguousTimeout:
                status = "unknown"
                events.append({"event": "timeout", "status": status})
                # Querying may remain authorized after cancel; no new side effects.
                while queries < self.budget.max_queries and self.clock() < deadline:
                    queries += 1
                    try:
                        status, resource = self.api.query(action)
                    except KeyConflict:
                        return done("rejected", reason="idempotency_conflict")
                    events.append({"event": "query", "status": status})
                    if status == "committed":
                        return done(status, resource, "commit_verified_after_timeout")
                    if status == "not_committed":
                        break
                if status == "unknown":
                    return done(status, reason="query_budget_or_deadline_exhausted")
            if writes < self.budget.max_writes:
                delay = self.rng.uniform(0, min(self.budget.max_delay_s,
                                               self.budget.base_delay_s * 2 ** (writes - 1)))
                if self.clock() + delay >= deadline:
                    return done(status, reason="retry_would_exceed_deadline")
                self.wait(delay)
        return done(status, reason="write_budget_exhausted")


def blind_retry(api: LocalTicketAPI, action: Action, max_writes=3) -> ActionResult:
    """Deliberately unsafe baseline: no idempotency key, no status query."""
    for n in range(1, max_writes + 1):
        try:
            return ActionResult("committed", api.submit(action, None), n, 0, "response_received")
        except (NotSubmitted, AmbiguousTimeout):
            pass
    return ActionResult("unknown", None, max_writes, 0, "budget_exhausted")


def export_snapshot(store: TicketStore, root: Path, name="tickets.json") -> Path:
    """Trusted, exclusively owned directory. Not a defense against symlink races."""
    root = root.resolve()
    if Path(name).name != name or name not in {"tickets.json"}:
        raise ValueError("export filename not allowed")
    target = root / name
    if target.is_symlink():
        raise ValueError("symlink destination rejected")
    with closing(store.connect()) as db:
        rows = db.execute("SELECT id,tenant,task_id,status FROM tickets ORDER BY id").fetchall()
    fd, temp_name = tempfile.mkstemp(prefix=".ch12-", dir=root)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False)
        os.replace(temp_name, target)
    finally:
        if Path(temp_name).exists():
            Path(temp_name).unlink()
    return target


def run_fixed_job(root: Path) -> dict:
    # Fixed program; no user code, shell, network dependency or arbitrary filenames.
    code = "import json,pathlib; p=pathlib.Path('tickets.json'); print(json.dumps({'ticket_rows':len(json.loads(p.read_text(encoding='utf-8')))}))"
    p = subprocess.run([sys.executable, "-I", "-c", code], cwd=root,
                       shell=False, capture_output=True, text=True, timeout=5, check=True)
    return json.loads(p.stdout)


def saga_reservation(db_path: Path, saga_id: str, compensation_fails=False) -> dict:
    """Teaching ledger: durable reservation and idempotent compensation.

    T2 is a known rejection BEFORE ticket creation; no uncertain T2 is erased.
    No coordinator crash-recovery implementation is claimed.
    """
    with closing(sqlite3.connect(db_path)) as db, db:
        db.executescript("""
          CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, units INTEGER, state TEXT);
          CREATE TABLE IF NOT EXISTS saga_log (id TEXT PRIMARY KEY, state TEXT, reason TEXT);
        """)
        db.execute("INSERT OR IGNORE INTO reservations VALUES(?,10,'reserved')", (saga_id,))
    # T1 committed. T2 local ticket policy rejection starts compensation C1.
    with closing(sqlite3.connect(db_path)) as db, db:
        prior = db.execute("SELECT state FROM reservations WHERE id=?", (saga_id,)).fetchone()[0]
        if prior == "released":
            return {"state": "compensated", "outstanding_units": 0, "reason": "already_released"}
        state = "manual_review" if compensation_fails else "compensated"
        if not compensation_fails:
            db.execute("UPDATE reservations SET state='released' WHERE id=? AND state='reserved'", (saga_id,))
        db.execute("INSERT OR REPLACE INTO saga_log VALUES(?,?,?)",
                   (saga_id, state, "C1_unavailable" if compensation_fails else "C1_release_committed"))
        units = db.execute("SELECT SUM(units) FROM reservations WHERE id=? AND state='reserved'", (saga_id,)).fetchone()[0] or 0
    return {"state": state, "outstanding_units": units,
            "reason": "C1_unavailable" if compensation_fails else "C1_release_committed"}
