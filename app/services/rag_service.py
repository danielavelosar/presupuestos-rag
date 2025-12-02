"""
Servicio RAG - Lógica de búsqueda semántica y generación
Contiene SOLO lógica de negocio, sin dependencias de FastAPI
"""

from typing import List, Optional
from datetime import datetime
from openai import OpenAI

from app.models import (
    QueryRequest,
    QueryResponse,
    SearchResult,
    FuenteDatos,
    TipoDocumento
)
from app.config import settings
from app.services.llm_client import get_openai_client
from app.services.vector_store import get_collection

class EmbeddingGenerator:
    """
    Responsable de generar embeddings de texto

    Responsabilidades:
    - Vectorizar texto usando modelos de embedding
    - Cachear embeddings frecuentes (futuro)
    """

    def __init__(self, model_name: str, openai_client: OpenAI):
        """
        Inicializa el generador de embeddings

        Args:
            model_name: Nombre del modelo de embeddings
            openai_client: Cliente de OpenAI configurado
        """
        self.model_name = model_name
        self.openai_client = openai_client

    def generate(self, text: str) -> List[float]:
        """
        Genera embedding para un texto

        Args:
            text: Texto a vectorizar

        Returns:
            Vector de embeddings

        Raises:
            ValueError: Si el texto está vacío
        """
        if not text or not text.strip():
            raise ValueError("El texto no puede estar vacío")

        response = self.openai_client.embeddings.create(
            model=self.model_name,
            input=text
        )
        return response.data[0].embedding


class PromptBuilder:
    """
    Responsable de construir prompts para el LLM

    Responsabilidades:
    - Formatear contexto de búsqueda
    - Construir prompts estructurados
    - Aplicar templates específicos por tipo de query
    """

    def build(self, query: str, context: List[SearchResult]) -> str:
        """
        Construye prompt para el LLM con contexto

        Args:
            query: Query original del usuario
            context: Resultados de búsqueda para contexto

        Returns:
            Prompt formateado para el LLM
        """
        context_text = self._format_context(context)


        prompt = f"""Eres un asistente experto en presupuestos de construcción en Colombia.
Responde la siguiente pregunta basándote ÚNICAMENTE en el contexto proporcionado.

CONTEXTO:
{context_text}

PREGUNTA: {query}

INSTRUCCIONES:
- Responde SOLO con información del contexto
- Si hay múltiples resultados relevantes, genera una respuesta similar para cada uno
- Para datos de CIO_2023, omite la parte de "con precios por municipio" ya que solo tienen un precio único
- Sé específico con precios, códigos y unidades
- Cita la fuente de datos (CIO_2023 o ICCU_2025)
- Formatea los precios con separador de miles y 2 decimales
- Si la información no está en el contexto, di "No tengo información suficiente"
- Sé conciso pero completo

RESPUESTA:"""

        return prompt

    def _format_context(self, context: List[SearchResult]) -> str:
        """
        Formatea los resultados de búsqueda como texto

        Args:
            context: Resultados de búsqueda

        Returns:
            Contexto formateado como texto
        """
        if not context:
            return "No se encontraron documentos relevantes."

        formatted_results = []
        for i, result in enumerate(context):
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
                precios_municipales = self._format_precios_municipales(result.metadata)
                if precios_municipales:
                    doc_text += precios_municipales

            doc_text += f"Fuente: {result.fuente.value}"
            formatted_results.append(doc_text)

        return "\n\n".join(formatted_results)

    def _format_precios_municipales(self, metadata: dict) -> str:
        """
        Formatea precios por municipio de ICCU_2025 con min y max
        """
        municipios = [
            "bojaca", "cota", "el_rosal", "facatativa", "funza",
            "madrid", "mosquera", "subachoque", "tenjo", "zipacon"
        ]

        precios = []
        precios_text_items = []

        for municipio in municipios:
            key = f"precios_{municipio}"
            if key in metadata and metadata[key] > 0:
                precio = metadata[key]
                precios.append(precio)
                nombre = municipio.replace("_", " ").title()
                precios_text_items.append(f"  - {nombre}: ${precio:,.2f}")

        if not precios:
            return ""

        precio_min = min(precios)
        precio_max = max(precios)

        precios_text = "Precios por Municipio:\n"
        precios_text += "\n".join(precios_text_items) + "\n"
        precios_text += f"Precio Mínimo: ${precio_min:,.2f}\n"
        precios_text += f"Precio Máximo: ${precio_max:,.2f}\n"

        return precios_text

