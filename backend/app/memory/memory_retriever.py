import math
import logging
import datetime
from typing import List, Optional, Tuple

from app.memory.types import (
    MemoryItem,
    MemoryType,
    MemoryStatus,
    MemorySearchResult,
    MAX_RETRIEVED_MEMORIES,
    MemoryAuditAction,
)
from app.memory.memory_store import MemoryStore, memory_store
from app.memory.embeddings import EmbeddingService, embedding_service
from app.memory.memory_privacy import memory_privacy_manager
from app.memory.memory_audit import memory_audit_logger

logger = logging.getLogger(__name__)


class MemoryRetriever:
    """Motor de recuperación y ranking multi-criterio para la memoria adaptativa de Zelda."""

    def __init__(
        self,
        store: Optional[MemoryStore] = None,
        embeddings: Optional[EmbeddingService] = None
    ):
        self.store = store or memory_store
        self.embeddings = embeddings or embedding_service

    @staticmethod
    def _calculate_recency_score(dt: datetime.datetime) -> float:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        now = datetime.datetime.now(datetime.timezone.utc)
        diff_hours = max(0.0, (now - dt).total_seconds() / 3600.0)
        # Decae suavemente con escala de 1 semana (168h)
        return 1.0 / (1.0 + (diff_hours / 168.0))

    @staticmethod
    def _lexical_similarity(query: str, content: str) -> float:
        q_words = set(w.lower() for w in query.split() if len(w) > 2)
        if not q_words:
            return 0.0
        c_words = set(w.lower() for w in content.split() if len(w) > 2)
        if not c_words:
            return 0.0
        intersection = q_words.intersection(c_words)
        return len(intersection) / len(q_words)

    async def retrieve(
        self,
        query: str,
        top_k: int = MAX_RETRIEVED_MEMORIES,
        threshold: float = 0.35,
        memory_type: Optional[MemoryType] = None,
        project: Optional[str] = None
    ) -> List[MemorySearchResult]:
        """
        Recupera recuerdos ordenados por ranking multi-criterio.
        """
        if not memory_privacy_manager.is_memory_enabled():
            logger.debug("Memoria desactivada por política de privacidad.")
            return []

        clean_query = query.strip()
        if not clean_query:
            return []

        # 1. Obtener embedding de la consulta si el servicio está activo
        query_embedding = await self.embeddings.get_embedding(clean_query)

        # 2. Obtener todas las memorias activas y sus vectores
        active_pairs = self.store.get_active_memories_with_embeddings()
        scored_results: List[MemorySearchResult] = []

        for item, emb in active_pairs:
            # Filtro por tipo o proyecto si fue especificado
            if memory_type and item.type != memory_type:
                continue
            if project and item.related_project and item.related_project != project:
                continue

            # a) Similitud Semántica / Léxica (S)
            sem_score = 0.0
            if query_embedding and emb:
                sem_score = self.embeddings.cosine_similarity(query_embedding, emb)
            else:
                sem_score = self._lexical_similarity(clean_query, item.content)

            # b) Importancia (I)
            imp_score = item.importance.score

            # c) Recencia (R)
            rec_score = self._calculate_recency_score(item.updated_at or item.created_at)

            # d) Frecuencia de acceso (F)
            freq_score = min(1.0, item.access_count / 10.0)

            # e) Confianza (C)
            conf_score = item.confidence

            # Ranking Multi-Criterio Ponderado
            final_score = (
                (sem_score * 0.40) +
                (imp_score * 0.25) +
                (rec_score * 0.15) +
                (freq_score * 0.10) +
                (conf_score * 0.10)
            )

            # Bonus para coincidencias léxicas exactas de palabras clave
            if any(w.lower() in item.content.lower() for w in clean_query.split() if len(w) > 3):
                final_score = min(1.0, final_score + 0.10)

            if final_score >= threshold:
                match_reason = f"sem={sem_score:.2f}, imp={imp_score:.2f}, rec={rec_score:.2f}"
                scored_results.append(
                    MemorySearchResult(
                        memory=item,
                        similarity_score=round(sem_score, 3),
                        final_score=round(final_score, 3),
                        match_reason=match_reason
                    )
                )

        # 3. Ordenar por score final descendente
        scored_results.sort(key=lambda r: r.final_score, reverse=True)
        top_results = scored_results[:top_k]

        # 4. Registrar acceso y auditoría
        for res in top_results:
            self.store.record_access(res.memory.id)

        if top_results:
            memory_audit_logger.log(
                action=MemoryAuditAction.MEMORY_RETRIEVED,
                details=f"Recuperados {len(top_results)} recuerdos para '{clean_query[:50]}'"
            )

        return top_results


memory_retriever = MemoryRetriever()
