import json
from typing import Literal
from urllib.parse import quote

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.epic import EpicError
from core.ui import Confirm, paginate, reply, start
from stw.profile import find

PARTY = "https://party-service-prod.ol.epicgames.com/party/api/v1/Fortnite"
NAMES = "https://account-public-service-prod.ol.epicgames.com/account/api/public/account/displayName"
Platform = Literal["Epic", "EpicPC", "EpicPCKorea", "Shared", "PSN", "Live", "EpicAndroid", "IOSAppStore", "wegame"]


async def offers(s):
    found = {}
    for front in (await s.catalog()).get("storefronts", []):
        if not front.get("name", "").startswith("BR"):
            continue
        for offer in front.get("catalogEntries", []):
            prices = offer.get("prices") or []
            if prices and prices[0].get("currencyType") == "MtxCurrency":
                name = offer.get("title") or offer.get("devName", "?").replace("[VIRTUAL]", "").split(" for ")[0]
                found[offer["offerId"]] = (name.strip(), prices[0])
    return list(found.items())


async def pick_offer(s, number):
    found = await offers(s)
    if not 1 <= number <= len(found):
        raise EpicError(f"Pick a number from 1 to {len(found)}. See `/store shop`.")
    return found[number - 1]


def purchase_body(offer_id, price):
    return {"offerId": offer_id, "purchaseQuantity": 1, "currency": price["currencyType"],
            "currencySubType": price.get("currencySubType", ""), "expectedTotalPrice": price["finalPrice"],
            "gameContext": ""}


async def party_patch(s, key, value):
    data = await s.call("GET", f"{PARTY}/user/{s.account_id}")
    if not data.get("current"):
        raise EpicError("Join a party lobby first.")
    party = data["current"][0]
    member = next((m for m in party.get("members", []) if m.get("account_id") == s.account_id), {})
    body = {"delete": [], "revision": member.get("revision", 1), "update": {key: json.dumps(value)}}
    await s.call("PATCH", f"{PARTY}/parties/{party['id']}/members/{s.account_id}/meta", json=body)


class Store(commands.Cog, name="Store and Lobby"):
    store = app_commands.Group(name="store", description="V-Bucks, shop and purchases")
    lobby = app_commands.Group(name="lobby", description="Cosmetic lobby tools")

    def __init__(self, bot):
        self.bot = bot

    @store.command(description="Browse numbered offers for purchases and gifts")
    async def shop(self, itx: discord.Interaction):
        s = await start(itx)
        lines = [f"`{n}` **{name}**: {price['finalPrice']:,} V-Bucks"
                 for n, (_, (name, price)) in enumerate(await offers(s), 1)]
        await paginate(itx, "Item shop", lines, lambda text, title: embeds.make(s, text, title=title))

    @store.command(description="Spend V-Bucks on a numbered offer from /store shop")
    async def buy(self, itx: discord.Interaction, number: app_commands.Range[int, 1]):
        s = await start(itx)
        offer_id, (name, price) = await pick_offer(s, number)

        async def run():
            await s.mcp("PurchaseCatalogEntry", "common_core", purchase_body(offer_id, price))
            return await embeds.success(s, f"Purchased **{name}**.")

        await reply(itx, embed=await embeds.info(s, f"Buy **{name}** for **{price['finalPrice']:,}** V-Bucks?",
                                                 "Confirm purchase"), view=Confirm(itx.user.id, run))

    @store.command(description="Send a numbered shop offer to a friend as a gift")
    async def gift(self, itx: discord.Interaction, number: app_commands.Range[int, 1], friend: str,
                   message: app_commands.Range[str, 0, 100] = ""):
        s = await start(itx)
        offer_id, (name, price) = await pick_offer(s, number)
        target = await s.call("GET", f"{NAMES}/{quote(friend, safe='')}")

        async def run():
            body = purchase_body(offer_id, price) | {
                "receiverAccountIds": [target["id"]], "giftWrapTemplateId": "GiftBox:gb_giftwrap4",
                "personalMessage": message or "Enjoy your gift."}
            await s.mcp("GiftCatalogEntry", "common_core", body)
            return await embeds.success(s, f"Sent **{name}** to **{friend}**.")

        await reply(itx, embed=await embeds.info(
            s, f"Gift **{name}** to **{friend}** for **{price['finalPrice']:,}** V-Bucks?", "Confirm gift"),
            view=Confirm(itx.user.id, run))

    @store.command(description="Choose which platform's V-Buck balance to spend from")
    async def platform(self, itx: discord.Interaction, platform: Platform):
        s = await start(itx)
        await s.mcp("SetMtxPlatform", "common_core", {"newPlatform": platform})
        await reply(itx, embed=await embeds.success(s, f"V-Bucks platform set to **{platform}**."))

    @store.command(description="Check which creator code is active on your account")
    async def creator(self, itx: discord.Interaction):
        s = await start(itx)
        core = await s.profile("common_core")
        code = core["stats"]["attributes"].get("mtx_affiliate") or "None set"
        await reply(itx, embed=await embeds.info(s, discord.utils.escape_markdown(code), "Supported creator"))

    @lobby.command(description="Collect the Battle Royale reward for two-factor authentication")
    async def mfa(self, itx: discord.Interaction):
        s = await start(itx)
        await s.mcp("ClaimMfaEnabled", "common_core", {"bClaimForStw": False})
        await reply(itx, embed=await embeds.success(s, "The claim was accepted."))

    @lobby.command(description="Check today's Creative XP progress")
    async def afk(self, itx: discord.Interaction):
        s = await start(itx)
        quests = find(await s.profile("athena"), "Quest:quest_br_creative_playtimetracker_4")
        if not quests:
            raise EpicError("No Creative playtime tracker on this account.")
        attrs = next(iter(quests.values())).get("attributes", {})
        done = next((v for k, v in attrs.items() if k.startswith("completion")), 0)
        text = f"**{done}/75** minutes\n**{int(done / 15 * 12000):,}/60,000** XP"
        await reply(itx, embed=await embeds.info(s, text, "Creative AFK"))

    @lobby.command(description="Search for a Fortnite playlist by name")
    async def playlist(self, itx: discord.Interaction, name: str):
        s = await start(itx)
        async with self.bot.epic.http.get("https://fortnite-api.com/v1/playlists") as r:
            data = (await r.json()).get("data") or []
        matches = [p for p in data if (p.get("name") or "").lower() == name.lower()]
        if not matches:
            raise EpicError("No playlist has that name.")
        p = next((m for m in matches if (m.get("images") or {}).get("showcase")), matches[0])
        embed = await embeds.make(s, p.get("description") or "No description.", title=p["name"])
        embed.add_field(name="Mode", value=p.get("subName") or "Standard")
        embed.add_field(name="Players", value=f"{p.get('minPlayers', '?')} to {p.get('maxPlayers', '?')}")
        embed.add_field(name="Code", value=f"`{p.get('id', '?')}`")
        if (p.get("images") or {}).get("showcase"):
            embed.set_image(url=p["images"]["showcase"])
        await reply(itx, embed=embed)


async def setup(bot):
    await bot.add_cog(Store(bot))
