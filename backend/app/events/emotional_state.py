import time
import datetime
import logging
from typing import Optional, Dict, Any
from app.events.types import GlobalEmotionalState

logger = logging.getLogger(__name__)


class EmotionalStateManager:
    """Gestiona el estado emocional global de Zelda con decaimiento gradual autónomo."""

    def __init__(self, decay_rate: float = 0.08):
        self.decay_rate = decay_rate
        self._state = GlobalEmotionalState(
            primary="happy",
            intensity=0.75,
            secondary="curious",
            source="initialization"
        )
        self._last_decay_time = time.time()

    def get_state(self) -> GlobalEmotionalState:
        return self._state

    def set_emotion(
        self,
        primary: str,
        intensity: float = 0.8,
        secondary: Optional[str] = None,
        source: str = "event"
    ) -> GlobalEmotionalState:
        """Actualiza el estado emocional actual."""
        self._state = GlobalEmotionalState(
            primary=primary,
            intensity=max(0.1, min(1.0, intensity)),
            secondary=secondary,
            source=source,
            updated_at=datetime.datetime.now(datetime.timezone.utc)
        )
        logger.info(f"Estado emocional actualizado: {primary} ({round(intensity * 100)}%) desde {source}")
        return self._state

    def apply_decay(self, elapsed_seconds: float = 30.0) -> bool:
        """
        Aplica decaimiento gradual hacia el estado neutral si no han ocurrido nuevos estímulos.
        Retorna True si hubo cambio.
        """
        if self._state.primary == "neutral":
            return False

        # Reducir intensidad
        new_intensity = round(self._state.intensity - (self.decay_rate * (elapsed_seconds / 30.0)), 2)

        if new_intensity <= 0.35:
            # Transición suave a neutral
            self._state = GlobalEmotionalState(
                primary="neutral",
                intensity=0.5,
                secondary=None,
                source="decay",
                updated_at=datetime.datetime.now(datetime.timezone.utc)
            )
            logger.info("Estado emocional regresó suavemente a neutral por decaimiento.")
            return True
        else:
            self._state.intensity = new_intensity
            self._state.updated_at = datetime.datetime.now(datetime.timezone.utc)
            return True


emotional_state_manager = EmotionalStateManager()
