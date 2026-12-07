import datetime
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.events.types import (
    EventType,
    InteractionMode,
    SystemEvent,
    ProactiveReaction,
    EventLogEntry,
    ProactiveSettings,
    EventRule,
)
from app.events.event_bus import event_bus
from app.events.proactive_engine import proactive_engine
from app.events.emotional_state import emotional_state_manager

events_router = APIRouter(prefix="/events", tags=["events"])


class TriggerEventRequest(BaseModel):
    type: EventType
    metadata: Dict[str, Any] = Field(default_factory=dict)
    source: str = "frontend"


class UpdateConfigRequest(BaseModel):
    proactive_enabled: Optional[bool] = None
    proactivity_level: Optional[int] = None
    interaction_mode: Optional[InteractionMode] = None
    speech_cooldown_seconds: Optional[int] = None
    visual_cooldown_seconds: Optional[int] = None
    emotion_decay_enabled: Optional[bool] = None
    rules: Optional[Dict[str, EventRule]] = None


class ProactiveStateResponse(BaseModel):
    proactive_enabled: bool
    proactivity_level: int
    interaction_mode: InteractionMode
    speech_cooldown_remaining_seconds: float
    last_interaction_elapsed_seconds: float
    current_emotion: Dict[str, Any]
    latest_reaction: Optional[ProactiveReaction] = None


@events_router.post("/trigger", response_model=Optional[ProactiveReaction])
async def trigger_system_event(request: TriggerEventRequest):
    """
    Publica un evento del sistema en el EventBus y ejecuta la evaluación proactiva.
    """
    event = SystemEvent(
        type=request.type,
        metadata=request.metadata,
        source=request.source
    )
    # Ejecutar publicación y obtener la reacción
    await event_bus.publish(event)
    return proactive_engine.get_latest_reaction()


@events_router.get("/config", response_model=ProactiveSettings)
async def get_proactive_config():
    """Retorna la configuración actual del motor proactivo."""
    return proactive_engine.settings


@events_router.put("/config", response_model=ProactiveSettings)
async def update_proactive_config(req: UpdateConfigRequest):
    """Actualiza la configuración y reglas del motor proactivo."""
    proactive_engine.update_settings(
        enabled=req.proactive_enabled,
        level=req.proactivity_level,
        mode=req.interaction_mode,
        speech_cooldown=req.speech_cooldown_seconds,
        visual_cooldown=req.visual_cooldown_seconds,
        decay_enabled=req.emotion_decay_enabled
    )
    if req.rules:
        proactive_engine.settings.rules.update(req.rules)

    return proactive_engine.settings


@events_router.get("/logs", response_model=List[EventLogEntry])
async def get_event_logs(limit: int = 50):
    """Retorna el registro cronológico de eventos y decisiones tomadas."""
    return proactive_engine.get_logs(limit=limit)


@events_router.get("/state", response_model=ProactiveStateResponse)
async def get_proactive_state():
    """Retorna el estado en tiempo real del motor proactivo y la emoción global."""
    return ProactiveStateResponse(
        proactive_enabled=proactive_engine.settings.proactive_enabled,
        proactivity_level=proactive_engine.settings.proactivity_level,
        interaction_mode=proactive_engine.settings.interaction_mode,
        speech_cooldown_remaining_seconds=proactive_engine.cooldown.get_speech_cooldown_remaining(),
        last_interaction_elapsed_seconds=proactive_engine.cooldown.get_last_interaction_elapsed(),
        current_emotion=emotional_state_manager.get_state().model_dump(),
        latest_reaction=proactive_engine.get_latest_reaction()
    )


@events_router.post("/decay")
async def trigger_emotion_decay():
    """Fuerza una iteración de decaimiento emocional hacia neutral."""
    changed = emotional_state_manager.apply_decay(elapsed_seconds=30.0)
    return {
        "decay_applied": changed,
        "current_emotion": emotional_state_manager.get_state().model_dump()
    }
