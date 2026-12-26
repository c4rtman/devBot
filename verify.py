import asyncio
from cryptography.fernet import Fernet
import config
from core.bot import DevBot, ROOT
from discord import app_commands

async def main():
    config.ENCRYPTION_KEY = Fernet.generate_key().decode()
    config.DB_PATH = ":memory:"
    bot = DevBot()
    async with bot:
        for p in sorted((ROOT / "cogs").glob("[a-z]*.py")):
            await bot.load_extension("cogs." + p.stem)
        leaves = sorted((c for c in bot.tree.walk_commands() if not isinstance(c, app_commands.Group)),key=lambda c:c.qualified_name)
        from core.directory import directory, syntax
        from cogs.help_and_status import HelpView
        from aiohttp.test_utils import TestServer, TestClient
        groups = directory(bot)
        view = HelpView(1, groups)
        assert len(view.pick.options) <= 25
        assert len(bot.tree.get_commands()) <= 100
        assert len(leaves) == len({c.qualified_name for c in leaves})
        for group in groups.values():
            assert sum(len(syntax(c)) + len(c.description) + 80 for c in group) < 4000
        icon = await bot.cosmetics.icon({"id": "EID_ScoreCardBurger"})
        assert icon and icon.exists()
        async with TestClient(TestServer(bot.website.app())) as client:
            for route in ("/", "/commands", "/status", "/docs", "/terms", "/api/status"):
                response = await client.get(route)
                assert response.status == 200, route
                if route == "/commands":
                    body = await response.text()
                    assert "/stw bag" in body and "/admin blacklist" not in body
        print(len(bot.tree.get_commands()),len(leaves))
        for c in leaves:
            assert 1 <= len(c.description) <= 100
        for c in bot.tree.get_commands():
            c.to_dict(bot.tree)

if __name__ == "__main__":
    asyncio.run(main())
