"""
Servicio de Presupuestos - Lógica de cálculos y generación
Contiene SOLO lógica de negocio matemática y de construcción
"""

from typing import List, Dict, Optional
from datetime import datetime
from decimal import Decimal

from app.models import (
    PresupuestoRequest,
    PresupuestoResponse,
    ItemPresupuesto,
    FuenteDatos
)
from app.services.vector_store import get_collection


class BudgetValidator:
    """
    Responsable de validar requests de presupuesto

    Responsabilidades:
    - Validar estructura de requests
    - Validar rangos de valores
    - Validar consistencia de datos
    """

    def validate_request(self, request: PresupuestoRequest) -> None:
        """
        Valida el request de presupuesto

        Args:
            request: PresupuestoRequest a validar

        Raises:
            ValueError: Si hay errores de validación
        """
        if not request.items:
            raise ValueError("Debe proporcionar al menos un item")

        if request.cantidades:
            if len(request.cantidades) != len(request.items):
                raise ValueError(
                    "La cantidad de items y cantidades debe ser igual"
                )

            if any(c <= 0 for c in request.cantidades):
                raise ValueError("Las cantidades deben ser mayores a 0")

    def validate_discount(self, descuento_porcentaje: float) -> None:
        """
        Valida un porcentaje de descuento

        Args:
            descuento_porcentaje: Porcentaje a validar

        Raises:
            ValueError: Si el descuento no está en rango válido
        """
        if not 0 <= descuento_porcentaje <= 100:
            raise ValueError("Descuento debe estar entre 0 y 100")


class BudgetItemFetcher:
    """
    Responsable de buscar items en la base de datos

    Responsabilidades:
    - Buscar items por código exacto
    - Buscar items por similitud
    - Recuperar información completa de items
    """

    def __init__(self, collection=None):
        """
        Inicializa el fetcher de items

        Args:
            collection: Colección de ChromaDB (opcional, se obtiene por defecto)
        """
        self.collection = collection or get_collection()

    async def fetch_items(self, item_codes: List[str]) -> List[Dict]:
        """
        Busca items en la base de datos por códigos

        Args:
            item_codes: Lista de códigos de items

        Returns:
            Lista de dicts con información de items

        Raises:
            ValueError: Si algún item no se encuentra
        """
        items = []
        not_found = []

        for code in item_codes:
            # Buscar por código exacto en metadata
            result = self.collection.get(
                where={"codigo": code},
                limit=1,
                include=["metadatas"]
            )

            if result and result.get('ids') and len(result['ids']) > 0:
                metadata = result['metadatas'][0]
                item = self._metadata_to_item_dict(metadata)
                items.append(item)
            else:
                not_found.append(code)

        if not_found:
            raise ValueError(
                f"Items no encontrados: {', '.join(not_found)}"
            )

        return items

    def _metadata_to_item_dict(self, metadata: dict) -> Dict:
        """
        Convierte metadata de ChromaDB a dict de item

        Args:
            metadata: Metadata de ChromaDB

        Returns:
            Dict con información del item
        """
        fuente = metadata.get("fuente")

        # Extraer precio según fuente
        if fuente == "CIO_2023":
            precio = metadata.get("precio_unitario", 0.0)
        elif fuente == "ICCU_2025":
            precio = metadata.get("precio_promedio", 0.0)
        else:
            precio = 0.0

        return {
            "codigo": metadata.get("codigo"),
            "descripcion": metadata.get("descripcion"),
            "unidad": metadata.get("unidad"),
            "precio_unitario": precio,
            "fuente": fuente,
            "categoria": metadata.get("categoria")
        }


class TaxCalculator:
    """
    Responsable de calcular impuestos (IVA)

    Responsabilidades:
    - Aplicar tasas de IVA según categoría
    - Calcular IVA total del presupuesto
    """

    # Tasas de IVA por categoría (Colombia)
    IVA_RATES = {
        "MATERIALES": 0.19,
        "MANO_DE_OBRA": 0.0,
        "EQUIPOS": 0.19,
        "DEFAULT": 0.19
    }

    def calculate_iva(self, items: List[ItemPresupuesto]) -> Decimal:
        """
        Calcula IVA del presupuesto

        Args:
            items: Items del presupuesto

        Returns:
            Total de IVA
        """
        total_iva = Decimal("0")

        for item in items:
            # Obtener tasa de IVA según categoría del item
            # Si no tiene categoría o no está en el dict, usar DEFAULT
            categoria = getattr(item, 'categoria', None)
            if categoria and categoria.upper() in self.IVA_RATES:
                tasa = self.IVA_RATES[categoria.upper()]
            else:
                tasa = self.IVA_RATES["DEFAULT"]

            iva_rate = Decimal(str(tasa))
            precio_total = Decimal(str(item.precio_total))
            total_iva += precio_total * iva_rate

        return total_iva

    def get_iva_rate(self, categoria: Optional[str]) -> float:
        """
        Obtiene la tasa de IVA para una categoría

        Args:
            categoria: Categoría del item

        Returns:
            Tasa de IVA (0.0 a 1.0)
        """
        if categoria and categoria.upper() in self.IVA_RATES:
            return self.IVA_RATES[categoria.upper()]
        return self.IVA_RATES["DEFAULT"]


