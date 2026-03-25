from abc import ABC, abstractmethod
from typing import List, Optional

import httpx
import structlog

from app.settings import settings
from app.exceptions import exceptions_agent

logger = structlog.get_logger(__name__)


class BaseLLMClient(ABC):
    """Interfaz abstracta para clientes LLM. Permite intercambiar el proveedor
    de IA (Ollama, OpenAI, Anthropic, etc.) sin modificar la lógica del chat."""

    @abstractmethod
    async def chat(self, messages: List[dict], model: Optional[str] = None) -> str:
        """Envía una lista de mensajes al LLM y retorna la respuesta como texto."""
        ...


class OllamaClient(BaseLLMClient):
    """Implementación concreta que se comunica con un servidor Ollama local."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None,
        timeout: Optional[float] = None,
    ):
        self._base_url = base_url or settings.AGENT_OLLAMA_BASE_URL
        self._default_model = default_model or settings.AGENT_OLLAMA_MODEL
        self._timeout = timeout or settings.AGENT_OLLAMA_TIMEOUT

    async def chat(self, messages: List[dict], model: Optional[str] = None) -> str:
        url = f"{self._base_url}/api/chat"
        model_name = model or self._default_model

        payload = {
            "model": model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": settings.AGENT_OLLAMA_NUM_PREDICT,
                "num_ctx": settings.AGENT_OLLAMA_NUM_CTX,
                "num_thread": settings.AGENT_OLLAMA_NUM_THREAD,
                "num_gpu": settings.AGENT_OLLAMA_NUM_GPU,
                "temperature": 0.4,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                content = data.get("message", {}).get("content", "")
                return self._strip_think_tags(content)
        except httpx.ConnectError:
            logger.error("agent_connection_failed", url=url)
            raise exceptions_agent.AgentConnectionException()
        except httpx.TimeoutException:
            logger.error("agent_timeout", url=url, timeout=self._timeout)
            raise exceptions_agent.AgentProcessingException(
                detail=f"El agente IA no respondió a tiempo (timeout: {self._timeout}s). "
                       "Intenta con un mensaje más corto o inténtalo de nuevo."
            )
        except httpx.HTTPStatusError as e:
            logger.error("agent_http_error", status=e.response.status_code, detail=str(e))
            raise exceptions_agent.AgentProcessingException(
                detail=f"El agente IA retornó un error: {e.response.status_code}"
            )
        except Exception as e:
            logger.error("agent_unexpected_error", error=str(e), exc_type=type(e).__name__, exc_repr=repr(e))
            raise exceptions_agent.AgentProcessingException(
                detail=f"Error inesperado al comunicarse con el agente IA: {type(e).__name__}: {e}"
            )

    @staticmethod
    def _strip_think_tags(text: str) -> str:
        """Elimina los bloques <think>...</think> que generan los modelos
        de razonamiento (deepseek-r1, etc.). Solo se envía la respuesta final."""
        import re
        return re.sub(r"<think>[\s\S]*?</think>", "", text).strip()


# Instancia por defecto — se puede reemplazar en tests o al cambiar de proveedor
llm_client: BaseLLMClient = OllamaClient()
