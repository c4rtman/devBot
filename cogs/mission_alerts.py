import discord
from discord import app_commands
from typing import Literal

from discord.ext import commands

from core import embeds
from core.constants import Color, E
from core.epic import EpicError
from core.ui import reply, start
from stw import alerts, quests


class Missions(commands.Cog):
    @app_commands.command(description="Find today's missions with V-Buck rewards")
    async def vbuckalerts(self, itx: discord.Interaction):
        s = await start(itx)
        embed = await embeds.make(s, alerts.vbuck_alerts(await s.world()), Color.YELLOW, f"{E['LootLegend']} V-Buck alerts")
        await reply(itx, embed=embed, file=embeds.asset(embed, "images/vbuck.png"))

    @app_commands.command(description="Find missions offering Perk-Up, survivors, heroes or Storm Shards")
    async def alerts(self, itx: discord.Interaction,
                     reward: Literal["Perk-Up", "Legendary survivors", "Storm Shards", "Legendary heroes"]):
        s = await start(itx)
        found = alerts.rewards_by_zone(await s.world(), reward)
        lines = [f"**{zone}:** {n:,}" for zone, n in found.items()]
        await reply(itx, embed=await embeds.make(s, embeds.bullets(lines) or "None right now.", Color.YELLOW,
                                                 f"{reward} alerts"))

    @app_commands.command(description="Review your active daily Save the World quests")
    async def quests(self, itx: discord.Interaction):
        s = await start(itx)
        found = quests.daily_quests(await s.profile(operation="ClientQuestLogin"))
        text = "\n".join(f"{E['Reply']} **{n}.** `{q}`" for n, (_, q) in enumerate(found, 1))
        await reply(itx, embed=await embeds.make(s, text or "No active daily quests.", title=f"{E['SeasonXP']} Daily quests"))

    @app_commands.command(description="Replace a daily quest using its number from /quests")
    async def reroll(self, itx: discord.Interaction, number: app_commands.Range[int, 1, 10]):
        s = await start(itx)
        found = quests.daily_quests(await s.profile())
        if number > len(found):
            raise EpicError("No quest with that number.")
        await s.mcp("FortRerollDailyQuest", body={"questId": found[number - 1][0]})
        await reply(itx, embed=await embeds.success(s, "Quest replaced. Run /quests to see it."))


async def setup(bot):
    await bot.add_cog(Missions())
