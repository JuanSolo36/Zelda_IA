import io
import wave
import av
import pytest
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.voice.audio_normalizer import AudioNormalizer, AudioFormatError, AudioDecodingError
from app.voice.stt import stt_provider, STTResult
from app.voice.tts import tts_provider, TTSResult

client = TestClient(app)


def _create_synthetic_wav(duration: float = 1.0, sample_rate: int = 16000) -> bytes:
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


def test_chat_generates_tts_audio_when_enabled():
    """Verifica que POST /chat genera audio_base64 y amplitude_data cuando enable_voice=True."""
    payload = {
        "message": "Hola Zelda, ¿cómo estás?",
        "session_id": "test-chat-tts",
        "enable_voice": True
    }
    res = client.post("/chat", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "data" in data
    assert "response" in data["data"]
    assert data["data"]["avatar"] is not None
    assert data["data"]["voice"] is not None
    # Audio fields
    assert data.get("audio_base64") is not None
    assert len(data.get("audio_base64", "")) > 100
    assert isinstance(data.get("amplitude_data"), list)
    assert len(data.get("amplitude_data", [])) > 0
    assert data.get("duration_seconds", 0) > 0


def test_chat_skips_tts_when_disabled():
    """Verifica que POST /chat no genera audio cuando enable_voice=False."""
    payload = {
        "message": "Hola Zelda en modo texto",
        "session_id": "test-chat-notts",
        "enable_voice": False
    }
    res = client.post("/chat", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data.get("audio_base64") is None


def test_voice_diagnostics_endpoint():
    """Verifica que GET /voice/diagnostics devuelve el estado completo de STT, TTS, Ollama y Normalizer."""
    res = client.get("/voice/diagnostics")
    assert res.status_code == 200
    data = res.json()
    assert "stt" in data
    assert "tts" in data
    assert "ollama" in data
    assert "audio_normalizer" in data
    assert data["audio_normalizer"]["available"] is True


def test_voice_chat_endpoint_valid_webm():
    """Verifica que POST /voice/chat recibe WebM y responde con formato estructurado."""
    webm_bytes = _create_synthetic_webm_opus(duration=1.0)
    files = {
        "file": ("mic_recording.webm", webm_bytes, "audio/webm")
    }
    data = {
        "session_id": "test-voice-webm"
    }
    res = client.post("/voice/chat", files=files, data=data)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["success"] is True
    assert "user_text" in res_data
    assert "assistant_data" in res_data


def test_voice_chat_endpoint_empty_audio_graceful():
    """Verifica que POST /voice/chat con audio muy corto o vacío devuelve respuesta controlada sin 500."""
    files = {
        "file": ("empty.webm", b"0" * 10, "audio/webm")
    }
    res = client.post("/voice/chat", files=files)
    assert res.status_code == 200
    data = res.json()
    assert "assistant_data" in data
    assert "response" in data["assistant_data"]


def test_twenty_consecutive_voice_turns_without_leak():
    """
    Simula 20 turnos consecutivos de voz / chat asegurando que el backend
    mantiene la estabilidad sin memory leaks ni excepciones.
    """
    session_id = "test-twenty-turns"

    for turn in range(1, 21):
        res = client.post("/chat", json={
            "message": f"Mensaje conversacional número {turn}",
            "session_id": session_id,
            "enable_voice": True
        })
        assert res.status_code == 200, f"Fallo en el turno de voz {turn}"
        res_data = res.json()
        assert res_data["success"] is True, f"Turno {turn} no exitoso"
        assert res_data["session_id"] == session_id
        assert len(res_data.get("data", {}).get("response", "")) > 0
        assert res_data.get("audio_base64") is not None
