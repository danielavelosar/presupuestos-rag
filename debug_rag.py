"""
Script de debug para verificar RAG y ChromaDB
"""
import asyncio
from app.services.rag_service import RAGService
from app.services.vector_store import get_collection
from app.models import QueryRequest

async def debug_rag():
    print("=== DEBUG RAG ===\n")

    # 1. Verificar colección
    print("1. Verificando colección ChromaDB...")
    collection = get_collection()
    count = collection.count()
    print(f"   ✓ Documentos en la colección: {count}\n")

    if count == 0:
        print("   ⚠️  La colección está vacía. Necesitas cargar datos primero.")
        return

    # 2. Ver algunos documentos de ejemplo
    print("2. Mostrando 3 documentos de ejemplo...")
    results = collection.get(limit=3, include=["metadatas", "documents"])
    for i, (id_, meta, doc) in enumerate(zip(results['ids'], results['metadatas'], results['documents'])):
        print(f"\n   Documento {i+1}:")
        print(f"   ID: {id_}")
        print(f"   Fuente: {meta.get('fuente')}")
        print(f"   Código: {meta.get('codigo')}")
        print(f"   Descripción: {meta.get('descripcion')[:80]}...")
        print(f"   Precio CIO: {meta.get('precio_unitario', 'N/A')}")
        print(f"   Precio ICCU: {meta.get('precio_promedio', 'N/A')}")

    # 3. Probar búsqueda semántica
    print("\n3. Probando búsqueda semántica...")
    rag_service = RAGService()

    query = "¿Cuál es el precio del concreto 3000 PSI?"
    print(f"   Query: {query}")

    request = QueryRequest(query=query)

    # Primero sin threshold para ver qué scores obtenemos
    print("\n   3a. Búsqueda sin filtro de threshold...")
    search_results = await rag_service.search_documents(request)

    if not search_results:
        # Si aún así no hay resultados, veamos los resultados crudos
        from app.services.llm_client import get_openai_client
        from app.services.rag_service import EmbeddingGenerator
        from app.config import settings

        print("   ⚠️  No hay resultados. Probando embedding directo...")

        client = get_openai_client()
        embedding_gen = EmbeddingGenerator(settings.EMBEDDING_MODEL, client)
        query_embedding = embedding_gen.generate(query)

        raw_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=5,
            include=["metadatas", "distances"]
        )

        print(f"\n   Resultados crudos de ChromaDB:")
        print(f"   IDs: {raw_results['ids']}")
        print(f"   Distances: {raw_results['distances']}")

        if raw_results['metadatas'] and raw_results['metadatas'][0]:
            for i, (dist, meta) in enumerate(zip(raw_results['distances'][0], raw_results['metadatas'][0])):
                score = max(0.0, min(1.0, 1 - (dist / 2)))
                print(f"\n   Resultado {i+1}:")
                print(f"   Distance: {dist:.4f} | Score: {score:.4f}")
                print(f"   Código: {meta.get('codigo')}")
                print(f"   Descripción: {meta.get('descripcion')[:60]}...")
    else:
        print(f"   ✓ Encontrados {len(search_results)} resultados")
        for i, result in enumerate(search_results[:3]):
            print(f"\n   Resultado {i+1}:")
            print(f"   Score: {result.score:.4f}")
            print(f"   Código: {result.codigo_item}")
            print(f"   Descripción: {result.descripcion[:60]}...")
            print(f"   Precio: ${result.precio:,.2f}")
            print(f"   Fuente: {result.fuente.value}")

    print("\n=== FIN DEBUG ===")

if __name__ == "__main__":
    asyncio.run(debug_rag())
