from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "Internal Support Copilot"
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")
    embedding_model: str = Field(default="text-embedding-3-small", alias="EMBEDDING_MODEL")

    qdrant_url: str | None = Field(default=None, alias="QDRANT_URL")
    qdrant_path: str = Field(default=".qdrant", alias="QDRANT_PATH")
    qdrant_collection: str = Field(default="support_knowledge_base", alias="QDRANT_COLLECTION")

    chunk_size: int = Field(default=700, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=120, alias="CHUNK_OVERLAP")
    default_top_k: int = Field(default=5, alias="DEFAULT_TOP_K")

    auth_enabled: bool = Field(default=False, alias="AUTH_ENABLED")
    auth_tokens: str = Field(
        default=(
            '{"admin-dev-token":{"username":"admin","role":"admin"},'
            '"agent-dev-token":{"username":"agent","role":"agent"},'
            '"viewer-dev-token":{"username":"viewer","role":"viewer"}}'
        ),
        alias="AUTH_TOKENS",
    )

    sync_enabled: bool = Field(default=False, alias="SYNC_ENABLED")
    sync_interval_seconds: int = Field(default=900, alias="SYNC_INTERVAL_SECONDS")
    sync_sources_file: str = Field(default="app/data/sync_sources.json", alias="SYNC_SOURCES_FILE")
    sync_state_file: str = Field(default="app/data/sync_state.json", alias="SYNC_STATE_FILE")


@lru_cache
def get_settings() -> Settings:
    return Settings()
