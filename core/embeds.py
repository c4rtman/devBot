import datetime as dt

import discord

import config

from .constants import ASSETS, Color, E


def base(title=None, description=None, color=Color.STORM):
    embed = discord.Embed(title=title, description=(description or "")[:4000] or None, color=color,
                          timestamp=dt.datetime.now(dt.timezone.utc))
    embed.set_footer(text="devBot  •  Homebase  /  v2.0", icon_url=config.AVATAR_URL)
    return embed


async def make(session, description="", color=Color.STORM, title=None):
    if color == Color.STORM:
        color = getattr(session, "color", None) or color
    embed = base(title, description, color)
    embed.set_author(name=f"{session.name}  •  Signed in", icon_url=await session.skin_icon())
    return embed


async def success(session, text, title="Completed"):
    return await make(session, text, Color.GREEN, f"{E['Check']}  {title}")


async def info(session, text, title="Information"):
    return await make(session, text, Color.BLUE, f"{E['Info']}  {title}")


def note(text, title="Information"):
    return base(f"{E['Info']}  {title}", text, Color.BLUE)


def ok(text, title="Completed"):
    return base(f"{E['Check']}  {title}", text, Color.GREEN)


def error(text):
    return base(f"{E['Cross']}  Request not completed", text, Color.RED)


def bullets(lines):
    return "\n".join(f"{E['Reply']} {line}" for line in lines)


def asset(embed, name, thumbnail=True):
    file = discord.File(ASSETS / name, filename=name.split("/")[-1])
    url = f"attachment://{file.filename}"
    embed.set_thumbnail(url=url) if thumbnail else embed.set_image(url=url)
    return file
