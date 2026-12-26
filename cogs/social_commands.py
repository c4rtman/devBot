from urllib.parse import quote

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.epic import DISCOVERY, FRIENDS, EpicError
from core.constants import E
from core.ui import Owned, notice, paginate, reply, start

ACCOUNTS = "https://account-public-service-prod.ol.epicgames.com/account/api/public/account/displayName"
ACTIONS = ["Accept all incoming", "Reject all incoming", "Cancel all outgoing", "Remove all friends",
           "Unblock all"]


async def lookup(s, name):
    return (await s.call("GET", f"{ACCOUNTS}/{quote(name, safe='')}"))["id"]


async def bulk(s, action):
    base = f"{FRIENDS}/{s.account_id}"
    if action == "Remove all friends":
        await s.call("DELETE", f"{base}/friends")
        return "all"
    path = {"Accept": "incoming", "Reject": "incoming", "Cancel": "outgoing", "Unblock": "blocklist"}
    people = await s.call("GET", f"{base}/{path[action.split()[0]]}")
    done = 0
    for p in people:
        other = p["accountId"]
        try:
            if action.startswith("Accept"):
                await s.call("POST", f"{base}/friends/{other}", json={})
            elif action.startswith("Unblock"):
                await s.call("DELETE", f"{base}/blocklist/{other}")
            else:
                await s.call("DELETE", f"{base}/friends/{other}")
            done += 1
        except EpicError:
            pass
    return done


class Manage(Owned):
    def __init__(self, uid, session):
        super().__init__(uid, 120)
        self.session, self.choice = session, None

    @discord.ui.select(placeholder="Choose an action", options=[discord.SelectOption(label=a) for a in ACTIONS])
    async def pick(self, itx, select):
        self.choice = select.values[0]
        await itx.response.edit_message(
            embed=await embeds.info(self.session, f"**{self.choice}**? Press Confirm."), view=self)

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.danger)
    async def confirm(self, itx, button):
        if not self.choice:
            return await notice(itx, embeds.error("Choose an action first."))
        await itx.response.defer()
        done = await bulk(self.session, self.choice)
        self.stop()
        await itx.edit_original_response(
            embed=await embeds.success(self.session, f"{self.choice}: **{done}** done."), view=None)


async def names(s, ids):
    out = {}
    url = "https://account-public-service-prod.ol.epicgames.com/account/api/public/account"
    for i in range(0, len(ids), 100):
        for account in await s.call("GET", url, params=[("accountId", x) for x in ids[i:i + 100]]):
            out[account["id"]] = account.get("displayName", "Unknown")
    return out


class Friends(commands.Cog):
    async def roster(self, itx, path, title):
        s = await start(itx)
        people = await s.call("GET", f"{FRIENDS}/{s.account_id}/{path}")
        ids = [p["accountId"] for p in people][:500]
        found = await names(s, ids)
        lines = sorted((discord.utils.escape_markdown(found.get(i, "Unknown")) for i in ids), key=str.lower)
        await paginate(itx, f"{E['PlaysWellWithOthers']} {title}", lines,
                       lambda text, t: embeds.make(s, text, title=t), per_page=20)

    @app_commands.command(description="List your Epic friends")
    async def friendlist(self, itx: discord.Interaction):
        await self.roster(itx, "friends", "Friends")

    @app_commands.command(description="Review incoming Epic friend requests")
    async def friendrequests(self, itx: discord.Interaction):
        await self.roster(itx, "incoming", "Incoming requests")

    @app_commands.command(description="List players on your Epic block list")
    async def blocklist(self, itx: discord.Interaction):
        await self.roster(itx, "blocklist", "Blocked")

    @app_commands.command(description="Block an Epic player by username")
    async def block(self, itx: discord.Interaction, username: str):
        s = await start(itx)
        await s.call("POST", f"{FRIENDS}/{s.account_id}/blocklist/{await lookup(s, username)}", json={})
        await reply(itx, embed=await embeds.success(s, f"Blocked **{discord.utils.escape_markdown(username)}**."))

    @app_commands.command(description="Remove a player from your Epic block list")
    async def unblock(self, itx: discord.Interaction, username: str):
        s = await start(itx)
        await s.call("DELETE", f"{FRIENDS}/{s.account_id}/blocklist/{await lookup(s, username)}")
        await reply(itx, embed=await embeds.success(s, f"Unblocked **{discord.utils.escape_markdown(username)}**."))

    @app_commands.command(description="Send a friend request or accept a pending request by username")
    async def friend(self, itx: discord.Interaction, username: str):
        s = await start(itx)
        await s.call("POST", f"{FRIENDS}/{s.account_id}/friends/{await lookup(s, username)}", json={})
        await reply(itx, embed=await embeds.success(s, f"Friend request sent to **{username}**."))

    @app_commands.command(description="Remove a player from your Epic friends list")
    async def unfriend(self, itx: discord.Interaction, username: str):
        s = await start(itx)
        await s.call("DELETE", f"{FRIENDS}/{s.account_id}/friends/{await lookup(s, username)}")
        await reply(itx, embed=await embeds.success(s, f"Removed **{username}**."))

    @app_commands.command(description="Open the menu for managing multiple friend requests or friends")
    async def managefriends(self, itx: discord.Interaction):
        s = await start(itx)
        await reply(itx, embed=await embeds.info(s, "Choose an action."),
                                view=Manage(itx.user.id, s))

    @app_commands.command(description="Exit your current Fortnite party")
    async def leaveparty(self, itx: discord.Interaction):
        s = await start(itx)
        base = "https://party-service-prod.ol.epicgames.com/party/api/v1/Fortnite"
        party = await s.call("GET", f"{base}/user/{s.account_id}")
        if not party.get("current"):
            return await notice(itx, await embeds.info(s, "You're not in a party."))
        await s.call("DELETE", f"{base}/parties/{party['current'][0]['id']}/members/{s.account_id}")
        await reply(itx, embed=await embeds.success(s, "Party left."))

    @app_commands.command(description="Save an island or playlist to your favorites using its code")
    async def favorite(self, itx: discord.Interaction, code: str):
        s = await start(itx)
        await s.call("POST", f"{DISCOVERY}/links/favorites/{s.account_id}/{quote(code.lower(), safe='')}", json={})
        await reply(itx, embed=await embeds.success(s, f"Added `{code}` to favorites."))


async def setup(bot):
    await bot.add_cog(Friends())
