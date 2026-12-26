from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str = Field(min_length=32)
    token_minutes: int = 30
    gemini_api_key: str = ""
    chat_model: str = "gemini-3.5-flash-lite"
    embed_model: str = "gemini-embedding-001"


settings = Settings()
