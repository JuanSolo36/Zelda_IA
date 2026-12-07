import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, status, Body
from pydantic import BaseModel, Field

from app.memory.types import (
    MemoryItem,
    MemoryType,
    MemoryImportance,
    MemorySource,
    MemoryStatus,
    MemoryConfig,
    MemoryAuditEntry,
    MemorySearchResult,
)
from app.memory.memory_manager import memory_manager
from app.memory.memory_store import memory_store
from app.memory.memory_privacy import memory_privacy_manager
from app.memory.memory_audit import memory_audit_logger
from app.memory.memory_retriever import memory_retriever
from app.schemas.memory import MemoryCreateRequest, MemoryUpdateRequest, MemoryResponse, MemoryListResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/memories", tags=["Memory"])


class ForgetRequest(BaseModel):
    target: str = Field(..., description="Texto o tema del recuerdo a olvidar")


class CorrectRequest(BaseModel):
    correction: str = Field(..., description="Texto de corrección para el recuerdo")


class ClearAllRequest(BaseModel):
    confirmed: bool = Field(False, description="Confirmación explícita para borrado total")


class MemorySearchRequest(BaseModel):
    query: str = Field(..., description="Consulta semántica / temática")
    top_k: int = Field(8, ge=1, le=50)
    threshold: float = Field(0.30, ge=0.0, le=1.0)
    memory_type: Optional[MemoryType] = None


@router.get("", response_model=MemoryListResponse, summary="Listar recuerdos almacenados")
async def list_memories(
    category: Optional[str] = Query(None, description="Filtrar por categoría o tipo"),
    type: Optional[MemoryType] = Query(None, description="Filtrar por MemoryType"),
    status_filter: Optional[MemoryStatus] = Query(None, alias="status", description="Filtrar por estado"),
    search: Optional[str] = Query(None, description="Búsqueda semántica o por texto"),
    limit: int = Query(100, ge=1, le=500)
):
    """
    Retorna la lista de recuerdos persistentes de Zelda.
    Si se proporciona 'search', ejecuta recuperación multi-criterio.
    """
    if search and search.strip():
        results = await memory_retriever.retrieve(
            query=search.strip(),
            top_k=limit,
            threshold=0.25,
            memory_type=type
        )
        memories = [r.memory for r in results]
        return MemoryListResponse(
            success=True,
            memories=[
                MemoryResponse(
                    id=m.id,
                    content=m.content,
                    category=m.type.value,
                    importance=m.importance.score,
                    confidence=m.confidence,
                    source=m.source.value,
                    is_active=(m.status == MemoryStatus.ACTIVE),
                    created_at=m.created_at,
                    updated_at=m.updated_at,
                    last_used_at=m.last_accessed_at
                )
                for m in memories
            ],
            total=len(memories)
        )

    mem_type = type
    if not mem_type and category:
        try:
            mem_type = MemoryType(category.lower())
        except Exception:
            pass

    records = memory_store.list_memories(
        memory_type=mem_type,
        status=status_filter or MemoryStatus.ACTIVE,
        limit=limit
    )

    return MemoryListResponse(
        success=True,
        memories=[
            MemoryResponse(
                id=m.id,
                content=m.content,
                category=m.type.value,
                importance=m.importance.score,
                confidence=m.confidence,
                source=m.source.value,
                is_active=(m.status == MemoryStatus.ACTIVE),
                created_at=m.created_at,
                updated_at=m.updated_at,
                last_used_at=m.last_accessed_at
            )
            for m in records
        ],
        total=len(records)
    )


@router.post("", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED, summary="Crear un nuevo recuerdo manualmente")
async def create_memory(request: MemoryCreateRequest):
    """Permite registrar un recuerdo explícito con vectorización automática."""
    try:
        try:
            m_type = MemoryType(request.category.lower())
        except Exception:
            m_type = MemoryType.FACT

        m_imp = MemoryImportance.from_float(request.importance)

        created = await memory_manager.remember(
            content=request.content,
            memory_type=m_type,
            importance=m_imp,
            source=MemorySource.USER_EXPLICIT
        )
        if not created:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pudo crear el recuerdo (memoria deshabilitada o contenido trivial)."
            )

        return MemoryResponse(
            id=created.id,
            content=created.content,
            category=created.type.value,
            importance=created.importance.score,
            confidence=created.confidence,
            source=created.source.value,
            is_active=(created.status == MemoryStatus.ACTIVE),
            created_at=created.created_at,
            updated_at=created.updated_at,
            last_used_at=created.last_accessed_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creando memoria: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"No se pudo guardar el recuerdo: {str(e)}"
        )


@router.get("/config", response_model=MemoryConfig, summary="Obtener configuración y privacidad de memoria")
async def get_memory_config():
    """Consulta las políticas de privacidad y retención actuales."""
    return memory_privacy_manager.config


