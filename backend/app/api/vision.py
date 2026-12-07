import base64
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.perception.vision.types import (
    VisionStatus,
    VisionConfig,
    VisionMode,
    VisualContext,
    VisionAnalysisResponse,
)
from app.perception.vision.analyzer import vision_analyzer

vision_router = APIRouter(prefix="/vision", tags=["vision"])


class UpdateVisionConfigRequest(BaseModel):
    enabled: Optional[bool] = None
    mode: Optional[VisionMode] = None
    model: Optional[str] = None
    allow_screen_capture: Optional[bool] = None
    cooldown_seconds: Optional[int] = None
    sensitive_applications: Optional[List[str]] = None


class AnalyzeScreenRequest(BaseModel):
    prompt: Optional[str] = None
    force: bool = False


@vision_router.get("/status", response_model=VisionStatus)
async def get_vision_status():
    """Retorna el estado actual de la visión local de pantalla y el último contexto analizado."""
    return vision_analyzer.get_status()


@vision_router.get("/config", response_model=VisionConfig)
async def get_vision_config():
    """Retorna la configuración actual del subsistema de visión."""
    return vision_analyzer.config


@vision_router.put("/config", response_model=VisionConfig)
async def update_vision_config(req: UpdateVisionConfigRequest):
    """Actualiza la configuración de visión, modos y lista de aplicaciones sensibles."""
    updated = vision_analyzer.update_config(
        enabled=req.enabled,
        mode=req.mode,
        model=req.model,
        allow_screen_capture=req.allow_screen_capture,
        cooldown_seconds=req.cooldown_seconds,
        sensitive_applications=req.sensitive_applications
    )
    return updated


@vision_router.post("/analyze", response_model=VisionAnalysisResponse)
async def analyze_screen_now(req: AnalyzeScreenRequest = AnalyzeScreenRequest()):
    """
    Ejecuta un análisis visual de la pantalla actual en memoria RAM.
    Respeta el modo de visión (debe estar en 'on_demand' o 'proactive') y el guardián de privacidad.
    """
    if vision_analyzer.config.mode == VisionMode.OFF:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La visión de pantalla está desactivada (Modo OFF). Activa 'Bajo demanda' o 'Proactiva' primero."
        )

    response = await vision_analyzer.analyze_screen(prompt=req.prompt, force=req.force)

    if not response.success and response.blocked_reason:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=response.error
        )

    return response


@vision_router.post("/describe")
async def describe_screen(req: AnalyzeScreenRequest = AnalyzeScreenRequest()):
    """Retorna una descripción textual breve en español de lo visible en pantalla."""
    response = await vision_analyzer.analyze_screen(prompt=req.prompt, force=req.force)
    if not response.success:
        return {
            "success": False,
            "description": "No se pudo analizar la pantalla.",
            "error": response.error,
            "blocked_reason": response.blocked_reason
        }
    return {
        "success": True,
        "description": response.context.screen_description if response.context else "",
        "application": response.context.application_observed if response.context else None,
        "latency_ms": response.context.analysis_latency_ms if response.context else 0.0
    }


@vision_router.post("/capture")
async def capture_screen_preview():
    """
    Retorna una captura temporal en memoria Base64 para vista previa del usuario.
    Solo disponible si allow_screen_capture está activado.
    """
    if not vision_analyzer.config.allow_screen_capture:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La captura de pantalla no está autorizada en la configuración de visión."
        )

    jpeg_bytes, err = vision_analyzer.capture_screen_in_ram()
    if not jpeg_bytes:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Fallo al capturar pantalla: {err}"
        )

    b64_str = base64.b64encode(jpeg_bytes).decode("utf-8")
    return {
        "success": True,
        "format": "image/jpeg",
        "image_base64": b64_str
    }
