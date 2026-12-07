import os
import wave
import time
import base64
import logging
import tempfile
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
import numpy as np
from pydantic import BaseModel
from app.core.config import settings

logger = logging.getLogger(__name__)


class TTSError(Exception):
    """Excepción base para síntesis de voz."""
    pass


class TTSSynthesisError(TTSError):
    """Fallo durante la generación de audio a partir de texto."""
    pass


class TTSResult(BaseModel):
    audio_base64: str
    format: str = "audio/wav"
    sample_rate: int = 22050
    duration_seconds: float = 0.0
    amplitude_data: List[float] = []


class TTSProvider(ABC):
    """Interfaz abstracta para proveedores de síntesis de voz (TTS)."""

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        speed: Optional[float] = None
    ) -> TTSResult:
        """Sintetiza texto a audio WAV base64 con curva de amplitud para el avatar."""
        pass

    @abstractmethod
    def list_voices(self) -> List[Dict[str, str]]:
        """Lista las voces disponibles en el sistema."""
        pass


class WindowsSAPI5TTSProvider(TTSProvider):
    """Proveedor local de síntesis de voz de ultra baja latencia utilizando las voces nativas de Windows (SAPI5)."""

    def __init__(self, default_voice: Optional[str] = None):
        self.default_voice_name = default_voice or settings.TTS_VOICE

    def list_voices(self) -> List[Dict[str, str]]:
        try:
            import pyttsx3
            engine = pyttsx3.init()
            voices = engine.getProperty("voices")
            res = []
            for v in voices:
                res.append({
                    "id": v.id,
                    "name": v.name,
                    "languages": str(getattr(v, "languages", []))
                })
            return res
        except Exception as e:
            logger.warning(f"Error al listar voces SAPI5: {e}")
            return []

    def _get_target_voice_id(self, engine, requested_voice: Optional[str] = None) -> Optional[str]:
        voices = engine.getProperty("voices")
        target_name = (requested_voice or self.default_voice_name).lower()

        # 1. Búsqueda exacta o parcial por nombre/id
        for v in voices:
            if target_name in v.name.lower() or target_name in v.id.lower():
                return v.id

        # 2. Búsqueda de voz en español por defecto
        for v in voices:
            if any(w in v.name.lower() or w in v.id.lower() for w in ["sabina", "spanish", "es-mx", "es-es", "helena", "laura"]):
                return v.id

        # 3. Fallback a la primera voz disponible
        return voices[0].id if voices else None

    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        speed: Optional[float] = None
    ) -> TTSResult:
        if not text or not text.strip():
            raise TTSSynthesisError("No se proporcionó texto para sintetizar.")

        clean_text = text.strip()
        start_t = time.time()
        temp_wav_path = None

        try:
            import pyttsx3
            # Inicializar una instancia limpia de pyttsx3 para evitar conflictos en hilos
            engine = pyttsx3.init()

            # Configurar voz
            target_voice_id = self._get_target_voice_id(engine, voice)
            if target_voice_id:
                engine.setProperty("voice", target_voice_id)

            # Configurar velocidad (rate: default ~200 wpm)
            rate_factor = speed or settings.TTS_SPEED
            base_rate = 180
            engine.setProperty("rate", int(base_rate * rate_factor))

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                temp_wav_path = tmp.name

            # Sintetizar a archivo WAV
            engine.save_to_file(clean_text, temp_wav_path)
            engine.runAndWait()

            # Leer WAV generado y calcular amplitud
            with wave.open(temp_wav_path, "rb") as wf:
                n_frames = wf.getnframes()
                sample_rate = wf.getframerate()
                raw_frames = wf.readframes(n_frames)
                duration = round(n_frames / sample_rate, 2) if sample_rate > 0 else 0.0

            # Calcular envolvente de amplitud normalizada (para animar boca del avatar en 30 FPS)
            amplitude_curve = self._compute_amplitude_curve(raw_frames, duration, fps=30)

            # Codificar a Base64
            audio_b64 = base64.b64encode(raw_frames).decode("utf-8")
            # Si el frontend espera el archivo WAV completo con headers:
            with open(temp_wav_path, "rb") as f:
                full_wav_bytes = f.read()
                full_wav_b64 = base64.b64encode(full_wav_bytes).decode("utf-8")

            elapsed = round((time.time() - start_t) * 1000, 2)
            logger.info(f"Audio sintetizado en {elapsed}ms | Duración: {duration}s | Amplitudes: {len(amplitude_curve)} pts")

            return TTSResult(
                audio_base64=full_wav_b64,
                format="audio/wav",
                sample_rate=sample_rate,
                duration_seconds=duration,
                amplitude_data=amplitude_curve
            )

        except Exception as e:
            logger.error(f"Error al sintetizar voz con SAPI5: {e}")
            raise TTSSynthesisError(f"Fallo en síntesis de voz: {e}") from e

        finally:
            if temp_wav_path and os.path.exists(temp_wav_path):
                try:
                    os.remove(temp_wav_path)
                except Exception:
                    pass

    @staticmethod
    def _compute_amplitude_curve(raw_frames: bytes, duration: float, fps: int = 30) -> List[float]:
        """Calcula una curva de amplitud normalizada (0.0 a 1.0) para alimentar el movimiento de boca del avatar."""
        if not raw_frames or duration <= 0:
            return []

        try:
            audio_arr = np.frombuffer(raw_frames, dtype=np.int16)
            total_samples = len(audio_arr)
            num_points = max(1, int(duration * fps))
            chunk_size = total_samples // num_points

            if chunk_size == 0:
                return [0.0]

            amplitudes = []
            for i in range(num_points):
                start = i * chunk_size
                end = min(total_samples, start + chunk_size)
                chunk = audio_arr[start:end]
                if len(chunk) > 0:
                    # RMS (Root Mean Square) normalizado
                    rms = np.sqrt(np.mean(chunk.astype(np.float32) ** 2))
                    # Normalizar a rango 0.0 - 1.0 (para int16 el máximo es ~32768)
                    norm_amp = min(1.0, float(rms / 12000.0))
                    amplitudes.append(round(norm_amp, 3))
                else:
                    amplitudes.append(0.0)

            return amplitudes
        except Exception as e:
            logger.debug(f"Error calculando curva de amplitud: {e}")
            return [0.5] * int(duration * fps)


class LocalTTSProvider(TTSProvider):
    """Proveedor principal de TTS local con fallback transparente."""

    def __init__(self):
        self._sapi5_provider = WindowsSAPI5TTSProvider()

    def list_voices(self) -> List[Dict[str, str]]:
        return self._sapi5_provider.list_voices()

    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        speed: Optional[float] = None
    ) -> TTSResult:
        return await self._sapi5_provider.synthesize(text, voice, speed)


tts_provider = LocalTTSProvider()
