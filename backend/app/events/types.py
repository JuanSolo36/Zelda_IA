import uuid
import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field


class EventType(str, Enum):
    SESSION_STARTED = "session_started"
    SESSION_ENDED = "session_ended"
    USER_RETURNED = "user_returned"
    USER_INACTIVE = "user_inactive"
    APPLICATION_STARTED = "application_started"
    APPLICATION_CLOSED = "application_closed"
    WINDOW_CHANGED = "window_changed"
    SYSTEM_IDLE = "system_idle"
    SYSTEM_ACTIVE = "system_active"
    TIMER = "timer"
    CUSTOM = "custom"


class InteractionMode(str, Enum):
    ACTIVE = "active"             # Muy proactiva, inicia conversaciones frecuentemente
    NORMAL = "normal"             # Reacciones moderadas con voz y gestos
    QUIET = "quiet"               # Silencioso: solo expresiones visuales y movimientos, NUNCA voz
    DO_NOT_DISTURB = "dnd"        # No molestar: no inicia interacciones ni visuales ni de voz


class SystemEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: EventType
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    metadata: Dict[str, Any] = Field(default_factory=dict)
    source: str = "system"


class EventRule(BaseModel):
    event_type: EventType
    enabled: bool = True
    priority: int = 5             # 1 (baja) a 10 (alta)
    min_interval: int = 180       # Intervalo mínimo en segundos entre reacciones del mismo evento
    allow_speech: bool = True     # Si este evento permite respuesta hablada con TTS
    relevance_threshold: float = 0.5


class GlobalEmotionalState(BaseModel):
    primary: str = "neutral"
    intensity: float = 0.8
    secondary: Optional[str] = None
    source: str = "idle"
    updated_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class ProactiveReaction(BaseModel):
    event_id: str
    event_type: EventType
    should_react: bool
    reaction_type: str = "none"   # "none" | "visual_only" | "voice_and_visual"
    response_text: Optional[str] = None
    emotion: Optional[Dict[str, Any]] = None
    avatar: Optional[Dict[str, Any]] = None
    audio_base64: Optional[str] = None
    duration_seconds: float = 0.0
    amplitude_data: List[float] = Field(default_factory=list)
    relevance_score: float = 0.0
    reason: str = ""
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class EventLogEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str
    event_type: str
    source: str
    relevance_score: float
    cooldown_ok: bool
    decision: str
    reaction_type: str
    emotion: Optional[str] = None
    avatar_gesture: Optional[str] = None
    response_text: Optional[str] = None


class ProactiveSettings(BaseModel):
    proactive_enabled: bool = True
    proactivity_level: int = 50   # 0 a 100
    interaction_mode: InteractionMode = InteractionMode.NORMAL
    speech_cooldown_seconds: int = 180
    visual_cooldown_seconds: int = 30
    emotion_decay_enabled: bool = True
    rules: Dict[str, EventRule] = Field(default_factory=dict)
