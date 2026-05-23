import random

import discord
from discord import app_commands
from discord.ext import commands

import config
import database as db
from utils.embed_builder import error_embed, mines_embed, success_embed


class MinesGame:
    def __init__(self, user_id: int, bet: int, grid_size: int, mine_count: int) -> None:
        self.user_id = user_id
        self.bet = bet
        self.grid_size = grid_size
        self.mine_count = mine_count
        self.revealed: set[tuple[int, int]] = set()
        self.mines: set[tuple[int, int]] = set()
        self.game_over = False
        self.cashed_out = False

        positions = [(r, c) for r in range(grid_size) for c in range(grid_size)]
        mine_positions = random.sample(positions, mine_count)
        self.mines = set(mine_positions)

    @property
    def safe_cells(self) -> int:
        return self.grid_size * self.grid_size - self.mine_count

    @property
    def multiplier(self) -> float:
        if len(self.revealed) == 0:
            return 1.0
        total_safe = self.safe_cells
        multiplier = 1.0
        for i in range(len(self.revealed)):
            remaining_total = self.grid_size * self.grid_size - i
            remaining_safe = total_safe - i
            multiplier *= remaining_total / remaining_safe
        return round(multiplier, 2)

    @property
    def current_winnings(self) -> int:
        return int(self.bet * self.multiplier)

    def reveal(self, row: int, col: int) -> bool:
        if (row, col) in self.revealed:
            return True
        if (row, col) in self.mines:
            self.game_over = True
            return False
        self.revealed.add((row, col))
        return True

    def get_grid_display(self, show_all: bool = False) -> str:
        lines = []
        for r in range(self.grid_size):
            row_str = ""
            for c in range(self.grid_size):
                if show_all:
                    if (r, c) in self.mines:
                        row_str += "💣"
                    elif (r, c) in self.revealed:
                        row_str += "💎"
                    else:
                        row_str += "⬜"
                else:
                    if (r, c) in self.revealed:
                        row_str += "💎"
                    else:
                        row_str += "⬛"
                row_str += " "
            lines.append(row_str)
        return "\n".join(lines)


class MinesButton(discord.ui.Button["MinesView"]):
    def __init__(self, row: int, col: int) -> None:
        super().__init__(
            style=discord.ButtonStyle.secondary,
            label="⬛",
            row=row,
        )
        self.grid_row = row
        self.grid_col = col

    async def callback(self, interaction: discord.Interaction) -> None:
        if self.view is None:
            return
        view = self.view
        if interaction.user.id != view.game.user_id:
            await interaction.response.send_message("Это не твоя игра!", ephemeral=True)
            return

        if view.game.game_over or view.game.cashed_out:
            await interaction.response.send_message("Игра уже закончена!", ephemeral=True)
            return

        safe = view.game.reveal(self.grid_row, self.grid_col)

        if not safe:
            await db.update_losses(interaction.user.id)
            await db.add_xp(interaction.user.id, 3)
            self.style = discord.ButtonStyle.danger
            self.label = "💣"
            self.disabled = True

            for item in view.children:
                if isinstance(item, discord.ui.Button):
                    item.disabled = True
                    if isinstance(item, MinesButton):
                        if (item.grid_row, item.grid_col) in view.game.mines:
                            item.label = "💣"
                            item.style = discord.ButtonStyle.danger
                        elif (item.grid_row, item.grid_col) in view.game.revealed:
                            item.label = "💎"
                            item.style = discord.ButtonStyle.success

            embed = discord.Embed(
                title="💣 Мины — ВЗРЫВ!",
                description=f"Ты наступил на мину!\n💀 Потеряно: **{view.game.bet:,}** монет",
                color=0xFF4444,
            )
            view.stop()
            await interaction.response.edit_message(embed=embed, view=view)
            return

        self.label = "💎"
        self.style = discord.ButtonStyle.success
        self.disabled = True

        if len(view.game.revealed) == view.game.safe_cells:
            view.game.cashed_out = True
            winnings = view.game.current_winnings
            await db.update_balance(interaction.user.id, winnings)
            await db.update_wins(interaction.user.id)
            await db.add_xp(interaction.user.id, 20)

            for item in view.children:
                if isinstance(item, discord.ui.Button):
                    item.disabled = True

            embed = discord.Embed(
                title="💣 Мины — ВСЕ ОТКРЫТО! 🎉",
                description=f"Ты открыл все клетки!\n💰 Выигрыш: **{winnings:,}** монет (x{view.game.multiplier:.2f})",
                color=0x00FF88,
            )
            view.stop()
            await interaction.response.edit_message(embed=embed, view=view)
            return

        embed = mines_embed(
            view.game.get_grid_display(),
            view.game.bet,
            view.game.multiplier,
            view.game.current_winnings,
            len(view.game.revealed),
        )
        await interaction.response.edit_message(embed=embed, view=view)


