
import logging
from datetime import datetime
from pathlib import Path
from textwrap import indent


LOG_DIR = Path(__file__).resolve().parent / "logs"
CONVERSATION_DIR = LOG_DIR / "conversations"


def setup_logger() -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    CONVERSATION_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("Project-DiscordGPT")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s"
        )

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        file_handler = logging.FileHandler(
            LOG_DIR / "system.log",
            encoding="utf-8"
        )
        file_handler.setFormatter(formatter)

        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

    return logger


def save_conversation_log(
    channel_id: int,
    channel_name: str,
    is_dm: bool,
    username: str,
    user_message: str,
    assistant_message: str,
    model: str,
    elapsed: float
) -> None:
    CONVERSATION_DIR.mkdir(parents=True, exist_ok=True)

    prefix = "dm" if is_dm else "channel"
    path = CONVERSATION_DIR / f"{prefix}-{channel_id}.log"

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with path.open("a", encoding="utf-8") as file:
        file.write(
            f"\n[{timestamp}] {channel_name}\n"
            f"{username}:\n"
            f"{indent(user_message, '    ')}\n\n"
            f"Halluc1nate:\n"
            f"{indent(assistant_message, '    ')}\n\n"
            f"Model: {model}\n"
            f"Response time: {elapsed:.2f}s\n"
            f"{'-' * 60}\n"
        )
