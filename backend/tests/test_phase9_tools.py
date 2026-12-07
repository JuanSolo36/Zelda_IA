import os
import tempfile
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tools.schemas import (
    PermissionLevel,
    ToolRequestStatus,
    ToolConfig,
)
from app.tools.security import (
    PathSecurityValidator,
    SensitiveFileGuard,
    AllowedApplicationsValidator,
)
from app.tools.diff import FileDiffService
from app.tools.registry import tool_registry
from app.tools.permissions import PermissionManager
from app.tools.executor import ToolExecutor
from app.tools.planner import ToolPlanner
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.schemas.personality import PersonalityTraits


client = TestClient(app)


@pytest.fixture
def temp_project_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = os.path.join(tmpdir, "main.py")
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("print('Hello Zelda')\n")
        yield tmpdir


def test_allowed_applications_validator():
    # 1. VS Code permitido
    is_allowed, name, exe_path, _ = AllowedApplicationsValidator.resolve_application("vscode")
    assert is_allowed is True
    assert name == "Visual Studio Code"

    # 2. Aplicación no permitida rechazada
    is_allowed, _, _, msg = AllowedApplicationsValidator.resolve_application("malicious_app.exe")
    assert is_allowed is False
    assert "no está en la lista" in msg.lower()


def test_sensitive_file_guard():
    # Bloquear .env y credenciales
    assert SensitiveFileGuard.is_sensitive(".env") is True
    assert SensitiveFileGuard.is_sensitive(".env.local") is True
    assert SensitiveFileGuard.is_sensitive("id_rsa") is True
    assert SensitiveFileGuard.is_sensitive("credentials.json") is True
    assert SensitiveFileGuard.is_sensitive(r"C:\Windows\System32\cmd.exe") is True

    # Archivos seguros permitidos
    assert SensitiveFileGuard.is_sensitive("main.py") is False
    assert SensitiveFileGuard.is_sensitive("README.md") is False


def test_path_security_validator(temp_project_dir):
    config_roots = [temp_project_dir]
    valid_file = os.path.join(temp_project_dir, "main.py")

    # 1. Archivo válido
    ok, msg, abs_path = PathSecurityValidator.validate_path(
        valid_file,
        allowed_roots=config_roots,
        check_exists=True,
        allowed_extensions=[".py", ".md"]
    )
    assert ok is True
    assert abs_path == os.path.realpath(valid_file)

    # 2. Path Traversal bloqueado
    traversal_path = os.path.join(temp_project_dir, r"..\..\Windows\System32")
    ok, msg, _ = PathSecurityValidator.validate_path(
        traversal_path,
        allowed_roots=config_roots
    )
    assert ok is False
    assert "fuera de las ubicaciones" in msg.lower()

    # 3. Extensión no permitida bloqueada
    bin_file = os.path.join(temp_project_dir, "script.bin")
    with open(bin_file, "w") as f:
        f.write("data")
    ok, msg, _ = PathSecurityValidator.validate_path(
        bin_file,
        allowed_roots=config_roots,
        allowed_extensions=[".py", ".md"]
    )
    assert ok is False
    assert "no está permitida" in msg.lower()


def test_file_diff_service():
    old_c = "line 1\nline 2\n"
    new_c = "line 1\nline 2 modified\nline 3\n"

    diff = FileDiffService.generate_unified_diff("app.py", old_c, new_c)
    assert "-line 2" in diff
    assert "+line 2 modified" in diff
    assert "+line 3" in diff


def test_tool_planner():
    # 1. Detectar intención de abrir VS Code
    intent = ToolPlanner.plan_intent("Zelda, abre VS Code por favor")
    assert intent.requires_tool is True
    assert intent.tool_name == "open_application"
    assert intent.parameters.get("application") == "vscode"

    # 2. Detectar intención de abrir carpeta
    intent = ToolPlanner.plan_intent("Abre la carpeta C:\\Users\\JUANB\\Projects")
    assert intent.requires_tool is True
    assert intent.tool_name == "open_folder"

    # 3. Detectar intención de leer archivo
    intent = ToolPlanner.plan_intent("Lee el archivo main.py")
    assert intent.requires_tool is True
    assert intent.tool_name == "read_file"

    # 4. Mensaje ordinario no requiere herramienta
    intent = ToolPlanner.plan_intent("Hola Zelda, ¿cómo estás hoy?")
    assert intent.requires_tool is False


