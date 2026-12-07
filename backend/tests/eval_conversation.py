import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import io
import wave
import numpy as np
import av
from fastapi.testclient import TestClient
from app.main import app


def run_eval():
    client = TestClient(app)
    session_id = "live-conversational-eval"

    dialogue = [
        "Hola Zelda",
        "¿Cómo estás?",
        "¿Qué estabas haciendo?",
        "¿Te acuerdas de lo que estamos haciendo?",
        "Tengo un problema con el audio.",
        "No, me refiero al micrófono.",
    ]

    print("\n=== EVALUACION CONVERSACIONAL REAL (OLLAMA + PERSONALIDAD ZELDA) ===")
    for idx, user_msg in enumerate(dialogue, start=1):
        res = client.post("/chat", json={
            "message": user_msg,
            "session_id": session_id,
            "enable_voice": True
        }).json()
        response_text = res.get("data", {}).get("response", "")
        emotion = res.get("data", {}).get("emotion", {})
        avatar = res.get("data", {}).get("avatar", {})
        has_audio = res.get("audio_base64") is not None
        dur = res.get("duration_seconds", 0)
        print(f"\nT{idx} [USUARIO]: {user_msg}")
        print(f"   [ZELDA]:   {response_text}")
        print(f"   [METADATA]: Emotion={emotion.get('primary')} | Gesture={avatar.get('gesture')} | Audio={has_audio} ({dur}s)")


if __name__ == "__main__":
    run_eval()
