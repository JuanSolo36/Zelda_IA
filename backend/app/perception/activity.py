import sys
import ctypes
import logging
from abc import ABC, abstractmethod
from typing import Optional
from app.perception.types import UserActivityState

logger = logging.getLogger(__name__)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("dwTime", ctypes.c_ulong)
    ]


class ActivityProvider(ABC):
    """Interfaz abstracta para detectar el estado de actividad/inactividad del usuario."""

    @abstractmethod
    def get_user_activity(self, idle_threshold_seconds: float = 300.0) -> UserActivityState:
        pass


class WindowsActivityProvider(ActivityProvider):
    """
    Proveedor de inactividad de Windows utilizando GetLastInputInfo.
    NO registra teclas, NO almacena clics, NO captura contenido.
    Solo calcula el tiempo transcurrido desde el último input global del sistema operativo.
    """

    def __init__(self):
        self._user32 = None
        self._kernel32 = None
        if sys.platform == "win32":
            try:
                self._user32 = ctypes.windll.user32
                self._kernel32 = ctypes.windll.kernel32
            except Exception as e:
                logger.warning(f"No se pudieron cargar DLLs en ActivityProvider: {e}")

    def get_user_activity(self, idle_threshold_seconds: float = 300.0) -> UserActivityState:
        if not self._user32 or not self._kernel32:
            return UserActivityState(is_active=True, idle_seconds=0.0)

        try:
            lii = LASTINPUTINFO()
            lii.cbSize = ctypes.sizeof(LASTINPUTINFO)

            if self._user32.GetLastInputInfo(ctypes.byref(lii)):
                tick_count = self._kernel32.GetTickCount()
                idle_ms = max(0, tick_count - lii.dwTime)
                idle_sec = round(idle_ms / 1000.0, 1)
                is_active = (idle_sec < idle_threshold_seconds)

                return UserActivityState(
                    is_active=is_active,
                    idle_seconds=idle_sec
                )
            else:
                return UserActivityState(is_active=True, idle_seconds=0.0)

        except Exception as e:
            logger.debug(f"Error al calcular inactividad del usuario: {e}")
            return UserActivityState(is_active=True, idle_seconds=0.0)


activity_provider = WindowsActivityProvider()
