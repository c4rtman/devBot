
import discord
from discord import app_commands

import config

NOT_WHITELISTED = "devBot is in a whitelist cycle and you're not on the list. Ask a developer for access."


async def session_for(bot, uid):
    creds = bot.db.get_auth(uid)
    if not creds:
        raise app_commands.CheckFailure("No Epic account is linked. Run `/login` to connect one.")
    session = await bot.epic.session(uid, creds)
    session.color = bot.db.pref(uid, "color")
    return session


async def start(itx: discord.Interaction):
    """Defer publicly, then return the caller's Epic session."""
    await itx.response.defer(thinking=True)
    return await session_for(itx.client, itx.user.id)


async def reply(itx: discord.Interaction, **kwargs):
    """Send as the first response or as a follow-up, whichever applies."""
    if itx.response.is_done():
        return await itx.followup.send(wait=True, **kwargs)
    await itx.response.send_message(**kwargs)


async def notice(itx: discord.Interaction, embed, delay=config.NOTICE_TTL, ephemeral=False):
    """A short message that removes itself."""
    embed.description = f"{embed.description or ''}\nThis notice closes automatically in {delay} seconds.".strip()
    if itx.response.is_done():
        message = await itx.followup.send(embed=embed, ephemeral=ephemeral, wait=True)
        await message.delete(delay=delay)
    else:
        await itx.response.send_message(embed=embed, ephemeral=ephemeral, delete_after=delay)


class Owned(discord.ui.View):
    """A view only its owner can press."""
    def __init__(self, uid, timeout=600):
        super().__init__(timeout=timeout)
        self.uid = uid

    async def interaction_check(self, itx):
        if itx.user.id != self.uid:
            text = "Only the person who ran this command can use these buttons."
        elif not itx.client.allowed(itx.user.id):
            text = NOT_WHITELISTED
        else:
            return True
        from core import embeds
        await notice(itx, embeds.error(text))
        return False


async def paginate(itx, title, lines, make_embed, per_page=15):
    """Send a long list as pages with arrow buttons."""
    pages = [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [["Nothing here yet."]]

    async def build(index):
        embed = await make_embed("\n".join(pages[index])[:4000], title)
        embed.set_footer(text=f"devBot | Page {index + 1}/{len(pages)} | {len(lines)} total",
                         icon_url=config.AVATAR_URL)
        return embed

    if len(pages) == 1:
        return await reply(itx, embed=await build(0))
    view = TextPages(itx.user.id, build, len(pages))
    await reply(itx, embed=await build(0), view=view)


class TextPages(Owned):
    def __init__(self, uid, build, count):
        super().__init__(uid)
        self.build, self.count, self.index = build, count, 0
        self.previous.disabled = True

    async def turn(self, itx, step):
        self.index = max(0, min(self.count - 1, self.index + step))
        self.previous.disabled = self.index == 0
        self.next.disabled = self.index == self.count - 1
        await itx.response.edit_message(embed=await self.build(self.index), view=self)

    @discord.ui.button(label="Previous", emoji="◀️")
    async def previous(self, itx, button):
        await self.turn(itx, -1)

    @discord.ui.button(label="Next", emoji="▶️")
    async def next(self, itx, button):
        await self.turn(itx, 1)


class Confirm(Owned):
    def __init__(self, uid, action):
        super().__init__(uid, 120)
        self.action = action

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.danger)
    async def accept(self, itx, button):
        from core import embeds
        self.stop()
        await itx.response.edit_message(view=None)
        try:
            embed = await self.action()
        except Exception as error:
            embed = embeds.error(str(error) or "The action failed.")
        await itx.edit_original_response(embed=embed)

    @discord.ui.button(label="Cancel")
    async def decline(self, itx, button):
        from core import embeds
        self.stop()
        await itx.response.edit_message(embed=embeds.note("No changes were made.", "Cancelled"), view=None)
