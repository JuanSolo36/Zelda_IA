import json
import logging
import asyncio
import httpx
from typing import Optional, Dict, Any
from app.perception.vision.provider import VisionProvider, VisionError

logger = logging.getLogger(__name__)


class OllamaVisionProvider(VisionProvider):
    """Proveedor de visión multimodal local mediante Ollama."""

    def __init__(
        self,
        model_name: str = "moondream",
        base_url: str = "http://localhost:11434",
        timeout_seconds: float = 40.0
    ):
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout_seconds

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    models = [m.get("name", "").split(":")[0] for m in res.json().get("models", [])]
                    return any(self.model_name.split(":")[0] in m for m in models)
        except Exception as e:
            logger.debug(f"Servidor Ollama no disponible para visión: {e}")
        return False

    async def analyze_image(
        self,
        image_base64: str,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> str:
        if not image_base64:
            raise VisionError("No se proporcionó imagen en Base64 para analizar.")

        clean_prompt = prompt.strip() if prompt and prompt.strip() else "Describe what is on this screen in detail."

        payload = {
            "model": self.model_name,
            "prompt": clean_prompt,
            "images": [image_base64],
            "stream": False,
            "options": {
                "temperature": 0.2
            }
        }

        url = f"{self.base_url}/api/generate"
        logger.info(f"Enviando captura de pantalla a modelo de visión local '{self.model_name}'...")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)

                if response.status_code != 200:
                    raise VisionError(f"Ollama retornó código de error {response.status_code}: {response.text}")

                data = response.json()
                description = data.get("response", "").strip()

                if not description:
                    raise VisionError("El modelo de visión devolvió una respuesta vacía.")

                logger.info(f"Análisis visual completado ({len(description)} chars): {description[:80]}...")
                return description

        except httpx.TimeoutException:
            logger.error(f"Timeout ({self.timeout}s) durante análisis visual en Ollama.")
            raise VisionError(f"Tiempo de espera agotado al analizar imagen con {self.model_name}.")
        except Exception as e:
            logger.error(f"Error durante inferencia multimodal en Ollama: {e}")
            raise VisionError(f"Fallo en visión local: {e}") from e
