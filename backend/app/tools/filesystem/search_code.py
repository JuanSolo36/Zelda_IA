import os
import re
import logging
from typing import Dict, Any, List, Tuple

from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import PathSecurityValidator, SensitiveFileGuard

logger = logging.getLogger(__name__)


class SearchCodeTool(BaseTool):
    """Herramienta para buscar referencias, funciones o texto en el código de un proyecto."""

    name = "search_code"
    description = "Busca texto o patrones en los archivos de código del proyecto sin ejecutar comandos externos."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Texto o símbolo a buscar en los archivos (ej. 'UserService')."
            },
            "project_path": {
                "type": "string",
                "description": "Ruta raíz del proyecto en la que buscar."
            },
            "is_regex": {
                "type": "boolean",
                "description": "Indica si la consulta es una expresión regular (por defecto False).",
                "default": False
            }
        },
        "required": ["query", "project_path"]
    }

    ALLOWED_EXTENSIONS = {
        ".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".html",
        ".css", ".md", ".toml", ".yaml", ".yml", ".sql", ".sh", ".env.example"
    }

    IGNORE_DIRS = {
        ".git", "node_modules", "venv", ".venv", "__pycache__",
        ".pytest_cache", "dist", "build", ".idea", ".vscode"
    }

    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        query = parameters.get("query", "").strip()
        project_path = parameters.get("project_path", "")
        if not query:
            return False, "Debe especificarse el parámetro 'query'.", {}
        if not project_path:
            return False, "Debe especificarse el parámetro 'project_path'.", {}

        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=project_path,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not abs_path:
            return False, msg, {}

        return True, "Parámetros de búsqueda validados.", {
            "query": query,
            "project_path": abs_path,
            "is_regex": parameters.get("is_regex", False)
        }

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        return {
            "summary": f"Buscar '{parameters.get('query', '')}' en '{os.path.basename(parameters.get('project_path', ''))}'",
            "query": parameters.get("query", ""),
            "project_path": parameters.get("project_path", ""),
            "is_regex": parameters.get("is_regex", False)
        }

    async def execute(self, parameters: Dict[str, Any]) -> ToolExecutionResult:
        from app.tools.permissions import permission_manager

        query = parameters.get("query", "").strip()
        project_path = parameters.get("project_path", "")
        is_regex = parameters.get("is_regex", False)

        if not query:
            return ToolExecutionResult(success=False, error="La consulta de búsqueda no puede estar vacía.")

        allowed_roots = permission_manager.config.allowed_roots
        is_valid, msg, norm_path = PathSecurityValidator.validate_path(
            raw_path=project_path,
            allowed_roots=allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not norm_path:
            return ToolExecutionResult(success=False, error=f"Ruta no autorizada: {msg}")

        pattern = None
        if is_regex:
            try:
                pattern = re.compile(query, re.IGNORECASE)
            except Exception as ex:
                return ToolExecutionResult(success=False, error=f"Expresión regular inválida: {ex}")

        matches: List[Dict[str, Any]] = []
        files_searched = 0
        max_matches = 50

        try:
            for root, dirs, files in os.walk(norm_path):
                dirs[:] = [d for d in dirs if d not in self.IGNORE_DIRS]

                for file_name in files:
                    _, ext = os.path.splitext(file_name)
                    if ext.lower() not in self.ALLOWED_EXTENSIONS:
                        continue

                    file_abs = os.path.join(root, file_name)
                    if SensitiveFileGuard.is_sensitive(file_abs):
                        continue

                    files_searched += 1
                    try:
                        with open(file_abs, "r", encoding="utf-8", errors="ignore") as f:
                            for line_idx, line in enumerate(f, start=1):
                                if is_regex and pattern:
                                    if pattern.search(line):
                                        matches.append({
                                            "file": os.path.relpath(file_abs, norm_path),
                                            "line": line_idx,
                                            "content": line.strip()[:160]
                                        })
                                else:
                                    if query.lower() in line.lower():
                                        matches.append({
                                            "file": os.path.relpath(file_abs, norm_path),
                                            "line": line_idx,
                                            "content": line.strip()[:160]
                                        })

                                if len(matches) >= max_matches:
                                    break
                    except Exception:
                        pass

                    if len(matches) >= max_matches:
                        break
                if len(matches) >= max_matches:
                    break

            return ToolExecutionResult(
                success=True,
                data={
                    "query": query,
                    "project_path": norm_path,
                    "total_matches": len(matches),
                    "files_searched": files_searched,
                    "matches": matches,
                    "truncated": len(matches) >= max_matches,
                    "source": "untrusted_project_data"
                }
            )
        except Exception as e:
            logger.error(f"Error buscando código en {norm_path}: {e}")
            return ToolExecutionResult(success=False, error=str(e))
