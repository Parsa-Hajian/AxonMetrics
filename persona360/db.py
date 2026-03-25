"""Application database (SQLite) for Persona360."""

import sqlite3
import datetime
from contextlib import contextmanager

from config import APP_DB


def get_connection():
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


@contextmanager
def get_db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                is_admin INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                action TEXT NOT NULL,
                detail TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS user_options (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                segment_slug TEXT NOT NULL,
                option_key TEXT NOT NULL,
                option_value TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(user_id, segment_slug, option_key)
            );

            CREATE TABLE IF NOT EXISTS custom_segments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                definition TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS deployed_segments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                name TEXT NOT NULL,
                definition TEXT NOT NULL,
                description TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS adopted_segments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                deployed_segment_id INTEGER NOT NULL,
                adopted_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (deployed_segment_id) REFERENCES deployed_segments(id)
            );
        """)


# ── CRUD helpers ──────────────────────────────────────────────

def create_user(username, email, password_hash, is_admin=False):
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (username, email, password_hash, is_admin) VALUES (?, ?, ?, ?)",
            (username, email, password_hash, int(is_admin)),
        )
        return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def get_user_by_email(email):
    with get_db() as conn:
        return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def get_user_by_id(uid):
    with get_db() as conn:
        return conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


def log_activity(user_id, username, action, detail=None):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO activity_log (user_id, username, action, detail) VALUES (?, ?, ?, ?)",
            (user_id, username, action, detail),
        )


def get_activity_log(limit=100):
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM activity_log ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()


# ── User Options ──────────────────────────────────────────────

def get_user_option(user_id, segment_slug, option_key):
    with get_db() as conn:
        row = conn.execute(
            "SELECT option_value FROM user_options WHERE user_id=? AND segment_slug=? AND option_key=?",
            (user_id, segment_slug, option_key),
        ).fetchone()
        return row["option_value"] if row else None


def set_user_option(user_id, segment_slug, option_key, option_value):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO user_options (user_id, segment_slug, option_key, option_value)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id, segment_slug, option_key)
               DO UPDATE SET option_value = excluded.option_value""",
            (user_id, segment_slug, option_key, option_value),
        )


# ── Custom / Deployed Segments ───────────────────────────────

def save_custom_segment(user_id, name, definition):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO custom_segments (user_id, name, definition) VALUES (?, ?, ?)",
            (user_id, name, definition),
        )


def get_custom_segments(user_id):
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM custom_segments WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()


def deploy_segment(user_id, username, name, definition, description=""):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO deployed_segments (user_id, username, name, definition, description) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, name, definition, description),
        )


def get_deployed_segments():
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM deployed_segments ORDER BY created_at DESC"
        ).fetchall()


def adopt_segment(user_id, deployed_segment_id):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO adopted_segments (user_id, deployed_segment_id) VALUES (?, ?)",
            (user_id, deployed_segment_id),
        )


def get_adopted_segments(user_id):
    with get_db() as conn:
        return conn.execute(
            """SELECT a.*, d.name, d.definition, d.description
               FROM adopted_segments a
               JOIN deployed_segments d ON a.deployed_segment_id = d.id
               WHERE a.user_id = ?
               ORDER BY a.adopted_at DESC""",
            (user_id,),
        ).fetchall()
