from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "QueryMind AI"
    frontend_origin: str = "http://localhost:5173"
    llm_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    max_result_rows: int = 500
    max_upload_mb: int = 25
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
