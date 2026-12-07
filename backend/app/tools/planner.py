import re
import os
import logging
from typing import Dict, Any, Optional, Tuple
from app.tools.schemas import PlanToolIntent
from app.tools.registry import tool_registry

logger = logging.getLogger(__name__)


class ToolPlanner:
    """Planificador de intenciones de herramientas controladas para Zelda."""

    # Patrones para detectar intenciones de usuario
    APP_PATTERNS = [
        (r"\b(abre|inicia|ejecuta|lanzar?)\s+(vs\s*code|visual\s*studio\s*code|code)\b", "open_application", {"application": "vscode"}),
    ]

    FOLDER_PATTERNS = [
        r"\b(abre|abrir|mostrar?)\s+(la\s+)?(carpeta|directorio|folder)\s+[\"']?([^\"'\n]+)[\"']?",
    ]

    READ_FILE_PATTERNS = [
        r"\b(lee|leer|muestra|mostrar?|abre|abrir?)\s+(el\s+)?archivo\s+[\"']?([^\"'\n]+)[\"']?",
        r"\b(qu[eé]\s+dice|contenido\s+de(l)?)\s+[\"']?([^\"'\n]+\.(txt|md|py|js|ts|tsx|jsx|json|html|css|sql|yaml|yml))[\"']?",
    ]

    WRITE_FILE_PATTERNS = [
        r"\b(modifica|cambia|actualiza|escribe\s+en)\s+(el\s+)?archivo\s+[\"']?([^\"'\n]+)[\"']?\s+(con|para\s+poner)\s+[\"']?([\s\S]+)[\"']?",
    ]

    @classmethod
    def plan_intent(cls, user_message: str) -> PlanToolIntent:
        if not user_message or not user_message.strip():
            return PlanToolIntent(requires_tool=False)

        clean_text = user_message.strip()
        lower_text = clean_text.lower()

        # 1. Comprobar Aplicaciones (VS Code)
        for pattern, tool_name, params in cls.APP_PATTERNS:
            if re.search(pattern, lower_text):
                return PlanToolIntent(
                    requires_tool=True,
                    tool_name=tool_name,
                    parameters=params,
                    reason="El usuario solicitó abrir Visual Studio Code."
                )

        # 2. Comprobar Modificar Archivo (Write File)
        for pattern in cls.WRITE_FILE_PATTERNS:
            m = re.search(pattern, clean_text, re.IGNORECASE)
            if m:
                path = m.group(3).strip()
                content = m.group(5).strip()
                return PlanToolIntent(
                    requires_tool=True,
                    tool_name="write_file",
                    parameters={"path": path, "content": content},
                    reason=f"El usuario solicitó modificar el archivo '{os.path.basename(path)}'."
                )

        # 3. Comprobar Abrir Carpeta
        for pattern in cls.FOLDER_PATTERNS:
            m = re.search(pattern, clean_text, re.IGNORECASE)
            if m:
                folder_path = m.group(4).strip()
                # Si el usuario pide "carpeta del proyecto", resolver ruta por defecto
                if "proyecto" in folder_path.lower() or folder_path == "":
                    folder_path = r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda"

                return PlanToolIntent(
                    requires_tool=True,
                    tool_name="open_folder",
                    parameters={"path": folder_path},
                    reason=f"El usuario solicitó abrir la carpeta '{folder_path}' en el Explorador."
                )

        # 4. Comprobar Leer Archivo
        for pattern in cls.READ_FILE_PATTERNS:
            m = re.search(pattern, clean_text, re.IGNORECASE)
            if m:
                raw_file = m.group(3).strip() if len(m.groups()) >= 3 else m.group(1).strip()
                return PlanToolIntent(
                    requires_tool=True,
                    tool_name="read_file",
                    parameters={"path": raw_file},
                    reason=f"El usuario solicitó leer el archivo '{os.path.basename(raw_file)}'."
                )

        return PlanToolIntent(requires_tool=False)
