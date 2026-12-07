import json
import hashlib
import logging
from typing import Dict, Any, Tuple, Optional
from app.tools.registry import tool_registry
from app.tools.permissions import permission_manager

logger = logging.getLogger(__name__)


class AgentSafetyGuard:
    """Guardián estricto de seguridad, integridad de parámetros y Kill Switch para el Agente Autónomo."""

    FORBIDDEN_KEYS = ["cmd", "shell", "powershell", "bash", "eval", "exec", "subprocess"]

    @staticmethod
    def compute_param_hash(params: Dict[str, Any]) -> str:
        """Calcula el hash SHA-256 canónico de los parámetros para garantizar inalterabilidad."""
        canonical_str = json.dumps(params, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical_str.encode("utf-8")).hexdigest()

    @staticmethod
    def verify_param_integrity(original_hash: Optional[str], current_params: Dict[str, Any]) -> bool:
        if not original_hash:
            return False
        current_hash = AgentSafetyGuard.compute_param_hash(current_params)
        return original_hash == current_hash

    @staticmethod
    def validate_step_safety(tool_name: str, params: Dict[str, Any]) -> Tuple[bool, str]:
        # 1. Comprobar Kill Switch
        if not permission_manager.config.tools_enabled:
            return False, "El sistema de herramientas está desactivado por el Kill Switch (TOOLS_DISABLED)."

        # 2. Comprobar que la herramienta exista en ToolRegistry
        tool = tool_registry.get_tool(tool_name)
        if not tool:
            return False, f"Herramienta '{tool_name}' no existe en el ToolRegistry de Zelda."

        # 3. Comprobar que no contenga llaves prohibidas de inyección de comandos
        for key in params.keys():
            if key.lower() in AgentSafetyGuard.FORBIDDEN_KEYS:
                return False, f"Parámetro prohibido detectado en la propuesta: '{key}'."

        return True, "Validación de seguridad del paso aprobada."
