# Plan de Integración: ChromaDB Context en RAG Service

## Análisis del Estado Actual

### Estructura de Datos Ingestada

Según `ingestion_process.md`, ChromaDB contiene:

#### CIO_2023 - Estructura de Metadata
```python
{
    "id": "CIO_2023_{codigo}",
    "text": "{descripcion} - {categoria} (Código: {codigo})",
    "metadata": {
        "codigo": str,
        "descripcion": str,
        "unidad": str,
        "fuente": "CIO_2023",
        "tipo": str,  # "INSUMO"
        "categoria": str,
        "precio_unitario": float,
        "fecha_vigencia": str,
        "observaciones": str,
        "tiene_precios_municipales": False
    }
}
```

#### ICCU_2025 - Estructura de Metadata
```python
{
    "id": "ICCU_2025_{codigo}",
    "text": "{descripcion} (Código: {codigo})",
    "metadata": {
        "codigo": str,
        "descripcion": str,
        "unidad": str,
        "fuente": "ICCU_2025",
        "tipo": str,  # "ITEM_ICCU"
        "categoria": str,
        "precio_promedio": float,
        "precios_bojaca": float,
        "precios_cota": float,
        "precios_el_rosal": float,
        "precios_facatativa": float,
        "precios_funza": float,
        "precios_madrid": float,
        "precios_mosquera": float,
        "precios_subachoque": float,
        "precios_tenjo": float,
        "precios_zipacon": float,
        "tiene_precios_municipales": True
    }
}
```

### Estado Actual del RAG Service

**Componentes implementados:**
1. ✅ `EmbeddingGenerator` - Listo para generar embeddings
2. ✅ `PromptBuilder` - Formatea contexto para LLM
3. ✅ `FilterBuilder` - Construye filtros (requiere ajustes)
4. ⚠️ `RAGService.search_documents()` - **Comentado (TODO)**
5. ⚠️ `RAGService._convert_to_search_results()` - **Sin implementar (TODO)**

## Problemas Identificados

### 1. Desajuste en Modelo de Filtros (FilterBuilder)

**Problema actual:**
```python
# FilterBuilder en rag_service.py:178-186
if request.precio_min is not None:
    filters["precio"] = {"$gte": request.precio_min}
```

**Problema:** El campo `precio` NO existe en la metadata de ChromaDB.

**Campos reales:**
- CIO_2023: `precio_unitario`
- ICCU_2025: `precio_promedio` (y precios por municipio)

### 2. Mapeo SearchResult vs Metadata ChromaDB

**Modelo SearchResult actual:**
```python
class SearchResult:
    id: str
    tipo_documento: TipoDocumento  # "insumo" | "apu"
    codigo_item: str
    descripcion: str
    unidad: str
    precio: float  # ⚠️ Campo genérico
    categoria: Optional[str]
    fuente: FuenteDatos
    score: float
    metadata: Dict
```

**Metadata real en ChromaDB:**
- CIO: `precio_unitario`
- ICCU: `precio_promedio` + 10 precios municipales

### 3. Falta Integración con ChromaDB

El método `search_documents()` está comentado y no usa:
- `get_collection()` de `vector_store.py`
- La estructura real de metadata

## Plan de Integración

### Paso 1: Ajustar FilterBuilder

**Cambios necesarios:**

```python
class FilterBuilder:
    def build(self, request: QueryRequest) -> dict:
        """
        Construye filtros de metadata para ChromaDB

        IMPORTANTE:
        - CIO_2023 usa 'precio_unitario'
        - ICCU_2025 usa 'precio_promedio'
        - Necesitamos filtrar por ambos campos
        """
        filters = {}

        # Filtros exactos
        if request.fuente:
            filters["fuente"] = request.fuente.value

        if request.categoria:
            filters["categoria"] = request.categoria

        if request.unidad:
            filters["unidad"] = request.unidad

        # Filtros de precio - REQUIERE LÓGICA ESPECIAL
        # Opción A: Usar $or para ambos campos
        # Opción B: Filtrar por fuente primero, luego por precio
        filters = self._add_price_filters(filters, request)

        return filters
```

