"""Minimal async client for Epic's unofficial API."""
import time

import aiohttp
from auth.settings import ANDROID, LAUNCHER, LAUNCHER_ID

ACCOUNT = "https://account-public-service-prod.ol.epicgames.com/account/api"
FN = "https://fngw-mcp-gc-livefn.ol.epicgames.com/fortnite/api"
ACCOUNTS_AVATAR = "https://avatar-service-prod.identity.live.on.epicgames.com/v1/avatar/fortnite/ids"
LOCKER = "https://fngw-svc-gc-livefn.ol.epicgames.com/api/locker/v4/62a9473a2dca46b29ccf17577fcf42d7/account"
FRIENDS = "https://friends-public-service-prod.ol.epicgames.com/friends/api/v1"
DISCOVERY = "https://fn-service-discovery-live-public.ogs.live.on.epicgames.com/api/v1"
DEFAULT_SKIN = "cid_001_athena_commando_f_default"


def icon_url(cosmetic_id):
    return f"https://fortnite-api.com/images/cosmetics/br/{cosmetic_id.lower()}/smallicon.png"


def find_character(node):
    """First AthenaCharacter id anywhere inside a locker response."""
    if isinstance(node, str):
        return node.split(":", 1)[1] if node.startswith("AthenaCharacter:") else None
    values = node.values() if isinstance(node, dict) else node if isinstance(node, list) else []
    return next(filter(None, map(find_character, values)), None)


LOGIN_URL = f"https://www.epicgames.com/id/login?redirectUrl=https%3A%2F%2Fwww.epicgames.com%2Fid%2Fapi%2Fredirect%3FclientId%3D{LAUNCHER_ID}%26responseType%3Dcode"
AGENT = "Fortnite/++Fortnite+Release-39.40-CL-50341043 Windows/10.0.26100.1.256.64bit"


class EpicError(Exception):
    def __init__(self, message, code=None, status=None):
        super().__init__(message)
        self.code = code
        self.status = status

    @property
    def not_valid(self):
        """Epic rejected the operation for the profile's current state."""
        return "not valid" in str(self).lower()


class Epic:
    def __init__(self):
        self.http = None
        self.cache = {}

    async def start(self):
        self.http = aiohttp.ClientSession(headers={"User-Agent": AGENT}, timeout=aiohttp.ClientTimeout(total=30))

    async def close(self):
        if self.http:
            await self.http.close()

    async def request(self, method, url, auth, **kwargs):
        headers = {"Authorization": auth, "X-EpicGames-Language": "en", "Accept-Language": "en"}
        try:
            async with self.http.request(method, url, headers=headers, **kwargs) as r:
                if r.status == 204:
                    return {}
                data = await r.json(content_type=None)
                if r.status >= 400:
                    raise EpicError((data or {}).get("errorMessage", f"Epic returned HTTP {r.status}"),
                                    (data or {}).get("errorCode"), r.status)
                return data
        except (aiohttp.ClientError, TimeoutError, ValueError) as e:
            raise EpicError("Couldn't reach Epic. Try again later.") from e

    async def token(self, basic, **form):
        if not basic:
            raise EpicError("Epic integration is disabled on this host.")
        return await self.request("POST", f"{ACCOUNT}/oauth/token", basic, data=form)

    async def create_device_auth(self, code: str) -> dict:
        """Authorization code -> exchange code -> Android token -> device auth."""
        first = await self.token(LAUNCHER, grant_type="authorization_code", code=code)
        ex = await self.request("GET", f"{ACCOUNT}/oauth/exchange", f"bearer {first['access_token']}")
        tok = await self.token(ANDROID, grant_type="exchange_code", exchange_code=ex["code"], token_type="eg1")
        dev = await self.request("POST", f"{ACCOUNT}/public/account/{tok['account_id']}/deviceAuth",
                              f"bearer {tok['access_token']}", json={})
        return {"account_id": dev["accountId"], "device_id": dev["deviceId"], "secret": dev["secret"],
                "name": tok.get("displayName", "Unknown")}

    async def session(self, uid: int, creds: dict) -> "Session":
        cached = self.cache.get(uid)
        if cached and cached[0] > time.time():
            return cached[1]
        tok = await self.token(ANDROID, grant_type="device_auth", token_type="eg1", account_id=creds["account_id"],
                               device_id=creds["device_id"], secret=creds["secret"])
        session = Session(self, creds, tok["access_token"])
        self.cache[uid] = (time.time() + tok.get("expires_in", 3600) - 120, session)
        return session


class Session:
    def __init__(self, epic, creds, token):
        self.epic, self.creds, self.auth = epic, creds, f"bearer {token}"
        self.account_id, self.name = creds["account_id"], creds["name"]
        self._skin = (0, None)

    async def call(self, method, url, **kwargs):
        return await self.epic.request(method, url, self.auth, **kwargs)

    async def skin_id(self):
        """Equipped outfit, falling back to the account avatar."""
        if self._skin[0] > time.time():
            return self._skin[1]
        found = None
        try:
            data = await self.call("GET", f"{LOCKER}/{self.account_id}/items")
            found = find_character(data.get("activeLoadoutGroup", {}))
        except EpicError:
            pass
        if not found:
            try:
                data = await self.call("GET", ACCOUNTS_AVATAR, params={"accountIds": self.account_id})
                found = data[0]["avatarId"].split(":")[-1]
            except (EpicError, LookupError, KeyError):
                pass
        self._skin = (time.time() + 300, found or DEFAULT_SKIN)
        return self._skin[1]

    async def skin_icon(self):
        return icon_url(await self.skin_id())

    async def mcp(self, operation, profile="campaign", body=None):
        url = f"{FN}/game/v2/profile/{self.account_id}/client/{operation}?profileId={profile}"
        return await self.epic.request("POST", url, self.auth, json=body or {})

    async def profile(self, profile="campaign", operation="QueryProfile"):
        data = await self.mcp(operation, profile)
        return data["profileChanges"][0]["profile"]

    async def catalog(self):
        return await self.epic.request("GET", f"{FN}/storefront/v2/catalog", self.auth)

    async def world(self):
        return await self.epic.request("GET", f"{FN}/game/v2/world/info", self.auth)

    async def revoke(self):
        url = f"{ACCOUNT}/public/account/{self.account_id}/deviceAuth/{self.creds['device_id']}"
        await self.epic.request("DELETE", url, self.auth)
