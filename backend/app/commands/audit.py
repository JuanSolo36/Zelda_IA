import datetime
import logging
from typing import List, Dict, Any, Optional
from app.commands.types import CommandExecutionRecord

logger = logging.getLogger(__name__)


class CommandAuditLogger:
    """Registro de auditoría seguro y persistente en memoria para ejecución de comandos."""

    def __init__(self, max_records: int = 200):
        self.max_records = max_records
        self._records: List[Dict[str, Any]] = []

    def log_execution(self, record: CommandExecutionRecord):
        """Registra una ejecución sanitizada de comando en la auditoría."""
        audit_entry = {
            "execution_id": record.id,
            "command_id": record.command_id,
            "task_id": record.task_id,
            "step_id": record.step_id,
            "working_directory": record.working_directory,
            "pid": record.pid,
            "state": record.state.value,
            "exit_code": record.exit_code,
            "duration_ms": record.duration_ms,
            "output_truncated": record.output_truncated,
            "error": record.error,
            "cancelled_by": record.cancelled_by,
            "verified": record.verification.verified if record.verification else None,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
        }

        self._records.insert(0, audit_entry)
        if len(self._records) > self.max_records:
            self._records.pop()

        logger.info(f"Auditoría de comando registrada: [{record.command_id}] ID={record.id} Estado={record.state.value}")

    def get_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self._records[:limit]


command_audit_logger = CommandAuditLogger()
