import sys
import ctypes
import logging
from abc import ABC, abstractmethod
from typing import Optional
from app.perception.types import ActiveWindowInfo
from app.perception.privacy import privacy_manager
from app.perception.applications import application_provider

logger = logging.getLogger(__name__)


class WindowProvider(ABC):
    """Interfaz abstracta para obtener información sobre la ventana activa."""

    @abstractmethod
    def get_active_window(self) -> Optional[ActiveWindowInfo]:
        pass


class WindowsWindowProvider(WindowProvider):
    """Proveedor de detección de ventanas de Windows usando ctypes."""

    def __init__(self):
        self._user32 = None
        if sys.platform == "win32":
            try:
                self._user32 = ctypes.windll.user32
            except Exception as e:
                logger.warning(f"No se pudo cargar user32 en WindowProvider: {e}")

    def get_active_window(self) -> Optional[ActiveWindowInfo]:
        if not self._user32:
            return None

        try:
            hwnd = self._user32.GetForegroundWindow()
            if not hwnd:
                return None

            length = self._user32.GetWindowTextLengthW(hwnd)
            raw_title = ""
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                self._user32.GetWindowTextW(hwnd, buf, length + 1)
                raw_title = buf.value

            # Obtener aplicación asociada
            app_info = application_provider.get_active_application()
            app_name = app_info.name if app_info else "Sistema"
            proc_name = app_info.process_name if app_info else "system.exe"

            # Aplicar filtro de privacidad al título
            filtered_title = privacy_manager.filter_window_title(raw_title)

            return ActiveWindowInfo(
                title=filtered_title,
                app_name=app_name,
                process_name=proc_name
            )

        except Exception as e:
            logger.debug(f"Error al obtener ventana activa en Windows: {e}")
            return None


window_provider = WindowsWindowProvider()
