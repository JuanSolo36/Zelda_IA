import re
import logging
from typing import List, Optional

from app.development.types import ErrorDetail, ErrorSeverity

logger = logging.getLogger(__name__)


class PytestErrorParser:
    """Parser estructurado para fallos y excepciones de Pytest."""

    # Ejemplo: FAILED tests/test_auth.py::test_login - AssertionError: expected 401 received 500
    FAILED_SUMMARY_RE = re.compile(
        r"^FAILED\s+([^\s:]+)::([^\s\-]+)(?:\s+-\s+([A-Za-z0-9_]+Error|[A-Za-z0-9_]+Exception)?:\s*(.*))?",
        re.IGNORECASE
    )
    # Ejemplo: tests/test_auth.py:42: in test_login
    TRACEBACK_LINE_RE = re.compile(r"^\s*([a-zA-Z0-9_\-/\\]+\.py):(\d+):\s+in\s+([a-zA-Z0-9_]+)")
    # Ejemplo: E   AssertionError: expected 401 received 500
    ERROR_MSG_RE = re.compile(r"^\s*E\s+([A-Za-z0-9_]+):\s*(.*)")

    @classmethod
    def parse(cls, lines: List[str]) -> List[ErrorDetail]:
        errors: List[ErrorDetail] = []
        current_file: Optional[str] = None
        current_line: Optional[int] = None
        current_fn: Optional[str] = None
        current_type: str = "TestFailure"
        current_msg: str = ""

        for line in lines:
            # 1. Comprobar resumen FAILED ...::...
            m_summary = cls.FAILED_SUMMARY_RE.match(line.strip())
            if m_summary:
                f_path = m_summary.group(1)
                t_name = m_summary.group(2)
                err_type = m_summary.group(3) or "AssertionError"
                err_msg = m_summary.group(4) or f"Test '{t_name}' falló"
                errors.append(ErrorDetail(
                    file_path=f_path,
                    test_function=t_name,
                    error_type=err_type,
                    message=err_msg.strip(),
                    severity=ErrorSeverity.TEST_FAILURE,
                    source="untrusted_project_data"
                ))
                continue

            # 2. Comprobar traceback con archivo y línea
            m_tb = cls.TRACEBACK_LINE_RE.match(line.strip())
            if m_tb:
                current_file = m_tb.group(1)
                current_line = int(m_tb.group(2))
                current_fn = m_tb.group(3)
                continue

            # 3. Comprobar mensaje de error 'E   ...'
            m_err = cls.ERROR_MSG_RE.match(line)
            if m_err:
                current_type = m_err.group(1)
                current_msg = m_err.group(2)

                if current_file:
                    errors.append(ErrorDetail(
                        file_path=current_file,
                        line_number=current_line,
                        test_function=current_fn,
                        error_type=current_type,
                        message=current_msg.strip(),
                        severity=ErrorSeverity.ERROR,
                        source="untrusted_project_data"
                    ))
                    current_file = None
                    current_line = None

        return errors


class TypeScriptErrorParser:
    """Parser para errores de compilación de TypeScript (tsc)."""

    # Ejemplo: src/services/auth.ts(42,15): error TS2322: Type 'string' is not assignable to type 'number'.
    # O también: src/services/auth.ts:42:15 - error TS2322: ...
    TS_ERROR_RE = re.compile(
        r"^(?:[a-zA-Z]:)?[^()]+[\(\:](\d+)(?:,(\d+)|\:(\d+))\)?(?:\s*-\s*|\:\s*)(error|warning)\s+(TS\d+):\s*(.*)",
        re.IGNORECASE
    )
    TS_FILE_PREFIX_RE = re.compile(r"^([^\(\:]+[\.][t|j]sx?)[\(\:](\d+)", re.IGNORECASE)

    @classmethod
    def parse(cls, lines: List[str]) -> List[ErrorDetail]:
        errors: List[ErrorDetail] = []
        for line in lines:
            m = cls.TS_ERROR_RE.search(line.strip())
            if m:
                # Extraer ruta del archivo del inicio de la línea
                file_match = cls.TS_FILE_PREFIX_RE.match(line.strip())
                file_path = file_match.group(1) if file_match else "unknown"
                line_num = int(m.group(1))
                col_num = int(m.group(2) or m.group(3) or 0)
                severity_str = m.group(4).lower()
                code = m.group(5)
                msg = m.group(6)

                errors.append(ErrorDetail(
                    file_path=file_path.strip(),
                    line_number=line_num,
                    column_number=col_num if col_num > 0 else None,
                    error_type=code,
                    message=msg.strip(),
                    severity=ErrorSeverity.TYPE if severity_str == "error" else ErrorSeverity.WARNING,
                    source="untrusted_project_data"
                ))
        return errors


