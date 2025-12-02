"""
Endpoints relacionados con consultas RAG
"""
from fastapi import APIRouter, Depends, status, HTTPException
from app.dependencies import get_rag_service
from app.models import QueryResponse, QueryRequest

router = APIRouter()


@router.post(
    "/query",
    response_model=QueryResponse,
    summary="Realizar consulta RAG",
    description="Búsqueda semántica y generación de respuesta usando RAG",
    status_code=status.HTTP_200_OK
)
async def query_rag(
    request: QueryRequest,
    rag_service = Depends(get_rag_service)
):
    """
    Endpoint principal para consultas RAG
    
    Args:
        request: QueryRequest con la pregunta y filtros
        rag_service: Servicio RAG inyectado
        
    Returns:
        QueryResponse: Respuesta generada con resultados relevantes
        
    Raises:
        HTTPException: Si hay error en el procesamiento
        
    Example:
        ```json
        {
            "query": "¿Cuál es el precio del concreto 3000 PSI?",
            "top_k": 5,
            "fuente": "ICCU_2025",
            "categoria": "CIMIENTOS"
        }
        ```
    """
    try:
        # Delegar la lógica al servicio
        response = await rag_service.process_query(request)
        return response
    
    
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Hola jiji estoy probando: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error procesando query: {str(e)}"
        )