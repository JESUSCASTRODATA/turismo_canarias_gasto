# ==============================================================
# 06b_debug_cagr_input.py  (v1.0)
# JESUSCASTRODATA · Debug input CAGR por país
# --------------------------------------------------------------
# Objetivo:
#   - Inspeccionar data/processed/gasto_real_pais_anual_2016_2024.csv
#   - Detectar la columna de gasto real.
#   - Resumir por país: nº años, nº años con gasto > 0, min/max, rango años.
#   - Exportar resumen a output/tables/debug_q3_gasto_real_pais_anual_summary.csv
# ==============================================================

from pathlib import Path
import sys, io
import pandas as pd

# Asegurar UTF-8 en Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

IN = Path("data/processed/gasto_real_pais_anual_2016_2024.csv")
OUT = Path("output/tables/debug_q3_gasto_real_pais_anual_summary.csv")

def main():
    if not IN.exists():
        print(f"❌ No se encontró el archivo: {IN}")
        sys.exit(1)

    print(f"📥 Leyendo {IN} …")
    df = pd.read_csv(IN)

    print("\n📌 Columnas del dataset:")
    for col in df.columns:
        print(f"  - {col} (dtype={df[col].dtype})")

    # --------- Detectar columnas clave ---------
    # año
    col_ano = None
    for cand in ["ano", "year", "anio", "Año", "YEAR"]:
        if cand in df.columns:
            col_ano = cand
            break
    if col_ano is None:
        raise ValueError("No se encontró una columna de año (ano/year/anio).")

    # país
    col_pais = None
    for cand in ["pais", "País", "PAIS", "pais_residencia", "lugar_residencia"]:
        if cand in df.columns:
            col_pais = cand
            break
    if col_pais is None:
        # heurística: coge la primera columna de tipo 'object' que no sea notas
        obj_cols = [c for c in df.columns if df[c].dtype == "object"]
        if obj_cols:
            col_pais = obj_cols[0]
            print(f"ℹ️ No se encontró 'pais', usando '{col_pais}' como proxy de país.")
        else:
            raise ValueError("No se encontró ninguna columna de país (pais / lugar_residencia / etc.).")

    # columna de gasto real
    candidatos_valor = [
        c for c in df.columns
        if any(key in c.lower() for key in ["gasto", "real", "importe", "eur"])
        and df[c].dtype != "object"
    ]
    if not candidatos_valor:
        # fallback: última columna numérica
        num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        if not num_cols:
            raise ValueError("No se encontró ninguna columna numérica de gasto.")
        col_valor = num_cols[-1]
        print(f"ℹ️ Usando columna numérica por defecto: {col_valor}")
    else:
        col_valor = candidatos_valor[0]
        print(f"✅ Columna de gasto detectada: {col_valor}")

    # --------- Vista rápida de las primeras filas ---------
    print("\n👀 Head completo (primeras 10 filas):")
    print(df.head(10))

    # --------- Resumen por país ---------
    def count_pos(x):
        return (x > 0).sum()

    resumen = (
        df
        .groupby(col_pais, as_index=False)
        .agg(
            n_obs       =(col_valor, "size"),
            n_years     =(col_ano,  "nunique"),
            n_pos       =(col_valor, count_pos),
            first_year  =(col_ano,  "min"),
            last_year   =(col_ano,  "max"),
            min_val     =(col_valor, "min"),
            max_val     =(col_valor, "max"),
        )
        .sort_values(["n_pos", "n_years", "max_val"], ascending=[False, False, False])
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    resumen.to_csv(OUT, index=False)
    print(f"\n💾 Resumen por país guardado en: {OUT}")

    print("\n📊 Top 15 países por nº de años con gasto > 0:")
    print(resumen.head(15))

    # --------- Enfoque en los países que te interesan ---------
    foco = ["Alemania", "Francia", "Italia", "Países Nórdicos", "Reino Unido"]
    mask_foco = resumen[col_pais].isin(foco)
    if mask_foco.any():
        print("\n🔍 Resumen países foco (Alemania, Francia, Italia, Países Nórdicos, Reino Unido):")
        print(resumen[mask_foco])
    else:
        print("\nℹ️ Ninguno de los países foco aparece con ese nombre exacto. Revisa el CSV de resumen.")

if __name__ == "__main__":
    main()
