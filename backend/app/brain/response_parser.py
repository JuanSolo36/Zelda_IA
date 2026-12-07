import re
import json
import logging
from typing import Dict, Any, Optional
from app.schemas.chat import StructuredResponse, EmotionDetail, AvatarDetail, VoiceDetail, MemoryDetail

logger = logging.getLogger(__name__)

ALLOWED_GESTURES = {
    "idle", "curious", "wave", "think", "laugh", "surprised", "shake_head", "flag",
    "nod", "smile", "head_tilt", "lean_forward", "haoqi", "keshui", "linghun", "yaotou", "zhentou", "qizi"
}

ALLOWED_EXPRESSIONS = {
    "smile", "big_smile", "curious_tilt", "thinking", "angry", "cry", "white_eyes", "baozhen", "qizi1", "qizi2", "neutral", "worried", "surprised_eyes", "blush", "sleepy"
}

ALLOWED_EMOTIONS = {
    "happy", "curious", "thoughtful", "excited", "surprised", "amused", "empathetic",
    "neutral", "mildly_frustrated", "concerned", "calm", "sad", "apologetic", "playful"
}


class ResponseParser:
    """Parsea, sanea y valida las respuestas devueltas por el LLM en estructuras Pydantic robustas y texto limpio."""

    @staticmethod
    def sanitize_conversational_text(text: str) -> str:
        """
        Elimina cualquier residuo de JSON, markdown o metadatos para que ni la UI de chat
        ni el motor TTS reciban cadenas JSON crudas o confundan el nombre del usuario.
        """
        if not text:
            return ""

        cleaned = text.strip()

        # 1. Si contiene bloques de código markdown ```...```, extraer el contenido
        code_block_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if code_block_match:
            candidate = code_block_match.group(1).strip()
            try:
                data = json.loads(candidate)
                if isinstance(data, dict) and "response" in data:
                    cleaned = str(data["response"])
                else:
                    cleaned = candidate
            except Exception:
                cleaned = candidate

        # 2. Si el texto completo es un JSON crudo {"response": "..."}
        if (cleaned.startswith("{") and cleaned.endswith("}")) or ('"response":' in cleaned):
            try:
                start_idx = cleaned.find("{")
                end_idx = cleaned.rfind("}")
                if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                    data = json.loads(cleaned[start_idx:end_idx + 1])
                    if isinstance(data, dict) and "response" in data:
                        cleaned = str(data["response"])
            except Exception:
                resp_match = re.search(r'"response"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', cleaned)
                if resp_match:
                    cleaned = resp_match.group(1).encode("utf-8").decode("unicode_escape", errors="ignore")

        # 3. Limpiar comillas iniciales o finales sobrantes y markdown redundante
        cleaned = cleaned.strip("`'\"\n\r\t ")

        # 4. Erradicación total de auto-vocativos ("..., Zelda." / "Zelda, ...")
        cleaned = re.sub(r",\s*Zelda\b", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\bZelda,\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b([Hh]ola|[Bb]uenas|[Qq]ué tal|[Aa]diós|[Gg]racias|[Pp]erfecto|[Dd]isculpa),?\s+Zelda\b", r"\1", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b¿[Ee]n qué puedo ayudarte\s*(?:hoy)?\s*,\s*Zelda\?", "¿En qué puedo ayudarte?", cleaned, flags=re.IGNORECASE)

        return cleaned.strip()

    @classmethod
    def parse_raw_llm_response(cls, raw_text: str) -> StructuredResponse:
        if not raw_text or not raw_text.strip():
            return StructuredResponse(
                response="¿Hm? No logré procesar esa idea.",
                emotion=EmotionDetail(primary="neutral", intensity=0.5),
                avatar=AvatarDetail(expression="neutral", gesture="idle"),
                voice=VoiceDetail(style="neutral", speed=1.0),
                memory=MemoryDetail(should_store=False, importance=0.0)
            )

        cleaned_text = raw_text.strip()

        # 1. Intentar extraer JSON de bloques markdown ```json ... ``` o ``` ... ```
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned_text)
        if json_match:
            candidate_json = json_match.group(1).strip()
            parsed = cls._try_parse_json(candidate_json)
            if parsed:
                parsed.response = cls.sanitize_conversational_text(parsed.response)
                return parsed

        # 2. Intentar parsear el texto completo como JSON directo
        parsed = cls._try_parse_json(cleaned_text)
        if parsed:
            parsed.response = cls.sanitize_conversational_text(parsed.response)
            return parsed

        # 3. Intentar buscar el primer '{' y el último '}'
        start_idx = cleaned_text.find("{")
        end_idx = cleaned_text.rfind("}")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            candidate = cleaned_text[start_idx:end_idx + 1]
            parsed = cls._try_parse_json(candidate)
            if parsed:
                parsed.response = cls.sanitize_conversational_text(parsed.response)
                return parsed

        # 4. Fallback: Si el LLM devolvió texto plano, sanear y construir StructuredResponse
        sanitized_response = cls.sanitize_conversational_text(cleaned_text)
        logger.warning(f"[ZELDA][PARSER] Respuesta no estructurada. Usando fallback saneado: '{sanitized_response[:60]}...'")

        # Inferencia básica de emoción por contenido
        primary_emotion = "curious"
        expression = "curious_tilt"
        gesture = "curious"
        lower = sanitized_response.lower()

        if any(w in lower for w in ["jaja", "😂", "😄", "divertido", "broma", "gracioso"]):
            primary_emotion = "amused"
            expression = "big_smile"
            gesture = "laugh"
        elif any(w in lower for w in ["genial", "excelente", "me alegra", "bien", "perfecto", "vamos"]):
            primary_emotion = "excited"
            expression = "big_smile"
            gesture = "flag"
        elif any(w in lower for w in ["cansado", "pesado", "tranquilo", "respiro", "calma"]):
            primary_emotion = "calm"
            expression = "neutral"
            gesture = "think"
        elif any(w in lower for w in ["pensando", "analizando", "déjame ver", "a ver...", "recuerdo"]):
            primary_emotion = "thoughtful"
            expression = "thinking"
            gesture = "think"
        elif any(w in lower for w in ["no puede ser", "sorpresa", "increíble", "vaya"]):
            primary_emotion = "surprised"
            expression = "white_eyes"
            gesture = "surprised"

        return StructuredResponse(
            response=sanitized_response,
            emotion=EmotionDetail(primary=primary_emotion, intensity=0.85),
            avatar=AvatarDetail(expression=expression, gesture=gesture),
            voice=VoiceDetail(style="neutral", speed=1.0),
            memory=MemoryDetail(should_store=False, importance=0.0)
        )

    @classmethod
    def _try_parse_json(cls, json_str: str) -> Optional[StructuredResponse]:
        try:
            data = json.loads(json_str)
            if isinstance(data, dict) and "response" in data:
                # Normalización de emoción y validación contra lista permitida
                if isinstance(data.get("emotion"), str):
                    clean_em = data["emotion"].split("|")[0].split(",")[0].strip().lower()
                    data["emotion"] = {
                        "primary": clean_em if clean_em in ALLOWED_EMOTIONS else "happy",
                        "intensity": 0.85
                    }
                elif isinstance(data.get("emotion"), dict) and "primary" in data["emotion"]:
                    if isinstance(data["emotion"]["primary"], str):
                        clean_em = data["emotion"]["primary"].split("|")[0].split(",")[0].strip().lower()
                        data["emotion"]["primary"] = clean_em if clean_em in ALLOWED_EMOTIONS else "happy"

                # Normalización y validación de avatar
                if isinstance(data.get("avatar"), dict):
                    if "gesture" in data["avatar"] and isinstance(data["avatar"]["gesture"], str):
                        clean_g = data["avatar"]["gesture"].split("|")[0].split(",")[0].strip().lower()
                        data["avatar"]["gesture"] = clean_g if clean_g in ALLOWED_GESTURES else "curious"
                    if "expression" in data["avatar"] and isinstance(data["avatar"]["expression"], str):
                        clean_e = data["avatar"]["expression"].split("|")[0].split(",")[0].strip().lower()
                        data["avatar"]["expression"] = clean_e if clean_e in ALLOWED_EXPRESSIONS else "smile"

                return StructuredResponse.model_validate(data)
        except Exception as e:
            logger.debug(f"[ZELDA][PARSER] Fallo al parsear candidato JSON: {e}")
        return None
