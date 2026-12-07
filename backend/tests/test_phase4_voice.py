import io
import wave
import pytest
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.voice.stt import FasterWhisperProvider, STTResult
from app.voice.tts import WindowsSAPI5TTSProvider, TTSResult
from app.voice.pipeline import VoicePipelineOrchestrator

client = TestClient(app)


def _generate_synthetic_wav_bytes(duration_sec: float = 1.0, sample_rate: int = 16000) -> bytes:
    """Genera bytes de un archivo WAV sintético en memoria."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        # Generar onda senoidal suave
        t = np.linspace(0, duration_sec, int(sample_rate * duration_sec), endpoint=False)
        audio_signal = (np.sin(2 * np.pi * 440 * t) * 10000).astype(np.int16)
        wf.writeframes(audio_signal.tobytes())
    return buffer.getvalue()


def test_tts_provider_synthesizes_audio_and_amplitudes():
    provider = WindowsSAPI5TTSProvider()
    voices = provider.list_voices()
    assert len(voices) > 0

    # Sintetizar frase corta
    import asyncio
    res: TTSResult = asyncio.run(provider.synthesize("Hola, soy Zelda.", speed=1.0))
    assert res.audio_base64 is not None
    assert len(res.audio_base64) > 100
    assert res.format == "audio/wav"
    assert res.duration_seconds > 0
    assert len(res.amplitude_data) > 0
    # Todas las amplitudes deben estar entre 0.0 y 1.0
    for amp in res.amplitude_data:
        assert 0.0 <= amp <= 1.0


@pytest.mark.asyncio
async def test_stt_provider_transcribes_audio():
    from app.voice.stt import stt_provider
    provider = stt_provider
    wav_bytes = _generate_synthetic_wav_bytes(duration_sec=1.5)
    
    result = await provider.transcribe(wav_bytes, language="es")
    assert isinstance(result, STTResult)
    assert result.duration_seconds > 0


def test_voice_status_api():
    res = client.get("/voice/status")
    assert res.status_code == 200
    data = res.json()
    assert data["stt_enabled"] is True
    assert data["tts_enabled"] is True
    assert len(data["available_voices"]) > 0


def test_voice_synthesize_api():
    payload = {
        "text": "Prueba de síntesis de voz en español.",
        "speed": 1.0
    }
    res = client.post("/voice/synthesize", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert len(data["audio_base64"]) > 500
    assert data["format"] == "audio/wav"
    assert len(data["amplitude_data"]) > 0


def test_voice_transcribe_api():
    wav_bytes = _generate_synthetic_wav_bytes(duration_sec=1.0)
    files = {"file": ("test_speech.wav", wav_bytes, "audio/wav")}
    res = client.post("/voice/transcribe", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
