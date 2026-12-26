from core.constants import E
from core.epic import EpicError


async def claim_daily(s):
    data = await s.mcp("ClaimLoginReward")
    note = next((n for n in data.get("notifications", []) if "daysLoggedIn" in n), None)
    if not note:
        raise EpicError("No daily reward info returned. Does this account own Save the World?")
    items = note.get("items") or []
    if not items:
        return f"{E['Info']} Already claimed today (day **{note['daysLoggedIn']}**)."
    got = "\n".join(f"{E['Reply']} **{i.get('quantity', 1)}×** `{i.get('itemType', '?')}`" for i in items)
    return f"{E['Check']} Day **{note['daysLoggedIn']}** claimed!\n{got}"


async def claim_llamas(s):
    """Buys only offers priced at exactly zero."""
    await s.mcp("PopulatePrerolledOffers")
    count = 0
    for store in (await s.catalog()).get("storefronts", []):
        if store.get("name") != "CardPackStorePreroll":
            continue
        for offer in store.get("catalogEntries", []):
            prices = offer.get("prices") or []
            if not prices or prices[0].get("finalPrice") != 0:
                continue
            body = {"offerId": offer["offerId"], "purchaseQuantity": 1, "currency": prices[0]["currencyType"],
                    "currencySubType": prices[0].get("currencySubType", ""), "expectedTotalPrice": 0,
                    "gameContext": ""}
            try:
                await s.mcp("PurchaseCatalogEntry", "common_core", body)
                count += 1
            except EpicError:
                pass
    return f"{E['Check']} Claimed **{count}** free llama(s)." if count else f"{E['Info']} No free llamas right now."
