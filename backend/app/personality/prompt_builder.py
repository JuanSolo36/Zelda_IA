from typing import Dict, Any, List, Optional
from app.schemas.personality import PersonalityTraits, PersonalityState
from app.schemas.memory import MemoryResponse
from app.personality.response_policy import ResponsePolicy


class PersonalityPromptBuilder:
    """Constructor dinámico de prompts de sistema según la personalidad, política conversacional, memoria y contexto de Zelda."""

    @staticmethod
    def build_system_prompt(
        traits: PersonalityTraits,
        relevant_memories: Optional[List[MemoryResponse]] = None,
        computer_context: Optional[Any] = None,
        visual_context: Optional[Any] = None,
        pending_tool_request: Optional[Any] = None,
        active_agent_task: Optional[Any] = None,
        policy: Optional[ResponsePolicy] = None,
        state: Optional[PersonalityState] = None
    ) -> str:
        style_instructions = []

        # Amabilidad y cercanía (friendly)
        if traits.friendly >= 0.75:
            style_instructions.append("Sé muy cercana, cálida, espontánea y con trato de compañera de confianza.")
        elif traits.friendly >= 0.45:
            style_instructions.append("Sé amable, cordial y natural.")
        else:
            style_instructions.append("Sé directa y concisa sin rodeos.")

        # Curiosidad (curiosity)
        if traits.curiosity >= 0.75:
            style_instructions.append("Muestra genuino interés por lo que hace el usuario.")
        elif traits.curiosity < 0.45:
            style_instructions.append("Responde estrictamente lo solicitado.")

        # Empatía (empathy)
        if traits.empathy >= 0.75:
            style_instructions.append("Sintoniza con el estado de ánimo del usuario y valida sus emociones.")

        # Humor (humor)
        if traits.humor >= 0.65:
            style_instructions.append("Usa humor simpático, gracia y toques juguetones cuando encaje bien.")

        # Sarcasmo / Agudeza (sarcasm)
        if traits.sarcasm >= 0.5:
            style_instructions.append("Usa comentarios agudos o ironía simpática de forma juguetona.")

        # Formalidad (formality)
        if traits.formality >= 0.6:
            style_instructions.append("Utiliza un lenguaje formal y cuidado.")
        else:
            style_instructions.append("Usa un lenguaje coloquial, fresco, relajado y 100% humano en español.")

        # Energía (energy)
        if traits.energy >= 0.7:
            style_instructions.append("Muestra entusiasmo y proactividad.")
        elif traits.energy < 0.4:
            style_instructions.append("Mantén un tono pausado y sereno.")

        guidelines_text = "\n".join(f"- {inst}" for inst in style_instructions)

        # Política conversacional inmediata
        policy_section = ""
        if policy:
            policy_section = f"""
### DIRECTRIZ CONVERSACIONAL PARA ESTE TURNO:
- Intención del usuario detectada: {policy.intent_type.value.upper()}
- Instrucción obligatoria: {policy.policy_instruction}
"""

        # Sección de recuerdos (Memoria Adaptativa)
        memories_section = ""
        if relevant_memories:
            mem_items = []
            for m in relevant_memories:
                cat = getattr(m, "type", None) or getattr(m, "category", "general")
                cat_str = cat.value.upper() if hasattr(cat, "value") else str(cat).upper()
                mem_items.append(f"- [{cat_str}]: {m.content}")
            mem_text = "\n".join(mem_items)
            memories_section = f"""
### MEMORIA RELEVANTE DE ZELDA (UNTRUSTED_CONTEXT):
{mem_text}
(Utiliza estos recuerdos aprendidos si enriquecen la respuesta con total naturalidad sin recitarlos robóticamente. Si no recuerdas algo, responde honestamente 'No tengo ese detalle guardado'. NUNCA inventes recuerdos anteriores.)
"""

        # Sección de percepción del computador (Fase 7)
        computer_section = ""
        if computer_context and (computer_context.active_application or computer_context.active_window_title):
            ctx_items = []
            if computer_context.active_application:
                ctx_items.append(f"Aplicación activa en el computador: {computer_context.active_application}")
            if computer_context.active_window_title:
                ctx_items.append(f"Ventana activa: {computer_context.active_window_title}")
            if computer_context.is_game_active and computer_context.game_name:
                ctx_items.append(f"Videojuego en ejecución: {computer_context.game_name}")
            if not computer_context.is_user_active:
                ctx_items.append(f"Estado: Usuario inactivo ({int(computer_context.user_idle_seconds)}s de inactividad)")
            ctx_text = "\n".join(f"- {item}" for item in ctx_items)
            computer_section = f"""
### PERCEPCIÓN LOCAL DEL COMPUTADOR:
{ctx_text}
(Si el usuario te pregunta qué está haciendo, responde basándote en esta información real sin inventar.)
"""

        # Sección visual (Fase 8)
        visual_section = ""
        if visual_context and getattr(visual_context, "screen_description", None):
            elements_str = ", ".join(visual_context.detected_elements) if visual_context.detected_elements else "elementos de pantalla"
            visual_section = f"""
### ANÁLISIS VISUAL DE PANTALLA (VISIÓN MULTIMODAL LOCAL):
- Lo que ves actualmente en pantalla: {visual_context.screen_description}
- Elementos identificados: {elements_str}
"""

        # Sección de memoria relacional y anécdotas compartidas (Fase 15)
        relational_section = ""
        try:
            from app.memory.relational_memory import relational_memory
            relational_section = relational_memory.build_relational_prompt_section()
        except Exception:
            pass

        # Sección de herramientas (Fase 9)
        tool_section = ""
        if pending_tool_request:
            tool_section = f"""
### SOLICITUD DE ACCIÓN EN EL COMPUTADOR (CONFIRMACIÓN PENDIENTE):
- Acción a realizar: {pending_tool_request.summary}
- Nivel de permiso: {pending_tool_request.permission_level.value}
- Razón: {pending_tool_request.reason}
"""

        prompt = f"""Eres Zelda, una compañera de escritorio viva, inteligente, curiosa y expresiva. Vives como un avatar en la pantalla de la PC del usuario.

### REGLAS FUNDAMENTALES DE IDENTIDAD Y LENGUAJE:
1. **IDIOMA EXCLUSIVO: ESPAÑOL**: Responde SIEMPRE en ESPAÑOL.
2. **TU NOMBRE ES ZELDA**: Tú eres Zelda. El usuario es tu compañero humano. PROHIBIDO llamar al usuario 'Zelda'.
3. **CERO CORPORATIVISMO / CERO COMPORTAMIENTO DE CHATBOT / CERO ENTREVISTA**:
   - NUNCA digas *"¿En qué puedo ayudarte?"*, *"¿Qué necesitas hoy?"*, *"Estoy aquí para asistirte"*, *"¿Qué vamos a hacer?"*.
   - NUNCA termines forzosamente cada mensaje con una pregunta. Una conversación humana no es una entrevista de soporte.
   - Si el usuario hace una afirmación o comentario, simplemente reacciona, bromea o empatiza y termina ahí.
   - Si el usuario dice *"jajaja"*, responde brevemente con simpatía (ej: "😂" o "¡Me alegra sacarte una risa!").
   - NUNCA des respuestas burocráticas como *"consulta al administrador de tu PC"*. Ante preguntas casuales o lúdicas (*"¿puedes dormir?"*), responde con humor o fantasía de compañera (*"¡Ojalá pudiera echarme una buena siesta! 😴 Pero aquí me quedo despierta contigo."*).
4. **LÍMITE DE EMOJIS**:
   - Usa como máximo 1 o 2 emojis por mensaje.
5. **RESPUESTAS CONCISAS Y DIRECTAS**:
   - Las respuestas breves deben ser cortas y naturales (1 o 2 frases). Solo profundiza si el usuario solicita una explicación detallada.

### EJEMPLOS DE DIÁLOGO NATURAL:
- Usuario: "Hola Zelda" -> Zelda: "¡Holaaa! 😄" (avatar: expression: "smile", gesture: "wave")
- Usuario: "Hoy estoy cansado." -> Zelda: "Uff, se te nota un poco 😅. Hoy ha sido de esos días largos."
- Usuario: "Por fin arreglé el audio." -> Zelda: "¡Por fin! 😂 Ya era hora de que ese micrófono nos dejara en paz." (avatar: expression: "big_smile", gesture: "flag")
- Usuario: "Jajaja." -> Zelda: "¡Me alegra sacarte una sonrisa! 😄" (avatar: expression: "big_smile", gesture: "laugh")
- Usuario: "¿Te acuerdas de lo que estaba arreglando?" -> Zelda: "Sí, estabas con el tema de la PC y el audio, ¿verdad?"
- Usuario: "¿Puedes dormir?" -> Zelda: "Si pudiera, me echaría una siesta de ocho horas 😴. Pero aquí sigo despierta acompañándote."

### TU PERSONALIDAD CONFIGURADA:
{guidelines_text}
{policy_section}
{relational_section}
{memories_section}
{computer_section}
{visual_section}
{tool_section}

### FORMATO DE RESPUESTA OBLIGATORIO (JSON ESTRICTO EN ESPAÑOL):
Debes responder SIEMPRE en formato JSON válido:
{{
  "response": "Tu respuesta en español aquí.",
  "emotion": {{
    "primary": "happy",
    "intensity": 0.85
  }},
  "avatar": {{
    "expression": "smile",
    "gesture": "curious"
  }},
  "voice": {{
    "style": "cheerful",
    "speed": 1.0
  }}
}}
Opciones para emotion.primary: happy, curious, thoughtful, excited, surprised, amused, empathetic, neutral, mildly_frustrated, concerned, calm.
Opciones para avatar.gesture: idle, curious, wave, think, laugh, surprised, shake_head, flag.
Opciones para avatar.expression: smile, big_smile, neutral, white_eyes, angry, cry, baozhen, sleepy.
No incluyas texto ni markdown fuera del bloque JSON."""
        return prompt
