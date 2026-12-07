import re
import os
import glob
import json
import logging
from typing import Dict, Any, List, Optional, Tuple

from app.agent.types import (
    TaskPlanProposal,
    StepProposal,
    RiskLevel,
    MAX_STEPS_PER_TASK,
)
from app.tools.registry import tool_registry
from app.agent.safety import AgentSafetyGuard
from app.brain.llm import OllamaProvider

logger = logging.getLogger(__name__)


class AgentIntentClassifier:
    """Clasificador de intenciones para decidir entre planificación determinista o LLM."""

    COMPOSITE_PATTERNS = [
        r"(?:abre|inicia)\s+(?:vs\s*code|vscode).*?(?:abre|revisa|carpeta|proyecto).*?(?:lee|revisa|archivo)",
        r"(?:abre|inicia)\s+(?:vs\s*code|vscode).*?(?:y\s+)?(?:lee|revisa|muestra)\s+(?:el\s+archivo\s+)?([^\n,]+)",
        r"(?:abre|revisa)\s+(?:la\s+carpeta|el\s+proyecto)\s+([^\n,]+)\s+(?:y\s+)?(?:lee|revisa)\s+(?:el\s+archivo\s+)?([^\n,]+)",
        r"(?:ejecuta|corre|pasa)\s+(?:las\s+)?pruebas.*?(?:y\s+)?(?:después|luego|posteriormente)?\s*(?:compila|haz\s+build|construye)",
        r"(?:ejecuta|corre)\s+(?:las\s+)?(?:pruebas|tests)\s+del\s+backend",
        r"(?:compila|haz\s+build|construye)\s+(?:la\s+app\s+o\s+el\s+)?frontend",
        r"(?:ejecuta|corre)\s+(?:pytest|npm\s+test|npm\s+run\s+build)",
        r"(?:analiza|inspecciona|diagnostica)\s+(?:mi\s+)?(?:el\s+)?proyecto\s*([a-zA-Z0-9_\-\.\\]*)",
        r"(?:busca|encuentra)\s+(?:código|referencias|dónde\s+se\s+usa|dónde\s+se\s+utiliza)\s+([^\n,]+)",
        r"(?:estado\s+de\s+git|git\s+status|cómo\s+está\s+git)",
        r"(?:crea|guarda|haz)\s+(?:un\s+)?checkpoint\s*(?:de\s+git)?",
    ]

    @classmethod
    def is_known_pattern(cls, text: str) -> bool:
        lower = text.lower().strip()
        for pat in cls.COMPOSITE_PATTERNS:
            if re.search(pat, lower):
                return True
        return False


