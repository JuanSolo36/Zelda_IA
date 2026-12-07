import io
import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from app.perception.privacy import privacy_manager

logger = logging.getLogger(__name__)


class ScreenCaptureProvider(ABC):
    """Interfaz abstracta para captura de pantalla controlada y segura en memoria."""

    @abstractmethod
    def capture_screen_base64(self) -> Optional[str]:
        pass


class SafeScreenCaptureProvider(ScreenCaptureProvider):
    """
    Proveedor seguro de captura de pantalla.
    Estrictamente en memoria RAM (BytesIO), NUNCA almacena permanentemente en disco ni envía a la nube.
    Solo opera si allow_screenshot está explícitamente activado.
    """

    def capture_screen_base64(self) -> Optional[str]:
        if not privacy_manager.settings.allow_screenshot:
            logger.warning("Intento de captura de pantalla bloqueado por política de privacidad (allow_screenshot=False)")
            return None

        try:
            # Preparado para integración futura con Pillow / mss / win32ui si se habilita
            logger.info("Captura de pantalla en memoria solicitada bajo consentimiento.")
            return None
        except Exception as e:
            logger.error(f"Error al realizar captura segura: {e}")
            return None


screen_provider = SafeScreenCaptureProvider()
