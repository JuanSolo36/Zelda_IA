import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.zelda.state_persistence import state_persistence, StatePersistenceManager
from app.zelda.conversation_context import conversation_context_manager
from app.zelda.personality_authority import personality_authority
from app.zelda.knowledge_grounding import knowledge_grounding
from app.memory.relational_memory import relational_memory

client = TestClient(app)


def test_implicit_reference_resolution():
    """1, 2: Verifica la resolución de referencias implícitas ('¿cuánto crees que consuma?')."""
    # Establecer hilo de armado de PC
    state_persistence.add_or_update_thread(
        topic="pc_hardware",
        summary="Armado de una PC con GPU potente para desarrollo y juegos",
        tone="enthusiastic"
    )

    ctx = conversation_context_manager.resolve_context("¿Y cuánto crees que consuma?")
    assert ctx["matched_thread"] is not None
    assert ctx["matched_thread"].topic == "pc_hardware"
    assert "REFERENCIA IMPLÍCITA" in ctx["narrative_context"] or "HILO NARRATIVO ACTIVO" in ctx["narrative_context"]


def test_character_opinion_and_playful_disagreement():
    """5, 6, 7: Verifica que Zelda defienda sus gustos (Pokémon vs Palworld) sin respuestas corporativas neutras."""
    ctx = conversation_context_manager.resolve_context("Palworld es mucho mejor que Pokémon")
    assert "DEBATE / OPINIÓN VIVA" in ctx["narrative_context"]
    assert "Eevee" in ctx["narrative_context"]


def test_epistemic_honesty_on_unknown():
    """8, 10: Verifica la honestidad epistémica sin inventar hechos."""
    rules = knowledge_grounding.analyze_grounding_needs("¿Quién es Alexander Valenzuela?")
    assert "HONESTIDAD ABSOLUTA ANTE LO DESCONOCIDO" in rules
    assert "PROHIBIDO inventar" in rules


def test_memory_deduplication_and_bounds():
    """11, 12: Verifica la deduplicación de hilos y el límite de crecimiento en memoria persistente."""
    # Añadir el mismo tema 3 veces
    for i in range(3):
        state_persistence.add_or_update_thread(
            topic="test_dedup_topic",
            summary=f"Resumen de prueba actualización {i}",
            tone="playful"
        )

    # Debe existir solo 1 thread para este topic con el último resumen
    matching = [t for t in state_persistence.state.active_threads if t.topic == "test_dedup_topic"]
    assert len(matching) == 1
    assert "actualización 2" in matching[0].summary
    assert len(state_persistence.state.active_threads) <= 6


def test_continuity_after_restart():
    """4: Verifica la recuperación de estado e hilos tras simular un reinicio."""
    state_persistence.add_or_update_thread(
        topic="proyecto_secreto",
        summary="Plan para mejorar la interacción de Zelda en Windows",
        tone="playful"
    )
    state_persistence.save()

    # Simular nueva instancia cargando desde disco
    reloaded_manager = StatePersistenceManager()
    thread = reloaded_manager.get_thread_for_query("proyecto_secreto")
    assert thread is not None
    assert thread.topic == "proyecto_secreto"


def test_natural_chat_turn_without_corporate_cliches():
    """9, 14: Verifica que los turnos conversacionales no incluyan cierres corporativos de soporte."""
    session_id = "test-phase23-natural-chat"

    res = client.post("/chat", json={
        "message": "Zelda, estoy armando una PC nueva con una GPU potente",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    resp = res["data"]["response"]
    assert len(resp) > 0
    # No debe sonar a asistente corporativo
    lower_resp = resp.lower()
    assert "en qué puedo ayudarte" not in lower_resp
    assert "estoy aquí para ayudarte" not in lower_resp
    assert "no dudes en preguntar" not in lower_resp
