import os
import json
import logging
from app.memory.types import MemoryConfig

logger = logging.getLogger(__name__)


class MemoryPrivacyManager:
    """Gestor de políticas de privacidad y configuración de memoria de Zelda."""

    def __init__(self, config_path: str = "data/memory_config.json"):
        self.config_path = config_path
        self._config = MemoryConfig()
        self._load()

    @property
    def config(self) -> MemoryConfig:
        return self._config

    def _load(self) -> None:
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._config = MemoryConfig(**data)
            except Exception as e:
                logger.warning(f"Error cargando configuración de memoria: {e}")

    def _save(self) -> None:
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config.model_dump(), f, indent=2)
        except Exception as e:
            logger.warning(f"Error guardando configuración de memoria: {e}")

    def update_config(self, new_config: MemoryConfig) -> MemoryConfig:
        self._config = new_config
        self._save()
        logger.info(f"Configuración de memoria actualizada: memory_enabled={self._config.memory_enabled}, auto={self._config.auto_memory_enabled}")
        return self._config

    def is_memory_enabled(self) -> bool:
        return self._config.memory_enabled

    def is_auto_memory_enabled(self) -> bool:
        return self._config.memory_enabled and self._config.auto_memory_enabled

    def is_explicit_memory_enabled(self) -> bool:
        return self._config.memory_enabled and self._config.explicit_memory_enabled


memory_privacy_manager = MemoryPrivacyManager()
