from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class WebSocketEvent(BaseModel):
    """Estructura tipada de eventos WebSocket."""
    event: str = Field(..., description="Nombre del evento (e.g. emotion_changed, assistant_response)")
    data: Dict[str, Any] = Field(default_factory=dict, description="Payload de datos del evento")
    session_id: Optional[str] = Field(None, description="Identificador de sesión")
