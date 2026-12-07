from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.perception.types import (
    PerceptionStatus,
    ComputerContext,
    PrivacySettings,
    PerceptionLogEntry,
)
from app.perception.privacy import privacy_manager
from app.perception.manager import perception_manager
from app.perception.screen import screen_provider

perception_router = APIRouter(prefix="/perception", tags=["perception"])


class UpdatePerceptionConfigRequest(BaseModel):
    enabled: Optional[bool] = None
    observe_active_window: Optional[bool] = None
    observe_application: Optional[bool] = None
    observe_window_title: Optional[bool] = None
    observe_processes: Optional[bool] = None
    allow_screenshot: Optional[bool] = None


@perception_router.get("/status", response_model=PerceptionStatus)
async def get_perception_status():
    """Retorna el estado de percepción local y la aplicación activa actual."""
    return perception_manager.get_status()


@perception_router.get("/context", response_model=ComputerContext)
async def get_computer_context():
    """Retorna el contexto actual del computador."""
    return perception_manager.get_context()


@perception_router.get("/config", response_model=PrivacySettings)
async def get_perception_config():
    """Retorna las políticas de privacidad y configuración de percepción."""
    return privacy_manager.settings


@perception_router.put("/config", response_model=PrivacySettings)
async def update_perception_config(req: UpdatePerceptionConfigRequest):
    """Actualiza las políticas de privacidad y estado del monitor de percepción."""
    if req.enabled is not None:
        perception_manager.enabled = req.enabled

    updated_settings = privacy_manager.update_settings(
        observe_active_window=req.observe_active_window,
        observe_application=req.observe_application,
        observe_window_title=req.observe_window_title,
        observe_processes=req.observe_processes,
        allow_screenshot=req.allow_screenshot
    )
    return updated_settings


@perception_router.get("/logs", response_model=List[PerceptionLogEntry])
async def get_perception_logs(limit: int = 50):
    """Retorna el historial de auditoría de percepción."""
    return perception_manager.get_logs(limit=limit)


@perception_router.post("/screenshot")
async def request_screenshot():
    """
    Solicita una captura de pantalla segura en memoria.
    Bloqueada por defecto a menos que allow_screenshot esté activado explícitamente.
    """
    if not privacy_manager.settings.allow_screenshot:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La captura de pantalla está desactivada en las políticas de privacidad de Zelda."
        )

    img_b64 = screen_provider.capture_screen_base64()
    if not img_b64:
        return {"success": False, "message": "Captura en memoria no disponible en este entorno o vacía."}

    return {"success": True, "image_base64": img_b64}
