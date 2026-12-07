# Módulo de seguridad y sanitización para Zelda
import html

def sanitize_input(text: str) -> str:
    """Sanitiza el texto de entrada básico."""
    if not text:
        return ""
    return html.escape(text.strip())