class BudgetCalculator:
    """
    Responsable de cálculos matemáticos puros

    Responsabilidades:
    - Calcular precios totales por item
    - Calcular subtotales
    - Aplicar descuentos
    """

    def calculate_items(
        self,
        items_data: List[Dict],
        cantidades: List[float]
    ) -> List[ItemPresupuesto]:
        """
        Calcula items del presupuesto con totales

        Args:
            items_data: Información de items de la DB
            cantidades: Cantidades de cada item

        Returns:
            Lista de ItemPresupuesto con cálculos
        """
        items_presupuesto = []

        for item_data, cantidad in zip(items_data, cantidades):
            precio_unitario = Decimal(str(item_data["precio_unitario"]))
            cantidad_decimal = Decimal(str(cantidad))
            precio_total = precio_unitario * cantidad_decimal

            item_presupuesto = ItemPresupuesto(
                codigo=item_data["codigo"],
                descripcion=item_data["descripcion"],
                unidad=item_data["unidad"],
                cantidad=float(cantidad_decimal),
                precio_unitario=float(precio_unitario),
                precio_total=float(precio_total),
                fuente=FuenteDatos(item_data["fuente"]),
                categoria=item_data.get("categoria")
            )

            items_presupuesto.append(item_presupuesto)

        return items_presupuesto

    def calculate_subtotal(self, items: List[ItemPresupuesto]) -> Decimal:
        """
        Calcula subtotal del presupuesto

        Args:
            items: Items del presupuesto

        Returns:
            Subtotal sin IVA
        """
        return sum(
            Decimal(str(item.precio_total))
            for item in items
        )

    def apply_discount(
        self,
        subtotal: Decimal,
        iva: Decimal,
        descuento_porcentaje: float
    ) -> tuple[Decimal, Decimal, Decimal]:
        """
        Aplica un descuento a subtotal e IVA

        Args:
            subtotal: Subtotal original
            iva: IVA original
            descuento_porcentaje: Descuento a aplicar (0-100)

        Returns:
            Tupla (nuevo_subtotal, nuevo_iva, nuevo_total)
        """
        factor_descuento = Decimal(str(1 - descuento_porcentaje / 100))

        nuevo_subtotal = subtotal * factor_descuento
        nuevo_iva = iva * factor_descuento
        nuevo_total = nuevo_subtotal + nuevo_iva

        return nuevo_subtotal, nuevo_iva, nuevo_total


