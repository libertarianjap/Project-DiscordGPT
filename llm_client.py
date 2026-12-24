
import asyncio
import logging
import os
from pathlib import Path

import aiohttp
from dotenv import load_dotenv

from conversation import get_history
from token_budget import (
    DEFAULT_CONTEXT_BUDGET,
    MAX_REPLY_TOKENS,
    calculate_input_budget,
    estimate_prompt_tokens
)


class ModelNotLoadedError(RuntimeError):
    pass

load_dotenv()

SYSTEM_PROMPT_PATH = (
    Path(__file__).resolve().parent
    / "prompts"
    / "system.txt"
)


def load_system_prompt() -> str:
    prompt = SYSTEM_PROMPT_PATH.read_text(
        encoding="utf-8-sig"
    ).strip()

    if not prompt:
        raise ValueError("System prompt is empty.")

    return prompt


async def get_context_length(
    session: aiohttp.ClientSession,
    base_url: str,
    model: str
) -> int:

    native_url = (
        base_url.removesuffix("/v1")
        + "/api/v1/models"
    )

    async with session.get(
        native_url,
        timeout=aiohttp.ClientTimeout(total=10)
    ) as response:
        response.raise_for_status()
        data = await response.json()

    for item in data["models"]:
        if item["type"] != "llm":
            continue

        for instance in item["loaded_instances"]:
            if instance["id"] == model:
                return int(
                    instance["config"]["context_length"]
                )

    raise ModelNotLoadedError(
        f"Model is not loaded: {model}"
    )


async def generate_reply(
    message: str,
    channel_id: int | None = None,
    logger: logging.Logger | None = None
) -> str:

    base_url = os.environ["LLM_BASE_URL"].rstrip("/")
    model = os.environ["LLM_MODEL"]

    context_budget = int(
        os.getenv(
            "LLM_CONTEXT_BUDGET",
            str(DEFAULT_CONTEXT_BUDGET)
        )
    )

    system_prompt = load_system_prompt()
    system_prompt += f"\n\n現在使用している基盤モデル: {model}"

    timeout = aiohttp.ClientTimeout(total=120)

    async with aiohttp.ClientSession(
        timeout=timeout
    ) as session:

        context_length = await get_context_length(
            session,
            base_url,
            model
        )

        input_budget = calculate_input_budget(
            context_length,
            context_budget
        )

        history = await asyncio.to_thread(
            get_history,
            channel_id,
            system_prompt,
            message,
            input_budget
        )

        messages = [
            {
                "role": "system",
                "content": system_prompt
            },
            *history,
            {
                "role": "user",
                "content": message
            }
        ]

        estimated_tokens = await asyncio.to_thread(
            estimate_prompt_tokens,
            messages
        )

        if logger is not None:
            logger.info(
                "Context: model=%s, capacity=%s, "
                "budget=%s, estimated=%s, "
                "history=%s messages",
                model,
                context_length,
                input_budget,
                estimated_tokens,
                len(history)
            )

        payload = {
            "model": model,
            "reasoning_effort": "none",
            "max_tokens": MAX_REPLY_TOKENS,
            "messages": messages
        }

        async with session.post(
            f"{base_url}/chat/completions",
            json=payload
        ) as response:
            response.raise_for_status()
            data = await response.json()

    usage = data.get("usage") or {}

    if logger is not None:
        logger.info(
            "Token usage: prompt=%s, completion=%s, total=%s",
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            usage.get("total_tokens")
        )

    return data["choices"][0]["message"]["content"]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    reply = asyncio.run(
        generate_reply(
            "自分の名前と役割を教えて。",
            logger=logging.getLogger(__name__)
        )
    )

    print(reply)
