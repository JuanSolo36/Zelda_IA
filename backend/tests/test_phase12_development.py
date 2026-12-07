import os
import json
import uuid
import tempfile
import asyncio
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.development.types import (
    ProjectInfo,
    ProjectKind,
    DiagnosticReport,
    ErrorDetail,
    ErrorSeverity,
    RepairProposal,
    MAX_REPAIR_ITERATIONS,
)
from app.development.project_detector import ProjectDetector
from app.development.error_analyzer import (
    PytestErrorParser,
    TypeScriptErrorParser,
    ESLintErrorParser,
    ViteBuildErrorParser,
    GenericErrorParser,
    ErrorAnalyzer,
)
from app.development.repair_planner import RepairPlanner
from app.development.verification_loop import VerificationLoop
from app.git.status import GitStatusInspector
from app.git.diff import GitDiffInspector
from app.git.checkpoint import GitCheckpointManager
from app.tools.filesystem.list_files import ListFilesTool
from app.tools.filesystem.search_code import SearchCodeTool
from app.tools.filesystem.analyze_file import AnalyzeFileTool
from app.agent.planner import AgentIntentClassifier, DeterministicPlanner
from app.agent.verifier import TaskVerifier
from app.tools.schemas import ToolExecutionResult
from app.tools.permissions import permission_manager

client = TestClient(app)


@pytest.fixture
def temp_dev_project():
    with tempfile.TemporaryDirectory() as tmpdir:
        # 1. Crear estructura Python
        backend_dir = os.path.join(tmpdir, "backend")
        os.makedirs(backend_dir, exist_ok=True)
        with open(os.path.join(backend_dir, "requirements.txt"), "w", encoding="utf-8") as f:
            f.write("fastapi==0.110.0\npytest==8.1.0\nuvicorn==0.28.0\n")

        app_dir = os.path.join(backend_dir, "app")
        os.makedirs(app_dir, exist_ok=True)
        service_file = os.path.join(app_dir, "auth_service.py")
        with open(service_file, "w", encoding="utf-8") as f:
            f.write("def verify_user(username, password):\n    if username == 'admin':\n        return 500\n    return 200\n")

        tests_dir = os.path.join(backend_dir, "tests")
        os.makedirs(tests_dir, exist_ok=True)
        test_file = os.path.join(tests_dir, "test_auth.py")
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("def test_login():\n    assert False\n")

        # 2. Crear estructura Frontend Node
        frontend_dir = os.path.join(tmpdir, "frontend")
        os.makedirs(frontend_dir, exist_ok=True)
        with open(os.path.join(frontend_dir, "package.json"), "w", encoding="utf-8") as f:
            json.dump({
                "name": "callshift-frontend",
                "scripts": {
                    "build": "vite build",
                    "lint": "eslint .",
                    "typecheck": "tsc --noEmit",
                    "test": "vitest run"
                },
                "dependencies": {
                    "react": "^18.3.1",
                    "vite": "^5.4.0",
                    "typescript": "^5.5.0"
                }
            }, f)

        orig_roots = list(permission_manager.config.allowed_roots)
        if tmpdir not in permission_manager.config.allowed_roots:
            permission_manager.config.allowed_roots.append(tmpdir)

        try:
            yield tmpdir, service_file
        finally:
            permission_manager.config.allowed_roots = orig_roots


def test_project_detector(temp_dev_project):
    tmpdir, _ = temp_dev_project

    info = ProjectDetector.analyze_directory(tmpdir)
    assert info is not None
    assert info.project_type == ProjectKind.FULLSTACK
    assert "React" in info.frameworks
    assert "Vite" in info.frameworks
    assert "FastAPI" in info.frameworks
    assert "Python" in info.languages
    assert "TypeScript" in info.languages
    assert "pytest" in info.test_frameworks
    assert "build" in info.available_scripts
    assert "lint" in info.available_scripts
    assert info.total_test_files >= 1


def test_pytest_error_parser():
    lines = [
        "============================= test session starts =============================",
        "tests/test_auth.py:15: in test_login_invalid_credentials",
        "E   AssertionError: expected 401 received 500",
        "FAILED tests/test_auth.py::test_login_invalid_credentials - AssertionError: expected 401 received 500",
        "=========================== 1 failed in 0.42s ==========================="
    ]

    errors = PytestErrorParser.parse(lines)
    assert len(errors) >= 1
    err = errors[0]
    assert "test_auth.py" in err.file_path
    assert "AssertionError" in err.error_type
    assert "500" in err.message
    assert err.source == "untrusted_project_data"  # Inmunidad de inyección de prompt


