import uuid
import datetime
from sqlalchemy import Column, String, Float, Boolean, Integer, DateTime, Text, ForeignKey
from app.database.base import Base


class PersonalityProfileModel(Base):
    """Modelo ORM para almacenar el perfil persistente de personalidad de Zelda."""
    __tablename__ = "personality_profiles"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(64), default="Zelda", nullable=False)
    friendly = Column(Float, default=0.85, nullable=False)
    curiosity = Column(Float, default=0.90, nullable=False)
    empathy = Column(Float, default=0.85, nullable=False)
    humor = Column(Float, default=0.65, nullable=False)
    confidence = Column(Float, default=0.65, nullable=False)
    energy = Column(Float, default=0.70, nullable=False)
    formality = Column(Float, default=0.30, nullable=False)
    sarcasm = Column(Float, default=0.25, nullable=False)
    
    auto_evolution = Column(Boolean, default=True, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)


class PersonalityChangeModel(Base):
    """Modelo ORM para la auditoría y registro de cambios en los rasgos de personalidad."""
    __tablename__ = "personality_changes"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    profile_id = Column(String(64), ForeignKey("personality_profiles.id", ondelete="CASCADE"), nullable=False)
    trait = Column(String(32), nullable=False)
    old_value = Column(Float, nullable=False)
    new_value = Column(Float, nullable=False)
    reason = Column(Text, nullable=False)
    evidence = Column(Text, nullable=True)
    confidence = Column(Float, default=1.0, nullable=False)
    automatic = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
