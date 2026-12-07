import json
import logging
import datetime
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc

from app.database.connection import get_db_session
from app.models.memory import MemoryModel
from app.memory.types import (
    MemoryItem,
    MemoryType,
    MemoryImportance,
    MemorySource,
    MemoryStatus,
    MemoryAuditAction,
)
from app.memory.memory_audit import memory_audit_logger

logger = logging.getLogger(__name__)


class MemoryStore:
    """Capa de acceso a datos persistentes (SQLAlchemy) para la memoria adaptativa."""

    @staticmethod
    def _model_to_item(m: MemoryModel) -> MemoryItem:
        tags = []
        if m.tags_json:
            try:
                tags = json.loads(m.tags_json)
            except Exception:
                tags = []

        metadata = {}
        if m.metadata_json:
            try:
                metadata = json.loads(m.metadata_json)
            except Exception:
                metadata = {}

        # Determinar MemoryType
        try:
            m_type = MemoryType(m.memory_type)
        except Exception:
            try:
                m_type = MemoryType(m.category)
            except Exception:
                m_type = MemoryType.FACT

        # Determinar MemoryImportance
        try:
            m_imp = MemoryImportance(m.importance_level)
        except Exception:
            m_imp = MemoryImportance.from_float(m.importance)

        # Determinar MemorySource
        try:
            m_src = MemorySource(m.source)
        except Exception:
            if "explicit" in m.source:
                m_src = MemorySource.USER_EXPLICIT
            elif "corrected" in m.source:
                m_src = MemorySource.USER_CORRECTED
            else:
                m_src = MemorySource.CONVERSATION

        # Determinar MemoryStatus
        try:
            m_stat = MemoryStatus(m.status)
        except Exception:
            m_stat = MemoryStatus.ACTIVE if m.is_active else MemoryStatus.ARCHIVED

        return MemoryItem(
            id=m.id,
            type=m_type,
            content=m.content,
            summary=m.summary,
            importance=m_imp,
            confidence=m.confidence,
            source=m_src,
            status=m_stat,
            created_at=m.created_at,
            updated_at=m.updated_at,
            last_accessed_at=m.last_accessed_at or m.last_used_at,
            access_count=m.access_count or 0,
            expires_at=m.expires_at,
            related_project=m.related_project,
            tags=tags,
            metadata=metadata
        )

    def create(self, item: MemoryItem, embedding: Optional[List[float]] = None) -> MemoryItem:
        with get_db_session() as db:
            emb_json = json.dumps(embedding) if embedding else None
            tags_json = json.dumps(item.tags) if item.tags else None
            meta_json = json.dumps(item.metadata) if item.metadata else None

            model = MemoryModel(
                id=item.id,
                content=item.content,
                summary=item.summary,
                category=item.type.value,
                memory_type=item.type.value,
                importance=item.importance.score,
                importance_level=item.importance.value,
                confidence=item.confidence,
                source=item.source.value,
                status=item.status.value,
                is_active=(item.status == MemoryStatus.ACTIVE),
                related_project=item.related_project,
                tags_json=tags_json,
                metadata_json=meta_json,
                created_at=item.created_at,
                updated_at=item.updated_at,
                last_accessed_at=item.last_accessed_at,
                last_used_at=item.last_accessed_at,
                expires_at=item.expires_at,
                access_count=item.access_count,
                embedding_json=emb_json
            )
            db.add(model)
            db.commit()
            db.refresh(model)

            memory_audit_logger.log(
                action=MemoryAuditAction.MEMORY_CREATED,
                memory_id=item.id,
                memory_type=item.type.value,
                details=f"Memoria creada ({item.importance.value}): {item.content[:80]}"
            )
            return self._model_to_item(model)

    def get(self, memory_id: str) -> Optional[MemoryItem]:
        with get_db_session() as db:
            model = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            if not model:
                return None
            return self._model_to_item(model)

    def update(self, memory_id: str, updates: Dict[str, Any]) -> Optional[MemoryItem]:
        with get_db_session() as db:
            model = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            if not model:
                return None

            if "content" in updates:
                model.content = updates["content"]
            if "summary" in updates:
                model.summary = updates["summary"]
            if "type" in updates:
                val = updates["type"].value if isinstance(updates["type"], MemoryType) else updates["type"]
                model.memory_type = val
                model.category = val
            if "importance" in updates:
                imp = updates["importance"]
                if isinstance(imp, MemoryImportance):
                    model.importance_level = imp.value
                    model.importance = imp.score
                else:
                    model.importance_level = str(imp)
                    model.importance = MemoryImportance(imp).score
            if "confidence" in updates:
                model.confidence = updates["confidence"]
            if "source" in updates:
                val = updates["source"].value if isinstance(updates["source"], MemorySource) else updates["source"]
                model.source = val
            if "status" in updates:
                val = updates["status"].value if isinstance(updates["status"], MemoryStatus) else updates["status"]
                model.status = val
                model.is_active = (val == "active")
            if "related_project" in updates:
                model.related_project = updates["related_project"]
            if "tags" in updates:
                model.tags_json = json.dumps(updates["tags"])
            if "metadata" in updates:
                model.metadata_json = json.dumps(updates["metadata"])
            if "embedding" in updates:
                model.embedding_json = json.dumps(updates["embedding"]) if updates["embedding"] else None
            if "expires_at" in updates:
                model.expires_at = updates["expires_at"]

            model.updated_at = datetime.datetime.now(datetime.timezone.utc)
            db.commit()
            db.refresh(model)

            action = MemoryAuditAction.MEMORY_CORRECTED if model.source == MemorySource.USER_CORRECTED.value else MemoryAuditAction.MEMORY_UPDATED
            memory_audit_logger.log(
                action=action,
                memory_id=memory_id,
                memory_type=model.memory_type,
                details=f"Memoria actualizada: {model.content[:80]}"
            )
            return self._model_to_item(model)

    def delete(self, memory_id: str, soft_delete: bool = False) -> bool:
        with get_db_session() as db:
            model = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            if not model:
                return False

            if soft_delete:
                model.status = MemoryStatus.FORGOTTEN.value
                model.is_active = False
                model.updated_at = datetime.datetime.now(datetime.timezone.utc)
                db.commit()
                action = MemoryAuditAction.MEMORY_FORGOTTEN
            else:
                db.delete(model)
                db.commit()
                action = MemoryAuditAction.MEMORY_FORGOTTEN

            memory_audit_logger.log(
                action=action,
                memory_id=memory_id,
                details="Memoria eliminada / olvidada por el usuario"
            )
            return True

    def list_memories(
        self,
        memory_type: Optional[MemoryType] = None,
        status: Optional[MemoryStatus] = None,
        project: Optional[str] = None,
        limit: int = 100
    ) -> List[MemoryItem]:
        with get_db_session() as db:
            query = db.query(MemoryModel)
            if memory_type:
                query = query.filter(or_(MemoryModel.memory_type == memory_type.value, MemoryModel.category == memory_type.value))
            if status:
                query = query.filter(MemoryModel.status == status.value)
            if project:
                query = query.filter(MemoryModel.related_project == project)

            models = query.order_by(desc(MemoryModel.created_at)).limit(limit).all()
            return [self._model_to_item(m) for m in models]

    def search_lexical(self, query: str, limit: int = 20) -> List[MemoryItem]:
        with get_db_session() as db:
            terms = query.lower().split()
            conditions = [MemoryModel.content.ilike(f"%{t}%") for t in terms if len(t) > 2]
            if not conditions:
                conditions = [MemoryModel.content.ilike(f"%{query}%")]

            models = db.query(MemoryModel).filter(
                and_(MemoryModel.status == MemoryStatus.ACTIVE.value, or_(*conditions))
            ).order_by(desc(MemoryModel.importance), desc(MemoryModel.created_at)).limit(limit).all()
            return [self._model_to_item(m) for m in models]

    def get_active_memories_with_embeddings(self) -> List[Tuple[MemoryItem, Optional[List[float]]]]:
        with get_db_session() as db:
            models = db.query(MemoryModel).filter(MemoryModel.status == MemoryStatus.ACTIVE.value).all()
            results = []
            for m in models:
                emb = None
                if m.embedding_json:
                    try:
                        emb = json.loads(m.embedding_json)
                    except Exception:
                        emb = None
                results.append((self._model_to_item(m), emb))
            return results

    def record_access(self, memory_id: str) -> None:
        with get_db_session() as db:
            model = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            if model:
                model.access_count = (model.access_count or 0) + 1
                model.last_accessed_at = datetime.datetime.now(datetime.timezone.utc)
                model.last_used_at = model.last_accessed_at
                db.commit()

    def clear_all(self) -> int:
        with get_db_session() as db:
            count = db.query(MemoryModel).delete()
            db.commit()
            memory_audit_logger.log(
                action=MemoryAuditAction.MEMORY_CLEARED_ALL,
                details=f"Purga masiva de memoria ejecutada: {count} registros eliminados"
            )
            return count


memory_store = MemoryStore()
