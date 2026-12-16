"""
NOVA AI 2.0
File: backend/database.py

SQLite database management:
- Conversations and chat history
- Conversation archiving and restoration
- Smart memory CRUD
- Confirmed memory deletion actions
- Document storage
- Database statistics
- Safe database migrations
"""

import json
import sqlite3

from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

from backend.config import (
    DATABASE_PATH as CONFIG_DATABASE_PATH,
    DATABASE_TIMEOUT,
    logger,
)


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = Path(CONFIG_DATABASE_PATH).expanduser().resolve()
DATABASE_DIR = DATABASE_PATH.parent


# ============================================================
# CONNECTION MANAGEMENT
# ============================================================

def get_connection():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=DATABASE_TIMEOUT,
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")

    return conn


@contextmanager
def connection():
    conn = get_connection()

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def _columns(conn, table):
    return {
        row["name"]
        for row in conn.execute(
            f"PRAGMA table_info({table})"
        )
    }


def _add_column_if_missing(conn, table, column, declaration):
    if column not in _columns(conn, table):
        conn.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {declaration}"
        )


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


# ============================================================
# DATABASE INITIALIZATION AND MIGRATIONS
# ============================================================

def initialize_database():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    with connection() as conn:

        conn.execute("PRAGMA journal_mode = WAL")

        # Conversations
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT 'New Chat',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                archived INTEGER NOT NULL DEFAULT 0
            )
        """)

        _add_column_if_missing(
            conn,
            "conversations",
            "updated_at",
            "TEXT",
        )

        _add_column_if_missing(
            conn,
            "conversations",
            "archived",
            "INTEGER NOT NULL DEFAULT 0",
        )

        # Messages
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
        """)

        # Memories
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL DEFAULT 'general',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Documents
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                extracted_text TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
        """)

        _add_column_if_missing(
            conn,
            "documents",
            "stored_name",
            "TEXT NOT NULL DEFAULT ''",
        )

        # Pending memory actions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_memory_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_type TEXT NOT NULL,
                memory_ids TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Indexes
        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_messages_conversation
            ON messages(conversation_id, id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_documents_conversation
            ON documents(conversation_id, id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_memories_category
            ON memories(category)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_conversations_archived
            ON conversations(archived)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_pending_memory_actions
            ON pending_memory_actions(id)
        """)

    logger.info("NOVA database initialized: %s", DATABASE_PATH)

    return str(DATABASE_PATH)


# ============================================================
# CONVERSATIONS
# ============================================================

def create_conversation(title="New Chat"):
    title = (title or "New Chat").strip()[:200]

    with connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO conversations(title)
            VALUES (?)
            """,
            (title or "New Chat",),
        )

        return cur.lastrowid


def get_conversations(include_archived=False):
    query = """
        SELECT
            c.id,
            c.title,
            c.created_at,
            c.updated_at,
            c.archived,
            COUNT(m.id) AS message_count,
            (
                SELECT content
                FROM messages
                WHERE conversation_id = c.id
                ORDER BY id DESC
                LIMIT 1
            ) AS preview
        FROM conversations c
        LEFT JOIN messages m
            ON m.conversation_id = c.id
    """

    if not include_archived:
        query += " WHERE c.archived = 0"

    query += """
        GROUP BY c.id
        ORDER BY
            COALESCE(c.updated_at, c.created_at) DESC,
            c.id DESC
    """

    with connection() as conn:
        rows = conn.execute(query).fetchall()
        return [dict(row) for row in rows]


def get_all_conversations(include_archived=False):
    return get_conversations(include_archived=include_archived)


def get_conversation(conversation_id):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if not row:
            return None

        result = dict(row)

        messages = conn.execute(
            """
            SELECT id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,),
        ).fetchall()

        result["messages"] = [
            dict(item) for item in messages
        ]

        return result


def update_conversation_title(conversation_id, title):
    title = (title or "").strip()[:200]

    if not title:
        return False

    with connection() as conn:
        cur = conn.execute(
            """
            UPDATE conversations
            SET title = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (title, conversation_id),
        )

        return cur.rowcount > 0


def archive_conversation(conversation_id):
    with connection() as conn:
        cur = conn.execute(
            """
            UPDATE conversations
            SET archived = 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (conversation_id,),
        )

        return cur.rowcount > 0


def restore_conversation(conversation_id):
    with connection() as conn:
        cur = conn.execute(
            """
            UPDATE conversations
            SET archived = 0,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (conversation_id,),
        )

        return cur.rowcount > 0


def delete_conversation(conversation_id):
    with connection() as conn:
        cur = conn.execute(
            """
            DELETE FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        )

        return cur.rowcount > 0


# ============================================================
# MESSAGES
# ============================================================

