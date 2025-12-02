"""
Script para parsear CIO_2023.xls y convertirlo a JSON
Extrae insumos y precios unitarios del Excel de CIO
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict


class CIOParser:
    """Parser para archivos Excel de CIO (Cámara Colombiana de la Construcción)"""
    
    def __init__(self, input_file: str = "data/raw/CIO_2023.xls"):
        self.input_file = Path(input_file)
        self.output_file = Path("data/processed/cio_2023.json")
        
    def validate_input(self) -> None:
        """Valida que el archivo de entrada exista"""
        if not self.input_file.exists():
            raise FileNotFoundError(
                f"❌ Archivo no encontrado: {self.input_file}\n"
                f"👉 Coloca el archivo CIO_2023.xls en data/raw/"
            )
        print(f"✅ Archivo encontrado: {self.input_file}")
    
    def parse(self) -> List[Dict]:
        """
        Parsea el Excel de CIO y extrae los datos
        
        Returns:
            Lista de diccionarios con los insumos
        """
        print(f"📖 Leyendo {self.input_file}...")

        # IMPORTANTE: el encabezado real está en la fila 2 → header=1
        df = pd.read_excel(
            self.input_file,
            sheet_name=0,
            header=1           # 👈 ESTA ES LA CLAVE DEL FIX
        )
        
        print(f"📊 Filas encontradas: {len(df)}")
        print(f"📋 Columnas detectadas: {list(df.columns)}\n")
        
        items = []
        
        for idx, row in df.iterrows():
            try:
                codigo = (
                    row.get("Código")
                    or row.get("CODIGO")
                    or row.get("Item")
                )

                descripcion = (
                    row.get("Descripción")
                    or row.get("DESCRIPCION")
                    or row.get("Descripcion")    # 👈 columna REAL de tu archivo
                )

                unidad = (
                    row.get("Unidad")
                    or row.get("UNIDAD")
                    or "UN"
                )

                precio_unitario = (
                    row.get("Precio Unitario")      # 👈 principal en tu archivo
                    or row.get("Precio")
                    or row.get("PRECIO")
                    or row.get("Valor Base Unitario")
                    or 0
                )

                categoria = (
                    row.get("Categoría")
                    or row.get("CATEGORIA")
                    or row.get("Grupo")             # 👈 columna REAL de tu archivo
                    or "GENERAL"
                )

                # Construcción del registro
                item = {
                    "codigo": str(codigo or "").strip(),
                    "descripcion": str(descripcion or "").strip(),
                    "unidad": str(unidad or "UN").strip().upper(),
                    "precio_unitario": float(precio_unitario or 0),
                    "categoria": str(categoria or "GENERAL").strip().upper(),
                    "tipo": "INSUMO",
                    "fuente": "CIO_2023",
                    "metadata": {
                        "fecha_vigencia": "2023-01-01",
                        "observaciones": str(row.get("Observaciones", "")).strip()
                    }
                }

                # Validación mínima
                if (
                    item["codigo"] 
                    and item["descripcion"] 
                    and item["precio_unitario"] > 0
                ):
                    items.append(item)
                else:
                    print(f"⚠️  Fila {idx + 2} omitida: datos incompletos")

            except Exception as e:
                print(f"❌ Error en fila {idx + 2}: {e}")
                continue
        
        print(f"\n✅ {len(items)} items extraídos exitosamente\n")
        return items
    
    def save(self, items: List[Dict]) -> None:
        """Guarda los items en formato JSON"""
        
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        
        output_data = {
            "fuente": "CIO_2023",
            "fecha_procesamiento": datetime.now().isoformat(),
            "total_items": len(items),
            "items": items
        }
        
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Datos guardados en: {self.output_file}")
        print(f"📊 Total de items: {len(items)}")
    
    def run(self) -> None:
        """Ejecuta el pipeline completo de parsing"""
        print("\n" + "="*70)
        print("🏗️  Parser CIO 2023 - Iniciando")
        print("="*70 + "\n")
        
        try:
            self.validate_input()
            items = self.parse()
            self.save(items)
            
            print("\n" + "="*70)
            print("✅ Procesamiento completado exitosamente")
            print("="*70 + "\n")
            
            if items:
                print("📋 Muestra de datos (primeros 3 items):\n")
                for item in items[:3]:
                    print(f"  • [{item['codigo']}] {item['descripcion']}")
                    print(f"    Precio: ${item['precio_unitario']:,.0f} / {item['unidad']}")
                    print(f"    Categoría: {item['categoria']}\n")
            
        except Exception as e:
            print(f"\n❌ Error durante el procesamiento: {e}")
            raise


def main():
    parser = CIOParser()
    parser.run()


if __name__ == "__main__":
    main()
