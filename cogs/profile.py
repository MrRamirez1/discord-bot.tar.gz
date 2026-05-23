import discord
from discord import app_commands
from discord.ext import commands

import database as db
from utils.embed_builder import profile_embed


class Profile(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="profile", description="👤 Посмотреть профиль")
    @app_commands.describe(user="Пользователь (по умолчанию — ты)")
    async def profile(
        self, interaction: discord.Interaction, user: discord.User | None = None
    ) -> None:
        target = user or interaction.user
        data = await db.ensure_user(target.id, target.display_name)
        await db.update_username(target.id, target.display_name)
        embed = profile_embed(target, data)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Profile(bot))