def save_message(conversation_id, role, content, created_at=None):
    if not isinstance(content, str):
        raise ValueError("Message content must be text.")

    if not role:
        raise ValueError("Message role cannot be empty.")

    with connection() as conn:
        if created_at:
            cur = conn.execute(
                """
                INSERT INTO messages(
                    conversation_id,
                    role,
                    content,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (conversation_id, role, content, created_at),
            )
        else:
            cur = conn.execute(
                """
                INSERT INTO messages(
                    conversation_id,
                    role,
                    content
                )
                VALUES (?, ?, ?)
                """,
                (conversation_id, role, content),
            )

        conn.execute(
            """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (conversation_id,),
        )

        return cur.lastrowid


def add_message(conversation_id, role, content):
    return save_message(conversation_id, role, content)


def get_recent_messages(conversation_id, limit=20):
    limit = max(1, min(int(limit), 500))

    with connection() as conn:
        rows = conn.execute(
            """
            SELECT id, role, content, created_at
            FROM (
                SELECT id, role, content, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (conversation_id, limit),
        ).fetchall()

        return [dict(row) for row in rows]


def get_messages(conversation_id, limit=None):
    if limit is not None:
        return get_recent_messages(conversation_id, limit)

    with connection() as conn:
        rows = conn.execute(
            """
            SELECT id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def delete_last_assistant_message(conversation_id):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT id
            FROM messages
            WHERE conversation_id = ?
              AND role = 'assistant'
            ORDER BY id DESC
            LIMIT 1
            """,
            (conversation_id,),
        ).fetchone()

        if not row:
            return False

        cur = conn.execute(
            """
            DELETE FROM messages
            WHERE id = ?
            """,
            (row["id"],),
        )

        return cur.rowcount > 0


# ============================================================
# SMART MEMORY
# ============================================================



def create_memory(content, category="general"):
    content = (content or "").strip()
    category = (category or "general").strip().lower()

    if not content:
        raise ValueError("Memory cannot be empty.")

    now = _utc_now()

    with connection() as conn:
        columns = {
            row["name"]: row
            for row in conn.execute(
                "PRAGMA table_info(memories)"
            ).fetchall()
        }

        existing = conn.execute(
            """
            SELECT id FROM memories
            WHERE TRIM(content) = ?
            ORDER BY id ASC
            LIMIT 1
            """,
            (content,),
        ).fetchone()

        if existing:
            memory_id = existing["id"]
            updates = ["category = ?"]
            values = [category]

            if "updated_at" in columns:
                updates.append("updated_at = ?")
                values.append(now)

            values.append(memory_id)

            conn.execute(
                f"UPDATE memories SET {', '.join(updates)} WHERE id = ?",
                values,
            )
        else:
            insert_values = {
                "content": content,
                "category": category,
            }

            for timestamp_column in ("created_at", "updated_at"):
                if timestamp_column in columns:
                    insert_values[timestamp_column] = now

            names = list(insert_values)
            placeholders = ", ".join("?" for _ in names)

            cursor = conn.execute(
                f"""
                INSERT INTO memories ({", ".join(names)})
                VALUES ({placeholders})
                """,
                [insert_values[name] for name in names],
            )
            memory_id = cursor.lastrowid

    return memory_id


def insert_memory(content, category="general"):
    return create_memory(content, category)


def save_memory(content, category="general"):
    return create_memory(content, category)


def get_memory(memory_id):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT id, content, category, created_at, updated_at
            FROM memories
            WHERE id = ?
            """,
            (memory_id,),
        ).fetchone()

        return dict(row) if row else None


