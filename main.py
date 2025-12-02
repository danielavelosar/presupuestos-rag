from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from app.config import settings
from app import get_db_status, get_llm_status
from app.api.api_v1 import api_router

app = FastAPI()

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especifica los dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Montar archivos estáticos
app.mount("/static", StaticFiles(directory="app/frontend/static"), name="static")

# Incluir routers de API
app.include_router(api_router) 


@app.get("/", tags=["Frontend"])
async def root():
    """Servir la página principal del frontend"""
    return FileResponse("app/frontend/templates/index.html")


@app.get("/health", tags=["Health"])
async def health_check(
    db_status: dict = Depends(get_db_status),
    llm_status: dict = Depends(get_llm_status)
):
    """Health check básico (lightweight)"""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "database": db_status,
        "openai": llm_status
    }

