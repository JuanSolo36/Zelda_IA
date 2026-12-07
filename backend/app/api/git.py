import logging
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.git.types import GitStatus, GitDiff, GitCheckpoint
from app.git.status import GitStatusInspector
from app.git.diff import GitDiffInspector
from app.git.checkpoint import GitCheckpointManager

logger = logging.getLogger(__name__)

git_router = APIRouter(prefix="/git", tags=["Git Safe Operations"])


class CreateCheckpointRequest(BaseModel):
    repo_dir: str
    message: str = "Checkpoint automático de Zelda"


class RestoreCheckpointRequest(BaseModel):
    repo_dir: str
    tag_name: str


@git_router.get("/status", response_model=GitStatus)
async def get_git_status(repo_dir: str = Query(..., description="Ruta del repositorio Git")):
    """Consulta archivos modificados, en staging y rama actual en Git."""
    return GitStatusInspector.get_status(repo_dir)


@git_router.get("/diff", response_model=GitDiff)
async def get_git_diff(
    repo_dir: str = Query(..., description="Ruta del repositorio Git"),
    target_file: Optional[str] = Query(None, description="Archivo específico para diff")
):
    """Consulta diferencias locales en el repositorio Git."""
    return GitDiffInspector.get_diff(repo_dir, target_file)


@git_router.post("/checkpoint", response_model=GitCheckpoint)
async def create_checkpoint(request: CreateCheckpointRequest):
    """Crea un checkpoint local (tag ligero) antes de modificaciones."""
    chk = GitCheckpointManager.create_checkpoint(request.repo_dir, request.message)
    if not chk:
        raise HTTPException(status_code=400, detail="No se pudo crear el checkpoint en el repositorio.")
    return chk


@git_router.post("/restore")
async def restore_checkpoint(request: RestoreCheckpointRequest):
    """Restaura el estado de los archivos al checkpoint especificado."""
    ok = GitCheckpointManager.restore_checkpoint(request.repo_dir, request.tag_name)
    if not ok:
        raise HTTPException(status_code=400, detail=f"No se pudo restaurar el checkpoint '{request.tag_name}'.")
    return {"restored": True, "tag_name": request.tag_name}


@git_router.get("/checkpoints", response_model=List[GitCheckpoint])
async def list_checkpoints(repo_dir: str = Query(..., description="Ruta del repositorio Git")):
    """Lista todos los checkpoints creados por Zelda en el repositorio."""
    return GitCheckpointManager.list_checkpoints(repo_dir)
