#!/usr/bin/env python
"""
main.py (CLI avanzado)
Proyecto: Evolución del Gasto Turístico en Canarias (2016–2024)
Autor: Jesús Castro · JESUSCASTRODATA

Punto de entrada amigable para ejecutar el pipeline del proyecto.

Opciones principales:
  1) Ejecutar pipeline completo (07_run_all.py)
  2) Solo ETL / datos base (limpieza + deflactación)
  3) Solo figuras y tablas clave
  4) Solo diagnósticos / QA / sensibilidad
  0) Salir

Uso recomendado:
  python scripts/main.py

Requisitos:
  - Estar en la raíz del proyecto (D:/turismo_canarias_gasto)
  - Entorno "turismo" activado o requirements instalados
"""

from __future__ import annotations

import sys
import subprocess
from pathlib import Path
from typing import List, Optional

# ------------------------- Rutas base -------------------------
# Este main.py está pensado para vivir en scripts/main.py
CURRENT_FILE = Path(__file__).resolve()
SCRIPTS_DIR = CURRENT_FILE.parent
REPO_ROOT = SCRIPTS_DIR.parent


def run_script(script_name: str, extra_args: Optional[List[str]] = None) -> int:
    """Ejecuta un script de la carpeta scripts/ con el mismo intérprete de Python.

    Devuelve el código de salida del proceso hijo.
    """
    script_path = SCRIPTS_DIR / script_name
    if not script_path.exists():
        print(f"[ERROR] No se encontró el script: {script_path}")
        return 1

    cmd = [sys.executable, str(script_path)]
    if extra_args:
        cmd.extend(extra_args)

    print(f"\n▶ Ejecutando: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    if result.returncode == 0:
        print(f"✔ Ok: {script_name}\n")
    else:
        print(f"✖ Error ({result.returncode}) en: {script_name}\n")
    return result.returncode


# ------------------------- Flujos de alto nivel -------------------------

def pipeline_completo() -> None:
    """Ejecuta el pipeline completo usando 07_run_all.py.

    Si en el futuro 07_run_all.py evoluciona, solo hay que mantenerlo ahí;
    este main seguirá siendo la interfaz de usuario.
    """
    print("\n🚀 Ejecutando pipeline completo (07_run_all.py)...")
    rc = run_script("07_run_all.py")
    if rc == 0:
        print("🎉 Pipeline completo ejecutado correctamente.")
    else:
        print("⚠️ El pipeline completo terminó con errores.")


def solo_etl_y_deflactacion() -> None:
    """Ejecuta únicamente la parte de ETL / datos base.

    Orden recomendado (alineado con 07_run_all.py):
      - 02_limpieza_egatur_canarias_mensual.py
      - 02b_build_gasto_pais_anual.py
      - 02c_build_turistas_pais_anual_grouped.py
      - 03_limpieza_istac_turistas_canarias.py
      - 04_limpieza_ipc_canarias.py
      - 05_deflactar_gasto_real.py
      - 06_build_turistas_pais_anual.py
    """
    print("\n📦 Ejecutando SOLO ETL + deflactación (datos base)...")

    order = [
        "02_limpieza_egatur_canarias_mensual.py",
        "02b_build_gasto_pais_anual.py",
        "02c_build_turistas_pais_anual_grouped.py",
        "03_limpieza_istac_turistas_canarias.py",
        "04_limpieza_ipc_canarias.py",
        "05_deflactar_gasto_real.py",
        "06_build_turistas_pais_anual.py",
    ]

    for script in order:
        rc = run_script(script)
        if rc != 0:
            print("⚠️ Se detiene el flujo ETL por error.")
            break
    else:
        print("✅ ETL + deflactación completados.")


def solo_figuras_y_tablas() -> None:
    """Genera únicamente figuras y tablas a partir de datos ya procesados.

    Scripts clave:
      - 05c_figuras_gasto_avanzadas.py
      - 06_figuras_preguntas_clave.py
    """
    print("\n📈 Ejecutando SOLO generación de figuras y tablas...")

    order = [
        "05c_figuras_gasto_avanzadas.py",
        "06_figuras_preguntas_clave.py",
    ]

    for script in order:
        rc = run_script(script)
        if rc != 0:
            print("⚠️ Se detiene el flujo de figuras por error.")
            break
    else:
        print("✅ Figuras y tablas generadas correctamente.")


def solo_diagnosticos_y_qa() -> None:
    """Ejecuta scripts de diagnóstico / QA / sensibilidad automáticos.

    Scripts incluidos:
      - 04b_sensibilidad_empalme.py
      - 06b_debug_cagr_input.py

    Nota:
      * 01_diagnostico_archivos.py  → requiere filepath (uso manual)
      * 01b_diagnostico_lote.py     → requiere carpeta (uso manual)
    """
    print("\n🔍 Ejecutando SOLO diagnósticos y QA...")

    order = [
        "04b_sensibilidad_empalme.py",
        "06b_debug_cagr_input.py",
    ]

    for script in order:
        rc = run_script(script)
        if rc != 0:
            print("⚠️ Se detiene el flujo de QA por error.")
            break
    else:
        print("✅ Diagnósticos y QA ejecutados.")


# ------------------------- Menú CLI -------------------------

def mostrar_menu() -> None:
    print("""
============================================================
  Proyecto: Evolución del Gasto Turístico en Canarias (2016–2024)
  Autor: Jesús Castro · JESUSCASTRODATA
============================================================
Seleccione una opción:

  1) Ejecutar pipeline completo (07_run_all.py)
  2) Solo ETL / datos base (limpieza + deflactación)
  3) Solo figuras y tablas clave
  4) Solo diagnósticos / QA / sensibilidad
  0) Salir
""")


def main() -> None:
    # Modo no interactivo: python main.py full | etl | figs | qa
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        if mode in {"1", "full", "all"}:
            pipeline_completo()
        elif mode in {"2", "etl"}:
            solo_etl_y_deflactacion()
        elif mode in {"3", "figs", "figuras"}:
            solo_figuras_y_tablas()
        elif mode in {"4", "qa", "diag", "diagnostico"}:
            solo_diagnosticos_y_qa()
        else:
            print(f"[ERROR] Modo no reconocido: {mode}")
            mostrar_menu()
        return

    # Modo interactivo
    while True:
        mostrar_menu()
        opcion = input("Opción: ").strip()

        if opcion == "1":
            pipeline_completo()
        elif opcion == "2":
            solo_etl_y_deflactacion()
        elif opcion == "3":
            solo_figuras_y_tablas()
        elif opcion == "4":
            solo_diagnosticos_y_qa()
        elif opcion == "0":
            print("Saliendo. Hasta luego.")
            break
        else:
            print("Opción no válida. Intente de nuevo.\n")


if __name__ == "__main__":
    main()
