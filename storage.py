
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent / "messages.db"


def initialize_database():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                direction TEXT NOT NULL
                    CHECK(direction IN ('sent', 'received')),
                peer TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS approved_peers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                peer_name TEXT NOT NULL UNIQUE,
                fingerprint TEXT NOT NULL UNIQUE,
                address TEXT,
                approved_at TEXT NOT NULL
            )
        """)


def save_message(direction, peer, content):
    if direction not in ("sent", "received"):
        raise ValueError("Direction must be 'sent' or 'received'.")

    timestamp = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.execute(
            """INSERT INTO messages
               (direction, peer, content, created_at)
               VALUES (?, ?, ?, ?)""",
            (direction, peer, content, timestamp)
        )

        return cursor.lastrowid


def get_all_messages():
    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.execute(
            """SELECT id, direction, peer, content, created_at
               FROM messages ORDER BY id ASC"""
        )

        return cursor.fetchall()


def approve_peer(peer_name, fingerprint, address=None):
    timestamp = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """INSERT INTO approved_peers
               (peer_name, fingerprint, address, approved_at)
               VALUES (?, ?, ?, ?)""",
            (peer_name, fingerprint, address, timestamp)
        )


def is_fingerprint_approved(fingerprint):
    with sqlite3.connect(DB_PATH) as connection:
        result = connection.execute(
            """SELECT 1 FROM approved_peers
               WHERE fingerprint = ?""",
            (fingerprint,)
        ).fetchone()

        return result is not None


def get_approved_peers():
    with sqlite3.connect(DB_PATH) as connection:
        return connection.execute(
            """SELECT peer_name, fingerprint, address, approved_at
               FROM approved_peers ORDER BY id ASC"""
        ).fetchall()
