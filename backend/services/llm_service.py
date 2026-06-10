#!/usr/bin/env python3
"""
LLM Service - High-level LLM operations
"""

from typing import List, AsyncGenerator
import logging
from models.base import LLMFactory

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for managing LLM operations
    """
    
    def __init__(self, llm_instance):
        self.llm = llm_instance
    
    @staticmethod
    async def create(framework: str):
        """Create LLM service"""
        llm_instance = await LLMFactory.create(framework)
        return LLMService(llm_instance)
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95
    ) -> str:
        """Generate response"""
        return await self.llm.generate(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p
        )
    
    async def generate_stream(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95
    ) -> AsyncGenerator[str, None]:
        """Stream generation"""
        async for chunk in self.llm.generate_stream(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p
        ):
            yield chunk
    
    async def list_models(self) -> List[str]:
        """List models"""
        return await self.llm.list_models()
    
    async def switch_model(self, model_name: str):
        """Switch model"""
        self.llm.model_name = model_name
        logger.info(f"Switched to model: {model_name}")
    
    async def health_check(self) -> dict:
        """Health check"""
        return await self.llm.health_check()
    
    async def shutdown(self):
        """Shutdown"""
        await self.llm.shutdown()
