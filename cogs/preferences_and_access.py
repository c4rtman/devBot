import io
import json
import re
from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

import config
from core import embeds
from core.ui import notice, reply, session_for


class Settings(commands.Cog, name="Settings"):
    settings = app_commands.Group(name="settings", description="Your devBot preferences")

    def __init__(self, bot):
        self.bot = bot

    @settings.command(description="Customize your embed accent using a six-digit hex color")
    async def color(self, itx: discord.Interaction, value: app_commands.Range[str, 6, 7]):
        value = value[-6:]
        if not re.fullmatch(r"[0-9a-fA-F]{6}", value):
            return await notice(itx, embeds.error("Enter six hex digits, for example 8B6CFF."))
        self.bot.db.set_pref(itx.user.id, "color", int(value, 16))
        await reply(itx, embed=embeds.base("Colour saved", "New embeds use this accent.", int(value, 16)))

    @settings.command(description="Choose who can view your Battle Royale locker")
    async def privacy(self, itx: discord.Interaction, locker: Literal["public", "private"]):
        self.bot.db.set_pref(itx.user.id, "public", locker == "public")
        await reply(itx, embed=embeds.ok(f"Your locker is now **{locker}**."))


class Administration(commands.Cog, name="Administration"):
    admin = app_commands.Group(name="admin", description="Developer only")

    def __init__(self, bot):
        self.bot = bot

    async def interaction_check(self, itx):
        if itx.user.id in config.DEV_IDS:
            return True
        raise app_commands.CheckFailure("Only devBot developers can use this.")

    @admin.command(description="Deny or restore a Discord user's access to devBot")
    async def blacklist(self, itx: discord.Interaction, user: discord.User, blocked: bool):
        self.bot.db.set_pref(user.id, "blacklisted", blocked)
        state = "blocked" if blocked else "unblocked"
        await itx.response.send_message(embed=embeds.ok(f"{user.mention} is {state}."), ephemeral=True)

    @admin.command(description="Check or change a Discord user's access tier")
    async def tier(self, itx: discord.Interaction, user: discord.User,
                   value: Literal["check", "standard", "premium", "partner"] = "check"):
        if value != "check":
            self.bot.db.set_pref(user.id, "tier", value)
        current = self.bot.db.pref(user.id, "tier", "standard")
        await itx.response.send_message(embed=embeds.ok(f"{user.mention}: **{current}**"), ephemeral=True)

async def setup(bot):
    await bot.add_cog(Settings(bot))
    await bot.add_cog(Administration(bot))
