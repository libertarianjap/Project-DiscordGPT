
import asyncio
import os
import sqlite3
from time import perf_counter

import aiohttp
import discord
from discord import app_commands
from dotenv import load_dotenv

from llm_client import generate_reply
from conversation import ContextBudgetError, save_exchange
from database import (
    initialize_database,
    delete_channel_history,
    delete_latest_exchange
)
from status import PROJECT_VERSION
from log_manager import setup_logger, save_conversation_log
from commands import register_commands


load_dotenv()
token = os.getenv("DISCORD_BOT_TOKEN")
test_user_id = os.getenv("DISCORD_TEST_USER_ID", "")

if not token:
    raise RuntimeError("DISCORD_BOT_TOKEN is not configured.")

if not test_user_id.isdecimal():
    raise RuntimeError("DISCORD_TEST_USER_ID is not configured correctly.")

test_user_id = int(test_user_id)

logger = setup_logger()
inference_lock = asyncio.Lock()


class Halluc1nateClient(discord.Client):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        synced = await self.tree.sync()
        logger.info(
            "Synced %s application commands.",
            len(synced)
        )


intents = discord.Intents.default()

client = Halluc1nateClient(
    intents=intents,
    status=discord.Status.online,
    activity=discord.CustomActivity(
        name="Custom Status",
        state=f"from Project-DiscordGPT/{PROJECT_VERSION}"
    )
)


async def handle_chat(
    channel_id: int,
    channel_name: str,
    is_dm: bool,
    username: str,
    prompt: str,
    send
):
    logger.info("Received request from %s", username)


    async with inference_lock:

        try:
            start = perf_counter()

            reply = await generate_reply(
                message=prompt,
                channel_id=channel_id,
                logger=logger
            )

            elapsed = perf_counter() - start

            if not isinstance(reply, str) or not reply.strip():
                raise ValueError("Empty or invalid LLM response.")

        except ContextBudgetError:
            logger.warning("Input exceeds context budget.")

            await send(
                "メッセージが長すぎるため、短くして再送してください。"
            )
            return

        except sqlite3.Error:
            logger.exception(
                "Failed to load conversation history."
            )

            await send(
                "会話履歴の読み込みに失敗しました。"
            )
            return

        except (
            aiohttp.ClientError,
            asyncio.TimeoutError,
            KeyError,
            IndexError,
            TypeError,
            ValueError,
            OSError,
            RuntimeError
        ) as error:
            logger.error(
                "Chat request failed: %s",
                type(error).__name__
            )

            await send(
                "AIとの通信中にエラーが発生しました。"
            )
            return



        for offset in range(0, len(reply), 1000):
            await send(
                reply[offset:offset + 1000],
                allowed_mentions=discord.AllowedMentions.none()
            )

        history_saved = True

        try:
            await asyncio.to_thread(
                save_exchange,
                channel_id=channel_id,
                user_id=test_user_id,
                username=username,
                user_message=prompt,
                assistant_message=reply,
                model=os.environ["LLM_MODEL"],
                assistant_id=(
                    client.user.id
                    if client.user is not None else None
                )
            )

            logger.info(
                "Conversation history saved successfully."
            )

        except (sqlite3.Error, OSError):
            history_saved = False
            logger.exception(
                "Failed to save conversation history."
            )

        try:
            save_conversation_log(
                channel_id=channel_id,
                channel_name=channel_name,
                is_dm=is_dm,
                username=username,
                user_message=prompt,
                assistant_message=reply,
                model=os.environ["LLM_MODEL"],
                elapsed=elapsed
            )

        except OSError:
            logger.exception(
                "Failed to save conversation log."
            )

        logger.info(
            "Response sent successfully. (%.2fs)",
            elapsed
        )

        if not history_saved:
            await send(
                "今回の会話を記憶に保存できませんでした。"
            )


async def handle_forget(
    channel_id: int,
    scope: str
) -> int:

    async with inference_lock:
        try:
            if scope == "last":
                deleted = await asyncio.to_thread(
                    delete_latest_exchange,
                    channel_id
                )

            elif scope == "all":
                deleted = await asyncio.to_thread(
                    delete_channel_history,
                    channel_id
                )

            else:
                raise ValueError("Invalid deletion scope.")

            logger.info(
                "Conversation history deleted. "
                "Scope: %s, messages: %s",
                scope,
                deleted
            )

            return deleted

        except (sqlite3.Error, OSError, ValueError):
            logger.exception(
                "Failed to delete conversation history."
            )
            raise


@client.event
async def on_ready():
    logger.info("Logged in as %s", client.user)


@client.event
async def on_message(message):
    if message.author.bot:
        return

    if message.author.id != test_user_id:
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

    if message.guild is None:
        channel_name = "Direct Message"
    else:
        channel_name = (
            f"{message.guild.name} / {message.channel}"
        )

    async with message.channel.typing():
        await handle_chat(
            channel_id=message.channel.id,
            channel_name=channel_name,
            is_dm=message.guild is None,
            username=str(message.author),
            prompt=prompt,
            send=message.channel.send
        )


register_commands(
    client.tree,
    test_user_id,
    handle_chat,
    handle_forget
)


if __name__ == "__main__":
    logger.info("Starting Project-DiscordGPT")

    try:
        initialize_database()
        logger.info("Database initialized successfully.")

        client.run(token)

    finally:
        logger.info("Project-DiscordGPT stopped.")
