import structlog
import os
from app.logger import configure_logging
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
from pydantic import Field

load_dotenv(".env")

class Settings(BaseSettings):
    # Application settings
    APP_NAME: str = os.getenv("APP_NAME")
    LOG_LEVEL: str = "INFO"
    PYTHON_PROFILING: bool = False
    
    # ----------------------------------
    # Server API RIOT - League of Leguends
    # ----------------------------------
    RIOT_LOL_API_KEY: str = os.getenv("RIOT_LOL_API_KEY")
    RIOT_LOL_SERVER_LOCATION: str = os.getenv("RIOT_LOL_SERVER_LOCATION")
    RIOT_LOL_BASE_URL: str = os.getenv("RIOT_LOL_BASE_URL")
    RIOT_LOL_REGIONAL_SERVER: str = os.getenv("RIOT_LOL_REGIONAL_SERVER")    
    # ----------------------------------
    # Google OAuth 2.0
    # ----------------------------------
    GOOGLE_OAUTH_CLIENT_ID: str = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
    GOOGLE_OAUTH_CLIENT_SECRET: str = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
    GOOGLE_OAUTH_REDIRECT_URI: str = os.getenv("GOOGLE_OAUTH_REDIRECT_URI")
    FRONTEND_AUTH_CALLBACK_URL: str = os.getenv("FRONTEND_AUTH_CALLBACK_URL")
    
    # ----------------------------------
    # JWT
    # ----------------------------------
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES"))
    
    # ----------------------------------
    # Google Calendar / Meet
    # ----------------------------------
    GOOGLE_CALENDAR_ID: str = os.getenv("GOOGLE_CALENDAR_ID")
    GOOGLE_CALENDAR_TIMEZONE: str = os.getenv("GOOGLE_CALENDAR_TIMEZONE")

    # ----------------------------------
    # AGENT IA LOCAL (Ollama)
    # ----------------------------------
    AGENT_OLLAMA_BASE_URL: str = os.getenv("AGENT_OLLAMA_BASE_URL", "http://localhost:11434")
    AGENT_OLLAMA_MODEL: str = os.getenv("AGENT_OLLAMA_MODEL", "deepseek-r1:14b")
    AGENT_SYSTEM_PROMPT: str = os.getenv(
        "AGENT_SYSTEM_PROMPT",
        "Eres el asistente IA de Pangea Esports. Ayudas a los usuarios con información sobre "
        "su cuenta, calendario de reuniones, datos de juegos y cualquier consulta relacionada "
        "con la plataforma. Responde de manera clara, concisa y en español."
    )

    # ----------------------------------
    # DATABASE POSTGRESS
    # ----------------------------------
    POSTGRES_DB_PASSWORD: str = os.getenv("POSTGRES_DB_PASSWORD")
    POSTGRES_DB_USER: str = os.getenv("POSTGRES_DB_USER")
    POSTGRES_DB_NAME: str = os.getenv("POSTGRES_DB_NAME")
    POSTGRES_DB_HOST: str = os.getenv("POSTGRES_DB_HOST")
    POSTGRES_DB_PORT: str = os.getenv("POSTGRES_DB_PORT")
    
    model_config = SettingsConfigDict(extra="ignore", env_file='.env')


settings = Settings()
configure_logging(settings.LOG_LEVEL)
logger = structlog.get_logger(settings.APP_NAME)
