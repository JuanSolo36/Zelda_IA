import re
import logging
from typing import Optional, Dict, Any
from app.memory.types import MemoryType, MemoryImportance, MemorySource

logger = logging.getLogger(__name__)


class MemoryClassifier:
    """Clasificador inteligente de intenciones y categorías de memoria adaptativa."""

    TRIVIAL_PATTERNS = [
        re.compile(r"^(?:hola|buenas|buenos días|buenos dias|buenas tardes|buenas noches|hey|hi|hello)$", re.IGNORECASE),
        re.compile(r"^(?:ok|vale|entendido|de acuerdo|gracias|muchas gracias|thx|thanks)$", re.IGNORECASE),
        re.compile(r"^(?:jaja.*|jeje.*|jiji.*|xd|lol|genial|perfecto|bien)$", re.IGNORECASE),
        re.compile(r"^(?:adiós|adios|chao|hasta luego|bye|nos vemos)$", re.IGNORECASE),
    ]

    EXPLICIT_STORE_PATTERNS = [
        re.compile(r"(?:zelda[,\s]+)?(?:por\s+favor\s+)?recuerda\s+(?:que\s+|esto:\s*)?(.+)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?guarda\s+(?:en\s+tu\s+memoria\s+(?:que\s+)?|que\s+)(.+)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?no\s+olvides\s+(?:que\s+)?(.+)", re.IGNORECASE),
    ]

    EXPLICIT_FORGET_PATTERNS = [
        re.compile(r"(?:zelda[,\s]+)?olvida\s+(?:que\s+|lo\s+que\s+(?:sabes|recuerdas)\s+(?:sobre|de)\s+|a\s+|de\s+)?(.+)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?borra\s+(?:de\s+tu\s+memoria\s+(?:que\s+)?|el\s+recuerdo\s+(?:de\s+|sobre\s+)?)(.+)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?elimina\s+(?:el\s+recuerdo\s+(?:de\s+)?|la\s+memoria\s+(?:de\s+)?)(.+)", re.IGNORECASE),
    ]

    EXPLICIT_CORRECT_PATTERNS = [
        re.compile(r"(?:zelda[,\s]+)?eso\s+está\s+mal[,\s]+(?:en\s+realidad|realmente)\s+(.+)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?corrige\s+(?:lo\s+que\s+recuerdas|ese\s+recuerdo|eso)[,:\s]+(?:en\s+realidad\s+)?(.+)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?no\s+es\s+así[,\s]+(?:en\s+realidad|es)\s+(.+)", re.IGNORECASE),
    ]

    EXPLICIT_QUERY_PATTERNS = [
        re.compile(r"(?:zelda[,\s]+)?¿?(?:te\s+acuerdas|recuerdas)\s+(?:de\s+|sobre\s+|qué\s+es\s+)?([^?]+)\??", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?¿?qué\s+recuerdas\s+(?:de\s+|sobre\s+)?([^?]+)\??", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?¿?qué\s+sabes\s+(?:de\s+|sobre\s+)?([^?]+)\??", re.IGNORECASE),
    ]

    CLEAR_ALL_PATTERNS = [
        re.compile(r"(?:zelda[,\s]+)?olvida\s+todas?\s+(?:mis?\s+)?(?:memorias|recuerdos)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?borra\s+todas?\s+(?:mis?\s+)?(?:memorias|recuerdos)", re.IGNORECASE),
        re.compile(r"(?:zelda[,\s]+)?limpia\s+toda\s+(?:tu\s+)?memoria", re.IGNORECASE),
    ]

    @classmethod
    def is_trivial(cls, text: str) -> bool:
        clean = text.strip().strip(".?!,;").lower()
        if len(clean) < 2:
            return True
        for pat in cls.TRIVIAL_PATTERNS:
            if pat.match(clean):
                return True
        return False

    @classmethod
    def classify_intent(cls, message: str) -> Dict[str, Any]:
        """
        Analiza si el mensaje es un comando explícito de memoria.
        """
        clean = message.strip()

        # 1. Comprobar borrado masivo
        for pat in cls.CLEAR_ALL_PATTERNS:
            if pat.search(clean):
                return {
                    "action": "clear_all",
                    "requires_confirmation": True,
                    "confidence": 1.0
                }

        # 2. Comprobar comando de olvido
        for pat in cls.EXPLICIT_FORGET_PATTERNS:
            m = pat.search(clean)
            if m:
                target = m.group(1).strip().strip(".?!")
                return {
                    "action": "forget",
                    "target": target,
                    "confidence": 0.95
                }

        # 3. Comprobar comando de corrección
        for pat in cls.EXPLICIT_CORRECT_PATTERNS:
            m = pat.search(clean)
            if m:
                correction = m.group(1).strip().strip(".?!")
                return {
                    "action": "correct",
                    "correction": correction,
                    "confidence": 0.95
                }

        # 4. Comprobar comando de memorización explícita
        for pat in cls.EXPLICIT_STORE_PATTERNS:
            m = pat.search(clean)
            if m:
                content = m.group(1).strip().strip(".?!")
                classification = cls.classify_content(content)
                return {
                    "action": "store",
                    "content": content,
                    "type": classification["type"] if classification else MemoryType.FACT,
                    "importance": MemoryImportance.HIGH,
                    "source": MemorySource.USER_EXPLICIT,
                    "confidence": 0.98
                }

        # 5. Comprobar consulta explícita sobre recuerdos
        for pat in cls.EXPLICIT_QUERY_PATTERNS:
            m = pat.search(clean)
            if m:
                topic = m.group(1).strip().strip(".?!")
                return {
                    "action": "query",
                    "topic": topic,
                    "confidence": 0.90
                }

        return {"action": "none"}

    @classmethod
    def classify_content(cls, content: str) -> Optional[Dict[str, Any]]:
        """
        Determina la categoría y nivel de importancia de un contenido.
        """
        if cls.is_trivial(content):
            return None

        lower = content.lower()

        # 1. PREFERENCIA (preferencias, gustos, estilos)
        if any(w in lower for w in ["prefiero", "me gusta", "no me gusta", "odio", "mi estilo", "siempre responde", "en español", "en inglés", "respuestas cortas", "explicaciones técnicas"]):
            return {
                "type": MemoryType.PREFERENCE,
                "importance": MemoryImportance.HIGH,
                "confidence": 0.90
            }

        # 2. PROYECTO (CallShift, Laravel, React, código, repositorios)
        if any(w in lower for w in ["proyecto", "callshift", "repositorio", "código", "backend", "frontend", "api", "base de datos", "arquitectura", "desarrollo", "aplicación"]):
            return {
                "type": MemoryType.PROJECT,
                "importance": MemoryImportance.HIGH,
                "confidence": 0.92
            }

        # 3. SOLUCIÓN (solucionado, arreglado, fix, resuelto, corregido)
        if any(w in lower for w in ["se solucionó", "se arregló", "el fix fue", "lo resolvimos con", "la solución es", "funcionó cambiando"]):
            return {
                "type": MemoryType.SOLUTION,
                "importance": MemoryImportance.HIGH,
                "confidence": 0.90
            }

        # 4. PROBLEMA (bug, error, fallo, excepción, falla)
        if any(w in lower for w in ["el error ocurre", "el bug es", "falla cuando", "tenemos un problema con", "excepción al"]):
            return {
                "type": MemoryType.PROBLEM,
                "importance": MemoryImportance.MEDIUM,
                "confidence": 0.85
            }

        # 5. EXPERIENCIA (logramos, completamos, terminamos, celebramos, aprendimos)
        if any(w in lower for w in ["logramos", "completamos", "por fin", "terminamos la fase", "pasaron todos los tests", "aprendimos que"]):
            return {
                "type": MemoryType.EXPERIENCE,
                "importance": MemoryImportance.MEDIUM,
                "confidence": 0.88
            }

        # 6. CONTEXTO PERSONAL / RELACIÓN
        if any(w in lower for w in ["mi nombre es", "vivo en", "trabajo como", "mi rol es", "soy desarrollador", "mi cumpleaños"]):
            return {
                "type": MemoryType.PERSONAL_CONTEXT,
                "importance": MemoryImportance.HIGH,
                "confidence": 0.95
            }

        # 7. HECHO GENERAL
        return {
            "type": MemoryType.FACT,
            "importance": MemoryImportance.MEDIUM,
            "confidence": 0.80
        }