**Problema con filtros de precio:**

ChromaDB no soporta `$or` directamente en filtros de metadata. Opciones:

#### Opción A: Filtro compuesto con $or (si ChromaDB lo soporta)
```python
{
    "$or": [
        {"precio_unitario": {"$gte": precio_min}},
        {"precio_promedio": {"$gte": precio_min}}
    ]
}
```

#### Opción B: Filtrar por fuente primero
```python
# Si fuente es CIO_2023
{"fuente": "CIO_2023", "precio_unitario": {"$gte": precio_min}}

# Si fuente es ICCU_2025
{"fuente": "ICCU_2025", "precio_promedio": {"$gte": precio_min}}

# Si no hay fuente específica: hacer 2 búsquedas y combinar
```

#### Opción C: Post-procesamiento (más flexible)
```python
# 1. Buscar sin filtros de precio
# 2. Filtrar resultados en memoria después
```

**Recomendación:** Opción B (filtrar por fuente) es la más limpia y eficiente.

### Paso 2: Implementar _convert_to_search_results()

**Mapeo de ChromaDB a SearchResult:**

```python
def _convert_to_search_results(
    self,
    chromadb_results: dict
) -> List[SearchResult]:
    """
    Convierte resultados de ChromaDB a SearchResult

    Estructura esperada de chromadb_results:
    {
        "ids": ["CIO_2023_001", "ICCU_2025_002", ...],
        "documents": ["texto1", "texto2", ...],
        "metadatas": [
            {
                "codigo": "001",
                "descripcion": "...",
                "fuente": "CIO_2023",
                "precio_unitario": 1000.0,
                ...
            },
            {
                "codigo": "002",
                "descripcion": "...",
                "fuente": "ICCU_2025",
                "precio_promedio": 2000.0,
                ...
            }
        ],
        "distances": [0.1, 0.2, ...]  # Distancia coseno
    }
    """
    results = []

    for i in range(len(chromadb_results["ids"])):
        id_ = chromadb_results["ids"][i]
        metadata = chromadb_results["metadatas"][i]
        distance = chromadb_results["distances"][i]

        # Mapear tipo_documento basado en metadata
        tipo_doc = self._infer_tipo_documento(metadata)

        # Extraer precio según fuente
        precio = self._extract_precio(metadata)

        # Convertir distancia a score (0-1, mayor es mejor)
        # ChromaDB usa distancia coseno: 0 = idéntico, 2 = opuesto
        score = 1 - (distance / 2)

        result = SearchResult(
            id=id_,
            tipo_documento=tipo_doc,
            codigo_item=metadata["codigo"],
            descripcion=metadata["descripcion"],
            unidad=metadata["unidad"],
            precio=precio,
            categoria=metadata.get("categoria"),
            fuente=FuenteDatos(metadata["fuente"]),
            score=score,
            metadata=metadata  # Guardar metadata completa
        )

        results.append(result)

    return results

def _infer_tipo_documento(self, metadata: dict) -> TipoDocumento:
    """
    Infiere el tipo de documento basado en metadata

    Reglas:
    - ICCU_2025 -> APU (son actividades/items compuestos)
    - CIO_2023 -> INSUMO (son insumos básicos)
    """
    tipo = metadata.get("tipo", "")

    if "ITEM_ICCU" in tipo or metadata["fuente"] == "ICCU_2025":
        return TipoDocumento.APU
    else:
        return TipoDocumento.INSUMO

def _extract_precio(self, metadata: dict) -> float:
    """
    Extrae el precio según la fuente

    - CIO_2023: usa precio_unitario
    - ICCU_2025: usa precio_promedio (o podría usar precio específico de municipio)
    """
    fuente = metadata["fuente"]

    if fuente == "CIO_2023":
        return metadata.get("precio_unitario", 0.0)
    elif fuente == "ICCU_2025":
        return metadata.get("precio_promedio", 0.0)
    else:
        return 0.0
```

### Paso 3: Implementar search_documents()

**Implementación completa:**

