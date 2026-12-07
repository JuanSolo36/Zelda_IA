from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.agent.types import (
    AgentTask,
    TaskCreateRequest,
    TaskUserClarificationResponse,
)
from app.agent.orchestrator import agent_orchestrator
from app.agent.task import TaskManager
from app.agent.audit import agent_audit_logger

agent_router = APIRouter(prefix="/agent", tags=["agent"])


@agent_router.post("/tasks", response_model=AgentTask)
async def create_agent_task(payload: TaskCreateRequest):
    """Crea y planifica una tarea compuesta para el Agente Autónomo de Zelda."""
    ok, msg, task = await agent_orchestrator.create_and_plan_task(
        prompt=payload.prompt,
        proposal=payload.plan,
        conversation_id=payload.conversation_id or "default"
    )

    if not ok or not task:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )

    return task


@agent_router.get("/tasks", response_model=List[AgentTask])
async def list_agent_tasks(limit: int = 50):
    """Lista las tareas del agente ordenadas cronológicamente."""
    return TaskManager.list_tasks(limit=limit)


@agent_router.get("/tasks/{task_id}", response_model=AgentTask)
async def get_agent_task(task_id: str):
    """Retorna los detalles completos de una tarea y todos sus pasos."""
    task = TaskManager.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tarea '{task_id}' no encontrada."
        )
    return task


@agent_router.post("/tasks/{task_id}/approve-step/{step_id}", response_model=AgentTask)
async def approve_agent_step(task_id: str, step_id: str):
    """Aprueba y ejecuta un paso pendiente de la tarea (Policy STRICT)."""
    ok, msg, task = await agent_orchestrator.approve_step(task_id, step_id)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return task


@agent_router.post("/tasks/{task_id}/reject-step/{step_id}", response_model=AgentTask)
async def reject_agent_step(task_id: str, step_id: str):
    """Rechaza un paso de la tarea y detiene la ejecución posterior."""
    ok, msg, task = await agent_orchestrator.reject_step(task_id, step_id)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return task


@agent_router.post("/tasks/{task_id}/cancel", response_model=AgentTask)
async def cancel_agent_task(task_id: str):
    """Cancela una tarea activa de forma segura."""
    ok, msg, task = await agent_orchestrator.cancel_task(task_id)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return task


@agent_router.post("/tasks/{task_id}/clarify", response_model=AgentTask)
async def provide_task_clarification(task_id: str, payload: TaskUserClarificationResponse):
    """Provee información requerida por Zelda cuando la tarea está en estado WAITING_FOR_USER."""
    ok, msg, task = await agent_orchestrator.provide_clarification(task_id, payload.choice)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )
    return task


@agent_router.get("/tasks/{task_id}/audit")
async def get_task_audit(task_id: str):
    """Retorna los registros de auditoría de la tarea especificada."""
    return agent_audit_logger.get_task_audit(task_id)
