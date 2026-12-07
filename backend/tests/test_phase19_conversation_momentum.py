import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.personality.conversation_momentum import ConversationMomentumManager

client = TestClient(app)


def test_conversation_momentum_manager_flow():
    """Verifica el cálculo de momentum y el límite estricto de 2 continuaciones."""
    mgr = ConversationMomentumManager()

    # 1. Usuario inicia conversación sobre videojuegos
    mgr.record_user_turn("Me encantan los juegos de Zelda y Pokémon")
    assert mgr.state.active is True
    assert mgr.state.momentum >= 0.70
    assert mgr.state.continuation_count == 0

    # 2. Silencio muy corto (< 4s) -> No debe continuar
    cont_ok, _ = mgr.evaluate_continuation(elapsed_silence_seconds=2.0)
    assert cont_ok is False

    # 3. Silencio fértil (7s) -> Primera continuación aprobada
    cont_ok_1, dir_1 = mgr.evaluate_continuation(elapsed_silence_seconds=7.0)
    assert cont_ok_1 is True
    assert dir_1 is not None
    assert mgr.state.continuation_count == 1
    assert mgr.state.momentum > 0.0

    # 4. Silencio fértil (8s) -> Segunda continuación aprobada
    cont_ok_2, dir_2 = mgr.evaluate_continuation(elapsed_silence_seconds=8.0)
    assert cont_ok_2 is True
    assert mgr.state.continuation_count == 2

    # 5. Tercer intento de silencio -> BLOQUEADO por límite de seguridad (máx 2)
    cont_ok_3, dir_3 = mgr.evaluate_continuation(elapsed_silence_seconds=9.0)
    assert cont_ok_3 is False
    assert dir_3 is None
    assert mgr.state.momentum == 0.0


def test_evaluate_continuation_api_endpoint():
    """Verifica el endpoint /chat/evaluate-continuation en vivo."""
    session_id = "test-phase19-endpoint"

    # Enviar mensaje que active momentum alto
    client.post("/chat", json={
        "message": "Me encantan los videojuegos retro como Ocarina of Time",
        "session_id": session_id,
        "enable_voice": True
    })

    # Consultar evaluación de continuación
    res = client.post("/chat/evaluate-continuation", json={
        "session_id": session_id,
        "elapsed_silence_seconds": 7.0,
        "enable_voice": True
    }).json()

    assert res.get("should_continue") is True
    assert len(res["data"]["response"]) > 0
    assert "¿en qué puedo ayudarte" not in res["data"]["response"].lower()
