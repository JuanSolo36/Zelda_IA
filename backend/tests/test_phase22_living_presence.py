import pytest
import time
from fastapi.testclient import TestClient
from app.main import app
from app.perception.desktop_observer import DesktopObserver, DesktopAppAdapter
from app.perception.types import ActiveApplicationInfo, ActiveWindowInfo, FactType
from app.personality.conversation_momentum import conversation_momentum, ConversationMomentumManager
from app.personality.proactive_evaluator import ProactiveEvaluator
from app.zelda.state_persistence import state_persistence
from app.zelda.personality_authority import personality_authority

client = TestClient(app)


def test_idle_does_not_generate_unwanted_chat_or_tts():
    """1, 2, 3: Verifica que el estado de reposo no dispare llamadas de chat ni TTS forzado."""
    evaluator = ProactiveEvaluator()
    # En horario o inactividad normal con baja iniciativa, no debe hablar
    decision = evaluator.evaluate(
        relevance=0.2,
        context_confidence=0.5,
        seconds_since_last_interaction=300.0,
        personality_initiative=0.3,
        user_is_busy=True
    )
    assert decision.should_speak is False


def test_desktop_observer_facts_vs_inferences():
    """12: Verifica que DesktopObserver continúe separando estrictamente FACT de INFERENCE."""
    app_info = ActiveApplicationInfo(name="Visual Studio Code", process_name="code.exe")
    win_info = ActiveWindowInfo(title="Live2D - Zelda.ts", app_name="Visual Studio Code", process_name="code.exe")

    facts = DesktopObserver.observe(app_info, win_info, idle_seconds=15.0)
    fact_types = {f.type for f in facts}
    assert FactType.FACT in fact_types
    assert FactType.INFERENCE in fact_types


def test_conversation_momentum_and_no_movement_during_active_conversation():
    """9, 10, 15: Verifica que el momentum controle el diálogo y suspenda el movimiento durante charla."""
    mgr = ConversationMomentumManager()
    mgr.record_user_turn("Me gusta mucho Pokémon")
    assert mgr.state.active is True
    assert mgr.state.momentum >= 0.70

    # Primera continuación válida
    ok, thought = mgr.evaluate_continuation(elapsed_silence_seconds=7.0)
    assert ok is True
    assert thought is not None

    # Segunda continuación válida
    ok_2, _ = mgr.evaluate_continuation(elapsed_silence_seconds=8.0)
    assert ok_2 is True

    # Tercera continuación rechazada por límite estricto
    ok_3, _ = mgr.evaluate_continuation(elapsed_silence_seconds=8.0)
    assert ok_3 is False


def test_no_phantom_greetings_on_session():
    """11: Verifica que las consultas a mitad de sesión no reinicien la conversación con saludos fantasma."""
    session_id = "test-phase22-no-phantom-greetings"

    res = client.post("/chat", json={
        "message": "Me encantan los videojuegos de aventura",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res["success"] is True
    first_resp = res["data"]["response"]
    assert not first_resp.startswith("¡Hola!")

    # Segundo turno en la misma sesión
    res_2 = client.post("/chat", json={
        "message": "¿Qué opinas de Ocarina of Time?",
        "session_id": session_id,
        "enable_voice": True
    }).json()

    assert res_2["success"] is True
    second_resp = res_2["data"]["response"]
    # No debe saludar de nuevo
    assert not second_resp.startswith("¡Hola!")
    assert not second_resp.startswith("Hola ")


def test_personality_authority_and_companion_decision():
    """14: Verifica que PersonalityAuthority gestione decisiones no verbales sin TTS."""
    decision = personality_authority.evaluate_turn("jajaja")
    assert decision["is_fast_non_verbal"] is True
    assert decision["should_synthesize_tts"] is False
    assert decision["response_text"] == "😂"
