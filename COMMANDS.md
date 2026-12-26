Command reference
=================

Angle brackets mark required options. Square brackets mark optional options.

Account  ·  cogs/epic_linking.py
---------------------------

- `/login` — Link your own Epic account to your Discord profile
- `/logout` — Remove all saved logins, squad presets and alerts you own from devBot
- `/whoami` — Check which linked Epic account is currently active
- `/supportcreator <code>` — Apply a Support-A-Creator code to your account
- `/mfaclaim` — Collect the Save the World reward for two-factor authentication

Account Tools  ·  cogs/linked_accounts.py
---------------------------

- `/account switch` — Choose which saved Epic account devBot will use
- `/account remove` — Delete a saved Epic login from devBot
- `/account connections` — List the console and social accounts linked to your Epic profile
- `/account unlink <platform>` — Disconnect a linked console or social platform from Epic
- `/account details` — View your Epic display name and real name privately
- `/account receipts` — Download your purchase receipt records as a private text file

Administration  ·  cogs/preferences_and_access.py
---------------------------

- `/admin blacklist <user> <blocked>` — Deny or restore a Discord user's access to devBot
- `/admin tier <user> [value]` — Check or change a Discord user's access tier

Automation  ·  cogs/scheduled_rewards.py
---------------------------

- `/autodaily <enabled>` — Toggle automatic daily reward claims and direct message updates
- `/autoresearch <enabled>` — Toggle daily research collection and automatic point spending
- `/autollamas <enabled>` — Turn daily free llama claims on or off
- `/automation` — Review your scheduled rewards, research and llama claims
- `/alertchannel [kind]` — Schedule daily V-Buck or survivor alerts in this channel
- `/alertstop` — Turn off scheduled mission alerts for this server

Developer  ·  cogs/whitelist_management.py
---------------------------

- `/whitelist <user>` — Grant a Discord user access during a whitelist cycle
- `/whiteliststop <user>` — Remove a Discord user from the whitelist
- `/whiteliststart` — Restrict devBot access to whitelisted users
- `/whitelistend` — End restricted access and reopen devBot to eligible users
- `/whitelisted` — List Discord users with whitelist access
- `!sync` — Sync Discord slash commands for the configured server or global scope

Fortnite  ·  cogs/fortnite_news.py
---------------------------

- `/shop` — Browse today's Battle Royale shop offers
- `/news [mode]` — Read the latest Save the World or Battle Royale news
- `/cosmetic <name>` — Search the cosmetic catalogue for an outfit, pickaxe or emote
- `/newcosmetics` — Browse cosmetics introduced in the latest Fortnite update
- `/map` — View the current Battle Royale island map
- `/creatorcode <code>` — Look up a Support-A-Creator code
- `/serverstatus` — Check whether Fortnite services are online
- `/timers` — Check the countdown to the next daily and weekly resets

Friends  ·  cogs/social_commands.py
---------------------------

- `/friendlist` — List your Epic friends
- `/friendrequests` — Review incoming Epic friend requests
- `/blocklist` — List players on your Epic block list
- `/block <username>` — Block an Epic player by username
- `/unblock <username>` — Remove a player from your Epic block list
- `/friend <username>` — Send a friend request or accept a pending request by username
- `/unfriend <username>` — Remove a player from your Epic friends list
- `/managefriends` — Open the menu for managing multiple friend requests or friends
- `/leaveparty` — Exit your current Fortnite party
- `/favorite <code>` — Save an island or playlist to your favorites using its code

General  ·  cogs/help_and_status.py
---------------------------

- `/help` — Browse commands by category and see which options they take
- `/tos` — Read devBot's terms and account data policy
- `/ping` — Measure the bot's connection latency to Discord
- `/botstatus` — Check Discord shard health, latency, server count and member totals
- `/invite` — Get the link to add devBot to another Discord server
- `/website` — Open the devBot website and command directory
- `/uptime` — See how long devBot has been running since its last restart

Homebase  ·  cogs/homebase_management.py
---------------------------

- `/resources [group]` — Check your gold, Perk-Up, evolution materials and XP balances
- `/loadouts` — Review the heroes assigned to your loadouts
- `/squads` — See which survivors are assigned to each squad
- `/expeditions` — Check the time remaining on your active expeditions
- `/mychests` — List unopened llamas in your inventory
- `/collectionbook` — Check how many items are in your collection book
- `/homebasename [new_name]` — Check your homebase name or enter a new one

Locker  ·  cogs/battle_royale_locker.py
---------------------------

