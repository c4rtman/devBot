"""Cosmetic catalogue and icon cache (fortnite-api.com)."""
import asyncio
import time
from pathlib import Path

import aiohttp

from core.epic import EpicError

ICONS = Path(__file__).resolve().parent.parent / "data" / "icons"
TYPES = {"Outfits": "AthenaCharacter:", "Back Blings": "AthenaBackpack:", "Pickaxes": "AthenaPickaxe:",
         "Gliders": "AthenaGlider:", "Emotes": "AthenaDance:", "Wraps": "AthenaItemWrap:"}
RANK = ["common", "uncommon", "rare", "epic", "legendary", "mythic", "exotic"]
SERIES = {"MarvelSeries": "marvel", "DCUSeries": "dc", "CUBESeries": "dark", "CreatorCollabSeries": "icon",
          "ColumbusSeries": "starwars", "PlatformSeries": "gaminglegends", "ShadowSeries": "shadow",
          "SlurpSeries": "slurp", "FrozenSeries": "frozen", "LavaSeries": "lava"}


def style(item):
    series = (item.get("series") or {}).get("backendValue")
    return SERIES.get(series) or item.get("rarity", {}).get("value", "common")


class Cosmetics:
    def __init__(self, epic):
        self.epic, self.items, self.expires = epic, {}, 0
        self.limit = asyncio.Semaphore(8)
        self.lock = asyncio.Lock()

    async def load(self):
        async with self.lock:
            if time.time() < self.expires:
                return self.items
            try:
                async with self.epic.http.get("https://fortnite-api.com/v2/cosmetics/br") as r:
                    r.raise_for_status()
                    data = (await r.json())["data"]
            except (aiohttp.ClientError, TimeoutError, KeyError, ValueError) as e:
                raise EpicError("Couldn't load the cosmetic list.") from e
            self.items = {i["id"].lower(): i for i in data}
            self.expires = time.time() + 6 * 3600
            return self.items

    async def by_name(self, name):
        items = await self.load()
        return [i for i in items.values() if i["name"].lower() == name.strip().lower()]

    async def icon(self, item):
        ICONS.mkdir(parents=True, exist_ok=True)
        path = ICONS / f"{Path(item['id']).name.lower()}.png"
        bundled = ICONS.parents[1] / "assets" / "sources" / "RiftCheckerBot" / "cache" / path.name
        if bundled.is_file():
            return bundled
        if not path.exists():
            images = item.get("images", {})
            url = images.get("smallIcon") or images.get("icon")
            if not url:
                return None
            try:
                async with self.limit, self.epic.http.get(url) as r:
                    r.raise_for_status()
                    path.write_bytes(await r.read())
            except (aiohttp.ClientError, TimeoutError):
                return None
        return path
