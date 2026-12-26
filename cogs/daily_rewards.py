import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import Color, E
from core.epic import EpicError
from core.ui import reply, start
from stw import research, rewards


class Rewards(commands.Cog):
    @app_commands.command(description="Collect your available Save the World daily login reward")
    async def daily(self, itx: discord.Interaction):
        s = await start(itx)
        await reply(itx, embed=await embeds.make(s, await rewards.claim_daily(s), Color.GREEN, f"{E['SeasonXP']} Daily reward"))

    @app_commands.command(description="Collect available free llamas from the shop")
    async def llamas(self, itx: discord.Interaction):
        s = await start(itx)
        await reply(itx, embed=await embeds.make(s, await rewards.claim_llamas(s), Color.PINK, f"{E['LootLegend']} Free llamas"))

    @app_commands.command(description="Collect your daily reward, free llamas and research together")
    async def claimall(self, itx: discord.Interaction):
        s = await start(itx)
        embed = await embeds.make(s, color=Color.GREEN, title=f"{E['Check']} Claim all")
        for name, job in (("Daily", rewards.claim_daily), ("Llamas", rewards.claim_llamas),
                          ("Research", research.claim)):
            try:
                text = await job(s)
            except EpicError as e:
                text = str(e)
            embed.add_field(name=name, value=text[:1024], inline=False)
        await reply(itx, embed=embed)


async def setup(bot):
    await bot.add_cog(Rewards())
