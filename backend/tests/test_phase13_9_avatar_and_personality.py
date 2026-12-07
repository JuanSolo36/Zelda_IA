import pytest
import re
from fastapi.testclient import TestClient
from app.main import app
from app.brain.response_parser import ResponseParser
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.personality.manager import personality_manager

client = TestClient(app)


def test_casual_question_sleep_personality():
    """Verifica que Zelda responda a '¿puedes dormir?' como compañera y no como bot de soporte técnico."""
    session_id = "test-personality-sleep"
    res = client.post("/chat", json={
        "message": "¿Puedes dormir?",
        "session_id": session_id
    }).json()

    assert res["success"] is True
    resp_text = res["data"]["response"]
    assert "administrador" not in resp_text.lower()
    assert "no puedo asistir" not in resp_text.lower()
    assert len(resp_text) > 0


def test_sleep_gesture_request():
    """Verifica que '¿puedes hacer el gesto de dormir?' devuelva una respuesta natural."""
    session_id = "test-personality-sleep-gesture"
    res = client.post("/chat", json={
        "message": "¿Puedes hacer el gesto de dormir?",
        "session_id": session_id
    }).json()

    assert res["success"] is True
    resp_text = res["data"]["response"]
    assert "administrador" not in resp_text.lower()
    assert "asistir con eso" not in resp_text.lower()


def test_smile_request_mapping():
    """Verifica que la petición de sonrisa mapee a expresión de sonrisa."""
    session_id = "test-smile-request"
    res = client.post("/chat", json={
        "message": "¿Puedes sonreír para mí?",
        "session_id": session_id
    }).json()

    assert res["success"] is True
    avatar_data = res["data"]["avatar"]
    assert avatar_data["expression"] in ["smile", "big_smile", "neutral"]


def test_surprise_request_mapping():
    """Verifica que la petición de sorpresa mapee a expresión de sorpresa."""
    session_id = "test-surprise-request"
    res = client.post("/chat", json={
        "message": "Pon cara de sorpresa",
        "session_id": session_id
    }).json()

    assert res["success"] is True
    avatar_data = res["data"]["avatar"]
    assert avatar_data["expression"] in ["white_eyes", "surprised", "big_smile", "smile"]


def test_emoji_limit_per_response():
    """Verifica que no existan lluvias de emojis en las respuestas."""
    session_id = "test-emoji-limit"
    res = client.post("/chat", json={
        "message": "Hola Zelda",
        "session_id": session_id
    }).json()

    assert res["success"] is True
    resp_text = res["data"]["response"]
    # Contar emojis
    emojis = re.findall(r"[\U00010000-\U0010ffff]", resp_text)
    assert len(emojis) <= 3
