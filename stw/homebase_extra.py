"""Loadouts, squads, expeditions and resource balances."""
import datetime as dt

from core.constants import E

from .items import parse, readable
from .profile import find

RESOURCES = {
    "Currency": {"currency_mtxswap": "V-Bucks", "eventcurrency_scaling": "Gold",
                 "currency_xrayllama": "X-Ray Tickets", "phoenixxp": "Venture XP"},
    "Perk-Up": {"reagent_alteration_upgrade_uc": "Uncommon Perk-Up", "reagent_alteration_upgrade_r": "Rare Perk-Up",
                "reagent_alteration_upgrade_vr": "Epic Perk-Up", "reagent_alteration_upgrade_sr": "Legendary Perk-Up",
                "reagent_alteration_generic": "Re-Perk", "reagent_alteration_ele_fire": "Fire-Up",
                "reagent_alteration_ele_water": "Frost-Up", "reagent_alteration_ele_nature": "Amp-Up",
                "reagent_alteration_gameplay_generic": "Core Re-Perk"},
    "Evolution": {"reagent_c_t01": "Pure Drop of Rain", "reagent_c_t02": "Lightning in a Bottle",
                  "reagent_c_t03": "Eye of the Storm", "reagent_c_t04": "Storm Shard"},
    "Experience": {"heroxp": "Hero XP", "schematicxp": "Schematic XP", "personnelxp": "Survivor XP",
                   "peoplexp": "Survivor XP"},
}


def balances(campaign):
    totals = {}
    for item in find(campaign, "AccountResource:").values():
        key = item["templateId"].split(":", 1)[1].lower()
        totals[key] = totals.get(key, 0) + item.get("quantity", 0)
    return totals


def resources(campaign, group=None):
    totals, blocks = balances(campaign), []
    for name, keys in RESOURCES.items():
        if group and name != group:
            continue
        lines = [f"**{label}:** {totals[key]:,}" for key, label in keys.items() if key in totals]
        if lines:
            blocks.append((name, "\n".join(f"{E['Reply']} {line}" for line in lines)))
    return blocks


def llamas(campaign):
    counts = {}
    for item in find(campaign, "CardPack:").values():
        name = readable(item["templateId"].split(":", 1)[1].lower().replace("cardpack_", ""))
        counts[name] = counts.get(name, 0) + item.get("quantity", 1)
    return [f"**{n:,}x** {name}" for name, n in sorted(counts.items(), key=lambda x: -x[1])]


def loadouts(campaign):
    items = campaign.get("items", {})
    selected = campaign.get("stats", {}).get("attributes", {}).get("selected_hero_loadout")
    out = []
    found = find(campaign, "CampaignHeroLoadout:")
    for key, loadout in sorted(found.items(), key=lambda kv: kv[1].get("attributes", {}).get("loadout_index", 0)):
        attrs = loadout.get("attributes", {})
        crew = attrs.get("crew_members", {})
        lines = []
        for slot in ["commanderslot"] + [f"followerslot{i}" for i in range(1, 6)]:
            entry = parse(items.get(crew.get(slot), {}))
            if entry:
                role = "Commander" if slot == "commanderslot" else "Support"
                lines.append(f"{role}: **{entry['name']}** (Lv {entry['level']})")
        number = attrs.get("loadout_index", 0) + 1
        out.append((f"Loadout {number}{' (active)' if key == selected else ''}", "\n".join(lines) or "Empty"))
    return out


def squads(campaign):
    found = {}
    for item in find(campaign, "Worker:").values():
        attrs = item.get("attributes", {})
        squad = attrs.get("squad_id")
        if squad:
            entry = parse(item)
            name = squad.replace("squad_attribute_", "").replace("_", " ").title()
            found.setdefault(name, []).append((attrs.get("squad_slot_idx", 0), entry))
    return [(name, "\n".join(f"{E['Reply']} {'Lead' if slot == 0 else slot}: {e['name']} (Lv {e['level']})"
                             for slot, e in sorted(members, key=lambda m: m[0])))
            for name, members in sorted(found.items())]


def expeditions(campaign):
    now, out = dt.datetime.now(dt.timezone.utc), []
    for item in find(campaign, "Expedition:").values():
        end = item.get("attributes", {}).get("expedition_end_time")
        if not end:
            continue
        when = dt.datetime.fromisoformat(end.replace("Z", "+00:00"))
        name = readable(item["templateId"].split(":", 1)[1].lower().replace("expedition_", ""))
        state = f"{E['Check']} Ready to collect" if when <= now else f"Returns <t:{int(when.timestamp())}:R>"
        out.append((when, f"**{name}** | {state}"))
    return [line for _, line in sorted(out)]
