"""Turns campaign profile items into named, ranked entries."""
import json
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "stw_items.json"
RARITIES = ("common", "uncommon", "rare", "epic", "legendary", "mythic")
TOKENS = {"c": "common", "uc": "uncommon", "r": "rare", "vr": "epic", "sr": "legendary", "ur": "mythic"}
CATEGORIES = ("Heroes", "Ranged", "Melee", "Traps", "Survivors", "Defenders")
MELEE = ("edged_", "blunt_", "piercing_")
TRAPS = ("wall_", "floor_", "ceiling_")


@lru_cache
def database():
    with DATA.open(encoding="utf-8") as f:
        return json.load(f)


def _lookup(prefix, tid):
    db = database()
    if prefix + tid in db:
        return db[prefix + tid]
    stem = re.sub(r"_t0\d$", "", tid)
    for material in (stem, stem.replace("_crystal", "_ore")):
        for tier in range(5, 0, -1):
            found = db.get(f"{prefix}{material}_t0{tier}")
            if found:
                return found
    return None


def readable(tid):
    words = [w for w in tid.split("_") if w not in TOKENS and not re.fullmatch(r"t0\d|ore|crystal|basic", w)]
    return " ".join(words).title() or tid


def person(tid):
    """Survivors and defenders have no entry in the item list, so name them by role."""
    if tid.startswith("did_"):
        kind = tid[4:].split("_")[0].replace("defender", "") or "melee"
        return f"{kind.title()} Defender"
    if tid.startswith("manager"):
        return f"Lead {tid.split('_')[0][7:].title()}".strip()
    return "Survivor"


def rarity_of(tid, fallback="common"):
    for word in reversed(tid.split("_")):
        if word in TOKENS:
            return TOKENS[word]
    return fallback if fallback in RARITIES else "common"


def parse(item):
    """One profile item -> entry dict, or None if it isn't a locker item."""
    kind, _, tid = item.get("templateId", "").partition(":")
    tid = tid.lower()
    attrs = item.get("attributes", {})
    found = None
    if kind == "Hero":
        category, found = "Heroes", _lookup("", tid)
    elif kind == "Schematic" and tid.startswith("sid_"):
        body = tid[4:]
        found = _lookup("wid_", body)
        trap = _lookup("tid_", body)
        if trap and not found or body.startswith(TRAPS):
            category, found = "Traps", trap or found
        else:
            category = "Melee" if body.startswith(MELEE) else "Ranged"
    elif kind == "Worker":
        category = "Survivors"
    elif kind == "Defender":
        category = "Defenders"
    else:
        return None
    name, rarity, image = found or (None, "common", None)
    if not name and kind in ("Worker", "Defender"):
        name = person(tid)
    if not name:
        name = readable(re.sub(r"^(sid|hid|did)_", "", tid))
    tier = re.search(r"_t0(\d)$", tid)
    return {"name": name.strip(), "category": category, "rarity": rarity_of(tid, rarity),
            "level": int(attrs.get("level", 1)), "tier": int(tier.group(1)) if tier else 0,
            "image": image}


def collection(campaign, category=None, rarity=None, search=None):
    entries = filter(None, map(parse, campaign.get("items", {}).values()))
    out = [e for e in entries
           if (not category or e["category"] == category)
           and (not rarity or e["rarity"] == rarity)
           and (not search or search.lower() in e["name"].lower())]
    return sorted(out, key=lambda e: (-RARITIES.index(e["rarity"]), -e["level"], -e["tier"], e["name"].lower()))


def label(entry):
    stars = f" {'★' * entry['tier']}" if entry["tier"] else ""
    return f"**{entry['name']}** | {entry['rarity'].title()} | Lv {entry['level']}{stars}"
