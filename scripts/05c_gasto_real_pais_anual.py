# ==============================================================
# 05c_gasto_real_pais_anual.py
# Jesús Castro · JESUSCASTRODATA
# --------------------------------------------------------------
# Objetivo
#   - Construir la serie ANUAL de gasto turístico REAL por país
#     a partir del fichero deflactado por país (nivel mensual o
#     desagregado).
#
# Entradas
#   data/processed/gasto_real_pais_deflactado_2016_2024.csv
#       Columnas esperadas (nombres flexibles):
#         - anio / year / periodo
#         - pais / country
#         - gasto_real_millones / gasto_millones / valor / gasto
#
# Salidas
#   data/processed/gasto_real_pais_anual_2016_2024.csv
#       Columnas:
#         - anio
#         - pais
#         - gasto_real_millones  (suma anual por país, en M€ reales)
#
# Uso
#   (turismo) python scripts/05c_gasto_real_pais_anual.py
#
# Notas
#   - Este script rellena el archivo anual que necesitan los
#     scripts de figuras (Q2) y otros análisis por país.
#   - No modifica ningún otro fichero.
# ==============================================================

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

SRC = ROOT / "data/processed/gasto_real_pais_deflactado_2016_2024.csv"
OUT = ROOT / "data/processed/gasto_real_pais_anual_2016_2024.csv"


def detectar_columna(df: pd.DataFrame, candidatos):
    """Devuelve el nombre real de la primera columna encontrada en 'candidatos'."""
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in candidatos:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    raise KeyError(f"No se encontró ninguna de las columnas esperadas: {candidatos}")


def main():
    if not SRC.exists():
        print(f"[ERROR] No se encontró el fichero fuente:\n  {SRC}")
        sys.exit(1)

    print(f"📥 Leyendo fichero deflactado por país:\n   {SRC}")
    df = pd.read_csv(SRC)

    if df.empty:
        print("[ERROR] El fichero de entrada está vacío; no se puede construir la serie anual.")
        sys.exit(1)

    # --------- Detección de columnas clave ---------
    try:
        col_anio = detectar_columna(df, ["anio", "year", "ano", "periodo"])
        col_pais = detectar_columna(df, ["pais", "country"])
        col_gasto = detectar_columna(
            df,
            ["gasto_real_millones", "gasto_millones", "valor", "gasto"],
        )
    except KeyError as exc:
        print(f"[ERROR] {exc}")
        print("       Revisa los nombres de las columnas en el CSV de entrada.")
        sys.exit(1)

    # Tipos básicos
    df[col_anio] = df[col_anio].astype(str).str.slice(0, 4)
    df[col_anio] = df[col_anio].astype(int)
    df[col_pais] = df[col_pais].astype(str).str.strip()
    df[col_gasto] = pd.to_numeric(df[col_gasto], errors="coerce")

    n_before = len(df)
    nan_gasto = df[col_gasto].isna().sum()
    if nan_gasto > 0:
        print(
            f"[WARN] Se encontraron {nan_gasto} filas con gasto NaN; "
            "se excluirán del agregado anual."
        )
        df = df.dropna(subset=[col_gasto])

    if df.empty:
        print("[ERROR] Tras eliminar NaN en gasto, no quedan filas válidas.")
        sys.exit(1)

    # --------- Agregación anual por país ---------
    print("📊 Agregando gasto REAL anual por país…")
    total_in = df[col_gasto].sum()

    df_anual = (
        df.groupby([col_anio, col_pais], as_index=False)[col_gasto]
        .sum()
        .rename(columns={col_anio: "anio", col_pais: "pais", col_gasto: "gasto_real_millones"})
    )

    df_anual = df_anual.sort_values(["anio", "pais"]).reset_index(drop=True)
    total_out = df_anual["gasto_real_millones"].sum()

    # --------- QA rápida ---------
    print("🔎 QA rápida del agregado anual")
    print(f"   Filas entrada:  {n_before}")
    print(f"   Filas salida:   {len(df_anual)} (anio × pais)")
    print(f"   Años cubiertos: {df_anual['anio'].min()}–{df_anual['anio'].max()}")
    print(
        f"   Suma gasto IN : {total_in:,.2f}  | "
        f"Suma gasto OUT: {total_out:,.2f}"
    )

    # Guardar salida
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df_anual.to_csv(OUT, index=False, encoding="utf-8")
    print(f"💾 Serie anual por país guardada en:\n   {OUT}")
    print("   Vista previa:")
    print(df_anual.head())


if __name__ == "__main__":
    main()
