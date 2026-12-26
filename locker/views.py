"""One image viewer for both lockers, with a category menu and page buttons."""
import asyncio

import discord

import config
from core import embeds
from core.constants import Color, E
from core.ui import Owned
from stw import items as stw_items

from . import render, stw_render
from .owned import owned

BR = ("Outfits", "Back Blings", "Pickaxes", "Gliders", "Emotes", "Wraps")
STW = stw_items.CATEGORIES
RENDERS = asyncio.Semaphore(3)


class LockerView(Owned):
    def __init__(self, uid, bot, session, sections, athena=None, campaign=None,
                 rarity=None, sort="Rarity", search=None):
        super().__init__(uid)
        self.bot, self.session, self.athena, self.campaign = bot, session, athena, campaign
        self.rarity, self.sort, self.search = rarity, sort, search
        self.section, self.index, self.cache = sections[0], 0, {}
        if len(sections) > 1:
            self.pick.options = [discord.SelectOption(label=s, description=self.kind(s), default=s == self.section)
                                 for s in sections]
        else:
            self.remove_item(self.pick)

    @staticmethod
    def kind(section):
        return "Save the World" if section in STW else "Battle Royale"

    async def entries(self):
        if self.section not in self.cache:
            if self.section in STW:
                found = stw_items.collection(self.campaign, self.section, self.rarity, self.search)
                if self.sort == "Name":
                    found.sort(key=lambda e: e["name"].lower())
            else:
                catalogue = await self.bot.cosmetics.load()
                found = owned(self.athena, catalogue, self.section, self.rarity, self.sort)
            self.cache[self.section] = found
        return self.cache[self.section]

    async def build(self):
        entries = await self.entries()
        stw = self.section in STW
        size = stw_render.PER_PAGE if stw else render.PER_PAGE
        last = max(0, (len(entries) - 1) // size)
        self.index = min(self.index, last)
        self.previous.disabled = self.index == 0
        self.next.disabled = self.index == last
        embed = await embeds.make(self.session, color=Color.STORM,
                                  title=f"{E['WorldExplorer']} {self.kind(self.section)} | {self.section}")
        embed.set_footer(text=f"devBot | Page {self.index + 1}/{last + 1} | {len(entries):,} items",
                         icon_url=config.AVATAR_URL)
        if not entries:
            embed.description = "Nothing here with those filters."
            return embed, None
        chunk = entries[self.index * size:][:size]
        async with RENDERS:
            if stw:
                await stw_render.fetch_icons(self.bot.epic.http, chunk)
                image = await asyncio.to_thread(
                    stw_render.page, chunk, f"{self.session.name}'s {self.section}",
                    f"{len(entries):,} owned | page {self.index + 1} of {last + 1}")
            else:
                icons = await asyncio.gather(*(self.bot.cosmetics.icon(i) for i in chunk))
                image = await asyncio.to_thread(render.page, list(zip(chunk, icons)),
                                                f"{self.session.name}'s {self.section} ({len(entries)})")
        embed.set_image(url="attachment://locker.jpg")
        return embed, discord.File(image, "locker.jpg")

    async def refresh(self, itx):
        await itx.response.defer()
        embed, file = await self.build()
        await itx.edit_original_response(embed=embed, attachments=[file] if file else [], view=self)

    async def send(self, itx):
        embed, file = await self.build()
        await itx.followup.send(embed=embed, view=self, **({"file": file} if file else {}))

    @discord.ui.select(placeholder="Choose a section", row=0)
    async def pick(self, itx, select):
        self.section, self.index = select.values[0], 0
        for option in select.options:
            option.default = option.value == self.section
        await self.refresh(itx)

    @discord.ui.button(label="Previous", emoji="◀️", row=1)
    async def previous(self, itx, button):
        self.index = max(0, self.index - 1)
        await self.refresh(itx)

    @discord.ui.button(label="Next", emoji="▶️", row=1)
    async def next(self, itx, button):
        self.index += 1
        await self.refresh(itx)
