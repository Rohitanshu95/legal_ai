from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    llm_provider: str = "openai"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    app_env: str = "development"
    sqlite_db_path: str = "poc.db"
    chroma_db_path: str = "chroma_db"
    upload_dir: str = "app/uploads"
    kb_data_dir: str = "app/kb_data"
    ca_templates_dir: str = "app/ca_templates"
    writ_templates_dir: str = "app/writ_templates"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
