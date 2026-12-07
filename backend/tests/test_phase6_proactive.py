import pytest
import asyncio
from fastapi.testclient import TestClient

from app.main import app
from app.events.types import (
    EventType,
    InteractionMode,
    SystemEvent,
    ProactiveReaction,
    EventRule,
)
from app.events.event_bus import EventBus
from app.events.cooldown import CooldownManager
from app.events.emotional_state import EmotionalStateManager
from app.events.proactive_engine import ProactiveInteractionEngine
from app.events.event_rules import get_default_event_rules


client = TestClient(app)


@pytest.mark.asyncio
async def test_event_bus_publish_and_subscribe():
    bus = EventBus(max_history=10)
    received_events = []

    async def custom_handler(event: SystemEvent):
        received_events.append(event)

    bus.subscribe(EventType.SESSION_STARTED, custom_handler)

    test_event = SystemEvent(type=EventType.SESSION_STARTED, metadata={"source": "test"})
    await bus.publish(test_event)

    assert len(received_events) == 1
    assert received_events[0].type == EventType.SESSION_STARTED
    assert len(bus.get_history()) == 1


def test_cooldown_manager():
    cm = CooldownManager(default_speech_cooldown=5, default_visual_cooldown=2)

    # Inicialmente sin cooldown
    ok, reason, rem = cm.check_cooldown(EventType.USER_RETURNED, min_event_interval=10, require_speech=True)
    assert ok is True
    assert rem == 0.0

    # Registrar interacción con voz
    cm.record_interaction(EventType.USER_RETURNED, spoke=True)

    # Ahora debe estar en cooldown de voz
    ok, reason, rem = cm.check_cooldown(EventType.USER_RETURNED, min_event_interval=10, require_speech=True)
    assert ok is False
    assert rem > 0.0
    assert "cooldown" in reason.lower()


def test_emotional_state_and_decay():
    mgr = EmotionalStateManager(decay_rate=0.2)
    mgr.set_emotion("happy", intensity=0.9, source="test")

    state = mgr.get_state()
    assert state.primary == "happy"
    assert state.intensity == 0.9

    # Aplicar decay 1
    changed = mgr.apply_decay(elapsed_seconds=30.0)
    assert changed is True
    assert mgr.get_state().intensity < 0.9

    # Forzar múltiples decays hasta llegar a neutral
    mgr.apply_decay(elapsed_seconds=300.0)
    final_state = mgr.get_state()
    assert final_state.primary == "neutral"


@pytest.mark.asyncio
async def test_proactive_engine_dnd_mode():
    engine = ProactiveInteractionEngine()
    engine.update_settings(mode=InteractionMode.DO_NOT_DISTURB)

    event = SystemEvent(type=EventType.USER_RETURNED, metadata={"test": True})
    reaction = await engine.handle_event(event)

    assert reaction is None
    logs = engine.get_logs(limit=1)
    assert len(logs) == 1
    assert "No Molestar" in logs[0].decision


@pytest.mark.asyncio
async def test_proactive_engine_quiet_mode():
    engine = ProactiveInteractionEngine()
    engine.update_settings(mode=InteractionMode.QUIET, visual_cooldown=0)

    event = SystemEvent(type=EventType.USER_RETURNED, metadata={"inactive_minutes": 15})
    reaction = await engine.handle_event(event)

    assert reaction is not None
    assert reaction.should_react is True
    assert reaction.reaction_type == "visual_only"
    assert reaction.audio_base64 is None  # En modo QUIET NUNCA habla
    assert reaction.avatar is not None


def test_events_rest_api_config_and_state():
    # 1. Obtener configuración
    res = client.get("/events/config")
    assert res.status_code == 200
    config_data = res.json()
    assert "proactivity_level" in config_data
    assert "interaction_mode" in config_data

    # 2. Actualizar configuración
    update_payload = {
        "proactivity_level": 75,
        "interaction_mode": "quiet",
        "speech_cooldown_seconds": 240
    }
    put_res = client.put("/events/config", json=update_payload)
    assert put_res.status_code == 200
    assert put_res.json()["proactivity_level"] == 75
    assert put_res.json()["interaction_mode"] == "quiet"

    # 3. Consultar estado global
    state_res = client.get("/events/state")
    assert state_res.status_code == 200
    state_data = state_res.json()
    assert state_data["interaction_mode"] == "quiet"
    assert "current_emotion" in state_data


def test_events_rest_api_trigger_and_logs():
    # Restaurar modo normal con cooldowns bajos para la prueba
    client.put("/events/config", json={
        "interaction_mode": "quiet",
        "visual_cooldown_seconds": 0
    })

    # Disparar evento
    trigger_payload = {
        "type": "user_returned",
        "metadata": {"inactive_minutes": 20},
        "source": "api_test"
    }
    trigger_res = client.post("/events/trigger", json=trigger_payload)
    assert trigger_res.status_code == 200

    # Consultar logs
    logs_res = client.get("/events/logs")
    assert logs_res.status_code == 200
    logs = logs_res.json()
    assert len(logs) > 0
    assert any(log["event_type"] == "user_returned" for log in logs)
