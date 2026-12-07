import uuid
import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class FactType(str, Enum):
    FACT = "FACT"
    INFERENCE = "INFERENCE"
    UNKNOWN = "UNKNOWN"


class PerceptionFact(BaseModel):
    type: FactType
    content: str
    confidence: float = 1.0
    source: str = "desktop_perception"


class PrivacySettings(BaseModel):
    observe_active_window: bool = True
    observe_application: bool = True
    observe_window_title: bool = False       # Por defecto protegido para máxima privacidad
    observe_processes: bool = True
    allow_screenshot: bool = False           # Desactivado por defecto
    is_paused: bool = False                  # Botón de pausa física de percepción


class ActiveApplicationInfo(BaseModel):
    name: str
    process_name: str
    pid: int = 0
    started_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class ActiveWindowInfo(BaseModel):
    title: Optional[str] = None
    app_name: str
    process_name: str
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class UserActivityState(BaseModel):
    is_active: bool = True
    idle_seconds: float = 0.0
    last_activity_time: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class ComputerContext(BaseModel):
    active_application: Optional[str] = None
    active_process: Optional[str] = None
    active_window_title: Optional[str] = None
    user_idle_seconds: float = 0.0
    is_user_active: bool = True
    session_duration_seconds: int = 0
    is_game_active: bool = False
    game_name: Optional[str] = None
    facts: List[PerceptionFact] = Field(default_factory=list)
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class PerceptionStatus(BaseModel):
    enabled: bool = True
    active_application: Optional[str] = None
    active_window_title: Optional[str] = None
    is_user_active: bool = True
    idle_seconds: float = 0.0
    session_duration_seconds: int = 0
    is_game_active: bool = False
    privacy: PrivacySettings


class PerceptionLogEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str
    event_type: str
    target: Optional[str] = None
    details: Optional[str] = None
