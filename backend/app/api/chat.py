import logging
import time
from fastapi import APIRouter, HTTPException, status
from app.core.config import settings
from app.schemas.chat import ChatMessageRequest, ChatResponse
from app.brain.orchestrator import brain
from app.voice.tts import tts_provider

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse, summary="Enviar mensaje al cerebro de Zelda")
async def chat_endpoint(request: ChatMessageRequest):
    """
    Procesa un mensaje del usuario utilizando el orquestador local de Zelda,
    retornando la respuesta textual, emoción, comandos de avatar, y opcionalmente
    audio WAV sintetizado (TTS SAPI5) con envolvente de amplitud para lip-sync.
    """
    session_id = request.conversation_id or request.session_id or "default"
    logger.info(f"[ZELDA][VOICE] Chat message received ('{session_id}'): '{request.message}'")

    result = await brain.process_message(
        message=request.message,
        session_id=session_id,
        personality_override=request.personality
    )

    response_text = result.get("data", {}).get("response", "")
    logger.info(f"[ZELDA][VOICE] Brain response generated (length={len(response_text)})")

    # Sintetizar TTS si la voz está habilitada y no es una respuesta no verbal
    should_synthesize = (
        request.enable_voice is not False and
        settings.TTS_ENABLED and
        result.get("should_synthesize_tts", True) is not False
    )
    if should_synthesize and response_text and response_text.strip():
        try:
            logger.info(f"[ZELDA][TTS] Synthesizing text response for chat turn...")
            tts_start = time.time()
            tts_res = await tts_provider.synthesize(text=response_text)
            tts_dur = round(time.time() - tts_start, 2)
            logger.info(
                f"[ZELDA][TTS] Generated audio: duration={tts_res.duration_seconds}s | "
                f"amplitudes={len(tts_res.amplitude_data)} | synthesis_time={tts_dur}s"
            )

            result["audio_base64"] = tts_res.audio_base64
            result["amplitude_data"] = tts_res.amplitude_data
            result["duration_seconds"] = tts_res.duration_seconds
            result["format"] = tts_res.format
        except Exception as e:
            logger.warning(f"[ZELDA][TTS] Fallo al generar TTS para chat: {e}")
            result["audio_base64"] = None
            result["amplitude_data"] = []
            result["duration_seconds"] = 0.0

    return ChatResponse(**result)


from app.schemas.chat import EvaluateContinuationRequest


@router.post("/evaluate-continuation", summary="Evaluar continuación espontánea de conversación")
async def evaluate_continuation_endpoint(request: EvaluateContinuationRequest):
    """
    Evalúa si Zelda desea realizar una continuación espontánea o reflexión adicional
    si el usuario ha permanecido en silencio tras un tema de alto momentum.
    """
    from app.personality.conversation_momentum import conversation_momentum
    should_cont, direction = conversation_momentum.evaluate_continuation(request.elapsed_silence_seconds)
    if not should_cont or not direction:
        return {
            "should_continue": False,
            "reason": "Momentum insuficiente o límite de continuaciones alcanzado."
        }

    session_id = request.session_id or "default"
    result = await brain.generate_continuation(session_id=session_id, thought_direction=direction)
    response_text = result.get("data", {}).get("response", "")

    # Sintetizar TTS si la voz está habilitada
    should_synthesize = request.enable_voice is not False and settings.TTS_ENABLED
    if should_synthesize and response_text and response_text.strip():
        try:
            tts_res = await tts_provider.synthesize(text=response_text)
            result["audio_base64"] = tts_res.audio_base64
            result["amplitude_data"] = tts_res.amplitude_data
            result["duration_seconds"] = tts_res.duration_seconds
            result["format"] = tts_res.format
        except Exception as e:
            logger.warning(f"[ZELDA][TTS] Fallo al generar TTS para continuación: {e}")

    result["should_continue"] = True
    return ChatResponse(**result)


@router.delete("/history/{session_id}", summary="Limpiar contexto de sesión")
async def clear_session_endpoint(session_id: str):
    """Elimina el contexto a corto plazo de la sesión especificada."""
    brain.context_manager.clear_session(session_id)
    return {"success": True, "message": f"Contexto de sesión '{session_id}' limpiado."}
