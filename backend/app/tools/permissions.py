import time
import datetime
import logging
from typing import Dict, List, Optional, Tuple, Any

from app.tools.schemas import (
    ToolRequest,
    ToolRequestStatus,
    PermissionLevel,
    ToolConfig,
)
from app.tools.registry import tool_registry
from app.tools.audit import tool_audit_logger

logger = logging.getLogger(__name__)


class PermissionManager:
    """Gestor de ciclo de vida de permisos y solicitudes de herramientas para Zelda."""

    def __init__(self, config: Optional[ToolConfig] = None):
        self.config = config or ToolConfig()
        self._requests: Dict[str, ToolRequest] = {}

    def update_config(
        self,
        tools_enabled: Optional[bool] = None,
        request_ttl_seconds: Optional[int] = None,
        allowed_roots: Optional[List[str]] = None,
        max_file_size_bytes: Optional[int] = None,
        allowed_read_extensions: Optional[List[str]] = None,
        allowed_write_extensions: Optional[List[str]] = None
    ) -> ToolConfig:
        if tools_enabled is not None:
            self.config.tools_enabled = tools_enabled
        if request_ttl_seconds is not None:
            self.config.request_ttl_seconds = request_ttl_seconds
        if allowed_roots is not None:
            self.config.allowed_roots = allowed_roots
        if max_file_size_bytes is not None:
            self.config.max_file_size_bytes = max_file_size_bytes
        if allowed_read_extensions is not None:
            self.config.allowed_read_extensions = allowed_read_extensions
        if allowed_write_extensions is not None:
            self.config.allowed_write_extensions = allowed_write_extensions

        logger.info(f"Configuración de herramientas actualizada: enabled={self.config.tools_enabled}, ttl={self.config.request_ttl_seconds}s")
        return self.config

    def _check_expiration(self, req: ToolRequest) -> ToolRequest:
        now = datetime.datetime.now(datetime.timezone.utc)
        if req.status == ToolRequestStatus.PENDING and now > req.expires_at:
            req.status = ToolRequestStatus.EXPIRED
            tool_audit_logger.log_event(req, ToolRequestStatus.EXPIRED, "Solicitud expiró automáticamente por TTL.")
        return req

    def create_request(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        reason: str = ""
    ) -> Tuple[bool, str, Optional[ToolRequest]]:
        """
        Crea y valida una nueva solicitud de ejecución de herramienta.
        """
        # 1. Comprobar kill switch de emergencia
        if not self.config.tools_enabled:
            return False, "El sistema de herramientas está desactivado por seguridad (TOOLS_DISABLED).", None

        # 2. Comprobar que la herramienta exista
        tool = tool_registry.get_tool(tool_name)
        if not tool:
            return False, f"La herramienta '{tool_name}' no existe o no está registrada.", None

        # 3. Validar parámetros según las reglas de seguridad de la herramienta
        is_valid, msg, sanitized_params = tool.validate(parameters, self.config)
        if not is_valid:
            return False, f"Validación de seguridad rechazada: {msg}", None

        # 4. Generar previsualización
        preview_data = tool.preview(sanitized_params, self.config)
        summary = preview_data.get("summary", f"Ejecutar {tool_name}")
        diff_text = preview_data.get("diff", None)

        now = datetime.datetime.now(datetime.timezone.utc)
        expires_at = now + datetime.timedelta(seconds=self.config.request_ttl_seconds)

        req = ToolRequest(
            tool_name=tool_name,
            parameters=sanitized_params,
            permission_level=tool.permission_level,
            reason=reason or f"El usuario solicitó {summary.lower()}",
            summary=summary,
            diff_preview=diff_text,
            created_at=now,
            expires_at=expires_at,
            status=ToolRequestStatus.PENDING
        )

        self._requests[req.request_id] = req
        tool_audit_logger.log_event(req, ToolRequestStatus.PENDING, f"Solicitud creada: {summary}")

        return True, "Solicitud de herramienta creada y pendiente de confirmación del usuario.", req

    def get_request(self, request_id: str) -> Optional[ToolRequest]:
        req = self._requests.get(request_id)
        if req:
            return self._check_expiration(req)
        return None

    def list_pending_requests(self) -> List[ToolRequest]:
        now = datetime.datetime.now(datetime.timezone.utc)
        pending = []
        for req in self._requests.values():
            self._check_expiration(req)
            if req.status == ToolRequestStatus.PENDING:
                pending.append(req)
        return pending

    def list_all_requests(self, limit: int = 50) -> List[ToolRequest]:
        all_reqs = list(self._requests.values())
        for req in all_reqs:
            self._check_expiration(req)
        return sorted(all_reqs, key=lambda x: x.created_at, reverse=True)[:limit]

    def reject_request(self, request_id: str) -> Tuple[bool, str, Optional[ToolRequest]]:
        req = self.get_request(request_id)
        if not req:
            return False, "Solicitud no encontrada.", None

        if req.status != ToolRequestStatus.PENDING:
            return False, f"La solicitud no está pendiente (estado={req.status.value}).", req

        req.status = ToolRequestStatus.REJECTED
        tool_audit_logger.log_event(req, ToolRequestStatus.REJECTED, "El usuario rechazó la ejecución de la herramienta.")
        return True, "Solicitud rechazada por el usuario.", req

    def cancel_request(self, request_id: str) -> Tuple[bool, str, Optional[ToolRequest]]:
        req = self.get_request(request_id)
        if not req:
            return False, "Solicitud no encontrada.", None

        if req.status != ToolRequestStatus.PENDING:
            return False, f"La solicitud no puede cancelarse (estado={req.status.value}).", req

        req.status = ToolRequestStatus.CANCELLED
        tool_audit_logger.log_event(req, ToolRequestStatus.CANCELLED, "Solicitud cancelada.")
        return True, "Solicitud cancelada.", req


permission_manager = PermissionManager()
