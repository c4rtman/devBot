from discord import app_commands

LABELS = {"General": "Getting started", "Homebase": "Homebase", "StwTools": "Inventory & squads",
          "Profile": "Player stats", "Locker": "Battle Royale locker", "Fortnite": "Fortnite news",
          "Lookup": "Player search", "Missions": "Missions & quests", "Friends": "Friends & party"}

def directory(bot):
    groups = {}
    for name, cog in bot.cogs.items():
        if name in {"Developer", "Administration"}:
            continue
        commands = [c for c in cog.walk_app_commands() if not isinstance(c, app_commands.Group)]
        if commands:
            groups[LABELS.get(name, name)] = sorted(commands, key=lambda c: c.qualified_name)
    return dict(sorted(groups.items(), key=lambda item: (item[0] != "Getting started", item[0])))

def syntax(command):
    parts = ["/" + command.qualified_name]
    for option in command.parameters:
        parts.append(f"<{option.display_name}>" if option.required else f"[{option.display_name}]")
    return " ".join(parts)
