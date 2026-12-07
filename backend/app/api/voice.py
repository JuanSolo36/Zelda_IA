import logging
import urllib.request
import json
from typing import Optional, Dict, Any
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from app.core.config import settings
from app.schemas.voice import (
    STTTranscriptionResponse,
    TTSSynthesisRequest,
    TTSSynthesisResponse,
    VoiceChatResponse,
    VoiceStatusResponse
)
from app.voice.pipeline import voice_pipeline
from app.voice.tts import tts_provider
from app.voice.stt import STTError
from app.voice.tts import TTSError
from app.voice.audio_normalizer import AudioNormalizer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["Voice"])


@router.post("/transcribe", response_model=STTTranscriptionResponse, summary="Transcribir audio a texto (STT)")
async def transcribe_audio(
    file: UploadFile = File(..., description="Archivo de audio del micrófono (WAV/WebM/MP3)"),
    language: Optional[str] = Form(None, description="Código de idioma (ej. 'es')")
):
    """Convierte el archivo de audio enviado por el micrófono del usuario a texto estructurado."""
    if not settings.STT_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El motor de reconocimiento de voz (STT) está desactivado en la configuración."
        )

    try:
        audio_bytes = await file.read()
        format_hint = AudioNormalizer.detect_format_hint(audio_bytes)
        logger.info(f"[ZELDA][STT] Transcribe requested: filename='{file.filename}' mime='{file.content_type}' hint='{format_hint}' bytes={len(audio_bytes)}")

        if not audio_bytes or len(audio_bytes) < 100:
            return STTTranscriptionResponse(
                success=True,
                text="",
                language="es",
                confidence=0.0,
                duration_seconds=0.0
            )

        result = await voice_pipeline.transcribe_audio(audio_bytes, language=language)
        return result
    except STTError as e:
        logger.error(f"[ZELDA][STT] Error en STT /voice/transcribe: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/synthesize", response_model=TTSSynthesisResponse, summary="Sintetizar texto a audio (TTS)")
async def synthesize_text(request: TTSSynthesisRequest):
    """Convierte texto en audio WAV codificado en Base64 con datos de amplitud para el avatar."""
    if not settings.TTS_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El motor de síntesis de voz (TTS) está desactivado en la configuración."
        )

    try:
        logger.info(f"[ZELDA][TTS] Synthesis requested for: '{request.text[:60]}...'")
        result = await voice_pipeline.synthesize_text(
            text=request.text,
            voice=request.voice,
            speed=request.speed
        )
        return result
    except TTSError as e:
        logger.error(f"[ZELDA][TTS] Error en TTS /voice/synthesize: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/chat", response_model=VoiceChatResponse, summary="Conversación completa por voz (Audio -> STT -> Brain -> TTS -> Audio)")
