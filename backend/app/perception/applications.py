import os
import sys
import ctypes
import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict
from app.perception.types import ActiveApplicationInfo
from app.perception.privacy import privacy_manager

logger = logging.getLogger(__name__)

# Diccionario de ejecutables conocidos a nombres amigables
KNOWN_APPS: Dict[str, str] = {
    "code.exe": "Visual Studio Code",
    "chrome.exe": "Google Chrome",
    "msedge.exe": "Microsoft Edge",
    "firefox.exe": "Mozilla Firefox",
    "spotify.exe": "Spotify",
    "discord.exe": "Discord",
    "windowsterminal.exe": "Terminal de Windows",
    "powershell.exe": "PowerShell",
    "cmd.exe": "Símbolo del Sistema",
    "explorer.exe": "Explorador de Windows",
    "notepad.exe": "Bloc de Notas",
    "slack.exe": "Slack",
    "steam.exe": "Steam",
    "devenv.exe": "Visual Studio",
    "pycharm64.exe": "PyCharm",
    "idea64.exe": "IntelliJ IDEA",
    "blender.exe": "Blender",
    "photoshop.exe": "Adobe Photoshop",
    "obs64.exe": "OBS Studio",
    "vlc.exe": "VLC Media Player",
    "telegram.exe": "Telegram",
}


class ApplicationProvider(ABC):
    """Interfaz abstracta para detectar la aplicación activa en el sistema operativo."""

    @abstractmethod
    def get_active_application(self) -> Optional[ActiveApplicationInfo]:
        pass


class WindowsApplicationProvider(ApplicationProvider):
    """Proveedor nativo de Windows utilizando ctypes para máxima eficiencia y cero dependencias externas."""

    def __init__(self):
        self._user32 = None
        self._kernel32 = None
        if sys.platform == "win32":
            try:
                self._user32 = ctypes.windll.user32
                self._kernel32 = ctypes.windll.kernel32
            except Exception as e:
                logger.warning(f"No se pudieron cargar DLLs de Windows en ApplicationProvider: {e}")

    def get_active_application(self) -> Optional[ActiveApplicationInfo]:
        if not self._user32 or not self._kernel32:
            return None

        try:
            hwnd = self._user32.GetForegroundWindow()
            if not hwnd:
                return None

            pid = ctypes.c_ulong()
            self._user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == 0:
                return None

            # PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            h_process = self._kernel32.OpenProcess(0x1000, False, pid.value)
            process_name = "Unknown.exe"

            if h_process:
                exe_buf = ctypes.create_unicode_buffer(1024)
                exe_len = ctypes.c_ulong(1024)
                if self._kernel32.QueryFullProcessImageNameW(h_process, 0, exe_buf, ctypes.byref(exe_len)):
                    full_path = exe_buf.value
                    process_name = os.path.basename(full_path)
                self._kernel32.CloseHandle(h_process)

            # Mapear nombre amigable
            clean_proc = process_name.lower()
            friendly_name = KNOWN_APPS.get(clean_proc, os.path.splitext(process_name)[0].capitalize())

            # Aplicar filtro de privacidad
            filtered_app = privacy_manager.filter_application_name(friendly_name)
            filtered_proc = privacy_manager.filter_process_name(process_name) or "hidden.exe"

            return ActiveApplicationInfo(
                name=filtered_app,
                process_name=filtered_proc,
                pid=pid.value
            )

        except Exception as e:
            logger.debug(f"Error al obtener aplicación activa en Windows: {e}")
            return None


application_provider = WindowsApplicationProvider()
