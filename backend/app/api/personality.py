import logging
from fastapi import APIRouter, HTTPException, Query
from app.schemas.personality import (
    PersonalityTraits,
    PersonalityProfile,
    PersonalityAuditHistoryResponse,
    EvolutionSettingsRequest
)
from app.core.constants import DEFAULT_PERSONALITY_TRAITS
from app.personality.manager import personality_manager
from app.personality.traits import ORIGINAL_PERSONALITY_TRAITS

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/personality", tags=["Personality"])


@router.get("", response_model=PersonalityProfile, summary="Obtener perfil completo de personalidad")
async def get_personality_profile():
    """Retorna el perfil completo de personalidad actual, rasgos originales y configuración."""
    return personality_manager.get_profile()


@router.put("", response_model=PersonalityTraits, summary="Actualizar rasgos de personalidad manualmente")
async def update_personality(traits: PersonalityTraits):
    """Actualiza manualmente los rasgos de personalidad y los registra en la auditoría."""
    return personality_manager.update_traits(
        new_traits=traits,
        reason="Ajuste manual desde la interfaz de usuario",
        automatic=False
    )


@router.post("/restore", response_model=PersonalityTraits, summary="Restaurar personalidad original de fábrica")
async def restore_personality():
    """Restaura todos los rasgos a los valores iniciales de fábrica."""
    return personality_manager.restore_original_traits()


@router.put("/evolution", summary="Activar o desactivar evolución automática")
async def toggle_evolution(settings: EvolutionSettingsRequest):
    """Configura si Zelda adapta sus rasgos de manera gradual automáticamente."""
    enabled = personality_manager.set_auto_evolution(settings.personality_evolution_enabled)
    return {
        "success": True,
        "personality_evolution_enabled": enabled,
        "message": f"Evolución automática {'activada' if enabled else 'desactivada'}."
    }


@router.get("/history", response_model=PersonalityAuditHistoryResponse, summary="Obtener historial de auditoría de cambios")
async def get_personality_history(limit: int = Query(50, ge=1, le=200)):
    """Retorna la lista cronológica de todos los cambios de personalidad registrados (manuales y automáticos)."""
    logs = personality_manager.get_audit_history(limit=limit)
    return PersonalityAuditHistoryResponse(
        success=True,
        changes=logs,
        total=len(logs)
    )


@router.get("/defaults", response_model=PersonalityTraits, summary="Obtener rasgos por defecto")
async def get_default_personality():
    """Retorna los valores constantes iniciales."""
    return ORIGINAL_PERSONALITY_TRAITS
