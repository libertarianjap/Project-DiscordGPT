
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import database as db

from conversation import (
    ContextBudgetError,
    get_history
)

from token_budget import (
    estimate_message_tokens,
    estimate_prompt_tokens
)


class ConversationTests(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        root = Path(directory.name)

        for name, value in [
            ("DATA_DIR", root),
            ("DB_PATH", root / "test.sqlite3")
        ]:
            patcher = patch.object(db, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

        db.initialize_database()

        self.system_prompt = "You are Halluc1nate."
        self.user_message = "Hello."

        self.base_tokens = estimate_prompt_tokens([
            {
                "role": "system",
                "content": self.system_prompt
            },
            {
                "role": "user",
                "content": self.user_message
            }
        ])

    def seed_history(self, turns, channel_id=100):
        for index in range(turns):
            db.insert_exchange(
                channel_id=channel_id,
                user_id=123,
                username="TestUser",
                user_message=f"User message {index}",
                assistant_message=f"Assistant reply {index}",
                model="qwen3.5-9b"
            )

    def get_test_history(self, budget, channel_id=100):
        return get_history(
            channel_id=channel_id,
            system_prompt=self.system_prompt,
            user_message=self.user_message,
            input_budget=budget
        )

    def test_empty_history(self):
        history = self.get_test_history(6656)
        self.assertEqual(history, [])

    def test_multiple_pages(self):
        self.seed_history(45)

        history = self.get_test_history(6656)

        self.assertEqual(len(history), 90)
        self.assertEqual(
            history[0]["content"],
            "User message 0"
        )
        self.assertEqual(
            history[-1]["content"],
            "Assistant reply 44"
        )

    def test_channel_isolation(self):
        self.seed_history(3, channel_id=100)
        self.seed_history(10, channel_id=200)

        history = self.get_test_history(
            6656,
            channel_id=100
        )

        self.assertEqual(len(history), 6)

    def test_budget_limiting(self):
        self.seed_history(12)

        latest = db.load_recent_messages(
            channel_id=100,
            limit=14
        )

        budget = self.base_tokens + sum(
            estimate_message_tokens(message)
            for message in latest
        )

        history = self.get_test_history(budget)

        self.assertEqual(len(history), 14)
        self.assertEqual(
            history[0]["content"],
            "User message 5"
        )

        self.assertEqual(
            len(db.load_recent_messages(100, 100)),
            24
        )

    def test_oversized_input(self):
        with self.assertRaises(ContextBudgetError):
            self.get_test_history(
                self.base_tokens - 1
            )

    def test_delete_channel_history(self):
        self.seed_history(5, channel_id=100)
        self.seed_history(3, channel_id=200)

        self.assertEqual(
            db.delete_channel_history(100), 10
        )

        self.assertEqual(
            db.load_recent_messages(100, 100), []
        )

        self.assertEqual(
            len(db.load_recent_messages(200, 100)), 6
        )

        self.assertEqual(
            db.delete_channel_history(100), 0
        )

    def test_delete_latest_exchange(self):
        self.seed_history(3, channel_id=100)
        self.seed_history(2, channel_id=200)

        self.assertEqual(
            db.delete_latest_exchange(100), 2
        )

        history = db.load_recent_messages(100, 100)

        self.assertEqual(len(history), 4)
        self.assertEqual(
            history[-1]["content"],
            "Assistant reply 1"
        )

        self.assertEqual(
            len(db.load_recent_messages(200, 100)), 4
        )

        self.assertEqual(
            db.delete_latest_exchange(100), 2
        )
        self.assertEqual(
            db.delete_latest_exchange(100), 2
        )
        self.assertEqual(
            db.delete_latest_exchange(100), 0
        )

    def test_delete_incomplete_exchange(self):
        self.seed_history(1)

        with db.connect_database() as connection:
            connection.execute("""
                DELETE FROM messages
                WHERE channel_id = ?
                AND role = 'assistant'
            """, ("100",))

        with self.assertRaises(ValueError):
            db.delete_latest_exchange(100)

        self.assertEqual(
            len(db.load_recent_messages(100, 100)), 1
        )

    def test_count_channel_messages(self):
        self.assertEqual(db.count_channel_messages(100), 0)

        self.seed_history(5, channel_id=100)
        self.seed_history(3, channel_id=200)

        self.assertEqual(db.count_channel_messages(100), 10)
        self.assertEqual(db.count_channel_messages(200), 6)


if __name__ == "__main__":
    unittest.main()
