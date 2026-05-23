import asyncio
import random

import discord
from discord import app_commands
from discord.ext import commands

import config
import database as db
from utils.embed_builder import casino_embed, error_embed


ROULETTE_SEGMENTS = [
    {"multiplier": 0, "emoji": "💀", "weight": 30},
    {"multiplier": 1, "emoji": "🔵", "weight": 30},
    {"multiplier": 2, "emoji": "🟢", "weight": 20},
    {"multiplier": 3, "emoji": "🟡", "weight": 12},
    {"multiplier": 5, "emoji": "🔴", "weight": 8},
]


SPIN_FRAMES = ["🎰 | ⬜⬜⬜", "🎰 | 🔄⬜⬜", "🎰 | 🔄🔄⬜", "🎰 | 🔄🔄🔄"]


class CasinoView(discord.ui.View):
    def __init__(self, user_id: int) -> None:
        super().__init__(timeout=30)
        self.user_id = user_id

    @discord.ui.button(label="Крутить ещё", emoji="🎰", style=discord.ButtonStyle.primary)
    async def spin_again(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не твоя игра!", ephemeral=True)
            return
        await interaction.response.send_modal(CasinoBetModal())


class CasinoBetModal(discord.ui.Modal, title="🎰 Казино — Ставка"):
    bet_input = discord.ui.TextInput(
        label="Сумма ставки",
        placeholder=f"от {config.CASINO_MIN_BET} до {config.CASINO_MAX_BET}",
        required=True,
    )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            bet = int(self.bet_input.value)
        except ValueError:
            await interaction.response.send_message(
                embed=error_embed("Введи число!"), ephemeral=True
            )
            return

        cog = interaction.client.get_cog("Casino")
        if cog is not None:
            await cog.play_casino(interaction, bet)


class Casino(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="casino", description="🎰 Играть в казино-рулетку")
    @app_commands.describe(bet="Сумма ставки")
    async def casino(self, interaction: discord.Interaction, bet: int) -> None:
        await self.play_casino(interaction, bet)

    async def play_casino(self, interaction: discord.Interaction, bet: int) -> None:
        if bet < config.CASINO_MIN_BET:
            await interaction.response.send_message(
                embed=error_embed(f"Минимальная ставка: **{config.CASINO_MIN_BET:,}** монет"),
                ephemeral=True,
            )
            return

        if bet > config.CASINO_MAX_BET:
            await interaction.response.send_message(
                embed=error_embed(f"Максимальная ставка: **{config.CASINO_MAX_BET:,}** монет"),
                ephemeral=True,
            )
            return

        data = await db.ensure_user(interaction.user.id, interaction.user.display_name)
        if data["balance"] < bet:
            await interaction.response.send_message(
                embed=error_embed(
                    f"Недостаточно средств! У тебя **{data['balance']:,}** монет"
                ),
                ephemeral=True,
            )
            return

        await db.update_balance(interaction.user.id, -bet)

        weights = [s["weight"] for s in ROULETTE_SEGMENTS]
        result = random.choices(ROULETTE_SEGMENTS, weights=weights, k=1)[0]
        multiplier = result["multiplier"]
        winnings = int(bet * multiplier)

        spin_embed = discord.Embed(
            title="🎰 Рулетка крутится...",
            description=SPIN_FRAMES[0],
            color=0xFF1493,
        )
        await interaction.response.send_message(embed=spin_embed)

        for frame in SPIN_FRAMES[1:]:
            await asyncio.sleep(0.8)
            spin_embed.description = frame
            await interaction.edit_original_response(embed=spin_embed)

        await asyncio.sleep(0.5)

        segments_display = ""
        for s in ROULETTE_SEGMENTS:
            marker = " ◄" if s == result else ""
            segments_display += f"{s['emoji']} x{s['multiplier']}{marker}\n"

        if winnings > 0:
            await db.update_balance(interaction.user.id, winnings)
            await db.update_wins(interaction.user.id)
        else:
            await db.update_losses(interaction.user.id)

        await db.add_xp(interaction.user.id, 5)

        final_embed = casino_embed(bet, multiplier, winnings, segments_display)
        view = CasinoView(interaction.user.id)
        await interaction.edit_original_response(embed=final_embed, view=view)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Casino(bot))
