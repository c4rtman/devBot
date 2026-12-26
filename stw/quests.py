from .profile import find


def daily_quests(profile):
    return [(k, v["templateId"].split(":", 1)[1]) for k, v in find(profile, "Quest:daily_").items()
            if v.get("attributes", {}).get("quest_state") == "Active"]
