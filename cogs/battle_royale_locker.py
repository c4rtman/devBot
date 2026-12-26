from typing import Literal, Optional

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import Color
from core.ui import reply, start
from locker.cosmetics import style
from locker.owned import owned
from locker.views import BR, LockerView

Category = Literal["Outfits", "Back Blings", "Pickaxes", "Gliders", "Emotes", "Wraps"]
Rarity = Literal["common", "uncommon", "rare", "epic", "legendary", "mythic", "exotic", "marvel", "dc",
                 "dark", "icon", "starwars", "gaminglegends", "shadow", "slurp", "frozen", "lava"]


class Locker(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def show(self, itx, sections, rarity=None, sort="Rarity"):
        s = await start(itx)
        view = LockerView(itx.user.id, self.bot, s, sections, athena=await s.profile("athena"),
                          rarity=rarity, sort=sort)
        await view.send(itx)

    @app_commands.command(description="Generate a visual overview of your Battle Royale cosmetics")
    async def locker(self, itx: discord.Interaction, category: Category = "Outfits",
                     rarity: Optional[Rarity] = None, sort: Literal["Rarity", "Name"] = "Rarity"):
        await self.show(itx, [category, *(c for c in BR if c != category)], rarity, sort)

    @app_commands.command(description="Browse the outfits in your Battle Royale locker")
    async def skins(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Outfits"], rarity)

    @app_commands.command(description="Browse the harvesting tools in your locker")
    async def pickaxes(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Pickaxes"], rarity)

    @app_commands.command(description="Browse the emotes in your Battle Royale locker")
    async def emotes(self, itx: discord.Interaction, rarity: Optional[Rarity] = None):
        await self.show(itx, ["Emotes"], rarity)

    @app_commands.command(description="Count the cosmetics in your Battle Royale locker")
    async def lockercount(self, itx: discord.Interaction):
        s = await start(itx)
        athena, catalogue = await s.profile("athena"), await self.bot.cosmetics.load()
        lines = [f"**{c}:** {len(owned(athena, catalogue, c)):,}" for c in BR]
        await reply(itx, embed=await embeds.make(s, embeds.bullets(lines), title="Locker totals"))

    @app_commands.command(description="See which Battle Royale outfit you currently have equipped")
    async def equipped(self, itx: discord.Interaction):
        s = await start(itx)
        item = (await self.bot.cosmetics.load()).get((await s.skin_id()).lower())
        text = f"**{item['name']}**\n{item.get('description', '')}\nRarity: {style(item)}" if item else "Unknown outfit."
        embed = await embeds.make(s, text, Color.PINK, "Equipped outfit")
        embed.set_image(url=(item or {}).get("images", {}).get("icon") or await s.skin_icon())
        await reply(itx, embed=embed)

    @app_commands.command(description="Hide an owned cosmetic in your archive or restore it to your locker")
    async def archive(self, itx: discord.Interaction, name: str, archived: bool):
        s = await start(itx)
        wanted = {i["id"].lower() for i in await self.bot.cosmetics.by_name(name)}
        items = (await s.profile("athena"))["items"]
        ids = [k for k, v in items.items() if v.get("templateId", "").split(":")[-1].lower() in wanted]
        if not ids:
            return await reply(itx, embed=await embeds.info(s, "You don't own a cosmetic with that name."))
        await s.mcp("SetItemArchivedStatusBatch", "athena", {"itemIds": ids, "archived": archived})
        word = "Archived" if archived else "Unarchived"
        await reply(itx, embed=await embeds.success(s, f"{word} **{discord.utils.escape_markdown(name)}**."))


async def setup(bot):
    await bot.add_cog(Locker(bot))
