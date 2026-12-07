import re
from typing import Optional
from pydantic import BaseModel


class NonVerbalDecision(BaseModel):
    is_non_verbal: bool
    emoji: Optional[str] = None
    suggested_emotion: str = "happy"
    suggested_expression: str = "smile"
    suggested_gesture: str = "idle"
    should_synthesize_tts: bool = True


class NonVerbalEvaluator:
    """Evalúa si una interacción del usuario puede responderse de forma puramente gestual/no verbal sin TTS."""

    @classmethod
    def evaluate(cls, user_message: str) -> NonVerbalDecision:
        if not user_message:
            return NonVerbalDecision(is_non_verbal=False)

        clean = user_message.strip().lower()

        # 1. Risa pura corta (ej: "jajaja", "xd", "lol", "😂")
        if re.search(r"^(ja|je|ji|xd|lol|😂|🤣)+[.!?,]?$", clean):
            return NonVerbalDecision(
                is_non_verbal=True,
                emoji="😂",
                suggested_emotion="amused",
                suggested_expression="big_smile",
                suggested_gesture="playful",
                should_synthesize_tts=False
            )

        # 2. Exclamación de sorpresa o frustración corta (ej: "dios...", "uf", "vaya")
        if clean in ["dios...", "dios", "uf", "uff", "vaya", "madre mía"]:
            return NonVerbalDecision(
                is_non_verbal=True,
                emoji="😅",
                suggested_emotion="empathetic",
                suggested_expression="neutral",
                suggested_gesture="curious",
                should_synthesize_tts=False
            )

        return NonVerbalDecision(
            is_non_verbal=False,
            should_synthesize_tts=True
        )
