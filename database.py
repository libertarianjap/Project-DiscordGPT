
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"
DB_PATH = DATA_DIR / "conversations.sqlite3"


@contextmanager
def connect_database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    with connect_database() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                channel_id TEXT NOT NULL,
                author_id TEXT,
                author_name TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                model TEXT,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_channel
            ON messages (channel_id, id)
        """)


def insert_exchange(
    channel_id: int,
    user_id: int,
    username: str,
    user_message: str,
    assistant_message: str,
    model: str,
    assistant_id: int | None = None
) -> None:

    created_at = datetime.now(timezone.utc).isoformat()

    with connect_database() as connection:
        connection.executemany("""
            INSERT INTO messages (
                channel_id,
                author_id,
                author_name,
                role,
                content,
                model,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                str(channel_id),
                str(user_id),
                username,
                "user",
                user_message,
                None,
                created_at
            ),
            (
                str(channel_id),
                str(assistant_id)
                    if assistant_id is not None else None,
                "Halluc1nate",
                "assistant",
                assistant_message,
                model,
                created_at
            )
        ])


def load_recent_messages(
    channel_id: int,
    limit: int,
    before_id: int | None = None
) -> list[dict]:

    if limit <= 0:
        raise ValueError("limit must be positive.")

    query = """
        SELECT *
        FROM messages
        WHERE channel_id = ?
    """

    parameters = [str(channel_id)]

    if before_id is not None:
        query += " AND id < ?"
        parameters.append(before_id)

    query += " ORDER BY id DESC LIMIT ?"
    parameters.append(limit)

    with connect_database() as connection:
        rows = connection.execute(
            query,
            parameters
        ).fetchall()

    return [dict(row) for row in reversed(rows)]


def delete_channel_history(channel_id: int) -> int:
    with connect_database() as connection:
        cursor = connection.execute(
            "DELETE FROM messages WHERE channel_id = ?",
            (str(channel_id),)
        )

        return cursor.rowcount


def delete_latest_exchange(channel_id: int) -> int:
    with connect_database() as connection:
        connection.execute("BEGIN IMMEDIATE")

        rows = connection.execute("""
            SELECT id, role
            FROM messages
            WHERE channel_id = ?
            ORDER BY id DESC
            LIMIT 2
        """, (str(channel_id),)).fetchall()

        if not rows:
            return 0

        if (
            len(rows) != 2
            or rows[0]["role"] != "assistant"
            or rows[1]["role"] != "user"
        ):
            raise ValueError(
                "Invalid conversation exchange."
            )

        cursor = connection.execute("""
            DELETE FROM messages
            WHERE channel_id = ?
            AND id IN (?, ?)
        """, (
            str(channel_id),
            rows[0]["id"],
            rows[1]["id"]
        ))

        return cursor.rowcount

def count_channel_messages(channel_id: int) -> int:
    with connect_database() as connection:
        row = connection.execute("""
            SELECT COUNT(*) AS count
            FROM messages
            WHERE channel_id = ?
        """, (str(channel_id),)).fetchone()

        return row["count"]


if __name__ == "__main__":
    initialize_database()

    print("Database initialized successfully.")
    print(f"Database path: {DB_PATH}")

    with connect_database() as connection:
        columns = connection.execute(
            "PRAGMA table_info(messages)"
        ).fetchall()

        for column in columns:
            print(
                f"{column['name']}: {column['type']}"
            )
