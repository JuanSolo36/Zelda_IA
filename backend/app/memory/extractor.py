import re
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class MemoryImportanceEvaluator:
    """Evalúa los mensajes entrantes para identificar solicitudes explícitas de memorización o datos clave."""

    EXPLICIT_PATTERNS = [
        r"(?:zelda,?\s*)?(?:por\s+favor\s+)?recuerda\s+(?:que\s+)?(.+)",
        r"(?:zelda,?\s*)?acu[eé]rdate\s+de\s+(?:que\s+)?(.+)",
        r"(?:zelda,?\s*)?ten\s+en\s+cuenta\s+que\s+(.+)",
        r"(?:zelda,?\s*)?no\s+olvides\s+que\s+(.+)",
        r"(?:zelda,?\s*)?guarda\s+(?:en\s+tu\s+memoria\s+|esto:\s*)?(.+)"
    ]

    @classmethod
    def detect_explicit_memory(cls, text: str) -> Optional[Dict[str, Any]]:
        """
        Detecta si el mensaje contiene una instrucción explícita para recordar información.
        Ejemplo: 'Zelda, recuerda que estoy desarrollando CallShift.'
        """
        if not text:
            return None

        cleaned = text.strip()
        for pattern in cls.EXPLICIT_PATTERNS:
            match = re.search(pattern, cleaned, re.IGNORECASE)
            if match:
                raw_memory = match.group(1).strip().rstrip(".!?")
                if len(raw_memory) >= 3:
                    # Inferencia de categoría
                    category = cls._infer_category(raw_memory)
                    # Formulación en tercera persona si es necesario
                    formatted_content = cls._format_memory_content(raw_memory)

                    logger.info(f"Petición explícita de memoria detectada: '{formatted_content}' ({category})")
                    return {
                        "content": formatted_content,
                        "category": category,
                        "importance": 0.95,
                        "confidence": 1.0,
                        "source": "explicit_user_request"
                    }

        return None

    @staticmethod
    def _infer_category(text: str) -> str:
        lower = text.lower()
        if any(w in lower for w in ["proyecto", "trabajando en", "desarrollando", "creando", "empresa", "app", "código"]):
            return "project"
        if any(w in lower for w in ["prefiero", "me gusta que", "no me gusta que", "respóndeme", "directa", "breve"]):
            return "preference"
        if any(w in lower for w in ["mi comida", "mi color", "juego", "hobby", "música", "interesa"]):
            return "interest"
        if any(w in lower for w in ["siempre", "nunca", "regla", "instrucción"]):
            return "instruction"
        if any(w in lower for w in ["vivo en", "me llamo", "tengo", "años", "trabajo como"]):
            return "personal_context"
        return "general"

    @staticmethod
    def _format_memory_content(text: str) -> str:
        # Si el usuario dice "estoy trabajando...", formatearlo a "El usuario está trabajando..."
        lower = text.lower()
        if lower.startswith("estoy "):
            return "El usuario está " + text[6:]
        if lower.startswith("prefiero "):
            return "El usuario prefiere " + text[9:]
        if lower.startswith("me gusta "):
            return "Al usuario le gusta " + text[9:]
        if lower.startswith("mi nombre es "):
            return "El nombre del usuario es " + text[13:]
        return text
