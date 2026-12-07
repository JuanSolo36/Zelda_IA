import os
import sys
import json
import uuid
import tempfile
import asyncio
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.commands.types import (
    CommandDefinition,
    CommandExecutionRequest,
    CommandExecutionRecord,
    CommandState,
    RiskLevel,
    ProjectType,
    MAX_OUTPUT_BYTES,
)
from app.commands.registry import command_registry, CommandRegistry
from app.commands.validator import CommandSecurityValidator
from app.commands.sandbox import CommandSandbox
from app.commands.output import CommandOutputBuffer
from app.commands.runner import safe_process_runner, SafeProcessRunner
from app.commands.verifier import CommandVerifier
from app.commands.audit import command_audit_logger
from app.commands.executor import command_executor
from app.tools.commands.run_command import RunSafeCommandTool
from app.tools.permissions import permission_manager
from app.agent.types import TaskPlanProposal, StepProposal, TaskState, StepState
from app.agent.orchestrator import AgentOrchestrator
from app.agent.planner import DeterministicPlanner, AgentIntentClassifier

client = TestClient(app)


@pytest.fixture
def temp_command_env():
    with tempfile.TemporaryDirectory() as tmpdir:
        # Crear un proyecto Python simulado
        pyproject_file = os.path.join(tmpdir, "pyproject.toml")
        with open(pyproject_file, "w", encoding="utf-8") as f:
            f.write('[project]\nname = "test-project"\nversion = "0.1.0"\n')

        code_file = os.path.join(tmpdir, "sample.py")
        with open(code_file, "w", encoding="utf-8") as f:
            f.write('def add(a, b):\n    return a + b\n')

        # Crear package.json para Node
        pkg_file = os.path.join(tmpdir, "package.json")
        with open(pkg_file, "w", encoding="utf-8") as f:
            json.dump({
                "name": "test-node",
                "version": "1.0.0",
                "scripts": {
                    "test": "node -e \"console.log('test passed')\"",
                    "build": "node -e \"console.log('building')\"",
                    "lint": "node -e \"console.log('linting')\""
                }
            }, f)

        orig_roots = list(permission_manager.config.allowed_roots)
        if tmpdir not in permission_manager.config.allowed_roots:
            permission_manager.config.allowed_roots.append(tmpdir)

        try:
            yield tmpdir, code_file
        finally:
            permission_manager.config.allowed_roots = orig_roots


def test_command_registry_definitions_and_resolvers():
    # 1. Definiciones existentes
    pytest_def = command_registry.get("pytest_verbose")
    assert pytest_def is not None
    assert pytest_def.executable_type == "python"
    assert "-v" in pytest_def.fixed_args

    # 2. Resolución segura de ejecutable
    python_exe = command_registry.resolve_executable("python")
    assert python_exe is not None
    assert os.path.isfile(python_exe)

    # 3. Validación de scripts npm contra package.json
    with tempfile.TemporaryDirectory() as tmpdir:
        pkg_path = os.path.join(tmpdir, "package.json")
        with open(pkg_path, "w", encoding="utf-8") as f:
            json.dump({"scripts": {"build": "vite build", "malicious": "calc.exe"}}, f)

        # 'build' está en la whitelist y en package.json
        assert command_registry.validate_npm_script(tmpdir, "build") is True
        # 'malicious' NO está en la whitelist aunque esté en package.json
        assert command_registry.validate_npm_script(tmpdir, "malicious") is False
        # 'lint' está en la whitelist pero NO en package.json
        assert command_registry.validate_npm_script(tmpdir, "lint") is False


def test_command_security_validator(temp_command_env):
    tmpdir, _ = temp_command_env

    # 1. Comando inexistente rechazado
    is_valid, msg, defn = CommandSecurityValidator.validate_request(
        command_id="arbitrary_bash_command",
        working_directory=tmpdir
    )
    assert is_valid is False
    assert "no está registrado" in msg

    # 2. Ruta fuera de raíces permitidas rechazada
    is_valid_dir, msg_dir, _ = CommandSecurityValidator.validate_request(
        command_id="pytest_verbose",
        working_directory=r"C:\Windows\System32"
    )
    assert is_valid_dir is False
    assert "Directorio no autorizado" in msg_dir

    # 3. Directorio válido aprobado
    is_valid_ok, msg_ok, defn_ok = CommandSecurityValidator.validate_request(
        command_id="python_compileall",
        working_directory=tmpdir
    )
    assert is_valid_ok is True
    assert defn_ok is not None


