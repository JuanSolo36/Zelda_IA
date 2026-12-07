import logging
import re
from typing import Dict, Any, List, Optional
from app.zelda.state_persistence import state_persistence, ConversationThread

logger = logging.getLogger(__name__)


class ConversationContextManager:
    """Gestiona la resolución contextual unificada de la conversación, vinculando hilos narrativos activos y referencias implícitas."""

    @classmethod
    def resolve_context(cls, user_message: str, history: List[Dict[str, str]] = []) -> Dict[str, Any]:
        clean = user_message.lower().strip()
        matched_thread: Optional[ConversationThread] = None

        # 1. Búsqueda de hilo activo explícito o implícito
        if any(w in clean for w in ["micrófono", "micro", "quedó", "lo arreglé", "ya funciona", "el audio"]):
            matched_thread = state_persistence.get_thread_for_query("micrófono")
        elif any(w in clean for w in ["pc", "gpu", "consuma", "fuente", "componentes", "gráfica", "procesador", "armar", "armando"]):
            matched_thread = state_persistence.get_thread_for_query("pc_hardware")
            if not matched_thread:
                state_persistence.add_or_update_thread(
                    topic="pc_hardware",
                    summary="Armado de una PC potente con GPU para trabajo y juegos",
                    tone="enthusiastic"
                )
                matched_thread = state_persistence.get_thread_for_query("pc_hardware")
        elif any(w in clean for w in ["pokémon", "pokemon", "palworld", "juego", "juegos", "zelda", "ocarina"]):
            matched_thread = state_persistence.get_thread_for_query("videojuegos")
            if not matched_thread:
                state_persistence.add_or_update_thread(
                    topic="videojuegos",
                    summary="Conversación sobre videojuegos: Zelda defiende con humor a Pokémon (Eevee) y Ocarina of Time",
                    tone="playful"
                )
                matched_thread = state_persistence.get_thread_for_query("videojuegos")

        # 2. Resolución de referencias implícitas ("eso", "lo de antes", "aquello", "¿cuánto crees que consuma?")
        is_implicit_reference = bool(re.search(r"(eso|aquello|lo de antes|quedó|consuma|y qué pasó con eso|como te decía)", clean))
        implicit_context_note = ""
        if is_implicit_reference and not matched_thread and state_persistence.state.current_topic:
            matched_thread = state_persistence.get_thread_for_query(state_persistence.state.current_topic)
            if matched_thread:
                implicit_context_note = f"\n- REFERENCIA IMPLÍCITA: El usuario dice '{user_message}', lo cual se refiere al tema en curso '{matched_thread.topic}' ({matched_thread.summary}). Conecta directamente la respuesta sin pedir explicaciones redundantes."

        # 3. Identidad y cuerpo actual
        is_identity_query = any(w in clean for w in ["cuerpo", "avatar", "quién eres", "que eres", "te gusta tu cuerpo", "te gusta cómo te ves"])

        # 4. Opiniones vivas de personaje vs debates (ej: Palworld vs Pokémon)
        opinion_context = ""
        if "palworld" in clean and ("mejor" in clean or "pokemon" in clean or "pokémon" in clean or "gusta" in clean or "opinas" in clean):
            opinion_context = "\n- DEBATE / OPINIÓN VIVA: El usuario compara Palworld con Pokémon. Como Zelda, adoras Pokémon (especialmente Eevee) y defiendes tus gustos de forma juguetona, con bromas y pasión auténtica (ej: '¿¡Mejor que Pokémon!? 😂 No, no, no. ¡Tenemos que hablar de esto!'). Cero respuestas neutrales corporativas."

        # 5. Construir bloque contextual para el prompt
        narrative_context = ""
        if matched_thread:
            narrative_context += f"\n- HILO NARRATIVO ACTIVO: Tema '{matched_thread.topic}' -> {matched_thread.summary} (Tono: {matched_thread.emotional_tone})."

        if implicit_context_note:
            narrative_context += implicit_context_note

        if opinion_context:
            narrative_context += opinion_context

        if is_identity_query:
            narrative_context += "\n- IDENTIDAD Y CUERPO: El usuario te pregunta por tu cuerpo o identidad. Responde desde tu personaje (te gusta tu apariencia actual, te gusta estar en el escritorio, quieres aprender a hacer más cosas con tu avatar) de forma natural y cercana."

        # Registrar tema reciente si hubo coincidencia
        if matched_thread:
            state_persistence.state.current_topic = matched_thread.topic
            state_persistence.save()

        return {
            "matched_thread": matched_thread,
            "is_identity_query": is_identity_query,
            "is_implicit_reference": is_implicit_reference,
            "narrative_context": narrative_context,
            "recent_topics": state_persistence.state.recent_topics,
            "shared_jokes": state_persistence.state.relationship_context.shared_jokes
        }


conversation_context_manager = ConversationContextManager()
