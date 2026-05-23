import discord
from discord.ext import commands, tasks

import config
import database as db


class Voice(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.voice_users: dict[int, dict] = {}
        self.reward_loop.start()

    def cog_unload(self) -> None:
        self.reward_loop.cancel()

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        if member.bot:
            return

        if before.channel is None and after.channel is not None:
            await db.ensure_user(member.id, member.display_name)
            await db.start_voice_session(member.id, member.guild.id)
            self.voice_users[member.id] = {
                "guild_id": member.guild.id,
                "accumulated_minutes": 0,
            }

        elif before.channel is not None and after.channel is None:
            duration = await db.end_voice_session(member.id, member.guild.id)
            if duration and duration > 0:
                await db.update_voice_time(member.id, duration)
            self.voice_users.pop(member.id, None)

        elif (
            before.channel is not None
            and after.channel is not None
            and before.channel.id != after.channel.id
        ):
            pass

    @tasks.loop(minutes=1)
    async def reward_loop(self) -> None:
        for user_id in list(self.voice_users.keys()):
            info = self.voice_users[user_id]
            guild = self.bot.get_guild(info["guild_id"])
            if guild is None:
                continue

            member = guild.get_member(user_id)
            if member is None:
                self.voice_users.pop(user_id, None)
                continue

            if member.voice is None or member.voice.channel is None:
                self.voice_users.pop(user_id, None)
                continue

            if config.VOICE_AFK_CHECK:
                if member.voice.self_deaf or member.voice.afk:
                    continue

            await db.update_balance(user_id, config.VOICE_COINS_PER_MINUTE)
            await db.add_xp(user_id, 1)

    @reward_loop.before_loop
    async def before_reward_loop(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Voice(bot))
