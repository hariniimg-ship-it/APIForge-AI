"""
db.py
-----
Very small SQLite data-access layer used ONLY to store optional generation
history (so the "Recent Projects" panel in the UI has something to show).

The app works perfectly fine without a database at all -- if writing to
SQLite ever fails (e.g. read-only filesystem), we log it and move on instead
of breaking the main generation flow.
"""

import sqlite3
import os
import json
from datetime import datetime, timezone

from config import config


def get_connection():
    """Open a connection to the SQLite database, creating the folder if needed."""
    os.makedirs(os.path.dirname(config.DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the history table if it doesn't already exist. Safe to call every startup."""
    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_name TEXT NOT NULL,
                description TEXT NOT NULL,
                language TEXT NOT NULL,
                framework TEXT NOT NULL,
                database_type TEXT NOT NULL,
                auth_type TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_history_entry(project_name, description, language, framework, database_type, auth_type, result):
    """Insert one generation result into history. Returns the new row id, or None on failure."""
    try:
        conn = get_connection()
        cursor = conn.execute(
            """
            INSERT INTO history
                (project_name, description, language, framework, database_type, auth_type, result_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_name,
                description,
                language,
                framework,
                database_type,
                auth_type,
                json.dumps(result),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return new_id
    except Exception as error:
        print(f"[history] Failed to save history entry: {error}")
        return None


def get_recent_history(limit=10):
    """Return the most recent history entries (without the full heavy result payload)."""
    try:
        conn = get_connection()
        rows = conn.execute(
            """
            SELECT id, project_name, description, language, framework, database_type, auth_type, created_at
            FROM history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        conn.close()
        return [dict(row) for row in rows]
    except Exception as error:
        print(f"[history] Failed to fetch history: {error}")
        return []


def get_history_entry(entry_id):
    """Return one full history entry (including the generated result) by id."""
    try:
        conn = get_connection()
        row = conn.execute("SELECT * FROM history WHERE id = ?", (entry_id,)).fetchone()
        conn.close()
        if row is None:
            return None
        entry = dict(row)
        entry["result"] = json.loads(entry.pop("result_json"))
        return entry
    except Exception as error:
        print(f"[history] Failed to fetch history entry {entry_id}: {error}")
        return None


def delete_history_entry(entry_id):
    """Delete one history entry by id. Returns True if a row was removed."""
    try:
        conn = get_connection()
        cursor = conn.execute("DELETE FROM history WHERE id = ?", (entry_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted
    except Exception as error:
        print(f"[history] Failed to delete history entry {entry_id}: {error}")
        return False
