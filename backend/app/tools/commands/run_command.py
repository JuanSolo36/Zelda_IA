import logging
from typing import Dict, Any, Tuple

from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.commands.types import CommandExecutionRequest
from app.commands.validator import CommandSecurityValidator
from app.commands.registry import command_registry
from app.commands.executor import command_executor

logger = logging.getLogger(__name__)


class RunSafeCommandTool(BaseTool):
    """Herramienta controlada para ejecución de comandos seguros autorizados (Fase 11)."""

    name = "run_safe_command"
    description = "Ejecuta un comando seguro previamente autorizado (ej. pytest, npm test, npm run build) en un directorio validado."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "command_id": {
                "type": "string",
                "description": "Identificador del comando registrado (ej. 'pytest_verbose', 'npm_run_build')."
            },
            "working_directory": {
                "type": "string",
                "description": "Ruta física al directorio del proyecto donde se ejecutará el comando."
            }
        },
        "required": ["command_id", "working_directory"]
    }

    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        command_id = parameters.get("command_id")
        working_directory = parameters.get("working_directory")

        if not command_id or not isinstance(command_id, str):
            return False, "El parámetro 'command_id' es obligatorio.", parameters

        if not working_directory or not isinstance(working_directory, str):
            return False, "El parámetro 'working_directory' es obligatorio.", parameters

        is_valid, msg, definition = CommandSecurityValidator.validate_request(
            command_id=command_id,
            working_directory=working_directory,
            custom_allowed_roots=config.allowed_roots
        )

        if not is_valid or not definition:
            return False, msg, parameters

        sanitized = {
            "command_id": command_id,
            "working_directory": working_directory
        }
        return True, "Parámetros de comando validados con éxito", sanitized

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        command_id = parameters.get("command_id", "")
        working_directory = parameters.get("working_directory", "")
        definition = command_registry.get(command_id)

        title = definition.title if definition else command_id
        fixed_args = definition.fixed_args if definition else []
        timeout = definition.timeout_seconds if definition else 120

        return {
            "summary": f"Ejecutar comando '{title}' en '{working_directory}'",
            "command_id": command_id,
            "title": title,
            "working_directory": working_directory,
            "args": fixed_args,
            "timeout_seconds": timeout,
            "risk_level": definition.risk_level.value if definition else "MEDIUM",
            "requires_confirmation": True
        }

    async def execute(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> ToolExecutionResult:
        command_id = parameters.get("command_id", "")
        working_directory = parameters.get("working_directory", "")

        request = CommandExecutionRequest(
            command_id=command_id,
            working_directory=working_directory
        )

        ok, msg, record = await command_executor.execute_command(
            request=request,
            custom_allowed_roots=config.allowed_roots
        )

        return ToolExecutionResult(
            success=ok,
            message=msg,
            data=record.model_dump()
        )
