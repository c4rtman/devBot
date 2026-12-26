"""Developer-only commands. These are the only replies that are private."""
import discord
from discord import app_commands
from discord.ext import commands

import config
from core import embeds
from core.constants import E
from core.ui import notice


class Dev(commands.Cog, name="Developer"):
    def __init__(self, bot):
        self.bot = bot

    async def gate(self, itx) -> bool:
        if itx.user.id in config.DEV_IDS:
            return True
        await notice(itx, embeds.error("Only devBot developers can use this."), ephemeral=True)
        return False

    async def done(self, itx, text, title):
        await itx.response.send_message(embed=embeds.ok(text, title), ephemeral=True)

    @app_commands.command(description="Grant a Discord user access during a whitelist cycle")
    async def whitelist(self, itx: discord.Interaction, user: discord.User):
        if await self.gate(itx):
            self.bot.db.whitelist_add(user.id, itx.user.id)
            extra = "" if self.bot.db.cycle_active() else "\nThe cycle is off. Use `/whiteliststart` to enforce it."
            await self.done(itx, f"{user.mention} is whitelisted.{extra}", "Whitelisted")

    @app_commands.command(description="Remove a Discord user from the whitelist")
    async def whiteliststop(self, itx: discord.Interaction, user: discord.User):
        if await self.gate(itx):
            found = self.bot.db.whitelist_remove(user.id)
            if user.id in config.DEV_IDS:
                text = f"{user.mention} is a developer, so they keep access."
            else:
                text = f"{user.mention} was removed." if found else f"{user.mention} wasn't on the list."
            await self.done(itx, text, "Whitelist updated")

    @app_commands.command(description="Restrict devBot access to whitelisted users")
    async def whiteliststart(self, itx: discord.Interaction):
        if await self.gate(itx):
            self.bot.db.set_cycle(True)
            await self.done(itx, f"Only developers and **{len(self.bot.db.whitelisted())}** whitelisted "
                                 "users can use devBot now.", "Cycle started")

    @app_commands.command(description="End restricted access and reopen devBot to eligible users")
    async def whitelistend(self, itx: discord.Interaction):
        if await self.gate(itx):
            self.bot.db.set_cycle(False)
            await self.done(itx, "Everyone can use devBot again. The list is saved for next time.", "Cycle ended")

    @app_commands.command(description="List Discord users with whitelist access")
    async def whitelisted(self, itx: discord.Interaction):
        if await self.gate(itx):
            ids = self.bot.db.whitelisted()
            text = "\n".join(f"{E['Reply']} <@{i}> `{i}`" for i in ids) or "Nobody yet."
            state = "on" if self.bot.db.cycle_active() else "off"
            await self.done(itx, text[:3900], f"Whitelist | cycle {state} | {len(ids)}")

    @commands.command(help="Sync Discord slash commands for the configured server or global scope")
    async def sync(self, ctx):
        if ctx.author.id not in config.DEV_IDS:
            raise commands.CheckFailure()
        await ctx.send(embed=embeds.ok(f"Synced {len(await self.bot.sync_commands())} commands."),
                       delete_after=config.NOTICE_TTL)


async def setup(bot):
    await bot.add_cog(Dev(bot))