@router.put("/config", response_model=MemoryConfig, summary="Actualizar configuración de memoria")
async def update_memory_config(config: MemoryConfig):
    """Modifica las políticas de memoria (activar/desactivar, decay, retención)."""
    return memory_privacy_manager.update_config(config)


@router.get("/audit", response_model=List[MemoryAuditEntry], summary="Historial de auditoría de memoria")
async def get_memory_audit(limit: int = Query(50, ge=1, le=200)):
    """Retorna las operaciones auditadas sobre la memoria."""
    return memory_audit_logger.get_history(limit=limit)


@router.post("/search", response_model=List[MemorySearchResult], summary="Búsqueda avanzada de recuerdos")
async def search_memories(req: MemorySearchRequest):
    """Búsqueda y ranking multi-criterio de recuerdos con scores de similitud."""
    return await memory_retriever.retrieve(
        query=req.query,
        top_k=req.top_k,
        threshold=req.threshold,
        memory_type=req.memory_type
    )


@router.post("/forget", summary="Comando natural para olvidar un recuerdo")
async def forget_memory_endpoint(req: ForgetRequest):
    """Encuentra y olvida el recuerdo correspondiente a la consulta."""
    success = await memory_manager.forget_by_query(req.target)
    if not success:
        return {"success": False, "message": f"No se encontró ningún recuerdo relacionado con '{req.target}' para olvidar."}
    return {"success": True, "message": f"Recuerdo relacionado con '{req.target}' olvidado exitosamente."}


@router.post("/correct", summary="Comando para corregir un recuerdo existente")
async def correct_memory_endpoint(req: CorrectRequest):
    """Aplica una corrección a un recuerdo existente o registra uno nuevo corregido."""
    updated = await memory_manager.correct_memory(req.correction)
    if not updated:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se pudo aplicar la corrección.")
    return {"success": True, "memory": updated.model_dump()}


@router.post("/decay", summary="Ejecutar ciclo de decaimiento y archivado")
async def trigger_decay():
    """Ejecuta el ciclo de expiración y archivado de recuerdos temporales e inactivos."""
    stats = memory_manager.run_decay()
    return {"success": True, "stats": stats}


@router.get("/{memory_id}", response_model=MemoryResponse, summary="Obtener detalle de un recuerdo")
async def get_memory(memory_id: str):
    """Obtiene un recuerdo por su ID único."""
    item = memory_store.get(memory_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recuerdo no encontrado")
    return MemoryResponse(
        id=item.id,
        content=item.content,
        category=item.type.value,
        importance=item.importance.score,
        confidence=item.confidence,
        source=item.source.value,
        is_active=(item.status == MemoryStatus.ACTIVE),
        created_at=item.created_at,
        updated_at=item.updated_at,
        last_used_at=item.last_accessed_at
    )


@router.put("/{memory_id}", response_model=MemoryResponse, summary="Modificar un recuerdo")
async def update_memory(memory_id: str, request: MemoryUpdateRequest):
    """Actualiza el contenido, categoría o importancia de un recuerdo."""
    updates: Dict[str, Any] = {}
    if request.content is not None:
        updates["content"] = request.content
    if request.category is not None:
        try:
            updates["type"] = MemoryType(request.category.lower())
        except Exception:
            pass
    if request.importance is not None:
        updates["importance"] = MemoryImportance.from_float(request.importance)
    if request.is_active is not None:
        updates["status"] = MemoryStatus.ACTIVE if request.is_active else MemoryStatus.ARCHIVED

    updated = memory_store.update(memory_id, updates)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recuerdo no encontrado")

    return MemoryResponse(
        id=updated.id,
        content=updated.content,
        category=updated.type.value,
        importance=updated.importance.score,
        confidence=updated.confidence,
        source=updated.source.value,
        is_active=(updated.status == MemoryStatus.ACTIVE),
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        last_used_at=updated.last_accessed_at
    )


@router.delete("/{memory_id}", summary="Eliminar un recuerdo")
async def delete_memory(memory_id: str):
    """Elimina permanentemente un recuerdo específico."""
    success = memory_store.delete(memory_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recuerdo no encontrado")
    return {"success": True, "message": f"Recuerdo '{memory_id}' eliminado con éxito."}


@router.delete("", summary="Eliminar todos los recuerdos")
@router.post("/clear-all", summary="Eliminar todos los recuerdos con confirmación")
async def clear_all_memories(req: Optional[ClearAllRequest] = None):
    """Elimina todos los recuerdos almacenados (reinicio completo de memoria)."""
    count = memory_store.clear_all()
    return {"success": True, "deleted_count": count, "message": f"Se eliminaron {count} recuerdos."}
