import uuid
import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class TaskState(str, Enum):
    PLANNED = "PLANNED"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    WAITING_FOR_USER = "WAITING_FOR_USER"
    APPROVED = "APPROVED"
    EXECUTING = "EXECUTING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class StepState(str, Enum):
    PLANNED = "PLANNED"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    WAITING_FOR_USER = "WAITING_FOR_USER"
    APPROVED = "APPROVED"
    EXECUTING = "EXECUTING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    SKIPPED = "SKIPPED"
    EXPIRED = "EXPIRED"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class PermissionPolicyType(str, Enum):
    STRICT = "STRICT"
    GROUPED = "GROUPED"
    TRUSTED = "TRUSTED"


# Constantes y límites de seguridad del agente
MAX_STEPS_PER_TASK: int = 10
MAX_TASK_DURATION_SECONDS: int = 300  # 5 minutos
MAX_RETRIES_PER_STEP: int = 1
MAX_CONCURRENT_TASKS: int = 1


class VerificationResult(BaseModel):
    verified: bool
    details: str = ""
    metrics: Dict[str, Any] = Field(default_factory=dict)


class AgentTaskStep(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    step_order: int
    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    reason: str = ""
    risk_level: RiskLevel = RiskLevel.MEDIUM
    requires_confirmation: bool = True
    state: StepState = StepState.PLANNED
    permission_request_id: Optional[str] = None
    param_hash: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    verification_result: Optional[VerificationResult] = None
    error: Optional[str] = None
    started_at: Optional[datetime.datetime] = None
    completed_at: Optional[datetime.datetime] = None


class AgentTask(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str = "default"
    goal: str
    state: TaskState = TaskState.PLANNED
    steps: List[AgentTaskStep] = Field(default_factory=list)
    clarification_prompt: Optional[str] = None
    clarification_options: Optional[List[str]] = None
    created_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    updated_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    completed_at: Optional[datetime.datetime] = None
    error: Optional[str] = None


class StepProposal(BaseModel):
    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    reason: str = ""
    risk_level: RiskLevel = RiskLevel.MEDIUM
    requires_confirmation: bool = True


class TaskPlanProposal(BaseModel):
    goal: str
    steps: List[StepProposal] = Field(default_factory=list)
    requires_user_clarification: bool = False
    clarification_prompt: Optional[str] = None
    clarification_options: Optional[List[str]] = None


class TaskCreateRequest(BaseModel):
    prompt: Optional[str] = None
    plan: Optional[TaskPlanProposal] = None
    conversation_id: Optional[str] = "default"


class TaskUserClarificationResponse(BaseModel):
    choice: str
