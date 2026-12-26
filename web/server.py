"""Website served by the bot process, so the status page shows live shard data."""
from core.directory import directory, syntax
import html
import logging
from pathlib import Path

from aiohttp import web

import config
from core.legal import ABOUT, TERMS

log = logging.getLogger("devbot")
STATIC = Path(__file__).resolve().parent / "static"
NAV = (("/", "Home"), ("/commands", "Commands"), ("/status", "Status"), ("/docs", "Docs"), ("/terms", "Terms"))

ISSUES = (
    ("Slash commands don't show up", "Restart your Discord app. Global commands can take a while to appear; "
     "the host can set GUILD_ID for instant updates in one server, or type !sync (developers only)."),
    ("It says you're not logged in", "Run /login, press Epic Games, copy the authorizationCode and press Submit Code."),
    ("The login code is rejected", "Codes work once and expire within minutes. Press Epic Games again for a new one."),
    ("It says you're not whitelisted", "A whitelist cycle is running. Ask a developer to add you."),
    ("STW commands are empty or fail", "The linked account needs to own Save the World and have opened it once."),
    ("Locker cards show initials, not art", "Save the World art isn't bundled. The host can add exported icons to "
     "assets/stw_icons."),
    ("A shard shows offline", "Shards reconnect on their own. Enter your server ID on the status page to find yours."),
)


def esc(text):
    return html.escape(str(text))


def page(path, title, body):
    nav = "".join(f'<a href="{href}"{" aria-current=page" if href == path else ""}>{name}</a>' for href, name in NAV)
    return web.Response(content_type="text/html", text=f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | devBot</title>
<link rel="icon" href="{esc(config.AVATAR_URL)}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Barlow+Condensed:wght@700&display=swap">
<link rel="stylesheet" href="/static/style.css"></head><body>
<header><a class="brand" href="/"><img src="{esc(config.AVATAR_URL)}" alt="">devBot</a><nav>{nav}</nav></header>
<main>{body}</main>
<footer>devBot is not affiliated with or endorsed by Epic Games.</footer>
</body></html>""")


class Website:
    def __init__(self, bot):
        self.bot, self.runner = bot, None

    def app(self):
        app = web.Application()
        app.add_routes([web.get("/", self.home), web.get("/commands", self.commands),
                        web.get("/status", self.status), web.get("/docs", self.docs),
                        web.get("/terms", self.terms), web.get("/api/status", self.api_status),
                        web.static("/static", STATIC)])
        return app

    async def start(self):
        self.runner = web.AppRunner(self.app(), access_log=None)
        await self.runner.setup()
        await web.TCPSite(self.runner, config.WEB_HOST, config.WEB_PORT).start()
        log.info("Website on http://%s:%s", config.WEB_HOST, config.WEB_PORT)

    async def stop(self):
        if self.runner:
            await self.runner.cleanup()
            self.runner = None

    async def home(self, request):
        about = "".join(f"<p>{esc(p).replace('**', '').replace('`', '')}</p>" for p in ABOUT.split("\n\n"))
        invite = ""
        if self.bot.application_id:
            invite = (f'<a class="button" href="https://discord.com/oauth2/authorize?client_id='
                      f'{self.bot.application_id}&amp;scope=bot+applications.commands&amp;permissions=379904">'
                      'Add to Discord</a>')
        return page("/", "Home", f"""<section class="hero">
<img src="{esc(config.AVATAR_URL)}" alt="devBot's profile picture" width="128" height="128">
<h1>Your homebase.<br>One command away.</h1>
<p class="lead">Lockers, rewards, research and mission alerts for Fortnite Save the World.</p>
<p>{invite} <a class="button quiet" href="/commands">Explore commands →</a></p></section>
<section class="prose">{about}</section>""")

    async def commands(self, request):
        groups = directory(self.bot)
        blocks = []
        for name, commands in groups.items():
            rows = "".join(
                f'<li><button type="button" data-copy="/{esc(c.qualified_name)}" '
                f'aria-label="Copy /{esc(c.qualified_name)}">{esc(syntax(c))}</button>'
                f'<span>{esc(c.description)}</span></li>' for c in commands)
            blocks.append(f'<section class="group"><h2>{esc(name)}</h2><ul class="commands">{rows}</ul></section>')
        options = "".join(f"<option>{esc(name)}</option>" for name in groups)
        return page("/commands", "Commands", f"""
            <small>DEVBOT &nbsp; / &nbsp; FIELD GUIDE</small><h1>Commands</h1>
            <p class="lead">Select a command to copy its name. &lt;Required&gt; and [optional] inputs appear alongside it.</p>
            <div class="toolbar"><input id="filter" type="search" placeholder="Search commands or options" aria-label="Search commands">
            <select id="category" aria-label="Category"><option value="">All categories</option>{options}</select>
            <button id="clear">Reset</button></div><p role="status" id="count"></p>
            {''.join(blocks)}<script src="/static/commands.js"></script>""")

    async def status(self, request):
        return page("/status", "Status", """<h1>Status</h1>
<p class="lead">Check devBot's shards and find the one your server is on.</p>
<input id="server" inputmode="numeric" placeholder="Server ID" aria-label="Server ID">
<p id="found" role="status"></p>
<dl id="totals"></dl>
<div id="shards" aria-live="polite">Loading shards...</div>
<script src="/static/status.js"></script>""")

    async def api_status(self, request):
        return web.json_response(self.bot.stats(), headers={"Cache-Control": "no-store"})

    async def docs(self, request):
        items = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in ISSUES)
        return page("/docs", "Common issues", f"<h1>Common issues</h1>{items}")

    async def terms(self, request):
        body = "".join(f"<h2>{esc(t)}</h2><p>{esc(b).replace('`', '')}</p>" for t, b in TERMS)
        return page("/terms", "Terms", f'<h1>Terms of Service</h1><div class="prose">{body}</div>')