class BudgetService:
    """
    Servicio para generación y cálculo de presupuestos

    Responsabilidades:
    - Orquestar componentes especializados
    - Coordinar flujo de generación de presupuestos
    - Integrar validación, cálculo y búsqueda
    """

    def __init__(
        self,
        validator: Optional[BudgetValidator] = None,
        item_fetcher: Optional[BudgetItemFetcher] = None,
        calculator: Optional[BudgetCalculator] = None,
        tax_calculator: Optional[TaxCalculator] = None
    ):
        """
        Inicializa el servicio de presupuestos

        Args:
            validator: Validador de requests (opcional, se crea por defecto)
            item_fetcher: Buscador de items (opcional, se crea por defecto)
            calculator: Calculador matemático (opcional, se crea por defecto)
            tax_calculator: Calculador de IVA (opcional, se crea por defecto)
        """
        self.validator = validator or BudgetValidator()
        self.item_fetcher = item_fetcher or BudgetItemFetcher()
        self.calculator = calculator or BudgetCalculator()
        self.tax_calculator = tax_calculator or TaxCalculator()
    
    
    async def generar_presupuesto(
        self,
        request: PresupuestoRequest
    ) -> PresupuestoResponse:
        """
        Genera un presupuesto completo

        Args:
            request: PresupuestoRequest con items y cantidades

        Returns:
            PresupuestoResponse con presupuesto completo

        Raises:
            ValueError: Si items o cantidades son inválidos
        """
        # 1. Validar request
        self.validator.validate_request(request)

        # 2. Buscar items en la base de datos
        items_data = await self.item_fetcher.fetch_items(request.items)

        # 3. Calcular items del presupuesto
        cantidades = request.cantidades or [1.0] * len(request.items)
        items_presupuesto = self.calculator.calculate_items(
            items_data,
            cantidades
        )

        # 4. Calcular totales
        subtotal = self.calculator.calculate_subtotal(items_presupuesto)
        iva = self.tax_calculator.calculate_iva(items_presupuesto)
        total = subtotal + iva

        # 5. Construir respuesta
        return PresupuestoResponse(
            proyecto=request.descripcion_proyecto,
            items=items_presupuesto,
            subtotal=float(subtotal),
            iva=float(iva),
            total=float(total),
            fecha_generacion=datetime.now()
        )
    
    
    async def comparar_precios(
        self,
        item_code: str,
        fuentes: List[FuenteDatos]
    ) -> Dict:
        """
        Compara precios de un mismo item entre diferentes fuentes

        Args:
            item_code: Código del item
            fuentes: Fuentes a comparar

        Returns:
            Dict con comparación de precios
        """
        comparacion = []
        precios = []

        for fuente in fuentes:
            try:
                # Buscar item en la fuente específica
                result = self.item_fetcher.collection.get(
                    where={
                        "$and": [
                            {"codigo": item_code},
                            {"fuente": fuente.value}
                        ]
                    },
                    limit=1,
                    include=["metadatas"]
                )

                if result and result.get('ids') and len(result['ids']) > 0:
                    metadata = result['metadatas'][0]
                    item_info = self.item_fetcher._metadata_to_item_dict(metadata)

                    comparacion.append({
                        "fuente": fuente.value,
                        "precio": item_info["precio_unitario"],
                        "descripcion": item_info["descripcion"],
                        "unidad": item_info["unidad"]
                    })
                    precios.append(item_info["precio_unitario"])

            except Exception as e:
                # Si no se encuentra en esta fuente, continuar
                continue

        # Calcular variación porcentual
        variacion_porcentual = 0.0
        if len(precios) > 1:
            precio_min = min(precios)
            precio_max = max(precios)
            if precio_min > 0:
                variacion_porcentual = ((precio_max - precio_min) / precio_min) * 100

        # Recomendar fuente más económica
        recomendacion = None
        if comparacion:
            recomendacion = min(comparacion, key=lambda x: x["precio"])["fuente"]

        return {
            "item_code": item_code,
            "comparacion": comparacion,
            "variacion_porcentual": round(variacion_porcentual, 2),
            "recomendacion": recomendacion,
            "precio_min": min(precios) if precios else None,
            "precio_max": max(precios) if precios else None
        }


    async def estimar_cantidades(
        self,
        descripcion_proyecto: str
    ) -> Dict[str, float]:
        """
        Estima cantidades de items basándose en descripción del proyecto
        Usa reglas básicas de construcción

        Args:
            descripcion_proyecto: Descripción en lenguaje natural

        Returns:
            Dict con código_item -> cantidad estimada

        Note:
            Esta es una implementación básica. Para producción,
            se recomienda integrar con RAG + reglas más sofisticadas
        """
        import re

        estimaciones = {}

        # Extraer dimensiones del texto
        # Patrones: "10 metros", "50 m2", "100 m3", etc.
        patrones = {
            'metros_lineales': r'(\d+\.?\d*)\s*(?:metros?|m)\b',
            'metros_cuadrados': r'(\d+\.?\d*)\s*(?:m2|metros?\s*cuadrados?)',
            'metros_cubicos': r'(\d+\.?\d*)\s*(?:m3|metros?\s*c[uú]bicos?)',
        }

        for tipo, patron in patrones.items():
            matches = re.findall(patron, descripcion_proyecto.lower())
            if matches:
                cantidad = float(matches[0])
                estimaciones[tipo] = cantidad

        return estimaciones


    def aplicar_descuento(
        self,
        presupuesto: PresupuestoResponse,
        descuento_porcentaje: float
    ) -> PresupuestoResponse:
        """
        Aplica un descuento al presupuesto

        Args:
            presupuesto: Presupuesto original
            descuento_porcentaje: Descuento a aplicar (0-100)

        Returns:
            Presupuesto con descuento aplicado
        """
        # Validar descuento
        self.validator.validate_discount(descuento_porcentaje)

        # Calcular descuento
        subtotal = Decimal(str(presupuesto.subtotal))
        iva = Decimal(str(presupuesto.iva))

        nuevo_subtotal, nuevo_iva, nuevo_total = self.calculator.apply_discount(
            subtotal,
            iva,
            descuento_porcentaje
        )

        # Actualizar presupuesto
        presupuesto.subtotal = float(nuevo_subtotal)
        presupuesto.iva = float(nuevo_iva)
        presupuesto.total = float(nuevo_total)

        return presupuesto