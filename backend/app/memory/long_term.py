import json
import logging
import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.database.connection import SessionLocal
from app.models.memory import MemoryModel
from app.schemas.memory import MemoryResponse, MemoryCreateRequest, MemoryUpdateRequest
from app.memory.embeddings import embedding_service

logger = logging.getLogger(__name__)


class LongTermMemoryService:
    """Servicio de persistencia para la memoria a largo plazo de Zelda."""

    async def create_memory(
        self,
        content: str,
        category: str = "preference",
        importance: float = 0.8,
        confidence: float = 1.0,
        source: str = "user_manual"
    ) -> MemoryResponse:
        """Crea y persiste un nuevo recuerdo generando automáticamente su vector de embedding."""
        embedding = await embedding_service.get_embedding(content)
        embedding_json = json.dumps(embedding) if embedding else None

        if SessionLocal is not None:
            db = SessionLocal()
            try:
                memory = MemoryModel(
                    content=content.strip(),
                    category=category,
                    importance=importance,
                    confidence=confidence,
                    source=source,
                    is_active=True,
                    embedding_json=embedding_json
                )
                db.add(memory)
                db.commit()
                db.refresh(memory)
                logger.info(f"Nuevo recuerdo persistido [{category}]: '{content[:40]}...' (importancia={importance})")
                return self._to_response(memory)
            except Exception as e:
                db.rollback()
                logger.error(f"Error al guardar memoria en base de datos: {e}")
                raise e
            finally:
                db.close()

        raise RuntimeError("Base de datos no disponible para persistencia de memoria.")

    def get_memories(
        self,
        category: Optional[str] = None,
        is_active: Optional[bool] = None,
        limit: int = 100
    ) -> List[MemoryResponse]:
        """Obtiene la lista de recuerdos almacenados."""
        if SessionLocal is None:
            return []

        db = SessionLocal()
        try:
            query = db.query(MemoryModel)
            if category:
                query = query.filter(MemoryModel.category == category)
            if is_active is not None:
                query = query.filter(MemoryModel.is_active == is_active)

            records = query.order_by(MemoryModel.importance.desc(), MemoryModel.created_at.desc()).limit(limit).all()
            return [self._to_response(r) for r in records]
        except Exception as e:
            logger.error(f"Error al consultar memorias: {e}")
            return []
        finally:
            db.close()

    def get_memory(self, memory_id: str) -> Optional[MemoryResponse]:
        """Obtiene un recuerdo por su ID."""
        if SessionLocal is None:
            return None

        db = SessionLocal()
        try:
            record = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            return self._to_response(record) if record else None
        finally:
            db.close()

    async def update_memory(self, memory_id: str, req: MemoryUpdateRequest) -> Optional[MemoryResponse]:
        """Actualiza el contenido, categoría o importancia de un recuerdo."""
        if SessionLocal is None:
            return None

        db = SessionLocal()
        try:
            record = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            if not record:
                return None

            if req.content is not None:
                record.content = req.content.strip()
                # Regenerar embedding
                new_emb = await embedding_service.get_embedding(record.content)
                record.embedding_json = json.dumps(new_emb) if new_emb else None

            if req.category is not None:
                record.category = req.category
            if req.importance is not None:
                record.importance = req.importance
            if req.is_active is not None:
                record.is_active = req.is_active

            record.updated_at = datetime.datetime.now(datetime.timezone.utc)
            db.commit()
            db.refresh(record)
            return self._to_response(record)
        except Exception as e:
            db.rollback()
            logger.error(f"Error al actualizar memoria {memory_id}: {e}")
            return None
        finally:
            db.close()

    def delete_memory(self, memory_id: str) -> bool:
        """Elimina un recuerdo específico por ID."""
        if SessionLocal is None:
            return False

        db = SessionLocal()
        try:
            record = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            if record:
                db.delete(record)
                db.commit()
                logger.info(f"Recuerdo '{memory_id}' eliminado.")
                return True
            return False
        except Exception as e:
            db.rollback()
            logger.error(f"Error al eliminar memoria {memory_id}: {e}")
            return False
        finally:
            db.close()

    def delete_all_memories(self) -> int:
        """Elimina todos los recuerdos almacenados (reinicio completo de memoria)."""
        if SessionLocal is None:
            return 0

        db = SessionLocal()
        try:
            deleted_count = db.query(MemoryModel).delete()
            db.commit()
            logger.info(f"Se eliminaron {deleted_count} recuerdos (borrado total).")
            return deleted_count
        except Exception as e:
            db.rollback()
            logger.error(f"Error al eliminar todas las memorias: {e}")
            return 0
        finally:
            db.close()

    def touch_memory(self, memory_id: str) -> None:
        """Actualiza la fecha de último uso de un recuerdo."""
        if SessionLocal is None:
            return
        db = SessionLocal()
        try:
            record = db.query(MemoryModel).filter(MemoryModel.id == memory_id).first()
            if record:
                record.last_used_at = datetime.datetime.now(datetime.timezone.utc)
                db.commit()
        except Exception:
            pass
        finally:
            db.close()

    def _to_response(self, model: MemoryModel) -> MemoryResponse:
        return MemoryResponse(
            id=model.id,
            content=model.content,
            category=model.category,
            importance=model.importance,
            confidence=model.confidence,
            source=model.source,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
            last_used_at=model.last_used_at
        )


memory_service = LongTermMemoryService()
