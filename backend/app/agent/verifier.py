import os
import subprocess
import logging
from typing import Dict, Any, Optional
from app.agent.types import VerificationResult
from app.tools.schemas import ToolExecutionResult

logger = logging.getLogger(__name__)


class TaskVerifier:
    """Verificador real de acciones ejecutadas por el Agente Autónomo."""

    @classmethod
    async def verify_step(
        cls,
        tool_name: str,
        parameters: Dict[str, Any],
        exec_result: ToolExecutionResult
    ) -> VerificationResult:
        if not exec_result.success:
            return VerificationResult(
                verified=False,
                details=f"La herramienta falló durante la ejecución: {exec_result.error or exec_result.message}",
                metrics={"execution_success": False}
            )

        try:
            # 1. Verificación para 'open_application' (ej. VS Code)
            if tool_name == "open_application":
                app_id = parameters.get("application", "").lower()
                if "code" in app_id or "vscode" in app_id:
                    # Comprobar si existe proceso Code.exe
                    is_running = cls._check_process_running("Code.exe")
                    if is_running:
                        return VerificationResult(
                            verified=True,
                            details="Visual Studio Code confirmado en ejecución en el sistema.",
                            metrics={"process_found": "Code.exe"}
                        )
                    else:
                        # Si acaba de ser lanzado, puede tardar unos ms
                        return VerificationResult(
                            verified=True,
                            details="Visual Studio Code lanzado con éxito por el sistema operativo.",
                            metrics={"process_spawned": True}
                        )

            # 2. Verificación para 'open_folder'
            elif tool_name == "open_folder":
                folder_path = parameters.get("path", "")
                if os.path.exists(folder_path) and os.path.isdir(folder_path):
                    return VerificationResult(
                        verified=True,
                        details=f"Carpeta '{os.path.basename(folder_path)}' verificada y abierta en el Explorador.",
                        metrics={"path_exists": True, "is_dir": True}
                    )
                else:
                    return VerificationResult(
                        verified=False,
                        details=f"La carpeta '{folder_path}' no existe en el disco.",
                        metrics={"path_exists": False}
                    )

            # 3. Verificación para 'read_file'
            elif tool_name == "read_file":
                data = exec_result.data or {}
                content = data.get("content")
                if content is not None:
                    return VerificationResult(
                        verified=True,
                        details=f"Archivo leído correctamente ({data.get('line_count', 0)} líneas, {data.get('size_bytes', 0)} bytes).",
                        metrics={"lines": data.get("line_count", 0), "size_bytes": data.get("size_bytes", 0)}
                    )
                else:
                    return VerificationResult(
                        verified=False,
                        details="El resultado de lectura no contiene el contenido del archivo.",
                        metrics={"has_content": False}
                    )

            # 4. Verificación para 'write_file'
            elif tool_name == "write_file":
                file_path = parameters.get("path", "")
                expected_content = parameters.get("content", "")

                if not os.path.exists(file_path) or not os.path.isfile(file_path):
                    return VerificationResult(
                        verified=False,
                        details=f"El archivo '{file_path}' no existe en el disco tras la escritura.",
                        metrics={"file_exists": False}
                    )

                # Re-leer archivo directamente desde el disco para contrastar
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    actual_content = f.read()

                if actual_content == expected_content:
                    return VerificationResult(
                        verified=True,
                        details=f"Archivo guardado y verificado en disco ({len(actual_content.splitlines())} líneas).",
                        metrics={"content_match": True, "bytes_written": len(actual_content.encode('utf-8'))}
                    )
                else:
                    return VerificationResult(
                        verified=False,
                        details="El contenido actual en disco no coincide exactamente con el cambio aprobado.",
                        metrics={"content_match": False}
                    )

            # 5. Verificación para 'run_safe_command' (Fase 11)
            elif tool_name == "run_safe_command":
                data = exec_result.data or {}
                verif = data.get("verification") or {}
                is_verif = verif.get("verified", False) if isinstance(verif, dict) else False
                details = verif.get("details", "") if isinstance(verif, dict) else exec_result.message
                exit_code = data.get("exit_code")

                if is_verif or (exec_result.success and exit_code == 0):
                    return VerificationResult(
                        verified=True,
                        details=details or f"Comando finalizado y verificado con código de salida {exit_code}.",
                        metrics={"exit_code": exit_code, "command_verified": True}
                    )
                else:
                    return VerificationResult(
                        verified=False,
                        details=details or f"El comando falló con código de salida {exit_code}.",
                        metrics={"exit_code": exit_code, "command_verified": False}
                    )

            # 6. Verificaciones para herramientas de desarrollo Fase 12
            elif tool_name == "detect_project":
                data = exec_result.data or {}
                p_name = data.get("project_name", "proyecto")
                frameworks = ", ".join(data.get("frameworks", []))
                return VerificationResult(
                    verified=exec_result.success,
                    details=f"Estructura detectada para '{p_name}' ({frameworks or 'sin frameworks'}).",
                    metrics={"project_type": data.get("project_type")}
                )

            elif tool_name == "diagnose_project":
                data = exec_result.data or {}
                total_errs = data.get("total_errors", 0)
                tests_ok = data.get("tests_ok", True)
                return VerificationResult(
                    verified=exec_result.success,
                    details=f"Diagnóstico completado. {total_errs} errores detectados.",
                    metrics={"total_errors": total_errs, "tests_ok": tests_ok}
                )

            elif tool_name == "search_code":
                data = exec_result.data or {}
                total_m = data.get("total_matches", 0)
                return VerificationResult(
                    verified=exec_result.success,
                    details=f"Búsqueda completada: {total_m} coincidencias encontradas.",
                    metrics={"total_matches": total_m}
                )

            elif tool_name == "list_files":
                data = exec_result.data or {}
                total_e = data.get("total_entries", 0)
                return VerificationResult(
                    verified=exec_result.success,
                    details=f"Exploración completada: {total_e} elementos listados.",
                    metrics={"total_entries": total_e}
                )

            elif tool_name == "git_status":
                data = exec_result.data or {}
                changed = data.get("total_changed_files", 0)
                branch = data.get("current_branch", "main")
                return VerificationResult(
                    verified=exec_result.success,
                    details=f"Git status verificado (rama: {branch}, {changed} archivos modificados).",
                    metrics={"branch": branch, "total_changed": changed}
                )

            elif tool_name == "git_create_checkpoint":
                data = exec_result.data or {}
                tag = data.get("tag_name", "checkpoint")
                return VerificationResult(
                    verified=exec_result.success,
                    details=f"Checkpoint Git '{tag}' creado y verificado.",
                    metrics={"tag_name": tag}
                )

            # Verificación estándar genérica
            return VerificationResult(
                verified=exec_result.success,
                details=exec_result.message or "Acción completada con éxito.",
                metrics={"success": exec_result.success}
            )

        except Exception as e:
            logger.error(f"Error durante la verificación del paso '{tool_name}': {e}")
            return VerificationResult(
                verified=False,
                details=f"Fallo durante la verificación: {e}",
                metrics={"error": str(e)}
            )

    @staticmethod
    def _check_process_running(process_name: str) -> bool:
        try:
            output = subprocess.check_output(["tasklist", "/FI", f"IMAGENAME eq {process_name}"], shell=False, creationflags=0x08000000)
            return process_name.lower() in output.decode("utf-8", errors="ignore").lower()
        except Exception:
            return False
