import io
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.voice.transcript_validator import TranscriptValidator
from app.brain.response_parser import ResponseParser
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.personality.manager import personality_manager
from app.schemas.personality import PersonalityTraits

client = TestClient(app)


def test_transcript_validator_empty_text():
    """Verifica que textos vacíos o solo con puntuación se clasifiquen como 'empty'."""
    res = TranscriptValidator.validate("")
    assert res.is_valid is False
    assert res.quality == "empty"

    res_punct = TranscriptValidator.validate("... ?? ¡!")
    assert res_punct.is_valid is False
    assert res_punct.quality == "empty"


def test_transcript_validator_ghost_words_filtered():
    """Verifica que alucinaciones de ruido como '¡Léx!' o 'por la selda' se marquen como 'garbage'."""
    res_lex = TranscriptValidator.validate("¡Léx!", confidence=0.8)
    assert res_lex.is_valid is False
    assert res_lex.quality == "garbage"
    assert res_lex.clarification_prompt is not None

    res_selda = TranscriptValidator.validate("por la selda", confidence=0.5)
    assert res_selda.is_valid is False
    assert res_selda.quality == "garbage"


def test_transcript_validator_repetition_loops():
    """Verifica que bucles repetitivos de alucinación se detecten y filtren."""
    res_loop = TranscriptValidator.validate("hola hola hola hola hola", confidence=0.9)
    assert res_loop.is_valid is False
    assert res_loop.quality == "garbage"


def test_transcript_validator_clean_spanish_accepted():
    """Verifica que oraciones en español válidas sean aceptadas como 'clean'."""
    res = TranscriptValidator.validate("Hola Zelda, ¿cómo estás?", confidence=0.95, duration=2.1)
    assert res.is_valid is True
    assert res.quality == "clean"
    assert "Hola Zelda" in res.sanitized_text


def test_json_response_sanitization():
    """Verifica que bloques JSON y markdown se limpien a texto conversacional puro."""
    raw_json = '{"response": "Hola 😄 ¿Qué tal todo?", "emotion": "happy"}'
    sanitized = ResponseParser.sanitize_conversational_text(raw_json)
    assert sanitized == "Hola 😄 ¿Qué tal todo?"

    raw_markdown = '```json\n{"response": "Todo en orden por aquí."}\n```'
    sanitized_md = ResponseParser.sanitize_conversational_text(raw_markdown)
    assert sanitized_md == "Todo en orden por aquí."


def test_user_is_not_called_zelda_sanitization():
    """Verifica que ResponseParser corrija expresiones donde el LLM llame 'Zelda' al usuario."""
    hallucinated = "¡Hola, Zelda! ¿En qué puedo ayudarte?"
    sanitized = ResponseParser.sanitize_conversational_text(hallucinated)
    assert "Zelda" not in sanitized
    assert "¿En qué puedo ayudarte?" in sanitized


def test_prompt_builder_contains_identity_rules():
    """Verifica que el prompt del sistema incluya la regla de oro de identidad y prohibición de corporativismo."""
    traits = personality_manager.get_current_traits()
    prompt = PersonalityPromptBuilder.build_system_prompt(traits)
    assert "TU NOMBRE ES ZELDA" in prompt
    assert "PROHIBIDO llamar al usuario 'Zelda'" in prompt
    assert "CERO CORPORATIVISMO" in prompt


def test_short_chat_interaction():
    """Verifica que el endpoint /chat responda de forma natural y no devuelva JSON crudo."""
    payload = {
        "message": "Hola",
        "session_id": "test-short-chat",
        "enable_voice": True
    }
    res = client.post("/chat", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    response_text = data["data"]["response"]
    assert len(response_text) > 0
    # No debe contener caracteres de formato JSON
    assert "{" not in response_text
    assert '"response":' not in response_text
    # Debe generar audio TTS
    assert data.get("audio_base64") is not None
    assert len(data.get("amplitude_data", [])) > 0
