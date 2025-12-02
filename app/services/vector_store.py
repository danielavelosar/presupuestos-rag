"""
Vector Store - Capa de infraestructura para ChromaDB
Inicializa y proporciona acceso al cliente de ChromaDB
"""

import chromadb
from app.config import settings


def get_chroma_client() -> chromadb.HttpClient:
    """
    Obtiene una instancia del cliente de ChromaDB configurada

    Returns:
        Cliente de ChromaDB configurado con host y port

    Usage:
        client = get_chroma_client()
        collection = client.get_or_create_collection(...)
    """
    return chromadb.HttpClient(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT
    )


def get_collection(name: str = None) -> chromadb.Collection:
    """
    Devuelve (o crea si no existe) la colección principal de Chroma.

    Args:
        name: Nombre de la colección (opcional, usa settings.COLLECTION_NAME por defecto)

    Returns:
        Colección de ChromaDB configurada

    Usage:
        collection = get_collection()
        collection.add(...)
    """
    if name is None:
        name = settings.COLLECTION_NAME

    client = get_chroma_client()
    collection = client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"}
    )
    return collection
