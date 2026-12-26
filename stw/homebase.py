from core.constants import E

from .profile import find, total

OUTPOSTS = ("Stonewood", "Plankerton", "Canny Valley", "Twine Peaks")
ACHIEVEMENTS = {"playwithothers": "PlaysWellWithOthers", "savesurvivors": "GuardianAngel",
                "loottreasurechests": "LootLegend", "destroygnomes": "GoGnome",
                "killmistmonsters": "UnspeakableHorrors", "buildstructures": "TalentedBuilder",
                "explorezones": "WorldExplorer"}


def outposts(metadata):
    lines = []
    for n, name in enumerate(OUTPOSTS, 1):
        for item in find(metadata, f"Outpost:outpostcore_pve_0{n}").values():
            a = item.get("attributes", {})
            wave = a.get("outpost_core_info", {}).get("highestEnduranceWaveReached", 0)
            lines.append(f"**{name}: {a.get('level', 0)}/10**\n{E['Reply']} Endurance wave {wave}/30")
    return "\n".join(lines) or "No storm shields yet."


def achievements(campaign):
    done = []
    for quest, emoji in ACHIEVEMENTS.items():
        if any(v.get("attributes", {}).get("quest_state") == "Claimed"
               for v in find(campaign, f"Quest:achievement_{quest}").values()):
            done.append(E[emoji])
    return " ".join(done) or "Nothing to show."


def inventory(campaign):
    counts = [(label, len(find(campaign, prefix))) for label, prefix in (
        ("Heroes", "Hero:"), ("Survivors", "Worker:"), ("Defenders", "Defender:"), ("Schematics", "Schematic:"))]
    lines = [f"{E['Reply']} **{label}:** {n:,}" for label, n in counts]
    resources = find(campaign, "AccountResource:")
    names = sorted({v["templateId"].split(":", 1)[1] for v in resources.values()})
    lines += ["", "**Resources**"] + [
        f"`{n}` {total(campaign, 'AccountResource:' + n):,}" for n in names]
    return "\n".join(lines)
