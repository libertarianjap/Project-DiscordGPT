
import asyncio
import os
from time import perf_counter

import aiohttp
import discord
from dotenv import load_dotenv

from llm_client import generate_reply
from conversation import get_history, save_exchange
from log_manager import setup_logger, save_conversation_log


load_dotenv()
token = os.getenv("DISCORD_BOT_TOKEN")
test_user_id = os.getenv("DISCORD_TEST_USER_ID", "")

if not token:
    raise RuntimeError("DISCORD_BOT_TOKEN is not configured.")

if not test_user_id.isdecimal():
    raise RuntimeError("DISCORD_TEST_USER_ID is not configured correctly.")

logger = setup_logger()
inference_lock = asyncio.Lock()

intents = discord.Intents.default()

client = discord.Client(
    intents=intents,
    status=discord.Status.online,
    activity=discord.CustomActivity(
        name="Custom Status",
        state="from Project-DiscordGPT/v0.01"
    )
)


@client.event
async def on_ready():
    logger.info("Logged in as %s", client.user)


@client.event
async def on_message(message):
    if message.author.bot:
        return

    if message.author.id != int(test_user_id):
        return

    if client.user is None:
        return

    if message.guild is not None and client.user not in message.mentions:
        return

    prompt = message.content
    prompt = prompt.replace(f"<@{client.user.id}>", "")
    prompt = prompt.replace(f"<@!{client.user.id}>", "")
    prompt = prompt.strip()

    if not prompt:
        return

    logger.info("Received request from %s", message.author)

    async with inference_lock:
        try:
            async with message.channel.typing():
                history = get_history(message.channel.id)

                start = perf_counter()
                reply = await generate_reply(prompt, history)
                elapsed = perf_counter() - start

            if not isinstance(reply, str) or not reply.strip():
                raise ValueError("Empty or invalid LLM response.")

        except (
            aiohttp.ClientError,
            asyncio.TimeoutError,
            KeyError,
            IndexError,
            TypeError,
            ValueError
        ) as error:
            logger.error(
                "LLM request failed: %s",
                type(error).__name__
            )
            await message.channel.send(
                "AIとの通信中にエラーが発生しました。"
            )
            return

        for offset in range(0, len(reply), 1000):
            await message.channel.send(
                reply[offset:offset + 1000],
                allowed_mentions=discord.AllowedMentions.none()
            )

        save_exchange(message.channel.id, prompt, reply)

        if message.guild is None:
            channel_name = "Direct Message"
        else:
            channel_name = (
                f"{message.guild.name} / {message.channel}"
            )

        try:
            save_conversation_log(
                channel_id=message.channel.id,
                channel_name=channel_name,
                is_dm=message.guild is None,
                username=str(message.author),
                user_message=prompt,
                assistant_message=reply,
                model=os.environ["LLM_MODEL"],
                elapsed=elapsed
            )

        except OSError:
            logger.exception("Failed to save conversation log.")

        logger.info(
            "Response sent successfully. (%.2fs)",
            elapsed
        )


if __name__ == "__main__":
    logger.info("Starting Project-DiscordGPT")

    try:
        client.run(token)
    finally:
        logger.info("Project-DiscordGPT stopped.")
