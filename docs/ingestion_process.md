# Proceso de Ingesta de Datos en ChromaDB

## Descripción General

El sistema ingesta datos de dos fuentes principales de precios de construcción en Colombia:
- **CIO_2023**: Cámara de Infraestructura de Cundinamarca (precios generales)
- **ICCU_2025**: Índice de Costos de Construcción Unificado (precios por municipio)

## Arquitectura de Ingesta

### Script Principal: `ingest_to_chroma.py`

#### Clase `DataIngestion`

Componentes principales:

1. **Inicialización**
   - Cliente ChromaDB para almacenamiento vectorial
   - Cliente OpenAI para generación de embeddings
   - Colección ChromaDB con espacio métrico coseno

2. **Generación de Embeddings**
   - `generate_embedding()`: Embedding individual
   - `generate_embeddings_batch()`: Embeddings en lote (hasta 2048 textos)
   - Modelo: Configurado en `settings.EMBEDDING_MODEL`

3. **Normalización de Datos**

#### Normalización CIO_2023

```python
def normalize_cio_item(item)
```

**Estructura del documento:**
- **ID**: `CIO_2023_{codigo}`
- **Texto para embedding**: `{descripcion} - {categoria} (Código: {codigo})`
- **Metadata incluida:**
  - `codigo`: Código del insumo
  - `descripcion`: Descripción detallada
  - `unidad`: Unidad de medida
  - `fuente`: "CIO_2023"
  - `tipo`: Tipo de insumo (default: "INSUMO")
  - `categoria`: Categoría del insumo
  - `precio_unitario`: Precio por unidad
  - `fecha_vigencia`: Fecha de vigencia del precio
  - `observaciones`: Notas adicionales
  - `tiene_precios_municipales`: false

#### Normalización ICCU_2025

```python
def normalize_iccu_item(item)
```

**Estructura del documento:**
- **ID**: `ICCU_2025_{codigo}`
- **Texto para embedding**: `{descripcion} (Código: {codigo})`
- **Metadata incluida:**
  - `codigo`: Código del item
  - `descripcion`: Descripción del item
  - `unidad`: Unidad de medida
  - `fuente`: "ICCU_2025"
  - `tipo`: Tipo de item (default: "ITEM_ICCU")
  - `categoria`: Categoría
  - `precio_promedio`: Promedio de todos los precios municipales
  - `precios_bojaca`: Precio en Bojacá
  - `precios_cota`: Precio en Cota
  - `precios_el_rosal`: Precio en El Rosal
  - `precios_facatativa`: Precio en Facatativá
  - `precios_funza`: Precio en Funza
  - `precios_madrid`: Precio en Madrid
  - `precios_mosquera`: Precio en Mosquera
  - `precios_subachoque`: Precio en Subachoque
  - `precios_tenjo`: Precio en Tenjo
  - `precios_zipacon`: Precio en Zipacón
  - `tiene_precios_municipales`: true

### Proceso de Ingesta

#### 1. Preparación
- Crear/obtener colección en ChromaDB
- Configurar metadata con espacio métrico coseno
- Verificar archivos JSON fuente

#### 2. Procesamiento por Lotes
- **Tamaño de batch**: 100 items
- **Flujo por batch**:
  1. Normalizar items según fuente
  2. Generar embeddings en batch (más eficiente)
  3. Insertar en ChromaDB con:
     - IDs únicos
     - Documentos (texto)
     - Embeddings (vectores)
     - Metadata estructurada

#### 3. Manejo de Errores
- Validación por item
- Continuación en caso de error individual
- Logging detallado del progreso

## Script de Verificación: `verify_ingestion.py`

### Funcionalidades

#### 1. Verificación de Colección
```python
def verify_collection()
```

**Información mostrada:**
- Nombre de la colección
- Total de documentos ingestados
- Muestras de ambas fuentes
- Estadísticas por fuente

#### 2. Muestras de Datos

**Para CIO_2023 (3 ejemplos):**
- ID del documento
- Descripción (80 caracteres)
- Código
- Unidad
- Precio unitario
- Categoría (40 caracteres)

**Para ICCU_2025 (3 ejemplos):**
- ID del documento
- Descripción (80 caracteres)
- Código
- Unidad
- Precio promedio
- Precio Bojacá (ejemplo de precio municipal)

#### 3. Estadísticas por Fuente
- Conteo de documentos CIO_2023
- Conteo de documentos ICCU_2025
- Total general

#### 4. Prueba de Búsqueda Semántica

**Query de prueba**: "cemento para construcción"

**Proceso**:
1. Generar embedding de la query usando OpenAI
2. Buscar los 5 resultados más similares
3. Mostrar por cada resultado:
   - Descripción (80 caracteres)
   - Fuente y código
   - Distancia coseno (similitud)

## Configuración Requerida

### Variables de Entorno (settings)
- `CHROMA_HOST`: Host del servidor ChromaDB
- `CHROMA_PORT`: Puerto del servidor ChromaDB
- `COLLECTION_NAME`: Nombre de la colección
- `OPENAI_API_KEY`: API key de OpenAI
- `EMBEDDING_MODEL`: Modelo de embeddings (ej: "text-embedding-3-small")

### Archivos de Datos
- `data/processed/cio_2023.json`
- `data/processed/iccu_2025.json`

## Formato de Datos Fuente

### CIO_2023
```json
{
  "items": [
    {
      "codigo": "string",
      "descripcion": "string",
      "unidad": "string",
      "fuente": "CIO_2023",
      "tipo": "INSUMO",
      "categoria": "string",
      "precio_unitario": number,
      "metadata": {
        "fecha_vigencia": "string",
        "observaciones": "string"
      }
    }
  ]
}
```

### ICCU_2025
```json
{
  "items": [
    {
      "codigo": "string",
      "descripcion": "string",
      "unidad": "string",
      "fuente": "ICCU_2025",
      "tipo": "ITEM_ICCU",
      "categoria": "string",
      "precios": {
        "Bojacá": number,
        "Cota": number,
        "El_Rosal": number,
        "Facatativá": number,
        "Funza": number,
        "Madrid": number,
        "Mosquera": number,
        "Subachoque": number,
        "Tenjo": number,
        "Zipacón": number
      }
    }
  ]
}
```

## Uso

### Ejecutar Ingesta
```bash
python scripts/ingest_to_chroma.py
```

### Verificar Ingesta
```bash
python scripts/verify_ingestion.py
```

## Ventajas del Diseño

1. **Eficiencia**: Procesamiento en batches reduce llamadas a API
2. **Estructura unificada**: Metadata consistente entre fuentes
3. **Búsqueda semántica**: Embeddings permiten búsquedas por similitud
4. **Metadatos ricos**: Filtrado por fuente, tipo, categoría
5. **Precios municipales**: Soporte para variación geográfica de precios
6. **Trazabilidad**: IDs únicos con prefijo de fuente
7. **Resiliencia**: Manejo de errores por item sin detener el proceso

## Consideraciones

- **Opción A implementada**: 1 documento por item con precios en metadata
- **Espacio métrico**: Coseno (ideal para embeddings normalizados)
- **Límite de batch OpenAI**: 2048 textos por llamada
- **Tamaño de batch ChromaDB**: 100 items (configurable)
- **Precio promedio ICCU**: Calculado para facilitar comparaciones
