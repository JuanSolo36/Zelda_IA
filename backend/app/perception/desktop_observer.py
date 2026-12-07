import time
from typing import List, Optional, Tuple, Dict
from app.perception.types import PerceptionFact, FactType, ComputerContext, ActiveApplicationInfo, ActiveWindowInfo
from app.perception.privacy import privacy_manager


class DesktopAppAdapter:
    """Clasificador de tipos de aplicación y generador de inferencias contextualmente acotadas."""

    DEV_PROCESSES = ["code.exe", "cursor.exe", "pycharm64.exe", "devenv.exe", "windowsterminal.exe", "powershell.exe", "cmd.exe"]
    MEDIA_PROCESSES = ["spotify.exe", "vlc.exe", "wmplayer.exe", "itunes.exe"]
    BROWSER_PROCESSES = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe"]

    @classmethod
    def classify_app_context(cls, process_name: Optional[str], window_title: Optional[str]) -> Tuple[str, List[PerceptionFact]]:
        facts: List[PerceptionFact] = []
        app_category = "general"

        if not process_name:
            return app_category, facts

        proc_lower = process_name.lower()

        # 1. Aplicaciones de desarrollo / Programación
        if any(p in proc_lower for p in cls.DEV_PROCESSES):
            app_category = "development"
            facts.append(PerceptionFact(
                type=FactType.FACT,
                content=f"Aplicación de desarrollo activa: {process_name}",
                confidence=1.0,
                source="desktop_observer"
            ))
            facts.append(PerceptionFact(
                type=FactType.INFERENCE,
                content="El usuario probablemente está desarrollando o editando código.",
                confidence=0.85,
                source="desktop_observer"
            ))

        # 2. Aplicaciones de música / Multimedia
        elif any(p in proc_lower for p in cls.MEDIA_PROCESSES):
            app_category = "media"
            facts.append(PerceptionFact(
                type=FactType.FACT,
                content=f"Aplicación multimedia activa: {process_name}",
                confidence=1.0,
                source="desktop_observer"
            ))
            facts.append(PerceptionFact(
                type=FactType.INFERENCE,
                content="El usuario tiene música o contenido multimedia reproduciéndose.",
                confidence=0.80,
                source="desktop_observer"
            ))

        # 3. Navegadores web
        elif any(p in proc_lower for p in cls.BROWSER_PROCESSES):
            app_category = "browser"
            facts.append(PerceptionFact(
                type=FactType.FACT,
                content=f"Navegador web activo: {process_name}",
                confidence=1.0,
                source="desktop_observer"
            ))
            facts.append(PerceptionFact(
                type=FactType.INFERENCE,
                content="El usuario está navegando o consultando información en internet.",
                confidence=0.75,
                source="desktop_observer"
            ))

        else:
            facts.append(PerceptionFact(
                type=FactType.FACT,
                content=f"Aplicación activa en primer plano: {process_name}",
                confidence=1.0,
                source="desktop_observer"
            ))

        # Añadir título de ventana si está permitido por privacidad
        if window_title and privacy_manager.settings.observe_window_title:
            facts.append(PerceptionFact(
                type=FactType.FACT,
                content=f"Título de la ventana activa: '{window_title}'",
                confidence=1.0,
                source="desktop_observer"
            ))

        return app_category, facts


class DesktopObserver:
    """Observador del entorno de escritorio que recopila hechos sin captura visual ni OCR."""

    @classmethod
    def observe(
        cls,
        app_info: Optional[ActiveApplicationInfo],
        win_info: Optional[ActiveWindowInfo],
        idle_seconds: float,
        is_game: bool = False,
        game_name: Optional[str] = None
    ) -> List[PerceptionFact]:
        facts: List[PerceptionFact] = []

        # Si la privacidad está pausada, no generar hechos
        if privacy_manager.settings.is_paused:
            return facts

        proc_name = app_info.process_name if app_info else None
        title = win_info.title if win_info else None

        # 1. Hechos de la aplicación
        if privacy_manager.settings.observe_application and proc_name:
            _, app_facts = DesktopAppAdapter.classify_app_context(proc_name, title)
            facts.extend(app_facts)

        # 2. Hechos de videojuegos
        if is_game and game_name:
            facts.append(PerceptionFact(
                type=FactType.FACT,
                content=f"El videojuego '{game_name}' está ejecutándose en pantalla.",
                confidence=1.0,
                source="desktop_observer"
            ))

        # 3. Hechos de inactividad
        if idle_seconds > 600:
            facts.append(PerceptionFact(
                type=FactType.FACT,
                content=f"Inactividad prolongada del usuario ({int(idle_seconds)}s sin teclado/ratón).",
                confidence=1.0,
                source="desktop_observer"
            ))
            facts.append(PerceptionFact(
                type=FactType.INFERENCE,
                content="El usuario probablemente está descansando o ausente del escritorio.",
                confidence=0.90,
                source="desktop_observer"
            ))

        return facts
