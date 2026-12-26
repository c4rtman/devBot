import io
import json
import zlib
from base64 import urlsafe_b64encode
from pathlib import Path
from typing import Literal, Optional

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.epic import EpicError
from core.ui import reply, start
from locker.cosmetics import style
from locker.owned import owned
from locker.views import BR, LockerView

SETS = Path(__file__).resolve().parent.parent / "data" / "locker_sets.json"


async def everything(bot, athena):
    catalogue = await bot.cosmetics.load()
    return [item for category in BR for item in owned(athena, catalogue, category)]


class LockerPlus(commands.Cog, name="Locker Extras"):
    group = app_commands.Group(name="lockerplus", description="Special locker views")

    def __init__(self, bot):
        self.bot = bot

    async def session_and_athena(self, itx, player):
        s = await start(itx)
        if player and player.id != itx.user.id:
            creds = self.bot.db.get_auth(player.id)
            if not creds or not self.bot.db.pref(player.id, "public"):
                raise EpicError("That member has no linked account or keeps their locker private.")
            s = await self.bot.epic.session(player.id, creds)
        return s, await s.profile("athena")

    @group.command(description="Filter your locker for exclusives, Crew items or both")
    async def special(self, itx: discord.Interaction, kind: Literal["exclusives", "crew", "all special"],
                      player: Optional[discord.User] = None):
        s, athena = await self.session_and_athena(itx, player)
        sets = json.loads(SETS.read_text())
        wanted = set(sets.get(kind) or sets["exclusives"] + sets["crew"])
        found = [i for i in await everything(self.bot, athena) if i["id"].lower() in wanted]
        if not found:
            raise EpicError("No matching cosmetics in this locker.")
        label = kind.title()
        view = LockerView(itx.user.id, self.bot, s, [label], athena=athena)
        view.cache[label] = found
        await view.send(itx)

    @group.command(description="Export a Battle Royale cosmetic collection as a text file")
    async def text(self, itx: discord.Interaction, player: Optional[discord.User] = None):
        s, athena = await self.session_and_athena(itx, player)
        rows = [f"{style(i):<14} {i['name']}" for i in await everything(self.bot, athena)]
        await reply(itx, embed=await embeds.success(s, f"Exported **{len(rows):,}** cosmetics."),
                    file=discord.File(io.BytesIO("\n".join(rows).encode()), "locker.txt"))

    @group.command(description="Open your cosmetic collection in the fortnite.gg locker viewer")
    async def fngg(self, itx: discord.Interaction):
        s, athena = await self.session_and_athena(itx, None)
        async with self.bot.epic.http.get("https://fortnite.gg/api/items.json") as r:
            if r.status != 200:
                raise EpicError("fortnite.gg did not return its item list.")
            table = {k.lower(): int(v) for k, v in (await r.json(content_type=None)).items()}
        names = (v.get("templateId", "").split(":")[-1].lower() for v in athena.get("items", {}).values())
        ids = sorted({table[n] for n in names if n in table})
        if not ids:
            raise EpicError("Nothing in this locker could be matched.")
        steps = [ids[0]] + [b - a for a, b in zip(ids, ids[1:])]
        raw = f"{athena.get('created', '')},{','.join(map(str, steps))}".encode()
        packer = zlib.compressobj(wbits=-15)
        encoded = urlsafe_b64encode(packer.compress(raw) + packer.flush()).decode()
        url = f"https://fortnite.gg/my-locker?items={encoded}"
        if len(url) <= 512:
            view = discord.ui.View()
            view.add_item(discord.ui.Button(label="Open locker", url=url))
            return await reply(itx, embed=await embeds.success(s, "Your locker link is ready."), view=view)
        await reply(itx, embed=await embeds.success(s, "Your link is attached."),
                    file=discord.File(io.BytesIO(url.encode()), "fortnitegg-link.txt"))


async def setup(bot):
    await bot.add_cog(LockerPlus(bot))
