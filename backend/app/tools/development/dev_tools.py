import os
import logging
from typing import Dict, Any, Tuple

from app.tools.base import BaseTool
from app.tools.schemas import PermissionLevel, ToolExecutionResult, ToolConfig
from app.tools.security import PathSecurityValidator
from app.development.project_detector import ProjectDetector
from app.development.diagnostic_engine import DiagnosticEngine
from app.git.status import GitStatusInspector
from app.git.checkpoint import GitCheckpointManager

logger = logging.getLogger(__name__)


class DetectProjectTool(BaseTool):
    """Herramienta para detectar el stack tecnológico y estructura de un proyecto."""

    name = "detect_project"
    description = "Analiza e identifica frameworks, lenguajes, tests y scripts de un proyecto local."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "project_path": {
                "type": "string",
                "description": "Ruta raíz del proyecto a analizar."
            }
        },
        "required": ["project_path"]
    }

    def validate(self, parameters: Dict[str, Any], config: ToolConfig) -> Tuple[bool, str, Dict[str, Any]]:
        path = parameters.get("project_path", "")
        if not path:
            return False, "Debe especificarse el parámetro 'project_path'.", {}
        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=path,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not abs_path:
            return False, msg, {}
        return True, "Ruta de proyecto validada.", {"project_path": abs_path}

    def preview(self, parameters: Dict[str, Any], config: ToolConfig) -> Dict[str, Any]:
        return {
            "summary": f"Detectar tecnologías en '{os.path.basename(parameters.get('project_path', ''))}'",
            "project_path": parameters.get("project_path", "")
        }

    async def execute(self, parameters: Dict[str, Any]) -> ToolExecutionResult:
        path = parameters.get("project_path", "")
        info = ProjectDetector.analyze_directory(path)
        if not info:
            return ToolExecutionResult(success=False, error=f"No se pudo analizar el directorio: {path}")
        return ToolExecutionResult(success=True, data=info.model_dump())


class DiagnoseProjectTool(BaseTool):
    """Herramienta para ejecutar un diagnóstico integral de un proyecto."""

    name = "diagnose_project"
    description = "Ejecuta comprobaciones y pruebas controladas para diagnosticar errores en el proyecto."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "project_path": {
                "type": "string",
                "description": "Ruta raíz del proyecto a diagnosticar."
            },
            "run_tests": {
                "type": "boolean",
                "description": "Ejecutar pruebas automatizadas.",
                "default": True
            },
            "run_build": {
                "type": "boolean",
                "description": "Ejecutar compilación o build.",
                "default": False
            }
        },
        "required": ["project_path"]
    }

    def validate(self, parameters: Dict[str, Any], config: ToolConfig) -> Tuple[bool, str, Dict[str, Any]]:
        path = parameters.get("project_path", "")
        if not path:
            return False, "Debe especificarse el parámetro 'project_path'.", {}
        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=path,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not abs_path:
            return False, msg, {}
        return True, "Parámetros de diagnóstico validados.", {
            "project_path": abs_path,
            "run_tests": parameters.get("run_tests", True),
            "run_build": parameters.get("run_build", False)
        }

    def preview(self, parameters: Dict[str, Any], config: ToolConfig) -> Dict[str, Any]:
        return {
            "summary": f"Diagnosticar proyecto '{os.path.basename(parameters.get('project_path', ''))}'",
            "project_path": parameters.get("project_path", ""),
            "run_tests": parameters.get("run_tests", True),
            "run_build": parameters.get("run_build", False)
        }

    async def execute(self, parameters: Dict[str, Any]) -> ToolExecutionResult:
        path = parameters.get("project_path", "")
        run_tests = parameters.get("run_tests", True)
        run_build = parameters.get("run_build", False)

        report = await DiagnosticEngine.diagnose_project(
            project_path=path,
            run_tests=run_tests,
            run_build=run_build
        )
        return ToolExecutionResult(success=True, data=report.model_dump())


class GitStatusTool(BaseTool):
    """Herramienta para consultar el estado del repositorio Git."""

    name = "git_status"
    description = "Consulta archivos modificados, en staging o sin seguimiento en el repositorio Git."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "repo_dir": {
                "type": "string",
                "description": "Ruta del repositorio Git."
            }
        },
        "required": ["repo_dir"]
    }

    def validate(self, parameters: Dict[str, Any], config: ToolConfig) -> Tuple[bool, str, Dict[str, Any]]:
        repo_dir = parameters.get("repo_dir", "")
        if not repo_dir:
            return False, "Debe especificarse el parámetro 'repo_dir'.", {}
        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=repo_dir,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not abs_path:
            return False, msg, {}
        return True, "Repositorio validado.", {"repo_dir": abs_path}

    def preview(self, parameters: Dict[str, Any], config: ToolConfig) -> Dict[str, Any]:
        return {
            "summary": f"Consultar estado de Git en '{os.path.basename(parameters.get('repo_dir', ''))}'",
            "repo_dir": parameters.get("repo_dir", "")
        }

    async def execute(self, parameters: Dict[str, Any]) -> ToolExecutionResult:
        repo_dir = parameters.get("repo_dir", "")
        status = GitStatusInspector.get_status(repo_dir)
        return ToolExecutionResult(success=True, data=status.model_dump())


class GitCheckpointTool(BaseTool):
    """Herramienta para crear un punto de restauración (checkpoint) antes de cambios críticos."""

    name = "git_create_checkpoint"
    description = "Crea un checkpoint local y seguro en Git para permitir rollback si algo falla."
    permission_level = PermissionLevel.ACTION_CONFIRMATION

    input_schema = {
        "type": "object",
        "properties": {
            "repo_dir": {
                "type": "string",
                "description": "Ruta del repositorio Git."
            },
            "message": {
                "type": "string",
                "description": "Motivo del checkpoint.",
                "default": "Checkpoint automático de Zelda"
            }
        },
        "required": ["repo_dir"]
    }

    def validate(self, parameters: Dict[str, Any], config: ToolConfig) -> Tuple[bool, str, Dict[str, Any]]:
        repo_dir = parameters.get("repo_dir", "")
        if not repo_dir:
            return False, "Debe especificarse el parámetro 'repo_dir'.", {}
        is_valid, msg, abs_path = PathSecurityValidator.validate_path(
            raw_path=repo_dir,
            allowed_roots=config.allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_valid or not abs_path:
            return False, msg, {}
        return True, "Repositorio para checkpoint validado.", {
            "repo_dir": abs_path,
            "message": parameters.get("message", "Checkpoint automático")
        }

    def preview(self, parameters: Dict[str, Any], config: ToolConfig) -> Dict[str, Any]:
        return {
            "summary": f"Crear checkpoint Git en '{os.path.basename(parameters.get('repo_dir', ''))}'",
            "repo_dir": parameters.get("repo_dir", ""),
            "message": parameters.get("message", "Checkpoint automático")
        }

    async def execute(self, parameters: Dict[str, Any]) -> ToolExecutionResult:
        repo_dir = parameters.get("repo_dir", "")
        msg = parameters.get("message", "Checkpoint automático")
        chk = GitCheckpointManager.create_checkpoint(repo_dir, msg)
        if not chk:
            return ToolExecutionResult(success=False, error="No se pudo crear el checkpoint Git.")
        return ToolExecutionResult(success=True, data=chk.model_dump())
