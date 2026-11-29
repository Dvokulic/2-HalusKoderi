"""SQLite storage for demo accounts and case history."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Storage:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL, role TEXT NOT NULL, lang TEXT NOT NULL,
                    patient_profile TEXT, first_name TEXT, last_name TEXT
                );
                CREATE TABLE IF NOT EXISTS login_sessions (
                    token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                    expires_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY, patient_id INTEGER NOT NULL REFERENCES users(id),
                    state TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    history_order INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id),
                    kind TEXT NOT NULL, payload TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS shares (
                    code TEXT PRIMARY KEY, session_id TEXT UNIQUE NOT NULL REFERENCES sessions(id),
                    expires_at INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS clinician_visits (
                    visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doctor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                    last_opened_at TEXT NOT NULL,
                    UNIQUE (doctor_id, session_id)
                );
                CREATE INDEX IF NOT EXISTS clinician_visits_recent
                    ON clinician_visits (doctor_id, visit_id DESC);
                CREATE TABLE IF NOT EXISTS findings (
                    id INTEGER PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id),
                    doctor_id INTEGER NOT NULL REFERENCES users(id), payload TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)
            with db:
                db.execute("BEGIN IMMEDIATE")
                columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
                if "patient_profile" not in columns:
                    db.execute("ALTER TABLE users ADD COLUMN patient_profile TEXT")
                if "first_name" not in columns:
                    db.execute("ALTER TABLE users ADD COLUMN first_name TEXT")
                if "last_name" not in columns:
                    db.execute("ALTER TABLE users ADD COLUMN last_name TEXT")
                columns = {row["name"] for row in db.execute("PRAGMA table_info(shares)")}
                if "expires_at" not in columns:
                    db.execute("ALTER TABLE shares ADD COLUMN expires_at INTEGER NOT NULL DEFAULT 0")
                columns = {row["name"] for row in db.execute("PRAGMA table_info(sessions)")}
                if "history_order" not in columns:
                    db.execute("ALTER TABLE sessions ADD COLUMN history_order INTEGER NOT NULL DEFAULT 0")
                db.execute("CREATE INDEX IF NOT EXISTS patient_history_order ON sessions (patient_id, history_order DESC)")
