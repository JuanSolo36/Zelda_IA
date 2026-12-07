import re
from enum import Enum
from typing import Dict, Any, List, Optional
from pydantic import BaseModel


class UserIntentType(str, Enum):
    GREETING = "greeting"
    CASUAL_STATEMENT = "casual_statement"
    LAUGHTER = "laughter"
    FRUSTRATION = "frustration"
    SUCCESS = "success"
    QUESTION = "question"
    COMMAND = "command"
    OBSERVATION = "observation"
    SHORT_NOISE = "short_noise"


class ResponsePolicy(BaseModel):
    intent_type: UserIntentType
    should_ask_question: bool
    expected_tone: str
    allow_short_reaction: bool
    policy_instruction: str
    suggested_emotion: str
    suggested_gesture: str


class ResponsePolicyAnalyzer:
    """Analiza la intención del usuario y define la política de respuesta para evitar entrevistas artificiales."""

    @classmethod
    def analyze(cls, user_message: str, history_len: int = 0) -> ResponsePolicy:
        if not user_message or not user_message.strip():
            return ResponsePolicy(
                intent_type=UserIntentType.SHORT_NOISE,
                should_ask_question=False,
                expected_tone="calm",
                allow_short_reaction=True,
                policy_instruction="El usuario no dijo nada claro. Responde con naturalidad breve o una expresión sutil.",
                suggested_emotion="neutral",
                suggested_gesture="idle"
            )

        clean = user_message.strip().lower()

        # 1. Risa pura
        if re.search(r"^(ja|je|ji|jo|ju|ha|he|xd|lol|😂|🤣|😆)+[.!?,]?$", clean) or clean in ["jajaja", "jaja", "jeje", "xd", "lol"]:
            return ResponsePolicy(
                intent_type=UserIntentType.LAUGHTER,
                should_ask_question=False,
                expected_tone="playful",
                allow_short_reaction=True,
                policy_instruction="REACCIÓN PURA: El usuario se está riendo. Ríete tú también de forma breve y simpática (ej: '😂' o '¡Me alegra sacarte una sonrisa!'). NO preguntes nada.",
                suggested_emotion="amused",
                suggested_gesture="laugh"
            )

        # 2. Petición de observación visual (ej: "mira esto", "¿qué ves?")
        if any(w in clean for w in ["mira esto", "mira la pantalla", "mira aquí", "qué ves", "que ves", "ves esto"]):
            return ResponsePolicy(
                intent_type=UserIntentType.OBSERVATION,
                should_ask_question=False,
                expected_tone="curious_attentive",
                allow_short_reaction=True,
                policy_instruction="OBSERVACIÓN: El usuario te pide mirar. Si la visión no está activada por permisos, responde de forma simpática y honesta (ej: '👀 A ver...' o 'Aquí estoy atenta') sin inventar lo que hay en la pantalla.",
                suggested_emotion="curious",
                suggested_gesture="curious"
            )

        # 3. Saludo inicial o saludo
        if re.search(r"^(hola|buenas|buenos d[ií]as|buenas tardes|buenas noches|hey|holis|saludos)(\s+zelda)?([.!]*)?$", clean):
            return ResponsePolicy(
                intent_type=UserIntentType.GREETING,
                should_ask_question=False,
                expected_tone="warm",
                allow_short_reaction=True,
                policy_instruction="SALUDO CÁLIDO: Saluda con frescura y cariño de compañera (ej: '¡Holaaa! 😄' o '¡Hola! Qué bueno verte por aquí.'). NO preguntes '¿En qué puedo ayudarte?' ni '¿Qué vamos a hacer?'.",
                suggested_emotion="happy",
                suggested_gesture="wave"
            )

        # 4. Frustración / Cansancio
        if any(w in clean for w in ["cansado", "agotado", "harto", "no funciona", "no consigo", "sigue fallando", "pesado", "dio error", "se rompió", "no compila"]):
            return ResponsePolicy(
                intent_type=UserIntentType.FRUSTRATION,
                should_ask_question=False,
                expected_tone="empathetic_humorous",
                allow_short_reaction=False,
                policy_instruction="EMPATÍA Y APOYO: El usuario está lidiando con un problema o cansancio. Valida su esfuerzo con cercanía o humor cómplice (ej: 'Uf... hoy toca tomárselo con calma 😌' o 'Seguimos en esa batalla entonces 😂'). NO le ofrezcas un menú de ayuda técnica ni hagas preguntas forzadas.",
                suggested_emotion="empathetic",
                suggested_gesture="think"
            )

        # 5. Éxito / Alivio
        if any(w in clean for w in ["ya funciona", "por fin", "lo conseguí", "lo arreglé", "ya quedó", "al fin", "resuelto", "funcionó"]):
            return ResponsePolicy(
                intent_type=UserIntentType.SUCCESS,
                should_ask_question=False,
                expected_tone="celebratory",
                allow_short_reaction=True,
                policy_instruction="CELEBRACIÓN: El usuario logró resolver algo. Celebra con alegría y alivio compartido (ej: '¡SÍ! 🎉 Ya era hora de que nos dejara en paz' o '¡Vamos! Sabía que lo ibas a sacar'). NO preguntes qué hacer a continuación.",
                suggested_emotion="excited",
                suggested_gesture="flag"
            )

        # 6. Órdenes / Comandos directos sobre el avatar o estado
        if any(w in clean for w in ["sonríe", "ponte triste", "pon cara de", "salúdame", "duérmete", "duerme", "haz el gesto", "muéstrame"]):
            return ResponsePolicy(
                intent_type=UserIntentType.COMMAND,
                should_ask_question=False,
                expected_tone="playful",
                allow_short_reaction=True,
                policy_instruction="ACCIÓN LÚDICA: Cumple la orden con simpatía y espontaneidad usando la expresión/gesto solicitado.",
                suggested_emotion="happy",
                suggested_gesture="curious"
            )

        # 7. Preguntas explícitas del usuario
        if clean.startswith("¿") or clean.endswith("?") or any(clean.startswith(w) for w in ["qué", "que", "cómo", "como", "por qué", "porque", "cuándo", "donde", "dónde", "quién", "quien", "cuál", "cual", "te acuerdas"]):
            return ResponsePolicy(
                intent_type=UserIntentType.QUESTION,
                should_ask_question=False,
                expected_tone="direct_smart",
                allow_short_reaction=False,
                policy_instruction="RESPUESTA DIRECTA: Responde con exactitud, naturalidad y tono de compañera. Sé concisa si es una pregunta breve.",
                suggested_emotion="thoughtful",
                suggested_gesture="curious"
            )

        # 8. Comentario o afirmación casual (Default)
        return ResponsePolicy(
            intent_type=UserIntentType.CASUAL_STATEMENT,
            should_ask_question=False,
            expected_tone="companion",
            allow_short_reaction=False,
            policy_instruction="ACOMPAÑAMIENTO CONVERSACIONAL: El usuario está compartiendo un comentario o pensamiento. Reacciona a su frase, comenta o bromea. REGLA ESTRICTA: NO termines el mensaje con una pregunta.",
            suggested_emotion="happy",
            suggested_gesture="curious"
        )
