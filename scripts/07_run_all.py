# ==============================================================
# 07_run_all.py
# JESUSCASTRODATA · Pipeline Turismo Canarias 2016–2024
# --------------------------------------------------------------
# Ejecuta el flujo PRODUCTIVO en orden lógico:
#   1) Limpieza y construcción de series (EGATUR, ISTAC, IPC)
#   2) Deflactación y figuras técnicas
#   3) Series anuales por país (turistas + gasto real)
#   4) Figuras y tablas Q1–Q4
#
# Nota:
#   Los scripts 00_* y 01_* son herramientas manuales y se
#   ejecutan aparte, porque requieren rutas como argumento.
#
# Uso:
#   python 07_run_all.py
# ==============================================================

import subprocess
from pathlib import Path
import sys

# *** Scripts del flujo principal (orden lógico) ***
SCRIPTS_PIPELINE = [

    # --- BLOQUE 1 · Limpieza y construcción de bases ---
    "02_limpieza_egatur_canarias_mensual.py",
    "02b_build_gasto_pais_anual.py",
    "02c_build_turistas_pais_anual_grouped.py",
    "03_limpieza_istac_turistas_canarias.py",
    "04_limpieza_ipc_canarias.py",
    "04b_sensibilidad_empalme.py",

    # --- BLOQUE 2 · Deflactar y figuras técnicas ---
    "05_deflactar_gasto_real.py",
    "05c_figuras_gasto_avanzadas.py",
    "05c_gasto_real_pais_anual.py",

    # --- BLOQUE 3 · Series anuales por país ---
    # (Turistas; NO incluimos 06_build_gasto_real_pais_anual.py para evitar sobrescrituras)
    "06_build_turistas_pais_anual.py",

    # --- BLOQUE 4 · Figuras y tablas Q1–Q4 ---
    "06_figuras_preguntas_clave.py",
    "06b_debug_cagr_input.py",
    "06c_tabla_resumen_indicadores.py",
]

ROOT = Path(__file__).resolve().parent
SCRIPT_DIR = ROOT
PEARL_LINE = "────────────────────────────────────────────"


def run(script: str) -> None:
    print(f"\n\n{PEARL_LINE}")
    print(f"▶ Ejecutando: {script}")
    print(f"{PEARL_LINE}\n")

    script_path = SCRIPT_DIR / script

    if not script_path.exists():
        print(f"❌ ERROR: no se encuentra el script {script_path}")
        sys.exit(1)

    try:
        subprocess.run([sys.executable, str(script_path)], check=True)
        print(f"✅ OK → {script}")
    except subprocess.CalledProcessError:
        print(f"❌ ERROR en {script}")
        sys.exit(1)


def main() -> None:
    print("\n")
    print("===========================================================")
    print("   JESUSCASTRODATA · Pipeline Turismo Canarias 2016–2024")
    print("===========================================================\n")

    for script in SCRIPTS_PIPELINE:
        run(script)

    print("\n🎉 Pipeline completado sin errores.")
    print("📁 Figuras → output/figures/")
    print("📁 Tablas  → output/tables/")
    print("===========================================================\n")


if __name__ == "__main__":
    main()
