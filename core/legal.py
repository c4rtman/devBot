ABOUT = (
    "devBot is a Save the World companion that also knows its way around Battle Royale. "
    "Link your Epic account once and you can run your homebase from Discord.\n\n"
    "**See everything you own.** Heroes, guns, melee weapons, traps, survivors and defenders are drawn as "
    "rarity-coloured cards, and your skins, pickaxes, gliders, emotes and wraps as locker pages.\n\n"
    "**Keep your homebase ticking.** Claim daily rewards and free llamas, collect and spend research points, "
    "check loadouts, squads, expeditions, resources and quests, and let devBot do the daily chores for you.\n\n"
    "**Know what's worth playing.** V-Buck, Perk-Up, legendary survivor and Storm Shard alerts, plus the item "
    "shop, news, map and server status.\n\n"
    "Start with `/login`, then pick a category below."
)

TERMS = (
    ("Unofficial", "devBot is not made, endorsed or supported by Epic Games. Fortnite and its artwork belong to Epic."),
    ("Your risk", "devBot uses unofficial Epic endpoints. Using third-party tools may break Epic's terms and "
                  "Epic may restrict accounts. You use devBot at your own risk."),
    ("Your account", "Only link an account you own. A login gives this bot's host access to it. "
                     "Use `/logout` to remove it at any time."),
    ("Your data", "We store your Discord ID, encrypted Epic device login, automation settings, alert channel "
                  "and whitelist entry. We don't sell it."),
    ("Visibility", "Command results are posted in the channel where you run them."),
    ("Fair use", "No spam, abuse or using another person's account. Access can be removed at any time, "
                 "and features may change or stop without notice."),
)


def terms_text():
    return "\n".join(f"**{title}.** {body}" for title, body in TERMS)