- `/locker [category] [rarity] [sort]` — Generate a visual overview of your Battle Royale cosmetics
- `/skins [rarity]` — Browse the outfits in your Battle Royale locker
- `/pickaxes [rarity]` — Browse the harvesting tools in your locker
- `/emotes [rarity]` — Browse the emotes in your Battle Royale locker
- `/lockercount` — Count the cosmetics in your Battle Royale locker
- `/equipped` — See which Battle Royale outfit you currently have equipped
- `/archive <name> <archived>` — Hide an owned cosmetic in your archive or restore it to your locker

Locker Extras  ·  cogs/locker_exports.py
---------------------------

- `/lockerplus special <kind> [player]` — Filter your locker for exclusives, Crew items or both
- `/lockerplus text [player]` — Export a Battle Royale cosmetic collection as a text file
- `/lockerplus fngg` — Open your cosmetic collection in the fortnite.gg locker viewer

Lookup  ·  cogs/player_lookup.py
---------------------------

- `/lookup <query>` — Find an Epic player and view their linked platforms

Missions  ·  cogs/mission_alerts.py
---------------------------

- `/vbuckalerts` — Find today's missions with V-Buck rewards
- `/alerts <reward>` — Find missions offering Perk-Up, survivors, heroes or Storm Shards
- `/quests` — Review your active daily Save the World quests
- `/reroll <number>` — Replace a daily quest using its number from /quests

Profile  ·  cogs/player_stats.py
---------------------------

- `/profile` — View your Save the World player profile
- `/vbucks` — Check your V-Buck balances
- `/accolades` — Check the XP you earned from Save the World accolades
- `/inventory` — Review your heroes, survivors, schematics and resource totals

Research  ·  cogs/research_upgrades.py
---------------------------

- `/research` — Collect available research points from your homebase
- `/upgrade <stat>` — Spend research points to improve one homebase stat

Rewards  ·  cogs/daily_rewards.py
---------------------------

- `/daily` — Collect your available Save the World daily login reward
- `/llamas` — Collect available free llamas from the shop
- `/claimall` — Collect your daily reward, free llamas and research together

STW Locker  ·  cogs/save_the_world_locker.py
---------------------------

- `/stwlocker [category] [rarity] [sort]` — Generate images of your complete Save the World collection
- `/fulllocker` — Generate locker images for both Save the World and Battle Royale
- `/heroes [rarity]` — Browse your Save the World heroes as cards
- `/weapons [rarity]` — Browse your ranged and melee weapon cards
- `/traps [rarity]` — Browse your trap schematic cards
- `/survivors [rarity]` — Browse your Save the World survivor cards
- `/defenders [rarity]` — Browse your Save the World defenders as cards
- `/search <name>` — Find an item by name in your Save the World collection
- `/stwexport` — Export your Save the World locker as a text file

STW Tools  ·  cogs/inventory_and_squads.py
---------------------------

- `/stw bag <where>` — Generate images of your backpack, storage or Ventures inventory
- `/stw switchloadout` — Activate a different saved hero loadout
- `/stw expand <target>` — Increase your backpack or storage capacity
- `/stw skiptutorial` — Skip the introductory Save the World tutorial
- `/stw xpboost [amount]` — Apply XP boosts from your inventory
- `/stw giftboost <player> [amount]` — Send XP boosts to another player
- `/stw difficultyrewards [player]` — Check for outstanding mission difficulty rewards
- `/stw stormking [player]` — Track Storm King quests and review your Storm King schematics
- `/stw overview [player]` — View Save the World stats for yourself or another player
- `/squadpreset save <name>` — Save your current survivor squads as a reusable preset
- `/squadpreset list` — List your saved survivor squad arrangements
- `/squadpreset equip <name>` — Apply a saved survivor squad arrangement
- `/squadpreset delete <name>` — Delete a saved survivor squad arrangement

Settings  ·  cogs/preferences_and_access.py
---------------------------

- `/settings color <value>` — Customize your embed accent using a six-digit hex color
- `/settings privacy <locker>` — Choose who can view your Battle Royale locker

Store and Lobby  ·  cogs/shop_and_lobby.py
---------------------------

- `/store shop` — Browse numbered offers for purchases and gifts
- `/store buy <number>` — Spend V-Bucks on a numbered offer from /store shop
- `/store gift <number> <friend> [message]` — Send a numbered shop offer to a friend as a gift
- `/store platform <platform>` — Choose which platform's V-Buck balance to spend from
- `/store creator` — Check which creator code is active on your account
- `/lobby mfa` — Collect the Battle Royale reward for two-factor authentication
- `/lobby afk` — Check today's Creative XP progress
- `/lobby playlist <name>` — Search for a Fortnite playlist by name
