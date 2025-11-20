# ==============================================================
# 05b_deflactar_gasto_real_pais.py  (v1.0)
# JESUSCASTRODATA · Deflactor IPC para gasto turístico por país
# --------------------------------------------------------------
# Objetivo:
#   - Leer el gasto anual por país (millones € NOMINALES).
#   - Leer el IPC mensual de Canarias (base 2016=100).
#   - Construir un deflactor anual base 2019=100.
#   - Calcular gasto REAL por país en M€ constantes (base 2019).
#
# Entradas:
#   data/processed/gasto_real_pais_anual_2016_2024.csv
#       (salida de 02b_build_gasto_pais_anual.py; en realidad NOMINAL)
#       columnas: anio, pais, gasto_millones
#
#   data/processed/ipc_canarias_2016base_mensual_full.csv
#       columnas: periodo, indice_2016base
#
# Salidas:
#   data/processed/gasto_real_pais_deflactado_2016_2024.csv
#       columnas: anio, pais, gasto_millones, ipc_base2019,
#                 gasto_real_millones
#
#   output/tables/qa_gasto_real_pais_deflactado.json
#
# Uso:
#   (turismo) python scripts/05b_deflactar_gasto_real_pais.py
# ==============================================================

from pathlib import Path
from datetime import datetime
import json

import numpy as np
import pandas as pd

# ----------------- Parámetros generales -----------------

YEAR_MIN = 2016
YEAR_MAX = 2024
ANCHOR_YEAR = 2019   # año con IPC=100

ROOT = Path(__file__).resolve().parents[1]

GASTO_NOM = ROOT / "data/processed/gasto_real_pais_anual_2016_2024.csv"
IPC_MENS  = ROOT / "data/processed/ipc_canarias_2016base_mensual_full.csv"

OUT_REAL  = ROOT / "data/processed/gasto_real_pais_deflactado_2016_2024.csv"
OUT_QA    = ROOT / "output/tables/qa_gasto_real_pais_deflactado.json"

OUT_REAL.parent.mkdir(parents=True, exist_ok=True)
OUT_QA.parent.mkdir(parents=True, exist_ok=True)


# ----------------- Helpers -----------------


def detectar_columna(df: pd.DataFrame, posibles) -> str:
    """
    Devuelve el nombre de la primera columna existente en 'posibles'
    (caso-insensible). Lanza KeyError si no hay ninguna.
    """
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in posibles:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    raise KeyError(f"No se encontró ninguna de las columnas esperadas: {posibles}")


def detectar_columna_ipc(df: pd.DataFrame) -> str:
    """
    Detecta la columna de IPC en el DF mensual:
      1) 'indice_2016base' (caso actual)
      2) cualquier columna que contenga 'base2019'
      3) primera columna que empiece por 'ipc'
    """
    cols = df.columns.tolist()
    lower = [c.lower() for c in cols]

    if "indice_2016base" in lower:
        return cols[lower.index("indice_2016base")]

    cand_base2019 = [cols[i] for i, c in enumerate(lower) if "base2019" in c]
    if cand_base2019:
        return cand_base2019[0]

    cand_ipc = [cols[i] for i, c in enumerate(lower) if c.startswith("ipc")]
    if cand_ipc:
        return cand_ipc[0]

    raise SystemExit(
        "❌ No se encontró columna de IPC en el archivo mensual.\n"
        f"   Columnas disponibles: {cols}"
    )


# ----------------- Carga de datos -----------------


def cargar_gasto_nominal() -> pd.DataFrame:
    if not GASTO_NOM.exists():
        raise SystemExit(f"❌ No se encuentra el archivo de gasto nominal: {GASTO_NOM}")

    df = pd.read_csv(GASTO_NOM)

    col_anio = detectar_columna(df, ["anio", "year"])
    col_pais = detectar_columna(df, ["pais", "country"])
    col_gasto = detectar_columna(df, ["gasto_millones", "gasto_nominal_millones", "valor"])

    df = df[[col_anio, col_pais, col_gasto]].rename(
        columns={col_anio: "anio", col_pais: "pais", col_gasto: "gasto_millones"}
    )

    df["anio"] = df["anio"].astype(int)
    df["gasto_millones"] = df["gasto_millones"].astype(float)

    df = df[(df["anio"] >= YEAR_MIN) & (df["anio"] <= YEAR_MAX)].copy()

    return df


