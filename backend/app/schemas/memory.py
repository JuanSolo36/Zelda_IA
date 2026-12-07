import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class MemoryCreateRequest(BaseModel):
    content: str = Field(..., min_length=2, max_length=2000, description="Contenido de la memoria a almacenar")
    category: str = Field("preference", description="Categoría: preference, project, personal_context, habit, interest, instruction, relationship, other")
    importance: float = Field(0.8, ge=0.0, le=1.0, description="Nivel de relevancia (0.0 a 1.0)")
    confidence: float = Field(1.0, ge=0.0, le=1.0, description="Nivel de certeza de la información")
    source: str = Field("user_manual", description="Origen de la memoria")


class MemoryUpdateRequest(BaseModel):
    content: Optional[str] = Field(None, min_length=2, max_length=2000)
    category: Optional[str] = None
    importance: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_active: Optional[bool] = None


class MemoryResponse(BaseModel):
    id: str
    content: str
    category: str
    importance: float
    confidence: float
    source: str
    is_active: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    last_used_at: Optional[datetime.datetime] = None
    similarity: Optional[float] = None


class MemoryListResponse(BaseModel):
    success: bool
    memories: List[MemoryResponse]
    total: int
