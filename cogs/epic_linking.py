import discord
from discord import app_commands
from discord.ext import commands

from core import embeds
from core.constants import E
from auth.settings import READY
from core.epic import LOGIN_URL, EpicError
from core.ui import Owned, notice, reply, session_for, start


class CodeModal(discord.ui.Modal, title="Epic login"):
    code = discord.ui.TextInput(label="authorizationCode", min_length=32, max_length=32)

    async def interaction_check(self, itx):
        return itx.client.allowed(itx.user.id)

    async def on_submit(self, itx):
        bot = itx.client
        await itx.response.defer(thinking=True, ephemeral=True)
        try:
            creds = await bot.epic.create_device_auth(self.code.value.strip())
            bot.db.save_auth(itx.user.id, creds)
            bot.epic.cache.pop(itx.user.id, None)
            session = await session_for(bot, itx.user.id)
        except EpicError as e:
            return await notice(itx, embeds.error(str(e)))
        embed = await embeds.success(session, f"**{session.name}** is linked. Try `/stwlocker`.", "Logged in")
        embed.set_thumbnail(url=await session.skin_icon())
        await itx.followup.send(embed=embed)


class LoginView(Owned):
    def __init__(self, uid):
        super().__init__(uid, 300)
        self.add_item(discord.ui.Button(label="Epic Games", url=LOGIN_URL))

    @discord.ui.button(label="Submit Code", style=discord.ButtonStyle.primary)
    async def submit(self, itx, button):
        await itx.response.send_modal(CodeModal())


class Account(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Link your own Epic account to your Discord profile")
    async def login(self, itx: discord.Interaction):
        if not READY:
            return await itx.response.send_message("Epic sign-in is disabled on this host.", ephemeral=True)
        embed = embeds.base(f"{E['Fortitude']} Link your Epic account",
                            f"{E['Reply']} Press **Epic Games** and sign in.\n"
                            f"{E['Reply']} Copy the 32 character `authorizationCode`.\n"
                            f"{E['Reply']} Press **Submit Code** and paste it into the private box.\n\n"
                            "**Never post the code in chat.** It gives access to your account.")
        await reply(itx, embed=embed, file=embeds.asset(embed, "authCode.png", False), view=LoginView(itx.user.id))

    @app_commands.command(description="Remove all saved logins, squad presets and alerts you own from devBot")
    async def logout(self, itx: discord.Interaction):
        await itx.response.defer(ephemeral=True)
        extra = ""
        try:
            await (await session_for(self.bot, itx.user.id)).revoke()
        except EpicError:
            extra = "\nEpic didn't confirm revocation; change your password to be sure."
        self.bot.db.delete(itx.user.id)
        self.bot.epic.cache.pop(itx.user.id, None)
        await reply(itx, embed=embeds.ok(f"Your login was deleted.{extra}", "Logged out"))

    @app_commands.command(description="Check which linked Epic account is currently active")
    async def whoami(self, itx: discord.Interaction):
        s = await start(itx)
        embed = await embeds.make(s, f"You're linked as **{s.name}**.", title=f"{E['Info']} Linked account")
        embed.set_thumbnail(url=await s.skin_icon())
        await reply(itx, embed=embed)

    @app_commands.command(description="Apply a Support-A-Creator code to your account")
    async def supportcreator(self, itx: discord.Interaction, code: app_commands.Range[str, 2, 32]):
        s = await start(itx)
        await s.mcp("SetAffiliateName", "common_core", {"affiliateName": code})
        await reply(itx, embed=await embeds.success(s, f"Now supporting **{discord.utils.escape_markdown(code)}**."))

    @app_commands.command(description="Collect the Save the World reward for two-factor authentication")
    async def mfaclaim(self, itx: discord.Interaction):
        s = await start(itx)
        await s.mcp("ClaimMfaEnabled", "common_core", {"bClaimForStw": True})
        await reply(itx, embed=await embeds.success(s, "Epic accepted the claim."))


async def setup(bot):
    await bot.add_cog(Account(bot))
