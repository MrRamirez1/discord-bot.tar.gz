import random
import time

import discord
from discord import app_commands
from discord.ext import commands

import config
import database as db
from utils.checks import check_and_set_cooldown, format_cooldown
from utils.embed_builder import (
    balance_embed,
    daily_embed,
    error_embed,
    success_embed,
    transfer_embed,
)


class Economy(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="balance", description="💰 Посмотреть баланс")
    @app_commands.describe(user="Пользователь (по умолчанию — ты)")
    async def balance(
        self, interaction: discord.Interaction, user: discord.User | None = None
    ) -> None:
        target = user or interaction.user
        data = await db.ensure_user(target.id, target.display_name)
        embed = balance_embed(target, data["balance"])
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="pay", description="💸 Перевести деньги другому пользователю")
    @app_commands.describe(user="Кому перевести", amount="Сумма")
    async def pay(
        self, interaction: discord.Interaction, user: discord.User, amount: int
    ) -> None:
        await self._transfer(interaction, user, amount)

    @app_commands.command(name="transfer", description="💸 Перевести деньги другому пользователю")
    @app_commands.describe(user="Кому перевести", amount="Сумма")
    async def transfer(
        self, interaction: discord.Interaction, user: discord.User, amount: int
    ) -> None:
        await self._transfer(interaction, user, amount)

    async def _transfer(
        self, interaction: discord.Interaction, user: discord.User, amount: int
    ) -> None:
        if user.id == interaction.user.id:
            await interaction.response.send_message(
                embed=error_embed("Нельзя переводить самому себе!"), ephemeral=True
            )
            return

        if user.bot:
            await interaction.response.send_message(
                embed=error_embed("Нельзя переводить ботам!"), ephemeral=True
            )
            return

        if amount <= 0:
            await interaction.response.send_message(
                embed=error_embed("Сумма должна быть положительной!"), ephemeral=True
            )
            return

        if amount > config.TRANSFER_MAX_AMOUNT:
            await interaction.response.send_message(
                embed=error_embed(
                    f"Максимальная сумма перевода: **{config.TRANSFER_MAX_AMOUNT:,}** монет"
                ),
                ephemeral=True,
            )
            return

        remaining = await check_and_set_cooldown(
            interaction.user.id, "transfer", config.TRANSFER_COOLDOWN_SECONDS
        )
        if remaining is not None:
            await interaction.response.send_message(
                embed=error_embed(
                    f"Подожди **{format_cooldown(remaining)}** перед следующим переводом"
                ),
                ephemeral=True,
            )
            return

        sender_data = await db.ensure_user(interaction.user.id, interaction.user.display_name)
        if sender_data["balance"] < amount:
            await interaction.response.send_message(
                embed=error_embed(
                    f"Недостаточно средств! У тебя **{sender_data['balance']:,}** монет"
                ),
                ephemeral=True,
            )
            return

        await db.ensure_user(user.id, user.display_name)
        await db.update_balance(interaction.user.id, -amount)
        await db.update_balance(user.id, amount)
        await db.record_transaction(interaction.user.id, user.id, amount, "transfer")

        embed = transfer_embed(interaction.user, user, amount)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="daily", description="🎁 Получить ежедневный бонус")
    async def daily(self, interaction: discord.Interaction) -> None:
        data = await db.ensure_user(interaction.user.id, interaction.user.display_name)

        last_daily = data["last_daily"]
        now = time.time()
        seconds_since = now - last_daily

        if seconds_since < 86400 and last_daily > 0:
            remaining = 86400 - seconds_since
            await interaction.response.send_message(
                embed=error_embed(
                    f"Ты уже получил бонус сегодня!\nСледующий через **{format_cooldown(remaining)}**"
                ),
                ephemeral=True,
            )
            return

        streak = data["daily_streak"]
        if seconds_since < 172800 or last_daily == 0:
            streak += 1
        else:
            streak = 1

        base_reward = random.randint(config.DAILY_MIN_REWARD, config.DAILY_MAX_REWARD)
        streak_bonus = min(
            (streak - 1) * config.DAILY_STREAK_BONUS,
            config.MAX_DAILY_STREAK_BONUS,
        )
        total_reward = base_reward + streak_bonus

        await db.set_daily(interaction.user.id, streak)
        new_balance = await db.update_balance(interaction.user.id, total_reward)
        await db.add_xp(interaction.user.id, 10)

        embed = daily_embed(total_reward, streak, new_balance)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Economy(bot))
