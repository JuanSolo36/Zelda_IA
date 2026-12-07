import os
import sys
import logging
from typing import Dict, Optional
from app.commands.types import ProjectType

logger = logging.getLogger(__name__)


class CommandSandbox:
    """Constructor de entorno seguro y minimalista para ejecución de procesos controlados."""

    # Lista blanca estricta de variables de entorno del sistema necesarias para Windows
    ALLOWED_ENV_VARS = {
        "SYSTEMROOT",
        "WINDIR",
        "COMSPEC",
        "TEMP",
        "TMP",
        "PATHEXT",
        "HOMEDRIVE",
        "HOMEPATH",
        "USERPROFILE",
        "APPDATA",
        "LOCALAPPDATA",
        "PROGRAMFILES",
        "PROGRAMFILES(X86)",
        "PROGRAMDATA",
        "PUBLIC",
        "OS",
        "NUMBER_OF_PROCESSORS",
        "PROCESSOR_ARCHITECTURE",
        "PROCESSOR_IDENTIFIER",
        "PROCESSOR_LEVEL",
        "PROCESSOR_REVISION",
    }

    @classmethod
    def build_minimal_env(
        cls,
        working_directory: str,
        project_type: ProjectType,
        custom_bin_dir: Optional[str] = None
    ) -> Dict[str, str]:
        """Crea un entorno de variables minimalista y sanitizado, protegiendo secretos."""
        env: Dict[str, str] = {}

        # 1. Copiar únicamente las variables del sistema indispensables
        for var in cls.ALLOWED_ENV_VARS:
            val = os.environ.get(var)
            if val is not None:
                env[var] = val

        # 2. Configurar variables de ejecución de intérpretes
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["NODE_ENV"] = "development"
        env["CI"] = "true"  # Evita que herramientas interactivas bloqueen la entrada

        # 3. Sanitizar y componer PATH controlado
        path_parts = []

        # Priorizar entorno virtual del backend si existe
        venv_scripts = os.path.join(os.path.dirname(sys.executable))
        if os.path.exists(venv_scripts):
            path_parts.append(venv_scripts)

        if custom_bin_dir and os.path.exists(custom_bin_dir):
            path_parts.append(custom_bin_dir)

        # Rutas estándar de Node.js en Windows
        node_paths = [
            r"C:\Program Files\nodejs",
            r"C:\Program Files (x86)\nodejs",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\node"),
        ]
        for np in node_paths:
            if os.path.exists(np) and np not in path_parts:
                path_parts.append(np)

        # Añadir PATH existente del sistema
        system_path = os.environ.get("PATH", "")
        if system_path:
            path_parts.append(system_path)

        env["PATH"] = ";".join(path_parts) if os.name == "nt" else ":".join(path_parts)

        logger.debug(f"Sandbox minimalista preparado para {project_type.value} (Variables: {len(env)})")
        return env
