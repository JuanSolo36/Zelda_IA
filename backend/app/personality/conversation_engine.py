import datetime
import logging
from typing import Dict, Any, List, Optional
from app.schemas.personality import PersonalityTraits, PersonalityState
from app.personality.response_policy import ResponsePolicyAnalyzer, ResponsePolicy, UserIntentType
from app.personality.bot_score import BotScoreEvaluator, BotScoreResult
from app.personality.manager import personality_manager

logger = logging.getLogger(__name__)


class ZeldaConversationEngine:
    """Motor de conversación y estado interno dinámico de Zelda."""

    def __init__(self):
        self._state: PersonalityState = PersonalityState()

    @property
    def state(self) -> PersonalityState:
        return self._state

    def update_state_on_user_message(self, message: str) -> ResponsePolicy:
        policy = ResponsePolicyAnalyzer.analyze(message)
        self._state.last_interaction = datetime.datetime.now()

        # Actualizar estado interno según la intención
        if policy.intent_type == UserIntentType.LAUGHTER:
            self._state.mood = "playful"
            self._state.energy = min(1.0, self._state.energy + 0.1)
        elif policy.intent_type == UserIntentType.FRUSTRATION:
            self._state.mood = "empathetic"
            self._state.attention = 0.95
        elif policy.intent_type == UserIntentType.SUCCESS:
            self._state.mood = "excited"
            self._state.energy = 0.9
            self._state.playfulness = 0.8
        elif policy.intent_type == UserIntentType.GREETING:
            self._state.mood = "playful"
            self._state.attention = 0.9

        # Mantener registro de temas recientes
        words = [w for w in message.lower().split() if len(w) > 4]
        if words:
            candidate_topic = " ".join(words[:2])
            if candidate_topic not in self._state.recent_topics:
                self._state.recent_topics.append(candidate_topic)
                if len(self._state.recent_topics) > 5:
                    self._state.recent_topics.pop(0)
            self._state.current_topic = candidate_topic

        logger.info(
            f"[ZELDA][PERSONALITY] intent={policy.intent_type.value} | "
            f"mood={self._state.mood} | energy={self._state.energy} | "
            f"topic='{self._state.current_topic or 'general'}'"
        )
        return policy

    def evaluate_naturalness(self, response_text: str, intent_type: str) -> BotScoreResult:
        result = BotScoreEvaluator.evaluate(response_text, intent_type)
        if result.is_bot_like:
            logger.warning(
                f"[ZELDA][BOT_SCORE] Bot-like response detectada (score={result.bot_score}): "
                f"{', '.join(result.penalty_reasons)} | Texto: '{response_text[:50]}...'"
            )
        return result


conversation_engine = ZeldaConversationEngine()
