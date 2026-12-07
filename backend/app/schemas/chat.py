from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class EmotionDetail(BaseModel):
    primary: str = Field("neutral", description="Emoción principal (e.g. curious, happy)")
    secondary: Optional[str] = Field(None, description="Emoción secundaria opcional")
    intensity: float = Field(0.8, ge=0.0, le=1.0, description="Intensidad de la emoción (0.0 a 1.0)")


class AvatarDetail(BaseModel):
    expression: str = Field("smile", description="Expresión facial recomendada")
    gesture: str = Field("idle", description="Gesto corporal recomendado")


class VoiceDetail(BaseModel):
    style: str = Field("neutral", description="Estilo de entonación de voz")
    speed: float = Field(1.0, ge=0.5, le=2.0, description="Velocidad del habla")


class MemoryDetail(BaseModel):
    should_store: bool = Field(False, description="Indica si debe persistir un nuevo recuerdo")
    importance: float = Field(0.0, ge=0.0, le=1.0, description="Nivel de importancia del recuerdo")
    category: Optional[str] = Field(None, description="Categoría (project, preference, personal, general)")


class StructuredResponse(BaseModel):
    """Esquema de respuesta estructurada generado por el cerebro de Zelda."""
    response: str = Field(..., description="Texto de respuesta de Zelda")
    emotion: EmotionDetail = Field(default_factory=EmotionDetail, description="Detalles emocionales")
    avatar: AvatarDetail = Field(default_factory=AvatarDetail, description="Comandos para el avatar")
    voice: VoiceDetail = Field(default_factory=VoiceDetail, description="Parámetros para la síntesis de voz")
    memory: MemoryDetail = Field(default_factory=MemoryDetail, description="Evaluación de memoria")

    @field_validator("emotion", mode="before")
    @classmethod
    def validate_emotion(cls, v):
        if v is None:
            return EmotionDetail()
        if isinstance(v, str):
            return EmotionDetail(primary=v, intensity=0.8)
        return v

    @field_validator("avatar", mode="before")
    @classmethod
    def validate_avatar(cls, v):
        if v is None:
            return AvatarDetail()
        return v

    @field_validator("voice", mode="before")
    @classmethod
    def validate_voice(cls, v):
        if v is None:
            return VoiceDetail()
        return v


from app.schemas.personality import PersonalityTraits


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000, description="Mensaje enviado por el usuario")
    conversation_id: Optional[str] = Field(None, description="Identificador de conversación o sesión")
    session_id: Optional[str] = Field(None, description="Alias para conversation_id")
    personality: Optional[PersonalityTraits] = Field(None, description="Sobrescritura opcional de rasgos de personalidad")
    enable_voice: Optional[bool] = Field(True, description="Indica si se debe sintetizar audio TTS para la respuesta")


class ChatResponse(BaseModel):
    success: bool
    data: StructuredResponse
    session_id: str
    latency_ms: float
    error: Optional[str] = None
    audio_base64: Optional[str] = None
    amplitude_data: Optional[List[float]] = None
    duration_seconds: Optional[float] = None
    format: Optional[str] = "audio/wav"
    pending_tool_request: Optional[dict] = None
    active_agent_task: Optional[dict] = None
    model: Optional[str] = None
    should_speak: Optional[bool] = True
    should_continue: Optional[bool] = None


class EvaluateContinuationRequest(BaseModel):
    session_id: Optional[str] = Field("default", description="Identificador de sesión")
    elapsed_silence_seconds: float = Field(6.0, description="Segundos de silencio transcurridos")
    enable_voice: Optional[bool] = Field(True, description="Indica si debe sintetizar TTS")
