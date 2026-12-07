import io
import wave
import av
import pytest
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.voice.audio_normalizer import AudioNormalizer, AudioFormatError, AudioDecodingError
from app.voice.stt import FasterWhisperProvider, stt_provider, STTResult
from app.voice.tts import WindowsSAPI5TTSProvider, tts_provider, TTSResult
from app.voice.pipeline import VoicePipelineOrchestrator

client = TestClient(app)


def _create_synthetic_wav(duration: float = 1.0, sample_rate: int = 16000) -> bytes:
    """Genera un archivo WAV PCM 16-bit mono válido."""
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    sine = (np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(sine.tobytes())
    return buf.getvalue()


def _create_synthetic_webm_opus(duration: float = 1.0) -> bytes:
    """Genera un stream WebM con codec Opus similar al generado por MediaRecorder."""
    webm_buf = io.BytesIO()
    with av.open(webm_buf, mode="w", format="webm") as out_c:
        out_s = out_c.add_stream("opus", rate=48000)
        out_s.layout = "stereo"
        t48 = np.linspace(0, duration, int(48000 * duration), False)
        sine48 = (np.sin(2 * np.pi * 440 * t48) * 32767).astype(np.int16)
        stereo = np.stack([sine48, sine48], axis=0)
        frame = av.AudioFrame.from_ndarray(stereo, format="s16p", layout="stereo")
        frame.rate = 48000
        for pkt in out_s.encode(frame):
            out_c.mux(pkt)
        for pkt in out_s.encode(None):
            out_c.mux(pkt)
    return webm_buf.getvalue()


def test_normalizer_magic_bytes_detection():
    wav_bytes = _create_synthetic_wav()
    assert AudioNormalizer.detect_format_hint(wav_bytes) == "wav"

    webm_bytes = _create_synthetic_webm_opus()
    assert AudioNormalizer.detect_format_hint(webm_bytes) == "webm/mkv"

    assert AudioNormalizer.detect_format_hint(b"") == "unknown"


def test_normalizer_decodes_synthetic_wav():
    wav_bytes = _create_synthetic_wav(duration=1.5, sample_rate=44100)
    arr, dur = AudioNormalizer.decode_to_pcm16k(wav_bytes)
    assert isinstance(arr, np.ndarray)
    assert arr.dtype == np.float32
    assert abs(dur - 1.5) < 0.1
    assert len(arr) == int(16000 * dur)


def test_normalizer_decodes_synthetic_webm_opus():
    webm_bytes = _create_synthetic_webm_opus(duration=2.0)
    arr, dur = AudioNormalizer.decode_to_pcm16k(webm_bytes)
    assert isinstance(arr, np.ndarray)
    assert arr.dtype == np.float32
    assert abs(dur - 2.0) < 0.2
    assert len(arr) > 0


def test_normalizer_handles_mismatched_filename_disguise():
    """Prueba el caso exacto del bug anterior: un archivo WebM que fue nombrado con extensión .wav."""
    webm_bytes = _create_synthetic_webm_opus(duration=1.0)
    # Al pasar los bytes directos o stream, el normalizador debe detectar y decodificar sin errores
    arr, dur = AudioNormalizer.decode_to_pcm16k(webm_bytes)
    assert len(arr) > 0
    assert dur > 0.8


def test_normalizer_empty_and_corrupt_data():
    with pytest.raises(AudioFormatError):
        AudioNormalizer.decode_to_pcm16k(b"")

    with pytest.raises(AudioFormatError):
        AudioNormalizer.decode_to_pcm16k(b"short")

    with pytest.raises(AudioDecodingError):
        # 100 bytes aleatorios que no forman ningún contenedor válido
        AudioNormalizer.decode_to_pcm16k(b"0123456789" * 10)


def test_normalizer_pcm16k_to_wav_bytes():
    t = np.linspace(0, 1.0, 16000, False)
    sine_flt = np.sin(2 * np.pi * 440 * t).astype(np.float32)
    wav_bytes = AudioNormalizer.pcm16k_to_wav_bytes(sine_flt)
    assert wav_bytes.startswith(b"RIFF")
    assert b"WAVE" in wav_bytes[:16]


@pytest.mark.asyncio
async def test_stt_transcribes_normalized_audio():
    wav_bytes = _create_synthetic_wav(duration=1.0)
    # Mocking FasterWhisper internal model if necessary or testing provider directly
    res = await stt_provider.transcribe(wav_bytes)
    assert isinstance(res, STTResult)
    assert res.duration_seconds > 0.5


@pytest.mark.asyncio
async def test_tts_generates_valid_wav_and_amplitudes():
    res = await tts_provider.synthesize("Hola, soy Zelda.")
    assert isinstance(res, TTSResult)
    assert len(res.audio_base64) > 100
    assert res.format == "audio/wav"
    assert res.sample_rate > 0
    assert len(res.amplitude_data) > 0


def test_voice_status_endpoint():
    res = client.get("/voice/status")
    assert res.status_code == 200
    data = res.json()
    assert "stt_enabled" in data
    assert "tts_enabled" in data
    assert isinstance(data["available_voices"], list)


def test_voice_transcribe_endpoint_with_webm():
    webm_bytes = _create_synthetic_webm_opus(duration=1.0)
    files = {
        "file": ("mic_recording.webm", webm_bytes, "audio/webm")
    }
    res = client.post("/voice/transcribe", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "text" in data
