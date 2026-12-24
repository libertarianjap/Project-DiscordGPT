
from collections import deque

from database import insert_exchange, load_recent_messages
from token_budget import (
    estimate_message_tokens,
    estimate_prompt_tokens
)


PAGE_SIZE = 32


class ContextBudgetError(ValueError):
    pass


def get_history(
    channel_id: int | None,
    system_prompt: str,
    user_message: str,
    input_budget: int
) -> list[dict]:

    base_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message}
    ]

    remaining = (
        input_budget
        - estimate_prompt_tokens(base_messages)
    )

    if remaining < 0:
        raise ContextBudgetError(
            "The current message exceeds the input budget."
        )

    if channel_id is None:
        return []

    history = deque()
    before_id = None

    while remaining > 0:
        rows = load_recent_messages(
            channel_id=channel_id,
            limit=PAGE_SIZE,
            before_id=before_id
        )

        if not rows:
            break

        if len(rows) % 2 != 0:
            raise ValueError(
                "Incomplete conversation exchange."
            )

        for index in range(len(rows) - 2, -1, -2):
            user_row = rows[index]
            assistant_row = rows[index + 1]

            if (
                user_row["role"] != "user"
                or assistant_row["role"] != "assistant"
            ):
                raise ValueError(
                    "Invalid conversation exchange."
                )

            user_entry = {
                "role": "user",
                "content": user_row["content"]
            }

            assistant_entry = {
                "role": "assistant",
                "content": assistant_row["content"]
            }

            exchange_tokens = (
                estimate_message_tokens(user_entry)
                + estimate_message_tokens(assistant_entry)
            )

            if exchange_tokens > remaining:
                return list(history)

            history.appendleft(assistant_entry)
            history.appendleft(user_entry)

            remaining -= exchange_tokens

        if len(rows) < PAGE_SIZE:
            break

        before_id = rows[0]["id"]

    return list(history)


def save_exchange(
    channel_id: int,
    user_id: int,
    username: str,
    user_message: str,
    assistant_message: str,
    model: str,
    assistant_id: int | None = None
) -> None:

    insert_exchange(
        channel_id=channel_id,
        user_id=user_id,
        username=username,
        user_message=user_message,
        assistant_message=assistant_message,
        model=model,
        assistant_id=assistant_id
    )
