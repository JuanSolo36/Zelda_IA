import difflib
import os
from typing import Optional


class FileDiffService:
    """Generador de diferencias unificadas para previsualización de cambios en archivos."""

    @staticmethod
    def generate_unified_diff(
        file_path: str,
        old_content: str,
        new_content: str
    ) -> str:
        filename = os.path.basename(file_path) if file_path else "archivo"
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)

        diff = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=f"a/{filename} (actual)",
            tofile=f"b/{filename} (propuesto)",
            lineterm=""
        )

        diff_text = "".join(diff)
        if not diff_text.strip():
            return "No se detectaron diferencias en el contenido."

        return diff_text
