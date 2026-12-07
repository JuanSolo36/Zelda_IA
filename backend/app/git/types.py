import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class GitStatus(BaseModel):
    """Estado de trabajo de un repositorio Git."""
    current_branch: str = "main"
    is_clean: bool = True
    modified_files: List[str] = Field(default_factory=list)
    staged_files: List[str] = Field(default_factory=list)
    untracked_files: List[str] = Field(default_factory=list)
    total_changed_files: int = 0
    source: str = "untrusted_project_data"


class GitDiff(BaseModel):
    """Diferencias en el repositorio de Git."""
    diff_content: str = ""
    files_changed: List[str] = Field(default_factory=list)
    insertions: int = 0
    deletions: int = 0
    source: str = "untrusted_project_data"


class GitCheckpoint(BaseModel):
    """Checkpoint local y reversible creado por Zelda."""
    checkpoint_id: str
    tag_name: str
    message: str
    commit_hash: Optional[str] = None
    created_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    source: str = "untrusted_project_data"
