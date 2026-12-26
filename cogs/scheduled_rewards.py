import asyncio
import datetime as dt
import logging
from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core import embeds
from core.constants import Color, E
from core.ui import reply, session_for
from stw import alerts, research, rewards

log = logging.getLogger("devbot")


class Automation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.reset.start()

    def cog_unload(self):
        self.reset.cancel()

    def require(self, uid):
        if not self.bot.db.get_auth(uid):
            raise app_commands.CheckFailure("Use `/login` first.")

    async def toggle(self, itx, job, enabled, text):
        self.require(itx.user.id)
        self.bot.db.set_job(itx.user.id, job, enabled)
        await reply(itx, embed=embeds.ok(text, f"Automation {'on' if enabled else 'off'}"))

    @app_commands.command(description="Toggle automatic daily reward claims and direct message updates")
    async def autodaily(self, itx: discord.Interaction, enabled: bool):
        await self.toggle(itx, "auto", enabled, "Daily reward claiming updated.")

    @app_commands.command(description="Toggle daily research collection and automatic point spending")
    async def autoresearch(self, itx: discord.Interaction, enabled: bool):
        await self.toggle(itx, "research", enabled,
                          "Points are spent on your lowest stat." if enabled else "Auto research stopped.")

    @app_commands.command(description="Turn daily free llama claims on or off")
    async def autollamas(self, itx: discord.Interaction, enabled: bool):
        await self.toggle(itx, "llamas", enabled, "Free llama claiming updated.")

    @app_commands.command(description="Review your scheduled rewards, research and llama claims")
    async def automation(self, itx: discord.Interaction):
        self.require(itx.user.id)
        jobs = self.bot.db.jobs_for(itx.user.id)
        lines = [f"{E['Check'] if jobs.get(k) else E['Cross']} {label}" for k, label in
                 (("auto", "Daily reward"), ("research", "Research"), ("llamas", "Free llamas"))]
        await reply(itx, embed=embeds.base(f"{E['Technology']} Your automation", "\n".join(lines)))

    @app_commands.command(description="Schedule daily V-Buck or survivor alerts in this channel")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def alertchannel(self, itx: discord.Interaction, kind: Literal["vbucks", "survivors"] = "vbucks"):
        self.require(itx.user.id)
        self.bot.db.set_channel(itx.guild_id, itx.channel_id, itx.user.id, kind)
        await reply(itx, embed=embeds.ok("Mission alerts will be posted here after each daily reset, read with your account."))

    @app_commands.command(description="Turn off scheduled mission alerts for this server")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def alertstop(self, itx: discord.Interaction):
        self.bot.db.remove_channel(itx.guild_id)
        await reply(itx, embed=embeds.ok("Daily alerts are off for this server."))

    async def dm_all(self, job_name, job, title):
        for uid in self.bot.db.job_users(job_name):
            if not self.bot.allowed(uid):
                continue
            try:
                s = await session_for(self.bot, uid)
                text = await job(s)
                user = self.bot.get_user(uid) or await self.bot.fetch_user(uid)
                await user.send(embed=await embeds.make(s, text, Color.GREEN, title))
            except Exception:
                log.exception("%s failed for %s", title, uid)
            await asyncio.sleep(3)

    @tasks.loop(time=dt.time(0, 10, tzinfo=dt.timezone.utc))
    async def reset(self):
        await self.dm_all("auto", rewards.claim_daily, "Auto Daily")
        await self.dm_all("research", research.auto, "Auto Research")
        await self.dm_all("llamas", rewards.claim_llamas, "Auto Llamas")
        for cid, owner, kind in self.bot.db.channels():
            if not self.bot.allowed(owner):
                continue
            try:
                channel = self.bot.get_channel(cid)
                if channel:
                    s = await session_for(self.bot, owner)
                    world = await s.world()
                    if kind == "survivors":
                        found = alerts.rewards_by_zone(world, "Legendary survivors")
                        text = embeds.bullets([f"**{z}:** {n}" for z, n in found.items()]) or "None today."
                        title = "Legendary survivor alerts"
                    else:
                        text, title = alerts.vbuck_alerts(world), "V-Buck alerts"
                    await channel.send(embed=embeds.base(f"{E['LootLegend']} {title}", text, Color.YELLOW))
            except Exception:
                log.exception("Couldn't post alerts in %s", cid)

    @reset.before_loop
    async def before(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Automation(bot))