```python
async def search_documents(
    self,
    request: QueryRequest
) -> List[SearchResult]:
    """
    Búsqueda semántica en ChromaDB

    Flujo:
    1. Generar embedding de la query
    2. Construir filtros de metadata
    3. Buscar en ChromaDB
    4. Convertir resultados a SearchResult
    """
    from app.services.vector_store import get_collection

    # 1. Generar embedding
    query_embedding = self.embedding_generator.generate(request.query)

    # 2. Obtener colección
    collection = get_collection()

    # 3. Construir filtros
    filters = self.filter_builder.build(request)

    # 4. Buscar en ChromaDB
    # IMPORTANTE: Si hay filtros de precio sin fuente específica,
    # necesitamos manejar esto especialmente

    if filters:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=request.top_k,
            where=filters  # Aplicar filtros de metadata
        )
    else:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=request.top_k
        )

    # 5. Convertir a SearchResult
    search_results = self._convert_to_search_results(results)

    # 6. Filtrar por threshold de similitud (opcional)
    search_results = [
        r for r in search_results
        if r.score >= settings.SIMILARITY_THRESHOLD
    ]

    return search_results
```

### Paso 4: Mejorar PromptBuilder para ICCU

**Problema actual:**
El `PromptBuilder._format_context()` solo muestra un precio genérico, pero ICCU_2025 tiene precios por municipio.

**Mejora propuesta:**

```python
def _format_context(self, context: List[SearchResult]) -> str:
    """
    Formatea los resultados de búsqueda como texto

    MEJORA: Incluir precios municipales para ICCU_2025
    """
    if not context:
        return "No se encontraron documentos relevantes."

    formatted_results = []
    for i, result in enumerate(context):
        # Formato básico
        doc_text = (
            f"Documento {i+1}:\n"
            f"Código: {result.codigo_item}\n"
            f"Descripción: {result.descripcion}\n"
            f"Unidad: {result.unidad}\n"
        )

        # Agregar precios según fuente
        if result.fuente == FuenteDatos.CIO_2023:
            doc_text += f"Precio: ${result.precio:,.2f}\n"
        elif result.fuente == FuenteDatos.ICCU_2025:
            doc_text += f"Precio Promedio: ${result.precio:,.2f}\n"
            # Agregar precios por municipio si están disponibles
            doc_text += self._format_precios_municipales(result.metadata)

        doc_text += f"Fuente: {result.fuente.value}"
        formatted_results.append(doc_text)

    return "\n\n".join(formatted_results)

def _format_precios_municipales(self, metadata: dict) -> str:
    """
    Formatea precios por municipio de ICCU_2025
    """
    municipios = [
        "bojaca", "cota", "el_rosal", "facatativa", "funza",
        "madrid", "mosquera", "subachoque", "tenjo", "zipacon"
    ]

    precios_text = "Precios por Municipio:\n"
    for municipio in municipios:
        key = f"precios_{municipio}"
        if key in metadata and metadata[key] > 0:
            nombre = municipio.replace("_", " ").title()
            precios_text += f"  - {nombre}: ${metadata[key]:,.2f}\n"

    return precios_text
```

## Decisiones Pendientes

### 1. Manejo de Filtros de Precio sin Fuente

**Pregunta:** ¿Qué hacer cuando el usuario filtra por precio pero no especifica fuente?

**Opciones:**

A. **Hacer 2 búsquedas separadas y combinar**
   - Buscar en CIO_2023 con `precio_unitario`
   - Buscar en ICCU_2025 con `precio_promedio`
   - Combinar y ordenar por score
   - ✅ Más preciso
   - ❌ 2x llamadas a ChromaDB

B. **Post-procesar en memoria**
   - Buscar sin filtro de precio
   - Filtrar resultados después
   - ✅ Simple
   - ❌ Puede retornar menos de top_k resultados

C. **Requerir fuente cuando hay filtro de precio**
   - Validar en QueryRequest
   - ❌ Menos flexible para el usuario

**Recomendación:** Opción A (2 búsquedas) para mantener precisión.

