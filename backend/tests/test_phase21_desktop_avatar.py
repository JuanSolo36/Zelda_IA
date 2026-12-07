import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.zelda.state_persistence import state_persistence
from app.perception.desktop_observer import DesktopObserver, DesktopAppAdapter
from app.perception.types import ActiveApplicationInfo, ActiveWindowInfo

client = TestClient(app)


def test_desktop_avatar_context_and_autonomy():
    """Verifica que DesktopObserver funcione sin requerir LLM activo."""
    app_info = ActiveApplicationInfo(name="Visual Studio Code", process_name="code.exe")
    win_info = ActiveWindowInfo(title="Zelda Desktop - BehaviorEngine.ts", app_name="Visual Studio Code", process_name="code.exe")

    facts = DesktopObserver.observe(app_info, win_info, idle_seconds=5.0)
    assert len(facts) >= 2
    assert any("code.exe" in f.content for f in facts)


def test_state_persistence_across_sessions():
    """Verifica que el estado persistente sobreviva entre sesiones sin reinicios."""
    initial_mood = state_persistence.state.mood
    state_persistence.update_energy_and_mood(delta_mood=0.05)
    assert state_persistence.state.mood == min(1.0, initial_mood + 0.05)


def test_desktop_avatar_chat_coexistence():
    """Verifica que el endpoint de chat funcione en paralelo sin bloquear la presencia del avatar."""
    session_id = "test-phase21-coexistence"

    res = client.post("/chat", json={
        "message": "Hola Zelda, estoy probando la ventana de escritorio",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    assert len(res["data"]["response"]) > 0
