import uuid
import datetime
from enum import Enum
from typing import List, Dict, Any, Optional, Set
from pydantic import BaseModel, Field

# Límites de seguridad obligatorios
MAX_OUTPUT_BYTES = 1_000_000  # 1 MB
MAX_OUTPUT_LINES = 5_000
DEFAULT_COMMAND_TIMEOUT_SECONDS = 120
MAX_COMMAND_TIMEOUT_SECONDS = 300


class CommandState(str, Enum):
    """Estados del ciclo de vida interno de un comando (separados del agente)."""
    PENDING = "PENDING"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    CANCELLING = "CANCELLING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"
    CANCELLED = "CANCELLED"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ProjectType(str, Enum):
    PYTHON = "python"
    NODE = "node"
    GENERIC = "generic"


class CommandDefinition(BaseModel):
    """Definición declarativa inmutable de un comando seguro permitido."""
    command_id: str
    title: str
    description: str
    executable_type: str  # "python" | "npm"
    fixed_args: List[str]
    allowed_project_types: List[ProjectType] = [ProjectType.GENERIC]
    timeout_seconds: int = DEFAULT_COMMAND_TIMEOUT_SECONDS
    max_output_bytes: int = MAX_OUTPUT_BYTES
    risk_level: RiskLevel = RiskLevel.MEDIUM
    requires_confirmation: bool = True
    expected_output_artifacts: Optional[List[str]] = None


class CommandOutputChunk(BaseModel):
    """Fragmento de salida streaming stdout/stderr."""
    stream: str  # "stdout" | "stderr"
    text: str
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    line_number: int


class CommandVerificationResult(BaseModel):
    """Resultado de la verificación real del comando."""
    verified: bool = False
    details: str = ""
    exit_code: Optional[int] = None
    passed_tests: Optional[int] = None
    total_tests: Optional[int] = None
    artifacts_found: List[str] = Field(default_factory=list)


class CommandExecutionRecord(BaseModel):
    """Registro completo del ciclo de vida de ejecución de un comando."""
    id: str = Field(default_factory=lambda: f"cmd-{uuid.uuid4().hex[:8]}")
    command_id: str
    working_directory: str
    state: CommandState = CommandState.PENDING
    task_id: Optional[str] = None
    step_id: Optional[str] = None
    pid: Optional[int] = None
    exit_code: Optional[int] = None
    started_at: Optional[datetime.datetime] = None
    completed_at: Optional[datetime.datetime] = None
    duration_ms: Optional[float] = None
    stdout_lines: List[str] = Field(default_factory=list)
    stderr_lines: List[str] = Field(default_factory=list)
    output_truncated: bool = False
    error: Optional[str] = None
    cancelled_by: Optional[str] = None
    verification: Optional[CommandVerificationResult] = None


class CommandExecutionRequest(BaseModel):
    """Solicitud de ejecución de comando."""
    command_id: str
    working_directory: str
    task_id: Optional[str] = None
    step_id: Optional[str] = None
