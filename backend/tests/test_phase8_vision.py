import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.perception.vision.types import (
    VisionMode,
    VisionConfig,
    VisualContext,
    VisionStatus,
)
from app.perception.vision.privacy import VisionPrivacyGuard
from app.perception.vision.evaluator import VisionRequirementEvaluator
from app.perception.vision.analyzer import VisionAnalyzer
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.schemas.personality import PersonalityTraits
from app.perception.types import ComputerContext


client = TestClient(app)


def test_vision_requirement_evaluator():
    # Consultas que SÍ requieren visión
    req, _ = VisionRequirementEvaluator.requires_vision("¿Qué ves en mi pantalla?")
    assert req is True

    req, _ = VisionRequirementEvaluator.requires_vision("Zelda, mira mi pantalla")
    assert req is True

    req, _ = VisionRequirementEvaluator.requires_vision("¿Hay algún error en mi código?")
    assert req is True

    req, _ = VisionRequirementEvaluator.requires_vision("¿Qué ves?")
    assert req is True

    # Consultas que NO requieren visión
    req, _ = VisionRequirementEvaluator.requires_vision("¿Qué aplicación tengo abierta?")
    assert req is False

    req, _ = VisionRequirementEvaluator.requires_vision("¿Qué hora es?")
    assert req is False

    req, _ = VisionRequirementEvaluator.requires_vision("Hola Zelda, ¿cómo estás?")
    assert req is False


def test_vision_privacy_guard_sensitive_apps():
    guard = VisionPrivacyGuard(["1password", "bitwarden", "keepass", "banca"])

    # Aplicación segura
    is_safe, _ = guard.is_safe_to_analyze("Visual Studio Code", "main.py - Zelda")
    assert is_safe is True

    # Aplicación sensible bloqueada
    is_safe, reason = guard.is_safe_to_analyze("1Password", "Vault - 1Password")
    assert is_safe is False
    assert "1password" in reason.lower()

    # Ventana bancaria sensible bloqueada
    is_safe, reason = guard.is_safe_to_analyze("Google Chrome", "Portal de Banca Móvil")
    assert is_safe is False
    assert "banca" in reason.lower()


def test_vision_analyzer_mode_off():
    va = VisionAnalyzer(VisionConfig(
        enabled=False,
        mode=VisionMode.OFF,
        allow_screen_capture=False
    ))

    status = va.get_status()
    assert status.enabled is False
    assert status.mode == VisionMode.OFF


def test_prompt_builder_with_visual_context():
    traits = PersonalityTraits(friendly=0.8, curiosity=0.7)
    comp_ctx = ComputerContext(active_application="Visual Studio Code")
    vis_ctx = VisualContext(
        application_observed="Visual Studio Code",
        screen_description="Editor de código mostrando script en Python",
        detected_elements=["editor de código", "terminal"],
        confidence=0.9
    )

    prompt = PersonalityPromptBuilder.build_system_prompt(
        traits=traits,
        computer_context=comp_ctx,
        visual_context=vis_ctx
    )

    assert "ANÁLISIS VISUAL DE PANTALLA" in prompt
    assert "Editor de código mostrando script en Python" in prompt
    assert "editor de código, terminal" in prompt


def test_vision_rest_api_status_and_config():
    # 1. Consultar estado
    res = client.get("/vision/status")
    assert res.status_code == 200
    st = res.json()
    assert "mode" in st
    assert "model" in st

    # 2. Consultar y actualizar configuración
    cfg_res = client.get("/vision/config")
    assert cfg_res.status_code == 200

    put_res = client.put("/vision/config", json={
        "mode": "on_demand",
        "allow_screen_capture": True,
        "cooldown_seconds": 30
    })
    assert put_res.status_code == 200
    updated = put_res.json()
    assert updated["mode"] == "on_demand"
    assert updated["allow_screen_capture"] is True


def test_vision_rest_api_capture_forbidden_when_disabled():
    # Desactivar captura de pantalla
    client.put("/vision/config", json={"allow_screen_capture": False})

    res = client.post("/vision/capture")
    assert res.status_code == 403
    assert "autorizada" in res.json()["detail"].lower()