### 2. Municipio Específico en ICCU_2025

**Pregunta:** ¿Permitir filtrar/buscar por municipio específico?

**Propuesta:** Agregar campo opcional en QueryRequest:

```python
class QueryRequest(BaseModel):
    # ... campos existentes ...
    municipio: Optional[str] = Field(
        None,
        description="Municipio específico para ICCU_2025 (Bojacá, Cota, etc.)"
    )
```

Luego en `_extract_precio()`:
```python
def _extract_precio(self, metadata: dict, municipio: Optional[str] = None) -> float:
    if fuente == "ICCU_2025":
        if municipio:
            key = f"precios_{municipio.lower().replace(' ', '_')}"
            return metadata.get(key, metadata.get("precio_promedio", 0.0))
        return metadata.get("precio_promedio", 0.0)
```

### 3. Threshold de Similitud

**Pregunta:** ¿Aplicar `settings.SIMILARITY_THRESHOLD` o retornar todos los top_k?

**Análisis:**
- Threshold actual: 0.7 (configurado en settings)
- ChromaDB retorna distancias coseno (0-2)
- Score convertido: `1 - (distance / 2)` → rango [0-1]

**Recomendación:** Aplicar threshold pero avisar al usuario si se filtraron muchos resultados.

## Resumen de Cambios Necesarios

### Archivos a Modificar

1. **`app/services/rag_service.py`**
   - ✅ Implementar `search_documents()`
   - ✅ Implementar `_convert_to_search_results()`
   - ✅ Agregar `_infer_tipo_documento()`
   - ✅ Agregar `_extract_precio()`
   - ⚠️ Ajustar `FilterBuilder._add_price_filters()` para manejar 2 campos
   - ✅ Mejorar `PromptBuilder._format_context()` para precios municipales
   - ✅ Agregar `_format_precios_municipales()`

2. **`app/models.py`** (Opcional)
   - Agregar `municipio: Optional[str]` a `QueryRequest`

3. **Tests** (Crear nuevos)
   - Test de conversión ChromaDB → SearchResult
   - Test de filtros de precio por fuente
   - Test de extracción de precios

## Próximos Pasos

1. **Implementar FilterBuilder mejorado** con soporte para campos de precio por fuente
2. **Implementar _convert_to_search_results()** con mapeo completo
3. **Implementar search_documents()** usando get_collection()
4. **Mejorar PromptBuilder** para incluir precios municipales
5. **Testing** con datos reales de ChromaDB
6. **Documentar** decisiones sobre filtros y municipios

## Consideraciones de Performance

- **Embeddings**: Ya optimizado con batch en ingesta
- **Búsqueda**: ChromaDB usa HNSW, muy eficiente
- **Filtros**: Aplicar en ChromaDB (no en memoria) para mejor performance
- **Cache**: Considerar cachear embeddings de queries frecuentes (futuro)

## Ejemplo de Flujo Completo

```python
# 1. Usuario hace query
request = QueryRequest(
    query="concreto 3000 psi para cimientos",
    top_k=5,
    fuente=FuenteDatos.ICCU_2025,
    precio_max=500000
)

# 2. RAG Service procesa
response = await rag_service.process_query(request)

# 3. Búsqueda semántica
# - Genera embedding de "concreto 3000 psi para cimientos"
# - Filtra por fuente ICCU_2025
# - Filtra por precio_promedio <= 500000
# - Retorna top 5 resultados más similares

# 4. LLM genera respuesta
# - Recibe contexto con precios por municipio
# - Genera respuesta estructurada
# - Cita códigos y fuentes

# 5. Usuario recibe
{
    "query": "concreto 3000 psi para cimientos",
    "answer": "Según ICCU_2025, el concreto 3000 PSI (código X.XX)...",
    "results": [
        {
            "codigo_item": "X.XX",
            "descripcion": "CONCRETO 3000 PSI",
            "precio": 450000,
            "fuente": "ICCU_2025",
            "metadata": {
                "precios_facatativa": 445000,
                "precios_funza": 455000,
                ...
            }
        }
    ]
}
```
