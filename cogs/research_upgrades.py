from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import Color, E
from core.ui import reply, start
from stw import research


class Research(commands.Cog):
    @app_commands.command(name="research", description="Collect available research points from your homebase")
    async def claim(self, itx: discord.Interaction):
        s = await start(itx)
        await reply(itx, embed=await embeds.make(s, await research.claim(s), Color.BLUE, f"{E['Research']} Research"))

    @app_commands.command(description="Spend research points to improve one homebase stat")
    async def upgrade(self, itx: discord.Interaction,
                      stat: Literal["fortitude", "offense", "resistance", "technology"]):
        s = await start(itx)
        await research.upgrade(s, stat)
        await reply(itx, embed=await embeds.success(s, research.summary(*await research.state(s)), "Upgraded"))


async def setup(bot):
    await bot.add_cog(Research())
