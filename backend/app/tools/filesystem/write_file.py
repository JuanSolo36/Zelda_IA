import os
import logging
from typing import Dict, Any, Tuple
from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import PathSecurityValidator
from app.tools.diff import FileDiffService

logger = logging.getLogger(__name__)


class WriteFileTool(BaseTool):
    """Herramienta para modificar o crear archivos de texto y código con confirmación crítica y previsualización de diff."""

    name = "write_file"
    description = "Modifica o crea un archivo de texto/código dentro de las carpetas autorizadas mostrando un diff previo."
    permission_level = PermissionLevel.CRITICAL_CONFIRMATION
    input_schema = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Ruta del archivo a escribir o modificar."
            },
            "content": {
                "type": "string",
                "description": "Nuevo contenido completo para el archivo."
            }
        },
        "required": ["path", "content"]
    }

    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        raw_path = parameters.get("path", "")
        content = parameters.get("content", None)

        if not raw_path:
            return False, "Debe especificarse el parámetro 'path'.", {}
        if content is None:
            return False, "Debe especificarse el parámetro 'content'.", {}

        # Validar tamaño del contenido propuesto
        content_bytes = len(content.encode("utf-8"))
        if content_bytes > config.max_file_size_bytes:
            return False, f"El contenido excede el tamaño máximo permitido ({config.max_file_size_bytes} bytes).", {}

        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=raw_path,
            allowed_roots=config.allowed_roots,
            check_exists=False,  # Puede crearse o sobreescribirse
            is_directory=False,
            allowed_extensions=config.allowed_write_extensions,
            max_file_size_bytes=config.max_file_size_bytes
        )

        if not is_valid:
            return False, msg, {}

        # Si el directorio padre no existe, validar que el padre esté dentro de los roots
        parent_dir = os.path.dirname(abs_path)
        if not os.path.exists(parent_dir):
            return False, f"El directorio contenedor no existe: '{parent_dir}'", {}

        sanitized = {
            "path": abs_path,
            "filename": os.path.basename(abs_path),
            "content": content,
            "size_bytes": content_bytes
        }
        return True, "Parámetros de escritura validados correctamente.", sanitized

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        path = parameters.get("path", "")
        new_content = parameters.get("content", "")
        filename = os.path.basename(path) if path else "archivo"

        # Leer contenido previo si existe
        old_content = ""
        if os.path.exists(path) and os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    old_content = f.read()
            except Exception:
                old_content = "[No se pudo leer contenido anterior]"

        diff_text = FileDiffService.generate_unified_diff(path, old_content, new_content)

        return {
            "summary": f"Modificar archivo: {filename}",
            "path": path,
            "filename": filename,
            "diff": diff_text,
            "new_size_bytes": len(new_content.encode("utf-8")),
            "action_type": "write_file"
        }

    async def execute(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> ToolExecutionResult:
        # Revalidación crítica estricta antes de escribir
        is_valid, msg, sanitized = self.validate(parameters, config)
        if not is_valid:
            return ToolExecutionResult(success=False, error=msg, message=msg)

        file_path = sanitized["path"]
        content = sanitized["content"]

        try:
            logger.info(f"Escribiendo de forma segura en archivo: '{file_path}' ({len(content)} chars)")
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            lines_count = len(content.splitlines())
            return ToolExecutionResult(
                success=True,
                data={
                    "path": file_path,
                    "filename": sanitized["filename"],
                    "bytes_written": len(content.encode("utf-8")),
                    "lines_written": lines_count
                },
                message=f"Se ha modificado el archivo '{sanitized['filename']}' ({lines_count} líneas guardadas)."
            )
        except Exception as e:
            err = f"Error al escribir en el archivo '{file_path}': {e}"
            logger.error(err)
            return ToolExecutionResult(success=False, error=err, message=err)
