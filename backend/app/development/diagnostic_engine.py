import os
import logging
from typing import Optional, List

from app.development.types import DiagnosticReport, ErrorDetail, ProjectKind
from app.development.project_detector import ProjectDetector
from app.development.error_analyzer import ErrorAnalyzer
from app.commands.types import CommandExecutionRequest
from app.commands.executor import command_executor

logger = logging.getLogger(__name__)


class DiagnosticEngine:
    """Motor de diagnóstico inteligente que ejecuta comprobaciones controladas y extrae errores estructurados."""

    @classmethod
    async def diagnose_project(
        cls,
        project_path: str,
        run_tests: bool = True,
        run_build: bool = False
    ) -> DiagnosticReport:
        real_path = os.path.realpath(project_path)
        project_info = ProjectDetector.analyze_directory(real_path)

        if not project_info:
            return DiagnosticReport(
                project_path=real_path,
                total_errors=1,
                summary=f"No se pudo acceder o analizar el directorio: {real_path}",
                build_ok=False,
                tests_ok=False
            )

        collected_errors: List[ErrorDetail] = []
        tests_passed = 0
        tests_failed = 0
        tests_ok = True
        build_ok = True
        summary_points: List[str] = []

        summary_points.append(f"Proyecto detectado: {project_info.project_name} ({project_info.project_type.value})")
        if project_info.frameworks:
            summary_points.append(f"Frameworks: {', '.join(project_info.frameworks)}")

        # 1. Ejecutar pruebas si están habilitadas y soportadas
        if run_tests:
            # Backend Python tests
            if "Python" in project_info.languages and "pytest" in project_info.test_frameworks:
                test_dir = project_info.directories.get("backend", real_path)
                req = CommandExecutionRequest(command_id="pytest_verbose", working_directory=test_dir)
                ok, msg, record = await command_executor.execute_command(req)

                all_lines = record.stdout_lines + record.stderr_lines
                pytest_errs = ErrorAnalyzer.analyze_output(all_lines, command_hint="pytest")
                collected_errors.extend(pytest_errs)

                if record.verification and record.verification.passed_tests:
                    tests_passed += record.verification.passed_tests

                if record.exit_code != 0 or pytest_errs:
                    tests_ok = False
                    tests_failed += len(pytest_errs) if pytest_errs else 1
                    summary_points.append(f"❌ Pruebas Pytest con fallos ({len(pytest_errs)} errores detectados)")
                else:
                    summary_points.append(f"✓ Pruebas Pytest superadas ({tests_passed} pruebas pasaron)")

            # Frontend Node tests
            if "JavaScript" in project_info.languages or "TypeScript" in project_info.languages:
                if "test" in project_info.available_scripts:
                    node_dir = project_info.directories.get("frontend", real_path)
                    req = CommandExecutionRequest(command_id="npm_test", working_directory=node_dir)
                    ok, msg, record = await command_executor.execute_command(req)

                    all_lines = record.stdout_lines + record.stderr_lines
                    node_errs = ErrorAnalyzer.analyze_output(all_lines, command_hint="npm_test")
                    collected_errors.extend(node_errs)

                    if record.exit_code != 0 or node_errs:
                        tests_ok = False
                        tests_failed += len(node_errs) if node_errs else 1
                        summary_points.append(f"❌ Pruebas Node/Frontend con fallos")
                    else:
                        summary_points.append("✓ Pruebas Node/Frontend superadas")

        # 2. Ejecutar build si se solicitó
        if run_build:
            if "build" in project_info.available_scripts:
                node_dir = project_info.directories.get("frontend", real_path)
                req = CommandExecutionRequest(command_id="npm_run_build", working_directory=node_dir)
                ok, msg, record = await command_executor.execute_command(req)

                all_lines = record.stdout_lines + record.stderr_lines
                build_errs = ErrorAnalyzer.analyze_output(all_lines, command_hint="npm_run_build")
                collected_errors.extend(build_errs)

                if record.exit_code != 0 or build_errs:
                    build_ok = False
                    summary_points.append("❌ Fallo en compilación/build del frontend")
                else:
                    summary_points.append("✓ Compilación del frontend exitosa")

        # Desduplicar errores
        seen = set()
        unique_errors = []
        for e in collected_errors:
            key = (e.file_path, e.line_number, e.error_type, e.message)
            if key not in seen:
                seen.add(key)
                unique_errors.append(e)

        return DiagnosticReport(
            project_path=real_path,
            total_errors=len(unique_errors),
            passed_tests=tests_passed,
            failed_tests=tests_failed,
            errors=unique_errors,
            build_ok=build_ok,
            tests_ok=tests_ok,
            summary=" | ".join(summary_points),
            source="untrusted_project_data"
        )
