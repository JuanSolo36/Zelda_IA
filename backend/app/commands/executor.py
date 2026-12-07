import logging
from typing import Dict, List, Optional, Tuple

from app.commands.types import (
    CommandExecutionRequest,
    CommandExecutionRecord,
    CommandState,
)
from app.commands.validator import CommandSecurityValidator
from app.commands.runner import safe_process_runner
from app.commands.verifier import CommandVerifier
from app.commands.audit import command_audit_logger

logger = logging.getLogger(__name__)


class CommandExecutor:
    """Coordinador central del ciclo de vida de ejecución segura de comandos."""

    def __init__(self):
        self._history: Dict[str, CommandExecutionRecord] = {}

    def get_execution(self, execution_id: str) -> Optional[CommandExecutionRecord]:
        return self._history.get(execution_id)

    def list_executions(self, limit: int = 50) -> List[CommandExecutionRecord]:
        return list(self._history.values())[-limit:][::-1]

    def get_active_execution(self) -> Optional[CommandExecutionRecord]:
        if safe_process_runner.is_running:
            return safe_process_runner.get_current_record()
        return None

    async def execute_command(
        self,
        request: CommandExecutionRequest,
        custom_allowed_roots: Optional[List[str]] = None
    ) -> Tuple[bool, str, CommandExecutionRecord]:
        """Valida, ejecuta y verifica un comando seguro de manera controlada."""
        # 1. Validación rigurosa de seguridad
        is_valid, val_msg, definition = CommandSecurityValidator.validate_request(
            command_id=request.command_id,
            working_directory=request.working_directory,
            custom_allowed_roots=custom_allowed_roots
        )

        record = CommandExecutionRecord(
            command_id=request.command_id,
            working_directory=request.working_directory,
            task_id=request.task_id,
            step_id=request.step_id,
            state=CommandState.PENDING
        )
        self._history[record.id] = record

        if not is_valid or not definition:
            record.state = CommandState.FAILED
            record.error = val_msg
            command_audit_logger.log_execution(record)
            return False, val_msg, record

        # 2. Ejecución aislada en runner
        try:
            executed_record = await safe_process_runner.execute(
                record=record,
                definition=definition
            )
            self._history[executed_record.id] = executed_record

            # 3. Verificación real de resultados
            verif_result = CommandVerifier.verify(executed_record, definition)
            executed_record.verification = verif_result

            # 4. Registro en auditoría
            command_audit_logger.log_execution(executed_record)

            if executed_record.state == CommandState.COMPLETED and verif_result.verified:
                return True, verif_result.details or "Comando ejecutado y verificado con éxito.", executed_record
            elif executed_record.state == CommandState.CANCELLED:
                return False, "Comando cancelado por el usuario.", executed_record
            elif executed_record.state == CommandState.TIMEOUT:
                return False, executed_record.error or "Comando excedió el tiempo límite.", executed_record
            else:
                return False, executed_record.error or verif_result.details or "Comando falló.", executed_record

        except Exception as e:
            logger.error(f"Error inesperado en CommandExecutor: {e}")
            record.state = CommandState.FAILED
            record.error = str(e)
            command_audit_logger.log_execution(record)
            return False, str(e), record

    async def cancel_active(self, cancelled_by: str = "user") -> Tuple[bool, str]:
        """Detiene de inmediato cualquier proceso en ejecución y subprocesos hijos."""
        if not safe_process_runner.is_running:
            return False, "No hay ningún comando en ejecución activa actualmente."

        success = await safe_process_runner.cancel(cancelled_by=cancelled_by)
        if success:
            return True, "Proceso detenido con éxito."
        return False, "No se pudo detener el proceso activo."


command_executor = CommandExecutor()
