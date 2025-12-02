"""
Dependencias reutilizables para FastAPI
Dependency Injection para endpoints
"""
from datetime import datetime
from app.services.vector_store import get_collection
from app.services.rag_service import RAGService
from app.services.budget_service import BudgetService
from app.config import settings

def get_rag_service() -> RAGService:
      """
      Proporciona una instancia del servicio RAG

      Returns:
          RAGService configurado y listo para usar

      Usage:
          @app.post("/query")
          async def query(rag_service: RAGService =
  Depends(get_rag_service)):
              return await
  rag_service.process_query(request)
      """
      return RAGService()


def get_budget_service() -> BudgetService:
    """
    Proporciona una instancia del servicio de presupuestos

    Returns:
        BudgetService configurado y listo para usar

    Usage:
        @app.post("/presupuestos")
        async def generar(budget_service: BudgetService = Depends(get_budget_service)):
            return await budget_service.generar_presupuesto(request)
    """
    return BudgetService()


def get_db_status() -> dict:
    """
    Verifica el estado de ChromaDB

    Returns:
        Dict con estado de conexión y conteo de documentos

    Usage:
        @app.get("/health")
        async def health(db_status: dict = Depends(get_db_status)):
            return {"database": db_status}
    """
    try:
        collection = get_collection()
        count = collection.count()

        return {
            "connected": True,
            "documents_count": count,
            "last_check": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "connected": False,
            "documents_count": 0,
            "error": str(e),
            "last_check": datetime.now().isoformat()
        }


def get_llm_status() -> dict:
    """
    Verifica el estado de la configuración de OpenAI/LLM

    Returns:
        Dict con estado de configuración del LLM

    Usage:
        @app.get("/health")
        async def health(llm_status: dict = Depends(get_llm_status)):
            return {"openai": llm_status}
    """
    openai_configured = False
    openai_status = "not_configured"

    if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY != "sk-proj-your_actual_key_here":
        openai_configured = True
        openai_status = "configured"
        masked_key = f"{settings.OPENAI_API_KEY[:10]}...{settings.OPENAI_API_KEY[-4:]}"
    else:
        masked_key = "missing"

    return {
        "configured": openai_configured,
        "status": openai_status,
        "api_key_preview": masked_key,
        "embedding_model": settings.EMBEDDING_MODEL,
        "chat_model": settings.CHAT_MODEL,
        "temperature": settings.TEMPERATURE,
        "max_tokens": settings.MAX_TOKENS
    }

