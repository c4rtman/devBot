import logging
import math
import time
from pathlib import Path

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

import config
from core import embeds, ui
from core.constants import EMOJIS, E
from tokens.encrypted_store import Database
from core.epic import Epic, EpicError
from locker.cosmetics import Cosmetics
from web.server import Website

log = logging.getLogger("devbot")
ROOT = Path(__file__).resolve().parent.parent
OPEN_COMMANDS = {"help", "tos", "ping"}


class Tree(app_commands.CommandTree):
    async def interaction_check(self, itx: discord.Interaction) -> bool:
        name = itx.command.qualified_name if itx.command else ""
        if name in OPEN_COMMANDS or self.client.allowed(itx.user.id):
            return True
        if itx.type is discord.InteractionType.autocomplete:
            return False
        raise app_commands.CheckFailure(ui.NOT_WHITELISTED)


class DevBot(commands.AutoShardedBot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix=commands.when_mentioned_or("!"), intents=intents,
                         tree_cls=Tree, shard_count=config.SHARD_COUNT, help_command=None,
                         chunk_guilds_at_startup=False,
                         allowed_mentions=discord.AllowedMentions.none())
        self.db = Database(config.DB_PATH, config.ENCRYPTION_KEY)
        self.epic = Epic()
        self.cosmetics = Cosmetics(self.epic)
        self.website = Website(self)
        self.started = time.time()
        self.shard_since = {}

    def allowed(self, uid: int) -> bool:
        if uid in config.DEV_IDS:
            return True
        if self.db.pref(uid, "blacklisted"):
            return False
        return not self.db.cycle_active() or self.db.is_whitelisted(uid)

    async def setup_hook(self):
        await self.epic.start()
        await self.load_emojis()
        for path in sorted((ROOT / "cogs").glob("*.py")):
            if path.stem != "__init__":
                await self.load_extension(f"cogs.{path.stem}")
        self.tree.on_error = self.on_app_error
        await self.sync_commands()
        if config.WEB_ENABLED:
            try:
                await self.website.start()
            except OSError:
                log.exception("Website couldn't start on port %s", config.WEB_PORT)

    async def load_emojis(self):
        """Keep the DV_ emojis on the application itself, so they work in every server."""
        try:
            have = {e.name: e for e in await self.fetch_application_emojis()}
        except discord.HTTPException:
            log.warning("Couldn't list application emojis; using plain ones")
            return
        for name, (source, _) in EMOJIS.items():
            if f"DV_{name}" in have:
                continue
            try:
                async with self.epic.http.get(f"https://cdn.discordapp.com/emojis/{source}.png") as r:
                    r.raise_for_status()
                    image = await r.read()
                have[f"DV_{name}"] = await self.create_application_emoji(name=f"DV_{name}", image=image)
            except (aiohttp.ClientError, TimeoutError, discord.HTTPException):
                log.warning("Couldn't upload emoji %s", name)
        E.found = {n[3:]: str(e) for n, e in have.items() if n.startswith("DV_")}

    async def sync_commands(self):
        guild = discord.Object(id=config.GUILD_ID) if config.GUILD_ID else None
        if guild:
            self.tree.copy_global_to(guild=guild)
        return await self.tree.sync(guild=guild)

    async def on_shard_ready(self, shard_id):
        self.shard_since[shard_id] = time.time()
        log.info("Shard %s ready", shard_id)

    async def on_shard_resumed(self, shard_id):
        self.shard_since[shard_id] = time.time()

    async def on_shard_disconnect(self, shard_id):
        self.shard_since.pop(shard_id, None)

    async def on_ready(self):
        log.info("Logged in as %s with %s shards", self.user, self.shard_count)

    def stats(self) -> dict:
        """Public numbers for /status and the website. No server or user names."""
        totals = {}
        for guild in self.guilds:
            row = totals.setdefault(guild.shard_id, [0, 0])
            row[0] += 1
            row[1] += guild.member_count or 0
        shards = []
        for sid, shard in sorted(self.shards.items()):
            count, members = totals.get(sid, (0, 0))
            latency = shard.latency
            online = not shard.is_closed() and sid in self.shard_since
            shards.append({
                "id": sid, "online": online,
                "latency": round(latency * 1000) if online and math.isfinite(latency) else None,
                "guilds": count, "members": members,
                "since": int(self.shard_since[sid]) if online else None,
            })
        pings = [s["latency"] for s in shards if s["latency"] is not None]
        return {
            "shards": shards, "shard_count": self.shard_count,
            "online": sum(s["online"] for s in shards),
            "guilds": sum(s["guilds"] for s in shards),
            "members": sum(s["members"] for s in shards),
            "latency": round(sum(pings) / len(pings)) if pings else None,
            "started": int(self.started),
        }

    async def on_app_error(self, itx: discord.Interaction, error):
        original = getattr(error, "original", error)
        if isinstance(original, (EpicError, app_commands.CheckFailure)):
            text = str(original)
        else:
            log.error("Command failed", exc_info=original)
            text = "Something broke on our side. Try again in a moment."
        await ui.notice(itx, embeds.error(text))

    async def on_command_error(self, ctx, error):
        """Typed commands (!something) that don't exist, or aren't yours, get a short-lived note."""
        if isinstance(error, commands.CommandNotFound):
            word = (ctx.invoked_with or "").lower()
            if not word.isalpha():
                return
            known = self.tree.get_command(word)
            text = f"Use `/{word}` instead." if known else "That isn't a command. Try `/help`."
        elif isinstance(error, commands.CheckFailure):
            text = "That command is for developers only."
        elif isinstance(error, commands.UserInputError):
            text = "Check what you typed and try again."
        else:
            log.error("Text command failed", exc_info=error)
            text = "Something broke on our side."
        try:
            await ctx.send(embed=embeds.error(text), delete_after=config.NOTICE_TTL)
        except discord.HTTPException:
            pass

    async def close(self):
        await self.website.stop()
        await self.epic.close()
        await super().close()
