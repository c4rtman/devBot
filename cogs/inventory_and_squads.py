from typing import Literal, Optional
from urllib.parse import quote

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.epic import FN, EpicError
from core.ui import Confirm, paginate, reply, start
from locker import stw_render
from stw import homebase, items
from stw.profile import find

BAGS = {"backpack": ["theater0"], "storage": ["outpost0"], "ventures": ["theater2"],
        "both": ["theater0", "outpost0"]}
NODES = {"backpack": "HomebaseNode:skilltree_backpacksize", "storage": "HomebaseNode:skilltree_stormshieldstorage"}
NAMES = "https://account-public-service-prod.ol.epicgames.com/account/api/public/account/displayName"


def bag_entries(profile):
    out, database = [], items.database()
    for item in profile.get("items", {}).values():
        kind, _, tid = item.get("templateId", "").partition(":")
        tid = tid.lower()
        if kind not in ("Weapon", "Trap", "Ingredient", "WorldItem", "Ammo") or "buildingitemdata" in tid:
            continue
        name, rarity, image = database.get(tid) or (items.readable(tid), "common", None)
        out.append({"name": f"{name} x{item.get('quantity', 1):,}", "category": kind,
                    "rarity": items.rarity_of(tid, rarity),
                    "level": int(item.get("attributes", {}).get("level", 1)), "tier": 0, "image": image})
    return sorted(out, key=lambda e: (e["category"], -items.RARITIES.index(e["rarity"]), e["name"]))


async def account_id_for(s, name):
    return (await s.call("GET", f"{NAMES}/{quote(name, safe='')}"))["id"]


async def campaign_of(s, player):
    if not player:
        return await s.profile(), s.name
    target = await account_id_for(s, player)
    url = f"{FN}/game/v2/profile/{target}/public/QueryPublicProfile?profileId=campaign"
    data = await s.call("POST", url, json={})
    return data["profileChanges"][0]["profile"], player


def current_squads(campaign):
    preset = {"characterIds": [], "squadIds": [], "slotIndices": []}
    for key, item in find(campaign, "Worker:").items():
        attrs = item.get("attributes", {})
        if attrs.get("squad_id"):
            preset["characterIds"].append(key)
            preset["squadIds"].append(attrs["squad_id"])
            preset["slotIndices"].append(attrs.get("squad_slot_idx", 0))
    return preset


class LoadoutPicker(discord.ui.Select):
    def __init__(self, uid, session, loadouts):
        self.uid, self.session = uid, session
        super().__init__(placeholder="Choose a loadout", options=[
            discord.SelectOption(label=f"Loadout {v.get('attributes', {}).get('loadout_index', 0) + 1}", value=k)
            for k, v in list(loadouts.items())[:25]])

    async def callback(self, itx):
        if itx.user.id != self.uid or not itx.client.allowed(itx.user.id):
            return await itx.response.send_message("This menu belongs to someone else.", ephemeral=True)
        await itx.response.defer()
        await self.session.mcp("SetActiveHeroLoadout", "campaign", {"selectedLoadout": self.values[0]})
        await itx.edit_original_response(
            embed=await embeds.success(self.session, "Hero loadout equipped."), view=None)


