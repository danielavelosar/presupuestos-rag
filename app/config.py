"""
Configuración de la aplicación Constructor AI
"""

from dotenv import load_dotenv
from functools import lru_cache
import os


load_dotenv()

class Settings:
    # OpenAI API Configuration
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # Application Settings
    APP_NAME: str = os.getenv("APP_NAME", "Constructor AI")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Server Configuration
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    # Database Configuration
    CHROMA_PERSIST_DIRECTORY: str = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "constructor_apu")
    CHROMA_HOST: str = os.getenv("CHROMA_HOST", "chroma")
    CHROMA_PORT: int = int(os.getenv("CHROMA_PORT", "8000"))

    # Model Configuration
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    CHAT_MODEL: str = os.getenv("CHAT_MODEL", "gpt-4o-mini")
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "1000"))
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.3"))

    # Retrieval Configuration
    TOP_K_RESULTS: int = int(os.getenv("TOP_K_RESULTS", "5"))
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))

    def validate(self) -> None:
        """Valida que las variables requeridas estén presentes"""
        if not self.OPENAI_API_KEY or self.OPENAI_API_KEY == "sk-proj-your_actual_key_here":
            raise ValueError(
                "OPENAI_API_KEY no está configurada o tiene el valor por defecto. "
                "Por favor, actualiza el archivo .env con tu API key de OpenAI."
            )

@lru_cache()
def get_settings() -> Settings:
    """
    Singleton para obtener settings (cached)
    Uso: settings = get_settings()
    """
    settings_instance = Settings()
    settings_instance.validate()
    return settings_instance


# Instancia global de settings
settings = get_settings()