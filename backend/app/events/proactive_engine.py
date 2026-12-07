import time
import datetime
import logging
from collections import deque
from typing import Dict, Any, Optional, List
from app.events.types import (
    EventType,
    InteractionMode,
    SystemEvent,
    ProactiveReaction,
    EventLogEntry,
    ProactiveSettings,
)
from app.events.cooldown import CooldownManager
from app.events.event_rules import get_default_event_rules
from app.events.emotional_state import emotional_state_manager
from app.events.event_bus import event_bus
from app.brain.orchestrator import brain
from app.voice.tts import tts_provider

logger = logging.getLogger(__name__)


class ProactiveInteractionEngine:
    """Motor de decisión proactiva para reaccionar a eventos del sistema de forma calibrada y no intrusiva."""

    def __init__(self):
        self.settings = ProactiveSettings(
            proactive_enabled=True,
            proactivity_level=50,
            interaction_mode=InteractionMode.NORMAL,
            speech_cooldown_seconds=180,
            visual_cooldown_seconds=30,
            emotion_decay_enabled=True,
            rules=get_default_event_rules()
        )
        self.cooldown = CooldownManager(
            default_speech_cooldown=self.settings.speech_cooldown_seconds,
            default_visual_cooldown=self.settings.visual_cooldown_seconds
        )
        self._logs: deque = deque(maxlen=100)
        self._latest_reaction: Optional[ProactiveReaction] = None

        # Suscribir el motor al EventBus
        event_bus.subscribe("*", self.handle_event)

    def update_settings(
        self,
        enabled: Optional[bool] = None,
        level: Optional[int] = None,
        mode: Optional[InteractionMode] = None,
        speech_cooldown: Optional[int] = None,
        visual_cooldown: Optional[int] = None,
        decay_enabled: Optional[bool] = None
    ):
        """Actualiza la configuración en caliente."""
        if enabled is not None:
            self.settings.proactive_enabled = enabled
        if level is not None:
            self.settings.proactivity_level = max(0, min(100, level))
        if mode is not None:
            self.settings.interaction_mode = mode
        if speech_cooldown is not None:
            self.settings.speech_cooldown_seconds = speech_cooldown
            self.cooldown.speech_cooldown = speech_cooldown
        if visual_cooldown is not None:
            self.settings.visual_cooldown_seconds = visual_cooldown
            self.cooldown.visual_cooldown = visual_cooldown
        if decay_enabled is not None:
            self.settings.emotion_decay_enabled = decay_enabled

        logger.info(f"Configuración proactiva actualizada: modo={self.settings.interaction_mode.value}, nivel={self.settings.proactivity_level}")

    async def handle_event(self, event: SystemEvent) -> Optional[ProactiveReaction]:
        """Procesa un evento del sistema y decide si y cómo debe reaccionar Zelda."""
        timestamp_str = datetime.datetime.now().strftime("%H:%M:%S")

        # 1. Verificar si la proactividad está habilitada
        if not self.settings.proactive_enabled:
            self._record_log(timestamp_str, event, 0.0, False, "Proactividad deshabilitada globalmente", "none")
            return None

        # 2. Modo NO MOLESTAR (DND)
        if self.settings.interaction_mode == InteractionMode.DO_NOT_DISTURB:
            self._record_log(timestamp_str, event, 0.0, False, "Ignorado por modo No Molestar (DND)", "none")
            return None

        # 3. Verificar regla del evento
        rule = self.settings.rules.get(event.type.value)
        if not rule or not rule.enabled:
            self._record_log(timestamp_str, event, 0.0, False, f"Regla para evento '{event.type.value}' inactiva", "none")
            return None

        # 4. Calcular relevancia
        relevance = self._calculate_relevance(event, rule.priority)
        threshold = rule.relevance_threshold * (1.0 - (self.settings.proactivity_level - 50) / 100.0)

        if relevance < threshold:
            self._record_log(timestamp_str, event, relevance, True, f"Relevancia insuficiente ({relevance:.2f} < {threshold:.2f})", "none")
            return None

        # 5. Determinar tipo de reacción según el modo y cooldowns
        # Los eventos automáticos de fondo son visuales por defecto para no interrumpir con mensajes no solicitados
        can_speak_in_mode = (
            self.settings.interaction_mode == InteractionMode.ACTIVE and
            rule.allow_speech and
            event.type in [EventType.TIMER, EventType.DEVELOPMENT_MILESTONE]
        )
        
        # Verificar cooldown de voz
        speech_ok, speech_reason, _ = self.cooldown.check_cooldown(
            event.type,
            min_event_interval=rule.min_interval,
            require_speech=True
        )

        # Si el modo es QUIET o no pasa cooldown de voz, verificar si puede reaccionar visualmente
        reaction_type = "none"
        if can_speak_in_mode and speech_ok:
            reaction_type = "voice_and_visual"
        else:
            visual_ok, visual_reason, _ = self.cooldown.check_cooldown(
                event.type,
                min_event_interval=min(60, rule.min_interval),
                require_speech=False
            )
            if visual_ok:
                reaction_type = "visual_only"
            else:
                self._record_log(timestamp_str, event, relevance, False, f"Bloqueado por cooldown: {speech_reason if can_speak_in_mode else visual_reason}", "none")
                return None

        # 6. Ejecutar la reacción elegida
        reaction = await self._execute_reaction(event, reaction_type, relevance)
        self._latest_reaction = reaction
        self.cooldown.record_interaction(event.type, spoke=(reaction_type == "voice_and_visual"))

        # 7. Registrar log detallado
        self._record_log(
            timestamp_str,
            event,
            relevance,
            True,
            f"Zelda decidió reaccionar ({reaction_type})",
            reaction_type,
            emotion=reaction.emotion.get("primary") if reaction.emotion else None,
            avatar_gesture=reaction.avatar.get("gesture") if reaction.avatar else None,
            response_text=reaction.response_text
        )

        return reaction

    def _calculate_relevance(self, event: SystemEvent, base_priority: int) -> float:
        """Calcula el puntaje de relevancia (0.0 a 1.0) considerando prioridad y metadatos."""
        base = base_priority / 10.0

        # Modulación según nivel de proactividad
        level_mod = (self.settings.proactivity_level / 100.0) * 0.2

        if event.type == EventType.SESSION_STARTED:
            return min(1.0, base + 0.2 + level_mod)
        elif event.type == EventType.USER_RETURNED:
            inactive_mins = event.metadata.get("inactive_minutes", 10)
            bonus = min(0.3, (inactive_mins / 30.0) * 0.3)
            return min(1.0, base + bonus + level_mod)
        elif event.type == EventType.TIMER:
            return 1.0

        return min(1.0, base + level_mod)

    async def _execute_reaction(
        self,
        event: SystemEvent,
        reaction_type: str,
        relevance: float
    ) -> ProactiveReaction:
        """Ejecuta la reacción seleccionada (visual o visual con voz)."""
        reaction = ProactiveReaction(
            event_id=event.id,
            event_type=event.type,
            should_react=True,
            reaction_type=reaction_type,
            relevance_score=relevance,
            reason=f"Reacción proactiva a evento {event.type.value}"
        )

        # Determinar emoción asociada al evento
        event_emotion = self._map_event_emotion(event.type)
        emotional_state_manager.set_emotion(
            primary=event_emotion["primary"],
            intensity=event_emotion["intensity"],
            source=f"event:{event.type.value}"
        )
        reaction.emotion = event_emotion

        # Determinar gesto de avatar
        event_gesture = self._map_event_gesture(event.type)
        reaction.avatar = {
            "expression": event_emotion.get("expression", "smile"),
            "gesture": event_gesture,
            "state": "speaking" if reaction_type == "voice_and_visual" else "idle"
        }

        # Si incluye voz, llamar a ZeldaBrain y sintetizar audio TTS
        if reaction_type == "voice_and_visual":
            try:
                system_prompt_addition = (
                    f"[EVENTO PROACTIVO: El usuario ha generado el evento '{event.type.value}'. "
                    f"Metadatos: {event.metadata}. "
                    "Saluda o comenta brevemente y de forma completamente natural en español según tu personalidad y estado emocional actual. "
                    "Máximo 1 o 2 frases. NO digas que tienes capacidades de ver pantalla o cámara si no existen.]"
                )

                brain_resp = await brain.process_message(
                    message=system_prompt_addition,
                    session_id="proactive-session"
                )

                resp_data = brain_resp.get("data", {})
                reaction.response_text = resp_data.get("response", "¡Hola! Estoy por aquí si me necesitas.")
                if "emotion" in resp_data:
                    reaction.emotion = resp_data["emotion"]
                if "avatar" in resp_data:
                    reaction.avatar = resp_data["avatar"]

                # Síntesis TTS
                synth_result = await tts_provider.synthesize(reaction.response_text, speed=1.0)
                reaction.audio_base64 = synth_result.audio_base64
                reaction.duration_seconds = synth_result.duration_seconds
                reaction.amplitude_data = synth_result.amplitude_data

            except Exception as e:
                logger.error(f"Error al generar respuesta hablada para evento proactivo: {e}")
                reaction.response_text = "¡Hola! Estoy por aquí si necesitas algo."
                reaction.reaction_type = "visual_only"

        return reaction

    def _map_event_emotion(self, event_type: EventType) -> Dict[str, Any]:
        """Mapea el evento a un estado emocional coherente de Zelda."""
        if event_type in [EventType.SESSION_STARTED, EventType.USER_RETURNED]:
            return {"primary": "happy", "intensity": 0.8, "expression": "big_smile"}
        elif event_type in [EventType.USER_INACTIVE, EventType.SYSTEM_IDLE]:
            return {"primary": "thoughtful", "intensity": 0.6, "expression": "thinking"}
        elif event_type == EventType.APPLICATION_STARTED:
            return {"primary": "curious", "intensity": 0.7, "expression": "curious_tilt"}
        else:
            return {"primary": "neutral", "intensity": 0.5, "expression": "smile"}

    def _map_event_gesture(self, event_type: EventType) -> str:
        """Mapea el evento a una motion o gesto de Huohuo."""
        if event_type in [EventType.SESSION_STARTED, EventType.USER_RETURNED]:
            return "wave"
        elif event_type == EventType.USER_INACTIVE:
            return "keshui"
        elif event_type == EventType.APPLICATION_STARTED:
            return "haoqi"
        return "idle"

    def _record_log(
        self,
        timestamp: str,
        event: SystemEvent,
        relevance: float,
        cooldown_ok: bool,
        decision: str,
        reaction_type: str,
        emotion: Optional[str] = None,
        avatar_gesture: Optional[str] = None,
        response_text: Optional[str] = None
    ):
        """Registra un evento procesado para consulta en frontend."""
        entry = EventLogEntry(
            timestamp=timestamp,
            event_type=event.type.value,
            source=event.source,
            relevance_score=round(relevance, 2),
            cooldown_ok=cooldown_ok,
            decision=decision,
            reaction_type=reaction_type,
            emotion=emotion,
            avatar_gesture=avatar_gesture,
            response_text=response_text
        )
        self._logs.append(entry)

    def get_logs(self, limit: int = 50) -> List[EventLogEntry]:
        return list(self._logs)[-limit:]

    def get_latest_reaction(self) -> Optional[ProactiveReaction]:
        return self._latest_reaction


proactive_engine = ProactiveInteractionEngine()