def test_typescript_error_parser():
    lines = [
        "src/services/auth.ts(42,15): error TS2322: Type 'string' is not assignable to type 'number'.",
        "src/components/Header.tsx:18:5 - warning TS6133: 'unused' is declared but its value is never read."
    ]

    errors = TypeScriptErrorParser.parse(lines)
    assert len(errors) == 2

    assert errors[0].file_path == "src/services/auth.ts"
    assert errors[0].line_number == 42
    assert errors[0].column_number == 15
    assert errors[0].error_type == "TS2322"
    assert errors[0].severity == ErrorSeverity.TYPE
    assert errors[0].source == "untrusted_project_data"

    assert errors[1].file_path == "src/components/Header.tsx"
    assert errors[1].line_number == 18
    assert errors[1].error_type == "TS6133"
    assert errors[1].severity == ErrorSeverity.WARNING


def test_eslint_and_vite_parsers():
    # ESLint
    es_lines = [
        "src/App.tsx",
        "  45:10  error  'unused' is defined but never used  @typescript-eslint/no-unused-vars"
    ]
    es_errs = ESLintErrorParser.parse(es_lines)
    assert len(es_errs) == 1
    assert es_errs[0].line_number == 45
    assert "no-unused-vars" in es_errs[0].error_type

    # Vite
    vite_lines = [
        "[vite:esbuild] Transform failed with 1 error: unexpected token",
        "error during build: vite build failed"
    ]
    v_errs = ViteBuildErrorParser.parse(vite_lines)
    assert len(v_errs) >= 1
    assert "ViteTransformError" in v_errs[0].error_type or "RollupBuildError" in v_errs[0].error_type


def test_error_analyzer_coordinator_deduplication():
    mixed_lines = [
        "FAILED tests/test_auth.py::test_login - AssertionError: expected 401 received 500",
        "src/services/auth.ts(42,15): error TS2322: Type 'string' is not assignable to type 'number'.",
        "FAILED tests/test_auth.py::test_login - AssertionError: expected 401 received 500"  # Duplicado
    ]

    errors = ErrorAnalyzer.analyze_output(mixed_lines)
    assert len(errors) == 2  # Desduplicado
    assert all(e.source == "untrusted_project_data" for e in errors)


def test_repair_planner_unified_diff(temp_dev_project):
    tmpdir, service_file = temp_dev_project

    diagnostic = DiagnosticReport(
        project_path=tmpdir,
        total_errors=1,
        errors=[
            ErrorDetail(
                file_path="backend/app/auth_service.py",
                line_number=3,
                error_type="AssertionError",
                message="Retorna 500 en lugar de 401"
            )
        ]
    )

    changes = [
        {
            "file_path": "backend/app/auth_service.py",
            "operation": "replace",
            "start_line": 3,
            "end_line": 3,
            "reason": "Retornar 401 en lugar de 500 para credenciales inválidas",
            "proposed_chunk": "        return 401"
        }
    ]

    proposal = RepairPlanner.create_repair_proposal(diagnostic, changes)
    assert proposal is not None
    assert len(proposal.file_changes) == 1
    change = proposal.file_changes[0]
    assert change.diff is not None
    assert "-        return 500" in change.diff
    assert "+        return 401" in change.diff
    assert "pytest_verbose" in proposal.recommended_tests


def test_repair_planner_blocks_sensitive_file(temp_dev_project):
    tmpdir, _ = temp_dev_project

    # Crear archivo .env sensible
    env_file = os.path.join(tmpdir, ".env")
    with open(env_file, "w") as f:
        f.write("SECRET_KEY=12345")

    diagnostic = DiagnosticReport(project_path=tmpdir, total_errors=1)
    changes = [
        {
            "file_path": ".env",
            "operation": "replace",
            "start_line": 1,
            "end_line": 1,
            "proposed_chunk": "SECRET_KEY=changed"
        }
    ]

    proposal = RepairPlanner.create_repair_proposal(diagnostic, changes)
    assert proposal is None  # Rechazado por SensitiveFileGuard


def test_verification_loop_max_3_iterations(temp_dev_project):
    tmpdir, _ = temp_dev_project
    loop = VerificationLoop()
    assert loop.state.iteration == 1

    # Simular iteración 1 fallida
    loop._state.iteration = 1
    # Simular iteración 2 fallida
    loop._state.iteration = 2
    # Simular iteración 3
    loop._state.iteration = 3
    loop.log_event("REPAIR_LIMIT_REACHED", "Límite alcanzado")

    assert loop.state.max_iterations == MAX_REPAIR_ITERATIONS
    assert len(loop.state.event_logs) > 0


