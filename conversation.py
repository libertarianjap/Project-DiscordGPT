
from collections import deque


MAX_TURNS = 5
MAX_HISTORY_CHARS = 6000

conversations: dict[int, deque] = {}


def get_history(channel_id: int) -> list:
    history = list(conversations.get(channel_id, []))

    while sum(len(item["content"]) for item in history) > MAX_HISTORY_CHARS:
        history = history[2:]

    return history


def save_exchange(
    channel_id: int,
    user_message: str,
    assistant_message: str
) -> None:
    if channel_id not in conversations:
        conversations[channel_id] = deque(maxlen=MAX_TURNS * 2)

    conversations[channel_id].append(
        {"role": "user", "content": user_message}
    )

    conversations[channel_id].append(
        {"role": "assistant", "content": assistant_message}
    )
