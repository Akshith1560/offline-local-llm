#!/usr/bin/env python3
"""
Configuration management for the Offline / Cloud LLM System
"""

from typing import List, Literal, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )

    # Deployment Mode ("local" = Ollama/vLLM + sqlite-vec, "cloud" = Cloud API + Neon pgvector)
    DEPLOYMENT_MODE: Literal["local", "cloud"] = "local"

    # Application
    app_name: str = "OfflineLLM"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4

    # Local LLM Configuration
    llm_framework: str = "ollama"  # ollama, vllm, or both
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama2"

    # vLLM Configuration
    vllm_model_path: str = "/models/llama-2-7b-hf"
    vllm_tensor_parallel_size: int = 1
    vllm_gpu_memory_utilization: float = 0.9
    vllm_max_num_seqs: int = 32

    # Cloud LLM Configuration (Gemini / Groq / Together OpenAI-compatible)
    CLOUD_API_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    CLOUD_API_KEY: Optional[str] = None
    DEFAULT_CLOUD_MODEL: str = "gemini-3.8-flash"
    CLOUD_EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSIONS: int = 1536

    # Vector Database (Local embedded sqlite-vec + Cloud Neon pgvector)
    vector_db_type: str = "sqlite_vec"
    vector_db_path: str = "./private_data"
    # Legacy ChromaDB path retained only for one-shot migration scripts
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    NEON_DATABASE_URL: Optional[str] = None

    # Document Processing
    max_upload_size: int = 100  # MB
    allowed_extensions: str = "pdf,txt,doc,docx,md"
    chunk_size: int = 500
    chunk_overlap: int = 50

    # API Settings
    api_version: str = "v1"
    max_context_window: int = 4096
    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.95

    # CORS (supports both original cors_origins and Render's ALLOWED_ORIGINS)
    cors_origins: str = "http://localhost:3000,http://localhost:8080"
    ALLOWED_ORIGINS: Optional[str] = None
    cors_allow_credentials: bool = True

    # Security
    api_key_enabled: bool = False
    api_key: str = ""

    # Performance
    request_timeout: int = 30
    batch_size: int = 32
    num_workers: int = 4

    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 8001

    @property
    def is_cloud(self) -> bool:
        return self.DEPLOYMENT_MODE == "cloud"

    @property
    def cors_origin_list(self) -> List[str]:
        raw = self.ALLOWED_ORIGINS or self.cors_origins
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    def validate_mode(self) -> None:
        if self.is_cloud and not self.CLOUD_API_KEY:
            raise ValueError("CLOUD_API_KEY is required when DEPLOYMENT_MODE=cloud")


# Create settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the settings instance"""
    return settings
