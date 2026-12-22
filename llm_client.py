
import asyncio
import os

import aiohttp
from dotenv import load_dotenv


load_dotenv()


async def generate_reply(
    message: str,
    history: list | None = None
) -> str:
    base_url = os.environ["LLM_BASE_URL"]
    model = os.environ["LLM_MODEL"]

    payload = {
    "model": model,
    "messages": [
        *(history or []),
        {
            "role": "user",
            "content": message,
        }
    ],
}

    timeout = aiohttp.ClientTimeout(total=120)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(
            f"{base_url}/chat/completions",
            json=payload,
        ) as response:
            response.raise_for_status()
            data = await response.json()

    return data["choices"][0]["message"]["content"]


if __name__ == "__main__":
    reply = asyncio.run(
        generate_reply("日本語で簡単に自己紹介してください。")
    )
    print(reply)
