import os

import discord
from dotenv import load_dotenv


load_dotenv()
token = os.getenv("DISCORD_BOT_TOKEN")

if not token:
    raise RuntimeError("DISCORD_BOT_TOKEN is not configured.")

intents = discord.Intents.default()
client = discord.Client(
    intents=intents,
    status=discord.Status.online,
    activity=discord.CustomActivity(
        name="Custom Status",
        state="from Project-DiscordGPT/v0.00"
    )
)


@client.event
async def on_ready():
    print(f"Logged in as {client.user}")


@client.event
async def on_message(message):
    if message.author.bot:
        return

    if message.guild is not None and client.user not in message.mentions:
        return

    print(f"Received message from {message.author}: {message.content}")

    await message.channel.send(
        f"受信: {message.content[:1900]}",
        allowed_mentions=discord.AllowedMentions.none()
    )


if __name__ == "__main__":
    client.run(token)