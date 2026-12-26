import re
from urllib.parse import quote

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import Color, E
from core.epic import ACCOUNT, EpicError
from core.ui import reply, session_for, start

USER_SEARCH = "https://user-search-service-prod.ol.epicgames.com/api/v1/search"
ACCOUNT_ID_RE = re.compile(r"^[0-9a-f]{32}$", re.I)

PLATFORM_LABELS = {
    "xbl": "Xbox",
    "psn": "PlayStation",
    "nintendo": "Nintendo",
    "steam": "Steam",
    "twitch": "Twitch",
    "egs": "Epic Games Store",
}


def _is_account_id(value: str) -> bool:
    return bool(ACCOUNT_ID_RE.fullmatch(value.strip()))


def _platform_line(key: str, data: dict) -> str:
    label = PLATFORM_LABELS.get(key, key.upper())
    name = data.get("externalDisplayName") or data.get("externalAuthId") or "—"
    safe_name = discord.utils.escape_markdown(str(name))

    if key == "steam" and data.get("externalAuthId"):
        url = f"https://steamcommunity.com/profiles/{quote(str(data['externalAuthId']))}"
        return f"**{label}** — [{safe_name}]({url})"
    if key == "xbl" and data.get("externalDisplayName"):
        url = f"https://account.xbox.com/en-us/profile?gamertag={quote(data['externalDisplayName'])}"
        return f"**{label}** — [{safe_name}]({url})"
    if key == "psn" and data.get("externalDisplayName"):
        url = f"https://psnprofiles.com/{quote(data['externalDisplayName'])}"
        return f"**{label}** — [{safe_name}]({url})"

    return f"**{label}** — {safe_name}"


def _display_from_search(entry: dict) -> str | None:
    matches = entry.get("matches") or []
    for match in matches:
        if match.get("platform") == "epic" and match.get("value"):
            return match["value"]
    for match in matches:
        if match.get("value"):
            return match["value"]
    return None


def _unwrap_account(payload) -> dict:
    if isinstance(payload, list):
        return payload[0] if payload else {}
    return payload or {}


class Lookup(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def query_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str,
    ) -> list[app_commands.Choice[str]]:
        current = (current or "").strip()
        if not current:
            return []

        if _is_account_id(current):
            return [app_commands.Choice(name=current, value=current)]

        try:
            session = await session_for(interaction.client, interaction.user.id)
        except app_commands.CheckFailure:
            return []

        try:
            results = await session.call(
                "GET",
                f"{USER_SEARCH}/{session.account_id}",
                params={"platform": "epic", "prefix": current[:25]},
            )
        except EpicError:
            return []

        if not isinstance(results, list):
            return []

        choices: list[app_commands.Choice[str]] = []
        seen: set[str] = set()

        for entry in results:
            name = _display_from_search(entry)
            if not name:
                continue
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)

            account_id = entry.get("accountId") or entry.get("account_id")
            value = account_id if account_id else name
            if len(value) > 100:
                value = name[:100]

            choices.append(app_commands.Choice(name=name[:100], value=value))
            if len(choices) >= 25:
                break

        return choices

    @app_commands.command(
        name="lookup",
        description="Find an Epic player and view their linked platforms",
    )
    @app_commands.describe(query="Display name or account ID — suggestions appear as you type")
    @app_commands.autocomplete(query=query_autocomplete)
    async def lookup(
        self,
        interaction: discord.Interaction,
        query: app_commands.Range[str, 1, 64],
    ):
        session = await start(interaction)
        target = query.strip()

        try:
            if _is_account_id(target):
                payload = await session.call("GET", f"{ACCOUNT}/public/account/{target}")
            else:
                payload = await session.call(
                    "GET", f"{ACCOUNT}/public/account/displayName/{quote(target)}"
                )
            account = _unwrap_account(payload)
        except EpicError as error:
            missing = (
                error.status == 404
                or "not found" in str(error).lower()
                or "404" in str(error)
            )
            text = (
                f"No Epic account found for `{discord.utils.escape_markdown(target)}`."
                if missing
                else f"Lookup failed: {error}"
            )
            return await reply(
                interaction,
                embed=await embeds.make(
                    session, text, Color.ORANGE, f"{E['Cross']} Lookup"
                ),
            )

        if not account.get("id"):
            return await reply(
                interaction,
                embed=await embeds.make(
                    session,
                    f"No Epic account found for `{discord.utils.escape_markdown(target)}`.",
                    Color.ORANGE,
                    f"{E['Cross']} Lookup",
                ),
            )

        display = account.get("displayName") or "Unknown"
        account_id = account.get("id") or "—"
        external = account.get("externalAuths") or {}

        lines = [
            f"**Display name:** {discord.utils.escape_markdown(display)}",
            f"**Account ID:** `{account_id}`",
        ]

        if external:
            lines.append("")
            lines.append("**Linked platforms**")
            for key, value in sorted(external.items()):
                if isinstance(value, dict):
                    lines.append(_platform_line(key, value))
        else:
            lines.append("")
            lines.append("*No linked platforms visible on this account.*")

        embed = await embeds.make(
            session, "\n".join(lines), Color.BLUE, f"{E['Info']} Account lookup"
        )
        await reply(interaction, embed=embed)


async def setup(bot):
    await bot.add_cog(Lookup(bot))
