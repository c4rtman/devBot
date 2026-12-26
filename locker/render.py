"""Draws a locker page using the rarity overlays from Koex."""
import io
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from core.constants import ASSETS

from .cosmetics import style

TILE, TALL, COLS, GAP, TOP, PER_PAGE = 160, 200, 8, 8, 70, 48
OVERLAYS = ASSETS / "fishstick" / "overlays"
COLORS = {"common": (138, 143, 148), "uncommon": (79, 155, 46), "rare": (33, 120, 196), "epic": (139, 63, 196),
          "legendary": (200, 119, 42), "mythic": (201, 162, 39), "exotic": (42, 167, 181), "marvel": (163, 32, 34),
          "dc": (34, 70, 122), "dark": (122, 31, 107), "icon": (31, 143, 153), "starwars": (27, 42, 74),
          "gaminglegends": (59, 42, 134), "shadow": (68, 68, 68), "slurp": (16, 138, 148), "frozen": (109, 169, 201),
          "lava": (181, 72, 29)}


@lru_cache
def font(size):
    for name in ("font.otf", "font.ttf"):
        path = ASSETS / "fonts" / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size)


@lru_cache
def overlay(name):
    path = OVERLAYS / f"{name}.png"
    if not path.exists():
        path = OVERLAYS / "common.png"
    return Image.open(path).convert("RGBA").resize((TILE, TALL))


def tile(item, icon):
    key = style(item)
    img = Image.new("RGBA", (TILE, TALL), COLORS.get(key, COLORS["common"]))
    if icon:
        with Image.open(icon) as art:
            img.alpha_composite(art.convert("RGBA").resize((TALL, TALL)).crop((20, 0, 180, TALL)))
    img.alpha_composite(overlay(key))
    draw = ImageDraw.Draw(img)
    name, size = item["name"].upper(), 17
    while size > 9 and draw.textlength(name, font=font(size)) > TILE - 10:
        size -= 1
    draw.text((TILE / 2, TALL - 24), name, font=font(size), fill="white", anchor="mm")
    return img


def page(entries, title):
    rows = max(1, -(-len(entries) // COLS))
    width, height = COLS * (TILE + GAP) + GAP, TOP + rows * (TALL + GAP) + GAP
    sheet = Image.new("RGBA", (width, height), (16, 19, 31))
    ImageDraw.Draw(sheet).text((width / 2, TOP / 2), title.upper(), font=font(34), fill="white", anchor="mm")
    for n, (item, icon) in enumerate(entries):
        sheet.alpha_composite(tile(item, icon), (GAP + n % COLS * (TILE + GAP), TOP + n // COLS * (TALL + GAP)))
    out = io.BytesIO()
    sheet.convert("RGB").save(out, "JPEG", quality=88)
    out.seek(0)
    return out
