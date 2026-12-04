import { DatabaseSync } from 'node:sqlite';
export { rooms, dates, today, fail } from './domain.js';
export function openStore(path) {
  const db = new DatabaseSync(path);
  db.exec(`PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000; PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS reservations (
      id TEXT PRIMARY KEY, room_id INTEGER NOT NULL CHECK(room_id BETWEEN 1 AND 3),
      check_in TEXT NOT NULL, check_out TEXT NOT NULL, guests INTEGER NOT NULL,
      name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL,
      total INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN ('pendente','confirmada','cancelada')),
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS blocks (
      id INTEGER PRIMARY KEY, room_id INTEGER NOT NULL CHECK(room_id BETWEEN 1 AND 3),
      check_in TEXT NOT NULL, check_out TEXT NOT NULL, reason TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS reservation_period ON reservations(room_id,check_in,check_out);
    CREATE INDEX IF NOT EXISTS block_period ON blocks(room_id,check_in,check_out);`);
  const conflict = (room, start, end, except = '') => Boolean(
    db.prepare("SELECT id FROM reservations WHERE room_id=? AND status IN ('pendente','confirmada') AND check_in < ? AND check_out > ? AND id != ? LIMIT 1").get(room,end,start,except) ||
    db.prepare('SELECT id FROM blocks WHERE room_id=? AND check_in < ? AND check_out > ? LIMIT 1').get(room,end,start));
  function transaction(fn) {
    db.exec('BEGIN IMMEDIATE');
    try { const result = fn(); db.exec('COMMIT'); return result; }
    catch(error) { db.exec('ROLLBACK'); throw error; }
  }
  return {db, conflict, transaction};
}

