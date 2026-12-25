import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _resolve(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", env_file=None, case_sensitive=False)

    database_url: str = "sqlite:///learnable.db"
    api_url: str = "http://localhost:8000"
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7
    llm_provider: str = "auto"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    embedding_provider: str = "local"
    embedding_model: str = "hashed-ngram-384"
    chroma_persist_dir: str = "./backend/storage/chroma"
    file_storage_dir: str = "./backend/storage/uploads"
    max_upload_mb: int = 20
    chunk_size: int = 1000
    chunk_overlap: int = 150
    cors_origins: str = "http://localhost:8501,http://127.0.0.1:8501"

    # Global voice assistant (placeholders; set real values in .env)
    voice_enabled: bool = False
    voice_stt_provider: str = "deepgram"
    deepgram_api_key: str = ""
    deepgram_model: str = "nova-2"
    deepgram_language: str = "en-US"
    voice_tts_provider: str = "edge_tts"
    voice_tts_voice: str = "en-US-AriaNeural"
    voice_tts_rate: str = "+0%"
    voice_tts_volume: str = "+0%"
    voice_agent_provider: str = "huggingface"
    hf_api_token: str = ""
    hf_model_id: str = "Qwen/Qwen2.5-20B-Instruct"
    hf_inference_base_url: str = "https://api-inference.huggingface.co/models"
    voice_agent_max_tokens: int = 512
    voice_agent_temperature: float = 0.2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.jwt_secret:
            self.jwt_secret = secrets.token_urlsafe(48)
        _resolve(self.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
        _resolve(self.file_storage_dir).mkdir(parents=True, exist_ok=True)

    @property
    def chroma_path(self) -> Path:
        return _resolve(self.chroma_persist_dir)

    @property
    def storage_path(self) -> Path:
        return _resolve(self.file_storage_dir)


settings = Settings()
