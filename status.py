
import asyncio
import os
import sqlite3
from time import monotonic

import aiohttp

from database import count_channel_messages

from llm_client import (
    get_context_length,
    ModelNotLoadedError
)

from token_budget import (
    DEFAULT_CONTEXT_BUDGET,
    calculate_input_budget
)


PROJECT_VERSION = "v0.02"
STARTED_AT = monotonic()


def get_uptime() -> str:
    seconds = int(monotonic() - STARTED_AT)

    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{hours}h {minutes}m {seconds}s"


async def collect_status(channel_id: int) -> dict:
    model = os.getenv("LLM_MODEL", "")
    base_url = os.getenv("LLM_BASE_URL", "").rstrip("/")

    status = {
        "version": PROJECT_VERSION,
        "model": model or "Not configured",
        "api": "Unknown",
        "model_state": "Unknown",
        "context_length": None,
        "input_budget": None,
        "database": "Unknown",
        "stored_messages": None,
        "uptime": get_uptime()
    }

    if not model or not base_url:
        status["api"] = "Not configured"

    else:
        try:
            timeout = aiohttp.ClientTimeout(total=10)

            async with aiohttp.ClientSession(
                timeout=timeout
            ) as session:

                context_length = await get_context_length(
                    session,
                    base_url,
                    model
                )

            status["api"] = "Connected"
            status["model_state"] = "Loaded"
            status["context_length"] = context_length

            try:
                context_budget = int(
                    os.getenv(
                        "LLM_CONTEXT_BUDGET",
                        str(DEFAULT_CONTEXT_BUDGET)
                    )
                )

                status["input_budget"] = (
                    calculate_input_budget(
                        context_length,
                        context_budget
                    )
                )

            except ValueError:
                status["input_budget"] = (
                    "Invalid configuration"
                )

        except ModelNotLoadedError:
            status["api"] = "Connected"
            status["model_state"] = "Not loaded"

        except aiohttp.ClientResponseError as error:
            status["api"] = f"HTTP {error.status}"

        except (
            aiohttp.ClientError,
            asyncio.TimeoutError
        ):
            status["api"] = "Unavailable"

        except (KeyError, ValueError, TypeError):
            status["api"] = "Invalid response"

    try:
        status["stored_messages"] = (
            await asyncio.to_thread(
                count_channel_messages,
                channel_id
            )
        )

        status["database"] = "Connected"

    except (sqlite3.Error, OSError):
        status["database"] = "Unavailable"

    return status


if __name__ == "__main__":
    result = asyncio.run(collect_status(0))

    for key, value in result.items():
        print(f"{key}: {value}")
