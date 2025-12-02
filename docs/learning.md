📚 Learning Document — Proyecto RAG con ChromaDB + FastAPI + Frontend

Este documento resume todo lo aprendido y todo lo construido durante el desarrollo del mini-proyecto de presupuestos RAG, incluyendo:

Fundamentos del RAG

Ingesta de datos a ChromaDB

Arquitectura del backend

Integración paso a paso del servicio RAG

Uso del frontend y flujos completos

Errores, aprendizajes y decisiones técnicas

1. 🧠 Parte A — Explicación Didáctica (Learning Mode)
1.1 ¿Qué es un sistema RAG?

Un sistema RAG (Retrieval-Augmented Generation) combina:

Recuperación de información
Búsqueda semántica mediante embeddings en una base de datos vectorial.

Generación de texto
Un modelo de lenguaje (LLM) que responde usando exclusivamente el contexto recuperado.

Esto garantiza que el LLM hable con datos reales, no inventados.

1.2 ¿Qué es ChromaDB?

ChromaDB es una base de datos vectorial que guarda:

Documentos

Embeddings

Metadata (clave para filtrar)

Chroma permite hacer:

🔍 Búsqueda semántica (similaridad por embeddings)

🎯 Búsqueda exacta (filtros en metadata)

Es ideal para sistemas donde necesitas que el LLM responda según precios, códigos y categorías reales.

1.3 ¿Qué es un embedding y por qué es importante?

Un embedding es un vector (ej. 1536 dimensiones) que representa el significado semántico de un texto.

Ejemplo:

“concreto 3000 psi”

“hormigón estructural”

“material para cimientos”

→ Todos tendrán embeddings cercanos aunque usen palabras distintas.

Los embeddings permiten que un RAG entienda el tema, no solo palabras exactas.

1.4 ¿Cómo funciona la ingesta?

Cargas los datos originales (CIO_2023 e ICCU_2025).

Normalizas cada registro.

Generas embeddings en batch.

Guardas en Chroma:

id

document

embedding

metadata

Metadata es fundamental para filtrar por:

fuente (CIO vs ICCU)

precio unitario / precio promedio

categoría

unidad

tipo de ítem

1.5 ¿Cómo funciona el servicio RAG?

El usuario envía una consulta (QueryRequest).

Se generan embeddings de la query.

El FilterBuilder crea filtros para Chroma.

Chroma busca documentos relevantes.

Se convierten en objetos SearchResult.

El PromptBuilder crea un contexto estructurado.

El LLM responde basado únicamente en ese contexto.

El frontend muestra respuesta + resultados relevantes.

1.6 ¿Por qué los filtros son esenciales?

Porque CIO_2023 e ICCU_2025 NO tienen la misma estructura:

Fuente	Campo de precio principal
CIO_2023	precio_unitario
ICCU_2025	precio_promedio + precios por municipio

Si el usuario pide “filtrar por precio”:

No puedes usar un campo genérico precio

Debes usar precios distintos según la fuente

Por eso el FilterBuilder es tan importante.

1.7 ¿Cómo se construye el contexto del LLM?

Ejemplo:

Documento 1:
Código: 8.6
Descripción: CONCRETO 1500 PSI
Unidad: M3
Precio Promedio: $385,256.70
Precios por Municipio:
  - Bojacá: ...
  - Facatativá: ...
Fuente: ICCU_2025


El LLM recibe información clara, estructurada y factual.

1.8 ¿Cómo se expone todo al frontend?

Se envía query

Opcionalmente se envía fuente

El backend responde:

answer: respuesta del LLM

results: items relevantes

cada item viene con metadata completa

El frontend representa tarjetas con:

código

descripción

precio

fuente

unidad

score de relevancia

2. 🏗️ Parte B — Documentación Técnica Profesional
2.1 Arquitectura General
Frontend (HTML/JS)
          ↓
      FastAPI
          ↓
    RAG Service
    ├── EmbeddingGenerator
    ├── FilterBuilder
    ├── PromptBuilder
    └── SearchResult Converter
          ↓
      ChromaDB

2.2 Backend — Componentes
✔ EmbeddingGenerator

Genera embeddings para queries y documentos.

✔ FilterBuilder

Construye filtros para Chroma:

{"fuente": "ICCU_2025", "precio_promedio": {"$gte": 100000}}

✔ PromptBuilder

Da formato al contexto para el LLM.

✔ RAGService

Hace:

embedding

filtros

query a Chroma

conversión a SearchResult

envío de contexto al LLM

2.3 Ingesta de Datos
CIO_2023

Estructura:

{
  "codigo": "...",
  "descripcion": "...",
  "precio_unitario": 12345.67,
  "categoria": "...",
  "unidad": "M3",
  "fuente": "CIO_2023"
}

ICCU_2025

Contiene precios municipales:

{
  "precio_promedio": 12345.67,
  "precios_bojaca": 11111,
  "precios_cota": 22222,
  ...
}

2.4 Frontend — Flujo

Usuario escribe una consulta.

Se arma requestBody:

{
  query: "¿Cuál es el concreto 1500 PSI más barato?",
  top_k: 5,
  fuente: "ICCU_2025"
}


El backend responde con:

{
  "answer": "...",
  "results": [
    {
      "codigo_item": "8.6",
      "descripcion": "CONCRETO 1500 PSI",
      "precio": 361749,
      "fuente": "ICCU_2025",
      "score": 0.799
    }
  ]
}


El frontend renderiza la respuesta + tarjetas.

3. 📝 Parte C — Storytelling Técnico
“Cómo construí mi primer RAG real desde cero”

Todo empezó con una pregunta simple:

“¿Qué tan difícil sería conectar precios de construcción con un RAG real?”

Pronto descubrí:

🔥 1. Que un RAG no es solo embeddings

Necesita metadata limpia, filtros correctos y fuentes consistentes.

🔥 2. Que ChromaDB no es solo una vectorDB

También es una mini-base de datos documental.

🔥 3. Que los datasets reales son desordenados

CIO_2023 no se parece nada a ICCU_2025.
Tuve que normalizar y crear campos equivalentes.

🔥 4. Que el FilterBuilder es tan importante como los embeddings

Sin filtros, la búsqueda semántica traía mezclas incorrectas.

🔥 5. Que el frontend puede sabotear la búsqueda

Un select que envía fuente="CIO_2023" cambia TODO el resultado.

🔥 6. Que el LLM necesita contexto perfecto

Mientras mejor el formato del PromptBuilder, mejores respuestas.

🔥 7. Que esto es ingeniería cognitiva real

Aprendí:

debugging semántico

diseño de pipelines

tratamiento de metadatos

arquitectura RAG

UX aplicada a IA

Y lo más importante:

“Un RAG bueno no es el que usa embeddings, sino el que usa datos correctos.”

4. 📌 Conclusiones Finales
✔ Entendí a profundidad cómo funciona un RAG real
✔ Aprendí a ingerir y normalizar datos técnicos complejos
✔ Construí filtros avanzados para manejar estructuras diferentes
✔ Aprendí a diseñar prompts robustos
✔ Integré todo con un frontend usable
✔ Documenté un sistema completo end-to-end
✔ Identifiqué las mejoras futuras para producción