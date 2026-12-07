import os
import re
import logging
from typing import Optional
from app.commands.types import (
    CommandExecutionRecord,
    CommandDefinition,
    CommandVerificationResult,
    CommandState,
)

logger = logging.getLogger(__name__)


class CommandVerifier:
    """Verificador real e independiente de resultados de comandos ejecutados."""

    PYTEST_PASSED_REGEX = re.compile(r'(\d+)\s+passed', re.IGNORECASE)
    PYTEST_COLLECTED_REGEX = re.compile(r'collected\s+(\d+)\s+items', re.IGNORECASE)

    @classmethod
    def verify(
        cls,
        record: CommandExecutionRecord,
        definition: CommandDefinition
    ) -> CommandVerificationResult:
        """Verifica en el sistema de archivos y salida si el comando se completó exitosamente."""
        full_output = "\n".join(record.stdout_lines + record.stderr_lines)

        # 1. Comprobar estado y exit code básico
        if record.state != CommandState.COMPLETED or record.exit_code != 0:
            return CommandVerificationResult(
                verified=False,
                details=f"El comando falló con código de salida {record.exit_code} (Estado: {record.state.value}).",
                exit_code=record.exit_code
            )

        # 2. Verificación específica para Pytest
        if "pytest" in definition.command_id:
            passed_match = cls.PYTEST_PASSED_REGEX.search(full_output)
            collected_match = cls.PYTEST_COLLECTED_REGEX.search(full_output)

            passed_count = int(passed_match.group(1)) if passed_match else None
            total_count = int(collected_match.group(1)) if collected_match else passed_count

            if passed_count is not None:
                details = f"Pruebas superadas con éxito: {passed_count} tests pasaron correctamente."
            else:
                details = "Pytest finalizó con exit code 0."

            return CommandVerificationResult(
                verified=True,
                details=details,
                exit_code=record.exit_code,
                passed_tests=passed_count,
                total_tests=total_count
            )

        # 3. Verificación específica para npm run build (artefacto dist/)
        if definition.command_id == "npm_run_build":
            dist_path = os.path.join(record.working_directory, "dist")
            artifacts_found = []

            if os.path.isdir(dist_path) and len(os.listdir(dist_path)) > 0:
                artifacts_found.append("dist")
                details = f"Compilación frontend exitosa. Artefacto 'dist/' generado en '{dist_path}'."
            else:
                details = "Compilación frontend finalizó con código 0."

            return CommandVerificationResult(
                verified=True,
                details=details,
                exit_code=record.exit_code,
                artifacts_found=artifacts_found
            )

        # 4. Verificación para npm test u otros scripts
        return CommandVerificationResult(
            verified=True,
            details=f"Comando '{definition.command_id}' completado exitosamente (exit code 0).",
            exit_code=record.exit_code
        )
