import logging
from typing import Dict, List, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class ContextManager:
    """Gestiona la memoria a corto plazo y la ventana de contexto de la sesión actual."""

    def __init__(self, max_history_turns: int = 8):
        self.max_history_turns = max_history_turns
        # Almacenamiento en memoria por sesión para la Fase 2
        self._sessions: Dict[str, List[Dict[str, str]]] = defaultdict(list)

    def get_messages(self, session_id: str) -> List[Dict[str, str]]:
        """Retorna el historial de mensajes de la sesión dentro del límite de ventana."""
        history = self._sessions.get(session_id, [])
        # Mantener solo los últimos N turnos (cada turno = 1 user + 1 assistant = 2 mensajes)
        max_messages = self.max_history_turns * 2
        return history[-max_messages:]

    def add_user_message(self, session_id: str, content: str) -> None:
        """Registra un mensaje de usuario en el contexto."""
        self._sessions[session_id].append({"role": "user", "content": content})
        self._trim_history(session_id)

    def add_assistant_message(self, session_id: str, content: str) -> None:
        """Registra la respuesta del asistente en el contexto."""
        self._sessions[session_id].append({"role": "assistant", "content": content})
        self._trim_history(session_id)

    def clear_session(self, session_id: str) -> None:
        """Limpia el contexto de una sesión específica."""
        if session_id in self._sessions:
            del self._sessions[session_id]

    def _trim_history(self, session_id: str) -> None:
        max_messages = self.max_history_turns * 2
        if len(self._sessions[session_id]) > max_messages:
            self._sessions[session_id] = self._sessions[session_id][-max_messages:]
