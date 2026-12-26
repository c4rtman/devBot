from core.directory import directory, syntax
import math
import time

import discord
from discord import app_commands
from discord.ext import commands

import config
from core import embeds
from core.constants import E
from core.legal import ABOUT, terms_text
from core.ui import Owned, notice, reply

HIDDEN = {"Developer", "Administration"}


def welcome():
    embed = embeds.base(f"{E['WorldExplorer']} Welcome to devBot!", ABOUT)
    embed.set_thumbnail(url=config.AVATAR_URL)
    if config.WEBSITE_URL:
        embed.url = config.WEBSITE_URL
    return embed


def legal():
    return embeds.base(f"{E['Info']} Terms of Service", terms_text())


class HelpView(Owned):
    def __init__(self, uid, cogs):
        super().__init__(uid)
        self.cogs = cogs
        self.pick.options = [discord.SelectOption(label="Home", description="About devBot and terms")] + [
            discord.SelectOption(label=name, description=f"{len(cmds)} commands") for name, cmds in cogs.items()]

    @discord.ui.button(label="Quick start", style=discord.ButtonStyle.primary, row=1)
    async def quick(self, itx, button):
        embed = embeds.base("Homebase  /  Quick start",
                            "`/login`  Link your Epic account.\n\n`/quests`  Review daily objectives.\n\n"
                            "`/locker`  Browse Battle Royale cosmetics.\n\n`/settings privacy`  Set locker visibility.")
        await itx.response.edit_message(embeds=[embed], view=self)

    @discord.ui.button(label="Terms & privacy", row=1)
    async def terms(self, itx, button):
        await itx.response.edit_message(embeds=[legal()], view=self)

    @discord.ui.select(placeholder="Explore command categories", row=0)
    async def pick(self, itx, select):
        name = select.values[0]
        if name == "Home":
            return await itx.response.edit_message(embeds=[welcome(), legal()], view=self)
        lines = [f"`{syntax(c)}`\n{E['Reply']} {c.description}" for c in self.cogs[name]]
        embed = embeds.base(f"{E['Info']} {name}", "\n".join(lines))
        embed.set_footer(text="devBot   /   <required>   [optional]")
        embed.set_thumbnail(url=config.AVATAR_URL)
        await itx.response.edit_message(embeds=[embed], view=self)


class General(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def catalogue(self):
        return directory(self.bot)

    @app_commands.command(name="help", description="Browse commands by category and see which options they take")
    async def help_(self, itx: discord.Interaction):
        view = HelpView(itx.user.id, self.catalogue())
        await reply(itx, embed=welcome(), view=view, ephemeral=True)

    @app_commands.command(description="Read devBot's terms and account data policy")
    async def tos(self, itx: discord.Interaction):
        await reply(itx, embed=legal())

    @app_commands.command(description="Measure the bot's connection latency to Discord")
    async def ping(self, itx: discord.Interaction):
        shard = self.bot.get_shard(itx.guild.shard_id if itx.guild else 0)
        latency = shard.latency if shard else self.bot.latency
        shown = f"{latency * 1000:.0f} ms" if math.isfinite(latency) else "not measured yet"
        await notice(itx, embeds.ok(f"Shard **{shard.id if shard else 0}**: **{shown}**", "Pong"))

    @app_commands.command(description="Check Discord shard health, latency, server count and member totals")
    async def botstatus(self, itx: discord.Interaction):
        data = self.bot.stats()
        embed = embeds.base(f"{E['Technology']} devBot status",
                            f"**{data['online']}/{data['shard_count']}** shards online\n"
                            f"**{data['guilds']:,}** servers | **{data['members']:,}** members\n"
                            f"Up since <t:{data['started']}:R>")
        for s in data["shards"][:24]:
            ping = f"{s['latency']} ms" if s["latency"] is not None else "-"
            embed.add_field(name=f"{E['Check'] if s['online'] else E['Cross']} Shard {s['id']}",
                            value=f"{ping}\n{s['guilds']:,} servers\n{s['members']:,} members")
        await reply(itx, embed=embed)

    @app_commands.command(description="Get the link to add devBot to another Discord server")
    async def invite(self, itx: discord.Interaction):
        perms = discord.Permissions(send_messages=True, embed_links=True, attach_files=True,
                                    use_external_emojis=True, view_channel=True)
        url = discord.utils.oauth_url(self.bot.application_id, permissions=perms)
        await notice(itx, embeds.note(f"[Add devBot to your server]({url})", "Invite"))

    @app_commands.command(description="Open the devBot website and command directory")
    async def website(self, itx: discord.Interaction):
        url = config.WEBSITE_URL
        text = f"[Open the website]({url}) | [Status]({url}/status)" if url else "No public address is set yet."
        await notice(itx, embeds.note(text, "Website"))

    @app_commands.command(description="See how long devBot has been running since its last restart")
    async def uptime(self, itx: discord.Interaction):
        seconds = int(time.time() - self.bot.started)
        days, rest = divmod(seconds, 86400)
        await notice(itx, embeds.ok(f"{days}d {rest // 3600}h {rest % 3600 // 60}m", "Uptime"))


async def setup(bot):
    await bot.add_cog(General(bot))
