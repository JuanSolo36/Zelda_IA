from abc import ABC, abstractmethod
from typing import BinaryIO


class STTProvider(ABC):
    """Interfaz abstracta para reconocimiento de voz (Speech to Text)."""

    @abstractmethod
    async def transcribe(self, audio_data: BinaryIO, language: str = "es") -> str:
        """Transcribe un flujo de audio a texto."""
        pass
