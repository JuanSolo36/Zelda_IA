import json
import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.models.agent import AgentTaskModel, AgentTaskStepModel
from app.agent.types import AgentTask, AgentTaskStep, TaskState, StepState, RiskLevel, VerificationResult

logger = logging.getLogger(__name__)


class TaskManager:
    """Servicio de persistencia y gestión de tareas y pasos en base de datos."""

    @staticmethod
    def save_task(task: AgentTask) -> AgentTask:
        """Guarda o actualiza una tarea y sus pasos en la base de datos."""
        with SessionLocal() as db:
            # 1. Tarea
            task_model = db.query(AgentTaskModel).filter(AgentTaskModel.id == task.id).first()
            if not task_model:
                task_model = AgentTaskModel(
                    id=task.id,
                    conversation_id=task.conversation_id,
                    goal=task.goal,
                    state=task.state.value,
                    error=task.error,
                    created_at=task.created_at,
                    updated_at=task.updated_at,
                    completed_at=task.completed_at
                )
                db.add(task_model)
            else:
                task_model.state = task.state.value
                task_model.error = task.error
                task_model.updated_at = task.updated_at
                task_model.completed_at = task.completed_at

            # 2. Pasos
            for step in task.steps:
                step_model = db.query(AgentTaskStepModel).filter(AgentTaskStepModel.id == step.id).first()
                params_json = json.dumps(step.parameters)
                res_json = json.dumps(step.result) if step.result else None
                verif_json = json.dumps(step.verification_result.model_dump()) if step.verification_result else None

                if not step_model:
                    step_model = AgentTaskStepModel(
                        id=step.id,
                        task_id=task.id,
                        step_order=step.step_order,
                        tool_name=step.tool_name,
                        parameters=params_json,
                        reason=step.reason,
                        state=step.state.value,
                        permission_request_id=step.permission_request_id,
                        param_hash=step.param_hash,
                        result=res_json,
                        verification_result=verif_json,
                        error=step.error,
                        started_at=step.started_at,
                        completed_at=step.completed_at
                    )
                    db.add(step_model)
                else:
                    step_model.state = step.state.value
                    step_model.permission_request_id = step.permission_request_id
                    step_model.param_hash = step.param_hash
                    step_model.result = res_json
                    step_model.verification_result = verif_json
                    step_model.error = step.error
                    step_model.started_at = step.started_at
                    step_model.completed_at = step.completed_at

            db.commit()
            return task

    @staticmethod
    def get_task(task_id: str) -> Optional[AgentTask]:
        """Obtiene una tarea completa con sus pasos desde la base de datos."""
        with SessionLocal() as db:
            task_model = db.query(AgentTaskModel).filter(AgentTaskModel.id == task_id).first()
            if not task_model:
                return None

            step_models = (
                db.query(AgentTaskStepModel)
                .filter(AgentTaskStepModel.task_id == task_id)
                .order_by(AgentTaskStepModel.step_order.asc())
                .all()
            )

            steps = []
            for sm in step_models:
                params = json.loads(sm.parameters) if sm.parameters else {}
                res = json.loads(sm.result) if sm.result else None
                verif = None
                if sm.verification_result:
                    v_dict = json.loads(sm.verification_result)
                    verif = VerificationResult(**v_dict)

                steps.append(
                    AgentTaskStep(
                        id=sm.id,
                        task_id=sm.task_id,
                        step_order=sm.step_order,
                        tool_name=sm.tool_name,
                        parameters=params,
                        reason=sm.reason or "",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True,
                        state=StepState(sm.state),
                        permission_request_id=sm.permission_request_id,
                        param_hash=sm.param_hash,
                        result=res,
                        verification_result=verif,
                        error=sm.error,
                        started_at=sm.started_at,
                        completed_at=sm.completed_at
                    )
                )

            return AgentTask(
                id=task_model.id,
                conversation_id=task_model.conversation_id,
                goal=task_model.goal,
                state=TaskState(task_model.state),
                steps=steps,
                created_at=task_model.created_at,
                updated_at=task_model.updated_at,
                completed_at=task_model.completed_at,
                error=task_model.error
            )

    @staticmethod
    def list_tasks(limit: int = 50) -> List[AgentTask]:
        with SessionLocal() as db:
            task_models = (
                db.query(AgentTaskModel)
                .order_by(AgentTaskModel.created_at.desc())
                .limit(limit)
                .all()
            )
            tasks = []
            for tm in task_models:
                task = TaskManager.get_task(tm.id)
                if task:
                    tasks.append(task)
            return tasks
