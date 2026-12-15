from functools import lru_cache
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator
from dotenv import load_dotenv

load_dotenv() 

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ArXivPulse"
    database_url: str = ""
    default_category: str = "cs.AI"
    default_max_results: int = 100

    embedding_provider: str = "gemini"
    embedding_model: str = "hash-128"
    embedding_dim: int = 128

    gemini_api_key: str | None = None
    gemini_embedding_model: str = "gemini-embedding-001"

    openai_api_key: str | None = None
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"

    @model_validator(mode="after")
    def require_database_url(self) -> "Settings":
        if not self.database_url or not self.database_url.strip():
            raise ValueError("DATABASE_URL environment variable is not set.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
