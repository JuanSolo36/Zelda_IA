import time
import uuid
import logging
from typing import Optional, Dict, Any, Union
from app.voice.stt import STTProvider, stt_provider, STTError
from app.voice.tts import TTSProvider, tts_provider, TTSError
from app.voice.transcript_validator import TranscriptValidator
from app.brain.orchestrator import ZeldaBrain, brain
from app.schemas.voice import VoiceChatResponse, TTSSynthesisResponse, STTTranscriptionResponse

logger = logging.getLogger(__name__)


class VoicePipelineOrchestrator:
    """Orquestador central del pipeline completo de voz (Voz -> STT -> TranscriptValidator -> Brain -> TTS -> Audio)."""

    def __init__(
        self,
        stt: Optional[STTProvider] = None,
        tts: Optional[TTSProvider] = None,
        brain_engine: Optional[ZeldaBrain] = None
    ):
        self.stt = stt or stt_provider
        self.tts = tts or tts_provider
        self.brain = brain_engine or brain

    async def process_voice_turn(
        self,
        audio_data: bytes,
        session_id: str = "default",
        language: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Ejecuta el ciclo completo de conversación por voz con validación de transcripción,
        personalidad humana y síntesis de audio.
        """
        turn_id = str(uuid.uuid4())[:8]
        total_start = time.time()
        logger.info(f"[ZELDA][TURN] id={turn_id} started for session '{session_id}' (audio_bytes={len(audio_data)})")

        # Paso 1: Reconocimiento de voz (STT) con Faster-Whisper
        raw_text = ""
        stt_confidence = 0.0
        stt_duration = 0.0
        stt_latency = 0.0

        try:
            stt_result = await self.stt.transcribe(audio_data, language=language)
            raw_text = stt_result.text
            stt_confidence = stt_result.confidence
            stt_duration = stt_result.duration_seconds
            stt_latency = stt_result.latency_ms
        except Exception as e:
            logger.error(f"[ZELDA][STT] Error durante transcripción STT (turn_id={turn_id}): {e}")

        # Paso 2: Validación de calidad de la transcripción (Filtro anti-alucinaciones)
        validation = TranscriptValidator.validate(raw_text, confidence=stt_confidence, duration=stt_duration)
        logger.info(
            f"[ZELDA][VALIDATOR] turn_id={turn_id} | quality={validation.quality} | "
            f"sanitized='{validation.sanitized_text}' | confidence={validation.confidence}"
        )

        response_data: Dict[str, Any] = {}
        user_text = validation.sanitized_text

        # Caso A: Audio completamente vacío o silencio
        if validation.quality == "empty":
            elapsed_ms = round((time.time() - total_start) * 1000, 2)
            logger.info(f"[ZELDA][TURN] id={turn_id} descartado por audio vacío/silencio")
            return {
                "success": True,
                "user_text": "",
                "session_id": session_id,
                "assistant_data": {
                    "response": "",
                    "emotion": {"primary": "neutral", "intensity": 0.5},
                    "avatar": {"expression": "neutral", "gesture": "idle"},
                    "voice": {"style": "neutral", "speed": 1.0}
                },
                "audio_base64": "",
                "format": "audio/wav",
                "sample_rate": 16000,
                "duration_seconds": 0.0,
                "amplitude_data": [],
                "latency_ms": elapsed_ms
            }

        # Caso B: Alucinación de ruido o transcripción dudosa -> Aclaración humana amable
        if validation.quality in ["garbage", "doubtful"] and validation.clarification_prompt:
            clarification = validation.clarification_prompt
            logger.info(f"[ZELDA][BRAIN] turn_id={turn_id} respondiendo con aclaración humana: '{clarification}'")
            response_data = {
                "response": clarification,
                "emotion": {"primary": "curious", "intensity": 0.75},
                "avatar": {"expression": "curious_tilt", "gesture": "think"},
                "voice": {"style": "thoughtful", "speed": 1.0}
            }
        else:
            # Caso C: Transcripción limpia -> Procesamiento en ZeldaBrain
            brain_result = await self.brain.process_message(
                message=user_text,
                session_id=session_id
            )
            response_data = brain_result.get("data", {})
            logger.info(f"[ZELDA][BRAIN] turn_id={turn_id} response='{response_data.get('response', '')[:80]}...'")

        response_text = response_data.get("response", "")

        # Paso 3: Síntesis de voz (TTS SAPI5)
        audio_base64 = ""
        amplitude_data = []
        duration_seconds = 0.0
        audio_format = "audio/wav"
        sample_rate = 16000

        if response_text and response_text.strip():
            try:
                tts_start = time.time()
                logger.info(f"[ZELDA][TTS] turn_id={turn_id} sintetizando audio (length={len(response_text)} chars)...")
                tts_res = await self.tts.synthesize(text=response_text)
                audio_base64 = tts_res.audio_base64
                amplitude_data = tts_res.amplitude_data
                duration_seconds = tts_res.duration_seconds
                audio_format = tts_res.format
                sample_rate = tts_res.sample_rate
                tts_elapsed = round(time.time() - tts_start, 2)
                logger.info(f"[ZELDA][TTS] turn_id={turn_id} generado en {tts_elapsed}s | dur={duration_seconds}s | amplitudes={len(amplitude_data)}")
            except Exception as e:
                logger.error(f"[ZELDA][TTS] turn_id={turn_id} Fallo al sintetizar audio TTS: {e}")

        elapsed_ms = round((time.time() - total_start) * 1000, 2)
        logger.info(f"[ZELDA][TURN] id={turn_id} completed in {elapsed_ms}ms")

        return {
            "success": True,
            "user_text": user_text,
            "session_id": session_id,
            "assistant_data": response_data,
            "audio_base64": audio_base64,
            "format": audio_format,
            "sample_rate": sample_rate,
            "duration_seconds": duration_seconds,
            "amplitude_data": amplitude_data,
            "latency_ms": elapsed_ms
        }

    async def transcribe_audio(self, audio_data: bytes, language: Optional[str] = None) -> STTTranscriptionResponse:
        """Transcribe únicamente el audio."""
        res = await self.stt.transcribe(audio_data, language=language)
        return STTTranscriptionResponse(
            success=True,
            text=res.text,
            language=res.language,
            confidence=res.confidence,
            duration_seconds=res.duration_seconds
        )

    async def synthesize_text(
        self,
        text: str,
        voice: Optional[str] = None,
        speed: Optional[float] = None
    ) -> TTSSynthesisResponse:
        """Sintetiza únicamente el texto a audio con curva de amplitud."""
        res = await self.tts.synthesize(text, voice=voice, speed=speed)
        return TTSSynthesisResponse(
            success=True,
            audio_base64=res.audio_base64,
            format=res.format,
            sample_rate=res.sample_rate,
            duration_seconds=res.duration_seconds,
            amplitude_data=res.amplitude_data
        )


voice_pipeline = VoicePipelineOrchestrator()
