"""
Script para verificar las categorías y metadata disponibles
"""
from app.services.vector_store import get_collection

collection = get_collection()

# Obtener algunos documentos de ejemplo
results = collection.get(limit=100, include=["metadatas"])

# Extraer categorías únicas
categorias = set()
fuentes = set()
unidades = set()

for meta in results['metadatas']:
    if meta.get('categoria'):
        categorias.add(meta['categoria'])
    if meta.get('fuente'):
        fuentes.add(meta['fuente'])
    if meta.get('unidad'):
        unidades.add(meta['unidad'])

print("📊 METADATA DISPONIBLE:\n")
print(f"Fuentes ({len(fuentes)}):")
for f in sorted(fuentes):
    print(f"  - {f}")

print(f"\nCategorías ({len(categorias)}):")
for c in sorted(categorias):
    print(f"  - {c}")

print(f"\nUnidades (primeras 20 de {len(unidades)}):")
for u in sorted(unidades)[:20]:
    print(f"  - {u}")

# Buscar específicamente documentos de concreto
print("\n🔍 Buscando documentos con 'concreto' en descripción...")
results = collection.get(
    where={"descripcion": {"$contains": "CONCRETO"}},
    limit=5,
    include=["metadatas"]
)

print(f"\nEncontrados {len(results['ids'])} documentos:")
for i, (id_, meta) in enumerate(zip(results['ids'], results['metadatas'])):
    print(f"\n{i+1}. {id_}")
    print(f"   Fuente: {meta.get('fuente')}")
    print(f"   Categoría: {meta.get('categoria')}")
    print(f"   Código: {meta.get('codigo')}")
    print(f"   Descripción: {meta.get('descripcion')[:80]}")
