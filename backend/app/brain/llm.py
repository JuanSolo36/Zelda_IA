import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Excepción base para errores de LLM."""
    pass


class OllamaConnectionError(LLMError):
    """Error cuando no es posible conectar con la instancia de Ollama."""
    pass


class OllamaTimeoutError(LLMError):
    """Error cuando la consulta a Ollama excede el tiempo límite."""
    pass


class OllamaModelNotFoundError(LLMError):
    """Error cuando el modelo solicitado no existe en Ollama."""
    pass


class LLMProvider(ABC):
    """Interfaz abstracta para proveedores de Modelos de Lenguaje (LLM)."""

    @abstractmethod
    async def generate_response(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        format_json: bool = False,
        **kwargs
    ) -> str:
        """Genera una respuesta de texto del modelo."""
        pass

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        format_json: bool = False,
        **kwargs
    ) -> str:
        """Envía un historial de conversación al modelo."""
        pass

    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        """Comprueba el estado del proveedor de LLM."""
        pass


class OllamaProvider(LLMProvider):
    """Implementación de proveedor local de LLM utilizando Ollama."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None
    ):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.timeout = timeout or settings.OLLAMA_TIMEOUT

    async def generate_response(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        format_json: bool = False,
        **kwargs
    ) -> str:
        url = f"{self.base_url}/api/generate"
        payload: Dict[str, Any] = {
            "model": kwargs.get("model", self.model),
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": kwargs.get("temperature", 0.7),
                "top_p": kwargs.get("top_p", 0.9),
            }
        }
        if system_prompt:
            payload["system"] = system_prompt
        if format_json:
            payload["format"] = "json"

        logger.debug(f"Enviando solicitud a Ollama (generate): {payload['model']}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                if response.status_code == 404:
                    raise OllamaModelNotFoundError(f"Modelo '{payload['model']}' no encontrado en Ollama.")
                response.raise_for_status()
                data = response.json()
                return data.get("response", "")
        except httpx.ConnectError as e:
            logger.error(f"Error de conexión con Ollama en {self.base_url}: {e}")
            raise OllamaConnectionError(f"No se pudo conectar con Ollama en {self.base_url}. Verifica que 'ollama serve' esté activo.")
        except httpx.TimeoutException as e:
            logger.error(f"Tiempo de espera agotado ({self.timeout}s) consultando a Ollama: {e}")
            raise OllamaTimeoutError(f"Tiempo de espera agotado al consultar a Ollama ({self.timeout}s).")
        except httpx.HTTPStatusError as e:
            logger.error(f"Error HTTP de Ollama ({e.response.status_code}): {e.response.text}")
            raise LLMError(f"Error HTTP de Ollama: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Error inesperado en OllamaProvider: {e}")
            raise LLMError(f"Error en OllamaProvider: {str(e)}")

    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        format_json: bool = False,
        **kwargs
    ) -> str:
        url = f"{self.base_url}/api/chat"
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        payload: Dict[str, Any] = {
            "model": kwargs.get("model", self.model),
            "messages": formatted_messages,
            "stream": False,
            "options": {
                "temperature": kwargs.get("temperature", 0.7),
                "top_p": kwargs.get("top_p", 0.9),
            }
        }
        if format_json:
            payload["format"] = "json"

        logger.debug(f"Enviando solicitud a Ollama (chat): {payload['model']} con {len(messages)} mensajes")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                if response.status_code == 404:
                    raise OllamaModelNotFoundError(f"Modelo '{payload['model']}' no encontrado en Ollama.")
                response.raise_for_status()
                data = response.json()
                return data.get("message", {}).get("content", "")
        except httpx.ConnectError as e:
            logger.error(f"Error de conexión con Ollama en {self.base_url}: {e}")
            raise OllamaConnectionError(f"No se pudo conectar con Ollama en {self.base_url}. Verifica que Ollama esté ejecutándose.")
        except httpx.TimeoutException as e:
            logger.error(f"Tiempo de espera agotado ({self.timeout}s) consultando a Ollama: {e}")
            raise OllamaTimeoutError(f"Tiempo de espera agotado al consultar a Ollama ({self.timeout}s).")
        except httpx.HTTPStatusError as e:
            logger.error(f"Error HTTP de Ollama ({e.response.status_code}): {e.response.text}")
            raise LLMError(f"Error HTTP de Ollama: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Error inesperado en OllamaProvider.chat: {e}")
            raise LLMError(f"Error en comunicación con Ollama: {str(e)}")

    async def check_health(self) -> Dict[str, Any]:
        url = f"{self.base_url}/api/tags"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    models = [m.get("name") for m in response.json().get("models", [])]
                    model_available = self.model in models or any(self.model in m for m in models)
                    return {
                        "available": True,
                        "base_url": self.base_url,
                        "target_model": self.model,
                        "model_installed": model_available,
                        "installed_models": models
                    }
                return {"available": False, "error": f"Status code: {response.status_code}"}
        except Exception as e:
            return {"available": False, "error": str(e), "base_url": self.base_url}
