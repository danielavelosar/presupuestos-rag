"""
Script para verificar la ingesta de datos en ChromaDB
"""

import sys
from pathlib import Path
import chromadb

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings


def verify_collection():
    """Verifica el contenido de la colección en ChromaDB"""

    print("=" * 60)
    print("VERIFICACIÓN DE INGESTA EN CHROMADB")
    print("=" * 60)

    # Conectar a ChromaDB
    client = chromadb.HttpClient(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT
    )

    try:
        collection = client.get_collection(name=settings.COLLECTION_NAME)
    except Exception as e:
        print(f"Error: No se pudo obtener la colección '{settings.COLLECTION_NAME}'")
        print(f"Detalles: {e}")
        return

    # Información general
    print(f"\nColección: {collection.name}")
    print(f"Total de documentos: {collection.count()}")

    # Obtener algunos ejemplos
    print("\n" + "-" * 60)
    print("MUESTRAS DE DATOS")
    print("-" * 60)

    # Ejemplo de CIO_2023
    results_cio = collection.get(
        where={"fuente": "CIO_2023"},
        limit=3
    )

    if results_cio['ids']:
        print("\n📦 Ejemplos de CIO_2023:")
        for i, (id_, doc, meta) in enumerate(zip(
            results_cio['ids'],
            results_cio['documents'],
            results_cio['metadatas']
        ), 1):
            print(f"\n  {i}. ID: {id_}")
            print(f"     Descripción: {meta.get('descripcion', '')[:80]}...")
            print(f"     Código: {meta.get('codigo')}")
            print(f"     Unidad: {meta.get('unidad')}")
            print(f"     Precio: ${meta.get('precio_unitario', 0):,.2f}")
            print(f"     Categoría: {meta.get('categoria', '')[:40]}")

    # Ejemplo de ICCU_2025
    results_iccu = collection.get(
        where={"fuente": "ICCU_2025"},
        limit=3
    )

    if results_iccu['ids']:
        print("\n🏗 Ejemplos de ICCU_2025:")
        for i, (id_, doc, meta) in enumerate(zip(
            results_iccu['ids'],
            results_iccu['documents'],
            results_iccu['metadatas']
        ), 1):
            print(f"\n  {i}. ID: {id_}")
            print(f"     Descripción: {meta.get('descripcion', '')[:80]}...")
            print(f"     Código: {meta.get('codigo')}")
            print(f"     Unidad: {meta.get('unidad')}")
            print(f"     Precio Promedio: ${meta.get('precio_promedio', 0):,.2f}")
            print(f"     Precio Bogotá: ${meta.get('precios_bojaca', 0):,.2f}")

    # Estadísticas por fuente
    print("\n" + "-" * 60)
    print("ESTADÍSTICAS POR FUENTE")
    print("-" * 60)

    # Contar CIO_2023
    try:
        cio_results = collection.get(where={"fuente": "CIO_2023"})
        cio_count = len(cio_results['ids'])
        print(f"\nCIO_2023: {cio_count} documentos")
    except:
        cio_count = 0
        print("\nCIO_2023: No se pudo contar")

    # Contar ICCU_2025
    try:
        iccu_results = collection.get(where={"fuente": "ICCU_2025"})
        iccu_count = len(iccu_results['ids'])
        print(f"ICCU_2025: {iccu_count} documentos")
    except:
        iccu_count = 0
        print("ICCU_2025: No se pudo contar")

    # Prueba de búsqueda semántica
    print("\n" + "-" * 60)
    print("PRUEBA DE BÚSQUEDA SEMÁNTICA")
    print("-" * 60)

    test_query = "cemento para construcción"
    print(f"\nQuery: '{test_query}'")

    try:
        from openai import OpenAI
        openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)

        # Generar embedding de la query
        response = openai_client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=test_query
        )
        query_embedding = response.data[0].embedding

        # Buscar
        search_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=5
        )

        print(f"\nResultados encontrados:")
        for i, (id_, doc, meta, distance) in enumerate(zip(
            search_results['ids'][0],
            search_results['documents'][0],
            search_results['metadatas'][0],
            search_results['distances'][0]
        ), 1):
            print(f"\n  {i}. {meta.get('descripcion', '')[:80]}")
            print(f"     Fuente: {meta.get('fuente')} | Código: {meta.get('codigo')}")
            print(f"     Distancia: {distance:.4f}")

    except Exception as e:
        print(f"\nNo se pudo realizar búsqueda semántica: {e}")

    print("\n" + "=" * 60)
    print("VERIFICACIÓN COMPLETA")
    print("=" * 60)


if __name__ == "__main__":
    verify_collection()