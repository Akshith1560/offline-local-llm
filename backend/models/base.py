#!/usr/bin/env python3
"""
Base classes for LLM integration
"""

from abc import ABC, abstractmethod
from typing import List, AsyncGenerator, Optional
import logging

logger = logging.getLogger(__name__)


class BaseLLM(ABC):
    """
    Abstract base class for LLM implementations
    """
    
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self):
        """Initialize the LLM"""
        pass
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95
    ) -> str:
        """Generate text from prompt"""
        pass
    
    @abstractmethod
    async def generate_stream(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.95
    ) -> AsyncGenerator[str, None]:
        """Stream text generation"""
        pass
    
    @abstractmethod
    async def list_models(self) -> List[str]:
        """List available models"""
        pass
    
    @abstractmethod
    async def health_check(self) -> dict:
        """Check LLM health status"""
        pass
    
    @abstractmethod
    async def shutdown(self):
        """Shutdown the LLM"""
        pass


class LLMFactory:
    """
    Factory for creating LLM instances
    """
    
    _instances = {}
    
    @staticmethod
    async def create(framework: str, model_name: str = None) -> BaseLLM:
        """
        Create an LLM instance based on framework
        
        Args:
            framework: 'ollama', 'vllm', or 'both'
            model_name: Specific model to use
        
        Returns:
            BaseLLM instance
        """
        if framework == "ollama":
            from .ollama_handler import OllamaLLM
            instance = OllamaLLM(model_name or "llama2")
        elif framework == "vllm":
            from .vllm_handler import VllmLLM
            instance = VllmLLM(model_name or "meta-llama/Llama-2-7b-hf")
        elif framework == "both":
            from .hybrid_handler import HybridLLM
            instance = HybridLLM()
        else:
            raise ValueError(f"Unknown framework: {framework}")
        
        await instance.initialize()
        return instance