def get_all_memories(category=None):
    with connection() as conn:
        if category:
            rows = conn.execute(
                """
                SELECT id, content, category, created_at, updated_at
                FROM memories
                WHERE category = ?
                ORDER BY updated_at DESC, id DESC
                """,
                (category,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, content, category, created_at, updated_at
                FROM memories
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()

        return [dict(row) for row in rows]


def get_memories():
    return get_all_memories()


def update_memory(memory_id, content, category="general"):
    content = (content or "").strip()
    category = (category or "general").strip().lower()

    if not content:
        raise ValueError("Memory cannot be empty.")

    with connection() as conn:
        cur = conn.execute(
            """
            UPDATE memories
            SET content = ?,
                category = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (content, category, memory_id),
        )

        return cur.rowcount > 0


def delete_memory(memory_id):
    with connection() as conn:
        cur = conn.execute(
            """
            DELETE FROM memories
            WHERE id = ?
            """,
            (memory_id,),
        )

        return cur.rowcount > 0


def delete_memories(memory_ids):
    ids = []

    for value in memory_ids:
        try:
            number = int(value)
            if number > 0:
                ids.append(number)
        except (TypeError, ValueError):
            continue

    ids = list(dict.fromkeys(ids))

    if not ids:
        return 0

    placeholders = ",".join("?" for _ in ids)

    with connection() as conn:
        cur = conn.execute(
            f"""
            DELETE FROM memories
            WHERE id IN ({placeholders})
            """,
            ids,
        )

        return cur.rowcount


# ============================================================
# PENDING MEMORY DELETION ACTIONS
# ============================================================

def create_pending_memory_action(action_type, memory_ids):
    valid_actions = {
        "delete_one",
        "delete_multiple",
    }

    if action_type not in valid_actions:
        raise ValueError("Invalid memory action type.")

    if not isinstance(memory_ids, (list, tuple, set)):
        memory_ids = [memory_ids]

    ids = []

    for value in memory_ids:
        try:
            number = int(value)
            if number > 0:
                ids.append(number)
        except (TypeError, ValueError):
            continue

    ids = list(dict.fromkeys(ids))

    if not ids:
        raise ValueError("No valid memory IDs supplied.")

    with connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO pending_memory_actions(
                action_type,
                memory_ids
            )
            VALUES (?, ?)
            """,
            (
                action_type,
                json.dumps(ids),
            ),
        )

        return cur.lastrowid


def get_pending_memory_action(action_id):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT id, action_type, memory_ids, created_at
            FROM pending_memory_actions
            WHERE id = ?
            """,
            (action_id,),
        ).fetchone()

        if not row:
            return None

        result = dict(row)

        try:
            result["memory_ids"] = json.loads(
                result["memory_ids"]
            )
        except (TypeError, ValueError, json.JSONDecodeError):
            result["memory_ids"] = []

        return result


def delete_pending_memory_action(action_id):
    with connection() as conn:
        cur = conn.execute(
            """
            DELETE FROM pending_memory_actions
            WHERE id = ?
            """,
            (action_id,),
        )

        return cur.rowcount > 0


# ============================================================
# DOCUMENTS
# ============================================================

def insert_document(
    filename,
    file_type,
    extracted_text,
    conversation_id,
    stored_name="",
):
    with connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO documents(
                conversation_id,
                filename,
                file_type,
                extracted_text,
                stored_name
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                conversation_id,
                filename,
                file_type,
                extracted_text or "",
                stored_name or "",
            ),
        )

        return cur.lastrowid


def get_documents(conversation_id):
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                conversation_id,
                filename,
                file_type,
                stored_name,
                LENGTH(extracted_text) AS text_length,
                created_at
            FROM documents
            WHERE conversation_id = ?
            ORDER BY id DESC
            """,
            (conversation_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def get_document(document_id):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM documents
            WHERE id = ?
            """,
            (document_id,),
        ).fetchone()

        return dict(row) if row else None


def get_documents_by_ids(document_ids, conversation_id=None):
    ids = []

    for value in document_ids:
        try:
            number = int(value)
            if number > 0:
                ids.append(number)
        except (TypeError, ValueError):
            continue

    ids = list(dict.fromkeys(ids))

    if not ids:
        return []

    placeholders = ",".join("?" for _ in ids)

    query = (
        f"SELECT * FROM documents WHERE id IN ({placeholders})"
    )

    params = list(ids)

    if conversation_id is not None:
        query += " AND conversation_id = ?"
        params.append(conversation_id)

    with connection() as conn:
        rows = conn.execute(query, params).fetchall()

        found = {
            row["id"]: dict(row)
            for row in rows
        }

        return [
            found[item_id]
            for item_id in ids
            if item_id in found
        ]


def delete_document(document_id):
    with connection() as conn:
        cur = conn.execute(
            """
            DELETE FROM documents
            WHERE id = ?
            """,
            (document_id,),
        )

        return cur.rowcount > 0


# ============================================================
# DATABASE STATISTICS
# ============================================================

def get_database_stats():
    with connection() as conn:
        conversations = conn.execute(
            "SELECT COUNT(*) FROM conversations"
        ).fetchone()[0]

        active_conversations = conn.execute(
            """
            SELECT COUNT(*)
            FROM conversations
            WHERE archived = 0
            """
        ).fetchone()[0]

        archived_conversations = conn.execute(
            """
            SELECT COUNT(*)
            FROM conversations
            WHERE archived = 1
            """
        ).fetchone()[0]

        messages = conn.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]

        memories = conn.execute(
            "SELECT COUNT(*) FROM memories"
        ).fetchone()[0]

        documents = conn.execute(
            "SELECT COUNT(*) FROM documents"
        ).fetchone()[0]

        pending_actions = conn.execute(
            "SELECT COUNT(*) FROM pending_memory_actions"
        ).fetchone()[0]

        return {
            "conversation_count": conversations,
            "active_conversation_count": active_conversations,
            "archived_conversation_count": archived_conversations,
            "message_count": messages,
            "memory_count": memories,
            "document_count": documents,
            "pending_memory_action_count": pending_actions,
            "database": str(DATABASE_PATH),
        }


def get_database_statistics():
    return get_database_stats()


# ============================================================
# DATABASE INTEGRITY
# ============================================================

def check_database():
    with connection() as conn:
        result = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        return result[0]


# ============================================================
# COMPATIBILITY ALIASES
# ============================================================

def get_all_conversations_legacy():
    return get_conversations()


# ============================================================
# DIRECT EXECUTION
# ============================================================

if __name__ == "__main__":
    print("====================================")
    print("       NOVA DATABASE READY")
    print("====================================")

    print("Database:", initialize_database())
    print("Integrity:", check_database())
    print("Statistics:", get_database_stats())
