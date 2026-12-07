import datetime
import logging
from typing import Tuple, Optional, Dict, Any

from app.tools.schemas import (
    ToolRequest,
    ToolRequestStatus,
    ToolExecutionResult,
)
from app.tools.registry import tool_registry
from app.tools.permissions import permission_manager
from app.tools.audit import tool_audit_logger

logger = logging.getLogger(__name__)


class ToolExecutor:
    """Ejecutor seguro de acciones autorizadas por el usuario."""

    @staticmethod
    async def execute_approved_request(
        request_id: str
    ) -> Tuple[bool, str, Optional[ToolRequest], Optional[ToolExecutionResult]]:
        # 1. Recuperar solicitud y comprobar expiración
        req = permission_manager.get_request(request_id)
        if not req:
            return False, "Solicitud de herramienta no encontrada.", None, None

        # 2. Comprobar que esté pendiente
        if req.status != ToolRequestStatus.PENDING:
            return False, f"La solicitud no puede ejecutarse porque su estado actual es '{req.status.value}'.", req, None

        # 3. Comprobar kill switch de emergencia
        if not permission_manager.config.tools_enabled:
            req.status = ToolRequestStatus.FAILED
            req.error_message = "El sistema de herramientas está desactivado (TOOLS_DISABLED)."
            tool_audit_logger.log_event(req, ToolRequestStatus.FAILED, error=req.error_message)
            return False, req.error_message, req, None

        # 4. Obtener herramienta
        tool = tool_registry.get_tool(req.tool_name)
        if not tool:
            req.status = ToolRequestStatus.FAILED
            req.error_message = f"Herramienta '{req.tool_name}' no encontrada en el registro."
            tool_audit_logger.log_event(req, ToolRequestStatus.FAILED, error=req.error_message)
            return False, req.error_message, req, None

        # 5. Marcar como aprobada e iniciar ejecución
        req.status = ToolRequestStatus.APPROVED
        tool_audit_logger.log_event(req, ToolRequestStatus.APPROVED, "Solicitud aprobada por el usuario. Iniciando ejecución...")

        try:
            logger.info(f"Ejecutando herramienta '{req.tool_name}' para solicitud {req.request_id[:8]}...")
            result = await tool.execute(req.parameters, permission_manager.config)

            req.executed_at = datetime.datetime.now(datetime.timezone.utc)

            if result.success:
                req.status = ToolRequestStatus.EXECUTED
                req.result_data = result.data
                tool_audit_logger.log_event(req, ToolRequestStatus.EXECUTED, result_summary=result.message)
                return True, result.message, req, result
            else:
                req.status = ToolRequestStatus.FAILED
                req.error_message = result.error or result.message
                tool_audit_logger.log_event(req, ToolRequestStatus.FAILED, error=req.error_message)
                return False, req.error_message, req, result

        except Exception as e:
            req.status = ToolRequestStatus.FAILED
            req.error_message = f"Excepción durante la ejecución: {e}"
            tool_audit_logger.log_event(req, ToolRequestStatus.FAILED, error=req.error_message)
            logger.error(f"Fallo crítico al ejecutar herramienta '{req.tool_name}': {e}")
            return False, req.error_message, req, ToolExecutionResult(success=False, error=str(e), message=str(e))


tool_executor = ToolExecutor()