@pytest.mark.asyncio
async def test_permission_manager_and_execution_lifecycle(temp_project_dir):
    cfg = ToolConfig(allowed_roots=[temp_project_dir])
    pm = PermissionManager(config=cfg)

    target_file = os.path.join(temp_project_dir, "test.txt")
    with open(target_file, "w", encoding="utf-8") as f:
        f.write("Initial Content\n")

    # 1. Crear solicitud de lectura (read_file)
    ok, msg, req = pm.create_request(
        tool_name="read_file",
        parameters={"path": target_file},
        reason="Usuario solicitó leer test.txt"
    )
    assert ok is True
    assert req is not None
    assert req.status == ToolRequestStatus.PENDING
    assert req.permission_level == PermissionLevel.READ_CONFIRMATION

    # 2. Ejecutar mediante ToolExecutor (simula aprobación del usuario)
    tool = tool_registry.get_tool(req.tool_name)
    assert tool is not None

    exec_res = await tool.execute(req.parameters, cfg)
    assert exec_res.success is True
    assert "Initial Content" in exec_res.data["content"]

    # 3. Crear solicitud de escritura (write_file) con diff
    ok_w, msg_w, req_w = pm.create_request(
        tool_name="write_file",
        parameters={"path": target_file, "content": "Updated Content by Zelda\n"},
        reason="Actualizar archivo"
    )
    assert ok_w is True
    assert req_w.permission_level == PermissionLevel.CRITICAL_CONFIRMATION
    assert req_w.diff_preview is not None
    assert "-Initial Content" in req_w.diff_preview
    assert "+Updated Content by Zelda" in req_w.diff_preview

    # 4. Rechazar solicitud
    ok_r, _, req_r = pm.reject_request(req_w.request_id)
    assert ok_r is True
    assert req_r.status == ToolRequestStatus.REJECTED


def test_prompt_builder_with_tool_request():
    traits = PersonalityTraits(friendly=0.8, curiosity=0.7)
    pm = PermissionManager()
    _, _, req = pm.create_request("open_application", {"application": "vscode"})

    prompt = PersonalityPromptBuilder.build_system_prompt(
        traits=traits,
        pending_tool_request=req
    )

    assert "SOLICITUD DE ACCIÓN EN EL COMPUTADOR" in prompt
    assert "Visual Studio Code" in prompt


def test_tools_rest_api_endpoints():
    # 1. Listar herramientas
    res = client.get("/tools")
    assert res.status_code == 200
    tools = res.json()
    assert len(tools) >= 4
    tool_names = [t["name"] for t in tools]
    assert "open_application" in tool_names
    assert "open_folder" in tool_names
    assert "read_file" in tool_names
    assert "write_file" in tool_names

    # 2. Estado de herramientas
    status_res = client.get("/tools/status")
    assert status_res.status_code == 200
    assert status_res.json()["tools_enabled"] is True

    # 3. Planificar intención
    plan_res = client.post("/tools/plan", json={"message": "Zelda, abre VS Code"})
    assert plan_res.status_code == 200
    plan_data = plan_res.json()
    assert plan_data["requires_tool"] is True
    assert "request" in plan_data

    req_id = plan_data["request"]["request_id"]

    # 4. Consultar solicitud pendiente
    get_req_res = client.get(f"/tools/requests/{req_id}")
    assert get_req_res.status_code == 200
    assert get_req_res.json()["status"] == "pending"

    # 5. Rechazar solicitud
    rej_res = client.post(f"/tools/requests/{req_id}/reject")
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "rejected"

    # 6. Intentar aprobar una solicitud rechazada debe dar 400 Bad Request
    appr_res = client.post(f"/tools/requests/{req_id}/approve")
    assert appr_res.status_code == 400

    # 7. Consultar auditoría
    audit_res = client.get("/tools/audit")
    assert audit_res.status_code == 200
    assert len(audit_res.json()) > 0
