import discord
from discord import app_commands
from discord.ext import commands

import database as db
from utils.embed_builder import leaderboard_embed


class Leaderboard(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    top_group = app_commands.Group(name="top", description="🏆 Лидерборды")

    @top_group.command(name="balance", description="💰 Топ по балансу")
    async def top_balance(self, interaction: discord.Interaction) -> None:
        users = await db.get_top_users("balance", 10)
        entries = []
        for i, u in enumerate(users, 1):
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"**{i}.**")
            name = u["username"] or f"User#{u['user_id']}"
            entries.append(f"{medal} **{name}** — {u['balance']:,} монет")
        embed = leaderboard_embed("Топ по балансу", entries, "💰")
        await interaction.response.send_message(embed=embed)

    @top_group.command(name="voice", description="⏱ Топ по времени в голосе")
    async def top_voice(self, interaction: discord.Interaction) -> None:
        users = await db.get_top_users("voice_time", 10)
        entries = []
        for i, u in enumerate(users, 1):
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"**{i}.**")
            name = u["username"] or f"User#{u['user_id']}"
            hours = u["voice_time"] // 60
            minutes = u["voice_time"] % 60
            entries.append(f"{medal} **{name}** — {hours}ч {minutes}м")
        embed = leaderboard_embed("Топ по онлайну в голосе", entries, "⏱")
        await interaction.response.send_message(embed=embed)

    @top_group.command(name="wins", description="🎮 Топ по победам")
    async def top_wins(self, interaction: discord.Interaction) -> None:
        users = await db.get_top_users("wins", 10)
        entries = []
        for i, u in enumerate(users, 1):
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"**{i}.**")
            name = u["username"] or f"User#{u['user_id']}"
            entries.append(f"{medal} **{name}** — {u['wins']} побед")
        embed = leaderboard_embed("Топ по победам", entries, "🎮")
        await interaction.response.send_message(embed=embed)

    @top_group.command(name="level", description="📊 Топ по уровню")
    async def top_level(self, interaction: discord.Interaction) -> None:
        users = await db.get_top_users("level", 10)
        entries = []
        for i, u in enumerate(users, 1):
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"**{i}.**")
            name = u["username"] or f"User#{u['user_id']}"
            entries.append(f"{medal} **{name}** — {u['level']} уровень ({u['xp']} XP)")
        embed = leaderboard_embed("Топ по уровню", entries, "📊")
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Leaderboard(bot))
