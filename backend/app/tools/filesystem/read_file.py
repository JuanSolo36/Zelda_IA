import os
import logging
from typing import Dict, Any, Tuple
from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import PathSecurityValidator

logger = logging.getLogger(__name__)


class ReadFileTool(BaseTool):
    """Herramienta para leer archivos de texto y código fuente de manera segura."""

    name = "read_file"
    description = "Lee el contenido de un archivo de texto o código dentro de las carpetas autorizadas."
    permission_level = PermissionLevel.READ_CONFIRMATION
    input_schema = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Ruta del archivo a leer."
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
            is_directory=False,
            allowed_extensions=config.allowed_read_extensions,
            max_file_size_bytes=config.max_file_size_bytes
        )

        if not is_valid:
            return False, msg, {}

        file_size = os.path.getsize(abs_path)
        _, ext = os.path.splitext(abs_path)

        sanitized = {
            "path": abs_path,
            "filename": os.path.basename(abs_path),
            "size_bytes": file_size,
            "extension": ext
        }
        return True, "Archivo validado y apto para lectura.", sanitized

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        path = parameters.get("path", "")
        filename = os.path.basename(path) if path else "archivo"
        size = parameters.get("size_bytes", 0)
        return {
            "summary": f"Leer archivo: {filename}",
            "path": path,
            "filename": filename,
            "size_bytes": size,
            "action_type": "read_file"
        }

    async def execute(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> ToolExecutionResult:
        # Revalidación previa a la ejecución
        is_valid, msg, sanitized = self.validate(parameters, config)
        if not is_valid:
            return ToolExecutionResult(success=False, error=msg, message=msg)

        file_path = sanitized["path"]

        try:
            logger.info(f"Leyendo archivo de forma segura: '{file_path}'")
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

            lines = content.splitlines()
            return ToolExecutionResult(
                success=True,
                data={
                    "path": file_path,
                    "filename": sanitized["filename"],
                    "content": content,
                    "line_count": len(lines),
                    "size_bytes": len(content.encode("utf-8"))
                },
                message=f"Se ha leído el archivo '{sanitized['filename']}' ({len(lines)} líneas)."
            )
        except Exception as e:
            err = f"Error al leer el archivo '{file_path}': {e}"
            logger.error(err)
            return ToolExecutionResult(success=False, error=err, message=err)
