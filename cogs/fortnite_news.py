"""Public Fortnite info. No login needed."""
import datetime as dt
from typing import Literal

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import Color, E
from core.epic import EpicError
from core.ui import paginate, reply

API = "https://fortnite-api.com"


class Fortnite(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get(self, url, **params):
        try:
            async with self.bot.epic.http.get(url, params=params) as r:
                if r.status == 404:
                    raise EpicError("Nothing found.")
                r.raise_for_status()
                return await r.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as e:
            raise EpicError("That service didn't answer. Try again shortly.") from e

    async def plain(self, text, title):
        return embeds.base(title, text)

    @app_commands.command(description="Browse today's Battle Royale shop offers")
    async def shop(self, itx: discord.Interaction):
        await itx.response.defer()
        data = (await self.get(f"{API}/v2/shop"))["data"]
        lines = []
        for entry in data.get("entries") or []:
            items = entry.get("brItems") or entry.get("cars") or entry.get("instruments") or []
            tracks = entry.get("tracks") or []
            name = ((entry.get("bundle") or {}).get("name") or (items[0].get("name") if items else None)
                    or (tracks[0].get("title") if tracks else None))
            if name:
                lines.append(f"**{name}** | {entry.get('finalPrice', 0):,} V-Bucks")
        await paginate(itx, f"{E['LootLegend']} Item shop", list(dict.fromkeys(lines)), self.plain)

    @app_commands.command(description="Read the latest Save the World or Battle Royale news")
    async def news(self, itx: discord.Interaction, mode: Literal["Save the World", "Battle Royale"] = "Save the World"):
        await itx.response.defer()
        data = (await self.get(f"{API}/v2/news/{'stw' if mode == 'Save the World' else 'br'}"))["data"]
        posts = data.get("messages") or data.get("motds") or []
        if not posts:
            raise EpicError("There's no news right now.")
        out = []
        for post in posts[:4]:
            embed = embeds.base(post.get("title", "News")[:256], post.get("body", ""))
            if post.get("image"):
                embed.set_thumbnail(url=post["image"])
            out.append(embed)
        await reply(itx, embeds=out)

    @app_commands.command(description="Search the cosmetic catalogue for an outfit, pickaxe or emote")
    async def cosmetic(self, itx: discord.Interaction, name: app_commands.Range[str, 2, 60]):
        await itx.response.defer()
        item = (await self.get(f"{API}/v2/cosmetics/br/search", name=name, matchMethod="contains"))["data"]
        embed = embeds.base(item["name"], item.get("description"))
        embed.add_field(name="Type", value=item.get("type", {}).get("displayValue", "?"))
        embed.add_field(name="Rarity", value=item.get("rarity", {}).get("displayValue", "?"))
        intro = (item.get("introduction") or {}).get("text")
        if intro:
            embed.add_field(name="Introduced", value=intro, inline=False)
        images = item.get("images", {})
        if images.get("icon") or images.get("smallIcon"):
            embed.set_image(url=images.get("icon") or images["smallIcon"])
        await reply(itx, embed=embed)

    @app_commands.command(description="Browse cosmetics introduced in the latest Fortnite update")
    async def newcosmetics(self, itx: discord.Interaction):
        await itx.response.defer()
        items = (await self.get(f"{API}/v2/cosmetics/new"))["data"].get("items", {}).get("br") or []
        lines = [f"**{i['name']}** | {i.get('type', {}).get('displayValue', '')}" for i in items]
        await paginate(itx, f"{E['SeasonXP']} New cosmetics", lines, self.plain)

    @app_commands.command(name="map", description="View the current Battle Royale island map")
    async def map_(self, itx: discord.Interaction):
        await itx.response.defer()
        data = (await self.get(f"{API}/v1/map"))["data"]
        embed = embeds.base(f"{E['WorldExplorer']} Battle Royale map")
        embed.set_image(url=data["images"]["pois"])
        await reply(itx, embed=embed)

    @app_commands.command(description="Look up a Support-A-Creator code")
    async def creatorcode(self, itx: discord.Interaction, code: app_commands.Range[str, 2, 32]):
        await itx.response.defer()
        data = (await self.get(f"{API}/v2/creatorcode", name=code))["data"]
        await reply(itx, embed=embeds.base(
            f"{E['PlaysWellWithOthers']} {data.get('code', code)}",
            f"Owner: **{data.get('account', {}).get('name', '?')}**\nStatus: **{data.get('status', '?')}**"))

    @app_commands.command(description="Check whether Fortnite services are online")
    async def serverstatus(self, itx: discord.Interaction):
        await itx.response.defer()
        data = await self.get("https://status.epicgames.com/api/v2/summary.json")
        parts = data.get("components", [])
        group = next((c["id"] for c in parts if c["name"] == "Fortnite"), None)
        lines = [f"{E['Check'] if c['status'] == 'operational' else E['Cross']} **{c['name']}**: "
                 f"{c['status'].replace('_', ' ')}" for c in parts if group and c.get("group_id") == group]
        await reply(itx, embed=embeds.base(
            f"{E['Technology']} Fortnite status", "\n".join(lines) or data.get("status", {}).get("description"),
            Color.GREEN if all("operational" in x for x in lines) else Color.YELLOW))

    @app_commands.command(description="Check the countdown to the next daily and weekly resets")
    async def timers(self, itx: discord.Interaction):
        now = dt.datetime.now(dt.timezone.utc)
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(days=1)
        thursday = midnight + dt.timedelta(days=(3 - midnight.weekday()) % 7)
        await reply(itx, embed=embeds.base(
            f"{E['Info']} Reset timers",
            embeds.bullets([f"**Daily:** <t:{int(midnight.timestamp())}:R>",
                            f"**Weekly (Thursday):** <t:{int(thursday.timestamp())}:R>"])))


async def setup(bot):
    await bot.add_cog(Fortnite(bot))
