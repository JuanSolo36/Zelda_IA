import os
import logging
from typing import Dict, Any, List, Tuple

from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import PathSecurityValidator, SensitiveFileGuard

logger = logging.getLogger(__name__)


class ListFilesTool(BaseTool):
    """Herramienta para listar la estructura de archivos y directorios de un proyecto de forma segura."""

    name = "list_files"
    description = "Lista los archivos y subdirectorios de una ruta autorizada, omitiendo carpetas pesadas de dependencias."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "directory_path": {
                "type": "string",
                "description": "Ruta del directorio a explorar."
            },
            "max_depth": {
                "type": "integer",
                "description": "Profundidad máxima de recursión (por defecto 3).",
                "default": 3
            }
        },
        "required": ["directory_path"]
    }

    IGNORE_DIRS = {
        ".git", "node_modules", "venv", ".venv", "__pycache__",
        ".pytest_cache", "dist", "build", ".idea", ".vscode", "coverage"
    }

    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        dir_path = parameters.get("directory_path", "")
        if not dir_path:
            return False, "Debe especificarse el parámetro 'directory_path'.", {}

        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=dir_path,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not abs_path:
            return False, msg, {}

        return True, "Directorio validado para exploración.", {
            "directory_path": abs_path,
            "max_depth": parameters.get("max_depth", 3)
        }

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        return {
            "summary": f"Explorar archivos en '{os.path.basename(parameters.get('directory_path', ''))}'",
            "directory_path": parameters.get("directory_path", ""),
            "max_depth": parameters.get("max_depth", 3)
        }

    async def execute(self, parameters: Dict[str, Any]) -> ToolExecutionResult:
        from app.tools.permissions import permission_manager

        dir_path = parameters.get("directory_path", "")
        max_depth = parameters.get("max_depth", 3)

        allowed_roots = permission_manager.config.allowed_roots
        is_valid, msg, norm_path = PathSecurityValidator.validate_path(
            raw_path=dir_path,
            allowed_roots=allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not norm_path:
            return ToolExecutionResult(
                success=False,
                error=f"Directorio no autorizado: {msg}"
            )

        entries: List[Dict[str, Any]] = []
        base_depth = norm_path.rstrip(os.sep).count(os.sep)

        try:
            for root, dirs, files in os.walk(norm_path):
                dirs[:] = [d for d in dirs if d not in self.IGNORE_DIRS]

                current_depth = root.count(os.sep) - base_depth
                if current_depth > max_depth:
                    dirs[:] = []
                    continue

                rel_root = os.path.relpath(root, norm_path)
                if rel_root != ".":
                    entries.append({
                        "path": rel_root,
                        "type": "directory",
                        "depth": current_depth
                    })

                for f in sorted(files):
                    file_abs = os.path.join(root, f)
                    if SensitiveFileGuard.is_sensitive(file_abs):
                        continue
                    rel_file = os.path.relpath(file_abs, norm_path)
                    entries.append({
                        "path": rel_file,
                        "type": "file",
                        "size_bytes": os.path.getsize(file_abs) if os.path.exists(file_abs) else 0,
                        "depth": current_depth + 1
                    })

            return ToolExecutionResult(
                success=True,
                data={
                    "directory": norm_path,
                    "total_entries": len(entries),
                    "entries": entries[:200],
                    "source": "untrusted_project_data"
                }
            )
        except Exception as e:
            logger.error(f"Error listando archivos en {norm_path}: {e}")
            return ToolExecutionResult(success=False, error=str(e))
