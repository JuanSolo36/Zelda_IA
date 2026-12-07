from abc import ABC, abstractmethod
from typing import Optional


class AvatarController(ABC):
    """Interfaz abstracta para el control del avatar visual."""

    @abstractmethod
    def set_expression(self, expression: str) -> None:
        """Establece la expresión facial del avatar (e.g. smile, curious_tilt)."""
        pass

    @abstractmethod
    def set_emotion(self, emotion: str, intensity: float = 1.0) -> None:
        """Establece el estado emocional del avatar."""
        pass

    @abstractmethod
    def set_gesture(self, gesture: str) -> None:
        """Dispara una animación de gesto (e.g. wave, nod, lean_forward)."""
        pass

    @abstractmethod
    def set_talking(self, is_talking: bool) -> None:
        """Activa o desactiva la animación de habla y sincronización labial."""
        pass

    @abstractmethod
    def set_idle(self) -> None:
        """Regresa el avatar al estado de reposo / idle."""
        pass

    @abstractmethod
    def set_blink(self, is_blinking: bool) -> None:
        """Controla el parpadeo de ojos."""
        pass
