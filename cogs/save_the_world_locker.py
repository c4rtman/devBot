import io
from typing import Literal, Optional

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.ui import paginate, reply, start
from locker.views import BR, STW, LockerView
from stw import items

Rarity = Literal["common", "uncommon", "rare", "epic", "legendary", "mythic"]
Category = Literal["Heroes", "Ranged", "Melee", "Traps", "Survivors", "Defenders"]


class StwLocker(commands.Cog, name="STW Locker"):
    def __init__(self, bot):
        self.bot = bot

    async def show(self, itx, sections, rarity=None, search=None, sort="Rarity"):
        s = await start(itx)
        view = LockerView(itx.user.id, self.bot, s, sections, campaign=await s.profile(),
                          rarity=rarity, search=search, sort=sort)
        await view.send(itx)

    @app_commands.command(description="Generate images of your complete Save the World collection")
    async def stwlocker(self, itx: discord.Interaction, category: Category = "Heroes",
                        rarity: Optional[Rarity] = None, sort: Literal["Rarity", "Name"] = "Rarity"):
        await self.show(itx, [category, *(c for c in STW if c != category)], rarity, sort=sort)

    @app_commands.command(description="Generate locker images for both Save the World and Battle Royale")
    async def fulllocker(self, itx: discord.Interaction):
        s = await start(itx)
        view = LockerView(itx.user.id, self.bot, s, [*STW, *BR], athena=await s.profile("athena"),
                          campaign=await s.profile())
        await view.send(itx)

    @app_commands.command(description="Browse your Save the World heroes as cards")
    async def heroes(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Heroes"], rarity)

    @app_commands.command(description="Browse your ranged and melee weapon cards")
    async def weapons(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Ranged", "Melee"], rarity)

    @app_commands.command(description="Browse your trap schematic cards")
    async def traps(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Traps"], rarity)

    @app_commands.command(description="Browse your Save the World survivor cards")
    async def survivors(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Survivors"], rarity)

    @app_commands.command(description="Browse your Save the World defenders as cards")
    async def defenders(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Defenders"], rarity)

    @app_commands.command(description="Find an item by name in your Save the World collection")
    async def search(self, itx: discord.Interaction, name: app_commands.Range[str, 2, 60]):
        s = await start(itx)
        found = items.collection(await s.profile(), search=name)
        await paginate(itx, f"Search results ({len(found)})",
                       [f"{items.label(e)} | {e['category']}" for e in found],
                       lambda text, title: embeds.make(s, text, title=title))

    @app_commands.command(description="Export your Save the World locker as a text file")
    async def stwexport(self, itx: discord.Interaction):
        s = await start(itx)
        found = items.collection(await s.profile())
        rows = [f"{e['category']:<10} {e['rarity']:<10} Lv{e['level']:<4} T{e['tier']}  {e['name']}" for e in found]
        file = discord.File(io.BytesIO("\n".join(rows).encode()), "stw-locker.txt")
        await reply(itx, embed=await embeds.success(s, f"Exported **{len(found):,}** items.", "Export ready"),
                    file=file)


async def setup(bot):
    await bot.add_cog(StwLocker(bot))
