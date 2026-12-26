"""Save the World locker cards."""
import asyncio
import io
import math
from pathlib import Path

import aiohttp
from PIL import Image, ImageDraw

import config
from core.constants import ASSETS

from .render import COLORS, font

ICONS = ASSETS / "stw_icons"
W, H, COLS, GAP, TOP, PER_PAGE = 200, 230, 6, 12, 110, 30


def star(draw, cx, cy, r, fill):
    points = [(cx + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5),
               cy - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5)) for i in range(10)]
    draw.polygon(points, fill=fill)


def wrap(draw, text, size, width):
    lines = [""]
    for word in text.split():
        trial = f"{lines[-1]} {word}".strip()
        if draw.textlength(trial, font=font(size)) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    if len(lines) > 2:
        lines = [lines[0], lines[1] + "..."]
    for i, line in enumerate(lines):
        while len(line) > 4 and draw.textlength(line, font=font(size)) > width:
            line = line[:-4] + "..."
        lines[i] = line
    return lines


def icon_for(entry):
    if not entry["image"]:
        return None
    path = ICONS / f"{Path(entry['image']).name}.png"
    return path if path.exists() else None


async def fetch_icons(http, entries):
    if not config.STW_ICON_BASE_URL:
        return
    ICONS.mkdir(parents=True, exist_ok=True)
    limit = asyncio.Semaphore(8)

    async def one(name):
        path = ICONS / f"{name}.png"
        if path.exists():
            return
        try:
            async with limit, http.get(f"{config.STW_ICON_BASE_URL}/{name}.png") as r:
                if r.status == 200 and r.content_type.startswith("image/"):
                    path.write_bytes(await r.read())
        except (aiohttp.ClientError, TimeoutError):
            pass

    await asyncio.gather(*(one(n) for n in {Path(e["image"]).name for e in entries if e["image"]}))


def card(entry):
    accent = COLORS[entry["rarity"]]
    img = Image.new("RGBA", (W, H), (23, 26, 38))
    shade = Image.linear_gradient("L").resize((W, H))
    img.paste(Image.new("RGBA", (W, H), accent), (0, 0), shade.point(lambda v: int(v * .75)))
    draw = ImageDraw.Draw(img)
    path = icon_for(entry)
    if path:
        with Image.open(path) as art:
            art = art.convert("RGBA")
            art.thumbnail((140, 140))
            img.alpha_composite(art, ((W - art.width) // 2, 14 + (140 - art.height) // 2))
    else:
        draw.ellipse((52, 34, 148, 130), fill=(15, 17, 25), outline=accent, width=5)
        initials = "".join(w[0] for w in entry["name"].split()[:2] if w[0].isalnum()).upper() or "?"
        draw.text((W / 2, 82), initials, font=font(38), fill="white", anchor="mm")
    draw.rectangle((0, H - 78, W, H), fill=(15, 17, 25))
    draw.rectangle((0, H - 78, W, H - 74), fill=accent)
    for i, line in enumerate(wrap(draw, entry["name"], 17, W - 14)):
        draw.text((W / 2, H - 60 + i * 19), line, font=font(17), fill="white", anchor="mm")
    draw.text((10, H - 14), f"Lv {entry['level']}", font=font(14), fill=(201, 205, 224), anchor="lm")
    for i in range(entry["tier"]):
        star(draw, W - 14 - i * 16, H - 14, 7, (255, 211, 77))
    return img


def page(entries, title, subtitle):
    rows = max(1, -(-len(entries) // COLS))
    width, height = COLS * (W + GAP) + GAP, TOP + rows * (H + GAP) + GAP
    sheet = Image.new("RGBA", (width, height), (11, 13, 20))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, width, 6), fill=(234, 33, 71))
    draw.text((GAP + 6, 46), title, font=font(40), fill="white", anchor="lm")
    draw.text((GAP + 6, 86), subtitle, font=font(20), fill=(154, 160, 189), anchor="lm")
    for n, entry in enumerate(entries):
        sheet.alpha_composite(card(entry), (GAP + n % COLS * (W + GAP), TOP + n // COLS * (H + GAP)))
    out = io.BytesIO()
    sheet.convert("RGB").save(out, "JPEG", quality=88)
    out.seek(0)
    return out
