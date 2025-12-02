"""
Script para parsear ICCU_2025.pdf y convertirlo a JSON
Extrae ítems de precios unitarios del PDF de ICCU en formato tabular.
"""

import json
import re
import unicodedata
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

import pdfplumber


def _normalize(text: Optional[str]) -> str:
    """
    Normaliza texto para comparación:
    - Convierte a str
    - Pasa a minúsculas
    - Quita tildes
    - Quita espacios al inicio/fin
    """
    if text is None:
        return ""
    s = str(text).strip().lower()
    # Quitar acentos
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return s


def _parse_price(value: Optional[str]) -> Optional[int]:
    """
    Parsea un valor tipo '23.138', '450.000', '$ 12.900', '15,900', etc.
    Siempre devuelve un entero (COP).
    """
    if value is None:
        return None

    s = str(value)
    s = s.strip()

    if not s:
        return None

    # Quitar todo lo que NO sea dígito
    # (.,$ y cualquier símbolo)
    s = re.sub(r"[^\d]", "", s)

    if not s:
        return None

    try:
        return int(s)
    except:
        return None

class ICCUParser:
    """
    Parser para archivos PDF de ICCU (Lista de Precios ICCU 2025).
    
    Este parser asume que el PDF tiene tablas con columnas similares a:
    - ÍTEM / ITEM
    - DESCRIPCIÓN / DESCRIPCION
    - UNIDAD
    - Una columna por municipio (Chocontá, Machetá, etc.)
    """

    def __init__(self, input_file: str = "data/raw/ICCU_2025.pdf"):
        self.input_file = Path(input_file)
        self.output_file = Path("data/processed/iccu_2025.json")

    def validate_input(self) -> None:
        """Valida que el archivo de entrada exista."""
        if not self.input_file.exists():
            raise FileNotFoundError(
                f"❌ Archivo no encontrado: {self.input_file}\n"
                f"👉 Coloca el archivo ICCU_2025.pdf en data/raw/\n"
                f"   o ajusta la ruta en ICCUParser(input_file=...)"
            )
        print(f"✅ Archivo encontrado: {self.input_file}")

    def _find_column_indices(self, header_row: List[str]) -> Dict[str, int]:
        """
        Dado un encabezado de tabla, identifica índices de:
        - codigo (item)
        - descripcion
        - unidad
        - municipios (todas las demás columnas con nombre no vacío)
        """
        normalized = [_normalize(col) for col in header_row]

        idx_codigo = None
        idx_descripcion = None
        idx_unidad = None

        for i, col in enumerate(normalized):
            if not col:
                continue

            if idx_codigo is None and ("item" in col or "item" == col or "codigo" in col):
                idx_codigo = i
            elif idx_descripcion is None and (
                "descripcion" in col or "descripcion" == col
            ):
                idx_descripcion = i
            elif idx_unidad is None and (
                col == "unidad" or col.startswith("uni")
            ):
                idx_unidad = i

        # Municipios = columnas restantes que tengan algún texto
        municipio_indices = []
        for i, col in enumerate(header_row):
            if i in (idx_codigo, idx_descripcion, idx_unidad):
                continue
            if col is None:
                continue
            if str(col).strip() == "":
                continue
            municipio_indices.append(i)

        print("🔎 Mapeo de columnas detectado:")
        print(f"   - Índice código: {idx_codigo}")
        print(f"   - Índice descripción: {idx_descripcion}")
        print(f"   - Índice unidad: {idx_unidad}")
        print(f"   - Índices municipios: {municipio_indices}")
        print(f"   - Encabezados originales: {header_row}\n")

        return {
            "codigo": idx_codigo,
            "descripcion": idx_descripcion,
            "unidad": idx_unidad,
            "municipios": municipio_indices,
        }

    def parse(self) -> List[Dict]:
        """
        Parsea el PDF completo y extrae ítems con precios por municipio.
        
        Returns:
            Lista de diccionarios con los ítems ICCU.
        """
        print(f"📖 Leyendo tablas de {self.input_file}...")
        items: List[Dict] = []
        current_category: Optional[str] = None  # ej: "PRELIMINARES"

        with pdfplumber.open(self.input_file) as pdf:
            print(f"📄 Total de páginas: {len(pdf.pages)}")

            for page_num, page in enumerate(pdf.pages, start=1):
                tables = page.extract_tables()
                if not tables:
                    continue

                print(f"   Página {page_num}: {len(tables)} tabla(s) detectadas")

                for t_idx, table in enumerate(tables, start=1):
                    if not table or len(table) < 2:
                        continue

                    header_row = table[0]
                    col_map = self._find_column_indices(header_row)

                    idx_codigo = col_map["codigo"]
                    idx_descripcion = col_map["descripcion"]
                    idx_unidad = col_map["unidad"]
                    municipio_indices = col_map["municipios"]

                    # Si no encontramos las columnas básicas, saltamos esta tabla
                    if idx_codigo is None or idx_descripcion is None or idx_unidad is None:
                        print(f"   ⚠️ Tabla {t_idx} en página {page_num} sin columnas básicas, omitida.")
                        continue

                    # Nombres de municipios según encabezado original
                    municipio_names = []
                    for i in municipio_indices:
                        name = header_row[i]
                        municipio_names.append(str(name).strip())

                    for row_idx, row in enumerate(table[1:], start=2):  # 1-based para debug
                        if row is None or all(cell is None or str(cell).strip() == "" for cell in row):
                            continue

                        # Detectar filas de categoría: texto en la primera columna, sin unidad ni precios
                        first_cell_norm = _normalize(row[idx_codigo]) if idx_codigo < len(row) else ""
                        desc_norm = _normalize(row[idx_descripcion]) if idx_descripcion < len(row) else ""

                        # Heurística de categoría:
                        # - Código vacío
                        # - Descripción en mayúsculas, sin muchos números
                        if (
                            not row[idx_codigo]
                            and row[idx_descripcion]
                            and not any(ch.isdigit() for ch in str(row[idx_descripcion]))
                            and str(row[idx_descripcion]).strip().isupper()
                        ):
                            current_category = str(row[idx_descripcion]).strip()
                            # print(f"   🏷️ Nueva categoría: {current_category}")
                            continue

                        codigo = row[idx_codigo] if idx_codigo < len(row) else None
                        descripcion = row[idx_descripcion] if idx_descripcion < len(row) else None
                        unidad = row[idx_unidad] if idx_unidad < len(row) else None

                        if not codigo or not descripcion or not unidad:
                            # Puede ser una fila rara / subtotal, la omitimos
                            # print(f"   ⚠️ Fila {row_idx} tabla {t_idx} página {page_num} incompleta, omitida.")
                            continue

                        codigo = str(codigo).strip()
                        descripcion = str(descripcion).strip()
                        unidad = str(unidad).strip().upper()

                        # Precios por municipio
                        precios: Dict[str, float] = {}
                        for i, m_name in zip(municipio_indices, municipio_names):
                            if i >= len(row):
                                continue
                            raw_val = row[i]
                            if raw_val is None or str(raw_val).strip() == "":
                                continue
                            valor = _parse_price(str(raw_val))
                            
                            if valor is not None:
                                precios[str(m_name)] = int(round(valor))
                        # Si no tiene ningún precio, no tiene sentido guardarlo
                        if not precios:
                            continue

                        item = {
                            "codigo": codigo,
                            "descripcion": descripcion,
                            "unidad": unidad,
                            "tipo": "ITEM_ICCU",
                            "fuente": "ICCU_2025",
                            "categoria": current_category or "",
                            "precios": precios,
                        }
                        items.append(item)

                if page_num % 5 == 0:
                    print(f"   ✅ Procesadas {page_num} páginas... Items acumulados: {len(items)}")

        print(f"\n✅ Total de ítems ICCU extraídos: {len(items)}\n")
        return items

    def save(self, items: List[Dict]) -> None:
        """
        Guarda los ítems en formato JSON.
        
        Args:
            items: Lista de ítems parseados.
        """
        self.output_file.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "fuente": "ICCU_2025",
            "fecha_procesamiento": datetime.now().isoformat(),
            "total_items": len(items),
            "items": items,
        }

        with open(self.output_file, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        print(f"💾 Datos guardados en: {self.output_file}")
        print(f"📊 Total de ítems: {len(items)}")

    def run(self) -> None:
        """Ejecuta el pipeline completo de parsing."""
        print("\n" + "=" * 70)
        print("🏗️  Parser ICCU 2025 - Iniciando")
        print("=" * 70 + "\n")

        try:
            self.validate_input()
            items = self.parse()
            self.save(items)

            print("\n" + "=" * 70)
            print("✅ Procesamiento completado exitosamente")
            print("=" * 70 + "\n")

            if items:
                print("📋 Muestra de datos (primeros 3 ítems):\n")
                for item in items[:3]:
                    print(f"  • [{item['codigo']}] {item['descripcion']}")
                    print(f"    Unidad: {item['unidad']}")
                    print(f"    Categoría: {item.get('categoria', '')}")
                    # Mostrar 2 municipios de ejemplo
                    precios = item.get("precios", {})
                    ejemplo = list(precios.items())[:2]
                    for m_name, val in ejemplo:
                        print(f"    {m_name}: ${val:,.0f}")
                    print()

        except Exception as e:
            print(f"\n❌ Error durante el procesamiento: {e}")
            raise


def main():
    """Función principal."""
    parser = ICCUParser()
    parser.run()


if __name__ == "__main__":
    main()
