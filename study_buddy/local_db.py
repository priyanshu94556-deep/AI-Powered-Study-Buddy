"""
Local fallback database (SQLite).

Used automatically when Firebase secrets are not configured, so the
app, including Login / Sign Up, Tasks, Notes, Study Plan, History
and Analytics, works immediately after unzipping. As soon as Firebase
secrets are added (see README), Firebase Auth + Firestore are used
instead and this file is not touched.
"""

import hashlib
import os
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

DEMO_EMAIL = "demo@studybuddy.local"
DEMO_PASSWORD = "study123"


def _db_path() -> Path:
    override = os.getenv("STUDY_BUDDY_DB", "").strip()
    if override:
        return Path(override)
    return Path(__file__).resolve().parent.parent / "study_buddy.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 200_000
    ).hex()


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def ensure_db() -> None:
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uid TEXT NOT NULL, title TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                due_date TEXT DEFAULT '', completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uid TEXT NOT NULL, title TEXT NOT NULL, content TEXT NOT NULL,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uid TEXT NOT NULL, subject TEXT NOT NULL, task TEXT NOT NULL,
                duration_min INTEGER NOT NULL DEFAULT 60, date TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uid TEXT NOT NULL, type TEXT NOT NULL, input TEXT NOT NULL,
                result TEXT NOT NULL, timestamp TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS quiz_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uid TEXT NOT NULL, topic TEXT NOT NULL, score INTEGER NOT NULL,
                total INTEGER NOT NULL, pct INTEGER NOT NULL,
                q_type TEXT NOT NULL DEFAULT 'mcq', timestamp TEXT NOT NULL
            );
            """
        )
        row = conn.execute(
            "SELECT id FROM users WHERE email = ?", (DEMO_EMAIL,)
        ).fetchone()
        if row is None:
            salt = secrets.token_hex(16)
            conn.execute(
                "INSERT INTO users (email, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
                (DEMO_EMAIL, _hash(DEMO_PASSWORD, salt), salt, _now()),
            )


# --- Auth -------------------------------------------------------------------

def create_user(email: str, password: str) -> dict:
    ensure_db()
    salt = secrets.token_hex(16)
    try:
        with _connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (email, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
                (email, _hash(password, salt), salt, _now()),
            )
            uid = str(cur.lastrowid)
    except sqlite3.IntegrityError:
        raise RuntimeError("An account with this email already exists. Please sign in instead.")
    return {"uid": uid, "email": email}


def verify_user(email: str, password: str) -> dict:
    ensure_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if row is None or _hash(password, row["salt"]) != row["password_hash"]:
        raise RuntimeError("Incorrect email or password. Please try again.")
    return {"uid": str(row["id"]), "email": row["email"]}


# --- Generic helpers ----------------------------------------------------------

def _rows(query: str, params: tuple) -> list:
    ensure_db()
    with _connect() as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]


def _execute(query: str, params: tuple) -> None:
    ensure_db()
    with _connect() as conn:
        conn.execute(query, params)


def _parse_dt(value):
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return value
