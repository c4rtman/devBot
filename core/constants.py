"""Colors and emojis (from Koex)."""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"


class Color:
    STORM = 0xEA2147
    RED = 0xFA4459
    ORANGE = 0xF8602C
    YELLOW = 0xFADC44
    GREEN = 0x04D46C
    BLUE = 0x44A8FA
    PINK = 0xF37FFE
    GRAY = 0x2F3136


EMOJIS = {
    "Check": (1195134674805194762, "✅"), "Cross": (1195134673727275180, "❌"),
    "Reply": (1195144652546908200, "↪️"), "Fortitude": (1195134671604961370, "❤️"),
    "GoGnome": (1195134820599205938, "🍄"), "GuardianAngel": (1195134680710791199, "😇"),
    "Info": (1195134672624177204, "ℹ️"), "LootLegend": (1195134755805610044, "💰"),
    "Offense": (1195134669801390190, "⚔️"), "PlaysWellWithOthers": (1195134756556390543, "🤝"),
    "Resistance": (1195134754614411315, "🛡️"), "SeasonXP": (1195133854390960149, "⭐"),
    "TalentedBuilder": (1195134676155777157, "🔨"), "Technology": (1195134753259659294, "⚙️"),
    "UnspeakableHorrors": (1195134677300826263, "👻"), "WorldExplorer": (1195138550858002573, "🌍"),
    "Research": (1195877395568267365, "🔬"),
}


class EmojiStore:
    def __init__(self):
        self.found = {}

    def __getitem__(self, name):
        return self.found.get(name) or EMOJIS[name][1]


E = EmojiStore()
