import os

LAUNCHER_ID = os.getenv("EPIC_CLIENT_ID", "")
LAUNCHER = os.getenv("EPIC_LOGIN_AUTH", "")
ANDROID = os.getenv("EPIC_SESSION_AUTH", "")
READY = bool(LAUNCHER_ID and LAUNCHER and ANDROID)
