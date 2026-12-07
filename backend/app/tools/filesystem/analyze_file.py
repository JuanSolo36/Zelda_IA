import os
import ast
import re
import logging
from typing import Dict, Any, List, Tuple

from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import PathSecurityValidator, SensitiveFileGuard

logger = logging.getLogger(__name__)


class AnalyzeFileTool(BaseTool):
    """Herramienta para inspeccionar la estructura, importaciones y funciones de un archivo de código."""

    name = "analyze_file"
    description = "Analiza la estructura de un archivo de código: funciones, clases, importaciones y métricas."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "Ruta del archivo a inspeccionar."
            }
        },
        "required": ["file_path"]
    }

    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        file_path = parameters.get("file_path", "").strip()
        if not file_path:
            return False, "Debe especificarse el parámetro 'file_path'.", {}

        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=file_path,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=False
        )
        if not is_valid or not abs_path:
            return False, msg, {}

        return True, "Archivo validado para análisis.", {
            "file_path": abs_path
        }

    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        return {
            "summary": f"Analizar estructura de '{os.path.basename(parameters.get('file_path', ''))}'",
            "file_path": parameters.get("file_path", "")
        }

    async def execute(self, parameters: Dict[str, Any]) -> ToolExecutionResult:
        from app.tools.permissions import permission_manager

        file_path = parameters.get("file_path", "").strip()
        allowed_roots = permission_manager.config.allowed_roots

        is_valid, msg, norm_path = PathSecurityValidator.validate_path(
            raw_path=file_path,
            allowed_roots=allowed_roots,
            check_exists=True,
            is_directory=False
        )
        if not is_valid or not norm_path:
            return ToolExecutionResult(success=False, error=f"Archivo no autorizado: {msg}")

        if SensitiveFileGuard.is_sensitive(norm_path):
            return ToolExecutionResult(success=False, error="Acceso denegado a archivo confidencial.")

        try:
            with open(norm_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            lines = content.splitlines()
            total_lines = len(lines)
            char_count = len(content)

            functions: List[str] = []
            classes: List[str] = []
            imports: List[str] = []

            _, ext = os.path.splitext(norm_path)
            ext = ext.lower()

            if ext == ".py":
                try:
                    tree = ast.parse(content)
                    for node in ast.walk(tree):
                        if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                            functions.append(f"{node.name} (Línea {node.lineno})")
                        elif isinstance(node, ast.ClassDef):
                            classes.append(f"{node.name} (Línea {node.lineno})")
                        elif isinstance(node, ast.Import):
                            for alias in node.names:
                                imports.append(alias.name)
                        elif isinstance(node, ast.ImportFrom):
                            mod = node.module or ""
                            imports.append(f"from {mod}")
                except Exception as ast_err:
                    logger.debug(f"AST parsing error: {ast_err}")

            elif ext in [".ts", ".tsx", ".js", ".jsx"]:
                fn_re = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z0-9_]+)|(?:const|let)\s+([A-Za-z0-9_]+)\s*=\s*(?:async\s*)?\(", re.MULTILINE)
                class_re = re.compile(r"^\s*(?:export\s+)?class\s+([A-Za-z0-9_]+)", re.MULTILINE)
                import_re = re.compile(r"^\s*import\s+.*?from\s+['\"]([^'\"]+)['\"]", re.MULTILINE)

                for m in fn_re.finditer(content):
                    fn_name = m.group(1) or m.group(2)
                    if fn_name:
                        functions.append(fn_name)
                for m in class_re.finditer(content):
                    classes.append(m.group(1))
                for m in import_re.finditer(content):
                    imports.append(m.group(1))

            return ToolExecutionResult(
                success=True,
                data={
                    "file_path": norm_path,
                    "total_lines": total_lines,
                    "character_count": char_count,
                    "functions": functions[:40],
                    "classes": classes[:20],
                    "imports": list(set(imports))[:30],
                    "source": "untrusted_project_data"
                }
            )
        except Exception as e:
            logger.error(f"Error analizando archivo {norm_path}: {e}")
            return ToolExecutionResult(success=False, error=str(e))