class FilterBuilder:
    """
    Responsable de construir filtros para búsquedas en ChromaDB

    Responsabilidades:
    - Convertir QueryRequest a filtros de ChromaDB
    - Validar rangos de precios
    - Aplicar lógica de filtrado compuesta
    """

    def build(self, request: QueryRequest) -> dict:
        """
        Construye filtros de metadata para ChromaDB

        IMPORTANTE:
        - CIO_2023 usa 'precio_unitario'
        - ICCU_2025 usa 'precio_promedio'
        - ChromaDB requiere usar $and cuando hay múltiples condiciones
        """
        conditions = []

        # Filtros exactos
        if request.fuente:
            conditions.append({"fuente": request.fuente.value})


        # Agregar filtros de precio
        price_conditions = self._build_price_conditions(request)
        conditions.extend(price_conditions)

        # Si no hay condiciones, retornar diccionario vacío
        if not conditions:
            return {}

        # Si solo hay una condición, retornarla directamente
        if len(conditions) == 1:
            return conditions[0]

        # Si hay múltiples condiciones, usar $and
        return {"$and": conditions}
    
    

    def _build_price_conditions(self, request: QueryRequest) -> list:
        """
        Construye condiciones de filtro de precio como lista.

        Reglas:
        - Si fuente = CIO_2023  → usar campo 'precio_unitario'
        - Si fuente = ICCU_2025 → usar campo 'precio_promedio'
        - Si NO hay fuente      → NO aplicar filtros de precio aquí
                                    (la capa superior debe hacer 2 queries y combinar).

        Returns:
            Lista de condiciones de precio para usar con $and
        """
        conditions = []

       

        # Si no hay fuente específica, no aplicar filtros de precio
        # (la búsqueda se hará en dos queries separadas)
        if request.fuente is None:
            return conditions

        return conditions


