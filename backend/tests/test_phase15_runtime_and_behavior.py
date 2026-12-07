import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.memory.relational_memory import relational_memory
from app.personality.non_verbal import NonVerbalEvaluator
from app.personality.proactive_evaluator import ProactiveEvaluator

client = TestClient(app)


def test_relational_memory_structure():
    """Verifica que la memoria relacional contenga proyectos en curso y anécdotas compartidas."""
    section = relational_memory.build_relational_prompt_section()
    assert "Proyecto Zelda" in section
    assert "Live2D" in section
    assert "micrófono" in section
    assert "CONTEXTO RELACIONAL" in section


def test_non_verbal_evaluator():
    """Verifica la clasificación de respuestas gestuales y no verbales sin TTS."""
    res_laugh = NonVerbalEvaluator.evaluate("jajaja")
    assert res_laugh.is_non_verbal is True
    assert res_laugh.should_synthesize_tts is False
    assert res_laugh.emoji == "😂"

    res_excl = NonVerbalEvaluator.evaluate("dios...")
    assert res_excl.is_non_verbal is True
    assert res_excl.should_synthesize_tts is False

    res_complex = NonVerbalEvaluator.evaluate("¿Cómo organizas los estados de comportamiento?")
    assert res_complex.is_non_verbal is False
    assert res_complex.should_synthesize_tts is True


def test_proactive_evaluator_limits():
    """Verifica la fórmula y los límites de intervención proactiva."""
    evaluator = ProactiveEvaluator()

    # Horario activo normal (simulado), baja relevancia -> Rechazado
    evaluator.quiet_hours_start = 24 # Desactivar horario silencioso para este test
    evaluator.quiet_hours_end = 0

    dec_low = evaluator.evaluate(
        relevance=0.2,
        context_confidence=0.5,
        seconds_since_last_interaction=100.0,
        interruption_risk=0.5
    )
    assert dec_low.should_speak is False

    # Alta relevancia, tiempo suficiente, bajo riesgo -> Aprobado
    dec_high = evaluator.evaluate(
        relevance=0.95,
        context_confidence=0.9,
        seconds_since_last_interaction=1200.0,
        personality_initiative=0.8,
        interruption_risk=0.0
    )
    assert dec_high.should_speak is True
    assert dec_high.score >= 0.65


def test_relational_chat_interaction():
    """Verifica que Zelda responda usando el contexto relacional sin romper el formato."""
    session_id = "test-phase15-relational"

    res = client.post("/chat", json={
        "message": "¿Te acuerdas de la que pasamos con el micrófono?",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    response_text = res["data"]["response"]
    assert len(response_text) > 0
    # No debe contener formato de error ni clichés
    assert "¿en qué puedo ayudarte" not in response_text.lower()
