"""
Modelos de datos para Constructor AI
Define las estructuras de datos para insumos, APUs y consultas
"""

"""
Modelos de datos para Constructor AI
Define las estructuras de datos para insumos, APUs y consultas
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum


class UnidadMedida(str, Enum):
    """Unidades de medida comunes en construcción"""
    UNIDAD = "UN"
    METRO_LINEAL = "ML"
    METRO_CUADRADO = "M2"
    METRO_CUBICO = "M3"
    KILOGRAMO = "KG"
    GALON = "GLN"
    HORA = "HR"
    DIA = "DD"
    JORNAL = "JRN"
    MES = "MES"


class TipoDocumento(str, Enum):
    """Tipos de documentos en la base de datos"""
    INSUMO = "insumo"
    APU = "apu"


class FuenteDatos(str, Enum):
    """Fuentes de datos disponibles"""
    CIO_2023 = "CIO_2023"
    ICCU_2025 = "ICCU_2025"


# ==================== MODELOS DE INSUMOS (Excel) ====================

class Insumo(BaseModel):
    """Modelo para insumos del archivo Excel CIO"""
    codigo: str = Field(..., description="Código único del insumo")
    descripcion: str = Field(..., description="Descripción del insumo")
    unidad: str = Field(..., description="Unidad de medida")
    grupo: Optional[str] = Field(None, description="Categoría/grupo del insumo")
    referencia: Optional[str] = Field(None, description="Referencia del producto")
    proveedor: Optional[str] = Field(None, description="Nombre del proveedor")
    valor_base: Optional[float] = Field(None, description="Precio sin IVA")
    iva_porcentaje: Optional[float] = Field(None, description="Porcentaje de IVA")
    precio: float = Field(..., description="Precio final con IVA")
    fecha: Optional[datetime] = Field(None, description="Fecha de vigencia")
    precio_unitario: Optional[float] = Field(None, description="Precio por unidad de empaque")
    moneda: Optional[str] = Field("COP", description="Moneda")
    
    class Config:
        json_schema_extra = {
            "example": {
                "codigo": "012538",
                "descripcion": "ABDOMEN (ABDOMINAL) OSAB - FUERZA",
                "unidad": "UN",
                "grupo": "DOTACION GIMNASIOS",
                "precio": 11152292.00,
                "fecha": "2019-10-23"
            }
        }


# ==================== MODELOS DE APU (PDF) ====================

class APU(BaseModel):
    """Modelo para APUs del archivo PDF ICCU"""
    item: str = Field(..., description="Código jerárquico del ítem (ej: 1.1, 2.3)")
    descripcion: str = Field(..., description="Descripción del APU")
    unidad: str = Field(..., description="Unidad de medida")
    categoria: str = Field(..., description="Categoría (Preliminares, Cimientos, etc)")
    provincia: Optional[str] = Field(None, description="Provincia de Cundinamarca")
    precios_municipios: Optional[Dict[str, float]] = Field(
        None, 
        description="Diccionario con precios por municipio"
    )
    precio_promedio: Optional[float] = Field(None, description="Precio promedio entre municipios")
    
    class Config:
        json_schema_extra = {
            "example": {
                "item": "1.1",
                "descripcion": "CAMPAMENTO 18 M2",
                "unidad": "UN",
                "categoria": "PRELIMINARES",
                "provincia": "ALMEIDAS",
                "precios_municipios": {
                    "Chocontá": 2929786,
                    "Suesca": 2955170
                },
                "precio_promedio": 2942478
            }
        }


# ==================== MODELOS DE BÚSQUEDA ====================

class QueryRequest(BaseModel):
    """Solicitud de búsqueda/pregunta al sistema RAG"""
    query: str = Field(..., description="Pregunta o búsqueda del usuario", min_length=3)
    top_k: Optional[int] = Field(5, description="Número de resultados a retornar", ge=1, le=20)
    fuente: Optional[FuenteDatos] = Field(None, description="Filtrar por fuente de datos")
    precio_min: Optional[float] = Field(None, description="Precio mínimo para filtrar resultados", ge=0)
    precio_max: Optional[float] = Field(None, description="Precio máximo para filtrar resultados", ge=0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "¿Cuál es el precio del concreto 3000 PSI?",
                "top_k": 5
            }
        }


class SearchResult(BaseModel):
    """Resultado individual de búsqueda"""
    id: str = Field(..., description="ID del documento")
    tipo_documento: TipoDocumento
    codigo_item: str = Field(..., description="Código del insumo o ítem APU")
    descripcion: str
    unidad: str
    precio: float
    categoria: Optional[str] = None
    fuente: FuenteDatos
    score: float = Field(..., description="Puntuación de similitud", ge=0, le=1)
    metadata: Dict = Field(default_factory=dict, description="Metadata adicional")


class QueryResponse(BaseModel):
    """Respuesta completa del sistema RAG"""
    query: str = Field(..., description="Query original del usuario")
    answer: str = Field(..., description="Respuesta generada por el LLM")
    results: List[SearchResult] = Field(..., description="Resultados de búsqueda relevantes")
    total_results: int = Field(..., description="Total de resultados encontrados")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "¿Cuál es el precio del concreto 3000 PSI?",
                "answer": "El precio del concreto 3000 PSI varía según el uso...",
                "results": [],
                "total_results": 3
            }
        }


# ==================== MODELOS DE PRESUPUESTO ====================

class ItemPresupuesto(BaseModel):
    """Item individual en un presupuesto"""
    codigo: str
    descripcion: str
    unidad: str
    cantidad: float = Field(..., gt=0)
    precio_unitario: float = Field(..., ge=0)
    precio_total: float = Field(..., ge=0)
    fuente: FuenteDatos
    categoria: Optional[str] = Field(None, description="Categoría del item para cálculo de IVA")


class PresupuestoRequest(BaseModel):
    """Solicitud para generar un presupuesto"""
    descripcion_proyecto: str = Field(..., description="Descripción del proyecto")
    items: List[str] = Field(..., description="Lista de códigos de items/insumos")
    cantidades: Optional[List[float]] = Field(None, description="Cantidades de cada item")


class PresupuestoResponse(BaseModel):
    """Respuesta con presupuesto generado"""
    proyecto: str
    items: List[ItemPresupuesto]
    subtotal: float
    iva: float
    total: float
    fecha_generacion: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_schema_extra = {
            "example": {
                "proyecto": "Construcción Muro de Contención",
                "items": [],
                "subtotal": 5000000,
                "iva": 950000,
                "total": 5950000,
                "fecha_generacion": "2025-01-15T10:30:00"
            }
        }


# ==================== MODELOS DE SISTEMA ====================

class HealthCheck(BaseModel):
    """Respuesta del endpoint de health check"""
    status: str = Field(default="healthy")
    version: str
    timestamp: datetime = Field(default_factory=datetime.now)
    database_connected: bool
    documents_indexed: int


class ErrorResponse(BaseModel):
    """Respuesta de error estándar"""
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)