class ESLintErrorParser:
    """Parser para advertencias y errores de ESLint."""

    # Ejemplo: C:\path\src\App.tsx: 45:10 error 'unused' is defined @typescript-eslint/no-unused-vars
    ESLINT_RE = re.compile(
        r"^\s*(\d+):(\d+)\s+(error|warning)\s+(.*?)\s+([a-zA-Z0-9\-/@]+)$",
        re.IGNORECASE
    )

    @classmethod
    def parse(cls, lines: List[str]) -> List[ErrorDetail]:
        errors: List[ErrorDetail] = []
        current_file: Optional[str] = None

        for line in lines:
            stripped = line.strip()
            # Detectar cabecera de archivo (ej. /path/to/file.tsx o C:\path\to\file.tsx)
            if (stripped.endswith(".ts") or stripped.endswith(".tsx") or stripped.endswith(".js") or stripped.endswith(".jsx")) and not stripped.startswith("error"):
                current_file = stripped
                continue

            m = cls.ESLINT_RE.match(stripped)
            if m and current_file:
                line_num = int(m.group(1))
                col_num = int(m.group(2))
                sev = m.group(3).lower()
                msg = m.group(4)
                rule = m.group(5)

                errors.append(ErrorDetail(
                    file_path=current_file,
                    line_number=line_num,
                    column_number=col_num,
                    error_type=f"ESLint({rule})",
                    message=msg,
                    severity=ErrorSeverity.ERROR if sev == "error" else ErrorSeverity.WARNING,
                    source="untrusted_project_data"
                ))

        return errors


class ViteBuildErrorParser:
    """Parser para errores de empaquetado de Vite / Rollup."""

    VITE_TRANSFORM_RE = re.compile(r"\[vite:.*?\]\s+(.*)", re.IGNORECASE)
    ROLLUP_ERROR_RE = re.compile(r"error during build:\s*(.*)", re.IGNORECASE)

    @classmethod
    def parse(cls, lines: List[str]) -> List[ErrorDetail]:
        errors: List[ErrorDetail] = []
        for line in lines:
            m_v = cls.VITE_TRANSFORM_RE.search(line)
            if m_v:
                errors.append(ErrorDetail(
                    file_path="vite.config.ts",
                    error_type="ViteTransformError",
                    message=m_v.group(1).strip(),
                    severity=ErrorSeverity.ERROR,
                    source="untrusted_project_data"
                ))
                continue
            m_r = cls.ROLLUP_ERROR_RE.search(line)
            if m_r:
                errors.append(ErrorDetail(
                    file_path="vite.config.ts",
                    error_type="RollupBuildError",
                    message=m_r.group(1).strip(),
                    severity=ErrorSeverity.ERROR,
                    source="untrusted_project_data"
                ))

        return errors


class GenericErrorParser:
    """Parser de respaldo para trazas genéricas de Python / Node."""

    PYTHON_TB_RE = re.compile(r"File\s+[\"']([^\"']+)[\"'],\s+line\s+(\d+),\s+in\s+([A-Za-z0-9_]+)")
    GENERIC_EXCEPTION_RE = re.compile(r"^([A-Za-z0-9_]+Error|[A-Za-z0-9_]+Exception):\s*(.*)")

    @classmethod
    def parse(cls, lines: List[str]) -> List[ErrorDetail]:
        errors: List[ErrorDetail] = []
        cur_file = None
        cur_line = None
        cur_fn = None

        for line in lines:
            m_tb = cls.PYTHON_TB_RE.search(line)
            if m_tb:
                cur_file = m_tb.group(1)
                cur_line = int(m_tb.group(2))
                cur_fn = m_tb.group(3)
                continue

            m_exc = cls.GENERIC_EXCEPTION_RE.match(line.strip())
            if m_exc:
                errors.append(ErrorDetail(
                    file_path=cur_file or "unknown",
                    line_number=cur_line,
                    test_function=cur_fn,
                    error_type=m_exc.group(1),
                    message=m_exc.group(2).strip(),
                    severity=ErrorSeverity.ERROR,
                    source="untrusted_project_data"
                ))
                cur_file = None
                cur_line = None

        return errors


class ErrorAnalyzer:
    """Coordinador modular de análisis y extracción de errores."""

    @classmethod
    def analyze_output(cls, lines: List[str], command_hint: Optional[str] = None) -> List[ErrorDetail]:
        """Procesa una secuencia de líneas de salida y extrae una lista estructurada de errores."""
        if not lines:
            return []

        all_errors: List[ErrorDetail] = []

        # 1. Pytest
        pytest_errors = PytestErrorParser.parse(lines)
        if pytest_errors:
            all_errors.extend(pytest_errors)

        # 2. TypeScript
        ts_errors = TypeScriptErrorParser.parse(lines)
        if ts_errors:
            all_errors.extend(ts_errors)

        # 3. ESLint
        eslint_errors = ESLintErrorParser.parse(lines)
        if eslint_errors:
            all_errors.extend(eslint_errors)

        # 4. Vite / Rollup
        vite_errors = ViteBuildErrorParser.parse(lines)
        if vite_errors:
            all_errors.extend(vite_errors)

        # 5. Si no se detectaron errores específicos pero hubo fallo, usar parser genérico
        if not all_errors:
            gen_errors = GenericErrorParser.parse(lines)
            if gen_errors:
                all_errors.extend(gen_errors)

        # Desduplicar errores por (file_path, line_number, error_type)
        seen = set()
        unique_errors = []
        for e in all_errors:
            key = (e.file_path, e.line_number, e.error_type, e.message)
            if key not in seen:
                seen.add(key)
                unique_errors.append(e)

        return unique_errors