def cargar_ipc_anual() -> pd.DataFrame:
    if not IPC_MENS.exists():
        raise SystemExit(f"❌ No se encuentra el archivo IPC mensual: {IPC_MENS}")

    df = pd.read_csv(IPC_MENS)

    if "periodo" not in df.columns:
        raise SystemExit("❌ El IPC mensual no tiene columna 'periodo'.")

    col_ipc = detectar_columna_ipc(df)

    df["periodo"] = pd.to_datetime(df["periodo"], errors="coerce")
    df = df.dropna(subset=["periodo"]).copy()
    df["anio"] = df["periodo"].dt.year

    df = df[(df["anio"] >= YEAR_MIN) & (df["anio"] <= YEAR_MAX)].copy()

    ipc_anual = (
        df.groupby("anio", as_index=False)[col_ipc]
        .mean()
        .rename(columns={col_ipc: "ipc_2016base_media"})
    )

    if ANCHOR_YEAR not in ipc_anual["anio"].values:
        raise SystemExit(
            f"❌ El año ancla {ANCHOR_YEAR} no está disponible en IPC anual. "
            f"Años disponibles: {sorted(ipc_anual['anio'].unique().tolist())}"
        )

    anchor_val = float(
        ipc_anual.loc[ipc_anual["anio"] == ANCHOR_YEAR, "ipc_2016base_media"].iloc[0]
    )

    # IPC reescalado base 2019 = 100
    ipc_anual["ipc_base2019"] = ipc_anual["ipc_2016base_media"] / anchor_val * 100.0

    return ipc_anual, anchor_val


# ----------------- Proceso principal -----------------


def main():
    print("📥 Cargando gasto nominal anual por país…")
    gasto = cargar_gasto_nominal()

    print("📥 Cargando IPC mensual y construyendo IPC anual base 2019=100…")
    ipc_anual, anchor_val = cargar_ipc_anual()

    # Merge gasto + IPC
    df = gasto.merge(ipc_anual[["anio", "ipc_base2019"]], on="anio", how="left")

    if df["ipc_base2019"].isna().any():
        anios_missing = sorted(df.loc[df["ipc_base2019"].isna(), "anio"].unique().tolist())
        raise SystemExit(
            f"❌ Faltan valores de IPC para los años: {anios_missing}. "
            "Revisa el archivo IPC mensual."
        )

    # Deflactor y gasto real
    df["deflator"] = df["ipc_base2019"] / 100.0
    df["gasto_real_millones"] = df["gasto_millones"] / df["deflator"]

    # Orden y redondeos
    df = df.sort_values(["anio", "pais"]).reset_index(drop=True)
    df["ipc_base2019"] = df["ipc_base2019"].round(3)
    df["gasto_millones"] = df["gasto_millones"].round(2)
    df["gasto_real_millones"] = df["gasto_real_millones"].round(2)

    # Guardar salida principal
    df[["anio", "pais", "gasto_millones", "ipc_base2019", "gasto_real_millones"]].to_csv(
        OUT_REAL, index=False, encoding="utf-8-sig"
    )

    # QA básica
    qa = {
        "timestamp": datetime.now().isoformat(),
        "archivo_gasto_nominal": str(GASTO_NOM),
        "archivo_ipc_mensual": str(IPC_MENS),
        "year_min": int(df["anio"].min()),
        "year_max": int(df["anio"].max()),
        "anchor_year": int(ANCHOR_YEAR),
        "anchor_ipc_2016base_media": round(anchor_val, 6),
        "anios_ipc_disponibles": sorted(ipc_anual["anio"].unique().tolist()),
        "n_filas_salida": int(len(df)),
        "ipc_base2019_min": float(df["ipc_base2019"].min()),
        "ipc_base2019_max": float(df["ipc_base2019"].max()),
    }

    with open(OUT_QA, "w", encoding="utf-8") as fh:
        json.dump(qa, fh, ensure_ascii=False, indent=2)

    # Resumen consola
    print(f"\n✅ Gasto REAL por país guardado en:\n   - {OUT_REAL}")
    print(f"🧪 QA → {OUT_QA}")
    print(
        f"\nℹ️ Deflactor: IPC medio {ANCHOR_YEAR} = {anchor_val:.3f} "
        f"→ escala base 2019=100."
    )
    print("\nEjemplo de filas:")
    print(df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
