# Presupuestos RAG - Guía de Despliegue

Sistema RAG para consultas sobre presupuestos de construcción (CIO 2023 e ICCU 2025).

## Despliegue con Docker (Recomendado)

### Requisitos
- Docker y Docker Compose instalados
- Archivos fuente en `data/raw/`:
  - `CIO_2023.xls`
  - `ICCU_2025.pdf`

### Pasos

1. **Clonar el repositorio:**
   ```bash
   git clone <repository-url>
   cd presupuestos-rag
   ```

2. **Configurar variables de entorno:**
   ```bash
   cp .env.example .env
   ```

   Editar `.env` y configurar:
   ```
   OPENAI_API_KEY=tu_api_key_aqui
   ```

3. **Colocar archivos fuente:**
   ```bash
   # Copiar CIO_2023.xls y ICCU_2025.pdf a data/raw/
   ```

4. **Levantar servicios:**
   ```bash
   docker-compose up -d
   ```

   El sistema automáticamente:
   - Procesa los archivos CIO e ICCU
   - Ingesta datos a ChromaDB
   - Inicia la API en `http://localhost:8000`

5. **Verificar:**
   ```bash
   curl http://localhost:8000/health
   ```

## Despliegue Manual (Sin Docker)

### Requisitos
- Python 3.10+
- Node.js 18+ (para frontend)

### Pasos

1. **Crear entorno virtual:**
   ```bash
   python -m venv vm
   source vm/bin/activate  # En Windows: vm\Scripts\activate
   ```

2. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar variables de entorno:**
   ```bash
   cp .env.example .env
   # Editar .env con tu OPENAI_API_KEY
   ```

4. **Procesar datos:**
   ```bash
   python scripts/parse_cio.py
   python scripts/parse_iccu.py
   ```

5. **Iniciar ChromaDB:**
   ```bash
   # En terminal separada
   chroma run --path ./data/chroma --port 8001
   ```

6. **Ingestar datos:**
   ```bash
   python scripts/ingest_to_chroma.py
   ```

7. **Iniciar API:**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

## Despliegue del Frontend (Vercel)

### Requisitos
- Cuenta de Vercel
- Vercel CLI: `npm install -g vercel`

### Pasos

1. **Configurar backend URL:**

   Editar `public/config.js`:
   ```javascript
   window.BACKEND_API_URL = 'https://tu-backend-url.com';
   ```

2. **Desplegar:**
   ```bash
   vercel --prod
   ```

3. **Configurar CORS en backend:**

   En `main.py`, agregar:
   ```python
   from fastapi.middleware.cors import CORSMiddleware

   app.add_middleware(
       CORSMiddleware,
       allow_origins=["https://tu-app.vercel.app"],
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
   ```

## Endpoints Principales

- `GET /health` - Estado del sistema
- `POST /api/v1/rag/search` - Búsqueda RAG
- `GET /api/v1/presupuestos/items` - Listado de items

## Estructura de Datos

Los archivos procesados se guardan en:
- `data/processed/cio_2023.json`
- `data/processed/iccu_2025.json`

La base de datos vectorial se almacena en:
- `data/chroma/`

## Troubleshooting

### Error: ChromaDB no conecta
```bash
# Verificar que ChromaDB esté corriendo
docker ps | grep chroma
# O en manual: verificar puerto 8001
```

### Error: CORS en frontend
- Verificar que `allow_origins` incluya tu dominio Vercel
- Verificar que `BACKEND_API_URL` apunte al backend correcto

### Error: No hay datos en ChromaDB
```bash
# Verificar ingesta
python scripts/verify_ingestion.py
```

## Variables de Entorno

| Variable | Descripción | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | API key de OpenAI | - |
| `CHROMA_HOST` | Host de ChromaDB | `localhost` |
| `CHROMA_PORT` | Puerto de ChromaDB | `8001` |
| `COLLECTION_NAME` | Nombre de colección | `constructor_apu` |

## Documentación Adicional

- [Arquitectura del Sistema](docs/ARCHITECTURE.md)
- [Proceso de Ingesta](docs/ingestion_process.md)
- [Plan de Integración RAG](docs/rag_integration_plan.md)
