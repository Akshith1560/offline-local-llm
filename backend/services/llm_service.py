#!/usr/bin/env python3
"""
LLM Service - High-level LLM operations (supports local Ollama/vLLM and cloud mode)
"""
from typing import Any, AsyncGenerator, Dict, List, Optional
import inspect
import logging

try:
    from backend.config import settings
except ImportError:
    from config import settings

try:
    from models.base import LLMFactory
except ImportError:
    from backend.models.base import LLMFactory

logger = logging.getLogger(__name__)


class _CloudHandlerAdapter:
    """Adapts CloudLLMHandler to the method names expected by LLMService."""

    def __init__(self, handler: Any) -> None:
        self._handler = handler

    @property
    def model_name(self) -> str:
        return getattr(self._handler, "model", "")

    @model_name.setter
    def model_name(self, value: str) -> None:
        if hasattr(self._handler, "model"):
            self._handler.model = value

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95,
    ) -> str:
        return await self._handler.generate(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def generate_stream(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95,
    ) -> AsyncGenerator[str, None]:
        async for chunk in self._handler.stream(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            yield chunk

    async def list_models(self) -> List[str]:
        return await self._handler.list_models()

    async def health_check(self) -> Dict[str, Any]:
        return await self._handler.health_check()

    async def shutdown(self) -> None:
        shutdown_fn = getattr(self._handler, "shutdown", None)
        if not callable(shutdown_fn):
            shutdown_fn = getattr(self._handler, "close", None)
        if callable(shutdown_fn):
            result = shutdown_fn()
            if inspect.isawaitable(result):
                await result


class LLMService:
    """
    Service for managing LLM operations across local and cloud runtimes.
    """

    def __init__(self, llm_instance: Any) -> None:
        self.llm = llm_instance

    @staticmethod
    async def create(framework: Optional[str] = None) -> "LLMService":
        """Create LLM service using cloud handler when enabled, else local factory."""
        cloud_mode = getattr(settings, "is_cloud", False)
        if framework == "cloud" and not cloud_mode:
            raise ValueError(
                "Cloud LLM is disabled when DEPLOYMENT_MODE=local"
            )
        use_cloud = cloud_mode
        if use_cloud:
            api_key = getattr(settings, "CLOUD_API_KEY", None)
            if not isinstance(api_key, str) or not api_key.strip():
                raise ValueError(
                    "CLOUD_API_KEY is required when cloud LLM is enabled"
                )
            try:
                from backend.models.cloud_handler import CloudLLMHandler
            except ImportError:
                from models.cloud_handler import CloudLLMHandler

            cloud_instance = CloudLLMHandler()
            return LLMService(_CloudHandlerAdapter(cloud_instance))

        target_framework = framework or getattr(settings, "llm_framework", "ollama")
        llm_instance = await LLMFactory.create(target_framework)
        return LLMService(llm_instance)

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95,
    ) -> str:
        """Generate response"""
        return await self.llm.generate(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        )

    async def generate_stream(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95,
    ) -> AsyncGenerator[str, None]:
        """Stream generation"""
        async for chunk in self.llm.generate_stream(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        ):
            yield chunk

    async def list_models(self) -> List[str]:
        """List models"""
        return await self.llm.list_models()

    async def switch_model(self, model_name: str) -> None:
        """Switch model"""
        self.llm.model_name = model_name
        logger.info(f"Switched to model: {model_name}")

    async def health_check(self) -> dict:
        """Health check"""
        return await self.llm.health_check()

    async def shutdown(self) -> None:
        """Shutdown"""
        await self.llm.shutdown()
