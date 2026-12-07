import os
import shutil
import logging
from typing import List, Optional, Tuple, Dict

logger = logging.getLogger(__name__)

# Aplicaciones permitidas con descubrimiento seguro de ejecutables
ALLOWED_APPLICATIONS: Dict[str, Dict[str, Any]] = {
    "vscode": {
        "name": "Visual Studio Code",
        "aliases": ["vscode", "code", "visual studio code", "vs code"],
        "discovery_paths": [
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
            r"C:\Program Files\Microsoft VS Code\Code.exe",
            r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
        ],
        "cmd_fallback": "code.cmd"
    }
}


class SensitiveFileGuard:
    """Protector estricto para evitar lectura y escritura en archivos confidenciales o del sistema."""

    SENSITIVE_PATTERNS = [
        ".env", ".env.", "id_rsa", "id_ed25519", "id_dsa",
        ".pem", ".key", ".p12", ".pfx", "credentials.json",
        "secrets.json", "service_account.json", "master.key",
        "password", "passwords", "auth_token", "jwt_secret",
        "config.json", ".git", ".ssh", ".gnupg"
    ]

    @classmethod
    def is_sensitive(cls, file_path: str) -> bool:
        if not file_path:
            return True

        normalized = os.path.normpath(file_path).lower()
        basename = os.path.basename(normalized)

        # 1. Comprobar nombre exacto o prefijo de archivo
        for pattern in cls.SENSITIVE_PATTERNS:
            if basename == pattern or basename.startswith(pattern):
                return True
            if pattern.startswith(".") and basename.endswith(pattern):
                return True

        # 2. Comprobar si está en directorios restringidos (.git, .ssh, Windows/System32)
        parts = normalized.split(os.sep)
        for p in parts:
            if p in [".ssh", ".gnupg", "windows", "system32", "syswow64"]:
                return True

        return False


class PathSecurityValidator:
    """Validador exhaustivo de rutas para evitar Directory Traversal y accesos fuera de raíces permitidas."""

    @staticmethod
    def validate_path(
        raw_path: str,
        allowed_roots: List[str],
        check_exists: bool = True,
        is_directory: bool = False,
        allowed_extensions: Optional[List[str]] = None,
        max_file_size_bytes: int = 2 * 1024 * 1024
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Valida una ruta según raíces permitidas, extensiones, archivos sensibles y tamaño.
        Retorna (is_valid, message, normalized_absolute_path).
        """
        if not raw_path or not raw_path.strip():
            return False, "La ruta no puede estar vacía.", None

        # 1. Resolver ruta canónica absoluta
        try:
            expanded = os.path.expanduser(os.path.expandvars(raw_path.strip()))
            abs_path = os.path.realpath(os.path.abspath(expanded))
        except Exception as e:
            return False, f"Ruta inválida: {e}", None

        # 2. Comprobar que esté dentro de alguna raíz permitida (Anti-Traversal)
        is_inside_root = False
        for root in allowed_roots:
            norm_root = os.path.realpath(os.path.abspath(os.path.expandvars(root)))
            # Usar commonpath para asegurar que la ruta esté estrictamente contenida dentro del root
            try:
                if os.path.commonpath([abs_path, norm_root]) == norm_root:
                    is_inside_root = True
                    break
            except ValueError:
                # Discos diferentes en Windows (ej. C: vs D:)
                continue

        if not is_inside_root:
            logger.warning(f"Acceso denegado: Ruta '{abs_path}' fuera de las raíces permitidas: {allowed_roots}")
            return False, f"La ruta está fuera de las ubicaciones autorizadas por seguridad.", None

        # 3. Comprobar archivos sensibles
        if not is_directory and SensitiveFileGuard.is_sensitive(abs_path):
            logger.warning(f"Acceso bloqueado: Archivo sensible detectado '{abs_path}'")
            return False, "El acceso a este archivo está restringido por políticas de seguridad (archivo sensible).", None

        # 4. Comprobar existencia si se requiere
        if check_exists:
            if not os.path.exists(abs_path):
                return False, f"La ruta especificada no existe en el disco: {abs_path}", None
            if is_directory and not os.path.isdir(abs_path):
                return False, f"La ruta no es un directorio válido: {abs_path}", None
            if not is_directory and not os.path.isfile(abs_path):
                return False, f"La ruta no es un archivo válido: {abs_path}", None

        # 5. Comprobar extensiones si aplica
        if not is_directory and allowed_extensions is not None:
            _, ext = os.path.splitext(abs_path)
            ext_lower = ext.lower()
            if ext_lower not in [e.lower() for e in allowed_extensions]:
                return False, f"La extensión '{ext}' no está permitida. Extensiones válidas: {allowed_extensions}", None

        # 6. Comprobar tamaño de archivo si existe
        if not is_directory and os.path.exists(abs_path):
            file_size = os.path.getsize(abs_path)
            if file_size > max_file_size_bytes:
                max_mb = round(max_file_size_bytes / (1024 * 1024), 1)
                return False, f"El archivo excede el tamaño máximo permitido de {max_mb} MB.", None

        return True, "Ruta válida y autorizada.", abs_path


class AllowedApplicationsValidator:
    """Validador y descubridor seguro de ejecutables para la whitelist de aplicaciones."""

    @staticmethod
    def resolve_application(app_identifier: str) -> Tuple[bool, str, Optional[str], Optional[str]]:
        """
        Resuelve una aplicación permitida desde la whitelist sin aceptar rutas binarias libres.
        Retorna (is_allowed, friendly_name, executable_or_cmd, message).
        """
        if not app_identifier:
            return False, "", None, "Identificador de aplicación vacío"

        clean_id = app_identifier.lower().strip()

        for key, info in ALLOWED_APPLICATIONS.items():
            if clean_id == key or clean_id in info["aliases"]:
                # Descubrir ejecutable real
                for p in info["discovery_paths"]:
                    if os.path.exists(p):
                        return True, info["name"], p, "Ejecutable descubierto y validado"

                # Comprobar en PATH
                fallback_cmd = info.get("cmd_fallback")
                if fallback_cmd:
                    which_res = shutil.which(fallback_cmd)
                    if which_res:
                        return True, info["name"], which_res, "Comando en PATH validado"

                return False, info["name"], None, f"La aplicación {info['name']} está en la lista permitida pero no se encontró instalada en las rutas esperadas."

        return False, "", None, f"La aplicación '{app_identifier}' no está en la lista de aplicaciones permitidas."
