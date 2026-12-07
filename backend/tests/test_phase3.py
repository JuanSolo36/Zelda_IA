import pytest
import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.personality import PersonalityTraits
from app.personality.manager import personality_manager
from app.personality.traits import ORIGINAL_PERSONALITY_TRAITS
from app.personality.evolution import EvolutionEngine, EvidenceAccumulator
from app.memory.long_term import memory_service
from app.memory.extractor import MemoryImportanceEvaluator
from app.memory.retrieval import memory_retrieval_service
from app.memory.embeddings import embedding_service

client = TestClient(app)


def test_personality_profile_and_restore():
    # 1. Modificar rasgos
    modified = PersonalityTraits(friendly=0.5, curiosity=0.5, empathy=0.5, humor=0.5, confidence=0.5, energy=0.5, formality=0.5, sarcasm=0.5)
    personality_manager.update_traits(modified, reason="Test de modificación")
    current = personality_manager.get_current_traits()
    assert current.friendly == 0.5

    # 2. Restaurar original
    restored = personality_manager.restore_original_traits()
    assert restored.friendly == ORIGINAL_PERSONALITY_TRAITS.friendly
    assert restored.curiosity == ORIGINAL_PERSONALITY_TRAITS.curiosity

    # 3. Verificar en historial de auditoría
    history = personality_manager.get_audit_history(limit=5)
    assert len(history) >= 2
    assert any("Restauración" in h.reason for h in history)


def test_evolution_engine_evidence():
    engine = EvolutionEngine(step_size=0.01)
    traits = PersonalityTraits()

    # Primera señal (no debe disparar cambio aún porque el umbral es 2.5)
    res1 = engine.analyze_interaction("jajaja qué divertido", "Me alegra que te guste", traits, is_auto_evolution_enabled=True)
    assert res1 is None

    # Segunda señal
    res2 = engine.analyze_interaction("muy buena broma jaja", "¡Gracias!", traits, is_auto_evolution_enabled=True)
    assert res2 is None

    # Tercera señal (alcanza umbral y propone micro-evolución)
    res3 = engine.analyze_interaction("jajaja me hiciste reír mucho", "¡Qué bien!", traits, is_auto_evolution_enabled=True)
    assert res3 is not None
    assert res3["trait"] == "humor"
    assert res3["new_value"] > res3["old_value"]
    assert res3["automatic"] is True


def test_explicit_memory_detection():
    msg = "Zelda, recuerda que estoy desarrollando CallShift."
    detected = MemoryImportanceEvaluator.detect_explicit_memory(msg)
    assert detected is not None
    assert "CallShift" in detected["content"]
    assert detected["importance"] == 0.95
    assert detected["source"] == "explicit_user_request"
    assert detected["category"] == "project"

    # Mensaje trivial no debe generar memoria explícita
    trivial_msg = "Hola, buenos días"
    assert MemoryImportanceEvaluator.detect_explicit_memory(trivial_msg) is None


@pytest.mark.asyncio
async def test_memory_crud_and_semantic_retrieval():
    # 1. Crear memorias de prueba
    m1 = await memory_service.create_memory(
        content="El usuario es desarrollador de software y trabaja en CallShift.",
        category="project",
        importance=0.9,
        source="explicit_user_request"
    )
    assert m1.id is not None

    m2 = await memory_service.create_memory(
        content="Al usuario le gusta la comida italiana y la pizza.",
        category="interest",
        importance=0.7,
        source="user_manual"
    )

    # 2. Búsqueda semántica relevante para proyecto
    retrieved_project = await memory_retrieval_service.retrieve_relevant_memories(
        query="¿En qué proyecto estoy programando?",
        top_k=2,
        threshold=0.30
    )
    contents = [r.content for r in retrieved_project]
    assert any("CallShift" in c for c in contents)

    # 3. Eliminar una memoria específica
    deleted = memory_service.delete_memory(m2.id)
    assert deleted is True
    assert memory_service.get_memory(m2.id) is None

    # 4. Eliminar memoria de proyecto
    memory_service.delete_memory(m1.id)


def test_memory_rest_api():
    # 1. Crear memoria vía POST /memories
    payload = {
        "content": "El usuario prefiere respuestas breves y directas.",
        "category": "preference",
        "importance": 0.85,
        "source": "user_manual"
    }
    create_res = client.post("/memories", json=payload)
    assert create_res.status_code == 201
    created_data = create_res.json()
    memory_id = created_data["id"]
    assert created_data["category"] == "preference"

    # 2. Listar memorias vía GET /memories
    list_res = client.get("/memories")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1

    # 3. Búsqueda semántica vía GET /memories?search=...
    search_res = client.get("/memories?search=respuestas concisas")
    assert search_res.status_code == 200

    # 4. Eliminar vía DELETE /memories/{id}
    del_res = client.delete(f"/memories/{memory_id}")
    assert del_res.status_code == 200
