import os
import subprocess
import logging
from typing import Dict, Any, Tuple
from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import AllowedApplicationsValidator

logger = logging.getLogger(__name__)


class OpenApplicationTool(BaseTool):
    """Herramienta para abrir aplicaciones autorizadas de la whitelist (ej. VS Code)."""

    name = "open_application"
    description = "Abre una aplicación de desarrollo autorizada en el computador (ej. Visual Studio Code)."
    permission_level = PermissionLevel.ACTION_CONFIRMATION
    input_schema = {
        "type": "object",
        "properties": {
            "application": {
                "type": "string",
                "description": "Identificador de la aplicación a abrir (ej. 'vscode')."
            }
        },
        "required": ["application"]
    }

    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        app_id = parameters.get("application", "")
        if not app_id:
            return False, "Debe especificarse el parámetro 'application'.", {}

        is_allowed, friendly_name, exe_path, msg = AllowedApplicationsValidator.resolve_application(app_id)
        if not is_allowed:
            return False, msg, {}

        sanitized = {
            "application": "vscode",
            "app_name": friendly_name,
            "executable_path": exe_path
        }
        return True, f"Aplicación autorizada: {friendly_name}", sanitized

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        app_name = parameters.get("app_name", "Visual Studio Code")
        return {
            "summary": f"Abrir {app_name}",
            "application": app_name,
            "executable": parameters.get("executable_path", ""),
            "action_type": "open_application"
        }

    async def execute(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> ToolExecutionResult:
        # Revalidar antes de ejecutar
        is_valid, msg, sanitized = self.validate(parameters, config)
        if not is_valid:
            return ToolExecutionResult(success=False, error=msg, message=msg)

        exe_path = sanitized["executable_path"]
        app_name = sanitized["app_name"]

        try:
            logger.info(f"Ejecutando de forma segura: '{exe_path}' ({app_name})")

            # Lanzamiento seguro sin shell
            if exe_path.lower().endswith(".cmd") or exe_path.lower().endswith(".bat"):
                subprocess.Popen([exe_path], shell=False, creationflags=0x08000000)
            else:
                subprocess.Popen([exe_path], shell=False)

            return ToolExecutionResult(
                success=True,
                data={"application": app_name, "executable": exe_path},
                message=f"Se ha abierto {app_name} correctamente."
            )
        except Exception as e:
            err = f"Fallo al abrir {app_name}: {e}"
            logger.error(err)
            return ToolExecutionResult(success=False, error=err, message=err)
