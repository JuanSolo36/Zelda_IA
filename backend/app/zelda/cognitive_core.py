import logging
from typing import Dict, Any, List, Optional
from app.schemas.personality import PersonalityTraits, PersonalityState
from app.personality.prompt_builder import PersonalityPromptBuilder
from app.zelda.knowledge_grounding import knowledge_grounding
from app.memory.relational_memory import relational_memory

logger = logging.getLogger(__name__)


class ZeldaCognitiveCore:
    """Núcleo cognitivo central de Zelda que equilibra contexto, memoria, personalidad viva y honestidad epistémica."""

    @classmethod
    def assemble_system_prompt(
        cls,
        traits: PersonalityTraits,
        relevant_memories: Optional[List[Any]] = None,
        computer_context: Optional[Any] = None,
        visual_context: Optional[Any] = None,
        pending_tool_request: Optional[Any] = None,
        active_agent_task: Optional[Any] = None,
        policy: Optional[Any] = None,
        state: Optional[PersonalityState] = None,
        user_message: str = ""
    ) -> str:
        # 1. Obtener prompt base de personalidad
        base_prompt = PersonalityPromptBuilder.build_system_prompt(
            traits=traits,
            relevant_memories=relevant_memories,
            computer_context=computer_context,
            visual_context=visual_context,
            pending_tool_request=pending_tool_request,
            active_agent_task=active_agent_task,
            policy=policy,
            state=state
        )

        # 2. Inyectar reglas de grounding y honestidad
        mem_texts = [m.content for m in (relevant_memories or []) if hasattr(m, 'content')]
        grounding_section = knowledge_grounding.analyze_grounding_needs(user_message, mem_texts)

        # 3. Influencia del estado interno dinámico en el estilo
        state_section = ""
        # 4. Inyectar directriz de autoridad unificada
        from app.zelda.personality_authority import personality_authority
        eval_result = personality_authority.evaluate_turn(user_message)
        auth_section = eval_result.get("authority_directive", "")

        assembled = f"{base_prompt}\n{state_section}\n{auth_section}\n{grounding_section}"
        return assembled


cognitive_core = ZeldaCognitiveCore()
