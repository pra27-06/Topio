from functools import lru_cache
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Topio API"
    environment: str = "development"
    frontend_origin: str = "http://localhost:3000"

    # Local Development Auth Bypass (MUST stay false in production)
    dev_bypass_auth: bool = False
    dev_bypass_user_id: str = "00000000-0000-0000-0000-000000000001"
    dev_bypass_user_email: str = "dev@topio.local"

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    # Multi-Model Router ("gemini_only" runs 100% on free Gemini; "hybrid" uses OpenAI when key is set)
    llm_provider_mode: Literal["gemini_only", "hybrid"] = "gemini_only"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_model: str = "gemini-2.5-flash"
    gemini_max_output_tokens: int = 16384

    # Diagram Fallback Search
    serper_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
