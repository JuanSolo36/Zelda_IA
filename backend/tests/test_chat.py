import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.brain.response_parser import ResponseParser
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.brain.context_manager import ContextManager
from app.schemas.personality import PersonalityTraits

client = TestClient(app)


def test_personality_prompt_builder():
    traits_formal = PersonalityTraits(formality=0.9, friendly=0.2, sarcasm=0.0)
    prompt_formal = PersonalityPromptBuilder.build_system_prompt(traits_formal)
    assert "lenguaje formal" in prompt_formal.lower() or "profesional" in prompt_formal.lower()

    traits_sarcastic = PersonalityTraits(sarcasm=0.8, humor=0.8)
    prompt_sarcastic = PersonalityPromptBuilder.build_system_prompt(traits_sarcastic)
    assert "ironía" in prompt_sarcastic.lower() or "gracia" in prompt_sarcastic.lower()


def test_response_parser_json():
    sample_json = """```json
    {
      "response": "Hola, estoy programando en Python.",
      "emotion": {
        "primary": "happy",
        "secondary": "curious",
        "intensity": 0.85
      },
      "avatar": {
        "expression": "big_smile",
        "gesture": "wave"
      },
      "voice": {
        "style": "enthusiastic",
        "speed": 1.0
      },
      "memory": {
        "should_store": true,
        "importance": 0.7,
        "category": "project"
      }
    }
    ```"""
    parsed = ResponseParser.parse_raw_llm_response(sample_json)
    assert parsed.response == "Hola, estoy programando en Python."
    assert parsed.emotion.primary == "happy"
    assert parsed.emotion.intensity == 0.85
    assert parsed.avatar.expression == "big_smile"
    assert parsed.avatar.gesture == "wave"


def test_response_parser_fallback_plain_text():
    plain_text = "¡Qué emocionante! Cuéntame más sobre tu proyecto."
    parsed = ResponseParser.parse_raw_llm_response(plain_text)
    assert parsed.response == plain_text
    assert parsed.emotion.primary in ["happy", "curious"]
    assert parsed.avatar.expression in ["big_smile", "curious_tilt"]


def test_context_manager():
    cm = ContextManager(max_history_turns=2)
    session = "test-session-1"

    cm.add_user_message(session, "Mensaje 1")
    cm.add_assistant_message(session, "Respuesta 1")
    cm.add_user_message(session, "Mensaje 2")
    cm.add_assistant_message(session, "Respuesta 2")

    messages = cm.get_messages(session)
    assert len(messages) == 4

    # Añadir un turno adicional y verificar el recorte de ventana (max 4 mensajes)
    cm.add_user_message(session, "Mensaje 3")
    cm.add_assistant_message(session, "Respuesta 3")
    messages_trimmed = cm.get_messages(session)
    assert len(messages_trimmed) == 4
    assert messages_trimmed[0]["content"] == "Mensaje 2"


def test_personality_api():
    # 1. Obtener personalidad actual
    get_res = client.get("/personality")
    assert get_res.status_code == 200

    # 2. Modificar rasgos
    updated_traits = {
        "friendly": 0.95,
        "curiosity": 0.80,
        "empathy": 0.90,
        "humor": 0.70,
        "confidence": 0.60,
        "energy": 0.85,
        "formality": 0.20,
        "sarcasm": 0.40
    }
    put_res = client.put("/personality", json=updated_traits)
    assert put_res.status_code == 200
    data = put_res.json()
    assert data["friendly"] == 0.95
    assert data["formality"] == 0.20


def test_chat_endpoint_schema():
    # Prueba del endpoint POST /chat con FastAPI TestClient
    payload = {
        "message": "Hola Zelda, estoy probando la API.",
        "conversation_id": "test-suite-session"
    }
    response = client.post("/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "success" in data
    assert "data" in data
    assert "response" in data["data"]
    assert "emotion" in data["data"]
    assert "avatar" in data["data"]
    assert "latency_ms" in data
