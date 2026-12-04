import { randomBytes } from 'node:crypto';

export function installQueue(db) {
  db.exec(`CREATE TABLE IF NOT EXISTS mail_jobs (
    id INTEGER PRIMARY KEY, event_key TEXT UNIQUE NOT NULL, recipient TEXT NOT NULL,
    subject TEXT NOT NULL, message TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending'
      CHECK(state IN ('pending','running','sent','failed')),
    attempts INTEGER NOT NULL DEFAULT 0, available_at INTEGER NOT NULL,
    lease_until INTEGER, lease_token TEXT, last_error TEXT,
    created_at INTEGER NOT NULL, sent_at INTEGER);
    CREATE TABLE IF NOT EXISTS demo_mailbox (
      job_id INTEGER PRIMARY KEY REFERENCES mail_jobs(id), recipient TEXT NOT NULL,
      subject TEXT NOT NULL, message TEXT NOT NULL, delivered_at INTEGER NOT NULL);
    CREATE INDEX IF NOT EXISTS mail_ready ON mail_jobs(state, available_at);`);
}

// Call inside the transaction that changes the business record (transactional outbox).
export function enqueue(db, eventKey, recipient, subject, message, now = Date.now()) {
  db.prepare(`INSERT INTO mail_jobs(event_key,recipient,subject,message,available_at,created_at)
    VALUES(?,?,?,?,?,?) ON CONFLICT(event_key) DO NOTHING`).run(eventKey,recipient,subject,message,now,now);
}

export function createWorker(store, { now = Date.now, leaseMs = 30000 } = {}) {
  const { db, transaction } = store;
  installQueue(db);
  function claim() {
    return transaction(() => {
      const time = now();
      db.prepare(`UPDATE mail_jobs SET state=CASE WHEN attempts>=3 THEN 'failed' ELSE 'pending' END,
        available_at=?, lease_token=NULL, lease_until=NULL, last_error='Lease expirada: tarefa recuperada'
        WHERE state='running' AND lease_until<=?`).run(time,time);
      const job = db.prepare("SELECT * FROM mail_jobs WHERE state='pending' AND available_at<=? AND attempts<3 ORDER BY id LIMIT 1").get(time);
      if (!job) return null;
      const lease = randomBytes(16).toString('hex');
      db.prepare("UPDATE mail_jobs SET state='running', attempts=attempts+1, lease_token=?, lease_until=? WHERE id=?").run(lease,time+leaseMs,job.id);
      return {...job, attempts:job.attempts+1, lease_token:lease};
    });
  }
  function complete(job) {
    return transaction(() => {
      const current = db.prepare("SELECT * FROM mail_jobs WHERE id=? AND state='running' AND lease_token=? AND lease_until>?").get(job.id,job.lease_token,now());
      if (!current) return false; // A stale worker must never commit a recovered task.
      db.prepare(`INSERT INTO demo_mailbox(job_id,recipient,subject,message,delivered_at)
        VALUES(?,?,?,?,?) ON CONFLICT(job_id) DO NOTHING`).run(current.id,current.recipient,current.subject,current.message,now());
      db.prepare("UPDATE mail_jobs SET state='sent',sent_at=?,lease_token=NULL,lease_until=NULL,last_error=NULL WHERE id=?").run(now(),job.id);
      return true;
    });
  }
  function reject(job, reason = 'Falha simulada do transporte local') {
    return db.prepare(`UPDATE mail_jobs SET state=CASE WHEN attempts>=3 THEN 'failed' ELSE 'pending' END,
      available_at=?,lease_token=NULL,lease_until=NULL,last_error=?
      WHERE id=? AND state='running' AND lease_token=? AND lease_until>?`).run(
        now()+1000*2**job.attempts,String(reason).slice(0,200),job.id,job.lease_token,now()).changes;
  }
  function runOnce({ simulateFailure = false } = {}) {
    const job = claim();
    if (!job) return null;
    if (simulateFailure) reject(job); else complete(job);
    return {id:job.id, state:db.prepare('SELECT state FROM mail_jobs WHERE id=?').get(job.id).state};
  }
  return { claim, complete, reject, runOnce };
}
