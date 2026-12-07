import logging
from typing import Dict, Any, Optional
from app.zelda.state_persistence import state_persistence
from app.zelda.conversation_context import conversation_context_manager
from app.personality.non_verbal import NonVerbalEvaluator, NonVerbalDecision

logger = logging.getLogger(__name__)


class PersonalityAuthority:
    """Única autoridad central que evalúa la personalidad, emoción y modo de respuesta de Zelda."""

    @classmethod
    def evaluate_turn(cls, user_message: str, history_len: int = 0) -> Dict[str, Any]:
        # 1. Comprobar si es puramente no verbal (risas, suspiros)
        nv_decision: NonVerbalDecision = NonVerbalEvaluator.evaluate(user_message)
        if nv_decision.is_non_verbal and not nv_decision.should_synthesize_tts:
            logger.info(f"[ZELDA][AUTHORITY] Decisión no verbal adoptada: {nv_decision.emoji}")
            return {
                "is_fast_non_verbal": True,
                "response_text": nv_decision.emoji,
                "emotion": nv_decision.suggested_emotion,
                "expression": nv_decision.suggested_expression,
                "gesture": nv_decision.suggested_gesture,
                "should_speak": False,
                "should_synthesize_tts": False
            }

        # 2. Resolver contexto narrativo
        ctx = conversation_context_manager.resolve_context(user_message)

        # 3. Modulación por estado persistente
        state = state_persistence.state
        tone = "cómplice y relajada"
        if state.energy < 0.4:
            tone = "más pausada y tranquila"
        elif state.playfulness > 0.7:
            tone = "con humor, chispa y complicidad"

        authority_directive = f"""
### AUTORIDAD DE PERSONALIDAD UNIFICADA:
- Eres Zelda, una presencia viva de escritorio, cercana y auténtica.
- Tono actual: {tone}.
- Continuidad narrativa:{ctx.get('narrative_context', '')}
- Chistes y referencias compartidas: {', '.join(ctx.get('shared_jokes', []))}.
- REGLAS FUNDAMENTALES:
  1. No digas '¡Hola!' a mitad de una conversación en curso.
  2. Puedes hacer preguntas si tienes curiosidad genuina, pero NO preguntes por obligación de asistente.
  3. Puedes bromear, expresar opiniones propias de personaje y discrepar con humor.
  4. Ante cosas desconocidas, sé honesta y no inventes hechos.
"""
        return {
            "is_fast_non_verbal": False,
            "authority_directive": authority_directive,
            "context_info": ctx
        }


personality_authority = PersonalityAuthority()
