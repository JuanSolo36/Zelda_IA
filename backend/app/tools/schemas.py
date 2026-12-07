import uuid
import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class PermissionLevel(str, Enum):
    READ_CONFIRMATION = "read_confirmation"          # Confirmación para lectura de archivos
    ACTION_CONFIRMATION = "action_confirmation"      # Confirmación para abrir apps/carpetas
    CRITICAL_CONFIRMATION = "critical_confirmation"  # Confirmación crítica obligatoria para modificar archivos


class ToolRequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    EXECUTED = "executed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ToolRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    permission_level: PermissionLevel
    reason: str = ""
    summary: str = ""
    diff_preview: Optional[str] = None
    created_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    expires_at: datetime.datetime
    status: ToolRequestStatus = ToolRequestStatus.PENDING
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    executed_at: Optional[datetime.datetime] = None


class ToolExecutionResult(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    message: str = ""


class PlanToolIntent(BaseModel):
    requires_tool: bool = False
    tool_name: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    reason: Optional[str] = None


class ToolConfig(BaseModel):
    tools_enabled: bool = True
    request_ttl_seconds: int = 60
    max_file_size_bytes: int = 2 * 1024 * 1024  # 2 MB
    allowed_roots: List[str] = [
        r"C:\Users\JUANB\Desktop",
        r"C:\Users\JUANB\Documents",
        r"C:\Users\JUANB\Projects",
        r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda",
    ]
    allowed_read_extensions: List[str] = [
        ".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".json",
        ".html", ".css", ".sql", ".yaml", ".yml", ".php", ".java",
        ".c", ".cpp", ".rs", ".go"
    ]
    allowed_write_extensions: List[str] = [
        ".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".json",
        ".html", ".css", ".sql", ".yaml", ".yml"
    ]
    sensitive_filenames: List[str] = [
        ".env", ".env.local", ".env.production", ".env.development",
        "id_rsa", "id_rsa.pub", "id_ed25519", "credentials.json",
        "secrets.json", "private.key", "server.key"
    ]


class ToolAuditEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request_id: str
    tool_name: str
    permission_level: PermissionLevel
    sanitized_parameters: Dict[str, Any]
    status: ToolRequestStatus
    created_at: str
    approved_at: Optional[str] = None
    executed_at: Optional[str] = None
    result_summary: str = ""
    error: Optional[str] = None
