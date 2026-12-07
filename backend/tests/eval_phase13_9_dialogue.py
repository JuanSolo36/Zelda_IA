import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from fastapi.testclient import TestClient
from app.main import app

def run_phase13_9_eval():
    client = TestClient(app)
    session_id = "eval-fase-13-9-real"

    dialogue = [
        "¿Puedes sonreír para mí?",
        "¿Puedes dormir?",
        "¿Puedes hacer el gesto de dormir?",
        "Pon cara de sorpresa",
        "Salúdame",
        "¡Estoy feliz de que por fin funcionara!"
    ]

    print("\n=======================================================")
    print("=== EVALUACIÓN REAL FASE 13.9: PERSONALIDAD + AVATAR ===")
    print("=======================================================\n")

    for idx, user_msg in enumerate(dialogue, start=1):
        res = client.post("/chat", json={
            "message": user_msg,
            "session_id": session_id,
            "enable_voice": True
        }).json()
        
        data = res.get("data", {})
        resp_text = data.get("response", "")
        emotion = data.get("emotion", {})
        avatar = data.get("avatar", {})
        audio_dur = res.get("duration_seconds", 0)
        has_audio = res.get("audio_base64") is not None
        
        print(f"Turno {idx}:")
        print(f"  Usuario:   \"{user_msg}\"")
        print(f"  Zelda:     \"{resp_text}\"")
        print(f"  [EMOTION]:  primary={emotion.get('primary')} (intensity={emotion.get('intensity')})")
        print(f"  [AVATAR]:   expression={avatar.get('expression')} | gesture={avatar.get('gesture')}")
        print(f"  [TTS SAPI]: generated={has_audio} ({audio_dur}s)\n")

if __name__ == "__main__":
    run_phase13_9_eval()
