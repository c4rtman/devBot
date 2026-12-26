import os

from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
GUILD_ID = int(os.getenv("GUILD_ID") or 0)
DB_PATH = os.getenv("DB_PATH", "bot.db")

SHARD_COUNT = max(1, int(os.getenv("SHARD_COUNT") or 8))
WEB_ENABLED = os.getenv("WEB_ENABLED", "1") == "1"
WEB_HOST = os.getenv("WEB_HOST", "0.0.0.0")
WEB_PORT = int(os.getenv("WEB_PORT") or 8080)
WEBSITE_URL = os.getenv("WEBSITE_URL", "").rstrip("/")

DEV_IDS = frozenset(int(x.strip()) for x in os.getenv("DEV_IDS", "").split(",") if x.strip())
AVATAR_URL = ("https://cdn.discordapp.com/avatars/1586158083229622304/"
              "fe51674a67c700a987c298d153b99df7.webp?size=3072")

NOTICE_TTL = 10
STW_ICON_BASE_URL = os.getenv("STW_ICON_BASE_URL", "").rstrip("/")


def require():
    if not TOKEN or not ENCRYPTION_KEY:
        raise SystemExit("Set DISCORD_TOKEN and ENCRYPTION_KEY in .env (see .env.example)")
