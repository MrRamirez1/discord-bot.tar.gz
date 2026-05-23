import discord

PINK = 0xFF1493
PURPLE = 0x9B59B6
NEON_PINK = 0xFF00FF
NEON_PURPLE = 0xBF00FF
GOLD = 0xFFD700
RED = 0xFF4444
GREEN = 0x00FF88
DARK_BG = 0x1A1A2E


def profile_embed(
    user: discord.User | discord.Member,
    data: dict,
) -> discord.Embed:
    level = data["level"]
    xp = data["xp"]
    xp_needed = level * 100
    bar_length = 16
    filled = int((xp / xp_needed) * bar_length) if xp_needed > 0 else 0
    xp_bar = "█" * filled + "░" * (bar_length - filled)

    hours = data["voice_time"] // 60
    minutes = data["voice_time"] % 60

    embed = discord.Embed(
        title=f"👤 Профиль — {user.display_name}",
        color=NEON_PINK,
    )
    embed.set_thumbnail(url=user.display_avatar.url)

    embed.add_field(
        name="📊 Уровень",
        value=f"**{level}** уровень\n`{xp_bar}` {xp}/{xp_needed} XP",
        inline=False,
    )
    embed.add_field(name="💰 Баланс", value=f"**{data['balance']:,}** монет", inline=True)
    embed.add_field(name="🕐 Онлайн", value=f"**{hours}ч {minutes}м**", inline=True)
    embed.add_field(
        name="📈 Статистика",
        value=f"🏆 Побед: **{data['wins']}** | 💀 Поражений: **{data['losses']}**",
        inline=False,
    )
    embed.set_footer(text="Economy Bot • Профиль")
    return embed


def balance_embed(user: discord.User | discord.Member, balance: int) -> discord.Embed:
    embed = discord.Embed(
        title="💰 Баланс",
        description=f"**{user.display_name}**, у тебя **{balance:,}** монет",
        color=GOLD,
    )
    embed.set_thumbnail(url=user.display_avatar.url)
    return embed


def transfer_embed(
    sender: discord.User | discord.Member,
    receiver: discord.User | discord.Member,
    amount: int,
) -> discord.Embed:
    embed = discord.Embed(
        title="💸 Перевод",
        description=f"**{sender.display_name}** → **{receiver.display_name}**\n💰 Сумма: **{amount:,}** монет",
        color=GREEN,
    )
    return embed


def error_embed(message: str) -> discord.Embed:
    return discord.Embed(
        title="❌ Ошибка",
        description=message,
        color=RED,
    )


def success_embed(message: str) -> discord.Embed:
    return discord.Embed(
        title="✅ Успешно",
        description=message,
        color=GREEN,
    )


def casino_embed(bet: int, multiplier: float, winnings: int, result_emoji: str) -> discord.Embed:
    if multiplier > 0:
        color = GOLD if multiplier >= 2 else GREEN
        title = "🎰 Казино — Победа!"
    else:
        color = RED
        title = "🎰 Казино — Проигрыш"

    embed = discord.Embed(title=title, color=color)
    embed.add_field(name="Результат", value=result_emoji, inline=False)
    embed.add_field(name="Ставка", value=f"**{bet:,}** монет", inline=True)
    embed.add_field(name="Множитель", value=f"**x{multiplier}**", inline=True)
    embed.add_field(name="Выигрыш", value=f"**{winnings:,}** монет", inline=True)
    return embed


def leaderboard_embed(title: str, entries: list[str], emoji: str) -> discord.Embed:
    description = "\n".join(entries) if entries else "Пока нет данных"
    embed = discord.Embed(
        title=f"{emoji} {title}",
        description=description,
        color=NEON_PURPLE,
    )
    embed.set_footer(text="Economy Bot • Лидерборд")
    return embed


def daily_embed(amount: int, streak: int, balance: int) -> discord.Embed:
    embed = discord.Embed(
        title="🎁 Ежедневный бонус",
        color=GOLD,
    )
    embed.add_field(name="Награда", value=f"**+{amount:,}** монет", inline=True)
    embed.add_field(name="🔥 Серия", value=f"**{streak}** дней", inline=True)
    embed.add_field(name="💰 Баланс", value=f"**{balance:,}** монет", inline=True)
    return embed


def duel_embed(
    challenger: discord.User | discord.Member,
    opponent: discord.User | discord.Member,
    bet: int,
    status: str = "pending",
    winner: discord.User | discord.Member | None = None,
) -> discord.Embed:
    if status == "pending":
        embed = discord.Embed(
            title="⚔️ Вызов на дуэль!",
            description=f"**{challenger.display_name}** вызывает **{opponent.display_name}** на дуэль!\n\n💰 Ставка: **{bet:,}** монет",
            color=PURPLE,
        )
        embed.set_footer(text="У противника 60 секунд чтобы принять")
    elif status == "accepted" and winner:
        embed = discord.Embed(
            title="⚔️ Результат дуэли",
            description=f"🏆 **{winner.display_name}** побеждает!\n\n💰 Выигрыш: **{bet:,}** монет",
            color=GOLD,
        )
    else:
        embed = discord.Embed(
            title="⚔️ Дуэль отменена",
            description="Время вышло или дуэль отклонена",
            color=RED,
        )
    return embed


def mines_embed(
    grid_display: str, bet: int, multiplier: float, current_winnings: int, revealed: int
) -> discord.Embed:
    embed = discord.Embed(
        title="💣 Мины",
        description=grid_display,
        color=NEON_PINK,
    )
    embed.add_field(name="Ставка", value=f"**{bet:,}**", inline=True)
    embed.add_field(name="Множитель", value=f"**x{multiplier:.2f}**", inline=True)
    embed.add_field(name="Выигрыш", value=f"**{current_winnings:,}**", inline=True)
    embed.add_field(name="Открыто", value=f"**{revealed}** клеток", inline=True)
    embed.set_footer(text="Нажми на клетку или «Забрать» чтобы выйти")
    return embed
