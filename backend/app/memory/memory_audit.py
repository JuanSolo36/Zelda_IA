import os
import re
import json
import logging
from typing import List, Optional
from app.memory.types import MemoryAuditAction, MemoryAuditEntry

logger = logging.getLogger(__name__)


class MemoryAuditLogger:
    """Registrador de auditoría para todas las operaciones y ciclo de vida de la memoria."""

    SECRET_PATTERNS = [
        re.compile(r"(?:api[_-]?key|secret|password|token|bearer)\s*[:=]\s*['\"]?([^\s'\"]+)['\"]?", re.IGNORECASE),
        re.compile(r"(ghp_[a-zA-Z0-9]{36}|sk-[a-zA-Z0-9]{48})", re.IGNORECASE)
    ]

    def __init__(self, audit_file: str = "data/memory_audit.json", max_entries: int = 500):
        self.audit_file = audit_file
        self.max_entries = max_entries
        self._entries: List[MemoryAuditEntry] = []
        self._load_from_disk()

    def _sanitize(self, text: str) -> str:
        if not text:
            return ""
        sanitized = text
        for pattern in self.SECRET_PATTERNS:
            sanitized = pattern.sub("[REDACTED_SECRET]", sanitized)
        return sanitized

    def _load_from_disk(self) -> None:
        if os.path.exists(self.audit_file):
            try:
                with open(self.audit_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._entries = [MemoryAuditEntry(**item) for item in data]
            except Exception as e:
                logger.warning(f"No se pudo cargar el archivo de auditoría de memoria: {e}")
                self._entries = []

    def _save_to_disk(self) -> None:
        try:
            os.makedirs(os.path.dirname(self.audit_file), exist_ok=True)
            with open(self.audit_file, "w", encoding="utf-8") as f:
                json.dump([e.model_dump(mode="json") for e in self._entries[-self.max_entries:]], f, indent=2)
        except Exception as e:
            logger.warning(f"No se pudo guardar la auditoría de memoria en disco: {e}")

    def log(
        self,
        action: MemoryAuditAction,
        memory_id: Optional[str] = None,
        memory_type: Optional[str] = None,
        details: str = ""
    ) -> MemoryAuditEntry:
        clean_details = self._sanitize(details)
        entry = MemoryAuditEntry(
            action=action,
            memory_id=memory_id,
            memory_type=memory_type,
            details=clean_details
        )
        self._entries.append(entry)
        if len(self._entries) > self.max_entries:
            self._entries = self._entries[-self.max_entries:]

        self._save_to_disk()
        logger.info(f"[MemoryAudit] {action.value} | ID: {memory_id} | Type: {memory_type} | {clean_details}")
        return entry

    def get_history(
        self,
        limit: int = 50,
        action: Optional[MemoryAuditAction] = None
    ) -> List[MemoryAuditEntry]:
        entries = self._entries
        if action:
            entries = [e for e in entries if e.action == action]
        return sorted(entries, key=lambda x: x.timestamp, reverse=True)[:limit]


memory_audit_logger = MemoryAuditLogger()
