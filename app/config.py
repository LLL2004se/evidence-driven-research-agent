from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    tavily_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    database_path: str = "data/research.db"
    database_url: str = ""
    max_subquestions: int = 4
    max_pages: int = 8
    max_revision_cycles: int = 2
    request_timeout_seconds: float = 15.0
    max_page_chars: int = 16000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
