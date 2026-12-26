"""Research logic, including Koex's cost table."""
from core.constants import E
from core.epic import EpicError

from .profile import find, total

COLLECTOR = "CollectedResource:Token_collectionresource_nodegatetoken01"
POINTS = "Token:collectionresource_nodegatetoken01"
STATS = ("fortitude", "offense", "resistance", "technology")
COSTS = ((10, 300), (20, 600), (30, 900), (40, 1200), (50, 1500), (60, 1800), (70, 2400),
         (80, 3000), (90, 3600), (120, 4200))


def cost(level):
    return next((c for cap, c in COSTS if level + 1 <= cap), None)


async def state(s):
    profile = await s.profile()
    levels = profile["stats"]["attributes"].get("research_levels", {})
    return {n: levels.get(n, 0) for n in STATS}, total(profile, POINTS)


def summary(levels, points):
    lines = "\n".join(f"{E[n.title()]} **{n.title()}** {levels[n]}/120" for n in STATS)
    return f"{lines}\n\n{E['Research']} **{points:,}** points"


async def claim(s):
    collectors = list(find(await s.profile(operation="ClientQuestLogin"), COLLECTOR))
    if not collectors:
        raise EpicError("Research isn't unlocked on this account.")
    await s.mcp("ClaimCollectedResources", body={"collectorsToClaim": collectors})
    return summary(*await state(s))


async def upgrade(s, stat):
    await s.mcp("PurchaseResearchStatUpgrade", body={"statId": stat.title()})


async def auto(s):
    """Claim, then buy the lowest stat while affordable."""
    await claim(s)
    levels, points = await state(s)
    bought = []
    for _ in range(40):
        stat = min(STATS, key=levels.get)
        price = cost(levels[stat])
        if price is None or price > points:
            break
        await upgrade(s, stat)
        bought.append(f"{E[stat.title()]} {levels[stat]} → {levels[stat] + 1}")
        levels[stat] += 1
        points -= price
    return "\n".join(bought + [summary(levels, points)])
