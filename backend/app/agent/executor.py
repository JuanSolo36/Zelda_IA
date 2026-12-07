import os
import datetime
import logging
from typing import Dict, Any, Optional, Tuple

from app.agent.types import (
    AgentTask,
    AgentTaskStep,
    TaskState,
    StepState,
    MAX_TASK_DURATION_SECONDS,
)
from app.agent.state_machine import TaskStateMachine
from app.agent.context import AgentTaskContext
from app.agent.safety import AgentSafetyGuard
from app.agent.verifier import TaskVerifier
from app.agent.audit import agent_audit_logger
from app.agent.task import TaskManager
from app.tools.permissions import permission_manager
from app.tools.executor import tool_executor
from app.tools.registry import tool_registry

logger = logging.getLogger(__name__)


class AgentExecutor:
    """Motor de ejecución secuencial, control de permisos y verificación del Agente."""

    def __init__(self):
        self._active_contexts: Dict[str, AgentTaskContext] = {}

    def get_context(self, task_id: str) -> AgentTaskContext:
        if task_id not in self._active_contexts:
            self._active_contexts[task_id] = AgentTaskContext()
        return self._active_contexts[task_id]

    async def start_task(self, task: AgentTask) -> Tuple[bool, str, AgentTask]:
        """Inicia o avanza la ejecución del primer paso de una tarea."""
        # 1. Comprobar timeout de la tarea
        now = datetime.datetime.now(datetime.timezone.utc)
        elapsed = (now - task.created_at).total_seconds()
        if elapsed > MAX_TASK_DURATION_SECONDS:
            TaskStateMachine.transition_task(task, TaskState.EXPIRED, "Tiempo límite de ejecución superado.")
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "task_expired", "La tarea superó el tiempo máximo permitido.")
            return False, "La tarea ha expirado.", task

        # 2. Si la tarea requiere clarificación inicial del usuario
        if task.clarification_prompt and task.state == TaskState.WAITING_FOR_USER:
            TaskManager.save_task(task)
            return True, "Esperando respuesta del usuario para continuar.", task

        # 3. Localizar el primer paso pendiente
        pending_step = None
        for step in task.steps:
            if step.state in [StepState.PLANNED, StepState.WAITING_APPROVAL]:
                pending_step = step
                break

        if not pending_step:
            # Todos los pasos completados
            TaskStateMachine.transition_task(task, TaskState.COMPLETED)
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "task_completed", "Todos los pasos fueron ejecutados y verificados.")
            return True, "Tarea completada con éxito.", task

        # 4. Procesar el paso pendiente
        return await self._prepare_or_advance_step(task, pending_step)

    async def _prepare_or_advance_step(
        self,
        task: AgentTask,
        step: AgentTaskStep
    ) -> Tuple[bool, str, AgentTask]:
        context = self.get_context(task.id)

        # 1. Resolver parámetros con el contexto acumulado
        try:
            resolved_params = context.resolve_parameters(step.parameters)
            step.parameters = resolved_params
        except Exception as e:
            err = f"Error al resolver variables de contexto para el paso {step.step_order}: {e}"
            TaskStateMachine.transition_step(step, StepState.FAILED, err)
            TaskStateMachine.transition_task(task, TaskState.FAILED, err)
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "step_failed", err, step_id=step.id)
            return False, err, task

        # 2. Validar seguridad del paso
        safe, s_msg = AgentSafetyGuard.validate_step_safety(step.tool_name, step.parameters)
        if not safe:
            TaskStateMachine.transition_step(step, StepState.FAILED, s_msg)
            TaskStateMachine.transition_task(task, TaskState.FAILED, s_msg)
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "step_security_failed", s_msg, step_id=step.id)
            return False, s_msg, task

        # 3. Calcular hash de parámetros para garantizar inalterabilidad
        step.param_hash = AgentSafetyGuard.compute_param_hash(step.parameters)

        # 4. Crear solicitud de permiso en PermissionManager si aún no existe
        if not step.permission_request_id:
            ok, p_msg, req = permission_manager.create_request(
                tool_name=step.tool_name,
                parameters=step.parameters,
                reason=step.reason or f"Paso {step.step_order} de la tarea '{task.goal}'"
            )
            if not ok or not req:
                err = f"Fallo al solicitar permiso para el paso {step.step_order}: {p_msg}"
                TaskStateMachine.transition_step(step, StepState.FAILED, err)
                TaskStateMachine.transition_task(task, TaskState.FAILED, err)
                TaskManager.save_task(task)
                return False, err, task

            step.permission_request_id = req.request_id

        # 5. Poner paso y tarea en WAITING_APPROVAL
        TaskStateMachine.transition_step(step, StepState.WAITING_APPROVAL)
        TaskStateMachine.transition_task(task, TaskState.WAITING_APPROVAL)
        TaskManager.save_task(task)

        agent_audit_logger.log(
            task.id,
            "step_waiting_approval",
            f"Paso {step.step_order} ({step.tool_name}) en espera de autorización del usuario.",
            step_id=step.id,
            payload={"parameters": step.parameters}
        )

        return True, f"Paso {step.step_order} listo para confirmación del usuario.", task

    async def approve_and_execute_step(
        self,
        task_id: str,
        step_id: str
    ) -> Tuple[bool, str, AgentTask]:
        task = TaskManager.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada.", task

        # Encontrar paso
        step = next((s for s in task.steps if s.id == step_id), None)
        if not step:
            return False, f"Paso '{step_id}' no encontrado en la tarea.", task

        # 1. Validar estado
        if step.state != StepState.WAITING_APPROVAL:
            return False, f"El paso no está en espera de aprobación (estado actual: {step.state.value}).", task

        # 2. Validar integridad de parámetros (Policy STRICT)
        if not AgentSafetyGuard.verify_param_integrity(step.param_hash, step.parameters):
            err = "Los parámetros del paso cambiaron tras la propuesta. Aprobación invalidada por seguridad."
            TaskStateMachine.transition_step(step, StepState.FAILED, err)
            TaskStateMachine.transition_task(task, TaskState.FAILED, err)
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "approval_tampered", err, step_id=step.id)
            return False, err, task

        # 3. Transicionar a EXECUTING
        TaskStateMachine.transition_step(step, StepState.EXECUTING)
        TaskStateMachine.transition_task(task, TaskState.EXECUTING)
        TaskManager.save_task(task)
        agent_audit_logger.log(task.id, "step_executing", f"Iniciando ejecución del paso {step.step_order}...", step_id=step.id)

        # 4. Ejecutar herramienta real mediante ToolExecutor
        ok, e_msg, req, exec_res = await tool_executor.execute_approved_request(step.permission_request_id)
        if not ok or not exec_res or not exec_res.success:
            err = f"Error al ejecutar el paso {step.step_order}: {e_msg}"
            TaskStateMachine.transition_step(step, StepState.FAILED, err)
            TaskStateMachine.transition_task(task, TaskState.FAILED, err)
            # Marcar pasos posteriores como cancelados
            for s in task.steps:
                if s.step_order > step.step_order:
                    TaskStateMachine.transition_step(s, StepState.SKIPPED, "Paso previo falló.")
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "step_failed", err, step_id=step.id)
            return False, err, task

        step.result = exec_res.data or {"message": exec_res.message}

        # 5. Transicionar a VERIFYING y verificar resultado real
        TaskStateMachine.transition_step(step, StepState.VERIFYING)
        TaskStateMachine.transition_task(task, TaskState.VERIFYING)
        TaskManager.save_task(task)

        verif_result = await TaskVerifier.verify_step(step.tool_name, step.parameters, exec_res)
        step.verification_result = verif_result

        if not verif_result.verified:
            err = f"La verificación del paso {step.step_order} falló: {verif_result.details}"
            TaskStateMachine.transition_step(step, StepState.FAILED, err)
            TaskStateMachine.transition_task(task, TaskState.FAILED, err)
            for s in task.steps:
                if s.step_order > step.step_order:
                    TaskStateMachine.transition_step(s, StepState.SKIPPED, "Paso previo no superó la verificación.")
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "verification_failed", err, step_id=step.id)
            return False, err, task

        # 6. Verificación exitosa -> Marcar paso COMPLETED
        TaskStateMachine.transition_step(step, StepState.COMPLETED)
        agent_audit_logger.log(
            task.id,
            "step_completed",
            f"Paso {step.step_order} completado y verificado: {verif_result.details}",
            step_id=step.id
        )

        # 7. Actualizar contexto con resultados
        context = self.get_context(task.id)
        if step.tool_name == "read_file" and exec_res.data:
            # Guardar ruta del archivo leído de forma segura
            context.set_value("last_read_file", step.parameters.get("path"))
        elif step.tool_name == "open_folder":
            context.set_value("last_opened_folder", step.parameters.get("path"))

        # 8. Continuar con el siguiente paso o finalizar
        next_step = next((s for s in task.steps if s.step_order == step.step_order + 1), None)
        if next_step:
            return await self._prepare_or_advance_step(task, next_step)
        else:
            TaskStateMachine.transition_task(task, TaskState.COMPLETED)
            TaskManager.save_task(task)
            agent_audit_logger.log(task.id, "task_completed", "Tarea completada exitosamente en su totalidad.")
            return True, f"Tarea '{task.goal}' completada y verificada exitosamente.", task

    async def reject_step(
        self,
        task_id: str,
        step_id: str
    ) -> Tuple[bool, str, AgentTask]:
        task = TaskManager.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada.", task

        step = next((s for s in task.steps if s.id == step_id), None)
        if not step:
            return False, f"Paso '{step_id}' no encontrado.", task

        # Rechazar en PermissionManager
        if step.permission_request_id:
            permission_manager.reject_request(step.permission_request_id)

        TaskStateMachine.transition_step(step, StepState.REJECTED, "Rechazado por el usuario.")
        TaskStateMachine.transition_task(task, TaskState.REJECTED, "Paso rechazado por el usuario.")

        for s in task.steps:
            if s.step_order > step.step_order:
                TaskStateMachine.transition_step(s, StepState.SKIPPED, "Tarea cancelada por rechazo previo.")

        TaskManager.save_task(task)
        agent_audit_logger.log(task.id, "task_rejected", f"El usuario rechazó el paso {step.step_order}.", step_id=step.id)
        return True, "Paso y tarea rechazados por el usuario.", task

    async def cancel_task(self, task_id: str) -> Tuple[bool, str, Optional[AgentTask]]:
        task = TaskManager.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada.", None

        if task.state in [TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED, TaskState.REJECTED, TaskState.EXPIRED]:
            return False, f"La tarea ya está en estado terminal ({task.state.value}).", task

        # Cancelar permisos pendientes
        for s in task.steps:
            if s.state in [StepState.PLANNED, StepState.WAITING_APPROVAL, StepState.WAITING_FOR_USER]:
                if s.permission_request_id:
                    permission_manager.cancel_request(s.permission_request_id)
                TaskStateMachine.transition_step(s, StepState.CANCELLED, "Tarea cancelada por el usuario.")

        TaskStateMachine.transition_task(task, TaskState.CANCELLED, "Cancelado a petición del usuario.")
        TaskManager.save_task(task)
        agent_audit_logger.log(task.id, "task_cancelled", "La tarea fue cancelada explícitamente.")
        return True, "Tarea cancelada de forma segura.", task

    async def handle_clarification(
        self,
        task_id: str,
        choice: str
    ) -> Tuple[bool, str, AgentTask]:
        task = TaskManager.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada.", task

        if task.state != TaskState.WAITING_FOR_USER:
            return False, f"La tarea no está esperando clarificación (estado={task.state.value}).", task

        # Resolver proyecto/carpeta elegido
        selected_path = os.path.join(r"C:\Users\JUANB\Projects", choice)
        if not os.path.exists(selected_path):
            selected_path = os.path.join(r"C:\Users\JUANB\.gemini\antigravity\scratch", choice)
            if not os.path.exists(selected_path):
                selected_path = r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda"

        context = self.get_context(task.id)
        context.set_value("selected_project_path", selected_path)
        context.set_value("selected_project_name", choice)

        task.clarification_prompt = None
        TaskStateMachine.transition_task(task, TaskState.PLANNED)

        # Preparar y avanzar
        first_step = task.steps[0] if task.steps else None
        if first_step:
            TaskStateMachine.transition_step(first_step, StepState.PLANNED)
            return await self._prepare_or_advance_step(task, first_step)

        TaskManager.save_task(task)
        return True, "Clarificación registrada. Plan reanudado.", task


agent_executor = AgentExecutor()
