from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.tools.schemas import (
    ToolRequest,
    ToolConfig,
    ToolAuditEntry,
    ToolExecutionResult,
)
from app.tools.registry import tool_registry
from app.tools.permissions import permission_manager
from app.tools.executor import tool_executor
from app.tools.audit import tool_audit_logger
from app.tools.planner import ToolPlanner

tools_router = APIRouter(prefix="/tools", tags=["tools"])


class PlanRequestPayload(BaseModel):
    message: str


class CreateToolRequestPayload(BaseModel):
    tool_name: str
    parameters: Dict[str, Any] = {}
    reason: Optional[str] = None


class UpdateToolConfigPayload(BaseModel):
    tools_enabled: Optional[bool] = None
    request_ttl_seconds: Optional[int] = None
    allowed_roots: Optional[List[str]] = None
    max_file_size_bytes: Optional[int] = None
    allowed_read_extensions: Optional[List[str]] = None
    allowed_write_extensions: Optional[List[str]] = None


@tools_router.get("", response_model=List[Dict[str, Any]])
async def list_registered_tools():
    """Lista las herramientas controladas disponibles y sus esquemas."""
    return tool_registry.list_tools()


@tools_router.get("/status")
async def get_tools_status():
    """Retorna el estado del sistema de herramientas y solicitudes pendientes."""
    pending = permission_manager.list_pending_requests()
    return {
        "tools_enabled": permission_manager.config.tools_enabled,
        "registered_tools_count": len(tool_registry.list_tools()),
        "pending_requests_count": len(pending),
        "request_ttl_seconds": permission_manager.config.request_ttl_seconds,
        "allowed_roots": permission_manager.config.allowed_roots
    }


@tools_router.get("/config", response_model=ToolConfig)
async def get_tools_config():
    """Retorna la configuración actual del subsistema de herramientas y seguridad."""
    return permission_manager.config


@tools_router.put("/config", response_model=ToolConfig)
async def update_tools_config(payload: UpdateToolConfigPayload):
    """Actualiza la configuración del subsistema de herramientas (incluyendo kill switch)."""
    updated = permission_manager.update_config(
        tools_enabled=payload.tools_enabled,
        request_ttl_seconds=payload.request_ttl_seconds,
        allowed_roots=payload.allowed_roots,
        max_file_size_bytes=payload.max_file_size_bytes,
        allowed_read_extensions=payload.allowed_read_extensions,
        allowed_write_extensions=payload.allowed_write_extensions
    )
    return updated


@tools_router.post("/plan")
async def plan_tool_intent(payload: PlanRequestPayload):
    """Infiere si un mensaje de usuario solicita una acción y genera la propuesta."""
    intent = ToolPlanner.plan_intent(payload.message)
    if not intent.requires_tool or not intent.tool_name:
        return {"requires_tool": False, "message": "No se detectó intención de herramienta."}

    success, msg, req = permission_manager.create_request(
        tool_name=intent.tool_name,
        parameters=intent.parameters,
        reason=intent.reason or ""
    )

    if not success:
        return {"requires_tool": True, "success": False, "error": msg}

    return {
        "requires_tool": True,
        "success": True,
        "request": req
    }


@tools_router.post("/requests", response_model=ToolRequest)
async def create_tool_request(payload: CreateToolRequestPayload):
    """Crea una solicitud de ejecución de herramienta explícita."""
    success, msg, req = permission_manager.create_request(
        tool_name=payload.tool_name,
        parameters=payload.parameters,
        reason=payload.reason or ""
    )
    if not success or not req:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return req


@tools_router.get("/requests", response_model=List[ToolRequest])
async def list_pending_requests():
    """Retorna las solicitudes pendientes de confirmación."""
    return permission_manager.list_pending_requests()


@tools_router.get("/requests/all", response_model=List[ToolRequest])
async def list_all_requests(limit: int = 50):
    """Retorna el historial completo de solicitudes."""
    return permission_manager.list_all_requests(limit=limit)


@tools_router.get("/requests/{request_id}", response_model=ToolRequest)
async def get_tool_request_by_id(request_id: str):
    """Retorna los detalles y previsualización de una solicitud específica."""
    req = permission_manager.get_request(request_id)
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Solicitud con ID '{request_id}' no encontrada."
        )
    return req


@tools_router.post("/requests/{request_id}/approve")
async def approve_and_execute_request(request_id: str):
    """
    Aprueba y ejecuta una solicitud pendiente.
    Es el ÚNICO endpoint que dispara la ejecución real tras revalidación estricta de seguridad.
    """
    success, msg, req, result = await tool_executor.execute_approved_request(request_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )

    return {
        "success": True,
        "message": msg,
        "request": req,
        "execution_result": result
    }


@tools_router.post("/requests/{request_id}/reject", response_model=ToolRequest)
async def reject_tool_request(request_id: str):
    """Rechaza una solicitud pendiente."""
    success, msg, req = permission_manager.reject_request(request_id)
    if not success or not req:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return req


@tools_router.post("/requests/{request_id}/cancel", response_model=ToolRequest)
async def cancel_tool_request(request_id: str):
    """Cancela una solicitud pendiente."""
    success, msg, req = permission_manager.cancel_request(request_id)
    if not success or not req:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return req


@tools_router.get("/audit", response_model=List[ToolAuditEntry])
async def get_tool_audit_logs(limit: int = 50):
    """Retorna los registros de auditoría de herramientas y permisos."""
    return tool_audit_logger.get_logs(limit=limit)
