import logging
import asyncio
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

from app.development.types import (
    DiagnosticReport,
    RepairProposal,
    RepairLoopState,
    MAX_REPAIR_ITERATIONS,
)
from app.development.diagnostic_engine import DiagnosticEngine
from app.api.websocket import ws_manager

logger = logging.getLogger(__name__)


class VerificationLoop:
    """Controlador del ciclo autónomo de reparación con límite estricto de 3 iteraciones."""

    def __init__(self):
        self._state: RepairLoopState = RepairLoopState()

    @property
    def state(self) -> RepairLoopState:
        return self._state

    def reset(self):
        self._state = RepairLoopState()

    def log_event(self, event_name: str, details: str = ""):
        entry = f"[{event_name}] {details}".strip()
        self._state.event_logs.append(entry)
        logger.info(f"VerificationLoop Event: {entry}")
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(ws_manager.broadcast("repair.event", {
                    "event": event_name,
                    "details": details,
                    "iteration": self._state.iteration
                }))
        except Exception:
            pass

    async def verify_after_repair(
        self,
        project_path: str,
        run_tests: bool = True
    ) -> DiagnosticReport:
        """Ejecuta el diagnóstico de verificación tras aplicar una reparación aprobada."""
        self.log_event("REPAIR_VERIFICATION_STARTED", f"Verificando iteración {self._state.iteration}/{MAX_REPAIR_ITERATIONS}")
        
        diag = await DiagnosticEngine.diagnose_project(project_path, run_tests=run_tests)
        self._state.diagnostic_history.append(diag)

        if diag.tests_ok and diag.build_ok and diag.total_errors == 0:
            self._state.is_completed = True
            self._state.is_active = False
            self.log_event("REPAIR_VERIFICATION_COMPLETED", "Todos los errores han sido resueltos exitosamente.")
        else:
            if self._state.iteration >= MAX_REPAIR_ITERATIONS:
                self._state.limit_reached = True
                self._state.is_active = False
                self.log_event("REPAIR_LIMIT_REACHED", f"Límite de {MAX_REPAIR_ITERATIONS} iteraciones alcanzado sin resolver todos los errores. Requiere intervención del usuario.")
            else:
                self._state.iteration += 1
                self.log_event("REPAIR_ITERATION_STARTED", f"Iniciando siguiente iteración {self._state.iteration}/{MAX_REPAIR_ITERATIONS}")

        return diag


verification_loop = VerificationLoop()
