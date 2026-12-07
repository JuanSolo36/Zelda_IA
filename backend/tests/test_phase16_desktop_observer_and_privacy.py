import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.perception.desktop_observer import DesktopObserver, DesktopAppAdapter
from app.perception.types import ActiveApplicationInfo, ActiveWindowInfo, FactType
from app.perception.privacy import privacy_manager
from app.personality.response_policy import ResponsePolicyAnalyzer, UserIntentType

client = TestClient(app)


def test_desktop_app_adapter_classification():
    """Verifica que DesktopAppAdapter clasifique correctamente aplicaciones de desarrollo y multimedia."""
    cat_dev, facts_dev = DesktopAppAdapter.classify_app_context("code.exe", "zelda - Live2DAvatarEngine.ts")
    assert cat_dev == "development"
    assert any(f.type == FactType.FACT and "code.exe" in f.content for f in facts_dev)
    assert any(f.type == FactType.INFERENCE and "código" in f.content for f in facts_dev)

    cat_media, facts_media = DesktopAppAdapter.classify_app_context("spotify.exe", "Spotify Free")
    assert cat_media == "media"
    assert any(f.type == FactType.FACT and "spotify.exe" in f.content for f in facts_media)
    assert any(f.type == FactType.INFERENCE and "música" in f.content for f in facts_media)


def test_desktop_observer_privacy_pause():
    """Verifica que cuando la percepción está pausada físicamente no se generen hechos."""
    app_info = ActiveApplicationInfo(name="Visual Studio Code", process_name="code.exe")
    win_info = ActiveWindowInfo(title="zelda", app_name="Visual Studio Code", process_name="code.exe")

    # Modo normal
    privacy_manager.settings.is_paused = False
    facts_normal = DesktopObserver.observe(app_info, win_info, idle_seconds=10.0)
    assert len(facts_normal) > 0

    # Modo pausa física
    privacy_manager.settings.is_paused = True
    facts_paused = DesktopObserver.observe(app_info, win_info, idle_seconds=10.0)
    assert len(facts_paused) == 0

    # Restaurar
    privacy_manager.settings.is_paused = False


def test_observation_intent_policy():
    """Verifica la política de intención cuando el usuario pide mirar."""
    policy = ResponsePolicyAnalyzer.analyze("Mira esto")
    assert policy.intent_type == UserIntentType.OBSERVATION
    assert policy.should_ask_question is False
    assert policy.suggested_emotion == "curious"


def test_observation_chat_turn():
    """Verifica un turno conversacional ante 'Mira esto' con visión desactivada por defecto."""
    session_id = "test-phase16-observation"

    res = client.post("/chat", json={
        "message": "Mira esto",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    data = res["data"]
    assert len(data["response"]) > 0
    assert "¿en qué puedo ayudarte" not in data["response"].lower()
