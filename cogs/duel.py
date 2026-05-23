import random

import discord
from discord import app_commands
from discord.ext import commands

import config
import database as db
from utils.embed_builder import duel_embed, error_embed


class DuelView(discord.ui.View):
    def __init__(
        self,
        challenger: discord.User | discord.Member,
        opponent: discord.User | discord.Member,
        bet: int,
    ) -> None:
        super().__init__(timeout=config.DUEL_TIMEOUT_SECONDS)
        self.challenger = challenger
        self.opponent = opponent
        self.bet = bet
        self.accepted = False
        self.declined = False

    @discord.ui.button(label="Принять ⚔️", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.opponent.id:
            await interaction.response.send_message(
                "Эта дуэль не для тебя!", ephemeral=True
            )
            return

        opponent_data = await db.ensure_user(self.opponent.id, self.opponent.display_name)
        if opponent_data["balance"] < self.bet:
            await interaction.response.send_message(
                embed=error_embed(
                    f"У тебя недостаточно средств! Нужно **{self.bet:,}** монет"
                ),
                ephemeral=True,
            )
            return

        self.accepted = True
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True

        await db.update_balance(self.opponent.id, -self.bet)

        winner = random.choice([self.challenger, self.opponent])
        loser = self.opponent if winner == self.challenger else self.challenger
        total_pot = self.bet * 2

        await db.update_balance(winner.id, total_pot)
        await db.update_wins(winner.id)
        await db.update_losses(loser.id)
        await db.add_xp(winner.id, 15)
        await db.add_xp(loser.id, 5)
        await db.record_transaction(loser.id, winner.id, self.bet, "duel")

        embed = duel_embed(self.challenger, self.opponent, self.bet, "accepted", winner)
        self.stop()
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Отклонить ❌", style=discord.ButtonStyle.danger)
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.opponent.id:
            await interaction.response.send_message(
                "Эта дуэль не для тебя!", ephemeral=True
            )
            return

        self.declined = True
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True

        await db.update_balance(self.challenger.id, self.bet)

        embed = duel_embed(self.challenger, self.opponent, self.bet, "declined")
        self.stop()
        await interaction.response.edit_message(embed=embed, view=self)

    async def on_timeout(self) -> None:
        if not self.accepted and not self.declined:
            await db.update_balance(self.challenger.id, self.bet)


class Duel(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="duel", description="⚔️ Вызвать игрока на дуэль")
    @app_commands.describe(user="Противник", bet="Ставка")
    async def duel(
        self, interaction: discord.Interaction, user: discord.User, bet: int
    ) -> None:
        if user.id == interaction.user.id:
            await interaction.response.send_message(
                embed=error_embed("Нельзя вызывать самого себя!"), ephemeral=True
            )
            return

        if user.bot:
            await interaction.response.send_message(
                embed=error_embed("Нельзя дуэлиться с ботом!"), ephemeral=True
            )
            return

        if bet < config.DUEL_MIN_BET:
            await interaction.response.send_message(
                embed=error_embed(f"Минимальная ставка: **{config.DUEL_MIN_BET:,}** монет"),
                ephemeral=True,
            )
            return

        if bet > config.DUEL_MAX_BET:
            await interaction.response.send_message(
                embed=error_embed(f"Максимальная ставка: **{config.DUEL_MAX_BET:,}** монет"),
                ephemeral=True,
            )
            return

        challenger_data = await db.ensure_user(
            interaction.user.id, interaction.user.display_name
        )
        if challenger_data["balance"] < bet:
            await interaction.response.send_message(
                embed=error_embed(
                    f"Недостаточно средств! У тебя **{challenger_data['balance']:,}** монет"
                ),
                ephemeral=True,
            )
            return

        await db.update_balance(interaction.user.id, -bet)

        embed = duel_embed(interaction.user, user, bet, "pending")
        view = DuelView(interaction.user, user, bet)
        await interaction.response.send_message(
            content=f"{user.mention}, тебя вызывают на дуэль!",
            embed=embed,
            view=view,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Duel(bot))