def test_command_sandbox_minimal_env():
    # Simular una clave secreta en el entorno padre
    os.environ["SECRET_API_KEY"] = "super_secret_12345"
    os.environ["DATABASE_PASSWORD"] = "secret_db_pass"

    env = CommandSandbox.build_minimal_env(
        working_directory=r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda",
        project_type=ProjectType.PYTHON
    )

    # Las variables secretas del padre NO deben copiarse al sandbox
    assert "SECRET_API_KEY" not in env
    assert "DATABASE_PASSWORD" not in env

    # Las variables indispensables del sistema sí deben existir
    assert "SYSTEMROOT" in env or "WINDIR" in env
    assert "PATH" in env
    assert env.get("PYTHONUNBUFFERED") == "1"


def test_command_output_buffer_sanitization_and_truncation():
    buf = CommandOutputBuffer(max_bytes=1000)

    # 1. Sanitización de secretos en tiempo real
    line_with_key = "Connecting with api_key=sk-1234567890abcdef1234567890 and token: ghp_12345678901234567890"
    chunk, is_trunc = buf.append("stdout", line_with_key)

    assert "sk-1234567890abcdef" not in chunk.text
    assert "[REDACTED" in chunk.text
    assert is_trunc is False

    # 2. Límite de bytes y truncamiento controlado
    large_line = "A" * 600
    buf.append("stdout", large_line)
    chunk2, is_trunc2 = buf.append("stdout", large_line)

    assert is_trunc2 is True
    assert buf.output_truncated is True
    assert "[AVISO: Salida truncada" in buf.get_full_stdout()


@pytest.mark.asyncio
async def test_safe_execution_compileall(temp_command_env):
    tmpdir, _ = temp_command_env

    req = CommandExecutionRequest(
        command_id="python_compileall",
        working_directory=tmpdir
    )

    ok, msg, record = await command_executor.execute_command(req)
    assert ok is True
    assert record.state == CommandState.COMPLETED
    assert record.exit_code == 0
    assert record.duration_ms is not None
    assert record.verification is not None
    assert record.verification.verified is True


@pytest.mark.asyncio
async def test_command_verification_pytest():
    # Simular registro con salida típica de pytest
    record = CommandExecutionRecord(
        command_id="pytest_verbose",
        working_directory=r"C:\Projects\test",
        state=CommandState.COMPLETED,
        exit_code=0,
        stdout_lines=[
            "============================= test session starts =============================",
            "tests/test_main.py::test_one PASSED [ 50%]",
            "tests/test_main.py::test_two PASSED [100%]",
            "======================= 2 passed in 1.23s ======================="
        ]
    )
    definition = command_registry.get("pytest_verbose")
    verif = CommandVerifier.verify(record, definition)

    assert verif.verified is True
    assert verif.passed_tests == 2
    assert "2 tests pasaron" in verif.details


@pytest.mark.asyncio
async def test_command_verification_npm_build(temp_command_env):
    tmpdir, _ = temp_command_env
    dist_dir = os.path.join(tmpdir, "dist")
    os.makedirs(dist_dir, exist_ok=True)
    with open(os.path.join(dist_dir, "index.html"), "w") as f:
        f.write("<html></html>")

    record = CommandExecutionRecord(
        command_id="npm_run_build",
        working_directory=tmpdir,
        state=CommandState.COMPLETED,
        exit_code=0,
        stdout_lines=["vite building...", "dist/index.html created", "built in 2.0s"]
    )
    definition = command_registry.get("npm_run_build")
    verif = CommandVerifier.verify(record, definition)

    assert verif.verified is True
    assert "dist" in verif.artifacts_found


