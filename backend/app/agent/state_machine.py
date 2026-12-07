import datetime
import logging
from typing import Dict, Set, Optional
from app.agent.types import TaskState, StepState, AgentTask, AgentTaskStep

logger = logging.getLogger(__name__)


class TaskStateMachine:
    """Máquina de estados estricta para tareas y pasos del Agente Autónomo."""

    # Transiciones válidas para Tareas
    TASK_TRANSITIONS: Dict[TaskState, Set[TaskState]] = {
        TaskState.PLANNED: {
            TaskState.WAITING_APPROVAL,
            TaskState.WAITING_FOR_USER,
            TaskState.APPROVED,
            TaskState.EXECUTING,
            TaskState.CANCELLED,
            TaskState.FAILED
        },
        TaskState.WAITING_FOR_USER: {
            TaskState.PLANNED,
            TaskState.WAITING_APPROVAL,
            TaskState.APPROVED,
            TaskState.EXECUTING,
            TaskState.CANCELLED,
            TaskState.FAILED
        },
        TaskState.WAITING_APPROVAL: {
            TaskState.APPROVED,
            TaskState.EXECUTING,
            TaskState.VERIFYING,
            TaskState.COMPLETED,
            TaskState.REJECTED,
            TaskState.EXPIRED,
            TaskState.CANCELLED,
            TaskState.FAILED
        },
        TaskState.APPROVED: {
            TaskState.EXECUTING,
            TaskState.VERIFYING,
            TaskState.COMPLETED,
            TaskState.CANCELLED,
            TaskState.FAILED
        },
        TaskState.EXECUTING: {
            TaskState.VERIFYING,
            TaskState.WAITING_APPROVAL,
            TaskState.WAITING_FOR_USER,
            TaskState.COMPLETED,
            TaskState.FAILED,
            TaskState.CANCELLED
        },
        TaskState.VERIFYING: {
            TaskState.COMPLETED,
            TaskState.EXECUTING,
            TaskState.WAITING_APPROVAL,
            TaskState.WAITING_FOR_USER,
            TaskState.FAILED,
            TaskState.CANCELLED
        },
        TaskState.COMPLETED: set(),
        TaskState.FAILED: set(),
        TaskState.REJECTED: set(),
        TaskState.CANCELLED: set(),
        TaskState.EXPIRED: set(),
    }

    # Transiciones válidas para Pasos individuales
    STEP_TRANSITIONS: Dict[StepState, Set[StepState]] = {
        StepState.PLANNED: {
            StepState.WAITING_APPROVAL,
            StepState.WAITING_FOR_USER,
            StepState.APPROVED,
            StepState.EXECUTING,
            StepState.SKIPPED,
            StepState.CANCELLED,
            StepState.FAILED
        },
        StepState.WAITING_FOR_USER: {
            StepState.PLANNED,
            StepState.WAITING_APPROVAL,
            StepState.APPROVED,
            StepState.EXECUTING,
            StepState.CANCELLED,
            StepState.FAILED
        },
        StepState.WAITING_APPROVAL: {
            StepState.APPROVED,
            StepState.EXECUTING,
            StepState.VERIFYING,
            StepState.COMPLETED,
            StepState.REJECTED,
            StepState.EXPIRED,
            StepState.CANCELLED,
            StepState.FAILED
        },
        StepState.APPROVED: {
            StepState.EXECUTING,
            StepState.VERIFYING,
            StepState.COMPLETED,
            StepState.CANCELLED,
            StepState.FAILED
        },
        StepState.EXECUTING: {
            StepState.VERIFYING,
            StepState.COMPLETED,
            StepState.FAILED,
            StepState.CANCELLED
        },
        StepState.VERIFYING: {
            StepState.COMPLETED,
            StepState.FAILED,
            StepState.CANCELLED
        },
        StepState.COMPLETED: set(),
        StepState.FAILED: set(),
        StepState.REJECTED: set(),
        StepState.CANCELLED: set(),
        StepState.SKIPPED: set(),
        StepState.EXPIRED: set(),
    }

    @classmethod
    def can_transition_task(cls, current: TaskState, target: TaskState) -> bool:
        if current == target:
            return True
        return target in cls.TASK_TRANSITIONS.get(current, set())

    @classmethod
    def can_transition_step(cls, current: StepState, target: StepState) -> bool:
        if current == target:
            return True
        return target in cls.STEP_TRANSITIONS.get(current, set())

    @classmethod
    def transition_task(
        cls,
        task: AgentTask,
        target: TaskState,
        error: Optional[str] = None
    ) -> bool:
        if not cls.can_transition_task(task.state, target):
            logger.error(f"Transición de tarea inválida: {task.state} -> {target} (task_id={task.id[:8]})")
            return False

        old_state = task.state
        task.state = target
        task.updated_at = datetime.datetime.now(datetime.timezone.utc)
        if error:
            task.error = error
        if target in [TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED, TaskState.REJECTED, TaskState.EXPIRED]:
            task.completed_at = datetime.datetime.now(datetime.timezone.utc)

        logger.info(f"Transición de tarea [{task.id[:8]}]: {old_state.value} -> {target.value}")
        return True

    @classmethod
    def transition_step(
        cls,
        step: AgentTaskStep,
        target: StepState,
        error: Optional[str] = None
    ) -> bool:
        if not cls.can_transition_step(step.state, target):
            logger.error(f"Transición de paso inválida: {step.state} -> {target} (step_id={step.id[:8]})")
            return False

        old_state = step.state
        step.state = target
        if error:
            step.error = error
        if target == StepState.EXECUTING and not step.started_at:
            step.started_at = datetime.datetime.now(datetime.timezone.utc)
        if target in [StepState.COMPLETED, StepState.FAILED, StepState.CANCELLED, StepState.REJECTED, StepState.SKIPPED, StepState.EXPIRED]:
            step.completed_at = datetime.datetime.now(datetime.timezone.utc)

        logger.info(f"Transición de paso [{step.id[:8]} orden={step.step_order}]: {old_state.value} -> {target.value}")
        return True
