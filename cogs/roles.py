import discord
from discord import app_commands
from discord.ext import commands

import config
import database as db
from utils.embed_builder import error_embed, success_embed


class ColorTransformer(app_commands.Transformer):
    async def transform(self, interaction: discord.Interaction, value: str) -> int:
        value = value.strip().lstrip("#")
        try:
            return int(value, 16)
        except ValueError:
            raise app_commands.TransformerError(value, self.type, self)


class Roles(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    role_group = app_commands.Group(name="role", description="🎭 Магазин ролей")

    @role_group.command(name="create", description="🎨 Создать кастомную роль")
    @app_commands.describe(
        name="Название роли",
        color="Цвет в HEX (например: FF00FF)",
    )
    async def role_create(
        self,
        interaction: discord.Interaction,
        name: str,
        color: app_commands.Transform[int, ColorTransformer] = 0xFF1493,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                embed=error_embed("Эта команда доступна только на сервере!"), ephemeral=True
            )
            return

        data = await db.ensure_user(interaction.user.id, interaction.user.display_name)
        if data["balance"] < config.ROLE_CREATE_COST:
            await interaction.response.send_message(
                embed=error_embed(
                    f"Создание роли стоит **{config.ROLE_CREATE_COST:,}** монет.\n"
                    f"У тебя: **{data['balance']:,}** монет"
                ),
                ephemeral=True,
            )
            return

        await db.update_balance(interaction.user.id, -config.ROLE_CREATE_COST)

        discord_color = discord.Color(color)
        role = await interaction.guild.create_role(
            name=name,
            color=discord_color,
            reason=f"Кастомная роль от {interaction.user}",
        )

        member = interaction.guild.get_member(interaction.user.id)
        if member:
            await member.add_roles(role)

        await db.create_custom_role(
            role.id, interaction.guild.id, interaction.user.id, name, color, 0
        )

        embed = success_embed(
            f"Роль **{name}** создана!\n"
            f"🎨 Цвет: `#{color:06X}`\n"
            f"💰 Списано: **{config.ROLE_CREATE_COST:,}** монет"
        )
        await interaction.response.send_message(embed=embed)

    @role_group.command(name="sell", description="💰 Выставить роль на продажу")
    @app_commands.describe(role="Роль для продажи", price="Цена")
    async def role_sell(
        self, interaction: discord.Interaction, role: discord.Role, price: int
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                embed=error_embed("Эта команда доступна только на сервере!"), ephemeral=True
            )
            return

        role_data = await db.get_custom_role(role.id)
        if role_data is None:
            await interaction.response.send_message(
                embed=error_embed("Эта роль не является кастомной!"), ephemeral=True
            )
            return

        if role_data["owner_id"] != interaction.user.id:
            await interaction.response.send_message(
                embed=error_embed("Ты не владелец этой роли!"), ephemeral=True
            )
            return

        if price <= 0:
            await interaction.response.send_message(
                embed=error_embed("Цена должна быть положительной!"), ephemeral=True
            )
            return

        await db.set_role_for_sale(role.id, price)
        embed = success_embed(
            f"Роль **{role.name}** выставлена на продажу за **{price:,}** монет!"
        )
        await interaction.response.send_message(embed=embed)

    @role_group.command(name="buy", description="🛒 Купить роль")
    @app_commands.describe(role="Роль для покупки")
    async def role_buy(
        self, interaction: discord.Interaction, role: discord.Role
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                embed=error_embed("Эта команда доступна только на сервере!"), ephemeral=True
            )
            return

        role_data = await db.get_custom_role(role.id)
        if role_data is None:
            await interaction.response.send_message(
                embed=error_embed("Эта роль не является кастомной!"), ephemeral=True
            )
            return

        if not role_data["for_sale"]:
            await interaction.response.send_message(
                embed=error_embed("Эта роль не продаётся!"), ephemeral=True
            )
            return

        if role_data["owner_id"] == interaction.user.id:
            await interaction.response.send_message(
                embed=error_embed("Ты уже владеешь этой ролью!"), ephemeral=True
            )
            return

        price = role_data["price"]
        buyer_data = await db.ensure_user(interaction.user.id, interaction.user.display_name)
        if buyer_data["balance"] < price:
            await interaction.response.send_message(
                embed=error_embed(
                    f"Недостаточно средств! Цена: **{price:,}** монет"
                ),
                ephemeral=True,
            )
            return

        await db.update_balance(interaction.user.id, -price)
        await db.update_balance(role_data["owner_id"], price)
        await db.transfer_role(role.id, interaction.user.id)
        await db.record_transaction(
            interaction.user.id, role_data["owner_id"], price, f"role_buy:{role.name}"
        )

        old_owner = interaction.guild.get_member(role_data["owner_id"])
        if old_owner:
            await old_owner.remove_roles(role, reason="Роль продана")

        member = interaction.guild.get_member(interaction.user.id)
        if member:
            await member.add_roles(role, reason="Роль куплена")

        embed = success_embed(
            f"Ты купил роль **{role.name}** за **{price:,}** монет!"
        )
        await interaction.response.send_message(embed=embed)

    @role_group.command(name="shop", description="🛒 Список ролей на продажу")
    async def role_shop(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                embed=error_embed("Эта команда доступна только на сервере!"), ephemeral=True
            )
            return

        roles = await db.get_roles_for_sale(interaction.guild.id)
        if not roles:
            await interaction.response.send_message(
                embed=error_embed("Нет ролей на продажу!"), ephemeral=True
            )
            return

        embed = discord.Embed(
            title="🛒 Магазин ролей",
            color=0xFF1493,
        )

        for r in roles:
            discord_role = interaction.guild.get_role(r["role_id"])
            role_name = discord_role.mention if discord_role else r["name"]
            owner = interaction.guild.get_member(r["owner_id"])
            owner_name = owner.display_name if owner else "Неизвестно"
            embed.add_field(
                name=f"🎭 {r['name']}",
                value=f"💰 Цена: **{r['price']:,}** монет\n👤 Владелец: **{owner_name}**",
                inline=False,
            )

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Roles(bot))