class DeterministicPlanner:
    """Planificador determinista seguro basado en reglas y expresiones regulares."""

    DEFAULT_PROJECTS_DIR = r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda"
    ALLOWED_ROOTS = [
        r"C:\Users\JUANB\Desktop",
        r"C:\Users\JUANB\Documents",
        r"C:\Users\JUANB\Projects",
        r"C:\Users\JUANB\.gemini\antigravity\scratch\zelda",
    ]

    @classmethod
    def plan(cls, text: str) -> Optional[TaskPlanProposal]:
        lower = text.lower().strip()

        # 0.0 Caso Desarrollo Fase 12: "analiza mi proyecto [CallShift]"
        m_dev_ana = re.search(r"(?:analiza|inspecciona|diagnostica)\s+(?:mi\s+)?(?:el\s+)?proyecto\s*([a-zA-Z0-9_\-\.\\]*)", lower)
        if m_dev_ana:
            p_name = m_dev_ana.group(1).strip()
            target_dir = cls.DEFAULT_PROJECTS_DIR
            if p_name and p_name != "zelda":
                # Buscar en subcarpetas o en directorios permitidos
                for r in cls.ALLOWED_ROOTS:
                    cand = os.path.join(r, p_name)
                    if os.path.isdir(cand):
                        target_dir = cand
                        break

            return TaskPlanProposal(
                goal=f"Analizar e inspeccionar diagnóstico completo del proyecto '{p_name or 'zelda'}'",
                steps=[
                    StepProposal(
                        tool_name="detect_project",
                        parameters={"project_path": target_dir},
                        reason="Paso 1: Identificar estructura del proyecto, frameworks y dependencias",
                        risk_level=RiskLevel.LOW,
                        requires_confirmation=False
                    ),
                    StepProposal(
                        tool_name="diagnose_project",
                        parameters={"project_path": target_dir, "run_tests": True, "run_build": False},
                        reason="Paso 2: Ejecutar diagnóstico integral de pruebas y comprobar errores",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        # 0.01 Caso Búsqueda de Código Fase 12: "busca dónde se utiliza UserService"
        m_search = re.search(r"(?:busca|encuentra)\s+(?:código|referencias|dónde\s+se\s+usa|dónde\s+se\s+utiliza)\s+([^\n,]+)", text, re.IGNORECASE)
        if m_search:
            sym = m_search.group(1).strip().strip("\"'")
            return TaskPlanProposal(
                goal=f"Buscar referencias y usos del símbolo '{sym}' en el código",
                steps=[
                    StepProposal(
                        tool_name="search_code",
                        parameters={"query": sym, "project_path": cls.DEFAULT_PROJECTS_DIR},
                        reason=f"Buscar apariciones de '{sym}' en archivos del proyecto",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        # 0.02 Caso Git Status Fase 12: "estado de git" o "git status"
        if "git status" in lower or "estado de git" in lower:
            return TaskPlanProposal(
                goal="Consultar estado actual del repositorio Git",
                steps=[
                    StepProposal(
                        tool_name="git_status",
                        parameters={"repo_dir": cls.DEFAULT_PROJECTS_DIR},
                        reason="Consultar archivos modificados y rama actual en Git",
                        risk_level=RiskLevel.LOW,
                        requires_confirmation=False
                    )
                ]
            )

        # 0.03 Caso Git Checkpoint Fase 12: "crea un checkpoint"
        if "checkpoint" in lower:
            return TaskPlanProposal(
                goal="Crear punto de restauración local (checkpoint) en Git",
                steps=[
                    StepProposal(
                        tool_name="git_create_checkpoint",
                        parameters={"repo_dir": cls.DEFAULT_PROJECTS_DIR, "message": "Checkpoint creado por solicitud del usuario"},
                        reason="Crear tag local para permitir rollback seguro",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        # 0. Caso compuesto Fase 11: "Zelda, ejecuta las pruebas del backend y después compila el frontend"
        if ("prueba" in lower or "test" in lower or "pytest" in lower) and ("compila" in lower or "build" in lower):
            backend_dir = os.path.join(cls.DEFAULT_PROJECTS_DIR, "backend")
            frontend_dir = os.path.join(cls.DEFAULT_PROJECTS_DIR, "frontend")

            return TaskPlanProposal(
                goal="Ejecutar pruebas del backend con pytest y compilar aplicación frontend con npm",
                steps=[
                    StepProposal(
                        tool_name="run_safe_command",
                        parameters={
                            "command_id": "pytest_verbose",
                            "working_directory": backend_dir
                        },
                        reason="Paso 1: Ejecutar suite de pruebas de Python en el backend con pytest -v",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    ),
                    StepProposal(
                        tool_name="run_safe_command",
                        parameters={
                            "command_id": "npm_run_build",
                            "working_directory": frontend_dir
                        },
                        reason="Paso 2: Compilar el frontend en bundle de producción con npm run build",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        # 0.1 Caso solo pruebas backend: "ejecuta las pruebas del backend" o "corre pytest"
        if ("prueba" in lower or "test" in lower) and "backend" in lower:
            backend_dir = os.path.join(cls.DEFAULT_PROJECTS_DIR, "backend")
            return TaskPlanProposal(
                goal="Ejecución de pruebas automatizadas del backend",
                steps=[
                    StepProposal(
                        tool_name="run_safe_command",
                        parameters={
                            "command_id": "pytest_verbose",
                            "working_directory": backend_dir
                        },
                        reason="Ejecutar suite de pruebas de Python en el backend con pytest -v",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        # 0.2 Caso solo compilar frontend: "compila el frontend"
        if ("compila" in lower or "build" in lower) and "frontend" in lower:
            frontend_dir = os.path.join(cls.DEFAULT_PROJECTS_DIR, "frontend")
            return TaskPlanProposal(
                goal="Compilación de producción del frontend",
                steps=[
                    StepProposal(
                        tool_name="run_safe_command",
                        parameters={
                            "command_id": "npm_run_build",
                            "working_directory": frontend_dir
                        },
                        reason="Compilar el frontend en bundle de producción con npm run build",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        # 1. Caso: "Abre mi proyecto" sin especificar (caso de ambigüedad / WAITING_FOR_USER)
        if re.search(r"\b(abre|abrir)\s+(mi\s+)?proyecto\b(?!\s+[a-zA-Z0-9_\-\.\\]+)", lower):
            # Buscar carpetas candidatas
            options = ["CallShift", "CallShift_HR", "CallShift_Test", "zelda"]
            return TaskPlanProposal(
                goal="Apertura de proyecto seleccionado por el usuario",
                steps=[
                    StepProposal(
                        tool_name="open_folder",
                        parameters={"path": "{{context.selected_project_path}}"},
                        reason="Abrir la carpeta del proyecto seleccionado en el Explorador",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ],
                requires_user_clarification=True,
                clarification_prompt="He encontrado varios proyectos disponibles. ¿Cuál de ellos deseas abrir?",
                clarification_options=options
            )

        # 2. Caso compuesto 1: "Zelda, abre VS Code, abre mi proyecto CallShift y revisa el README"
        if ("vs code" in lower or "vscode" in lower) and ("proyecto" in lower or "carpeta" in lower) and ("readme" in lower or "archivo" in lower):
            project_name = "zelda"
            m_proj = re.search(r"proyecto\s+([a-zA-Z0-9_\-]+)", text, re.IGNORECASE)
            if m_proj:
                project_name = m_proj.group(1).strip()

            target_folder = os.path.join(r"C:\Users\JUANB\Projects", project_name)
            if not os.path.exists(target_folder):
                target_folder = os.path.join(r"C:\Users\JUANB\.gemini\antigravity\scratch", project_name)
                if not os.path.exists(target_folder):
                    target_folder = cls.DEFAULT_PROJECTS_DIR

            readme_file = os.path.join(target_folder, "README.md")

            steps = [
                StepProposal(
                    tool_name="open_application",
                    parameters={"application": "vscode"},
                    reason="Abrir Visual Studio Code",
                    risk_level=RiskLevel.MEDIUM,
                    requires_confirmation=True
                ),
                StepProposal(
                    tool_name="open_folder",
                    parameters={"path": target_folder},
                    reason=f"Abrir carpeta del proyecto '{project_name}'",
                    risk_level=RiskLevel.MEDIUM,
                    requires_confirmation=True
                ),
                StepProposal(
                    tool_name="read_file",
                    parameters={"path": readme_file},
                    reason="Leer y revisar el archivo README.md del proyecto",
                    risk_level=RiskLevel.MEDIUM,
                    requires_confirmation=True
                )
            ]

            return TaskPlanProposal(
                goal=f"Abrir VS Code, carpeta de proyecto '{project_name}' y revisar README.md",
                steps=steps
            )

        # 3. Caso compuesto 2: "Abre VS Code y lee [archivo]"
        m_code_file = re.search(r"(?:abre|inicia)\s+(?:vs\s*code|vscode).*?(?:y\s+)?(?:lee|revisa)\s+(?:el\s+archivo\s+)?([^\n,]+)", text, re.IGNORECASE)
        if m_code_file:
            raw_path = m_code_file.group(1).strip()
            if not os.path.isabs(raw_path):
                raw_path = os.path.join(cls.DEFAULT_PROJECTS_DIR, raw_path)

            steps = [
                StepProposal(
                    tool_name="open_application",
                    parameters={"application": "vscode"},
                    reason="Abrir Visual Studio Code",
                    risk_level=RiskLevel.MEDIUM,
                    requires_confirmation=True
                ),
                StepProposal(
                    tool_name="read_file",
                    parameters={"path": raw_path},
                    reason=f"Leer archivo '{os.path.basename(raw_path)}'",
                    risk_level=RiskLevel.MEDIUM,
                    requires_confirmation=True
                )
            ]
            return TaskPlanProposal(
                goal=f"Abrir VS Code y leer '{os.path.basename(raw_path)}'",
                steps=steps
            )

        # 4. Acciones simples directas
        if re.search(r"\b(abre|inicia)\s+(vs\s*code|visual\s*studio\s*code|vscode)\b", lower):
            return TaskPlanProposal(
                goal="Abrir Visual Studio Code",
                steps=[
                    StepProposal(
                        tool_name="open_application",
                        parameters={"application": "vscode"},
                        reason="Abrir Visual Studio Code",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        m_mod = re.search(r"\b(modifica|cambia|actualiza|escribe\s+en)\s+(el\s+)?archivo\s+[\"']?([^\"'\n]+)[\"']?\s+(con|para\s+poner)\s+[\"']?([\s\S]+)[\"']?", text, re.IGNORECASE)
        if m_mod:
            fpath = m_mod.group(3).strip()
            if not os.path.isabs(fpath):
                fpath = os.path.join(cls.DEFAULT_PROJECTS_DIR, fpath)
            content = m_mod.group(5).strip()
            return TaskPlanProposal(
                goal=f"Modificar archivo '{os.path.basename(fpath)}'",
                steps=[
                    StepProposal(
                        tool_name="write_file",
                        parameters={"path": fpath, "content": content},
                        reason=f"Guardar cambios en '{os.path.basename(fpath)}'",
                        risk_level=RiskLevel.CRITICAL,
                        requires_confirmation=True
                    )
                ]
            )

        m_folder = re.search(r"\b(abre|abrir)\s+(la\s+)?(carpeta|directorio|folder)\s+[\"']?([^\"'\n]+)[\"']?", text, re.IGNORECASE)
        if m_folder:
            folder = m_folder.group(4).strip()
            if not os.path.isabs(folder):
                folder = os.path.join(cls.DEFAULT_PROJECTS_DIR, folder)
            return TaskPlanProposal(
                goal=f"Abrir carpeta '{os.path.basename(folder)}'",
                steps=[
                    StepProposal(
                        tool_name="open_folder",
                        parameters={"path": folder},
                        reason=f"Abrir carpeta '{folder}' en Explorador",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        m_read = re.search(r"\b(lee|leer|muestra|mostrar)\s+(el\s+)?archivo\s+[\"']?([^\"'\n]+)[\"']?", text, re.IGNORECASE)
        if m_read:
            rf = m_read.group(3).strip()
            if not os.path.isabs(rf):
                rf = os.path.join(cls.DEFAULT_PROJECTS_DIR, rf)
            return TaskPlanProposal(
                goal=f"Leer archivo '{os.path.basename(rf)}'",
                steps=[
                    StepProposal(
                        tool_name="read_file",
                        parameters={"path": rf},
                        reason=f"Leer contenido de '{os.path.basename(rf)}'",
                        risk_level=RiskLevel.MEDIUM,
                        requires_confirmation=True
                    )
                ]
            )

        return None


class LLMTaskPlanner:
    """Planificador con LLM local para solicitudes compuestas o no contempladas en reglas deterministas."""

    def __init__(self, llm_provider: Optional[OllamaProvider] = None):
        self.llm = llm_provider or OllamaProvider()

    async def plan(self, user_request: str) -> Optional[TaskPlanProposal]:
        system_prompt = """Eres el Planificador de Tareas del Agente Zelda.
Tu trabajo es descomponer la solicitud del usuario en una secuencia estructurada de pasos ejecutables.
HERRAMIENTAS VÁLIDAS PERMITIDAS:
- open_application (parameters: {"application": "vscode"})
- open_folder (parameters: {"path": "C:\\ruta\\..."})
- read_file (parameters: {"path": "C:\\ruta\\..."})
- write_file (parameters: {"path": "C:\\ruta\\...", "content": "..."})

REGLAS ESTRICTAS:
1. No inventes herramientas que no estén en la lista.
2. Cada paso debe tener risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL".
3. Devuelve OBLIGATORIAMENTE un JSON con esta estructura exacta:
{
  "goal": "Descripción concisa del objetivo",
  "steps": [
    {
      "tool_name": "nombre_de_herramienta",
      "parameters": {},
      "reason": "Motivo del paso",
      "risk_level": "MEDIUM",
      "requires_confirmation": true
    }
  ]
}
"""
        try:
            raw = await self.llm.generate_response(
                prompt=f"Planifica la siguiente tarea: '{user_request}'",
                system_prompt=system_prompt,
                format_json=True
            )

            data = json.loads(raw)
            proposal = TaskPlanProposal(**data)

            # Validar que no supere el límite de pasos
            if len(proposal.steps) > MAX_STEPS_PER_TASK:
                logger.warning(f"Plan rechazado: excede MAX_STEPS_PER_TASK ({len(proposal.steps)} > {MAX_STEPS_PER_TASK})")
                return None

            # Validar que todas las herramientas existan en ToolRegistry
            for s in proposal.steps:
                safe, msg = AgentSafetyGuard.validate_step_safety(s.tool_name, s.parameters)
                if not safe:
                    logger.warning(f"Paso del plan rechazado por seguridad: {msg}")
                    return None

            return proposal

        except Exception as e:
            logger.error(f"Error en planificación LLM: {e}")
            return None


class TaskPlanner:
    """Planificador híbrido (Determinista + LLM) del Agente Autónomo de Zelda."""

    @classmethod
    async def plan_task(cls, user_request: str) -> Optional[TaskPlanProposal]:
        if not user_request or not user_request.strip():
            return None

        # 1. Intentar planificación determinista rápida y 100% confiable
        det_plan = DeterministicPlanner.plan(user_request)
        if det_plan is not None:
            logger.info(f"Plan generado mediante DeterministicPlanner: '{det_plan.goal}' ({len(det_plan.steps)} pasos)")
            return det_plan

        # 2. Si no coincide, delegar a LLMTaskPlanner
        logger.info("Solicitud compuesta no reconocida en reglas deterministas. Consultando LLMTaskPlanner...")
        llm_planner = LLMTaskPlanner()
        return await llm_planner.plan(user_request)
