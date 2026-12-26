devBot 2.0
===========

PebbleHost upgrade
------------------

1. Stop the bot and back up the existing directory, including .env and all bot.db files. Extract this release into a clean directory. Old cogs would be loaded twice if left alongside the renamed files.
2. Restore your database and private environment settings. Keep the same ENCRYPTION_KEY for existing records. Never send your .env or database to anyone. For a fresh installation use .env.example as a template and generate a Fernet key locally.
3. Set DISCORD_TOKEN and ENCRYPTION_KEY. Set DEV_IDS to your own comma-separated Discord user IDs. Leaving it empty grants no developer access. Set SHARD_COUNT to suit your application. Choose the assigned hosting port for WEB_PORT or set WEB_ENABLED=0. Enable Server Members and Message Content intents for this configuration.
4. Use Python 3.11 or 3.12, install requirements.txt, run python verify.py and start main.py. The offline check uses an in-memory database. GUILD_ID restricts new syncs to a test server when set. Old global registrations may remain until a global sync.
5. Open /help in Discord or /commands on the website. The developer-only !sync refreshes command registrations.

Compatibility
-------------

The existing Epic integration uses unofficial endpoints. No third-party credentials are shipped. Account linking is disabled by default. EPIC_CLIENT_ID, EPIC_LOGIN_AUTH and EPIC_SESSION_AUTH are only for an authorized compatible integration. Ordinary app credentials may not support these operations. Live access is unverified. Account-dependent commands and automation need working Epic access. Only use a trusted private host.

auth/settings.py reads environment configuration. tokens/encrypted_store.py preserves the existing SQLite schema and encrypts saved Epic credentials. Live sessions stay in memory. Keep bot.db private. Use /account remove for a single login. /logout removes all saved logins and presets for the caller and their alert subscriptions.

Changes
-------

The website and Discord use core/directory.py. The public command list omits developer and administration categories. See COMMANDS.md for the complete registered list. The locker checks bundled cosmetic IDs before downloading missing icons. Other source artwork is retained for reference. The image bundle does not supply a complete STW icon set.

SOURCES.json records ten repository trees. External executable projects, credential conversion and account-checking tools were not merged. Removed duplication and forced unlock, ghost equip, raw MCP, login-with-secret, exchange and token export, account-page login links, launch commands, session termination, account rename, anti-cheat lookup and custom lobby level and crown overrides. Use official account settings for account changes. No live credentials or databases are included.
