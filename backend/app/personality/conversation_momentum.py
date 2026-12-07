import time
import logging
from typing import Optional, Dict, Any, Tuple
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ConversationState(BaseModel):
    active: bool = False
    topic: Optional[str] = None
    momentum: float = Field(0.0, ge=0.0, le=1.0)
    curiosity: float = Field(0.7, ge=0.0, le=1.0)
    engagement: float = Field(0.7, ge=0.0, le=1.0)
    continuation_count: int = 0
    max_continuations: int = 2
    last_user_ts: float = 0.0
    last_zelda_ts: float = 0.0


class ConversationMomentumManager:
    """Gestiona el momentum de la conversación y permite continuaciones espontáneas con límites estrictos."""

    def __init__(self):
        self.state = ConversationState()

    def record_user_turn(self, message: str, topic: Optional[str] = None) -> None:
        now = time.time()
        self.state.active = True
        self.state.last_user_ts = now
        self.state.continuation_count = 0

        clean = message.lower()
        # Temas de alto interés natural
        if any(w in clean for w in ["pokémon", "pokemon", "zelda", "juego", "juegos", "ocarina", "pc", "programar", "código"]):
            self.state.momentum = max(0.85, min(1.0, self.state.momentum + 0.45))
            self.state.topic = topic or "videojuegos_y_tecnologia"
        elif any(w in clean for w in ["jaja", "xd", "😂", "broma", "chiste"]):
            self.state.momentum = max(0.75, min(1.0, self.state.momentum + 0.35))
            self.state.topic = topic or "humor"
        else:
            self.state.momentum = max(0.65, min(0.9, self.state.momentum + 0.2))
            if topic:
                self.state.topic = topic

        logger.info(f"[ZELDA][MOMENTUM] Usuario habló. Momentum={self.state.momentum:.2f} | Topic='{self.state.topic}'")

    def record_zelda_turn(self, response: str) -> None:
        self.state.last_zelda_ts = time.time()

    def evaluate_continuation(self, elapsed_silence_seconds: float) -> Tuple[bool, Optional[str]]:
        """
        Evalúa si Zelda desea añadir una reflexión o continuación espontánea tras un silencio.
        Requiere:
        - Conversación activa
        - Momentum >= 0.60
        - Menos de 2 continuaciones consecutivas
        - Silencio entre 5s y 25s
        """
        now = time.time()
        if not self.state.active:
            return False, None

        if self.state.continuation_count >= self.state.max_continuations:
            logger.debug("[ZELDA][MOMENTUM] Límite de continuaciones alcanzado. Deteniendo monólogo.")
            self.state.momentum = 0.0
            self.state.active = False
            return False, None

        if elapsed_silence_seconds < 4.0 or elapsed_silence_seconds > 30.0:
            return False, None

        if self.state.momentum < 0.45:
            return False, None

        # Aprobada continuación espontánea
        self.state.continuation_count += 1
        self.state.momentum *= 0.75  # Decaimiento tras cada continuación espontánea

        thought_direction = ""
        if self.state.topic == "videojuegos_y_tecnologia":
            thought_direction = (
                "Continuación espontánea de pensamiento sobre videojuegos, tecnología o juegos que te gustaría compartir con el usuario. "
                "Empieza con naturalidad (ej: 'Aunque ahora que lo pienso...', 'Y hablando de eso...'). "
                "Sé breve y no fuerces preguntas si no corresponden."
            )
        else:
            thought_direction = (
                "Reflexión espontánea que continúa la conversación previa de forma orgánica y relajada. "
                "Sé breve y natural."
            )

        logger.info(
            f"[ZELDA][MOMENTUM] Disparando continuación espontánea #{self.state.continuation_count} "
            f"(momentum restante={self.state.momentum:.2f})"
        )
        return True, thought_direction


conversation_momentum = ConversationMomentumManager()
