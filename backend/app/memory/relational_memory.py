import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class OngoingProject(BaseModel):
    name: str
    topics: List[str] = Field(default_factory=list)
    status: str = "active"
    notes: Optional[str] = None


class SharedJoke(BaseModel):
    topic: str
    summary: str
    fun_reference: str


class RelationshipContext(BaseModel):
    trust_level: float = Field(0.9, ge=0.0, le=1.0)
    complicity_tone: str = "cómplice, cercano y amistoso"
    shared_history: List[str] = Field(default_factory=list)


class RelationalMemoryManager:
    """Gestor de memoria relacional y anécdotas compartidas para dotar a Zelda de continuidad humana."""

    def __init__(self):
        self.projects: List[OngoingProject] = [
            OngoingProject(
                name="Proyecto Zelda",
                topics=["Live2D", "audio", "VAD", "MediaRecorder", "personalidad viva", "asistente de escritorio"],
                status="active",
                notes="Desarrollo conjunto de su propio avatar y presencia en el PC"
            )
        ]
        self.shared_jokes: List[SharedJoke] = [
            SharedJoke(
                topic="micrófono",
                summary="El micrófono que dio bastante guerra durante las pruebas anteriores",
                fun_reference="Ese micrófono que nos declaró la guerra pero logramos domar."
            )
        ]
        self.relationship: RelationshipContext = RelationshipContext(
            trust_level=0.92,
            complicity_tone="alta confianza y compañerismo lúdico",
            shared_history=[
                "Han estado trabajando juntos en la estabilidad de voz y el avatar Live2D.",
                "Zelda reside en el escritorio acompañando el trabajo del usuario."
            ]
        )

    def add_project(self, name: str, topics: List[str], notes: Optional[str] = None):
        self.projects.append(OngoingProject(name=name, topics=topics, notes=notes))

    def add_joke(self, topic: str, summary: str, fun_reference: str):
        self.shared_jokes.append(SharedJoke(topic=topic, summary=summary, fun_reference=fun_reference))

    def build_relational_prompt_section(self) -> str:
        """Genera la sección contextual de memoria relacional para el prompt de sistema."""
        proj_lines = []
        for p in self.projects:
            topics_str = ", ".join(p.topics)
            proj_lines.append(f"- {p.name} (temas: {topics_str})")

        joke_lines = []
        for j in self.shared_jokes:
            joke_lines.append(f"- Anécdota de {j.topic}: {j.summary} -> '{j.fun_reference}'")

        history_lines = [f"- {h}" for h in self.relationship.shared_history]

        return f"""
### CONTEXTO RELACIONAL Y ANÉCDOTAS COMPARTIDAS:
- Tono de la relación: {self.relationship.complicity_tone} (Confianza: {int(self.relationship.trust_level*100)}%)
- Proyectos en curso conocidos:
{chr(10).join(proj_lines)}
- Anécdotas y bromas compartidas:
{chr(10).join(joke_lines)}
- Historia reciente:
{chr(10).join(history_lines)}
(Usa este contexto relacional con total naturalidad si el tema surge en la conversación. NUNCA lo recites como una base de datos o informe de memoria.)
"""


relational_memory = RelationalMemoryManager()
