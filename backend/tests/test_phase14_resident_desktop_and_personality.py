import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.personality.response_policy import ResponsePolicyAnalyzer, UserIntentType
from app.personality.bot_score import BotScoreEvaluator
from app.personality.conversation_engine import conversation_engine
from app.perception.types import PerceptionFact, FactType

client = TestClient(app)


def test_response_policy_classification():
    """Verifica que la política clasifique correctamente las intenciones sin preguntas forzadas."""
    p_greet = ResponsePolicyAnalyzer.analyze("Hola Zelda")
    assert p_greet.intent_type == UserIntentType.GREETING
    assert p_greet.should_ask_question is False

    p_laugh = ResponsePolicyAnalyzer.analyze("jajaja")
    assert p_laugh.intent_type == UserIntentType.LAUGHTER
    assert p_laugh.should_ask_question is False

    p_frust = ResponsePolicyAnalyzer.analyze("Estoy cansado de que esto no funcione")
    assert p_frust.intent_type == UserIntentType.FRUSTRATION
    assert p_frust.should_ask_question is False

    p_succ = ResponsePolicyAnalyzer.analyze("Por fin conseguí que funcione el micrófono")
    assert p_succ.intent_type == UserIntentType.SUCCESS
    assert p_succ.should_ask_question is False


def test_bot_score_evaluator():
    """Verifica que el BotScore penalice clichés corporativos y acepte respuestas naturales."""
    # Cliché corporativo -> Penalizado
    res_bot = BotScoreEvaluator.evaluate("¡Hola! ¿En qué puedo ayudarte hoy?", "greeting")
    assert res_bot.is_bot_like is True
    assert res_bot.bot_score >= 0.8

    # Respuesta natural de compañera -> Aprobada
    res_human = BotScoreEvaluator.evaluate("Uff... entonces hoy toca ir con calma 😌.", "casual_statement")
    assert res_human.is_bot_like is False
    assert res_human.bot_score == 0.0


def test_perception_facts_separation():
    """Verifica la separación estricta de Hechos e Inferencias."""
    fact = PerceptionFact(type=FactType.FACT, content="Visual Studio Code está en primer plano.", confidence=1.0)
    inference = PerceptionFact(type=FactType.INFERENCE, content="Probablemente estás programando en Python.", confidence=0.85)

    assert fact.type.value == "FACT"
    assert inference.type.value == "INFERENCE"
    assert fact.confidence == 1.0
    assert inference.confidence < 1.0


def test_multi_turn_natural_conversation():
    """Verifica un diálogo real donde Zelda reacciona sin convertir cada turno en una entrevista."""
    session_id = "test-phase14-flow"

    # Turno 1: Saludo
    r1 = client.post("/chat", json={"message": "Hola Zelda", "session_id": session_id}).json()
    assert r1["success"] is True
    t1 = r1["data"]["response"]
    assert "¿en qué puedo ayudarte" not in t1.lower()
    assert "¿cómo puedo ayudarte" not in t1.lower()

    # Turno 2: Comentario de cansancio
    r2 = client.post("/chat", json={"message": "Hoy estoy bastante cansado.", "session_id": session_id}).json()
    assert r2["success"] is True
    t2 = r2["data"]["response"]
    assert "administrador" not in t2.lower()

    # Turno 3: Éxito
    r3 = client.post("/chat", json={"message": "Pero por fin arreglé el audio.", "session_id": session_id}).json()
    assert r3["success"] is True
    t3 = r3["data"]["response"]
    assert len(t3) > 0
