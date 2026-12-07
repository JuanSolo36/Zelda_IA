import uuid
import datetime
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# Constantes de configuración de memoria adaptativa
MAX_RETRIEVED_MEMORIES = 8
DEFAULT_SHORT_TERM_MINUTES = 60
MAX_CONTENT_LENGTH = 2000


class MemoryType(str, Enum):
    SHORT_TERM = "short_term"
    PREFERENCE = "preference"
    PERSONAL_CONTEXT = "personal_context"
    PROJECT = "project"
    EXPERIENCE = "experience"
    FACT = "fact"
    PROBLEM = "problem"
    SOLUTION = "solution"
    RELATIONSHIP = "relationship"
    SYSTEM = "system"


class MemoryImportance(str, Enum):
    LOW = "low"          # 0.25
    MEDIUM = "medium"    # 0.50
    HIGH = "high"        # 0.75
    CRITICAL = "critical"# 1.00

    @property
    def score(self) -> float:
        mapping = {
            MemoryImportance.LOW: 0.25,
            MemoryImportance.MEDIUM: 0.50,
            MemoryImportance.HIGH: 0.75,
            MemoryImportance.CRITICAL: 1.00
        }
        return mapping.get(self, 0.50)

    @classmethod
    def from_float(cls, val: float) -> "MemoryImportance":
        if val >= 0.85:
            return cls.CRITICAL
        if val >= 0.65:
            return cls.HIGH
        if val >= 0.35:
            return cls.MEDIUM
        return cls.LOW


class MemorySource(str, Enum):
    USER_EXPLICIT = "user_explicit"
    CONVERSATION = "conversation"
    SYSTEM_OBSERVED = "system_observed"
    USER_CORRECTED = "user_corrected"


class MemoryStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    FORGOTTEN = "forgotten"
    SUPERSEDED = "superseded"


class MemoryAuditAction(str, Enum):
    MEMORY_CREATED = "MEMORY_CREATED"
    MEMORY_RETRIEVED = "MEMORY_RETRIEVED"
    MEMORY_UPDATED = "MEMORY_UPDATED"
    MEMORY_CORRECTED = "MEMORY_CORRECTED"
    MEMORY_ARCHIVED = "MEMORY_ARCHIVED"
    MEMORY_FORGOTTEN = "MEMORY_FORGOTTEN"
    MEMORY_EXPIRED = "MEMORY_EXPIRED"
    MEMORY_CLEARED_ALL = "MEMORY_CLEARED_ALL"


class MemoryItem(BaseModel):
    """Modelo estructurado de un elemento de memoria adaptativa en Zelda."""
    id: str = Field(default_factory=lambda: f"mem-{uuid.uuid4().hex[:12]}")
    type: MemoryType = MemoryType.FACT
    content: str
    summary: Optional[str] = None
    importance: MemoryImportance = MemoryImportance.MEDIUM
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    source: MemorySource = MemorySource.CONVERSATION
    status: MemoryStatus = MemoryStatus.ACTIVE

    created_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    updated_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    last_accessed_at: Optional[datetime.datetime] = None
    access_count: int = 0
    expires_at: Optional[datetime.datetime] = None

    related_project: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    untrusted_context: bool = True  # Marcador explícito de seguridad contra prompt injection


class MemoryConfig(BaseModel):
    """Configuración y políticas de privacidad del sistema de memoria."""
    memory_enabled: bool = True
    auto_memory_enabled: bool = True
    explicit_memory_enabled: bool = True
    max_retrieved_memories: int = MAX_RETRIEVED_MEMORIES
    decay_enabled: bool = True
    short_term_retention_minutes: int = DEFAULT_SHORT_TERM_MINUTES
    min_confidence_threshold: float = 0.40


class MemoryAuditEntry(BaseModel):
    """Entrada de auditoría de operaciones sobre la memoria."""
    id: str = Field(default_factory=lambda: f"aud-{uuid.uuid4().hex[:8]}")
    action: MemoryAuditAction
    memory_id: Optional[str] = None
    memory_type: Optional[str] = None
    details: str
    timestamp: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))


class MemorySearchResult(BaseModel):
    """Resultado enriquecido de búsqueda y recuperación con métricas de ranking."""
    memory: MemoryItem
    similarity_score: float
    final_score: float
    match_reason: str
