import structlog
import os
from pathlib import Path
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
    AGENT_OLLAMA_TIMEOUT: float = float(os.getenv("AGENT_OLLAMA_TIMEOUT", "180"))
    AGENT_OLLAMA_NUM_PREDICT: int = int(os.getenv("AGENT_OLLAMA_NUM_PREDICT", "1024"))
    AGENT_OLLAMA_NUM_CTX: int = int(os.getenv("AGENT_OLLAMA_NUM_CTX", "4096"))
    AGENT_OLLAMA_NUM_THREAD: int = int(os.getenv("AGENT_OLLAMA_NUM_THREAD", "8"))
    AGENT_OLLAMA_NUM_GPU: int = int(os.getenv("AGENT_OLLAMA_NUM_GPU", "99"))
    AGENT_MAX_HISTORY_MESSAGES: int = int(os.getenv("AGENT_MAX_HISTORY_MESSAGES", "20"))
    AGENT_PROMPTS_DIR: str = os.getenv(
        "AGENT_PROMPTS_DIR",
        str(Path(__file__).parent / "prompts"),
    )

    @property
    def AGENT_SYSTEM_PROMPT(self) -> str:
        """Carga y concatena todos los .txt de la carpeta de prompts en orden alfabético,
        excluyendo los que empiezan con 99_ (usados como recordatorio al final)."""
        prompts_path = Path(self.AGENT_PROMPTS_DIR)
        if not prompts_path.is_dir():
            return "Eres el asistente IA de Pangea Esports. Responde en español."

        parts = []
        for txt_file in sorted(prompts_path.glob("*.txt")):
            if txt_file.name.startswith("99_"):
                continue
            content = txt_file.read_text(encoding="utf-8").strip()
            if content:
                parts.append(content)

        return "\n\n".join(parts) if parts else "Eres el asistente IA de Pangea Esports. Responde en español."

    @property
    def AGENT_REMINDER_PROMPT(self) -> str:
        """Carga los archivos 99_*.txt como recordatorio final de reglas."""
        prompts_path = Path(self.AGENT_PROMPTS_DIR)
        if not prompts_path.is_dir():
            return ""

        parts = []
        for txt_file in sorted(prompts_path.glob("99_*.txt")):
            content = txt_file.read_text(encoding="utf-8").strip()
            if content:
                parts.append(content)

        return "\n\n".join(parts)

    # ----------------------------------
    # Análisis Riot — Cooldown
    # ----------------------------------
    ANALYSIS_COOLDOWN_MINUTES: int = int(os.getenv("ANALYSIS_COOLDOWN_MINUTES", "5"))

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
