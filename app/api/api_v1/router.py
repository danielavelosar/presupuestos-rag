"""
Router principal de API v1
Agrupa todos los endpoints en un solo router
"""

from fastapi import APIRouter

from app.api.api_v1.endpoints import rag, presupuestos  # , metadata


# ==================== ROUTER PRINCIPAL ====================

api_router = APIRouter()

# Incluir routers de endpoints
api_router.include_router(
    rag.router,
    prefix="/rag",
    tags=["RAG"]
)

api_router.include_router(
    presupuestos.router,
    prefix="/presupuestos",
    tags=["Presupuestos"]
)
#api_router.include_router(
#    metadata.router,
#    prefix="/metadata",
#    tags=["Metadata"]
#)