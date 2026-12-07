import math
import logging
from typing import List, Optional
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Servicio para generación y cálculo de similitud de embeddings vectoriales locales."""

    def __init__(self, model_name: str = "nomic-embed-text", base_url: Optional[str] = None):
        self.model_name = model_name
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")

    async def get_embedding(self, text: str) -> List[float]:
        """Genera un vector de embedding para el texto especificado utilizando Ollama local."""
        if not text or not text.strip():
            return []

        url = f"{self.base_url}/api/embeddings"
        payload = {
            "model": self.model_name,
            "prompt": text.strip()
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(url, json=payload)
                if response.status_code == 200:
                    data = response.json()
                    return data.get("embedding", [])
                else:
                    logger.warning(f"Respuesta no 200 de embeddings ({response.status_code}): {response.text}")
        except Exception as e:
            logger.debug(f"Error generando embedding con Ollama ({self.model_name}): {e}")

        # Fallback local determinista si Ollama embeddings no estuviera disponible momentáneamente
        return self._simple_hash_embedding(text)

    @staticmethod
    def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        """Calcula la similitud de coseno entre dos vectores numéricos."""
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0

        return round(dot_product / (norm_a * norm_b), 4)

    def _simple_hash_embedding(self, text: str, dim: int = 128) -> List[float]:
        """Vector heurístico local de respaldo."""
        vec = [0.0] * dim
        words = text.lower().split()
        for i, word in enumerate(words):
            h = hash(word)
            idx = abs(h) % dim
            vec[idx] += 1.0 / (i + 1)
        # Normalizar
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec


embedding_service = EmbeddingService()
