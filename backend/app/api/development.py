import os
import logging
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.development.types import ProjectInfo, DiagnosticReport, RepairProposal, RepairLoopState
from app.development.project_detector import ProjectDetector
from app.development.diagnostic_engine import DiagnosticEngine
from app.development.repair_planner import RepairPlanner
from app.development.verification_loop import verification_loop
from app.tools.filesystem.search_code import SearchCodeTool

logger = logging.getLogger(__name__)

development_router = APIRouter(prefix="/development", tags=["Development Assistant"])


class DetectProjectRequest(BaseModel):
    project_path: str


class DiagnoseProjectRequest(BaseModel):
    project_path: str
    run_tests: bool = True
    run_build: bool = False


class ProposeRepairRequest(BaseModel):
    diagnostic_report: DiagnosticReport
    target_changes: List[Dict[str, Any]]
    summary: str = "Propuesta de corrección de errores"
    iteration: int = 1


class VerifyRepairRequest(BaseModel):
    project_path: str
    run_tests: bool = True


class SearchCodeRequest(BaseModel):
    project_path: str
    query: str
    is_regex: bool = False


@development_router.post("/detect", response_model=ProjectInfo)
async def detect_project(request: DetectProjectRequest):
    """Detecta estáticamente el stack y estructura del proyecto."""
    info = ProjectDetector.analyze_directory(request.project_path)
    if not info:
        raise HTTPException(status_code=400, detail=f"No se pudo analizar el directorio: {request.project_path}")
    return info


@development_router.post("/diagnose", response_model=DiagnosticReport)
async def diagnose_project(request: DiagnoseProjectRequest):
    """Ejecuta un diagnóstico controlado del proyecto y extrae errores estructurados."""
    try:
        report = await DiagnosticEngine.diagnose_project(
            project_path=request.project_path,
            run_tests=request.run_tests,
            run_build=request.run_build
        )
        return report
    except Exception as e:
        logger.error(f"Error en diagnóstico: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@development_router.post("/propose-repair", response_model=Optional[RepairProposal])
async def propose_repair(request: ProposeRepairRequest):
    """Genera una propuesta granular de reparación con diffs unificados reales."""
    proposal = RepairPlanner.create_repair_proposal(
        diagnostic=request.diagnostic_report,
        target_changes=request.target_changes,
        summary=request.summary,
        iteration=request.iteration
    )
    if not proposal:
        raise HTTPException(status_code=400, detail="No se pudo generar una propuesta válida de reparación.")
    return proposal


@development_router.post("/verify-repair", response_model=DiagnosticReport)
async def verify_repair(request: VerifyRepairRequest):
    """Verifica el resultado de una reparación en el bucle controlado (máximo 3 iteraciones)."""
    try:
        return await verification_loop.verify_after_repair(
            project_path=request.project_path,
            run_tests=request.run_tests
        )
    except Exception as e:
        logger.error(f"Error en verificación: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@development_router.get("/verification-state", response_model=RepairLoopState)
async def get_verification_state():
    """Retorna el estado actual del bucle de reparación."""
    return verification_loop.state


@development_router.post("/search")
async def search_code(request: SearchCodeRequest):
    """Busca texto o símbolos en el código del proyecto."""
    tool = SearchCodeTool()
    res = await tool.execute({
        "project_path": request.project_path,
        "query": request.query,
        "is_regex": request.is_regex
    })
    if not res.success:
        raise HTTPException(status_code=400, detail=res.error)
    return res.data
