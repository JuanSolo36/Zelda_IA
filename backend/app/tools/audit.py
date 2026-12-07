import datetime
import logging
from collections import deque
from typing import List, Dict, Any, Optional
from app.tools.schemas import ToolAuditEntry, ToolRequest, ToolExecutionResult, ToolRequestStatus

logger = logging.getLogger(__name__)


class ToolAuditLogger:
    """Registrador de auditoría de seguridad para solicitudes y ejecuciones de herramientas."""

    def __init__(self, maxlen: int = 150):
        self._entries: deque = deque(maxlen=maxlen)

    def _sanitize_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        sanitized = {}
        for k, v in params.items():
            if k == "content" and isinstance(v, str):
                # No registrar todo el contenido del archivo en logs de auditoría
                sanitized[k] = f"[Contenido de texto de {len(v)} caracteres]"
            elif k in ["password", "secret", "token", "key"]:
                sanitized[k] = "******"
            else:
                sanitized[k] = v
        return sanitized

    def log_event(
        self,
        request: ToolRequest,
        status: ToolRequestStatus,
        result_summary: str = "",
        error: Optional[str] = None
    ):
        now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        approved_at_str = (
            request.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            if status in [ToolRequestStatus.APPROVED, ToolRequestStatus.EXECUTED]
            else None
        )
        executed_at_str = (
            request.executed_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            if request.executed_at
            else (now_str if status == ToolRequestStatus.EXECUTED else None)
        )

        entry = ToolAuditEntry(
            request_id=request.request_id,
            tool_name=request.tool_name,
            permission_level=request.permission_level,
            sanitized_parameters=self._sanitize_params(request.parameters),
            status=status,
            created_at=request.created_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
            approved_at=approved_at_str,
            executed_at=executed_at_str,
            result_summary=result_summary or request.summary,
            error=error or request.error_message
        )

        self._entries.append(entry)
        logger.info(f"Auditoría de Herramientas: [{status.value.upper()}] Tool='{request.tool_name}' ID='{request.request_id[:8]}'")

    def get_logs(self, limit: int = 50) -> List[ToolAuditEntry]:
        return list(self._entries)[-limit:]


tool_audit_logger = ToolAuditLogger()
