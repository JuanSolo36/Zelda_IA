from typing import Dict

# Rasgos de Personalidad Iniciales (0.0 a 1.0)
DEFAULT_PERSONALITY_TRAITS: Dict[str, float] = {
    "friendly": 0.85,
    "curiosity": 0.90,
    "empathy": 0.85,
    "humor": 0.65,
    "confidence": 0.65,
    "energy": 0.70,
    "formality": 0.30,
    "sarcasm": 0.25
}

# Emociones Soportadas
SUPPORTED_EMOTIONS = [
    "neutral",
    "happy",
    "curious",
    "excited",
    "thoughtful",
    "surprised",
    "empathetic",
    "embarrassed",
    "sad"
]

# Expresiones del Avatar
SUPPORTED_EXPRESSIONS = [
    "neutral",
    "smile",
    "big_smile",
    "curious_tilt",
    "thinking",
    "surprised_eyes",
    "worried",
    "blush"
]

# Gestos del Avatar
SUPPORTED_GESTURES = [
    "idle",
    "wave",
    "nod",
    "lean_forward",
    "head_tilt",
    "clap",
    "shrug"
]
