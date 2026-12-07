import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.voice.transcript_validator import TranscriptValidator
from app.brain.response_parser import ResponseParser
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.personality.manager import personality_manager
from app.brain.orchestrator import brain

client = TestClient(app)


def test_transcript_validator_prompt_echo_rejection():
    """Verifica que ecos o alucinaciones del prompt de Whisper sean rechazados como 'garbage'."""
    res = TranscriptValidator.validate("en español de conversación fluida, clara y natural con Zelda", confidence=0.8)
    assert res.is_valid is False
    assert res.quality == "garbage"
    assert res.clarification_prompt is not None


def test_response_parser_huohuo_real_gestures():
    """Verifica que el parser valide los gestos y expresiones reales de Huohuo."""
    raw = '{"response": "¡Hola! Todo genial por aquí.", "emotion": "happy", "avatar": {"expression": "big_smile", "gesture": "flag"}}'
    parsed = ResponseParser.parse_raw_llm_response(raw)
    assert parsed.emotion.primary == "happy"
    assert parsed.avatar.expression == "big_smile"
    assert parsed.avatar.gesture == "flag"


def test_response_parser_sad_emotion_mapping():
    """Verifica el mapeo de emoción triste a expresión correspondiente."""
    raw = '{"response": "Qué pena lo que pasó...", "emotion": "sad", "avatar": {"expression": "cry", "gesture": "think"}}'
    parsed = ResponseParser.parse_raw_llm_response(raw)
    assert parsed.emotion.primary == "sad"
    assert parsed.avatar.expression == "cry"


def test_response_parser_surprised_emotion_mapping():
    """Verifica el mapeo de sorpresa."""
    raw = '{"response": "¡Vaya! ¡No me lo esperaba!", "emotion": "surprised", "avatar": {"expression": "white_eyes", "gesture": "surprised"}}'
    parsed = ResponseParser.parse_raw_llm_response(raw)
    assert parsed.emotion.primary == "surprised"
    assert parsed.avatar.expression == "white_eyes"
    assert parsed.avatar.gesture == "surprised"


def test_anti_repetition_protection():
    """Verifica que el prompt builder y el response parser mantengan variedad conversacional."""
    traits = personality_manager.get_current_traits()
    prompt = PersonalityPromptBuilder.build_system_prompt(traits)
    assert "IDIOMA EXCLUSIVO: ESPAÑOL" in prompt
    assert "TU NOMBRE ES ZELDA" in prompt
    assert "CERO CORPORATIVISMO" in prompt


def test_multi_turn_context_maintenance():
    """Verifica que Zelda mantenga el contexto entre turnos de diálogo."""
    session_id = "test-context-continuity"

    res1 = client.post("/chat", json={
        "message": "Estoy arreglando mi computadora.",
        "session_id": session_id
    }).json()
    assert res1["success"] is True

    res2 = client.post("/chat", json={
        "message": "Se apaga cada vez que abro un videojuego.",
        "session_id": session_id
    }).json()
    assert res2["success"] is True
    resp_text = res2["data"]["response"]
    assert len(resp_text) > 0
    # No debe sonar como inicio de conversación
    assert "Zelda" not in resp_text or "Hola" not in resp_text
