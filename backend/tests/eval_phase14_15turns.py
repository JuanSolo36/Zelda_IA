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

def run_15_turns_eval():
    client = TestClient(app)
    session_id = "eval-phase14-15turns-resident"

    dialogue = [
        "Hola Zelda.",
        "Estoy cansado.",
        "Hoy llevo todo el día con este proyecto.",
        "No consigo arreglar el audio.",
        "Creo que ya encontré el problema.",
        "JAJAJA.",
        "Mira esto.",
        "¿Qué piensas?",
        "Estoy probando tu avatar.",
        "Sonríe.",
        "Ahora ponte triste.",
        "Ahora vuelve a estar normal.",
        "¿Te acuerdas de lo del micrófono?",
        "Ya funciona.",
        "Creo que hemos avanzado bastante."
    ]

    print("\n=======================================================")
    print("=== EVALUACIÓN REAL FASE 14: 15 TURNOS CONVERSACIONALES ===")
    print("=======================================================\n")

    for idx, user_msg in enumerate(dialogue, start=1):
        res = client.post("/chat", json={
            "message": user_msg,
            "session_id": session_id,
            "enable_voice": True
        }).json()
        
        turn_id = res.get("turn_id", idx)
        data = res.get("data", {})
        resp_text = data.get("response", "")
        emotion = data.get("emotion", {})
        avatar = data.get("avatar", {})
        audio_dur = res.get("duration_seconds", 0)
        has_audio = res.get("audio_base64") is not None
        
        print(f"Turno {idx} (ID: {turn_id}):")
        print(f"  Usuario:   \"{user_msg}\"")
        print(f"  Zelda:     \"{resp_text}\"")
        print(f"  [EMOTION]:  primary={emotion.get('primary')} (intensity={emotion.get('intensity')})")
        print(f"  [AVATAR]:   expression={avatar.get('expression')} | gesture={avatar.get('gesture')}")
        print(f"  [TTS SAPI]: generated={has_audio} ({audio_dur}s)\n")

if __name__ == "__main__":
    run_15_turns_eval()
