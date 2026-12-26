from typing import Literal, Optional

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import E
from core.ui import paginate, reply, start
from stw import homebase_extra as extra


async def fields(itx, s, title, blocks, empty):
    embed = await embeds.make(s, title=title, description="" if blocks else empty)
    for name, value in blocks:
        if len(embed) + len(value[:1024]) > 5800 or len(embed.fields) == 25:
            break
        embed.add_field(name=name, value=value[:1024], inline=True)
    await reply(itx, embed=embed)


class Homebase(commands.Cog):
    @app_commands.command(description="Check your gold, Perk-Up, evolution materials and XP balances")
    async def resources(self, itx: discord.Interaction,
                        group: Optional[Literal["Currency", "Perk-Up", "Evolution", "Experience"]] = None):
        s = await start(itx)
        await fields(itx, s, f"{E['LootLegend']} Resources", extra.resources(await s.profile(), group),
                     "No resources found.")

    @app_commands.command(description="Review the heroes assigned to your loadouts")
    async def loadouts(self, itx: discord.Interaction):
        s = await start(itx)
        await fields(itx, s, f"{E['Offense']} Hero loadouts", extra.loadouts(await s.profile()),
                     "No loadouts found.")

    @app_commands.command(description="See which survivors are assigned to each squad")
    async def squads(self, itx: discord.Interaction):
        s = await start(itx)
        await fields(itx, s, f"{E['PlaysWellWithOthers']} Survivor squads", extra.squads(await s.profile()),
                     "No survivors are slotted.")

    @app_commands.command(description="Check the time remaining on your active expeditions")
    async def expeditions(self, itx: discord.Interaction):
        s = await start(itx)
        lines = extra.expeditions(await s.profile(operation="ClientQuestLogin"))
        await paginate(itx, f"{E['WorldExplorer']} Expeditions", lines,
                       lambda text, title: embeds.make(s, text, title=title))

    @app_commands.command(description="List unopened llamas in your inventory")
    async def mychests(self, itx: discord.Interaction):
        s = await start(itx)
        await paginate(itx, f"{E['LootLegend']} Your llamas", extra.llamas(await s.profile()),
                       lambda text, title: embeds.make(s, text, title=title))

    @app_commands.command(description="Check how many items are in your collection book")
    async def collectionbook(self, itx: discord.Interaction):
        s = await start(itx)
        lines = []
        for label, profile in (("People", "collection_book_people0"), ("Schematics", "collection_book_schematics0")):
            book = await s.profile(profile)
            lines.append(f"**{label} slotted:** {len(book.get('items', {})):,}")
        await reply(itx, embed=await embeds.make(s, embeds.bullets(lines), title="Collection book"))

    @app_commands.command(description="Check your homebase name or enter a new one")
    async def homebasename(self, itx: discord.Interaction,
                           new_name: Optional[app_commands.Range[str, 3, 16]] = None):
        s = await start(itx)
        if new_name:
            await s.mcp("SetHomebaseName", "common_public", {"homebaseName": new_name})
            shown = discord.utils.escape_markdown(new_name)
            return await reply(itx, embed=await embeds.success(s, f"Homebase renamed to **{shown}**."))
        public = await s.profile("common_public")
        name = public["stats"]["attributes"].get("homebase_name") or "Not named yet"
        await reply(itx, embed=await embeds.info(s, discord.utils.escape_markdown(name), "Homebase name"))


async def setup(bot):
    await bot.add_cog(Homebase())
