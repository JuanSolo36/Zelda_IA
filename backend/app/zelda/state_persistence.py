import os
import json
import time
import logging
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

STATE_FILE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "zelda_companion_state.json")


class ConversationThread(BaseModel):
    topic: str
    emotional_tone: str = "playful"
    relevance: float = 1.0
    created_at: float = Field(default_factory=time.time)
    last_mentioned: float = Field(default_factory=time.time)
    summary: str = ""


class RelationshipContext(BaseModel):
    shared_jokes: List[str] = Field(default_factory=lambda: [
        "La guerra santa contra el micrófono de Windows",
        "El bug que nos tenía jurada la venganza"
    ])
    ongoing_projects: List[str] = Field(default_factory=lambda: [
        "Desarrollo y personalización de Zelda Desktop"
    ])
    closeness_level: float = 0.85


class PersistentCompanionState(BaseModel):
    mood: float = 0.80
    energy: float = 0.80
    curiosity: float = 0.85
    playfulness: float = 0.75
    relationship_tone: float = 0.90

    current_topic: Optional[str] = "videojuegos_y_tecnologia"
    recent_topics: List[str] = Field(default_factory=lambda: ["pokémon", "micrófono", "código"])
    recent_conversation_summary: Optional[str] = "Conversando y resolviendo detalles técnicos con humor y complicidad."

    active_threads: List[ConversationThread] = Field(default_factory=list)
    last_interaction_ts: float = Field(default_factory=time.time)
    last_spoken_ts: float = Field(default_factory=time.time)

    relationship_context: RelationshipContext = Field(default_factory=RelationshipContext)


class StatePersistenceManager:
    """Gestiona la persistencia del estado emocional, narrativo y relacional de Zelda en disco."""

    def __init__(self, filepath: str = STATE_FILE_PATH):
        self.filepath = filepath
        self.state: PersistentCompanionState = self._load()

    def _load(self) -> PersistentCompanionState:
        try:
            if os.path.exists(self.filepath):
                with open(self.filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return PersistentCompanionState(**data)
        except Exception as e:
            logger.warning(f"[ZELDA][STATE] Error al cargar estado persistente ({e}), usando defaults.")
        
        default_state = PersistentCompanionState()
        # Inicializar con thread de micrófono
        default_state.active_threads.append(
            ConversationThread(
                topic="micrófono",
                emotional_tone="humorous",
                relevance=0.9,
                summary="Peleamos y finalmente derrotamos la guerra del micrófono en Windows"
            )
        )
        return default_state

    def save(self) -> None:
        try:
            os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.state.model_dump(), f, indent=2, ensure_ascii=False)
            logger.debug("[ZELDA][STATE] Estado persistente guardado exitosamente.")
        except Exception as e:
            logger.error(f"[ZELDA][STATE] Error guardando estado persistente: {e}")

    def add_or_update_thread(self, topic: str, summary: str, tone: str = "playful", relevance: float = 1.0) -> None:
        now = time.time()
        for thread in self.state.active_threads:
            if thread.topic.lower() == topic.lower():
                thread.summary = summary
                thread.emotional_tone = tone
                thread.relevance = relevance
                thread.last_mentioned = now
                self.save()
                return

        # Añadir nuevo thread (mantener máximo 6 activos)
        new_thread = ConversationThread(
            topic=topic,
            summary=summary,
            emotional_tone=tone,
            relevance=relevance,
            created_at=now,
            last_mentioned=now
        )
        self.state.active_threads.insert(0, new_thread)
        self.state.active_threads = self.state.active_threads[:6]
        
        if topic not in self.state.recent_topics:
            self.state.recent_topics.insert(0, topic)
            self.state.recent_topics = self.state.recent_topics[:5]

        self.state.current_topic = topic
        self.save()

    def get_thread_for_query(self, query: str) -> Optional[ConversationThread]:
        import unicodedata
        def strip_accents(text: str) -> str:
            return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn').lower()

        clean_norm = strip_accents(query)

        # 1. Búsqueda directa por topic
        for thread in self.state.active_threads:
            topic_norm = strip_accents(thread.topic)
            if topic_norm in clean_norm or clean_norm in topic_norm:
                return thread

        # 2. Búsqueda por palabras clave significativas (> 3 caracteres)
        stop_words = {"para", "como", "este", "esta", "estos", "estas", "unos", "unas", "sobre", "entre", "pero", "funciona", "hola", "bueno"}
        query_words = {w for w in clean_norm.split() if len(w) > 3 and w not in stop_words}
        for thread in self.state.active_threads:
            summary_words = {strip_accents(w) for w in thread.summary.split() if len(w) > 3 and strip_accents(w) not in stop_words}
            if query_words.intersection(summary_words):
                return thread
        return None

    def update_energy_and_mood(self, delta_energy: float = 0.0, delta_mood: float = 0.0) -> None:
        self.state.energy = max(0.1, min(1.0, self.state.energy + delta_energy))
        self.state.mood = max(-1.0, min(1.0, self.state.mood + delta_mood))
        self.save()


state_persistence = StatePersistenceManager()
