import uuid
import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Boolean
from app.database.base import Base


class AgentTaskModel(Base):
    """Modelo ORM para almacenar las tareas compuestas del Agente Autónomo de Zelda."""
    __tablename__ = "agent_tasks"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(String(64), nullable=True, default="default")
    goal = Column(Text, nullable=False)
    state = Column(String(32), nullable=False, default="PLANNED")
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        onupdate=lambda: datetime.datetime.now(datetime.timezone.utc),
        nullable=False
    )
    completed_at = Column(DateTime, nullable=True)


class AgentTaskStepModel(Base):
    """Modelo ORM para los pasos secuenciales de una tarea del Agente."""
    __tablename__ = "agent_task_steps"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String(64), ForeignKey("agent_tasks.id", ondelete="CASCADE"), nullable=False)
    step_order = Column(Integer, nullable=False)
    tool_name = Column(String(64), nullable=False)
    parameters = Column(Text, nullable=False)  # JSON sanitizado serializado
    reason = Column(Text, nullable=True)
    state = Column(String(32), nullable=False, default="PLANNED")
    permission_request_id = Column(String(64), nullable=True)
    param_hash = Column(String(64), nullable=True)
    result = Column(Text, nullable=True)  # JSON serializado
    verification_result = Column(Text, nullable=True)  # JSON serializado
    error = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
