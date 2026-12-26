import io
from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.epic import EpicError
from core.ui import Confirm, Owned, session_for
from stw import account_api as api


async def private(itx):
    await itx.response.defer(ephemeral=True, thinking=True)
    return await session_for(itx.client, itx.user.id)


async def answer(itx, embed, **extra):
    await itx.followup.send(embed=embed, ephemeral=True, **extra)


class AccountSelect(Owned):
    def __init__(self, uid, accounts, remove):
        super().__init__(uid, 180)
        self.accounts = {a["account_id"]: a for a in accounts[:25]}
        self.remove = remove
        self.pick.options = [discord.SelectOption(label=a["name"][:100], value=key)
                             for key, a in self.accounts.items()]

    @discord.ui.select(placeholder="Select an account")
    async def pick(self, itx, select):
        bot, account = itx.client, self.accounts[select.values[0]]
        if self.remove:
            bot.db.forget(self.uid, account["account_id"])
            text = f"**{account['name']}** was removed from devBot."
        else:
            bot.db.save_auth(self.uid, account)
            text = f"**{account['name']}** is now your active account."
        bot.epic.cache.pop(self.uid, None)
        self.stop()
        await itx.response.edit_message(embed=embeds.ok(text), view=None)


class AccountTools(commands.Cog, name="Account Tools"):
    account = app_commands.Group(name="account", description="Manage your Epic account")

    def __init__(self, bot):
        self.bot = bot

    async def chooser(self, itx, remove):
        accounts = self.bot.db.accounts(itx.user.id)
        if not accounts:
            raise app_commands.CheckFailure("You have no saved accounts. Run `/login` first.")
        await itx.response.send_message(embed=embeds.note("Choose an account below.", "Saved accounts"),
                                        view=AccountSelect(itx.user.id, accounts, remove), ephemeral=True)

    @account.command(description="Choose which saved Epic account devBot will use")
    async def switch(self, itx: discord.Interaction):
        await self.chooser(itx, False)

    @account.command(description="Delete a saved Epic login from devBot")
    async def remove(self, itx: discord.Interaction):
        await self.chooser(itx, True)

    @account.command(description="List the console and social accounts linked to your Epic profile")
    async def connections(self, itx: discord.Interaction):
        s = await private(itx)
        found = await s.call("GET", api.account_url(s, "/externalAuths"))
        lines = [f"**{a.get('type', '?')}**: {a.get('externalDisplayName') or 'hidden'}" for a in found]
        await answer(itx, await embeds.info(s, embeds.bullets(lines) or "Nothing is linked.", "Linked platforms"))

    @account.command(description="Disconnect a linked console or social platform from Epic")
    async def unlink(self, itx: discord.Interaction, platform: str):
        s = await private(itx)
        found = await s.call("GET", api.account_url(s, "/externalAuths"))
        match = next((a["type"] for a in found if a.get("type", "").lower() == platform.lower()), None)
        if not match:
            raise EpicError("That platform is not linked. Check `/account connections`.")

        async def run():
            await s.call("DELETE", api.account_url(s, f"/externalAuths/{match}"))
            return embeds.ok(f"**{match}** was unlinked.")

        await answer(itx, await embeds.info(s, f"Unlink **{match}**?"), view=Confirm(itx.user.id, run))

    @account.command(description="View your Epic display name and real name privately")
    async def details(self, itx: discord.Interaction):
        s = await private(itx)
        a = await s.call("GET", api.account_url(s))
        text = (f"**Display name:** {a.get('displayName', '?')}\n**First name:** {a.get('name', '?')}\n"
                f"**Last name:** {a.get('lastName', '?')}")
        await answer(itx, await embeds.info(s, text, "Account details"))

    @account.command(description="Download your purchase receipt records as a private text file")
    async def receipts(self, itx: discord.Interaction):
        s = await private(itx)
        core = await s.profile("common_core")
        rows = core["stats"]["attributes"].get("in_app_purchases", {}).get("receipts", [])
        file = discord.File(io.BytesIO("\n".join(rows).encode() or b"No receipts."), "receipts.txt")
        await answer(itx, await embeds.success(s, f"**{len(rows)}** receipts."), file=file)

async def setup(bot):
    await bot.add_cog(AccountTools(bot))
