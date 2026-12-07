import uuid
import datetime
from sqlalchemy import Column, String, Float, Boolean, DateTime, Text, Integer
from app.database.base import Base


class MemoryModel(Base):
    """Modelo ORM persistente para el sistema de Memoria Adaptativa de Zelda."""
    __tablename__ = "memories"

    id = Column(String(64), primary_key=True, default=lambda: f"mem-{uuid.uuid4().hex[:12]}")
    content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    category = Column(String(32), default="fact", nullable=False)  # Para compatibilidad previa
    memory_type = Column(String(32), default="fact", nullable=False)
    importance = Column(Float, default=0.5, nullable=False)  # 0.0 a 1.0
    importance_level = Column(String(16), default="medium", nullable=False)
    confidence = Column(Float, default=0.9, nullable=False)  # 0.0 a 1.0
    source = Column(String(32), default="conversation", nullable=False)
    status = Column(String(32), default="active", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    related_project = Column(String(64), nullable=True)
    tags_json = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
    last_accessed_at = Column(DateTime, nullable=True)
    last_used_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    access_count = Column(Integer, default=0, nullable=False)

    embedding_json = Column(Text, nullable=True)  # Vector de embeddings almacenado en formato JSON
