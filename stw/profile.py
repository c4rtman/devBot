def find(profile, prefix):
    return {k: v for k, v in profile.get("items", {}).items()
            if v.get("templateId", "").lower().startswith(prefix.lower())}


def total(profile, prefix):
    return sum(i.get("quantity", 0) for i in find(profile, prefix).values())