class RAGService:
    """
    Servicio para operaciones RAG (Retrieval-Augmented Generation)

    Responsabilidades:
    - Coordinar búsqueda semántica
    - Orquestar generación de respuestas
    - Integrar componentes de embedding, prompt y filtros
    """

    def __init__(
        self,
        embedding_generator: Optional[EmbeddingGenerator] = None,
        prompt_builder: Optional[PromptBuilder] = None,
        filter_builder: Optional[FilterBuilder] = None
    ):
        """
        Inicializa el servicio RAG

        Args:
            embedding_generator: Generador de embeddings (opcional, se crea por defecto)
            prompt_builder: Constructor de prompts (opcional, se crea por defecto)
            filter_builder: Constructor de filtros (opcional, se crea por defecto)
        """
        self.chat_model = settings.CHAT_MODEL
        self.openai_client = get_openai_client()

        # Inyección de dependencias con valores por defecto
        self.embedding_generator = embedding_generator or EmbeddingGenerator(
            settings.EMBEDDING_MODEL,
            self.openai_client
        )
        self.prompt_builder = prompt_builder or PromptBuilder()
        self.filter_builder = filter_builder or FilterBuilder()
    
    
    async def process_query(self, request: QueryRequest) -> QueryResponse:
        """
        Procesa una query completa con RAG
        
        Args:
            request: QueryRequest con query y filtros
            
        Returns:
            QueryResponse con respuesta generada y resultados
            
        Raises:
            ValueError: Si la query es inválida
        """
        # 1. Buscar documentos relevantes
        search_results = await self.search_documents(request)
        
        # 2. Generar respuesta con LLM
        answer = await self.generate_answer(request.query, search_results)
        
        # 3. Construir respuesta
        return QueryResponse(
            query=request.query,
            answer=answer,
            results=search_results,
            total_results=len(search_results)
        )
    
    
    async def search_documents(
        self,
        request: QueryRequest
    ) -> List[SearchResult]:
        print(f"\n🔎 DEBUG search_documents - Query: {request.query}")
        collection = get_collection()
        print(f"📊 DEBUG - Documentos en colección: {collection.count()}")

        filters = self.filter_builder.build(request)
        has_filters = bool(filters)
        print(f"🔧 DEBUG - Filtros construidos: {filters if has_filters else 'Sin filtros'}")

        # ¿El usuario realmente hizo una pregunta en lenguaje natural?
        tiene_query_texto = bool(request.query and request.query.strip())

        # 1) Si NO hay query de texto (modo "explorar" por filtros):
        #    usamos solo metadata.
        if not tiene_query_texto and has_filters:
            print("📋 DEBUG - MODO EXPLORACIÓN: búsqueda SOLO por metadata (sin embeddings)")
            metadata_results = collection.get(
                where=filters,
                limit=settings.TOP_K_RESULTS,
                include=["metadatas", "documents"]
            )
            num_metadata_results = len(metadata_results.get('ids', []))
            print(f"   Encontrados {num_metadata_results} resultados por metadata")

            search_results: List[SearchResult] = []
            for id_, meta in zip(metadata_results['ids'], metadata_results['metadatas']):
                tipo_doc = self._infer_tipo_documento(meta)
                precio = self._extract_precio(meta)

                search_results.append(
                    SearchResult(
                        id=id_,
                        tipo_documento=tipo_doc,
                        codigo_item=meta.get("codigo"),
                        descripcion=meta.get("descripcion"),
                        unidad=meta.get("unidad"),
                        precio=precio,
                        categoria=meta.get("categoria"),
                        fuente=FuenteDatos(meta.get("fuente")),
                        score=1.0,
                        metadata=meta,
                    )
                )

            return search_results[:settings.TOP_K_RESULTS]

        # 2) MODO RAG NORMAL: siempre hay query de texto → usar embeddings
        print("🔍 DEBUG - PASO 2: Búsqueda semántica con embeddings...")
        query_embedding = self.embedding_generator.generate(request.query)

        hay_rango_precio = (
            request.precio_min is not None or
            request.precio_max is not None
        )

        # Caso especial: sin fuente pero con rango de precio → 2 queries (CIO + ICCU)
        if request.fuente is None and hay_rango_precio:
            req_cio = request.copy(update={"fuente": FuenteDatos.CIO_2023})
            req_iccu = request.copy(update={"fuente": FuenteDatos.ICCU_2025})

            filters_cio = self.filter_builder.build(req_cio)
            filters_iccu = self.filter_builder.build(req_iccu)

            results_cio = collection.query(
                query_embeddings=[query_embedding],
                n_results=settings.TOP_K_RESULTS,
                where=filters_cio
            )
            results_iccu = collection.query(
                query_embeddings=[query_embedding],
                n_results=settings.TOP_K_RESULTS,
                where=filters_iccu
            )

            search_results = (
                self._convert_to_search_results(results_cio)
                + self._convert_to_search_results(results_iccu)
            )

        else:
            # Caso normal: 1 sola búsqueda con o sin filtros
            if filters:
                print(f"🔍 DEBUG - Búsqueda semántica con filtros, TOP_K={settings.TOP_K_RESULTS}")
                results = collection.query(
                    query_embeddings=[query_embedding],
                    n_results=settings.TOP_K_RESULTS,
                    where=filters
                )
            else:
                print(f"🔍 DEBUG - Búsqueda semántica sin filtros, TOP_K={settings.TOP_K_RESULTS}")
                results = collection.query(
                    query_embeddings=[query_embedding],
                    n_results=settings.TOP_K_RESULTS
                )

            print("📦 DEBUG - Resultados crudos de ChromaDB:")
            print(f"   IDs: {len(results.get('ids', [[]])[0])} documentos")
            print(f"   Distances: {results.get('distances', [[]])[0][:3] if results.get('distances') else 'N/A'}")

            search_results = self._convert_to_search_results(results)
            print(f"🔄 DEBUG - Después de conversión: {len(search_results)} resultados")

        print(f"✅ DEBUG - Resultados antes de threshold: {len(search_results)}")
        if search_results:
            print(f"   Scores: {[f'{r.score:.4f}' for r in search_results[:5]]}")

        print(f"🎯 DEBUG - SIMILARITY_THRESHOLD: {settings.SIMILARITY_THRESHOLD}")
        search_results = [
            r for r in search_results
            if r.score >= settings.SIMILARITY_THRESHOLD
        ]
        print(f"✅ DEBUG - Resultados después de threshold: {len(search_results)}")

        search_results.sort(key=lambda r: r.score, reverse=True)
        search_results = search_results[:settings.TOP_K_RESULTS]

        return search_results

    
    async def generate_answer(
        self,
        query: str,
        context: List[SearchResult]
    ) -> str:
        """
        Genera respuesta usando LLM con contexto recuperado
        """
        print(f"\n🔍 DEBUG - Contexto recibido: {len(context)} resultados")
        for i, result in enumerate(context):
            print(f"   Resultado {i+1}: {result.codigo_item} - {result.descripcion[:60]}... - Score: {result.score:.4f}")

        # Si no hay contexto, responde directo
        if not context:
            return "No tengo información suficiente."

        prompt = self.prompt_builder.build(query, context)
        print(f"\n📝 DEBUG - Prompt construido:\n{prompt}\n")

        response = self.openai_client.chat.completions.create(
            model=self.chat_model,
            messages=[{"role": "user", "content": prompt}],
            max_completion_tokens=settings.MAX_TOKENS
            
        )

        raw_content = response.choices[0].message.content
        print(f"\n🤖 DEBUG - Contenido crudo del LLM: {repr(raw_content)}")

        content = (raw_content or "").strip()

        # Fallback: si por alguna razón viene vacío, arma algo con el mejor resultado
        content = content or "No tengo información suficiente."

        return content


    def _convert_to_search_results(self, chromadb_results: dict) -> List[SearchResult]:
        """
        Convierte los resultados crudos de ChromaDB en objetos SearchResult
        listos para exponer desde la API.
        """

        results = []

        # ChromaDB retorna listas anidadas: ids[0], metadatas[0], distances[0]
        ids = chromadb_results.get("ids", [[]])[0]
        metadatas = chromadb_results.get("metadatas", [[]])[0]
        distances = chromadb_results.get("distances", [[]])[0]

        for i in range(len(ids)):
            id_ = ids[i]
            metadata = metadatas[i] or {}
            distance = distances[i]

            # 1. Identificar si es INSUMO o APU (ICCU tiene ambos)
            tipo_doc = self._infer_tipo_documento(metadata)

            # 2. Extraer el precio correcto según fuente (ICCU ≠ CIO)
            precio = self._extract_precio(metadata)

            # 3. Convertir distancia coseno a un score 0-1 (más grande = mejor match)
            score = self._distance_to_score(distance)

            # 4. Construir objeto SearchResult de tu dominio
            result = SearchResult(
                id=id_,
                tipo_documento=tipo_doc,
                codigo_item=metadata.get("codigo"),
                descripcion=metadata.get("descripcion"),
                unidad=metadata.get("unidad"),
                precio=precio,
                categoria=metadata.get("categoria"),
                fuente=FuenteDatos(metadata.get("fuente")),
                score=score,
                metadata=metadata  # Dejar metadatos completos por si se necesitan
            )

            results.append(result)

        return results

    def _infer_tipo_documento(self, metadata: dict) -> TipoDocumento:
        """
        ICCU tiene:
        - Insumos (materiales, mano de obra, equipos)
        - APU/AEU (actividades)
        CIO tiene solo insumos.

        Se detecta el tipo según el campo 'tipo' del metadata.
        """

        tipo_raw = (metadata.get("tipo") or "").upper()
        fuente = metadata.get("fuente")

        # Caso CIO: siempre insumo
        if fuente == "CIO_2023":
            return TipoDocumento.INSUMO

        # Caso ICCU: depende
        if "AEU" in tipo_raw or "APU" in tipo_raw:
            return TipoDocumento.APU

        if any(k in tipo_raw for k in ["INSUMO", "MO", "MATERIA", "EQ"]):
            return TipoDocumento.INSUMO

        # Fallback
        return TipoDocumento.INSUMO


    def _extract_precio(self, metadata: dict) -> float:
        fuente = metadata.get("fuente")

        if fuente == "CIO_2023":
            return metadata.get("precio_unitario", 0.0)

        if fuente == "ICCU_2025":
            return metadata.get("precio_promedio", 0.0)

        return 0.0

    def _distance_to_score(self, distance: float) -> float:
        """
        Chroma usa cosine distance:
        0 = idéntico
        2 = completamente diferente
        Convertimos eso a score:
        1 = perfecto
        0 = pésimo
        """
        return max(0.0, min(1.0, 1 - (distance / 2)))