class MinesView(discord.ui.View):
    def __init__(self, game: MinesGame) -> None:
        super().__init__(timeout=300)
        self.game = game

        for r in range(min(game.grid_size, 5)):
            for c in range(min(game.grid_size, 5)):
                self.add_item(MinesButton(r, c))

    @discord.ui.button(
        label="💰 Забрать", style=discord.ButtonStyle.success, row=4
    )
    async def cashout(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.game.user_id:
            await interaction.response.send_message("Это не твоя игра!", ephemeral=True)
            return

        if self.game.game_over or self.game.cashed_out:
            await interaction.response.send_message("Игра уже закончена!", ephemeral=True)
            return

        if len(self.game.revealed) == 0:
            await interaction.response.send_message(
                "Открой хотя бы одну клетку!", ephemeral=True
            )
            return

        self.game.cashed_out = True
        winnings = self.game.current_winnings
        await db.update_balance(interaction.user.id, winnings)
        await db.update_wins(interaction.user.id)
        await db.add_xp(interaction.user.id, 5)

        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True
                if isinstance(item, MinesButton):
                    if (item.grid_row, item.grid_col) in self.game.mines:
                        item.label = "💣"
                        item.style = discord.ButtonStyle.danger

        embed = discord.Embed(
            title="💣 Мины — Забрал! 💰",
            description=f"Ты забрал выигрыш!\n💰 **{winnings:,}** монет (x{self.game.multiplier:.2f})",
            color=0x00FF88,
        )
        self.stop()
        await interaction.response.edit_message(embed=embed, view=self)


class Mines(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.active_games: dict[int, MinesGame] = {}

    @app_commands.command(name="mines", description="💣 Играть в мины")
    @app_commands.describe(bet="Сумма ставки")
    async def mines(self, interaction: discord.Interaction, bet: int) -> None:
        if interaction.user.id in self.active_games:
            await interaction.response.send_message(
                embed=error_embed("У тебя уже идёт игра в мины!"), ephemeral=True
            )
            return

        if bet < config.MINES_MIN_BET:
            await interaction.response.send_message(
                embed=error_embed(f"Минимальная ставка: **{config.MINES_MIN_BET:,}** монет"),
                ephemeral=True,
            )
            return

        if bet > config.MINES_MAX_BET:
            await interaction.response.send_message(
                embed=error_embed(f"Максимальная ставка: **{config.MINES_MAX_BET:,}** монет"),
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

        game = MinesGame(
            interaction.user.id, bet, config.MINES_GRID_SIZE, config.MINES_COUNT
        )
        self.active_games[interaction.user.id] = game

        embed = mines_embed(game.get_grid_display(), bet, 1.0, bet, 0)
        view = MinesView(game)

        async def on_timeout() -> None:
            if not game.game_over and not game.cashed_out:
                if len(game.revealed) > 0:
                    game.cashed_out = True
                    winnings = game.current_winnings
                    await db.update_balance(interaction.user.id, winnings)
                else:
                    await db.update_balance(interaction.user.id, bet)
            self.active_games.pop(interaction.user.id, None)

        view.on_timeout = on_timeout
        await interaction.response.send_message(embed=embed, view=view)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Mines(bot))
