from stw.profile import find

from .cosmetics import RANK, TYPES, style


def owned(athena, catalogue, category, rarity=None, sort="Rarity"):
    ids = {v["templateId"].split(":", 1)[1].lower() for v in find(athena, TYPES[category]).values()}
    items = [catalogue[i] for i in ids if i in catalogue]
    if rarity:
        items = [i for i in items if style(i) == rarity]
    if sort == "Name":
        return sorted(items, key=lambda i: i["name"].lower())

    def rank(i):
        key = style(i)
        return -(RANK.index(key) if key in RANK else len(RANK)), i["name"].lower()

    return sorted(items, key=rank)
