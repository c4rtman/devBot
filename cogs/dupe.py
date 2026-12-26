import asyncio
import time
import uuid

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import Color, E
from core.epic import EpicError
from core.ui import reply, start

PROFILE = "theater0"
STAGGER = 132
LOCK_TIMEOUT = STAGGER + 45
COOLDOWN = 5

_cooldowns: dict[int, float] = {}
_locks: dict[str, str] = {}


def _account_id(session) -> str | None:
    return (
        getattr(session, "account_id", None)
        or getattr(session, "accountId", None)
        or getattr(session, "id", None)
    )


async def _query_profile(session) -> dict:
    response = await session.mcp("QueryProfile", PROFILE, {})
    return response["profileChanges"][0]["profile"]


def _building_ids(profile: dict) -> list[str]:
    items = profile.get("items") or {}
    return [key for key, item in items.items() if "building" in item.get("templateId", "")]


async def _is_locked(session) -> bool:
    try:
        expiration = await session.lock_expiration(PROFILE)
        return float(expiration or 0) > time.time()
    except EpicError:
        return False


async def _unlock(session, force: bool = False) -> bool:
    if not force and not await _is_locked(session):
        return False
    try:
        await session.mcp("UnlockProfile", PROFILE, {"lockReason": "D"})
        return True
    except EpicError as error:
        if error.not_valid:
            return False
        raise


async def _schedule_unlock(session, account_id: str, run_id: str) -> None:
    await asyncio.sleep(LOCK_TIMEOUT)
    if _locks.get(account_id) != run_id:
        return
    try:
        await _unlock(session)
    except Exception:
        pass


async def _failure(session, text: str):
    return await embeds.make(session, text, Color.ORANGE, f"{E['Cross']} Dupe Failed!")


class Dupe(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Duplicate your backpack or storage in a friend's homebase")
    async def dupe(self, interaction: discord.Interaction):
        session = await start(interaction)
        account_id = _account_id(session)

        if _cooldowns.get(interaction.user.id, 0) > time.time():
            return await reply(
                interaction,
                embed=await embeds.make(
                    session,
                    "Commands are on cooldown, try again in 5 seconds",
                    Color.GRAY,
                    f"{E['Info']} Cooldown",
                ),
            )

        if account_id in _locks:
            return await reply(
                interaction,
                embed=await _failure(
                    session,
                    "A process is already armed on this account\n"
                    "Use `/disarm` first if it is stuck",
                ),
            )

        run_id = str(uuid.uuid4())
        _locks[account_id] = run_id

        message = await reply(
            interaction,
            embed=await embeds.make(
                session,
                f"Time until first dupe attempt: {STAGGER} seconds\n"
                "Do not alter backpack/storage during this process",
                Color.GRAY,
                f"{E['Technology']} Dupe In Progress...",
            ),
        )
        watchdog = asyncio.create_task(_schedule_unlock(session, account_id, run_id))

        try:
            profile = await _query_profile(session)

            if profile.get("ownerAccountId") == account_id:
                return await message.edit(
                    embed=await _failure(
                        session,
                        "You are the homebase owner\n"
                        "Run this in a friend's homebase — the person dropping must **not** be the owner.",
                    )
                )

            if await _is_locked(session):
                expiration = float(profile.get("lockExpiration") or 0)
                if expiration > time.time() + COOLDOWN:
                    return await message.edit(
                        embed=await _failure(
                            session,
                            "EPIC locked your profile before dupe was possible\n"
                            "Run the ..dupe command if you want to try again.",
                        )
                    )

            lock_response = await session.mcp(
                "LockProfile", PROFILE, {"lockReason": "D", "lockCode": run_id}
            )
            lock_expiration = float(
                lock_response["profileChanges"][0]
                .get("profile", {})
                .get("lockExpiration")
                or 0
            )
            wait = min(
                max((int(lock_expiration - time.time()) - 3) if lock_expiration else STAGGER, 10),
                STAGGER,
            )

            buildings = _building_ids(await _query_profile(session))
            if not buildings:
                await _unlock(session)
                return await message.edit(
                    embed=await _failure(session, "No build pieces found on your profile.")
                )

            await session.mcp("DestroyWorldItems", PROFILE, {"itemIds": buildings})

            if _building_ids(await _query_profile(session)):
                return await message.edit(
                    embed=await _failure(
                        session,
                        "Destroy did not commit — profile was still locked.\nTry again.",
                    )
                )

            for remaining in range(wait, -1, -1):
                if remaining % 5 == 0 or remaining == wait:
                    await message.edit(
                        embed=await embeds.make(
                            session,
                            f"Time until first dupe attempt: {remaining} seconds\n"
                            "Do not alter backpack/storage during this process",
                            Color.GRAY,
                            f"{E['Technology']} Dupe In Progress...",
                        )
                    )
                await asyncio.sleep(1)

            await _unlock(session)
            _cooldowns[interaction.user.id] = time.time() + COOLDOWN

            await message.edit(
                embed=await embeds.success(
                    session,
                    "You may now access backpack/storage & drop the items you want to dupe, "
                    "leave the lobby & re-join\n"
                    "Use the ..dupe command again when you re-join if you want to keep duping :)\n\n"
                    "Upon re-joining, if you want to re-dupe the items on the ground you'll need to "
                    "pick up those items then leave & re-join again so it sticks to your inventory first.",
                    "Dupe Successful!",
                )
            )

        except Exception:
            try:
                await _unlock(session, force=True)
            except EpicError:
                pass
            await message.edit(
                embed=await _failure(session, "Something went wrong. Try again in a moment.")
            )
        finally:
            watchdog.cancel()
            if _locks.get(account_id) == run_id:
                _locks.pop(account_id, None)

    @app_commands.command(description="Force-unlock your profile if a dupe got stuck")
    async def disarm(self, interaction: discord.Interaction):
        session = await start(interaction)
        account_id = _account_id(session)

        was_armed = account_id in _locks
        _locks.pop(account_id, None)
        locked = await _is_locked(session)

        if not locked and not was_armed:
            return await reply(
                interaction,
                embed=await embeds.make(
                    session,
                    "Your profile is not locked and no dupe process is armed.\n"
                    "Nothing to disarm.",
                    Color.GRAY,
                    f"{E['Info']} Already unlocked",
                ),
            )

        unlocked = await _unlock(session, force=True)

        if unlocked or locked:
            return await reply(
                interaction,
                embed=await embeds.success(
                    session,
                    "Profile unlocked. Safe to change backpack/storage again",
                    "Disarmed",
                ),
            )

        await reply(
            interaction,
            embed=await embeds.make(
                session,
                "Profile was already unlocked on Epic's side.\n"
                "Bot-side arm flag has been cleared.",
                Color.GRAY,
                f"{E['Info']} Already unlocked",
            ),
        )


async def setup(bot):
    await bot.add_cog(Dupe(bot))
