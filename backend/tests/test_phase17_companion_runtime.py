import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_fast_non_verbal_bypass():
    """Verifica que mensajes como 'jajaja' retornen inmediatamente con emoji y sin TTS."""
    session_id = "test-phase17-non-verbal"

    res = client.post("/chat", json={
        "message": "jajaja",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    assert res.get("model") == "non_verbal_fast_bypass"
    assert res["data"]["response"] == "😂"
    assert res.get("audio_base64") is None  # TTS omitido deliberadamente
    assert res["latency_ms"] < 200.0        # Respuesta ultra rápida


def test_sigh_non_verbal_bypass():
    """Verifica que exclamaciones como 'dios...' retornen un gesto de empatía sin TTS."""
    session_id = "test-phase17-sigh"

    res = client.post("/chat", json={
        "message": "dios...",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    assert res.get("model") == "non_verbal_fast_bypass"
    assert res["data"]["response"] == "😅"
    assert res["data"]["avatar"]["expression"] in ["smile", "neutral"]
    assert res.get("audio_base64") is None


def test_full_conversational_turn_with_voice():
    """Verifica que preguntas reales ejecuten el modelo de lenguaje y sinteticen voz."""
    session_id = "test-phase17-conversation"

    res = client.post("/chat", json={
        "message": "Hola Zelda, qué bueno verte por aquí",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    assert res.get("model") != "non_verbal_fast_bypass"
    assert len(res["data"]["response"]) > 0
    assert "¿en qué puedo ayudarte" not in res["data"]["response"].lower()
    # Debe contener audio sintetizado para habla real
    assert res.get("audio_base64") is not None
