import os
import io
import time
import tempfile
import logging
from abc import ABC, abstractmethod
from typing import Optional, Union, Dict, Any, List
import numpy as np
from pydantic import BaseModel
from app.core.config import settings
from app.voice.audio_normalizer import AudioNormalizer, AudioNormalizerError

logger = logging.getLogger(__name__)


class STTError(Exception):
    """Excepción base para errores de transcripción de voz."""
    pass


class STTModelLoadError(STTError):
    """Fallo al cargar el modelo de STT."""
    pass


class STTTranscriptionError(STTError):
    """Fallo durante la transcripción de audio."""
    pass


class STTResult(BaseModel):
    text: str
    language: str = "es"
    confidence: float = 1.0
    duration_seconds: float = 0.0
    latency_ms: float = 0.0
    segments_count: int = 0


class STTProvider(ABC):
    """Interfaz abstracta para proveedores de reconocimiento de voz (STT)."""

    @abstractmethod
    async def transcribe(
        self,
        audio_data: Union[bytes, str, np.ndarray],
        language: Optional[str] = None
    ) -> STTResult:
        """Transcribe audio a texto estructurado."""
        pass


class FasterWhisperProvider(STTProvider):
    """Proveedor local de reconocimiento de voz utilizando faster-whisper en CPU con cuantización int8."""

    # Prompt inicial: SOLO vocabulario clave y nombres propios para evitar que el decodificador de Whisper
    # alucine frases completas de instrucciones ante silencio o ruido ambiental.
    SPANISH_INITIAL_PROMPT = "Zelda, Windows, Python, Live2D, PC, CPU, software, micrófono, audio, chat, sistema."

    def __init__(
        self,
        model_size: Optional[str] = None,
        device: Optional[str] = None,
        compute_type: Optional[str] = None
    ):
        self.model_size = model_size or settings.WHISPER_MODEL
        self.device = device or settings.WHISPER_DEVICE
        self.compute_type = compute_type or settings.WHISPER_COMPUTE_TYPE
        self._model = None

    def _get_model(self):
        """Carga perezosa (lazy-loading) del modelo para no consumir memoria hasta el primer uso."""
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
                logger.info(f"[ZELDA][STT] Cargando faster-whisper '{self.model_size}' (device={self.device}, compute_type={self.compute_type})...")
                self._model = WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type
                )
                logger.info(f"[ZELDA][STT] Modelo faster-whisper '{self.model_size}' listo para transcripción.")
            except Exception as e:
                logger.error(f"[ZELDA][STT] Error al inicializar faster-whisper: {e}")
                raise STTModelLoadError(f"No se pudo cargar faster-whisper: {e}") from e
        return self._model

    async def transcribe(
        self,
        audio_data: Union[bytes, str, np.ndarray],
        language: Optional[str] = None
    ) -> STTResult:
        start_t = time.time()
        target_lang = language or settings.WHISPER_LANGUAGE or "es"

        try:
            # 1. Normalizar entrada de audio (WebM, Ogg, WAV, MP3, etc.) a PCM mono 16kHz float32
            if isinstance(audio_data, np.ndarray):
                audio_arr = audio_data.astype(np.float32)
                duration = float(len(audio_arr)) / 16000.0
            else:
                audio_arr, duration = AudioNormalizer.decode_to_pcm16k(audio_data)

            if len(audio_arr) < 800:  # Menos de 50ms de audio
                return STTResult(
                    text="",
                    language=target_lang,
                    confidence=0.0,
                    duration_seconds=round(duration, 2),
                    latency_ms=0.0,
                    segments_count=0
                )

            model = self._get_model()

            # 2. Ejecutar transcripción directa sobre array normalizado con parámetros optimizados
            segments, info = model.transcribe(
                audio_arr,
                language=target_lang,
                initial_prompt=self.SPANISH_INITIAL_PROMPT,
                beam_size=5,
                temperature=0.0,
                condition_on_previous_text=False,
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    speech_pad_ms=300
                ),
                compression_ratio_threshold=2.4,
                no_speech_threshold=0.6
            )

            text_segments = []
            segment_confidences = []

            for seg in segments:
                clean_seg = seg.text.strip()
                if clean_seg:
                    text_segments.append(clean_seg)
                    prob = float(np.exp(seg.avg_logprob)) if hasattr(seg, "avg_logprob") else 0.9
                    segment_confidences.append(prob)

            full_text = " ".join(text_segments).strip()
            
            # Calcular confianza compuesta
            if segment_confidences:
                confidence = round(float(np.mean(segment_confidences)), 2)
            elif hasattr(info, "language_probability"):
                confidence = round(float(info.language_probability), 2)
            else:
                confidence = 1.0

            effective_lang = info.language if hasattr(info, "language") else target_lang
            elapsed_ms = round((time.time() - start_t) * 1000, 2)

            logger.info(
                f"[ZELDA][STT] audio_duration={round(duration, 2)}s | sample_rate=16000 | channels=1 | "
                f"language={effective_lang} | model={self.model_size} | text='{full_text}' | "
                f"confidence={confidence} | latency_ms={elapsed_ms}"
            )

            return STTResult(
                text=full_text,
                language=effective_lang,
                confidence=confidence,
                duration_seconds=round(duration, 2),
                latency_ms=elapsed_ms,
                segments_count=len(text_segments)
            )

        except AudioNormalizerError as ane:
            logger.error(f"[ZELDA][STT] Error de formato al normalizar audio: {ane}")
            raise STTTranscriptionError(f"Formato de audio no válido: {ane}") from ane
        except Exception as e:
            logger.error(f"[ZELDA][STT] Error durante transcripción STT: {e}")
            raise STTTranscriptionError(f"Fallo al transcribir audio: {e}") from e


stt_provider = FasterWhisperProvider()
