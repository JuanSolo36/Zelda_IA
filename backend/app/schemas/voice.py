from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class STTTranscriptionResponse(BaseModel):
    success: bool = True
    text: str
    language: str = "es"
    confidence: float = 1.0
    duration_seconds: float = 0.0


class TTSSynthesisRequest(BaseModel):
    text: str = Field(..., description="Texto a sintetizar en audio")
    voice: Optional[str] = Field(None, description="Identificador o nombre de la voz")
    speed: Optional[float] = Field(1.0, ge=0.5, le=2.0, description="Velocidad de reproducción")


class TTSSynthesisResponse(BaseModel):
    success: bool = True
    audio_base64: str
    format: str = "audio/wav"
    sample_rate: int = 22050
    duration_seconds: float = 0.0
    amplitude_data: List[float] = Field(default_factory=list, description="Curva de amplitud normalizada (0.0-1.0) para sincronización con el avatar")


class VoiceChatResponse(BaseModel):
    success: bool = True
    user_text: str
    session_id: str
    assistant_data: Dict[str, Any]
    audio_base64: str
    format: str = "audio/wav"
    sample_rate: int = 22050
    duration_seconds: float = 0.0
    amplitude_data: List[float] = Field(default_factory=list)
    latency_ms: float = 0.0


class VoiceStatusResponse(BaseModel):
    stt_enabled: bool
    stt_provider: str
    stt_model: str
    tts_enabled: bool
    tts_engine: str
    tts_voice: str
    available_voices: List[Dict[str, str]]
