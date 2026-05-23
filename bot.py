import asyncio
import logging

import discord
from discord.ext import commands

import config
import database as db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("economy-bot")

COGS = [
    "cogs.profile",
    "cogs.economy",
    "cogs.casino",
    "cogs.mines",
    "cogs.duel",
    "cogs.leaderboard",
    "cogs.roles",
    "cogs.voice",
]


class EconomyBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.voice_states = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="💰 Economy Bot",
            ),
        )

    async def setup_hook(self) -> None:
        await db.init_db()
        logger.info("Database initialized")

        for cog in COGS:
            try:
                await self.load_extension(cog)
                logger.info("Loaded cog: %s", cog)
            except Exception:
                logger.exception("Failed to load cog: %s", cog)

        await self.tree.sync()
        logger.info("Slash commands synced")

    async def on_ready(self) -> None:
        logger.info("Bot is ready! Logged in as %s (ID: %s)", self.user, self.user.id if self.user else "N/A")
        logger.info("Connected to %d guild(s)", len(self.guilds))


async def main() -> None:
    if not config.DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN not set! Create a .env file with your bot token.")
        return

    bot = EconomyBot()
    async with bot:
        await bot.start(config.DISCORD_TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
