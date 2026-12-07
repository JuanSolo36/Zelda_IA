from typing import Dict, Tuple
from app.schemas.personality import PersonalityTraits
from app.core.constants import DEFAULT_PERSONALITY_TRAITS

ORIGINAL_PERSONALITY_TRAITS = PersonalityTraits(**DEFAULT_PERSONALITY_TRAITS)

# Pesos de estabilidad (rasgos centrales como empatía y amabilidad evolucionan más lentamente)
TRAIT_STABILITY_WEIGHTS: Dict[str, float] = {
    "friendly": 0.4,    # Muy estable (núcleo)
    "empathy": 0.4,     # Muy estable (núcleo)
    "curiosity": 0.6,   # Moderadamente estable
    "confidence": 0.6,  # Moderadamente estable
    "energy": 0.7,      # Flexible
    "humor": 0.8,       # Dinámico
    "formality": 0.9,   # Muy adaptable al contexto
    "sarcasm": 0.75     # Dinámico
}


def clamp_trait_value(value: float) -> float:
    """Asegura que el valor de un rasgo permanezca estrictamente entre 0.0 y 1.0."""
    return round(max(0.0, min(1.0, value)), 4)
