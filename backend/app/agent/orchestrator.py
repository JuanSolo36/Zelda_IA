import datetime
import logging
from typing import Optional, List, Tuple

from app.agent.types import (
    AgentTask,
    AgentTaskStep,
    TaskPlanProposal,
    TaskState,
    StepState,
    RiskLevel,
    MAX_CONCURRENT_TASKS,
    MAX_STEPS_PER_TASK,
    MAX_TASK_DURATION_SECONDS,
)
from app.agent.planner import TaskPlanner
from app.agent.executor import agent_executor
from app.agent.task import TaskManager
from app.agent.state_machine import TaskStateMachine
from app.agent.audit import agent_audit_logger

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Orquestador central del Agente Autónomo de Zelda."""

    def get_active_task(self, conversation_id: Optional[str] = None) -> Optional[AgentTask]:
        """Retorna la tarea actualmente activa (no terminal) si existe y no ha expirado."""
        tasks = TaskManager.list_tasks(limit=20)
        now = datetime.datetime.now(datetime.timezone.utc)

        for t in tasks:
            if conversation_id and t.conversation_id != conversation_id:
                continue

            if t.state in [
                TaskState.PLANNED,
                TaskState.WAITING_APPROVAL,
                TaskState.WAITING_FOR_USER,
                TaskState.APPROVED,
                TaskState.EXECUTING,
                TaskState.VERIFYING
            ]:
                # Comprobar timeout
                elapsed = (now - t.created_at).total_seconds()
                if elapsed > MAX_TASK_DURATION_SECONDS:
                    TaskStateMachine.transition_task(t, TaskState.EXPIRED, "Tiempo límite de ejecución superado.")
                    TaskManager.save_task(t)
                    continue

                return t
        return None

    async def create_and_plan_task(
        self,
        prompt: Optional[str] = None,
        proposal: Optional[TaskPlanProposal] = None,
        conversation_id: str = "default"
    ) -> Tuple[bool, str, Optional[AgentTask]]:
        # 1. Comprobar límite de tareas concurrentes
        active = self.get_active_task(conversation_id=conversation_id)
        if active:
            return False, f"Ya existe una tarea activa en ejecución ('{active.goal}'). Debes completarla o cancelarla antes de iniciar otra.", active

        # 2. Generar propuesta si no fue provista explícitamente
        if not proposal:
            if not prompt:
                return False, "Debe proporcionarse un prompt o un plan estructurado.", None

            proposal = await TaskPlanner.plan_task(prompt)
            if not proposal:
                return False, "No se pudo generar un plan para la solicitud proporcionada.", None

        # 3. Comprobar límite de pasos
        if len(proposal.steps) > MAX_STEPS_PER_TASK:
            return False, f"El plan excede el límite máximo permitido de {MAX_STEPS_PER_TASK} pasos.", None

        # 4. Construir AgentTask
        task = AgentTask(
            conversation_id=conversation_id,
            goal=proposal.goal,
            state=TaskState.WAITING_FOR_USER if proposal.requires_user_clarification else TaskState.PLANNED,
            clarification_prompt=proposal.clarification_prompt,
            clarification_options=proposal.clarification_options
        )

        steps = []
        for idx, sp in enumerate(proposal.steps, start=1):
            step = AgentTaskStep(
                task_id=task.id,
                step_order=idx,
                tool_name=sp.tool_name,
                parameters=sp.parameters,
                reason=sp.reason,
                risk_level=sp.risk_level,
                requires_confirmation=sp.requires_confirmation,
                state=StepState.WAITING_FOR_USER if proposal.requires_user_clarification else StepState.PLANNED
            )
            steps.append(step)

        task.steps = steps
        TaskManager.save_task(task)
        agent_audit_logger.log(task.id, "task_created", f"Tarea creada: '{task.goal}' con {len(steps)} pasos.")

        # 5. Iniciar ejecución
        ok, msg, updated_task = await agent_executor.start_task(task)
        return ok, msg, updated_task

    async def approve_step(self, task_id: str, step_id: str) -> Tuple[bool, str, Optional[AgentTask]]:
        return await agent_executor.approve_and_execute_step(task_id, step_id)

    async def reject_step(self, task_id: str, step_id: str) -> Tuple[bool, str, Optional[AgentTask]]:
        return await agent_executor.reject_step(task_id, step_id)

    async def cancel_task(self, task_id: str) -> Tuple[bool, str, Optional[AgentTask]]:
        return await agent_executor.cancel_task(task_id)

    async def provide_clarification(self, task_id: str, choice: str) -> Tuple[bool, str, Optional[AgentTask]]:
        return await agent_executor.handle_clarification(task_id, choice)


agent_orchestrator = AgentOrchestrator()
