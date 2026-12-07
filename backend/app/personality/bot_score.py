import re
from typing import List, Tuple
from pydantic import BaseModel


class BotScoreResult(BaseModel):
    bot_score: float  # 0.0 (humano/natural) a 1.0 (robot total)
    is_bot_like: bool
    penalty_reasons: List[str]


class BotScoreEvaluator:
    """Evaluador de naturalidad conversacional que detecta clichés de chatbot corporativo."""

    FORBIDDEN_CLICHES = [
        (r"¿?en qu[eé] puedo ayudarte", 0.9, "Cliché '¿en qué puedo ayudarte?'"),
        (r"¿?c[oó]mo puedo ayudarte", 0.9, "Cliché '¿cómo puedo ayudarte?'"),
        (r"estoy aqu[ií] para (asistirte|ayudarte|servirte)", 0.85, "Fórmula de soporte 'estoy aquí para ayudarte'"),
        (r"¿?qu[eé] necesitas( hoy|\s+que haga)?\??", 0.8, "Pregunta forzada de recepcionista"),
        (r"¿?qu[eé] vamos a hacer( hoy)?\??", 0.7, "Pregunta innecesaria de apertura"),
        (r"consulta (al|a la ayuda del) administrador", 0.95, "Respuesta burocrática de administrador de PC"),
        (r"como (asistente|ia|modelo de lenguaje|inteligencia artificial)", 0.85, "Referencia innecesaria a ser una IA"),
        (r"¿?deseas que te asista", 0.8, "Lenguaje formal de ticket de soporte"),
        (r"¿?hay algo m[aá]s en lo que pueda", 0.9, "Fórmula de cierre de call center"),
        (r"no dudes en preguntar", 0.7, "Cierre corporativo redundante"),
    ]

    @classmethod
    def evaluate(cls, response_text: str, user_intent_type: str = "casual_statement") -> BotScoreResult:
        if not response_text or not response_text.strip():
            return BotScoreResult(bot_score=0.0, is_bot_like=False, penalty_reasons=[])

        clean = response_text.strip()
        lower = clean.lower()
        score = 0.0
        reasons = []

        # 1. Comprobar clichés prohibidos
        for pattern, penalty, desc in cls.FORBIDDEN_CLICHES:
            if re.search(pattern, lower):
                score = max(score, penalty)
                reasons.append(desc)

        # 2. Penalizar si termina en pregunta cuando el usuario hizo una afirmación o risa
        if user_intent_type in ["casual_statement", "laughter", "frustration", "success"]:
            # Si los últimos 15 caracteres contienen un signo de interrogación
            if "?" in clean[-15:] or "¿" in clean[-25:]:
                # Si la frase entera es solo una pregunta sin comentario previo
                score += 0.35
                reasons.append("Finalizó forzosamente en pregunta ante una afirmación o risa")

        # 3. Penalizar longitud excesiva ante respuestas casuales cortas
        if user_intent_type in ["laughter", "greeting"] and len(clean.split()) > 25:
            score += 0.25
            reasons.append("Respuesta demasiado larga para una interacción casual breve")

        bot_score = round(min(1.0, score), 2)
        is_bot = bot_score >= 0.40

        return BotScoreResult(
            bot_score=bot_score,
            is_bot_like=is_bot,
            penalty_reasons=reasons
        )
