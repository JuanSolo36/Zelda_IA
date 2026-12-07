import time
import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class ProactiveDecision(BaseModel):
    should_speak: bool
    score: float
    reason: str
    suggested_topic: Optional[str] = None
    is_quiet_hours: bool = False


class ProactiveEvaluator:
    """Evaluador de iniciativa para decidir cuándo Zelda puede intervenir de forma espontánea sin volverse intrusiva."""

    MAX_AUTONOMOUS_SPEECH_PER_HOUR: int = 3

    def __init__(self):
        self.last_speech_times: List[float] = []
        self.quiet_hours_start: int = 23 # 23:00
        self.quiet_hours_end: int = 8    # 08:00

    def evaluate(
        self,
        relevance: float,
        context_confidence: float,
        seconds_since_last_interaction: float,
        personality_initiative: float = 0.5,
        interruption_risk: float = 0.0,
        user_is_busy: bool = False
    ) -> ProactiveDecision:
        now = time.time()
        current_hour = datetime.datetime.now().hour

        # 1. Comprobar horario silencioso
        if self.quiet_hours_start <= current_hour or current_hour < self.quiet_hours_end:
            return ProactiveDecision(
                should_speak=False,
                score=0.0,
                reason="Horario silencioso activo (23:00 - 08:00)",
                is_quiet_hours=True
            )

        # 2. Comprobar presupuesto por hora
        one_hour_ago = now - 3600
        self.last_speech_times = [t for t in self.last_speech_times if t > one_hour_ago]

        if len(self.last_speech_times) >= self.MAX_AUTONOMOUS_SPEECH_PER_HOUR:
            return ProactiveDecision(
                should_speak=False,
                score=0.0,
                reason=f"Límite máximo de intervenciones espontáneas alcanzado ({self.MAX_AUTONOMOUS_SPEECH_PER_HOUR}/hora)"
            )

        # 3. Penalización por usuario ocupado o riesgo de interrupción
        if user_is_busy:
            interruption_risk = max(interruption_risk, 0.8)

        # 4. Calcular tiempo normalizado (más de 15 min sin hablar suma puntuación positiva)
        time_factor = min(1.0, seconds_since_last_interaction / 900.0)

        score = (
            relevance * 0.35 +
            context_confidence * 0.25 +
            time_factor * 0.20 +
            personality_initiative * 0.20 -
            interruption_risk * 0.40
        )

        threshold = 0.65

        if score >= threshold:
            self.last_speech_times.append(now)
            return ProactiveDecision(
                should_speak=True,
                score=round(score, 2),
                reason="Contexto altamente relevante y momento idóneo para intervenir"
            )

        return ProactiveDecision(
            should_speak=False,
            score=round(score, 2),
            reason=f"Puntuación insuficiente para interrumpir ({round(score, 2)} < {threshold})"
        )


proactive_evaluator = ProactiveEvaluator()
