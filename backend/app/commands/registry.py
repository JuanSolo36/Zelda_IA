import os
import sys
import json
import shutil
import logging
from typing import Dict, List, Optional, Set
from app.commands.types import (
    CommandDefinition,
    RiskLevel,
    ProjectType,
    DEFAULT_COMMAND_TIMEOUT_SECONDS,
    MAX_OUTPUT_BYTES,
)

logger = logging.getLogger(__name__)


class CommandRegistry:
    """Registro centralizado de comandos seguros con resolutor controlado de ejecutables."""

    ALLOWED_NPM_SCRIPTS: Set[str] = {
        "test",
        "build",
        "lint",
        "typecheck",
        "start",
        "preview"
    }

    def __init__(self):
        self._definitions: Dict[str, CommandDefinition] = {}
        self._register_default_commands()

    def _register_default_commands(self):
        """Registra el catálogo inicial inmutable de comandos permitidos."""
        # 1. Comandos Python
        self.register(CommandDefinition(
            command_id="pytest",
            title="Ejecutar Pytest",
            description="Ejecuta la suite de pruebas de Python en el proyecto actual.",
            executable_type="python",
            fixed_args=["-m", "pytest"],
            allowed_project_types=[ProjectType.PYTHON],
            risk_level=RiskLevel.MEDIUM,
            requires_confirmation=True,
            timeout_seconds=DEFAULT_COMMAND_TIMEOUT_SECONDS,
            max_output_bytes=MAX_OUTPUT_BYTES
        ))

        self.register(CommandDefinition(
            command_id="pytest_verbose",
            title="Ejecutar Pytest Detallado (-v)",
            description="Ejecuta la suite de pruebas de Python con detalle por cada test.",
            executable_type="python",
            fixed_args=["-m", "pytest", "-v"],
            allowed_project_types=[ProjectType.PYTHON],
            risk_level=RiskLevel.MEDIUM,
            requires_confirmation=True,
            timeout_seconds=DEFAULT_COMMAND_TIMEOUT_SECONDS,
            max_output_bytes=MAX_OUTPUT_BYTES
        ))

        self.register(CommandDefinition(
            command_id="python_compileall",
            title="Verificar Sintaxis Python (compileall)",
            description="Compila todos los archivos .py del proyecto para verificar sintaxis sin ejecutar.",
            executable_type="python",
            fixed_args=["-m", "compileall", "."],
            allowed_project_types=[ProjectType.PYTHON],
            risk_level=RiskLevel.LOW,
            requires_confirmation=True,
            timeout_seconds=60,
            max_output_bytes=MAX_OUTPUT_BYTES
        ))

        # 2. Comandos Node.js / NPM
        self.register(CommandDefinition(
            command_id="npm_test",
            title="Ejecutar Tests de Node/React (npm test)",
            description="Ejecuta la suite de pruebas configurada en package.json.",
            executable_type="npm",
            fixed_args=["test"],
            allowed_project_types=[ProjectType.NODE],
            risk_level=RiskLevel.MEDIUM,
            requires_confirmation=True,
            timeout_seconds=DEFAULT_COMMAND_TIMEOUT_SECONDS,
            max_output_bytes=MAX_OUTPUT_BYTES
        ))

        self.register(CommandDefinition(
            command_id="npm_run_build",
            title="Compilar Proyecto Web (npm run build)",
            description="Compila la aplicación frontend de producción en dist/.",
            executable_type="npm",
            fixed_args=["run", "build"],
            allowed_project_types=[ProjectType.NODE],
            risk_level=RiskLevel.MEDIUM,
            requires_confirmation=True,
            timeout_seconds=180,
            max_output_bytes=MAX_OUTPUT_BYTES,
            expected_output_artifacts=["dist"]
        ))

        self.register(CommandDefinition(
            command_id="npm_run_lint",
            title="Analizar Código con Linter (npm run lint)",
            description="Ejecuta el linter estático de código del proyecto frontend.",
            executable_type="npm",
            fixed_args=["run", "lint"],
            allowed_project_types=[ProjectType.NODE],
            risk_level=RiskLevel.LOW,
            requires_confirmation=True,
            timeout_seconds=60,
            max_output_bytes=MAX_OUTPUT_BYTES
        ))

        self.register(CommandDefinition(
            command_id="npm_run_typecheck",
            title="Verificar Tipos TypeScript (npm run typecheck)",
            description="Verifica tipos de TypeScript en el proyecto sin emitir archivos.",
            executable_type="npm",
            fixed_args=["run", "typecheck"],
            allowed_project_types=[ProjectType.NODE],
            risk_level=RiskLevel.LOW,
            requires_confirmation=True,
            timeout_seconds=60,
            max_output_bytes=MAX_OUTPUT_BYTES
        ))

    def register(self, definition: CommandDefinition):
        self._definitions[definition.command_id] = definition

    def get(self, command_id: str) -> Optional[CommandDefinition]:
        return self._definitions.get(command_id)

    def list_all(self) -> List[CommandDefinition]:
        return list(self._definitions.values())

    @classmethod
    def resolve_executable(cls, executable_type: str) -> Optional[str]:
        """Resuelve de forma controlada la ruta física absoluta al ejecutable sin confiar ciegamente en PATH."""
        if executable_type == "python":
            # 1. Usar el intérprete actual del entorno virtual de Zelda
            if sys.executable and os.path.isfile(sys.executable):
                return sys.executable

            # 2. Rutas conocidas en Windows
            candidates = [
                os.path.join(os.path.dirname(sys.executable), "python.exe"),
                r"C:\Python314\python.exe",
                r"C:\Python312\python.exe",
                r"C:\Python311\python.exe",
            ]
            for c in candidates:
                if os.path.isfile(c):
                    return c

            found = shutil.which("python.exe") or shutil.which("python")
            return found

        elif executable_type == "npm":
            # Rutas seguras fijas de Node.js en Windows
            known_npm_paths = [
                r"C:\Program Files\nodejs\npm.cmd",
                r"C:\Program Files (x86)\nodejs\npm.cmd",
                os.path.expandvars(r"%LOCALAPPDATA%\Programs\node\npm.cmd"),
                os.path.expandvars(r"%APPDATA%\npm\npm.cmd"),
            ]
            for p in known_npm_paths:
                if os.path.isfile(p):
                    return p

            # Búsqueda en PATH validando extensión
            which_npm = shutil.which("npm.cmd") if os.name == "nt" else shutil.which("npm")
            if which_npm and os.path.isfile(which_npm):
                return which_npm

        return None

    @classmethod
    def validate_npm_script(cls, working_directory: str, script_name: str) -> bool:
        """Verifica que el script esté declarado explícitamente en package.json y en la whitelist."""
        if script_name not in cls.ALLOWED_NPM_SCRIPTS:
            logger.warning(f"Script npm '{script_name}' no permitido en la whitelist.")
            return False

        package_json_path = os.path.join(working_directory, "package.json")
        if not os.path.isfile(package_json_path):
            logger.warning(f"No se encontró package.json en '{working_directory}'.")
            return False

        try:
            with open(package_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            scripts = data.get("scripts", {})
            return script_name in scripts
        except Exception as e:
            logger.error(f"Error al leer package.json en '{working_directory}': {e}")
            return False


command_registry = CommandRegistry()
