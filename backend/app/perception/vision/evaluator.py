import re
from typing import Tuple


class VisionRequirementEvaluator:
    """Evalúa si el mensaje del usuario requiere realizar una captura visual de pantalla."""

    VISION_TRIGGER_PATTERNS = [
        r"qu[eé]\s+(ves|hay|aparece|se ve)\s+(en\s+)?(mi\s+)?pantalla",
        r"mira\s+(mi\s+)?pantalla",
        r"observa\s+(mi\s+)?pantalla",
        r"qu[eé]\s+ves\b",
        r"revisa\s+(mi\s+)?(c[oó]digo|error|pantalla)",
        r"hay\s+(alg[uú]n|un)?\s*error\s+(en\s+mi\s+c[oó]digo|en\s+el\s+c[oó]digo|en\s+mi\s+pantalla|en\s+pantalla)",
        r"puedes\s+ver\s+(mi\s+)?pantalla",
        r"analiza\s+(mi\s+)?pantalla",
        r"qu[eé]\s+estoy\s+viendo\b",
        r"qu[eé]\s+dice\s+(en\s+)?(mi\s+)?pantalla",
    ]

    NON_VISION_PATTERNS = [
        r"qu[eé]\s+aplicaci[oó]n\s+(tengo|estoy|hay)",
        r"qu[eé]\s+programa\s+(tengo|estoy)",
        r"qu[eé]\s+hora\s+es",
        r"c[oó]mo\s+te\s+llamas",
    ]

    @classmethod
    def requires_vision(cls, user_message: str) -> Tuple[bool, str]:
        if not user_message:
            return False, "Mensaje vacío"

        clean_text = user_message.lower().strip()

        # 1. Comprobar si coincide con patrones que NO requieren visión (basta ComputerContext)
        for p in cls.NON_VISION_PATTERNS:
            if re.search(p, clean_text):
                return False, "La consulta puede responderse con el contexto de aplicaciones sin captura visual."

        # 2. Comprobar patrones de visión
        for p in cls.VISION_TRIGGER_PATTERNS:
            if re.search(p, clean_text):
                return True, f"Patrón de visión detectado ('{p}')"

        return False, "No se requiere análisis visual de pantalla."
