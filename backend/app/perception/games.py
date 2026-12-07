import logging
from typing import Optional, Dict, Tuple

logger = logging.getLogger(__name__)

# Lista de procesos y patrones comunes de videojuegos en Windows
KNOWN_GAMES: Dict[str, str] = {
    "valorant-win64-shipping.exe": "VALORANT",
    "leagueclientux.exe": "League of Legends",
    "league of legends.exe": "League of Legends",
    "javaw.exe": "Minecraft",
    "minecraft.exe": "Minecraft",
    "genshinimpact.exe": "Genshin Impact",
    "honkaistarrail.exe": "Honkai: Star Rail",
    "fortniteclient-win64-shipping.exe": "Fortnite",
    "overwatch.exe": "Overwatch",
    "cs2.exe": "Counter-Strike 2",
    "csgo.exe": "Counter-Strike: Global Offensive",
    "dota2.exe": "Dota 2",
    "robloxplayerbeta.exe": "Roblox",
    "cyberpunk2077.exe": "Cyberpunk 2077",
    "eldenring.exe": "Elden Ring",
    "gta5.exe": "Grand Theft Auto V",
    "rocketleague.exe": "Rocket League",
    "osu!.exe": "osu!",
}


class GameDetectionProvider:
    """Proveedor ligero de detección de videojuegos en ejecución."""

    def check_game(self, process_name: Optional[str], window_title: Optional[str]) -> Tuple[bool, Optional[str]]:
        if not process_name:
            return False, None

        proc_lower = process_name.lower()
        if proc_lower in KNOWN_GAMES:
            return True, KNOWN_GAMES[proc_lower]

        # Comprobación adicional por título si está disponible
        if window_title:
            title_lower = window_title.lower()
            for pattern, name in [
                ("minecraft", "Minecraft"),
                ("genshin impact", "Genshin Impact"),
                ("honkai: star rail", "Honkai: Star Rail"),
                ("valorant", "VALORANT"),
                ("league of legends", "League of Legends"),
            ]:
                if pattern in title_lower:
                    return True, name

        return False, None


game_provider = GameDetectionProvider()
