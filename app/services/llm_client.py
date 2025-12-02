"""
Cliente LLM - Capa de infraestructura para OpenAI
Inicializa y proporciona acceso al cliente de OpenAI
"""

from openai import OpenAI
from app.config import settings


def get_openai_client() -> OpenAI:
    """
    Obtiene una instancia del cliente de OpenAI configurada

    Returns:
        Cliente de OpenAI configurado con API key

    Usage:
        client = get_openai_client()
        response = client.embeddings.create(...)
    """
    return OpenAI(api_key=settings.OPENAI_API_KEY)
