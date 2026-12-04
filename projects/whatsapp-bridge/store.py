"""Transactional outbox and minimal webhook receipts; no inbound message bodies."""
import hashlib
import json
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from client import DeliveryError, template_payload


class Store:
    def __init__(self, path, config):
        self.path, self.config = str(path), config
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS binding (id INTEGER PRIMARY KEY CHECK(id=1), scope TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS outbox (
                    id TEXT PRIMARY KEY, request_key TEXT UNIQUE NOT NULL, digest TEXT NOT NULL,
                    payload TEXT NOT NULL, consent_ref TEXT NOT NULL,
                    state TEXT NOT NULL DEFAULT 'queued', attempts INTEGER NOT NULL DEFAULT 0,
                    available REAL NOT NULL DEFAULT 0, started REAL, provider_id TEXT UNIQUE,
                    error TEXT, created REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    event_key TEXT PRIMARY KEY, kind TEXT NOT NULL, message_id TEXT NOT NULL,
                    status TEXT, stamp INTEGER NOT NULL, correlation TEXT, error_code TEXT
                );
            """)
            scope = f"{config.mode}:{config.waba_id}:{config.phone_id}"
            db.execute("INSERT OR IGNORE INTO binding VALUES (1, ?)", (scope,))
            if db.execute("SELECT scope FROM binding").fetchone()[0] != scope:
                raise ValueError("Database belongs to another mode/account; choose a separate database")

    @contextmanager
    def db(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def enqueue(self, key, recipient, template, language, consent_ref):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key):
            raise ValueError("Request key must be an opaque ID, 1-80 letters/digits/_/-")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", consent_ref):
            raise ValueError("Consent reference must be an opaque record ID")
        if self.config.mode == "live" and recipient not in self.config.recipients:
            raise ValueError("Recipient is not allowlisted")
        task_id = str(uuid.uuid4())
        payload = template_payload(recipient, template, language, task_id)
        identity = [recipient, template, language, consent_ref]
        digest = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("SELECT id,digest FROM outbox WHERE request_key=?", (key,)).fetchone()
            if previous:
                if previous["digest"] != digest:
                    raise ValueError("Idempotency conflict: request key has different content")
                return previous["id"]
            db.execute("INSERT INTO outbox(id,request_key,digest,payload,consent_ref,created) VALUES (?,?,?,?,?,?)",
                       (task_id, key, digest, json.dumps(payload), consent_ref, time.time()))
        return task_id

    @staticmethod
    def reconcile(db, task_id):
        row = db.execute("SELECT * FROM outbox WHERE id=?", (task_id,)).fetchone()
        if not row:
            return
        events = db.execute("SELECT * FROM events WHERE kind='status' AND (correlation=? OR message_id=?)",
                            (task_id, row["provider_id"])).fetchall()
        if not events:
            return
        ids = {e["message_id"] for e in events}
        if len(ids) != 1 or (row["provider_id"] and row["provider_id"] not in ids):
            db.execute("UPDATE outbox SET state='uncertain',error='correlation_conflict' WHERE id=?", (task_id,))
            return
        # Delivery/read evidence is stronger than a delayed failure or sent receipt.
        order = {"sent": 1, "failed": 2, "delivered": 3, "read": 4}
        best = max(events, key=lambda e: (order[e["status"]], e["stamp"]))
        db.execute("UPDATE outbox SET state=?,provider_id=?,error=? WHERE id=?",
                   (best["status"], best["message_id"], best["error_code"], task_id))

    def run_once(self, client, allow_live=False, now=None):
        if self.config != client.config:
            raise ValueError("Client configuration does not match store")
        if self.config.mode == "live" and not allow_live:
            raise ValueError("Use --allow-live only after reviewing the queued recipient/template")
        now = time.time() if now is None else now
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            # A crashed worker might have sent the POST; do not blindly reclaim and send twice.
            db.execute("UPDATE outbox SET state='uncertain',error='interrupted_send' WHERE state='sending' AND started<?", (now - 60,))
            task = db.execute("SELECT * FROM outbox WHERE state IN ('queued','retry') AND available<=? ORDER BY created,id LIMIT 1", (now,)).fetchone()
            if not task:
                return None
            db.execute("UPDATE outbox SET state='sending',attempts=attempts+1,started=? WHERE id=?", (now, task["id"]))
        try:
            mid = client.send(json.loads(task["payload"]), allow_live=allow_live)
            state, error, available = "accepted", None, now
        except DeliveryError as exc:
            mid, state, error = None, exc.outcome, exc.code
            if state == "retry" and task["attempts"] + 1 >= 3:
                state = "failed"
            available = now + 60 * 2 ** task["attempts"]
        except Exception:
            # Unknown adapter failures must not release a potentially transmitted request.
            mid, state, error, available = None, "uncertain", "unexpected_adapter_failure", now
        with self.db() as db:
            db.execute("UPDATE outbox SET state=?,provider_id=COALESCE(provider_id,?),error=?,available=? WHERE id=? AND state='sending'",
                       (state, mid, error, available, task["id"]))
            self.reconcile(db, task["id"])
        return self.get(task["id"])

    def ingest(self, records):
        added = 0
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            for record in records:
                added += db.execute("INSERT OR IGNORE INTO events VALUES (?,?,?,?,?,?,?)", record).rowcount
                if record[1] == "status":
                    rows = db.execute("SELECT id FROM outbox WHERE id=? OR provider_id=?", (record[5], record[2])).fetchall()
                    for row in rows:
                        self.reconcile(db, row["id"])
        return added

    def get(self, task_id):
        with self.db() as db:
            row = db.execute("SELECT * FROM outbox WHERE id=?", (task_id,)).fetchone()
            return dict(row) if row else None

    def overview(self):
        with self.db() as db:
            counts = dict(db.execute("SELECT state,COUNT(*) FROM outbox GROUP BY state").fetchall())
            tasks = [dict(r) for r in db.execute("SELECT id,state,attempts,error FROM outbox ORDER BY created DESC LIMIT 30")]
            events = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            inbound = db.execute("SELECT COUNT(*) FROM events WHERE kind='inbound'").fetchone()[0]
        return {"mode": self.config.mode, "counts": counts, "events": events, "inbound": inbound, "tasks": tasks}
