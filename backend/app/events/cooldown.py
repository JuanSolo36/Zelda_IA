import time
import logging
from typing import Dict, Tuple
from app.events.types import EventType

logger = logging.getLogger(__name__)


class CooldownManager:
    """Gestiona los períodos de enfriamiento (cooldowns) para evitar que Zelda sea intrusiva o repetitiva."""

    def __init__(
        self,
        default_speech_cooldown: int = 180,
        default_visual_cooldown: int = 30
    ):
        self.speech_cooldown = default_speech_cooldown
        self.visual_cooldown = default_visual_cooldown

        self._last_speech_timestamp: float = 0.0
        self._last_visual_timestamp: float = 0.0
        self._last_event_timestamps: Dict[str, float] = {}

    def check_cooldown(
        self,
        event_type: EventType,
        min_event_interval: int,
        require_speech: bool = False
    ) -> Tuple[bool, str, float]:
        """
        Verifica si se permite una reacción.
        Retorna (is_ok, reason, remaining_seconds).
        """
        now = time.time()

        # 1. Cooldown por tipo específico de evento
        last_event_time = self._last_event_timestamps.get(event_type.value, 0.0)
        event_elapsed = now - last_event_time
        if event_elapsed < min_event_interval:
            rem = round(min_event_interval - event_elapsed, 1)
            return False, f"Evento '{event_type.value}' en cooldown específico (faltan {rem}s)", rem

        # 2. Cooldown global de voz (TTS)
        if require_speech:
            speech_elapsed = now - self._last_speech_timestamp
            if speech_elapsed < self.speech_cooldown:
                rem = round(self.speech_cooldown - speech_elapsed, 1)
                return False, f"Voz en cooldown global (faltan {rem}s)", rem

        # 3. Cooldown global visual
        visual_elapsed = now - self._last_visual_timestamp
        if visual_elapsed < self.visual_cooldown:
            rem = round(self.visual_cooldown - visual_elapsed, 1)
            return False, f"Reacción visual en cooldown (faltan {rem}s)", rem

        return True, "Cooldown OK", 0.0

    def record_interaction(self, event_type: EventType, spoke: bool = False):
        """Registra la ejecución de una reacción para actualizar los temporizadores."""
        now = time.time()
        self._last_visual_timestamp = now
        self._last_event_timestamps[event_type.value] = now
        if spoke:
            self._last_speech_timestamp = now
            logger.info(f"Registrada interacción con voz para '{event_type.value}' (cooldown: {self.speech_cooldown}s)")

    def get_speech_cooldown_remaining(self) -> float:
        now = time.time()
        elapsed = now - self._last_speech_timestamp
        return max(0.0, round(self.speech_cooldown - elapsed, 1))

    def get_last_interaction_elapsed(self) -> float:
        now = time.time()
        last = max(self._last_speech_timestamp, self._last_visual_timestamp)
        if last == 0.0:
            return -1.0
        return round(now - last, 1)
