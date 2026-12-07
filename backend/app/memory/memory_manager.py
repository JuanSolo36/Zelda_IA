import logging
import datetime
from typing import List, Dict, Any, Optional

from app.memory.types import (
    MemoryItem,
    MemoryType,
    MemoryImportance,
    MemorySource,
    MemoryStatus,
    MemorySearchResult,
    MAX_RETRIEVED_MEMORIES,
)
from app.memory.memory_store import MemoryStore, memory_store
from app.memory.memory_classifier import MemoryClassifier
from app.memory.memory_retriever import MemoryRetriever, memory_retriever
from app.memory.memory_writer import MemoryWriter, memory_writer
from app.memory.memory_decay import MemoryDecayManager
from app.memory.memory_privacy import MemoryPrivacyManager, memory_privacy_manager
from app.memory.memory_audit import MemoryAuditLogger, memory_audit_logger

logger = logging.getLogger(__name__)


class ConversationMemory:
    """Buffer de memoria de corto plazo para mantener continuidad conversacional inmediata."""

    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self._sessions: Dict[str, List[Dict[str, Any]]] = {}

    def add_turn(self, session_id: str, role: str, content: str) -> None:
        if session_id not in self._sessions:
            self._sessions[session_id] = []

        self._sessions[session_id].append({
            "role": role,
            "content": content,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
        })

        if len(self._sessions[session_id]) > self.max_turns:
            self._sessions[session_id] = self._sessions[session_id][-self.max_turns:]

    def get_turns(self, session_id: str) -> List[Dict[str, Any]]:
        return self._sessions.get(session_id, [])

    def clear(self, session_id: Optional[str] = None) -> None:
        if session_id:
            self._sessions.pop(session_id, None)
        else:
            self._sessions.clear()


class MemoryManager:
    """Orquestador unificado de la Memoria Adaptativa y Contexto Personal de Zelda."""

    def __init__(
        self,
        store: Optional[MemoryStore] = None,
        retriever: Optional[MemoryRetriever] = None,
        writer: Optional[MemoryWriter] = None,
        privacy: Optional[MemoryPrivacyManager] = None
    ):
        self.store = store or memory_store
        self.retriever = retriever or memory_retriever
        self.writer = writer or memory_writer
        self.privacy = privacy or memory_privacy_manager
        self.conversation = ConversationMemory(max_turns=12)

    async def retrieve_memories(
        self,
        query: str,
        top_k: int = MAX_RETRIEVED_MEMORIES,
        threshold: float = 0.35,
        memory_type: Optional[MemoryType] = None
    ) -> List[MemoryItem]:
        """Recupera memorias ordenadas por ranking multi-criterio."""
        results = await self.retriever.retrieve(
            query=query,
            top_k=top_k,
            threshold=threshold,
            memory_type=memory_type
        )
        return [r.memory for r in results]

    async def remember(
        self,
        content: str,
        memory_type: Optional[MemoryType] = None,
        importance: Optional[MemoryImportance] = None,
        source: MemorySource = MemorySource.USER_EXPLICIT,
        related_project: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Optional[MemoryItem]:
        """Persiste un nuevo recuerdo explícito o inferido."""
        return await self.writer.write_memory(
            content=content,
            memory_type=memory_type,
            importance=importance or MemoryImportance.HIGH,
            source=source,
            related_project=related_project,
            tags=tags
        )

    async def forget_by_query(self, target_query: str) -> bool:
        """Busca y elimina/olvida el recuerdo más coincidente con la consulta de olvido."""
        clean = target_query.strip()
        results = await self.retriever.retrieve(query=clean, top_k=3, threshold=0.30)
        if not results:
            # Búsqueda léxica como fallback
            lex_results = self.store.search_lexical(clean, limit=1)
            if lex_results:
                return self.store.delete(lex_results[0].id)
            return False

        # Olvidar el primer resultado más relevante
        target_id = results[0].memory.id
        return self.store.delete(target_id)

    async def correct_memory(self, correction_text: str) -> Optional[MemoryItem]:
        """Aplica una corrección a un recuerdo existente o crea uno nuevo corregido."""
        clean = correction_text.strip()
        results = await self.retriever.retrieve(query=clean, top_k=1, threshold=0.25)
        if results:
            old_item = results[0].memory
            updated = self.store.update(old_item.id, {
                "content": clean,
                "source": MemorySource.USER_CORRECTED,
                "importance": MemoryImportance.HIGH,
                "confidence": 1.0
            })
            return updated

        # Si no se encontró uno previo similar, guardarlo como memoria corregida nueva
        return await self.remember(
            content=clean,
            importance=MemoryImportance.HIGH,
            source=MemorySource.USER_CORRECTED
        )

    def run_decay(self) -> Dict[str, int]:
        """Ejecuta el ciclo de expiración y archivado."""
        return MemoryDecayManager.process_decay(self.store)


memory_manager = MemoryManager()
