import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.perception.types import (
    ComputerContext,
    PrivacySettings,
    ActiveApplicationInfo,
    ActiveWindowInfo,
    UserActivityState,
)
from app.perception.privacy import PrivacyManager
from app.perception.applications import WindowsApplicationProvider
from app.perception.windows import WindowsWindowProvider
from app.perception.activity import WindowsActivityProvider
from app.perception.games import GameDetectionProvider
from app.perception.manager import PerceptionManager
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.schemas.personality import PersonalityTraits


client = TestClient(app)


def test_privacy_manager_filtering():
    pm = PrivacyManager()

    # Por defecto observe_window_title es False
    assert pm.filter_window_title("Secreto - MiProyecto") is None

    # Si se activa, devuelve el título
    pm.update_settings(observe_window_title=True)
    assert pm.filter_window_title("Visual Studio Code - main.py") == "Visual Studio Code - main.py"

    # Si observe_application es False, anonimiza
    pm.update_settings(observe_application=False)
    assert pm.filter_application_name("Visual Studio Code") == "Aplicación del Sistema"


def test_game_detection_provider():
    gp = GameDetectionProvider()

    is_game, name = gp.check_game("VALORANT-Win64-Shipping.exe", "VALORANT")
    assert is_game is True
    assert name == "VALORANT"

    is_game, name = gp.check_game("Code.exe", "Zelda - Visual Studio Code")
    assert is_game is False
    assert name is None


def test_windows_activity_provider():
    ap = WindowsActivityProvider()
    act = ap.get_user_activity(idle_threshold_seconds=300.0)

    assert isinstance(act.is_active, bool)
    assert act.idle_seconds >= 0.0


def test_perception_manager_context():
    pm = PerceptionManager()
    ctx = pm.get_context()

    assert isinstance(ctx, ComputerContext)
    assert ctx.session_duration_seconds >= 0


def test_prompt_builder_with_computer_context():
    traits = PersonalityTraits(friendly=0.8, curiosity=0.7)
    comp_ctx = ComputerContext(
        active_application="Visual Studio Code",
        active_window_title="main.py - Zelda",
        is_user_active=True
    )

    prompt = PersonalityPromptBuilder.build_system_prompt(
        traits=traits,
        computer_context=comp_ctx
    )

    assert "PERCEPCIÓN LOCAL DEL COMPUTADOR" in prompt
    assert "Visual Studio Code" in prompt


def test_perception_rest_api_status_and_context():
    res = client.get("/perception/status")
    assert res.status_code == 200
    data = res.json()
    assert "enabled" in data
    assert "privacy" in data

    ctx_res = client.get("/perception/context")
    assert ctx_res.status_code == 200
    ctx_data = ctx_res.json()
    assert "session_duration_seconds" in ctx_data


def test_perception_rest_api_config_and_screenshot():
    # 1. Configuración inicial
    res = client.get("/perception/config")
    assert res.status_code == 200
    cfg = res.json()
    assert "observe_window_title" in cfg

    # 2. Actualizar configuración
    put_res = client.put("/perception/config", json={
        "observe_window_title": True,
        "allow_screenshot": False
    })
    assert put_res.status_code == 200
    assert put_res.json()["observe_window_title"] is True
    assert put_res.json()["allow_screenshot"] is False

    # 3. Screenshot debe dar 403 Forbidden cuando allow_screenshot=False
    snap_res = client.post("/perception/screenshot")
    assert snap_res.status_code == 403
    assert "desactivada" in snap_res.json()["detail"].lower()
