import re
import logging
from typing import List, Tuple
from app.commands.types import MAX_OUTPUT_BYTES, MAX_OUTPUT_LINES, CommandOutputChunk

logger = logging.getLogger(__name__)


class CommandOutputBuffer:
    """Buffer de salida circular y seguro con sanitización de secretos y truncamiento controlado."""

    # Patrones comunes de secretos y tokens que deben ofuscarse en la salida
    SECRET_PATTERNS = [
        (re.compile(r'(api[_-]?key\s*[:=]\s*["\']?)([\w\-]{8,})(["\']?)', re.IGNORECASE), r'\1[REDACTED_API_KEY]\3'),
        (re.compile(r'(token\s*[:=]\s*["\']?)([\w\-]{8,})(["\']?)', re.IGNORECASE), r'\1[REDACTED_TOKEN]\3'),
        (re.compile(r'(password|passwd|pwd)\s*[:=]\s*["\']?([^"\'\s]{4,})["\']?', re.IGNORECASE), r'\1=[REDACTED_PASSWORD]'),
        (re.compile(r'(bearer\s+)([a-zA-Z0-9_\-\.]{15,})', re.IGNORECASE), r'\1[REDACTED_BEARER_TOKEN]'),
        (re.compile(r'(sk-[a-zA-Z0-9]{20,})', re.IGNORECASE), r'[REDACTED_OPENAI_KEY]'),
        (re.compile(r'(ghp_[a-zA-Z0-9]{20,})', re.IGNORECASE), r'[REDACTED_GITHUB_TOKEN]'),
    ]

    def __init__(self, max_bytes: int = MAX_OUTPUT_BYTES, max_lines: int = MAX_OUTPUT_LINES):
        self.max_bytes = max_bytes
        self.max_lines = max_lines
        self.stdout_lines: List[str] = []
        self.stderr_lines: List[str] = []
        self.total_bytes = 0
        self.output_truncated = False
        self._line_counter = 0

    @classmethod
    def sanitize_text(cls, text: str) -> str:
        """Sanitiza secretos y credenciales de cualquier línea de texto."""
        sanitized = text
        for pattern, replacement in cls.SECRET_PATTERNS:
            sanitized = pattern.sub(replacement, sanitized)
        return sanitized

    def append(self, stream: str, line: str) -> Tuple[CommandOutputChunk, bool]:
        """Agrega una línea sanitizada. Si se supera el límite de bytes o líneas, marca truncamiento pero drena."""
        self._line_counter += 1
        clean_line = self.sanitize_text(line.rstrip("\r\n"))
        line_bytes = len(clean_line.encode("utf-8", errors="replace"))

        chunk = CommandOutputChunk(
            stream=stream,
            text=clean_line,
            line_number=self._line_counter
        )

        # Si aún no hemos excedido los límites, almacenar
        if not self.output_truncated:
            if (self.total_bytes + line_bytes > self.max_bytes) or (len(self.stdout_lines) + len(self.stderr_lines) >= self.max_lines):
                self.output_truncated = True
                warning_msg = f"[AVISO: Salida truncada automáticamente al alcanzar {self.max_bytes // 1000} KB]"
                if stream == "stdout":
                    self.stdout_lines.append(warning_msg)
                else:
                    self.stderr_lines.append(warning_msg)
                logger.warning(f"Buffer de comando alcanzó el límite máximo ({self.max_bytes} bytes). Salida truncada.")
            else:
                self.total_bytes += line_bytes
                if stream == "stdout":
                    self.stdout_lines.append(clean_line)
                else:
                    self.stderr_lines.append(clean_line)

        return chunk, self.output_truncated

    def get_full_stdout(self) -> str:
        return "\n".join(self.stdout_lines)

    def get_full_stderr(self) -> str:
        return "\n".join(self.stderr_lines)
