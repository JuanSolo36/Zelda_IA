import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.zelda.knowledge_grounding import knowledge_grounding
from app.zelda.cognitive_core import cognitive_core
from app.personality.manager import personality_manager

client = TestClient(app)


def test_knowledge_grounding_rules():
    """Verifica que las reglas de honestidad y opiniones de personaje estén presentes."""
    rules = knowledge_grounding.analyze_grounding_needs("¿Quién es Juan Bahos?")
    assert "HONESTIDAD ABSOLUTA ANTE LO DESCONOCIDO" in rules
    assert "OPINIONES DE PERSONAJE vs HECHOS DEL MUNDO" in rules
    assert "CONVERSACIÓN NATURAL SIN OBLIGACIONES" in rules


def test_cognitive_core_prompt_assembly():
    """Verifica que CognitiveCore ensamble estado interno y grounding."""
    traits = personality_manager.get_current_traits()
    prompt = cognitive_core.assemble_system_prompt(traits=traits, user_message="Hola")
    assert "TU NOMBRE ES ZELDA" in prompt
    assert "HONESTIDAD ABSOLUTA ANTE LO DESCONOCIDO" in prompt


def test_character_preference_dialogue():
    """Verifica que Zelda pueda expresar gustos de personaje (ej. Pokémon) con espontaneidad."""
    session_id = "test-phase18-pokemon"

    res = client.post("/chat", json={
        "message": "¿Qué Pokémon te gusta más?",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    resp = res["data"]["response"]
    assert len(resp) > 0
    assert "¿en qué puedo ayudarte" not in resp.lower()


def test_honest_unknown_entity_dialogue():
    """Verifica que Zelda no invente biografías ante personas o entidades desconocidas."""
    session_id = "test-phase18-unknown-person"

    res = client.post("/chat", json={
        "message": "¿Sabes quién es Esteban Bahos Lugo?",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    resp = res["data"]["response"]
    assert len(resp) > 0
    # Debe ser una respuesta honesta sobre no conocer a la persona sin inventar una empresa o biografía ficticia
    lower = resp.lower()
    assert any(w in lower for w in ["no ", "desconozco", "no me suena", "quién es", "no sé", "no tengo"])
