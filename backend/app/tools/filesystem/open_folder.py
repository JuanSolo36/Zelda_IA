import os
import subprocess
import logging
from typing import Dict, Any, Tuple
from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import PathSecurityValidator

logger = logging.getLogger(__name__)


class OpenFolderTool(BaseTool):
    """Herramienta para abrir una carpeta del computador en el Explorador de Windows."""

    name = "open_folder"
    description = "Abre una carpeta autorizada en el Explorador de Windows."
    permission_level = PermissionLevel.ACTION_CONFIRMATION
    input_schema = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Ruta de la carpeta a abrir en el Explorador."
            }
        },
        "required": ["path"]
    }

    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        raw_path = parameters.get("path", "")
        if not raw_path:
            return False, "Debe especificarse el parámetro 'path'.", {}

        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=raw_path,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=True
        )

        if not is_valid:
            return False, msg, {}

        sanitized = {
            "path": abs_path,
            "folder_name": os.path.basename(abs_path) or abs_path
        }
        return True, "Ruta de carpeta validada correctamente.", sanitized

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        path = parameters.get("path", "")
        return {
            "summary": f"Abrir carpeta: {path}",
            "path": path,
            "folder_name": os.path.basename(path) or path,
            "action_type": "open_folder"
        }

    async def execute(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> ToolExecutionResult:
        # Revalidar inmediatamente antes de ejecutar
        is_valid, msg, sanitized = self.validate(parameters, config)
        if not is_valid:
            return ToolExecutionResult(success=False, error=msg, message=msg)

        folder_path = sanitized["path"]

        try:
            logger.info(f"Abriendo carpeta en explorador: '{folder_path}'")
            subprocess.Popen(["explorer.exe", folder_path], shell=False)

            return ToolExecutionResult(
                success=True,
                data={"path": folder_path},
                message=f"Se ha abierto la carpeta '{folder_path}' en el Explorador de Windows."
            )
        except Exception as e:
            err = f"Fallo al abrir la carpeta: {e}"
            logger.error(err)
            return ToolExecutionResult(success=False, error=err, message=err)
