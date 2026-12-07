import re
import time
import logging
import asyncio
from typing import Dict, Any, Optional, List
from app.brain.llm import LLMProvider, OllamaProvider, LLMError
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.personality.manager import personality_manager
from app.personality.conversation_engine import conversation_engine
from app.brain.response_parser import ResponseParser
from app.brain.context_manager import ContextManager
from app.memory.long_term import memory_service
from app.memory.retrieval import memory_retrieval_service
from app.schemas.personality import PersonalityTraits
from app.schemas.chat import StructuredResponse
from app.schemas.memory import MemoryResponse

logger = logging.getLogger(__name__)


class ZeldaBrain:
    """Orquestador central del cerebro de Zelda con integración de personalidad viva, política conversacional y memoria."""

    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        context_manager: Optional[ContextManager] = None
    ):
        self.llm_provider = llm_provider or OllamaProvider()
        self.context_manager = context_manager or ContextManager()
        self._turn_counter = 0

    @property
    def current_personality(self) -> PersonalityTraits:
        return personality_manager.get_current_traits()

    def set_personality(self, traits: PersonalityTraits, reason: str = "Ajuste manual del usuario") -> PersonalityTraits:
        return personality_manager.update_traits(traits, reason=reason, automatic=False)

    async def process_message(
        self,
        message: str,
        session_id: str = "default",
        personality_override: Optional[PersonalityTraits] = None
    ) -> Dict[str, Any]:
        self._turn_counter += 1
        turn_id = self._turn_counter
        start_time = time.time()
        active_traits = personality_override or self.current_personality

        logger.info(f"[ZELDA][TURN {turn_id}] Iniciando procesamiento de mensaje: '{message}' (session='{session_id}')")

        # 0. Actualizar motor conversacional y política de turno
        policy = conversation_engine.update_state_on_user_message(message)
        from app.personality.conversation_momentum import conversation_momentum
        conversation_momentum.record_user_turn(message)

        # 0.1 Comprobar decisión no verbal inmediata (bypass rápido para risas/exclamaciones)
        from app.personality.non_verbal import NonVerbalEvaluator
        non_verbal_dec = NonVerbalEvaluator.evaluate(message)
        if non_verbal_dec.is_non_verbal and not non_verbal_dec.should_synthesize_tts:
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            logger.info(f"[ZELDA][TURN {turn_id}][NON_VERBAL] Respuesta gestual inmediata: emoji='{non_verbal_dec.emoji}'")
            nv_response = StructuredResponse(
                response=non_verbal_dec.emoji or "😄",
                emotion={"primary": non_verbal_dec.suggested_emotion, "intensity": 0.85},
                avatar={"expression": non_verbal_dec.suggested_expression, "gesture": non_verbal_dec.suggested_gesture},
                voice={"style": "cheerful", "speed": 1.0},
                memory={"should_store": False, "importance": 0.0}
            )
            self.context_manager.add_user_message(session_id, message)
            self.context_manager.add_assistant_message(session_id, nv_response.response)
            return {
                "success": True,
                "turn_id": turn_id,
                "data": nv_response.model_dump(),
                "session_id": session_id,
                "latency_ms": elapsed_ms,
                "should_speak": False,
                "should_synthesize_tts": False,
                "model": "non_verbal_fast_bypass",
                "memories_used": []
            }

        # 1. Memoria de corto plazo
        from app.memory.memory_manager import memory_manager
        from app.memory.memory_classifier import MemoryClassifier
        from app.memory.types import MemoryType, MemoryImportance, MemorySource

        memory_manager.conversation.add_turn(session_id, "user", message)

        # 2. Detección y manejo de intenciones de memoria adaptativa
        mem_intent = MemoryClassifier.classify_intent(message)
        if mem_intent.get("action") == "store":
            try:
                await memory_manager.remember(
                    content=mem_intent["content"],
                    memory_type=mem_intent.get("type", MemoryType.FACT),
                    importance=mem_intent.get("importance", MemoryImportance.HIGH),
                    source=MemorySource.USER_EXPLICIT
                )
            except Exception as e:
                logger.warning(f"No se pudo persistir memoria explícita: {e}")
        elif mem_intent.get("action") == "forget":
            try:
                await memory_manager.forget_by_query(mem_intent["target"])
            except Exception as e:
                logger.warning(f"Error procesando comando de olvido: {e}")
        elif mem_intent.get("action") == "correct":
            try:
                await memory_manager.correct_memory(mem_intent["correction"])
            except Exception as e:
                logger.warning(f"Error procesando corrección de memoria: {e}")

        # 3. Búsqueda y recuperación adaptativa de recuerdos
        relevant_memories: List[Any] = []
        try:
            relevant_memories = await memory_manager.retrieve_memories(
                query=message,
                top_k=6,
                threshold=0.30
            )
        except Exception as e:
            logger.warning(f"Error en búsqueda de recuerdos adaptativos: {e}")

        # 4. Contexto de percepción local
        computer_context = None
        try:
            from app.perception.manager import perception_manager
            computer_context = perception_manager.get_context()
        except Exception as e:
            logger.debug(f"Contexto de percepción no disponible: {e}")

        # 5. Visión de pantalla bajo demanda
        visual_context = None
        try:
            from app.perception.vision.evaluator import VisionRequirementEvaluator
            from app.perception.vision.analyzer import vision_analyzer
            from app.perception.vision.types import VisionMode

            needs_vision, v_reason = VisionRequirementEvaluator.requires_vision(message)
            if needs_vision and vision_analyzer.config.mode != VisionMode.OFF:
                logger.info(f"Visión requerida ('{v_reason}'). Ejecutando análisis de pantalla...")
                vision_res = await vision_analyzer.analyze_screen(prompt=message)
                if vision_res.success and vision_res.context:
                    visual_context = vision_res.context
            elif not needs_vision and vision_analyzer._cached_context:
                visual_context = vision_analyzer._cached_context
        except Exception as e:
            logger.debug(f"Análisis visual no disponible: {e}")

        # 6. Herramientas y Agente
        pending_tool_req = None
        active_agent_task = None
        try:
            from app.agent.planner import AgentIntentClassifier
            from app.agent.orchestrator import agent_orchestrator
            from app.tools.planner import ToolPlanner
            from app.tools.permissions import permission_manager

            if permission_manager.config.tools_enabled:
                if AgentIntentClassifier.is_known_pattern(message):
                    ok_t, t_msg, a_task = await agent_orchestrator.create_and_plan_task(
                        prompt=message,
                        conversation_id=session_id
                    )
                    if ok_t and a_task:
                        active_agent_task = a_task
                        for st in a_task.steps:
                            if st.permission_request_id:
                                pending_tool_req = permission_manager.get_request(st.permission_request_id)
                                break

                if not active_agent_task:
                    tool_intent = ToolPlanner.plan_intent(message)
                    if tool_intent.requires_tool and tool_intent.tool_name:
                        ok, t_msg, req = permission_manager.create_request(
                            tool_name=tool_intent.tool_name,
                            parameters=tool_intent.parameters,
                            reason=tool_intent.reason or ""
                        )
                        if ok and req:
                            pending_tool_req = req
        except Exception as e:
            logger.debug(f"Planificación de herramientas no disponible: {e}")

        # 7. Construir prompt mediante ZeldaCognitiveCore
        from app.zelda.cognitive_core import cognitive_core
        system_prompt = cognitive_core.assemble_system_prompt(
            traits=active_traits,
            relevant_memories=relevant_memories,
            computer_context=computer_context,
            visual_context=visual_context,
            pending_tool_request=pending_tool_req,
            active_agent_task=active_agent_task,
            policy=policy,
            state=conversation_engine.state,
            user_message=message
        )

        history = self.context_manager.get_messages(session_id)
        messages_payload = list(history)
        messages_payload.append({"role": "user", "content": message})

        user_count = sum(1 for m in messages_payload if m.get("role") == "user")
        asst_count = sum(1 for m in messages_payload if m.get("role") == "assistant")
        logger.info(
            f"[ZELDA][LLM][CONTEXT] turn={turn_id} | session='{session_id}' | "
            f"user_msgs={user_count} | asst_msgs={asst_count} | policy={policy.intent_type.value}"
        )

        try:
            # 8. Generación con LLM
            raw_response = await self.llm_provider.chat(
                messages=messages_payload,
                system_prompt=system_prompt,
                format_json=True
            )

            # 9. Parsear y sanitizar respuesta estructurada
            structured = ResponseParser.parse_raw_llm_response(raw_response)

            # 10. Validación de naturalidad (BotScore) y Anti-Repetición
            bot_result = conversation_engine.evaluate_naturalness(structured.response, policy.intent_type.value)

            last_asst_msgs = [m.get("content", "") for m in history if m.get("role") == "assistant"][-2:]
            is_repetitive = False
            for prev_msg in last_asst_msgs:
                clean_prev = prev_msg.lower().strip()
                clean_curr = structured.response.lower().strip()
                if clean_prev and (clean_curr == clean_prev or clean_curr in clean_prev or clean_prev in clean_curr):
                    is_repetitive = True
                    break

            if bot_result.is_bot_like or is_repetitive:
                reason = "BotScore alto" if bot_result.is_bot_like else "Repetición con turno previo"
                logger.warning(f"[ZELDA][TURN {turn_id}] Reformulación requerida por {reason} ('{structured.response[:40]}...'). Reintentando...")
                retry_payload = list(messages_payload)
                retry_payload.append({
                    "role": "system",
                    "content": f"CORRECCIÓN: Tu respuesta anterior sonaba a bot corporativo o fue repetitiva ({', '.join(bot_result.penalty_reasons)}). Responde con espontaneidad de compañera viva, breve y SIN fórmulas de asistencia ni preguntas forzadas."
                })
                raw_retry = await self.llm_provider.chat(messages=retry_payload, system_prompt=system_prompt, format_json=True)
                parsed_retry = ResponseParser.parse_raw_llm_response(raw_retry)
                if parsed_retry.response:
                    structured = parsed_retry

            # 10.1 Limpieza de saludos redundantes si el usuario no inició con un saludo
            user_is_greeting = bool(re.match(r"^(hola|buenas|hey|holis|saludos)", message.strip().lower()))
            if not user_is_greeting:
                cleaned_text = re.sub(r"^(¡?hola!?,?\s*|buenas,?\s*|hey,?\s*)", "", structured.response, flags=re.IGNORECASE).strip()
                if cleaned_text:
                    structured.response = cleaned_text[0].upper() + cleaned_text[1:]

            # 11. Actualizar historial
            self.context_manager.add_user_message(session_id, message)
            self.context_manager.add_assistant_message(session_id, structured.response)
            memory_manager.conversation.add_turn(session_id, "assistant", structured.response)

            # 12. Persistencia de memoria si aplica
            if structured.memory and structured.memory.should_store and structured.memory.importance >= 0.6:
                from app.memory.memory_writer import memory_writer
                from app.memory.types import MemorySource, MemoryImportance
                memory_writer.write_background(
                    content=f"Contexto aprendido: {message}",
                    importance=MemoryImportance.from_float(structured.memory.importance),
                    source=MemorySource.CONVERSATION
                )

            # 13. Evolución de personalidad gradual
            profile = personality_manager.get_profile()
            if profile.auto_evolution and not personality_override:
                evolution_change = personality_manager.evolution_engine.analyze_interaction(
                    user_message=message,
                    assistant_response=structured.response,
                    current_traits=active_traits,
                    is_auto_evolution_enabled=True
                )
                if evolution_change:
                    updated_dict = active_traits.model_dump()
                    updated_dict[evolution_change["trait"]] = evolution_change["new_value"]
                    personality_manager.update_traits(
                        new_traits=PersonalityTraits(**updated_dict),
                        reason=evolution_change["reason"],
                        automatic=True,
                        confidence=evolution_change["confidence"],
                        evidence=evolution_change["evidence"]
                    )

            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            logger.info(
                f"[ZELDA][TURN {turn_id}] response_length={len(structured.response)} | "
                f"emotion={structured.emotion.primary} | expression={structured.avatar.expression} | "
                f"gesture={structured.avatar.gesture} | latency_ms={elapsed_ms}"
            )

            res_payload = {
                "success": True,
                "turn_id": turn_id,
                "data": structured.model_dump(),
                "session_id": session_id,
                "latency_ms": elapsed_ms,
                "model": getattr(self.llm_provider, "model", "local"),
                "memories_used": [m.content for m in relevant_memories]
            }

            if pending_tool_req:
                res_payload["pending_tool_request"] = pending_tool_req.model_dump()
            if active_agent_task:
                res_payload["active_agent_task"] = active_agent_task.model_dump()

            return res_payload

        except LLMError as e:
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            logger.error(f"[ZELDA][TURN {turn_id}] Error de LLM: {e}")
            fallback_response = StructuredResponse(
                response=f"Vaya, algo falló en mi conexión local ({str(e)}).",
                emotion={"primary": "sad", "intensity": 0.6},
                avatar={"expression": "cry", "gesture": "keshui"},
                voice={"style": "thoughtful", "speed": 1.0},
                memory={"should_store": False, "importance": 0.0}
            )
            return {
                "success": False,
                "turn_id": turn_id,
                "error": str(e),
                "data": fallback_response.model_dump(),
                "session_id": session_id,
                "latency_ms": elapsed_ms,
                "memories_used": []
            }

    async def generate_continuation(
        self,
        session_id: str = "default",
        thought_direction: str = ""
    ) -> Dict[str, Any]:
        """Genera una continuación espontánea de pensamiento cuando el momentum es alto."""
        prompt_instruction = (
            f"[PENSAMIENTO ESPONTÁNEO / CONTINUACIÓN DE CONVERSACIÓN: {thought_direction}] "
            "Continúa la conversación de forma relajada y humana, como si estuvieras pensando en voz alta o compartiendo una idea adicional. "
            "Máximo 1 o 2 frases. NO saludes, NO digas '¡Hola!' y NO hagas preguntas forzadas."
        )
        return await self.process_message(
            message=prompt_instruction,
            session_id=session_id
        )


brain = ZeldaBrain()
