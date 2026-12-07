from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class VisionError(Exception):
    """Excepción base para fallos en visión computacional local."""
    pass


class VisionProvider(ABC):
    """Interfaz abstracta para proveedores de visión multimodal locales."""

    @abstractmethod
    async def analyze_image(
        self,
        image_base64: str,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """Envía una imagen en Base64 al modelo multimodal y retorna la descripción textual."""
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        """Comprueba si el modelo de visión está disponible y listo para inferencia."""
        pass
