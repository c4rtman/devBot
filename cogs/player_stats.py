import datetime as dt

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import E
from core.ui import reply, start
from stw import homebase, research
from stw.profile import find


class Profile(commands.Cog):
    @app_commands.command(description="View your Save the World player profile")
    async def profile(self, itx: discord.Interaction):
        s = await start(itx)
        campaign = await s.profile()
        attrs = campaign["stats"]["attributes"]
        levels = attrs.get("research_levels", {})
        embed = await embeds.make(s, title=f"{E['Fortitude']} Commander profile")
        maxed = " (MAX)" if attrs.get("rewards_claimed_post_max_level") else ""
        embed.add_field(name="Commander Level", value=f"{attrs.get('level', '?')}{maxed}", inline=False)
        embed.add_field(name="Storm Shields", value=homebase.outposts(await s.profile("metadata")), inline=False)
        embed.add_field(name="Research", inline=False,
                        value=" ".join(f"{E[n.title()]} {levels.get(n, 0)}" for n in research.STATS))
        embed.add_field(name="Achievements", value=homebase.achievements(campaign), inline=False)
        embed.set_thumbnail(url=await s.skin_icon())
        await reply(itx, embed=embed)

    @app_commands.command(description="Check your V-Buck balances")
    async def vbucks(self, itx: discord.Interaction):
        s = await start(itx)
        core = await s.profile("common_core")
        attrs = core["stats"]["attributes"]
        kinds = {"mtxcomplimentary": "Epic Games & Refunds", "mtxgiveaway": "Battle Pass & Challenges",
                 "mtxpurchased": "Purchased"}
        lines, total = [], 0
        for item in find(core, "Currency:Mtx").values():
            kind = item["templateId"].split(":")[1].lower()
            label = kinds.get(kind, kind)
            if kind == "mtxpurchased":
                label = f"{item.get('attributes', {}).get('platform', '')} {label}".strip()
            total += item.get("quantity", 0)
            lines.append(f"**{item.get('quantity', 0):,}** - {label}")
        embed = await embeds.make(s, title=f"{E['LootLegend']} V-Bucks")
        embed.add_field(name="Platform", value=attrs.get("current_mtx_platform", "?"))
        embed.add_field(name=f"Amounts - {total:,}", value="\n".join(lines)[:1024] or "None", inline=False)
        await reply(itx, embed=embed, file=embeds.asset(embed, "images/vbuck.png"))

    @app_commands.command(description="Check the XP you earned from Save the World accolades")
    async def accolades(self, itx: discord.Interaction):
        s = await start(itx)
        item = next(iter(find(await s.profile(), "Token:stw_accolade_tracker").values()), None)
        if not item:
            return await reply(itx, embed=await embeds.info(s, "You have no accolades yet."))
        attrs = item.get("attributes", {})
        updated = attrs.get("last_update", "")
        stale = not updated.startswith(dt.datetime.now(dt.timezone.utc).date().isoformat())
        daily = 0 if stale else attrs.get("daily_xp", 0)
        embed = await embeds.make(s, title=f"{E['SeasonXP']} STW accolades")
        embed.add_field(name="XP Earned Today", value=f"{E['SeasonXP']} {daily:,}", inline=False)
        embed.add_field(name="Last Update", value=f"{updated[:16].replace('T', ' ')} UTC", inline=False)
        embed.add_field(name="XP Cap Reached", value=E["Check"] if daily >= 368000 else E["Cross"])
        await reply(itx, embed=embed, file=embeds.asset(embed, "fortniteXp.png"))

    @app_commands.command(description="Review your heroes, survivors, schematics and resource totals")
    async def inventory(self, itx: discord.Interaction):
        s = await start(itx)
        embed = await embeds.make(s, homebase.inventory(await s.profile()), title=f"{E['TalentedBuilder']} Homebase inventory")
        await reply(itx, embed=embed, file=embeds.asset(embed, "survivors.png", False))


async def setup(bot):
    await bot.add_cog(Profile())
