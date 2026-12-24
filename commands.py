
import sqlite3

import discord
from discord import app_commands
from status import collect_status


def register_commands(
    tree,
    test_user_id,
    handle_chat,
    handle_forget
):

    @tree.command(
        name="chat",
        description="Halluc1nateと会話する"
    )
    @app_commands.describe(
        message="Halluc1nateへのメッセージ"
    )
    async def chat(
        interaction: discord.Interaction,
        message: str
    ):
        if interaction.user.id != test_user_id:
            await interaction.response.send_message(
                "現在は開発者のみ利用できます。",
                ephemeral=True
            )
            return

        if not message.strip() or interaction.channel_id is None:
            await interaction.response.send_message(
                "メッセージを確認してください。",
                ephemeral=True
            )
            return

        await interaction.response.defer(thinking=True)

        if interaction.guild is None:
            channel_name = "Direct Message"
        else:
            channel_name = (
                f"{interaction.guild.name} / "
                f"{interaction.channel}"
            )

        await handle_chat(
            channel_id=interaction.channel_id,
            channel_name=channel_name,
            is_dm=interaction.guild is None,
            username=str(interaction.user),
            prompt=message.strip(),
            send=interaction.followup.send
        )

    @tree.command(
        name="forget",
        description="Halluc1nateの会話記憶を消去する"
    )
    @app_commands.describe(
        scope="消去する記憶の範囲",
        confirm="全消去を実行する場合はTrueを指定"
    )
    @app_commands.choices(
        scope=[
            app_commands.Choice(
                name="last - 直近1往復",
                value="last"
            ),
            app_commands.Choice(
                name="all - 全会話",
                value="all"
            )
        ]
    )
    async def forget(
        interaction: discord.Interaction,
        scope: app_commands.Choice[str],
        confirm: bool = False
    ):
        if interaction.user.id != test_user_id:
            await interaction.response.send_message(
                "現在は開発者のみ利用できます。",
                ephemeral=True
            )
            return

        if interaction.channel_id is None:
            await interaction.response.send_message(
                "チャンネルを特定できませんでした。",
                ephemeral=True
            )
            return

        if scope.value == "all" and not confirm:
            await interaction.response.send_message(
                "現在のチャンネルの会話記憶を全消去します。\n"
                "実行するには `/forget scope:all confirm:True` "
                "を指定してください。",
                ephemeral=True
            )
            return

        await interaction.response.defer(
            thinking=True,
            ephemeral=True
        )

        try:
            deleted = await handle_forget(
                channel_id=interaction.channel_id,
                scope=scope.value
            )

        except (sqlite3.Error, OSError, ValueError):
            await interaction.followup.send(
                "会話記憶の消去に失敗しました。",
                ephemeral=True
            )
            return

        if deleted == 0:
            await interaction.followup.send(
                "消去する会話記憶がありません。",
                ephemeral=True
            )
            return

        await interaction.followup.send(
            f"会話記憶を消去しました。"
            f"（{deleted}メッセージ）",
            ephemeral=True
        )

    @tree.command(
        name="status",
        description="Halluc1nateの稼働状態を表示する"
    )
    async def status_command(
        interaction: discord.Interaction
    ):
        if interaction.user.id != test_user_id:
            await interaction.response.send_message(
                "現在は開発者のみ利用できます。",
                ephemeral=True
            )
            return

        if interaction.channel_id is None:
            await interaction.response.send_message(
                "チャンネルを特定できませんでした。",
                ephemeral=True
            )
            return

        await interaction.response.defer(
            thinking=True,
            ephemeral=True
        )

        status = await collect_status(
            interaction.channel_id
        )

        healthy = (
            status["api"] == "Connected"
            and status["model_state"] == "Loaded"
            and status["database"] == "Connected"
            and isinstance(status["input_budget"], int)
        )

        embed = discord.Embed(
            title="Halluc1nate Status",
            color=(
                discord.Color.green()
                if healthy
                else discord.Color.orange()
            )
        )

        fields = [
            ("Bot Version", status["version"]),
            ("LLM Model", status["model"]),
            ("Uptime", status["uptime"]),
            ("LLM API", status["api"]),
            ("Model State", status["model_state"]),
            ("Database", status["database"]),
            ("Context Capacity", status["context_length"]),
            ("Input Budget", status["input_budget"]),
            ("Stored Messages", status["stored_messages"])
        ]

        for name, value in fields:
            if isinstance(value, int):
                value = f"{value:,}"
            elif value is None:
                value = "N/A"

            embed.add_field(
                name=name,
                value=str(value),
                inline=True
            )

        embed.set_footer(
            text="Project-DiscordGPT"
        )

        await interaction.followup.send(
            embed=embed,
            ephemeral=True
        )


    @tree.command(
        name="help",
        description="Halluc1nateの利用方法を表示する"
    )
    async def help_command(
        interaction: discord.Interaction
    ):
        await interaction.response.send_message(
            "**Halluc1nate**\n"
            "`/chat`：AIと会話する\n"
            "`/forget scope:last`：直近1往復の記憶を消去\n"
            "`/forget scope:all`：全会話記憶を消去（確認必須）\n"
            "`/status`：Botの稼働状態を表示する\n"
            "`/help`：利用方法を表示する\n\n"
            "現在は開発者限定でテスト運用中です。",
            ephemeral=True
        )
