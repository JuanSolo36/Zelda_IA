import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class PersonalityTraits(BaseModel):
    friendly: float = Field(0.85, ge=0.0, le=1.0, description="Amigabilidad")
    curiosity: float = Field(0.90, ge=0.0, le=1.0, description="Curiosidad")
    empathy: float = Field(0.85, ge=0.0, le=1.0, description="Empatía")
    humor: float = Field(0.70, ge=0.0, le=1.0, description="Humor")
    confidence: float = Field(0.65, ge=0.0, le=1.0, description="Confianza")
    energy: float = Field(0.70, ge=0.0, le=1.0, description="Energía")
    formality: float = Field(0.20, ge=0.0, le=1.0, description="Formalidad")
    sarcasm: float = Field(0.35, ge=0.0, le=1.0, description="Sarcasmo amable")


class PersonalityState(BaseModel):
    """Estado interno dinámico y contextual de Zelda para determinar iniciativa y presencia."""
    mood: str = Field("playful", description="Estado de ánimo actual (playful, calm, excited, curious, empathetic, focused)")
    energy: float = Field(0.75, ge=0.0, le=1.0, description="Nivel de energía")
    curiosity: float = Field(0.85, ge=0.0, le=1.0, description="Nivel de curiosidad")
    playfulness: float = Field(0.70, ge=0.0, le=1.0, description="Nivel de picardía / juego")
    affection: float = Field(0.80, ge=0.0, le=1.0, description="Cercanía y cariño con el usuario")
    confidence: float = Field(0.75, ge=0.0, le=1.0, description="Confianza")
    attention: float = Field(0.85, ge=0.0, le=1.0, description="Foco y atención")
    current_topic: Optional[str] = None
    recent_topics: List[str] = Field(default_factory=list)
    last_interaction: Optional[datetime.datetime] = None
    user_is_busy: bool = False
    user_is_idle: bool = False


class PersonalityProfile(BaseModel):
    id: str = "default"
    name: str = "Zelda"
    auto_evolution: bool = True
    version: int = 1
    traits: PersonalityTraits = Field(default_factory=PersonalityTraits)
    original_traits: PersonalityTraits = Field(default_factory=PersonalityTraits)
    state: PersonalityState = Field(default_factory=PersonalityState)
    created_at: Optional[datetime.datetime] = None
    updated_at: Optional[datetime.datetime] = None


class PersonalityChangeLog(BaseModel):
    id: str
    trait: str
    old_value: float
    new_value: float
    reason: str
    evidence: Optional[str] = None
    confidence: float = 1.0
    automatic: bool = False
    created_at: datetime.datetime


class PersonalityAuditHistoryResponse(BaseModel):
    success: bool
    changes: List[PersonalityChangeLog]
    total: int


class EvolutionSettingsRequest(BaseModel):
    personality_evolution_enabled: bool = Field(..., description="Activar o desactivar evolución automática")
