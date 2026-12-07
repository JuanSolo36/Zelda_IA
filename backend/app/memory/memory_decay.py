import datetime
import logging
from typing import Dict, Any
from app.memory.memory_store import MemoryStore
from app.memory.types import MemoryType, MemoryImportance, MemorySource, MemoryStatus, MemoryAuditAction
from app.memory.memory_audit import memory_audit_logger

logger = logging.getLogger(__name__)


class MemoryDecayManager:
    """Gestiona el ciclo de vida, expiración y archivado inteligente de recuerdos."""

    @classmethod
    def process_decay(cls, store: MemoryStore, max_inactive_days: int = 30) -> Dict[str, int]:
        """
        Revisa y aplica expiración a memorias temporales y archivado a memorias de baja importancia.
        """
        now = datetime.datetime.now(datetime.timezone.utc)
        expired_count = 0
        archived_count = 0

        active_memories = store.list_memories(status=MemoryStatus.ACTIVE, limit=1000)

        for mem in active_memories:
            # 1. Verificar expiración de memoria de corto plazo
            if mem.expires_at:
                exp = mem.expires_at
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=datetime.timezone.utc)
                if exp < now:
                    store.update(mem.id, {"status": MemoryStatus.ARCHIVED})
                    memory_audit_logger.log(
                        action=MemoryAuditAction.MEMORY_EXPIRED,
                        memory_id=mem.id,
                        memory_type=mem.type.value,
                        details=f"Memoria de corto plazo expirada y archivada: {mem.content[:60]}"
                    )
                    expired_count += 1
                    continue

            # 2. Regla de protección: Memorias explícitas o de alta/crítica importancia NUNCA decaen silenciosamente
            if mem.source in [MemorySource.USER_EXPLICIT, MemorySource.USER_CORRECTED]:
                continue
            if mem.importance in [MemoryImportance.HIGH, MemoryImportance.CRITICAL]:
                continue

            # 3. Archivar memorias LOW inactivas tras max_inactive_days
            if mem.importance == MemoryImportance.LOW:
                last_active = mem.last_accessed_at or mem.created_at
                if last_active.tzinfo is None:
                    last_active = last_active.replace(tzinfo=datetime.timezone.utc)
                days_inactive = (now - last_active).days
                if days_inactive > max_inactive_days and mem.access_count == 0:
                    store.update(mem.id, {"status": MemoryStatus.ARCHIVED})
                    memory_audit_logger.log(
                        action=MemoryAuditAction.MEMORY_ARCHIVED,
                        memory_id=mem.id,
                        memory_type=mem.type.value,
                        details=f"Memoria de baja importancia archivada tras {days_inactive} días de inactividad"
                    )
                    archived_count += 1

        logger.info(f"Ciclo de decaimiento completado: {expired_count} expiradas, {archived_count} archivadas")
        return {
            "expired_count": expired_count,
            "archived_count": archived_count
        }
