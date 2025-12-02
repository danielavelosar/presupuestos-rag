"""
Endpoints relacionados con generación de presupuestos
"""

from fastapi import APIRouter, HTTPException, status, Depends
from typing import List

from app.models import PresupuestoRequest, PresupuestoResponse
from app.services.budget_service import BudgetService
from app.dependencies import get_budget_service


router = APIRouter()


@router.post(
    "/",
    response_model=PresupuestoResponse,
    summary="Generar presupuesto",
    description="Genera un presupuesto detallado a partir de items seleccionados",
    status_code=status.HTTP_200_OK
)
async def generar_presupuesto(
    request: PresupuestoRequest,
    budget_service: BudgetService = Depends(get_budget_service)
):
    """
    Endpoint para generar presupuestos
    
    Args:
        request: PresupuestoRequest con items y cantidades
        budget_service: Servicio de presupuestos inyectado
        
    Returns:
        PresupuestoResponse: Presupuesto generado con totales
        
    Example:
        ```json
        {
            "descripcion_proyecto": "Construcción Muro de Contención",
            "items": ["2.6", "4.18"],
            "cantidades": [10, 5]
        }
        ```
    """
    try:
        presupuesto = await budget_service.generar_presupuesto(request)
        return presupuesto
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando presupuesto: {str(e)}"
        )


@router.post(
    "/from-query",
    summary="Generar presupuesto desde consulta en lenguaje natural",
    description="Usa RAG para identificar items y genera presupuesto automáticamente"
)
async def presupuesto_from_query(
    query: str,
    budget_service: BudgetService = Depends(get_budget_service)
):
    """
    Genera presupuesto a partir de una descripción en lenguaje natural
    
    Example:
        query = "Necesito presupuestar un muro de contención de 10 metros"
    """
    try:
        # TODO: Integrar con RAG para identificar items
        # TODO: Estimar cantidades basadas en la descripción
        
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Funcionalidad en desarrollo"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error: {str(e)}"
        )


@router.get(
    "/{presupuesto_id}",
    summary="Obtener presupuesto por ID",
    description="Recupera un presupuesto previamente generado"
)
async def get_presupuesto(
    presupuesto_id: str,
    budget_service: BudgetService = Depends(get_budget_service)
):
    """
    Obtiene un presupuesto guardado
    
    TODO: Implementar persistencia de presupuestos
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Funcionalidad en desarrollo"
    )


@router.get(
    "/all",
    summary="Listar presupuestos",
    description="Lista todos los presupuestos del usuario"
)
async def list_presupuestos(
    skip: int = 0,
    limit: int = 10,
    budget_service: BudgetService = Depends(get_budget_service)
):
    """
    Lista presupuestos con paginación
    
    TODO: Implementar persistencia de presupuestos
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Funcionalidad en desarrollo"
    )