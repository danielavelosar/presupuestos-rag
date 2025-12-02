"""
Script para ingestar datos de CIO_2023 y ICCU_2025 a ChromaDB
Opción A: 1 documento por item con metadata estructurada
"""

import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Any

# Agregar el directorio raíz al path para imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings
from app.services.llm_client import get_openai_client
from app.services.vector_store import get_chroma_client


class DataIngestion:
    def __init__(self):
        self.client = get_chroma_client()
        self.openai_client = get_openai_client()
        self.collection = None

    def get_or_create_collection(self, collection_name: str = None):
        """Obtiene o crea la colección en ChromaDB"""
        if collection_name is None:
            collection_name = settings.COLLECTION_NAME

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        return self.collection

    def generate_embedding(self, text: str) -> List[float]:
        """Genera embedding usando OpenAI"""
        response = self.openai_client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=text
        )
        return response.data[0].embedding

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Genera embeddings en batch usando OpenAI (hasta 2048 textos)"""
        response = self.openai_client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=texts
        )
        return [item.embedding for item in response.data]

    def normalize_cio_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normaliza un item de CIO_2023 al formato estándar
        """
        # Texto para embedding: descripción enriquecida con código y categoría
        text = f"{item['descripcion']}"
        if item.get('categoria'):
            text += f" - {item['categoria']}"
        if item.get('codigo'):
            text += f" (Código: {item['codigo']})"

        return {
            "id": f"CIO_2023_{item['codigo']}",
            "text": text,
            "metadata": {
                "codigo": item['codigo'],
                "descripcion": item['descripcion'],
                "unidad": item['unidad'],
                "fuente": item['fuente'],
                "tipo": item.get('tipo', 'INSUMO'),
                "categoria": item.get('categoria', ''),
                "precio_unitario": item['precio_unitario'],
                "fecha_vigencia": item.get('metadata', {}).get('fecha_vigencia', ''),
                "observaciones": item.get('metadata', {}).get('observaciones', ''),
                "tiene_precios_municipales": False
            }
        }

    def normalize_iccu_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normaliza un item de ICCU_2025 al formato estándar
        Opción A: 1 documento por item con todos los precios en metadata
        """
        # Texto para embedding
        text = f"{item['descripcion']}"
        if item.get('codigo'):
            text += f" (Código: {item['codigo']})"

        # Calcular precio promedio para tener un valor de referencia
        precios = item.get('precios', {})
        precio_promedio = sum(precios.values()) / len(precios) if precios else 0

        return {
            "id": f"ICCU_2025_{item['codigo']}",
            "text": text,
            "metadata": {
                "codigo": item['codigo'],
                "descripcion": item['descripcion'],
                "unidad": item['unidad'],
                "fuente": item['fuente'],
                "tipo": item.get('tipo', 'ITEM_ICCU'),
                "categoria": item.get('categoria', ''),
                "precio_promedio": precio_promedio,
                "precios_bojaca": precios.get('Bojacá', 0),
                "precios_cota": precios.get('Cota', 0),
                "precios_el_rosal": precios.get('El_Rosal', 0),
                "precios_facatativa": precios.get('Facatativá', 0),
                "precios_funza": precios.get('Funza', 0),
                "precios_madrid": precios.get('Madrid', 0),
                "precios_mosquera": precios.get('Mosquera', 0),
                "precios_subachoque": precios.get('Subachoque', 0),
                "precios_tenjo": precios.get('Tenjo', 0),
                "precios_zipacon": precios.get('Zipacón', 0),
                "tiene_precios_municipales": True
            }
        }

    def ingest_json_file(self, file_path: str, normalizer_func) -> int:
        """
        Ingesta un archivo JSON usando la función normalizadora especificada
        Retorna el número de items ingestados
        """
        # Extraer nombre de fuente del path (CIO_2023 o ICCU_2025)
        file_name = Path(file_path).stem.upper()
        print(f"\nProcesando {file_name}...")

        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        items = data.get('items', [])
        total_items = len(items)
        print(f"Total de items a procesar: {total_items}")

        # Procesar en batches
        batch_size = 100
        ingested_count = 0

        for i in range(0, total_items, batch_size):
            batch = items[i:i + batch_size]

            ids = []
            documents = []
            metadatas = []

            # Normalizar todos los items del batch primero
            for item in batch:
                try:
                    normalized = normalizer_func(item)
                    ids.append(normalized['id'])
                    documents.append(normalized['text'])
                    metadatas.append(normalized['metadata'])
                except Exception as e:
                    print(f"\n❌ Error normalizando item {item.get('codigo')}: {e}")
                    continue

            # Generar embeddings en batch (mucho más rápido)
            if documents:
                try:
                    print(f"🔄 Generando embeddings para batch {i//batch_size + 1}/{(total_items + batch_size - 1)//batch_size}...")
                    embeddings = self.generate_embeddings_batch(documents)

                    # Insertar batch en ChromaDB
                    self.collection.add(
                        ids=ids,
                        documents=documents,
                        embeddings=embeddings,
                        metadatas=metadatas
                    )
                    ingested_count += len(ids)
                    print(f"✅ Ingeridos {ingested_count}/{total_items} items...")

                except Exception as e:
                    print(f"\n❌ Error procesando batch: {e}")
                    import traceback
                    traceback.print_exc()

        print(f"✅ {ingested_count}/{total_items} items ingestados desde {file_name}")
        return ingested_count

    def run(self, collection_name: str = None):
        """
        Ejecuta el proceso completo de ingesta
        """
        print("=" * 60)
        print("INGESTA DE DATOS A CHROMADB")
        print("=" * 60)

        # Crear/obtener colección
        self.get_or_create_collection(collection_name)
        print(f"Colección: {self.collection.name}")

        # Rutas de archivos
        data_dir = Path(__file__).parent.parent / "data" / "processed"
        cio_file = data_dir / "cio_2023.json"
        iccu_file = data_dir / "iccu_2025.json"

        total_ingested = 0

        # Ingestar CIO_2023
        if cio_file.exists():
            count = self.ingest_json_file(str(cio_file), self.normalize_cio_item)
            total_ingested += count
        else:
            print(f"⚠ Archivo no encontrado: {cio_file}")

        # Ingestar ICCU_2025
        if iccu_file.exists():
            count = self.ingest_json_file(str(iccu_file), self.normalize_iccu_item)
            total_ingested += count
        else:
            print(f"⚠ Archivo no encontrado: {iccu_file}")

        print("\n" + "=" * 60)
        print(f"TOTAL INGESTADO: {total_ingested} documentos")
        print(f"Total en colección: {self.collection.count()}")
        print("=" * 60)


def main():
    """Función principal"""
    ingestion = DataIngestion()
    ingestion.run()


if __name__ == "__main__":
    main()
