import logging
from typing import Dict, List, Optional, Tuple
from collections import defaultdict
from app.schemas.personality import PersonalityTraits
from app.personality.traits import TRAIT_STABILITY_WEIGHTS, clamp_trait_value

logger = logging.getLogger(__name__)


class EvidenceAccumulator:
    """Acumula señales y evidencia de interacción repetida antes de proponer un cambio en la personalidad."""

    def __init__(self, threshold: float = 3.0):
        self.threshold = threshold
        # Almacena puntaje acumulado por rasgo (positivo = incremento, negativo = decremento)
        self._evidence_scores: Dict[str, float] = defaultdict(float)
        self._evidence_history: Dict[str, List[str]] = defaultdict(list)

    def add_signal(self, trait: str, delta: float, reason: str) -> Optional[Tuple[str, float, str]]:
        """
        Agrega una señal observada. Si el puntaje acumulado supera el umbral,
        devuelve una tupla (rasgo, ajuste, razón_consolidada) y resetea el acumulador para ese rasgo.
        """
        self._evidence_scores[trait] += delta
        self._evidence_history[trait].append(reason)

        score = self._evidence_scores[trait]
        if abs(score) >= self.threshold:
            direction = 1.0 if score > 0 else -1.0
            reasons_summary = "; ".join(self._evidence_history[trait][-3:])
            
            # Reset
            self._evidence_scores[trait] = 0.0
            self._evidence_history[trait] = []

            return (trait, direction, reasons_summary)

        return None


class EvolutionEngine:
    """Motor de evolución controlada y gradual para la personalidad de Zelda."""

    def __init__(self, step_size: float = 0.005):
        self.step_size = step_size
        self.accumulator = EvidenceAccumulator(threshold=2.5)

    def analyze_interaction(
        self,
        user_message: str,
        assistant_response: str,
        current_traits: PersonalityTraits,
        is_auto_evolution_enabled: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Analiza el patrón del mensaje del usuario y evalúa si acumula evidencia para un micro-cambio.
        """
        if not is_auto_evolution_enabled:
            return None

        user_lower = user_message.lower()

        # Detección de patrones conversacionales
        signals = []

        # 1. Humor / Bromas
        if any(w in user_lower for w in ["jaja", "xd", "gracioso", "broma", "chiste", "😂", "🤣"]):
            signals.append(("humor", 1.0, "El usuario celebra respuestas humorísticas o usa lenguaje cómico."))
        elif any(w in user_lower for w in ["sé seria", "no hagas bromas", "sin rodeos"]):
            signals.append(("humor", -1.2, "El usuario solicita tono formal y sin bromas."))

        # 2. Sarcasmo / Ironía
        if any(w in user_lower for w in ["obvio", "claro que sí jaja", "sarcasmo", "irónico", "😏"]):
            signals.append(("sarcasm", 0.8, "El usuario responde positivamente a la ironía sutil."))
        elif any(w in user_lower for w in ["no seas sarcástica", "habla en serio", "literal"]):
            signals.append(("sarcasm", -1.2, "El usuario pide respuestas literales."))

        # 3. Formalidad
        if any(w in user_lower for w in ["estimada", "por favor proporcione", "atentamente", "formal"]):
            signals.append(("formality", 1.0, "El usuario utiliza lenguaje formal y estructurado."))
        elif any(w in user_lower for w in ["oye", "bro", "parce", "chévere", "genial", "que onda"]):
            signals.append(("formality", -0.8, "El usuario prefiere lenguaje coloquial y cercano."))

        # 4. Curiosidad
        if any(w in user_lower for w in ["¿por qué", "¿cómo funciona", "explícame más", "detalles"]):
            signals.append(("curiosity", 0.8, "El usuario profundiza en temas técnicos o explicaciones."))

        # Procesar señales acumuladas
        for trait, delta, reason in signals:
            result = self.accumulator.add_signal(trait, delta, reason)
            if result:
                trait_name, direction, consolidated_reason = result
                stability_factor = TRAIT_STABILITY_WEIGHTS.get(trait_name, 0.5)
                # El cambio efectivo es micro: step_size * stability_factor (ej. 0.005 * 0.8 = 0.004)
                actual_delta = round(self.step_size * stability_factor * direction, 4)

                old_val = getattr(current_traits, trait_name)
                new_val = clamp_trait_value(old_val + actual_delta)

                if old_val != new_val:
                    logger.info(f"Evolución gradual activada para '{trait_name}': {old_val} -> {new_val} (Razón: {consolidated_reason})")
                    return {
                        "trait": trait_name,
                        "old_value": old_val,
                        "new_value": new_val,
                        "reason": f"Evolución automática por patrón recurrente: {consolidated_reason}",
                        "evidence": f"Puntaje de evidencia superó umbral con señales: {consolidated_reason}",
                        "confidence": 0.85,
                        "automatic": True
                    }

        return None
