import os
import logging
from typing import List, Optional, Dict, Any

from app.development.types import (
    DiagnosticReport,
    RepairProposal,
    FileChangeProposal,
    MAX_FILES_PER_REPAIR,
    MAX_LINES_CHANGED_PER_REPAIR,
    MAX_REPAIR_ITERATIONS,
)
from app.tools.security import PathSecurityValidator, SensitiveFileGuard
from app.tools.diff import FileDiffService

logger = logging.getLogger(__name__)


class RepairPlanner:
    """Planificador de propuestas de reparación seguras con generación de diffs unificados reales."""

    @classmethod
    def create_repair_proposal(
        cls,
        diagnostic: DiagnosticReport,
        target_changes: List[Dict[str, Any]],
        summary: str = "Reparación de errores detectados",
        iteration: int = 1
    ) -> Optional[RepairProposal]:
        """
        Construye una propuesta de reparación granular y validada.
        target_changes format:
        [
            {
                "file_path": "backend/app/auth/service.py",
                "operation": "replace",
                "start_line": 42,
                "end_line": 42,
                "reason": "Corregir condición que arroja 500",
                "proposed_chunk": "return Response(status_code=401)"
            }
        ]
        """
        from app.tools.permissions import permission_manager

        if iteration > MAX_REPAIR_ITERATIONS:
            logger.warning(f"Límite de iteraciones de reparación ({MAX_REPAIR_ITERATIONS}) alcanzado.")
            return None

        if len(target_changes) > MAX_FILES_PER_REPAIR:
            logger.warning(f"La propuesta supera el límite de {MAX_FILES_PER_REPAIR} archivos por reparación.")
            return None

        allowed_roots = permission_manager.config.allowed_roots
        validated_changes: List[FileChangeProposal] = []
        total_lines_changed = 0

        for change in target_changes:
            rel_file = change.get("file_path", "")
            # Resolver ruta absoluta dentro del proyecto
            abs_file = os.path.realpath(os.path.join(diagnostic.project_path, rel_file))

            # 1. Validar ruta
            is_valid, msg, norm_path = PathSecurityValidator.validate_path(
                raw_path=abs_file,
                allowed_roots=allowed_roots,
                check_exists=True,
                is_directory=False
            )
            if not is_valid or not norm_path:
                logger.warning(f"Archivo rechazado para reparación '{abs_file}': {msg}")
                continue

            # 2. Validar archivo sensible
            if SensitiveFileGuard.is_sensitive(norm_path):
                logger.warning(f"Archivo sensible bloqueado para reparación: {norm_path}")
                continue

            # 3. Leer contenido actual
            try:
                with open(norm_path, "r", encoding="utf-8", errors="ignore") as f:
                    original_content = f.read()
            except Exception as e:
                logger.error(f"Error leyendo {norm_path}: {e}")
                continue

            lines = original_content.splitlines(keepends=True)
            operation = change.get("operation", "replace")
            start_line = change.get("start_line")
            end_line = change.get("end_line")
            proposed_chunk = change.get("proposed_chunk", "")
            reason = change.get("reason", "Corrección de error detectado")

            if operation == "replace" and start_line is not None and end_line is not None:
                # Reemplazo granular por líneas
                start_idx = max(0, start_line - 1)
                end_idx = min(len(lines), end_line)
                new_lines = lines[:start_idx] + [proposed_chunk + ("\n" if not proposed_chunk.endswith("\n") else "")] + lines[end_idx:]
                new_content = "".join(new_lines)
            elif operation == "create":
                new_content = proposed_chunk
            else:
                # Reemplazo completo si no se especificaron líneas
                new_content = proposed_chunk

            # 4. Generar diff unificado real
            diff_text = FileDiffService.generate_unified_diff(
                file_path=norm_path,
                old_content=original_content,
                new_content=new_content
            )

            # Contar líneas modificadas
            diff_lines = [l for l in diff_text.splitlines() if l.startswith("+") or l.startswith("-")]
            total_lines_changed += len(diff_lines)
            if total_lines_changed > MAX_LINES_CHANGED_PER_REPAIR:
                logger.warning(f"La reparación excede el límite de {MAX_LINES_CHANGED_PER_REPAIR} líneas cambiadas.")
                return None

            validated_changes.append(FileChangeProposal(
                file_path=norm_path,
                operation=operation,
                start_line=start_line,
                end_line=end_line,
                reason=reason,
                proposed_content=new_content,
                confidence=change.get("confidence", 0.9),
                diff=diff_text,
                source="untrusted_project_data"
            ))

        if not validated_changes:
            return None

        # Recomendar tests a ejecutar tras la reparación
        recommended_tests = []
        if any(c.file_path.endswith(".py") for c in validated_changes):
            recommended_tests.append("pytest_verbose")
        if any(c.file_path.endswith(".ts") or c.file_path.endswith(".tsx") for c in validated_changes):
            recommended_tests.append("npm_test")

        return RepairProposal(
            diagnostic_id=diagnostic.id,
            project_path=diagnostic.project_path,
            summary=summary,
            file_changes=validated_changes,
            recommended_tests=recommended_tests,
            iteration=iteration,
            max_iterations=MAX_REPAIR_ITERATIONS
        )
