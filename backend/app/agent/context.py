import re
import logging
from typing import Dict, Any, Optional, List
from app.tools.security import PathSecurityValidator, SensitiveFileGuard

logger = logging.getLogger(__name__)


class AgentTaskContext:
    """Gestor de contexto seguro entre pasos de una tarea del Agente Autónomo."""

    def __init__(self, allowed_roots: Optional[List[str]] = None):
        self._data: Dict[str, Any] = {}
        self.allowed_roots = allowed_roots or [
            r"C:\Users\JUANB\Desktop",
            r"C:\Users\JUANB\Documents",
            r"C:\Users\JUANB\Projects",
            r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda",
        ]

    def set_value(self, key: str, value: Any):
        """Almacena un valor en el contexto. Si es texto de archivo, se trata como dato no confiable."""
        self._data[key] = value

    def get_value(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def resolve_parameters(self, raw_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resuelve referencias '{{context.variable_name}}' de forma segura y valida rutas resultantes.
        """
        resolved = {}
        template_regex = re.compile(r"\{\{\s*context\.([a-zA-Z0-9_\-]+)\s*\}\}")

        for k, v in raw_params.items():
            if isinstance(v, str):
                match = template_regex.fullmatch(v.strip())
                if match:
                    var_name = match.group(1)
                    if var_name in self._data:
                        val = self._data[var_name]
                        # Si es un parámetro de ruta, validar con PathSecurityValidator
                        if k in ["path", "folder_path", "file_path"] and isinstance(val, str):
                            is_valid, msg, abs_path = PathSecurityValidator.validate_path(
                                raw_path=val,
                                allowed_roots=self.allowed_roots,
                                check_exists=False
                            )
                            if not is_valid:
                                raise ValueError(f"Ruta interpolada inválida en parámetro '{k}': {msg}")
                            resolved[k] = abs_path
                        else:
                            resolved[k] = val
                    else:
                        raise KeyError(f"Variable de contexto '{var_name}' no encontrada.")
                else:
                    resolved[k] = v
            elif isinstance(v, dict):
                resolved[k] = self.resolve_parameters(v)
            else:
                resolved[k] = v

        return resolved

    def clear(self):
        self._data.clear()
