import io
import os
import wave
import tempfile
import logging
from typing import Union, Tuple, Optional
import numpy as np

logger = logging.getLogger(__name__)


class AudioNormalizerError(Exception):
    """Excepción base para errores de normalización de audio."""
    pass


class AudioFormatError(AudioNormalizerError):
    """Formato de audio no reconocido o no soportado."""
    pass


class AudioDecodingError(AudioNormalizerError):
    """Fallo al decodificar el stream de audio con PyAV/FFmpeg."""
    pass


class AudioNormalizer:
    """
    Normalizador de audio robusto para el pipeline de STT de Zelda.
    Convierte cualquier contenedor o codec (WebM/Opus, OGG, WAV, MP3, AAC, FLAC)
    a PCM mono a 16,000 Hz (float32 o int16) listo para Faster-Whisper.
    """

    TARGET_SAMPLE_RATE = 16000
    TARGET_LAYOUT = "mono"
    TARGET_FORMAT = "fltp"  # Float32 planar / normalized -1.0 to 1.0

    @classmethod
    def detect_format_hint(cls, audio_bytes: bytes) -> str:
        """Detecta el formato aproximado mediante magic bytes."""
        if not audio_bytes or len(audio_bytes) < 4:
            return "unknown"

        if audio_bytes.startswith(b"\x1a\x45\xdf\xa3"):
            return "webm/mkv"
        elif audio_bytes.startswith(b"RIFF") and len(audio_bytes) >= 12 and audio_bytes[8:12] == b"WAVE":
            return "wav"
        elif audio_bytes.startswith(b"OggS"):
            return "ogg"
        elif audio_bytes.startswith(b"ID3") or audio_bytes.startswith(b"\xff\xfb") or audio_bytes.startswith(b"\xff\xf3"):
            return "mp3"
        elif audio_bytes.startswith(b"fLaC"):
            return "flac"
        elif len(audio_bytes) >= 8 and audio_bytes[4:8] == b"ftyp":
            return "mp4/m4a"

        return "generic"

    @classmethod
    def decode_to_pcm16k(
        cls,
        audio_data: Union[bytes, str, io.BytesIO]
    ) -> Tuple[np.ndarray, float]:
        """
        Decodifica la entrada de audio y la remuestrea a 16,000 Hz mono float32.
        
        Retorna:
            (audio_array_float32, duration_seconds)
        """
        if isinstance(audio_data, bytes):
            if len(audio_data) < 16:
                raise AudioFormatError("El archivo de audio está vacío o es demasiado pequeño.")
            source = io.BytesIO(audio_data)
            format_hint = cls.detect_format_hint(audio_data)
        elif isinstance(audio_data, io.BytesIO):
            audio_bytes = audio_data.getvalue()
            if len(audio_bytes) < 16:
                raise AudioFormatError("El stream de audio está vacío.")
            source = audio_data
            format_hint = cls.detect_format_hint(audio_bytes)
        elif isinstance(audio_data, str):
            if not os.path.exists(audio_data):
                raise AudioFormatError(f"Archivo de audio no encontrado: {audio_data}")
            if os.path.getsize(audio_data) < 16:
                raise AudioFormatError("El archivo de audio en disco está vacío.")
            source = audio_data
            format_hint = "file"
        else:
            raise AudioFormatError(f"Tipo de datos de audio no soportado: {type(audio_data)}")

        try:
            import av

            container = av.open(source)
            if not container.streams.audio:
                raise AudioFormatError("El archivo recibido no contiene streams de audio válidos.")

            resampler = av.AudioResampler(
                format=cls.TARGET_FORMAT,
                layout=cls.TARGET_LAYOUT,
                rate=cls.TARGET_SAMPLE_RATE
            )

            frames = []
            for frame in container.decode(audio=0):
                resampled = resampler.resample(frame)
                if resampled:
                    for rf in resampled:
                        frames.append(rf.to_ndarray())

            # Flush the resampler if needed
            flushed = resampler.resample(None)
            if flushed:
                for rf in flushed:
                    frames.append(rf.to_ndarray())

            if not frames:
                return np.zeros(0, dtype=np.float32), 0.0

            audio_arr = np.concatenate(frames, axis=1).squeeze(0).astype(np.float32)
            duration = float(len(audio_arr)) / float(cls.TARGET_SAMPLE_RATE)

            logger.debug(
                f"Audio normalizado con éxito: hint={format_hint} | "
                f"samples={len(audio_arr)} | rate={cls.TARGET_SAMPLE_RATE}Hz | duration={duration:.2f}s"
            )

            return audio_arr, duration

        except AudioNormalizerError:
            raise
        except Exception as e:
            logger.error(f"Fallo al decodificar audio (hint={format_hint}): {e}")
            raise AudioDecodingError(f"Error al decodificar contenedor de audio: {str(e)}") from e

    @classmethod
    def pcm16k_to_wav_bytes(cls, audio_arr: np.ndarray) -> bytes:
        """Convierte un array NumPy float32 a bytes WAV estándar de 16-bit PCM mono a 16kHz."""
        if audio_arr.size == 0:
            int16_arr = np.zeros(0, dtype=np.int16)
        else:
            # Clamping a [-1.0, 1.0] y conversión a int16
            clamped = np.clip(audio_arr, -1.0, 1.0)
            int16_arr = (clamped * 32767.0).astype(np.int16)

        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(cls.TARGET_SAMPLE_RATE)
            wf.writeframes(int16_arr.tobytes())

        return wav_buffer.getvalue()

    @classmethod
    def create_normalized_temp_wav(cls, audio_data: Union[bytes, str, io.BytesIO]) -> Tuple[str, float]:
        """
        Decodifica la entrada y la guarda en un archivo temporal WAV 100% válido.
        El llamador es responsable de eliminar el archivo resultante.
        """
        audio_arr, duration = cls.decode_to_pcm16k(audio_data)
        wav_bytes = cls.pcm16k_to_wav_bytes(audio_arr)

        with tempfile.NamedTemporaryFile(suffix="_norm16k.wav", delete=False) as tmp:
            tmp.write(wav_bytes)
            temp_path = tmp.name

        return temp_path, duration