@pytest.mark.asyncio
async def test_filesystem_tools(temp_dev_project):
    tmpdir, service_file = temp_dev_project

    # 1. ListFilesTool
    list_tool = ListFilesTool()
    res_list = await list_tool.execute({"directory_path": tmpdir, "max_depth": 3})
    assert res_list.success is True
    assert res_list.data["total_entries"] > 0
    assert any("auth_service.py" in e["path"] for e in res_list.data["entries"])

    # 2. SearchCodeTool
    search_tool = SearchCodeTool()
    res_search = await search_tool.execute({"project_path": tmpdir, "query": "verify_user"})
    assert res_search.success is True
    assert res_search.data["total_matches"] >= 1
    assert "auth_service.py" in res_search.data["matches"][0]["file"]

    # 3. AnalyzeFileTool
    analyze_tool = AnalyzeFileTool()
    res_analyze = await analyze_tool.execute({"file_path": service_file})
    assert res_analyze.success is True
    assert "verify_user" in res_analyze.data["functions"][0]
    assert res_analyze.data["total_lines"] >= 4


def test_git_declarative_inspectors(temp_dev_project):
    tmpdir, _ = temp_dev_project

    # En un directorio sin .git debe devolver estado limpio seguro
    status = GitStatusInspector.get_status(tmpdir)
    assert status.is_clean is True
    assert status.source == "untrusted_project_data"

    diff = GitDiffInspector.get_diff(tmpdir)
    assert diff.diff_content == ""
    assert diff.source == "untrusted_project_data"

    checkpoints = GitCheckpointManager.list_checkpoints(tmpdir)
    assert isinstance(checkpoints, list)


def test_agent_intent_classifier_and_planner_phase12():
    # 1. Analizar proyecto
    text1 = "Zelda, analiza mi proyecto CallShift"
    assert AgentIntentClassifier.is_known_pattern(text1) is True
    plan1 = DeterministicPlanner.plan(text1)
    assert plan1 is not None
    assert plan1.steps[0].tool_name == "detect_project"
    assert plan1.steps[1].tool_name == "diagnose_project"

    # 2. Buscar código
    text2 = "Zelda, busca dónde se utiliza UserService"
    assert AgentIntentClassifier.is_known_pattern(text2) is True
    plan2 = DeterministicPlanner.plan(text2)
    assert plan2 is not None
    assert plan2.steps[0].tool_name == "search_code"
    assert plan2.steps[0].parameters["query"] == "UserService"

    # 3. Git Status
    text3 = "Zelda, cuál es el estado de git"
    assert AgentIntentClassifier.is_known_pattern(text3) is True
    plan3 = DeterministicPlanner.plan(text3)
    assert plan3 is not None
    assert plan3.steps[0].tool_name == "git_status"


@pytest.mark.asyncio
async def test_task_verifier_phase12():
    # Verificación de detect_project
    res_detect = ToolExecutionResult(
        success=True,
        data={"project_name": "CallShift", "frameworks": ["React", "FastAPI"]}
    )
    v_detect = await TaskVerifier.verify_step("detect_project", {}, res_detect)
    assert v_detect.verified is True
    assert "CallShift" in v_detect.details

    # Verificación de search_code
    res_search = ToolExecutionResult(
        success=True,
        data={"total_matches": 5}
    )
    v_search = await TaskVerifier.verify_step("search_code", {}, res_search)
    assert v_search.verified is True
    assert "5 coincidencias" in v_search.details


def test_development_and_git_rest_api(temp_dev_project):
    tmpdir, _ = temp_dev_project

    # 1. POST /development/detect
    det_res = client.post("/development/detect", json={"project_path": tmpdir})
    assert det_res.status_code == 200
    det_data = det_res.json()
    assert det_data["project_type"] == "fullstack"
    assert "React" in det_data["frameworks"]

    # 2. POST /development/search
    srch_res = client.post("/development/search", json={"project_path": tmpdir, "query": "verify_user"})
    assert srch_res.status_code == 200
    assert srch_res.json()["total_matches"] >= 1

    # 3. GET /development/verification-state
    state_res = client.get("/development/verification-state")
    assert state_res.status_code == 200
    assert state_res.json()["max_iterations"] == 3

    # 4. GET /git/status
    git_res = client.get(f"/git/status?repo_dir={tmpdir}")
    assert git_res.status_code == 200
    assert git_res.json()["is_clean"] is True
