import uuid
import datetime
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# Límites globales de seguridad para reparaciones
MAX_REPAIR_ITERATIONS = 3
MAX_FILES_PER_REPAIR = 10
MAX_LINES_CHANGED_PER_REPAIR = 500
MAX_REPAIR_DURATION_SECONDS = 300


class ProjectKind(str, Enum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    FULLSTACK = "fullstack"
    LIBRARY = "library"
    UNKNOWN = "unknown"


class ErrorSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    SYNTAX = "syntax"
    TYPE = "type"
    TEST_FAILURE = "test_failure"


class ErrorDetail(BaseModel):
    """Detalle estructurado de un error detectado."""
    file_path: str
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    error_type: str
    message: str
    test_function: Optional[str] = None
    snippet: Optional[str] = None
    severity: ErrorSeverity = ErrorSeverity.ERROR
    source: str = "untrusted_project_data"  # Protección contra prompt injection


class DiagnosticReport(BaseModel):
    """Informe consolidado de diagnóstico del proyecto."""
    id: str = Field(default_factory=lambda: f"diag-{uuid.uuid4().hex[:8]}")
    project_path: str
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    total_errors: int = 0
    total_warnings: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    errors: List[ErrorDetail] = Field(default_factory=list)
    build_ok: bool = True
    tests_ok: bool = True
    summary: str = ""
    source: str = "untrusted_project_data"


class FileChangeProposal(BaseModel):
    """Propuesta granular de modificación de archivo."""
    file_path: str
    operation: str = "replace"  # "replace" | "insert" | "create"
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    reason: str
    proposed_content: str
    confidence: float = 0.9
    diff: Optional[str] = None
    source: str = "untrusted_project_data"


class RepairProposal(BaseModel):
    """Propuesta global de reparación de proyecto."""
    id: str = Field(default_factory=lambda: f"rep-{uuid.uuid4().hex[:8]}")
    diagnostic_id: str
    project_path: str
    summary: str
    file_changes: List[FileChangeProposal] = Field(default_factory=list)
    recommended_tests: List[str] = Field(default_factory=list)
    iteration: int = 1
    max_iterations: int = MAX_REPAIR_ITERATIONS
    created_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class RepairLoopState(BaseModel):
    """Estado del bucle de verificación de reparaciones."""
    iteration: int = 1
    max_iterations: int = MAX_REPAIR_ITERATIONS
    is_active: bool = False
    is_completed: bool = False
    limit_reached: bool = False
    diagnostic_history: List[DiagnosticReport] = Field(default_factory=list)
    proposal_history: List[RepairProposal] = Field(default_factory=list)
    event_logs: List[str] = Field(default_factory=list)


class ProjectInfo(BaseModel):
    """Información analítica del proyecto detectado."""
    project_path: str
    project_name: str
    project_type: ProjectKind = ProjectKind.UNKNOWN
    frameworks: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    directories: Dict[str, str] = Field(default_factory=dict)
    test_frameworks: List[str] = Field(default_factory=list)
    available_scripts: List[str] = Field(default_factory=list)
    total_test_files: int = 0
    has_git: bool = False
    config_files: List[str] = Field(default_factory=list)
