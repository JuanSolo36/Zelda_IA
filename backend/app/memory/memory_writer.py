import re
import logging
import asyncio
from typing import Optional, Dict, Any, List

from app.memory.types import (
    MemoryItem,
    MemoryType,
    MemoryImportance,
    MemorySource,
    MemoryStatus,
    MAX_CONTENT_LENGTH,
)
from app.memory.memory_store import MemoryStore, memory_store
from app.memory.embeddings import EmbeddingService, embedding_service
from app.memory.memory_privacy import memory_privacy_manager
from app.memory.memory_classifier import MemoryClassifier

logger = logging.getLogger(__name__)


class MemoryWriter:
    """Escritor asíncrono y seguro para almacenamiento de recuerdos sin bloquear la conversación."""

    SECRET_PATTERNS = [
        re.compile(r"(?:api[_-]?key|secret|password|token|bearer|access_key)\s*[:=]\s*['\"]?([^\s'\"]+)['\"]?", re.IGNORECASE),
        re.compile(r"(ghp_[a-zA-Z0-9]{36}|sk-[a-zA-Z0-9]{48})", re.IGNORECASE)
    ]

    def __init__(
        self,
        store: Optional[MemoryStore] = None,
        embeddings: Optional[EmbeddingService] = None
    ):
        self.store = store or memory_store
        self.embeddings = embeddings or embedding_service

    def _sanitize(self, text: str) -> str:
        clean = text[:MAX_CONTENT_LENGTH]
        for pat in self.SECRET_PATTERNS:
            clean = pat.sub("[SECRET_REDACTED]", clean)
        return clean.strip()

    async def write_memory(
        self,
        content: str,
        memory_type: Optional[MemoryType] = None,
        importance: Optional[MemoryImportance] = None,
        confidence: float = 0.9,
        source: MemorySource = MemorySource.CONVERSATION,
        related_project: Optional[str] = None,
        tags: Optional[List[str]] = None,
        summary: Optional[str] = None
    ) -> Optional[MemoryItem]:
        """
        Escribe un recuerdo sanitizado, desduplicado y vectorizado.
        """
        if not memory_privacy_manager.is_memory_enabled():
            logger.debug("Memoria deshabilitada. No se escribe el recuerdo.")
            return None

        if source == MemorySource.CONVERSATION and not memory_privacy_manager.is_auto_memory_enabled():
            logger.debug("Memoria automática deshabilitada.")
            return None

        if source == MemorySource.USER_EXPLICIT and not memory_privacy_manager.is_explicit_memory_enabled():
            logger.debug("Memoria explícita deshabilitada.")
            return None

        clean_content = self._sanitize(content)
        if not clean_content or MemoryClassifier.is_trivial(clean_content):
            return None

        # Auto-clasificación si no se especificaron tipo o importancia
        if not memory_type or not importance:
            classified = MemoryClassifier.classify_content(clean_content)
            if classified:
                memory_type = memory_type or classified["type"]
                importance = importance or classified["importance"]
                confidence = min(confidence, classified["confidence"])
            else:
                memory_type = memory_type or MemoryType.FACT
                importance = importance or MemoryImportance.MEDIUM

        # 1. Obtener embedding para deduplicación y búsqueda semántica
        embedding = await self.embeddings.get_embedding(clean_content)

        # 2. Desduplicación contra memorias activas existentes
        active_pairs = self.store.get_active_memories_with_embeddings()
        for existing_item, existing_emb in active_pairs:
            # Comprobación de coincidencia exacta o de alta similitud
            if existing_item.content.strip().lower() == clean_content.lower():
                # Actualizar timestamp y confianza en lugar de duplicar
                updated = self.store.update(existing_item.id, {
                    "confidence": max(existing_item.confidence, confidence),
                    "importance": importance
                })
                logger.debug(f"Memoria duplicada exacta encontrada; actualizada: {existing_item.id}")
                return updated

            if embedding and existing_emb:
                sim = self.embeddings.cosine_similarity(embedding, existing_emb)
                if sim > 0.90 and existing_item.type == memory_type:
                    # Alta similitud semántica en la misma categoría: actualizar
                    updated = self.store.update(existing_item.id, {
                        "content": clean_content,
                        "confidence": confidence,
                        "importance": importance,
                        "embedding": embedding
                    })
                    logger.debug(f"Memoria altamente similar ({sim:.2f}) actualizada: {existing_item.id}")
                    return updated

        # 3. Crear nuevo registro de memoria
        item = MemoryItem(
            type=memory_type,
            content=clean_content,
            summary=summary,
            importance=importance,
            confidence=confidence,
            source=source,
            status=MemoryStatus.ACTIVE,
            related_project=related_project,
            tags=tags or [],
            metadata={}
        )

        created = self.store.create(item, embedding=embedding)
        return created

    def write_background(
        self,
        content: str,
        memory_type: Optional[MemoryType] = None,
        importance: Optional[MemoryImportance] = None,
        source: MemorySource = MemorySource.CONVERSATION,
        related_project: Optional[str] = None
    ) -> None:
        """
        Lanza la escritura asíncrona sin bloquear la respuesta de ZeldaBrain.
        """
        asyncio.create_task(
            self.write_memory(
                content=content,
                memory_type=memory_type,
                importance=importance,
                source=source,
                related_project=related_project
            )
        )


memory_writer = MemoryWriter()