@pytest.mark.asyncio
async def test_command_cancellation():
    # Creamos un runner aislado para prueba de cancelación
    runner = SafeProcessRunner()
    definition = CommandDefinition(
        command_id="python_sleep",
        title="Sleep Test",
        description="Dormir proceso",
        executable_type="python",
        fixed_args=["-c", "import time; time.sleep(10)"],
        timeout_seconds=30
    )
    record = CommandExecutionRecord(
        command_id="python_sleep",
        working_directory=r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda\backend",
        state=CommandState.PENDING
    )

    # Lanzar tarea en background y cancelar inmediatamente
    exec_task = asyncio.create_task(runner.execute(record, definition))
    await asyncio.sleep(0.3)
    assert runner.is_running is True

    # Cancelar proceso
    cancel_ok = await runner.cancel(cancelled_by="test_user")
    assert cancel_ok is True

    result_record = await exec_task
    assert result_record.state == CommandState.CANCELLED
    assert runner.is_running is False


@pytest.mark.asyncio
async def test_command_timeout():
    runner = SafeProcessRunner()
    definition = CommandDefinition(
        command_id="python_timeout_test",
        title="Timeout Test",
        description="Dormir más que el timeout",
        executable_type="python",
        fixed_args=["-c", "import time; time.sleep(5)"],
        timeout_seconds=1  # 1 segundo de timeout
    )
    record = CommandExecutionRecord(
        command_id="python_timeout_test",
        working_directory=r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda\backend",
        state=CommandState.PENDING
    )

    result = await runner.execute(record, definition)
    assert result.state == CommandState.TIMEOUT
    assert "superó el tiempo límite" in (result.error or "")


def test_agent_intent_classifier_and_deterministic_planner_commands():
    text = "Zelda, ejecuta las pruebas del backend y después compila el frontend"
    assert AgentIntentClassifier.is_known_pattern(text) is True

    plan = DeterministicPlanner.plan(text)
    assert plan is not None
    assert len(plan.steps) == 2
    assert plan.steps[0].tool_name == "run_safe_command"
    assert plan.steps[0].parameters["command_id"] == "pytest_verbose"
    assert plan.steps[1].tool_name == "run_safe_command"
    assert plan.steps[1].parameters["command_id"] == "npm_run_build"


@pytest.mark.asyncio
async def test_agent_sequential_command_step_approval(temp_command_env):
    tmpdir, _ = temp_command_env
    conv_id = f"conv-cmd-{uuid.uuid4()}"

    proposal = TaskPlanProposal(
        goal="Test sequential command execution",
        steps=[
            StepProposal(
                tool_name="run_safe_command",
                parameters={"command_id": "python_compileall", "working_directory": tmpdir},
                reason="Paso 1: Compilar sintaxis Python"
            )
        ]
    )

    orch = AgentOrchestrator()
    ok, msg, task = await orch.create_and_plan_task(proposal=proposal, conversation_id=conv_id)
    assert ok is True
    assert task.state == TaskState.WAITING_APPROVAL

    # Aprobar paso 1
    step_id = task.steps[0].id
    ok_appr, msg_appr, updated_task = await orch.approve_step(task.id, step_id)
    assert ok_appr is True
    assert updated_task.steps[0].state == StepState.COMPLETED
    assert updated_task.state == TaskState.COMPLETED


def test_commands_rest_api(temp_command_env):
    tmpdir, _ = temp_command_env

    # 1. Listar definiciones
    defs_res = client.get("/commands/definitions")
    assert defs_res.status_code == 200
    defs = defs_res.json()
    assert len(defs) >= 4
    assert any(d["command_id"] == "pytest_verbose" for d in defs)

    # 2. Ejecutar comando vía API
    exec_res = client.post(
        "/commands/execute",
        json={"command_id": "python_compileall", "working_directory": tmpdir}
    )
    assert exec_res.status_code == 200
    data = exec_res.json()
    assert data["state"] == "COMPLETED"
    assert data["exit_code"] == 0

    execution_id = data["id"]

    # 3. Consultar ejecución por ID
    get_res = client.get(f"/commands/executions/{execution_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == execution_id

    # 4. Consultar auditoría
    audit_res = client.get("/commands/audit")
    assert audit_res.status_code == 200
    assert len(audit_res.json()) > 0
