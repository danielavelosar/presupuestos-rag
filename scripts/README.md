# 🛠️ Scripts de Procesamiento

Esta carpeta contiene los scripts para procesar datos y cargarlos en ChromaDB.

## 📂 Scripts Disponibles

### 1. **parse_cio.py** - Parser CIO 2023
Parsea el archivo Excel de CIO 2023 y lo convierte a JSON.

**Uso:**
```bash
python scripts/parse_cio.py
```

**Requiere:**
- `data/raw/CIO_2023.xlsx`

**Genera:**
- `data/processed/cio_2023.json`

---

### 2. **parse_iccu.py** - Parser ICCU 2025
Parsea el archivo PDF de ICCU 2025 y extrae los APUs.

**Uso:**
```bash
python scripts/parse_iccu.py
```

**Requiere:**
- `data/raw/ICCU_2025.pdf`
- `pdfplumber` instalado

**Genera:**
- `data/processed/iccu_2025.json`

**Nota:** Este parser es un template que debes adaptar al formato específico de tu PDF.

---

### 3. **ingest_to_chroma.py** - Ingesta a ChromaDB
Lee los JSONs procesados y los ingesta en ChromaDB con embeddings.

**Uso:**
```bash
python scripts/ingest_to_chroma.py
```

**Requiere:**
- `data/processed/cio_2023.json`
- `data/processed/iccu_2025.json`
- `OPENAI_API_KEY` configurada en `.env`

**Genera:**
- Base de datos ChromaDB en `chroma_db/`

---

### 4. **ingest_all.py** - Pipeline Completo ⭐
Ejecuta todo el pipeline: parsea CIO, parsea ICCU e ingesta a ChromaDB.

**Uso:**
```bash
python scripts/ingest_all.py
```

**Requiere:**
- Archivos en `data/raw/`
- `OPENAI_API_KEY` configurada

**Genera:**
- JSONs procesados + ChromaDB poblada

**👉 Este es el script recomendado para ejecutar todo de una vez.**

---

### 5. **generate_sample_data.py** - Datos de Prueba
Genera datos de ejemplo si no tienes los archivos originales.

**Uso:**
```bash
python scripts/generate_sample_data.py
```

**No requiere archivos de entrada.**

**Genera:**
- `data/processed/cio_2023.json` (10 items de ejemplo)
- `data/processed/iccu_2025.json` (5 APUs de ejemplo)

**⚠️ Los datos son ficticios, solo para pruebas.**

---

## 🚀 Flujo de Trabajo Recomendado

### Opción A: Con archivos reales

```bash
# 1. Coloca tus archivos en data/raw/
cp /ruta/a/CIO_2023.xlsx data/raw/
cp /ruta/a/ICCU_2025.pdf data/raw/

# 2. Ejecuta el pipeline completo
python scripts/ingest_all.py

# 3. Inicia el servidor
python main.py
```

### Opción B: Con datos de ejemplo

```bash
# 1. Genera datos de prueba
python scripts/generate_sample_data.py

# 2. Ingesta a ChromaDB
python scripts/ingest_to_chroma.py

# 3. Inicia el servidor
python main.py
```

---

## 📋 Dependencias Requeridas

Asegúrate de tener instaladas estas librerías:

```bash
pip install pandas openpyxl pdfplumber chromadb openai python-dotenv
```

O simplemente:
```bash
pip install -r requirements.txt
```

---

## 🔧 Personalización

### Adaptar el Parser de Excel (parse_cio.py)

Si tu Excel tiene columnas con nombres diferentes, edita estas líneas:

```python
item = {
    "codigo": str(row.get("Código", row.get("CODIGO", ""))).strip(),
    "descripcion": str(row.get("Descripción", row.get("DESCRIPCION", ""))).strip(),
    # ... ajusta según tus columnas
}
```

### Adaptar el Parser de PDF (parse_iccu.py)

El parser de PDF es un template básico. Para adaptarlo:

1. Abre el PDF y observa su estructura
2. Identifica patrones (códigos, precios, unidades)
3. Ajusta los regex en `parse_apu()`:

```python
# Ejemplo: extraer código con formato específico
codigo_match = re.search(r'TU_PATRON_AQUI', text_block)
```

---

## 🆘 Solución de Problemas

### Error: "File not found"
**Solución:** Verifica que los archivos estén en `data/raw/` con los nombres exactos.

### Error: "No module named 'pdfplumber'"
**Solución:** 
```bash
pip install pdfplumber
```

### Error: "OPENAI_API_KEY not found"
**Solución:** Configura tu API key en `.env`:
```
OPENAI_API_KEY=sk-proj-tu_key_aqui
```

### El parser no extrae datos del PDF
**Solución:** El PDF tiene un formato específico que debes adaptar. Revisa `parse_apu()` y ajusta la lógica de extracción.

---

## 📊 Formato de Salida (JSON)

### CIO 2023
```json
{
  "fuente": "CIO_2023",
  "total_items": 10,
  "items": [
    {
      "codigo": "2.6",
      "descripcion": "Concreto 3000 PSI",
      "unidad": "M3",
      "precio_unitario": 450000.0,
      "categoria": "CONCRETOS",
      "tipo": "INSUMO",
      "fuente": "CIO_2023"
    }
  ]
}
```

### ICCU 2025
```json
{
  "fuente": "ICCU_2025",
  "total_items": 5,
  "items": [
    {
      "codigo": "4.18",
      "descripcion": "Excavación manual",
      "unidad": "M3",
      "precio_unitario": 85000.0,
      "categoria": "MOVIMIENTO_DE_TIERRAS",
      "tipo": "APU",
      "fuente": "ICCU_2025",
      "componentes": [...]
    }
  ]
}
```

---

## ✅ Verificar que Funcionó

Después de ejecutar los scripts:

```bash
# Verificar JSONs generados
ls -lh data/processed/
# Deberías ver: cio_2023.json e iccu_2025.json

# Verificar ChromaDB
ls -lh chroma_db/
# Debería existir la carpeta

# Probar el endpoint
python main.py
# Visita: http://localhost:8000/docs
```

---

**💡 Tip:** Comienza con datos de ejemplo para familiarizarte con el sistema, luego reemplaza con datos reales.