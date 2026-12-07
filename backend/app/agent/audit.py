import datetime
import logging
from collections import deque
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class AgentAuditRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(datetime.datetime.now(datetime.timezone.utc).timestamp()))
    task_id: str
    step_id: Optional[str] = None
    event_type: str
    summary: str
    sanitized_payload: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))


class AgentAuditLogger:
    """Registrador de auditoría para el ciclo de vida de tareas y pasos del Agente."""

    def __init__(self, maxlen: int = 200):
        self._records: deque = deque(maxlen=maxlen)

    def _sanitize(self, data: Dict[str, Any]) -> Dict[str, Any]:
        sanitized = {}
        for k, v in data.items():
            if k == "content" and isinstance(v, str):
                sanitized[k] = f"[Texto de {len(v)} caracteres]"
            elif k in ["password", "secret", "token", "key", "api_key"]:
                sanitized[k] = "******"
            elif isinstance(v, dict):
                sanitized[k] = self._sanitize(v)
            else:
                sanitized[k] = v
        return sanitized

    def log(
        self,
        task_id: str,
        event_type: str,
        summary: str,
        step_id: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None
    ):
        record = AgentAuditRecord(
            task_id=task_id,
            step_id=step_id,
            event_type=event_type,
            summary=summary,
            sanitized_payload=self._sanitize(payload or {})
        )
        self._records.append(record)
        logger.info(f"Auditoría Agente [{task_id[:8]}]: [{event_type}] {summary}")

    def get_task_audit(self, task_id: str) -> List[AgentAuditRecord]:
        return [r for r in self._records if r.task_id == task_id]

    def get_all_audit(self, limit: int = 50) -> List[AgentAuditRecord]:
        return list(self._records)[-limit:]


agent_audit_logger = AgentAuditLogger()
