import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.zelda.state_persistence import state_persistence
from app.zelda.conversation_context import conversation_context_manager
from app.zelda.personality_authority import personality_authority

client = TestClient(app)


def test_state_persistence_threads():
    """Verifica el guardado y recuperación de hilos narrativos persistentes."""
    state_persistence.add_or_update_thread(
        topic="micrófono",
        summary="La legendaria batalla contra el micrófono de Windows",
        tone="humorous"
    )
    thread = state_persistence.get_thread_for_query("el micrófono ya funciona")
    assert thread is not None
    assert thread.topic == "micrófono"
    assert "batalla" in thread.summary


def test_conversation_context_resolution():
    """Verifica la resolución contextual unificada."""
    ctx = conversation_context_manager.resolve_context("¿Te gusta tu cuerpo actual?")
    assert ctx["is_identity_query"] is True
    assert "IDENTIDAD Y CUERPO" in ctx["narrative_context"]

    ctx_micro = conversation_context_manager.resolve_context("Creo que finalmente quedó el micrófono")
    assert ctx_micro["matched_thread"] is not None
    assert "HILO NARRATIVO ACTIVO" in ctx_micro["narrative_context"]


def test_personality_authority_directive():
    """Verifica que PersonalityAuthority genere directrices claras y unificadas."""
    res = personality_authority.evaluate_turn("jajaja")
    assert res["is_fast_non_verbal"] is True
    assert res["response_text"] == "😂"

    res_spoken = personality_authority.evaluate_turn("¿Cómo estás?")
    assert res_spoken["is_fast_non_verbal"] is False
    assert "AUTORIDAD DE PERSONALIDAD UNIFICADA" in res_spoken["authority_directive"]


def test_identity_chat_turn_no_greeting():
    """Verifica que preguntas sobre el cuerpo/avatar no provoquen un saludo '¡Hola!'."""
    session_id = "test-phase20-identity"

    res = client.post("/chat", json={
        "message": "Me alegro, oye ¿te gusta tu cuerpo actual?",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    resp = res["data"]["response"]
    assert len(resp) > 0
    # No debe reiniciar la conversación con un saludo
    assert not resp.startswith("¡Hola!")
    assert not resp.startswith("Hola ")
