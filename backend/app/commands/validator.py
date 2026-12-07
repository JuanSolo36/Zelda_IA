import os
import glob
import logging
from typing import Tuple, Optional, List

from app.commands.types import CommandDefinition, ProjectType
from app.commands.registry import command_registry
from app.tools.security import PathSecurityValidator

logger = logging.getLogger(__name__)


class CommandSecurityValidator:
    """Validador de seguridad estricto para ejecución de comandos controlados."""

    @classmethod
    def validate_request(
        cls,
        command_id: str,
        working_directory: str,
        custom_allowed_roots: Optional[List[str]] = None
    ) -> Tuple[bool, str, Optional[CommandDefinition]]:
        """Valida rigurosamente la solicitud de comando antes de cualquier ejecución."""
        from app.tools.permissions import permission_manager

        # 1. Comprobar Kill Switch global
        if not permission_manager.config.tools_enabled:
            return False, "El sistema de herramientas y comandos está desactivado por el Kill Switch.", None

        # 2. Comprobar existencia en CommandRegistry
        definition = command_registry.get(command_id)
        if not definition:
            return False, f"Comando '{command_id}' no está registrado ni autorizado en el sistema.", None

        # 3. Validar ruta de trabajo contra raíces permitidas y bloqueo de Windows sensible
        allowed_roots = custom_allowed_roots or permission_manager.config.allowed_roots
        is_path_safe, path_err, normalized_path = PathSecurityValidator.validate_path(
            raw_path=working_directory,
            allowed_roots=allowed_roots,
            check_exists=True,
            is_directory=True
        )
        if not is_path_safe or not normalized_path:
            logger.warning(f"Ruta de comando '{working_directory}' rechazada: {path_err}")
            return False, f"Directorio no autorizado: {path_err}", None

        real_dir = normalized_path

        # 4. Validar que el proyecto contiene los archivos esperados según su tipo
        for p_type in definition.allowed_project_types:
            if p_type == ProjectType.PYTHON:
                has_python_files = (
                    os.path.isfile(os.path.join(real_dir, "pyproject.toml")) or
                    os.path.isfile(os.path.join(real_dir, "requirements.txt")) or
                    os.path.isfile(os.path.join(real_dir, "pytest.ini")) or
                    os.path.isfile(os.path.join(real_dir, "setup.cfg")) or
                    os.path.isfile(os.path.join(real_dir, "setup.py")) or
                    len(glob.glob(os.path.join(real_dir, "*.py"))) > 0 or
                    len(glob.glob(os.path.join(real_dir, "tests", "*.py"))) > 0 or
                    len(glob.glob(os.path.join(real_dir, "app", "*.py"))) > 0
                )
                if not has_python_files:
                    return False, f"El directorio '{real_dir}' no parece ser un proyecto Python válido (faltan archivos .py o requirements.txt).", None

            elif p_type == ProjectType.NODE:
                pkg_path = os.path.join(real_dir, "package.json")
                if not os.path.isfile(pkg_path):
                    return False, f"El directorio '{real_dir}' no contiene package.json.", None

                # Si es un script npm run <script>, validar contra package.json y whitelist
                if len(definition.fixed_args) >= 2 and definition.fixed_args[0] == "run":
                    script_name = definition.fixed_args[1]
                    if not command_registry.validate_npm_script(real_dir, script_name):
                        return False, f"El script npm '{script_name}' no existe en package.json o no está en la whitelist.", None

        # 5. Validar resolución del ejecutable controlado
        executable_path = command_registry.resolve_executable(definition.executable_type)
        if not executable_path or not os.path.isfile(executable_path):
            return False, f"No se encontró el ejecutable seguro para '{definition.executable_type}' en el sistema.", None

        logger.info(f"Comando '{command_id}' validado con éxito en '{real_dir}' (Ejecutable: {executable_path})")
        return True, "Validación exitosa", definition
