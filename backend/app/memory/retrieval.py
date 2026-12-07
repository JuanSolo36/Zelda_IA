import json
import logging
from typing import List, Optional
from app.models.memory import MemoryModel
from app.schemas.memory import MemoryResponse
from app.memory.embeddings import embedding_service
from app.memory.long_term import memory_service
from app.database.connection import SessionLocal

logger = logging.getLogger(__name__)


class MemoryRetrievalService:
    """Servicio para búsqueda y recuperación semántica de recuerdos relevantes."""

    def __init__(self, similarity_threshold: float = 0.45):
        self.similarity_threshold = similarity_threshold

    async def retrieve_relevant_memories(
        self,
        query: str,
        top_k: int = 3,
        threshold: Optional[float] = None
    ) -> List[MemoryResponse]:
        """
        Recupera únicamente los recuerdos que sean semánticamente relevantes para la consulta actual.
        No envía todos los recuerdos para evitar saturar o contaminar el contexto del LLM.
        """
        if not query or not query.strip() or SessionLocal is None:
            return []

        effective_threshold = threshold or self.similarity_threshold

        # 1. Generar embedding de la consulta del usuario
        query_vec = await embedding_service.get_embedding(query)
        if not query_vec:
            # Búsqueda por coincidencia de palabras clave si no hay vector
            return self._keyword_fallback_search(query, top_k)

        # 2. Leer recuerdos activos de la base de datos
        db = SessionLocal()
        candidates = []
        try:
            records = db.query(MemoryModel).filter(MemoryModel.is_active == True).all()

            for rec in records:
                if not rec.embedding_json:
                    continue
                try:
                    mem_vec = json.loads(rec.embedding_json)
                    sim = embedding_service.cosine_similarity(query_vec, mem_vec)

                    # Coincidencia directa de palabras clave refuerza la similitud
                    q_words = set(query.lower().split())
                    m_words = set(rec.content.lower().split())
                    overlap = len(q_words.intersection(m_words))
                    if overlap > 0:
                        sim = min(1.0, sim + (overlap * 0.08))

                    if sim >= effective_threshold:
                        # Score combinado (similitud semántica + peso de importancia)
                        score = (sim * 0.7) + (rec.importance * 0.3)
                        candidates.append((score, sim, rec))
                except Exception as e:
                    logger.debug(f"Error procesando vector para memoria {rec.id}: {e}")

            # 3. Ordenar por relevancia descendente y limitar a top_k
            candidates.sort(key=lambda x: x[0], reverse=True)
            top_candidates = candidates[:top_k]

            results = []
            for score, sim, rec in top_candidates:
                # Actualizar última utilización
                memory_service.touch_memory(rec.id)
                res = memory_service._to_response(rec)
                res.similarity = sim
                results.append(res)

            if results:
                logger.info(f"Recuperados {len(results)} recuerdos relevantes para '{query[:30]}...'")

            return results

        except Exception as e:
            logger.error(f"Error durante recuperación semántica de memoria: {e}")
            return []
        finally:
            db.close()

    def _keyword_fallback_search(self, query: str, top_k: int) -> List[MemoryResponse]:
        """Búsqueda por palabras clave como respaldo."""
        if SessionLocal is None:
            return []
        db = SessionLocal()
        try:
            words = [w.lower() for w in query.split() if len(w) > 3]
            records = db.query(MemoryModel).filter(MemoryModel.is_active == True).all()
            scored = []
            for r in records:
                content_lower = r.content.lower()
                matches = sum(1 for w in words if w in content_lower)
                if matches > 0:
                    scored.append((matches, r))
            scored.sort(key=lambda x: x[0], reverse=True)
            return [memory_service._to_response(r) for _, r in scored[:top_k]]
        finally:
            db.close()


memory_retrieval_service = MemoryRetrievalService()
