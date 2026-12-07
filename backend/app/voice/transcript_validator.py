import re
import logging
from typing import Optional, Tuple
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ValidationResult(BaseModel):
    is_valid: bool
    quality: str  # 'clean' | 'doubtful' | 'garbage' | 'empty'
    sanitized_text: str
    confidence: float
    clarification_prompt: Optional[str] = None
    reason: Optional[str] = None


class TranscriptValidator:
    """
    Validador de calidad y filtro de alucinaciones para transcripciones de STT.
    Evita que ruido ambiental, respiraciones, alucinaciones fonéticas o ecos de prompts de Whisper
    lleguen directamente a ZeldaBrain produciendo respuestas absurdas.
    """

    # Palabras y patrones típicos de alucinación por ruido de fondo o micro-cortes
    GHOST_WORDS = {
        "léx", "¡léx!", "lex", "hoy.", "hoy", "eh", "ah", "um", "mm", "mmm", "ps", "shh",
        "por la selda", "la helde", "helde", "selda", "suscríbete", "subtitles", "gracias por ver",
        "amara.org", "subtitulado por", "subtítulos"
    }

    # Frases que delatan contaminación o alucinación de prompts internos
    PROMPT_ECHO_PATTERNS = [
        r"en español de conversación fluida",
        r"conversación fluida,?\s*clara",
        r"clara y natural con zelda",
        r"asistente inteligente y compañera",
        r"transcripción en español",
    ]

    CLARIFICATION_RESPONSES = [
        "¿Hm? Creo que no te escuché bien. ¿Me lo repites?",
        "¿Qué dijiste? Se me escapó esa con el ruido.",
        "Disculpa, no logré escucharte con claridad. ¿Puedes repetirlo?",
        "Se me cortó el audio justo ahí. ¿Qué me decías?"
    ]

    @classmethod
    def validate(cls, raw_text: str, confidence: float = 1.0, duration: float = 0.0) -> ValidationResult:
        if not raw_text or not raw_text.strip():
            return ValidationResult(
                is_valid=False,
                quality="empty",
                sanitized_text="",
                confidence=0.0,
                clarification_prompt=None,
                reason="Texto vacío o solo espacios"
            )

        cleaned = raw_text.strip()
        # Normalizar caracteres repetidos y puntuaciones extrañas
        normalized = re.sub(r"[^\w\s¿?¡!áéíóúÁÉÍÓÚñÑ,.]", "", cleaned)
        lower_clean = normalized.lower().strip()

        # 1. Descartar si solo son signos de puntuación o puntos
        if re.fullmatch(r"^[.\s,?!¡¿]+$", cleaned):
            return ValidationResult(
                is_valid=False,
                quality="empty",
                sanitized_text="",
                confidence=0.0,
                clarification_prompt=None,
                reason="Solo contiene signos de puntuación"
            )

        # 2. Descartar ecos de prompts o instrucciones del sistema alucinadas por STT
        for pattern in cls.PROMPT_ECHO_PATTERNS:
            if re.search(pattern, lower_clean):
                logger.warning(f"[ZELDA][VALIDATOR] Eco de prompt detectado en STT: '{cleaned}'")
                return ValidationResult(
                    is_valid=False,
                    quality="garbage",
                    sanitized_text="",
                    confidence=0.1,
                    clarification_prompt="¿Hm? No logré escucharte con claridad, ¿puedes repetirlo?",
                    reason=f"Eco de prompt STT detectado: {pattern}"
                )

        # 3. Descartar patrones conocidos de ruido/alucinación fonética aislada
        if lower_clean in cls.GHOST_WORDS or lower_clean.strip(".") in cls.GHOST_WORDS:
            logger.warning(f"[ZELDA][VALIDATOR] Transcripción clasificada como 'garbage' (alucinación de ruido): '{cleaned}'")
            return ValidationResult(
                is_valid=False,
                quality="garbage",
                sanitized_text=cleaned,
                confidence=confidence,
                clarification_prompt="¿Hm? Creo que no te escuché bien. ¿Me lo repites?",
                reason=f"Palabra fantasma detectada: '{cleaned}'"
            )

        # 4. Detección de bucles repetitivos de alucinación (ej: "hola hola hola hola")
        words = lower_clean.split()
        if len(words) >= 4:
            unique_words = set(words)
            if len(unique_words) <= 2:
                logger.warning(f"[ZELDA][VALIDATOR] Bucle de repetición detectado: '{cleaned}'")
                return ValidationResult(
                    is_valid=False,
                    quality="garbage",
                    sanitized_text=words[0],
                    confidence=0.2,
                    clarification_prompt="¿Qué dijiste? Se me escapó esa.",
                    reason="Bucle repetitivo de alucinación"
                )

        # 5. Palabras extremadamente cortas con baja confianza y duración muy reducida (<0.6s)
        if len(words) == 1 and len(words[0]) <= 3 and (confidence < 0.5 or duration < 0.6):
            logger.warning(f"[ZELDA][VALIDATOR] Fragmento aislado de muy baja confianza: '{cleaned}' (conf={confidence}, dur={duration}s)")
            return ValidationResult(
                is_valid=False,
                quality="doubtful",
                sanitized_text=cleaned,
                confidence=confidence,
                clarification_prompt="¿Hm? Se escuchó muy bajito. ¿Puedes repetirlo?",
                reason="Palabra corta aislada con baja confianza"
            )

        # 6. Confianza extremadamente baja (< 0.25)
        if confidence < 0.25 and len(words) < 3:
            logger.warning(f"[ZELDA][VALIDATOR] Transcripción con confianza crítica ({confidence}): '{cleaned}'")
            return ValidationResult(
                is_valid=False,
                quality="doubtful",
                sanitized_text=cleaned,
                confidence=confidence,
                clarification_prompt="Disculpa, no logré entenderte bien. ¿Me lo puedes repetir?",
                reason=f"Confianza global muy baja: {confidence}"
            )

        # 7. Transcripción válida y limpia
        return ValidationResult(
            is_valid=True,
            quality="clean",
            sanitized_text=cleaned,
            confidence=confidence,
            clarification_prompt=None,
            reason=None
        )