async def voice_chat_turn(
    file: UploadFile = File(..., description="Grabación del micrófono del usuario"),
    session_id: str = Form("default", description="ID de sesión de conversación"),
    language: Optional[str] = Form(None, description="Idioma del audio")
):
    """
    Pipeline unificado de voz:
    Recibe la grabación de audio, normaliza con AudioNormalizer, transcribe con Faster-Whisper,
    consulta a ZeldaBrain y sintetiza la respuesta con envolvente de amplitud para lip-sync.
    """
    try:
        audio_bytes = await file.read()
        format_hint = AudioNormalizer.detect_format_hint(audio_bytes)
        logger.info(
            f"[ZELDA][STT] Received voice chat: filename='{file.filename}' mime='{file.content_type}' "
            f"format_hint='{format_hint}' bytes={len(audio_bytes)} session='{session_id}'"
        )

        if not audio_bytes or len(audio_bytes) < 100:
            return VoiceChatResponse(
                success=True,
                user_text="[Audio vacío]",
                session_id=session_id,
                assistant_data={
                    "response": "¿Puedes repetir? No logré escucharte con claridad.",
                    "emotion": {"primary": "curious", "intensity": 0.7},
                    "avatar": {"expression": "curious_tilt", "gesture": "idle"},
                    "voice": {"style": "neutral", "speed": 1.0}
                },
                audio_base64="",
                format="audio/wav",
                sample_rate=16000,
                duration_seconds=0.0,
                amplitude_data=[],
                latency_ms=0.0
            )

        result = await voice_pipeline.process_voice_turn(
            audio_data=audio_bytes,
            session_id=session_id,
            language=language
        )
        return VoiceChatResponse(**result)

    except Exception as e:
        logger.error(f"[ZELDA][VOICE] Error en pipeline unificado de voz /voice/chat: {e}")
        return VoiceChatResponse(
            success=False,
            user_text="[Error de procesamiento de voz]",
            session_id=session_id,
            assistant_data={
                "response": f"Ocurrió un inconveniente al procesar tu audio: {str(e)}",
                "emotion": {"primary": "sad", "intensity": 0.6},
                "avatar": {"expression": "worried", "gesture": "idle"},
                "voice": {"style": "neutral", "speed": 1.0}
            },
            audio_base64="",
            format="audio/wav",
            sample_rate=16000,
            duration_seconds=0.0,
            amplitude_data=[],
            latency_ms=0.0
        )


@router.get("/status", response_model=VoiceStatusResponse, summary="Consultar estado de motores de voz")
async def get_voice_status():
    """Retorna la configuración activa y las voces detectadas en el sistema."""
    voices = tts_provider.list_voices()
    return VoiceStatusResponse(
        stt_enabled=settings.STT_ENABLED,
        stt_provider="faster-whisper",
        stt_model=settings.WHISPER_MODEL,
        tts_enabled=settings.TTS_ENABLED,
        tts_engine=settings.TTS_ENGINE,
        tts_voice=settings.TTS_VOICE,
        available_voices=voices
    )


@router.get("/diagnostics", summary="Diagnóstico completo del subsistema de voz, IA y audio")
async def get_voice_diagnostics() -> Dict[str, Any]:
    """Inspecciona y reporta el estado operativo real de STT, TTS, Ollama y AudioNormalizer."""
    # 1. Comprobar Ollama
    ollama_ok = False
    ollama_models = []
    try:
        req = urllib.request.Request(f"{settings.OLLAMA_BASE_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            data = json.loads(resp.read().decode())
            ollama_ok = True
            ollama_models = [m.get("name") for m in data.get("models", [])]
    except Exception as e:
        logger.debug(f"Diagnóstico Ollama no disponible: {e}")

    # 2. Comprobar TTS (SAPI5)
    tts_ok = False
    tts_voices = []
    try:
        tts_voices = tts_provider.list_voices()
        tts_ok = len(tts_voices) > 0 or settings.TTS_ENABLED
    except Exception:
        pass

    # 3. Comprobar STT
    stt_ok = settings.STT_ENABLED

    # 4. Comprobar AudioNormalizer (PyAV)
    normalizer_ok = False
    try:
        import av
        normalizer_ok = True
    except Exception:
        pass

    return {
        "stt": {
            "available": stt_ok,
            "provider": "faster-whisper",
            "model": settings.WHISPER_MODEL,
            "device": settings.WHISPER_DEVICE,
            "compute_type": settings.WHISPER_COMPUTE_TYPE
        },
        "tts": {
            "available": tts_ok,
            "engine": settings.TTS_ENGINE,
            "voice": settings.TTS_VOICE,
            "available_voices_count": len(tts_voices)
        },
        "ollama": {
            "available": ollama_ok,
            "model": settings.OLLAMA_MODEL,
            "endpoint": settings.OLLAMA_BASE_URL,
            "installed_models": ollama_models
        },
        "audio_normalizer": {
            "available": normalizer_ok,
            "engine": "PyAV / FFmpeg C-libs",
            "target_sample_rate": 16000,
            "target_channels": 1
        }
    }
