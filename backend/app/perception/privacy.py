import logging
from typing import Optional
from app.perception.types import PrivacySettings

logger = logging.getLogger(__name__)


class PrivacyManager:
    """Gestiona las directivas de privacidad para asegurar que Zelda solo observe lo permitido."""

    def __init__(self, default_settings: Optional[PrivacySettings] = None):
        self.settings = default_settings or PrivacySettings(
            observe_active_window=True,
            observe_application=True,
            observe_window_title=False,      # Protegido por defecto
            observe_processes=True,
            allow_screenshot=False
        )

    def update_settings(
        self,
        observe_active_window: Optional[bool] = None,
        observe_application: Optional[bool] = None,
        observe_window_title: Optional[bool] = None,
        observe_processes: Optional[bool] = None,
        allow_screenshot: Optional[bool] = None
    ) -> PrivacySettings:
        if observe_active_window is not None:
            self.settings.observe_active_window = observe_active_window
        if observe_application is not None:
            self.settings.observe_application = observe_application
        if observe_window_title is not None:
            self.settings.observe_window_title = observe_window_title
        if observe_processes is not None:
            self.settings.observe_processes = observe_processes
        if allow_screenshot is not None:
            self.settings.allow_screenshot = allow_screenshot

        logger.info(f"Políticas de privacidad actualizadas: observe_title={self.settings.observe_window_title}, allow_screenshot={self.settings.allow_screenshot}")
        return self.settings

    def filter_window_title(self, raw_title: Optional[str]) -> Optional[str]:
        """Aplica la regla de privacidad para el título de la ventana."""
        if not self.settings.observe_window_title or not raw_title:
            return None
        return raw_title.strip()

    def filter_application_name(self, raw_name: Optional[str]) -> Optional[str]:
        """Filtra el nombre de la aplicación activa si está deshabilitado."""
        if not self.settings.observe_application or not raw_name:
            return "Aplicación del Sistema"
        return raw_name

    def filter_process_name(self, raw_proc: Optional[str]) -> Optional[str]:
        if not self.settings.observe_processes or not raw_proc:
            return None
        return raw_proc


privacy_manager = PrivacyManager()