class StwTools(commands.Cog, name="STW Tools"):
    stw = app_commands.Group(name="stw", description="Save the World tools")
    squad = app_commands.Group(name="squadpreset", description="Survivor squad presets")

    def __init__(self, bot):
        self.bot = bot

    @stw.command(description="Generate images of your backpack, storage or Ventures inventory")
    async def bag(self, itx: discord.Interaction, where: Literal["backpack", "storage", "ventures", "both"]):
        s = await start(itx)
        entries = []
        for profile in BAGS[where]:
            entries += bag_entries(await s.profile(profile))
        if not entries:
            raise EpicError("That inventory is empty.")
        size = stw_render.PER_PAGE
        chunks = [entries[i:i + size] for i in range(0, len(entries), size)]
        for number, chunk in enumerate(chunks[:4], 1):
            await stw_render.fetch_icons(self.bot.epic.http, chunk)
            image = stw_render.page(chunk, f"{s.name}'s {where}", f"Page {number} of {len(chunks)}")
            await reply(itx, file=discord.File(image, f"{where}-{number}.jpg"))
        if len(chunks) > 4:
            rows = [e["name"] for e in entries[4 * size:]]
            await paginate(itx, "Remaining items", rows, lambda t, h: embeds.make(s, t, title=h))

    @stw.command(description="Activate a different saved hero loadout")
    async def switchloadout(self, itx: discord.Interaction):
        s = await start(itx)
        loadouts = find(await s.profile(), "CampaignHeroLoadout:")
        if not loadouts:
            raise EpicError("No hero loadouts found.")
        view = discord.ui.View(timeout=180)
        view.add_item(LoadoutPicker(itx.user.id, s, loadouts))
        await reply(itx, embed=await embeds.info(s, "Select the loadout to equip.", "Hero loadouts"), view=view)

    @stw.command(description="Increase your backpack or storage capacity")
    async def expand(self, itx: discord.Interaction, target: Literal["backpack", "storage"]):
        s = await start(itx)

        async def run():
            await s.mcp("PurchaseOrUpgradeHomebaseNode", "campaign", {"nodeId": NODES[target]})
            return await embeds.success(s, f"Your {target} was upgraded.")

        await reply(itx, embed=await embeds.info(s, f"Spend resources to upgrade your {target}?"),
                    view=Confirm(itx.user.id, run))

    @stw.command(description="Skip the introductory Save the World tutorial")
    async def skiptutorial(self, itx: discord.Interaction):
        s = await start(itx)
        await s.mcp("SkipTutorial")
        await reply(itx, embed=await embeds.success(s, "Tutorial skipped."))

    async def boosts(self, itx, template, amount, target_name):
        s = await start(itx)
        found = {k: v for k, v in find(await s.profile(), template).items()
                 if v.get("templateId", "").lower() == template.lower()}
        if not found:
            raise EpicError("You have no XP boosts of that type.")
        key, item = next(iter(found.items()))
        amount = min(amount, item.get("quantity", 0))
        target = await account_id_for(s, target_name) if target_name else s.account_id

        async def run():
            for used in range(amount):
                try:
                    await s.mcp("ActivateConsumable", "campaign",
                                {"targetItemId": key, "targetAccountId": target})
                except EpicError as error:
                    return embeds.error(f"Used {used} of {amount}. {error}")
            return await embeds.success(s, f"Used **{amount}** XP boost(s).")

        who = discord.utils.escape_markdown(target_name or "yourself")
        await reply(itx, embed=await embeds.info(s, f"Use **{amount}** boost(s) on **{who}**?"),
                    view=Confirm(itx.user.id, run))

    @stw.command(description="Apply XP boosts from your inventory")
    async def xpboost(self, itx: discord.Interaction, amount: app_commands.Range[int, 1, 25] = 1):
        await self.boosts(itx, "ConsumableAccountItem:smallxpboost", amount, None)

    @stw.command(description="Send XP boosts to another player")
    async def giftboost(self, itx: discord.Interaction, player: str, amount: app_commands.Range[int, 1, 25] = 1):
        await self.boosts(itx, "ConsumableAccountItem:smallxpboost_gift", amount, player)

    @stw.command(description="Check for outstanding mission difficulty rewards")
    async def difficultyrewards(self, itx: discord.Interaction, player: Optional[str] = None):
        s = await start(itx)
        campaign, name = await campaign_of(s, player)
        record = campaign["stats"]["attributes"].get("difficulty_increase_rewards_record", {})
        totals = {}
        for reward in record.get("pendingRewards", []):
            for item in reward.get("difficultyIncreaseMissionRewards", {}).get("items", []):
                key = item.get("itemType", "?")
                totals[key] = totals.get(key, 0) + int(item.get("quantity", 1))
        lines = [f"`{k}`: **{v:,}**" for k, v in totals.items()]
        await reply(itx, embed=await embeds.info(s, embeds.bullets(lines) or "Nothing pending.",
                                                 f"Pending rewards: {name}"))

    @stw.command(description="Track Storm King quests and review your Storm King schematics")
    async def stormking(self, itx: discord.Interaction, player: Optional[str] = None):
        s = await start(itx)
        campaign, name = await campaign_of(s, player)
        lines = []
        for item in find(campaign, "Quest:stw_stormkinghard").values():
            attrs = item.get("attributes", {})
            done = sum(v for k, v in attrs.items() if k.startswith("completion") and isinstance(v, int))
            quest = item["templateId"].split("stw_stormkinghard_")[-1].replace("_", " ").title()
            lines.append(f"**{quest}**: {done} ({attrs.get('quest_state', '?')})")
        owned = [items.parse(v) for v in find(campaign, "Schematic:").values()
                 if "_stormking_" in v.get("templateId", "").lower()]
        weapons = [items.label(e) for e in owned if e]
        text = embeds.bullets(lines) or "No Storm King quest is active."
        if weapons:
            text += "\n\n**Schematics**\n" + embeds.bullets(weapons)
        await reply(itx, embed=await embeds.info(s, text, f"Storm King: {name}"))

    @stw.command(description="View Save the World stats for yourself or another player")
    async def overview(self, itx: discord.Interaction, player: Optional[str] = None):
        s = await start(itx)
        campaign, name = await campaign_of(s, player)
        embed = await embeds.make(s, title=f"Commander overview: {name}")
        embed.add_field(name="Commander level", value=str(campaign["stats"]["attributes"].get("level", "?")))
        embed.add_field(name="Inventory", value=homebase.inventory(campaign)[:1024], inline=False)
        embed.add_field(name="Achievements", value=homebase.achievements(campaign), inline=False)
        await reply(itx, embed=embed)

    @squad.command(description="Save your current survivor squads as a reusable preset")
    async def save(self, itx: discord.Interaction, name: app_commands.Range[str, 1, 32]):
        s = await start(itx)
        existing = self.bot.db.presets(itx.user.id, s.account_id)
        if name not in existing and len(existing) >= 10:
            raise EpicError("You already have 10 presets. Delete one first.")
        preset = current_squads(await s.profile())
        if not preset["characterIds"]:
            raise EpicError("No survivors are slotted.")
        self.bot.db.save_preset(itx.user.id, s.account_id, name, preset)
        await reply(itx, embed=await embeds.success(s, f"Saved preset **{discord.utils.escape_markdown(name)}**."))

    @squad.command(name="list", description="List your saved survivor squad arrangements")
    async def list_presets(self, itx: discord.Interaction):
        s = await start(itx)
        found = self.bot.db.presets(itx.user.id, s.account_id)
        lines = [f"**{discord.utils.escape_markdown(n)}**: {len(p['characterIds'])} survivors"
                 for n, p in found.items()]
        await reply(itx, embed=await embeds.info(s, embeds.bullets(lines) or "No presets yet.", "Squad presets"))

    @squad.command(description="Apply a saved survivor squad arrangement")
    async def equip(self, itx: discord.Interaction, name: str):
        s = await start(itx)
        preset = self.bot.db.presets(itx.user.id, s.account_id).get(name)
        if not preset:
            raise EpicError("No preset has that name.")

        async def run():
            await s.mcp("UnassignAllSquads")
            await s.mcp("AssignWorkerToSquadBatch", "campaign", preset)
            return await embeds.success(s, "Survivor squads applied.")

        await reply(itx, embed=await embeds.info(s, "This replaces your current squads. Continue?"),
                    view=Confirm(itx.user.id, run))

    @squad.command(description="Delete a saved survivor squad arrangement")
    async def delete(self, itx: discord.Interaction, name: str):
        s = await start(itx)
        self.bot.db.delete_preset(itx.user.id, s.account_id, name)
        await reply(itx, embed=await embeds.success(s, "Preset removed."))


async def setup(bot):
    await bot.add_cog(StwTools(bot))
