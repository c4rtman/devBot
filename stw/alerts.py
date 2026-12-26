from core.constants import E


def vbuck_alerts(world):
    zones = {t["uniqueId"]: t.get("displayName") for t in world.get("theaters", [])}
    found = {}
    for theater in world.get("missionAlerts", []):
        name = zones.get(theater.get("theaterId"))
        name = name.get("en", "Unknown") if isinstance(name, dict) else name or "Unknown"
        for alert in theater.get("availableMissionAlerts", []):
            for item in alert.get("missionAlertRewards", {}).get("items", []):
                if "currency_mtxswap" in item.get("itemType", "").lower():
                    found.setdefault(name, []).append(item.get("quantity", 0))
    if not found:
        return f"{E['Info']} No V-Buck mission alerts right now."
    lines = [f"{E['Reply']} **{z}**: {' + '.join(map(str, q))} = **{sum(q)}**" for z, q in found.items()]
    return "\n".join(lines) + f"\n\nTotal: **{sum(map(sum, found.values()))}**"


KINDS = {
    "Perk-Up": lambda item: "reagent_alteration_upgrade_sr" in item,
    "Legendary survivors": lambda item: item.startswith("worker:") and "_sr_" in item,
    "Storm Shards": lambda item: "reagent_c_t04" in item,
    "Legendary heroes": lambda item: item.startswith("hero:") and "_sr_" in item,
}


def rewards_by_zone(world, kind):
    """{zone: total quantity} of one kind of mission alert reward."""
    match, out = KINDS[kind], {}
    zones = {t["uniqueId"]: t.get("displayName") for t in world.get("theaters", [])}
    for theater in world.get("missionAlerts", []):
        name = zones.get(theater.get("theaterId"))
        name = name.get("en", "Unknown") if isinstance(name, dict) else name or "Unknown"
        for alert in theater.get("availableMissionAlerts", []):
            for item in alert.get("missionAlertRewards", {}).get("items", []):
                if match(item.get("itemType", "").lower()):
                    out[name] = out.get(name, 0) + item.get("quantity", 1)
    return out
