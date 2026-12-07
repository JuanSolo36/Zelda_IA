from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple, Optional
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig


class BaseTool(ABC):
    """Clase base abstracta para todas las herramientas controladas de Zelda."""

    name: str
    description: str
    permission_level: PermissionLevel
    input_schema: Dict[str, Any]

    @abstractmethod
    def validate(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Valida que los parámetros cumplan el schema, restricciones de seguridad y whitelist.
        Retorna (is_valid, error_or_success_message, sanitized_parameters).
        """
        pass

    @abstractmethod
    def preview(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> Dict[str, Any]:
        """
        Genera los datos de resumen y previsualización (ej. diff de archivo) para la confirmación del usuario.
        """
        pass

    @abstractmethod
    async def execute(
        self,
        parameters: Dict[str, Any],
        config: ToolConfig
    ) -> ToolExecutionResult:
        """
        Ejecuta la acción controlada de forma segura tras recibir confirmación explícita del usuario.
        """
        pass
