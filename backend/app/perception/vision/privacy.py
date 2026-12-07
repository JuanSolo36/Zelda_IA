import logging
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)


class VisionPrivacyGuard:
    """Protector de privacidad especializado para análisis visual y prevención de fuga de datos confidenciales."""

    def __init__(self, sensitive_apps: Optional[List[str]] = None):
        self.sensitive_apps = sensitive_apps or [
            "1password",
            "bitwarden",
            "keepass",
            "lastpass",
            "dashlane",
            "authy",
            "banca",
            "bank",
            "steam guard",
            "authenticator"
        ]

    def is_safe_to_analyze(
        self,
        active_app: Optional[str],
        window_title: Optional[str]
    ) -> Tuple[bool, str]:
        """
        Evalúa si la ventana o aplicación activa es segura para ser analizada visualmente.
        Bloquea automáticamente gestores de contraseñas, bancos o pantallas de autenticación.
        """
        targets = []
        if active_app:
            targets.append(active_app.lower())
        if window_title:
            targets.append(window_title.lower())

        for target in targets:
            for sensitive in self.sensitive_apps:
                if sensitive.lower() in target:
                    logger.warning(f"Análisis visual bloqueado por seguridad: '{sensitive}' detectado en '{target}'")
                    return False, f"Aplicación o ventana sensible detectada: '{sensitive}'"

        return True, "Seguro para análisis visual"
