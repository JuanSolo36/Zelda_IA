import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class VisionMode(str, Enum):
    OFF = "off"                    # Desactivada: nunca captura ni analiza
    ON_DEMAND = "on_demand"        # Bajo demanda: solo cuando el usuario pregunta o pulsa el botón
    PROACTIVE = "proactive"        # Proactiva: puede analizar en eventos con cooldown estricto


class VisualContext(BaseModel):
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    application_observed: Optional[str] = None
    window_title_observed: Optional[str] = None
    screen_description: str = ""
    detected_elements: List[str] = Field(default_factory=list)
    confidence: float = 0.85
    analysis_latency_ms: float = 0.0
    source_model: str = "moondream"


class VisionConfig(BaseModel):
    enabled: bool = False
    mode: VisionMode = VisionMode.OFF
    model: str = "moondream"
    allow_screen_capture: bool = False
    cooldown_seconds: int = 60
    resize_max_width: int = 1280
    jpeg_quality: int = 80
    timeout_seconds: int = 30
    sensitive_applications: List[str] = [
        "1password",
        "bitwarden",
        "keepass",
        "lastpass",
        "dashlane",
        "authy",
        "banca",
        "bank",
        "steam guard",
        "authenticator"
    ]


class VisionStatus(BaseModel):
    enabled: bool
    mode: VisionMode
    model: str
    allow_screen_capture: bool
    sensitive_apps_count: int
    has_cached_context: bool
    last_analysis_timestamp: Optional[str] = None
    cooldown_remaining_seconds: float = 0.0
    latest_context: Optional[VisualContext] = None


class VisionAnalysisResponse(BaseModel):
    success: bool
    context: Optional[VisualContext] = None
    error: Optional[str] = None
    blocked_reason: Optional[str] = None
