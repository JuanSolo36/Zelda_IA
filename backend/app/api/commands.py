from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, status

from app.commands.types import (
    CommandDefinition,
    CommandExecutionRecord,
    CommandExecutionRequest,
)
from app.commands.registry import command_registry
from app.commands.executor import command_executor
from app.commands.audit import command_audit_logger

commands_router = APIRouter(prefix="/commands", tags=["commands"])


@commands_router.get("/definitions", response_model=List[CommandDefinition])
async def list_command_definitions():
    """Lista el catálogo de comandos seguros previamente autorizados en el sistema."""
    return command_registry.list_all()


@commands_router.get("/definitions/{command_id}", response_model=CommandDefinition)
async def get_command_definition(command_id: str):
    """Obtiene la definición inmutable de un comando registrado."""
    definition = command_registry.get(command_id)
    if not definition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Comando '{command_id}' no encontrado en el registro."
        )
    return definition


@commands_router.post("/execute", response_model=CommandExecutionRecord)
async def execute_command(payload: CommandExecutionRequest):
    """Inicia la ejecución controlada y aislada de un comando permitido."""
    ok, msg, record = await command_executor.execute_command(payload)
    if not ok and record.state.value in ["FAILED", "CANCELLED", "TIMEOUT"]:
        # Si falló por validación o ejecución devolvemos el registro con código 400 si fue validación previa
        if not record.started_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=msg
            )
    return record


@commands_router.get("/executions", response_model=List[CommandExecutionRecord])
async def list_command_executions(limit: int = 50):
    """Lista las ejecuciones de comandos recientes."""
    return command_executor.list_executions(limit=limit)


@commands_router.get("/executions/active", response_model=Optional[CommandExecutionRecord])
async def get_active_command_execution():
    """Retorna la ejecución actualmente activa si existe."""
    active = command_executor.get_active_execution()
    return active


@commands_router.get("/executions/{execution_id}", response_model=CommandExecutionRecord)
async def get_command_execution(execution_id: str):
    """Retorna los detalles y salida completa de una ejecución específica."""
    record = command_executor.get_execution(execution_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ejecución '{execution_id}' no encontrada."
        )
    return record


@commands_router.post("/executions/{execution_id}/cancel")
async def cancel_command_execution(execution_id: str):
    """Cancela de emergencia la ejecución del comando y sus subprocesos."""
    ok, msg = await command_executor.cancel_active(cancelled_by="api_user")
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return {"status": "cancelled", "message": msg}


@commands_router.post("/cancel-active")
async def cancel_any_active_command():
    """Detiene cualquier comando que se encuentre en ejecución activa en este momento."""
    ok, msg = await command_executor.cancel_active(cancelled_by="stop_button")
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return {"status": "cancelled", "message": msg}


@commands_router.get("/audit")
async def get_command_audit(limit: int = 50):
    """Retorna los registros de auditoría de comandos sanitizados."""
    return command_audit_logger.get_logs(limit=limit)
