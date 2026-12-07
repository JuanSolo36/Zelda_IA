from abc import ABC, abstractmethod
from typing import AsyncGenerator


class TTSProvider(ABC):
    """Interfaz abstracta para síntesis de voz (Text to Speech)."""

    @abstractmethod
    async def synthesize(self, text: str, voice: str = "default") -> bytes:
        """Sintetiza texto a audio binario."""
        pass

    @abstractmethod
    async def synthesize_stream(self, text: str, voice: str = "default") -> AsyncGenerator[bytes, None]:
        """Sintetiza texto a un flujo continuo de fragmentos de audio."""
        pass
