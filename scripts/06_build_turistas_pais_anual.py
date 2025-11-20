# ==============================================================
# 06_build_turistas_pais_anual.py  (v1.3)
# JESUSCASTRODATA · ISTAC → turistas por país (Canarias, anual)
#
# Entradas:
#   data/raw/istac_turistas_canarias_pais_2000_2024.tsv
#
# Salida principal:
#   data/processed/turistas_pais_anual_2016_2024.csv
#
# Columnas salida:
#   - anio      (int)
#   - pais      (str, lugar de residencia)
#   - turistas  (float, nº de turistas, NIVEL)
#
# Reglas clave:
#   - Solo TERRITORIO que contiene "Canarias".
#   - SOLO MEDIDAS == "Turistas" (nivel):
#       * Se excluyen explícitamente:
#           "Turistas. Variación anual"
#           "Turistas. Variación interperiódica"
#           "Turistas. Tasa de variación anual"
#           "Turistas. Tasa de variación interperiódica"
#   - Si existe "Turistas principales" en TIPO_VIAJERO, se prioriza.
#   - Valores "no disponibles" → 0.
#   - Si en 2020-04/05/06 quedan NaN → 0 (cierre COVID).
#   - Cualquier total anual < 0 se loguea y se fuerza a 0.
# ==============================================================

from pathlib import Path
import argparse
import pandas as pd

RAW_DEFAULT = Path("data/raw/istac_turistas_canarias_pais_2000_2024.tsv")
OUT_DEFAULT = Path("data/processed/turistas_pais_anual_2016_2024.csv")
NEG_LOG     = Path("output/tables/istac_turistas_pais_negativos_anual.csv")
QA_MEDIDAS  = Path("output/tables/istac_turistas_medidas_resumen.csv")

OUT_DEFAULT.parent.mkdir(parents=True, exist_ok=True)
NEG_LOG.parent.mkdir(parents=True, exist_ok=True)
QA_MEDIDAS.parent.mkdir(parents=True, exist_ok=True)


def pick(cols, candidates, contexto):
    """Devuelve la primera columna cuyo nombre (lower) contenga alguno de los candidates."""
    for c in cols:
        cl = c.lower()
        for cand in candidates:
            if cand in cl:
                return c
    raise SystemExit(
        f"❌ No se encontró ninguna columna {candidates} para {contexto}. "
        f"Columnas disponibles: {cols}"
    )


def main():
    ap = argparse.ArgumentParser(
        description="Construye turistas anuales por país (Canarias) a partir de ISTAC"
    )
    ap.add_argument("--raw", default=str(RAW_DEFAULT),
                    help="TSV bruto ISTAC turistas por país")
    ap.add_argument("--out", default=str(OUT_DEFAULT),
                    help="CSV de salida turistas_pais_anual_2016_2024.csv")
    args = ap.parse_args()

    raw_path = Path(args.raw)
    out_path = Path(args.out)

    if not raw_path.exists():
        raise SystemExit(f"❌ No existe el fichero RAW: {raw_path}")

    # ---- Lectura TSV ----
    df = pd.read_csv(raw_path, sep="\t", encoding="utf-8", engine="python")
    cols = df.columns.tolist()

    col_time  = pick(cols, ["time_period", "periodo"], "TIME_PERIOD")
    col_tipo  = pick(cols, ["tipo_viajero", "tipo viajero"], "TIPO_VIAJERO")
    col_pais  = pick(cols, ["lugar_residencia", "lugar residencia", "pais"], "LUGAR_RESIDENCIA")
    col_terr  = pick(cols, ["territorio"], "TERRITORIO")
    col_med   = pick(cols, ["medidas", "medida"], "MEDIDAS")
    col_value = pick(cols, ["obs_value", "valor"], "OBS_VALUE")

    print("============================================================")
    print("📥 CARGA ISTAC TURISTAS POR PAÍS")
    print("------------------------------------------------------------")
    print(f"Archivo: {raw_path}")
    print(f"Filas totales: {len(df)}")
    print("Columnas detectadas:", cols)

    # ---- Filtros básicos: Canarias ----
    df = df[df[col_terr].astype(str).str.contains("canarias", case=False, na=False)].copy()

    # ---- QA MEDIDAS ANTES DE FILTRAR ----
    df_medidas = (
        df.assign(_medidas_norm=df[col_med].astype(str).str.strip())
          .groupby("_medidas_norm")
          .size()
          .reset_index(name="n")
          .sort_values("n", ascending=False)
    )
    df_medidas.to_csv(QA_MEDIDAS, index=False, encoding="utf-8-sig")
    print("\n📊 Resumen de MEDIDAS guardado en:", QA_MEDIDAS)

    # ---- Solo MEDIDAS == "Turistas" (nivel) ----
    medidas_norm = df[col_med].astype(str).str.strip().str.lower()
    mask_nivel = medidas_norm.eq("turistas")  # EXACTO
    if not mask_nivel.any():
        raise SystemExit("❌ No hay filas con MEDIDAS == 'Turistas' (nivel). Revisa el TSV.")

    df = df[mask_nivel].copy()
    print(f"Filas tras filtrar MEDIDAS == 'Turistas': {len(df)}")

    # ---- Preferir "Turistas principales" si existe ----
    tipos_norm = df[col_tipo].astype(str).str.lower()
    mask_principales = tipos_norm.str.contains("turistas principales", na=False)
    if mask_principales.any():
        df = df[mask_principales].copy()
        print(f"Filas tras filtrar TIPO_VIAJERO = 'Turistas principales': {len(df)}")
    else:
        print("⚠️ No hay 'Turistas principales'; se usan todos los tipos de viajero presentes.")

    # ---- Año y valor bruto ----
    df[col_time] = df[col_time].astype(str)
    # TIME_PERIOD suele ser 2016M01 o 'Jan-16' → extraemos año con 4 dígitos
    df["anio"] = df[col_time].str.extract(r"(\d{4})").astype(int)

    # Sustituir valores no disponibles por 0
    df[col_value] = df[col_value].replace({
        "Valor no disponible; el dato no existe": 0,
        "Valor no disponible": 0,
        "No desglosable": 0,
        "": 0,
        ".": 0,
        "..": 0
    })

    df["turistas"] = pd.to_numeric(df[col_value], errors="coerce")
    df["pais"] = df[col_pais].astype(str).str.strip()

    # Si en 2020-04/05/06 queda algún NaN en turistas → poner 0 (cierre COVID)
    mask_covid_nan = (
        (df["anio"] == 2020)
        & df[col_time].str.contains(r"(2020[-/]?0[4-6])|(Apr-20|May-20|Jun-20)", regex=True, case=False)
        & df["turistas"].isna()
    )
    if mask_covid_nan.any():
        n_covid_fix = mask_covid_nan.sum()
        print(f"🔧 NaN en 2020-04/05/06 convertidos a 0 (COVID): {n_covid_fix} filas")
        df.loc[mask_covid_nan, "turistas"] = 0

    # Eliminamos filas sin país/año; turistas NaN restantes se ponen a 0
    df = df.dropna(subset=["anio", "pais"])
    n_nan_restantes = df["turistas"].isna().sum()
    if n_nan_restantes > 0:
        print(f"🔧 {n_nan_restantes} NaN adicionales en turistas → 0")
        df["turistas"] = df["turistas"].fillna(0)
    else:
        df["turistas"] = df["turistas"].fillna(0)

    # ---- Agregación anual por país (nivel) ----
    out = (
        df.groupby(["anio", "pais"], as_index=False)["turistas"]
          .sum()
          .sort_values(["anio", "turistas"], ascending=[True, False])
    )

    # Recorte 2016–2024 (evita 2025+)
    out = out[(out["anio"] >= 2016) & (out["anio"] <= 2024)].copy()

    # ---- QA rápido ----
    print("============================================================")
    print("📊 QA RÁPIDO TURISTAS POR PAÍS (ANUAL, NIVEL)")
    print("------------------------------------------------------------")
    if out.empty:
        raise SystemExit("❌ Tabla de salida vacía tras el recorte 2016–2024.")

    years = sorted(out["anio"].unique())
    print("Años detectados:", years)
    print("Nº países distintos:", out["pais"].nunique())

    # Valores negativos
    neg = out[out["turistas"] < 0].copy()
    if not neg.empty:
        print("\n⚠️ VALORES NEGATIVOS en turistas (se forzarán a 0 en la salida):")
        print(neg.to_string(index=False))
        neg.to_csv(NEG_LOG, index=False, encoding="utf-8-sig")
        print(f"   🧾 Detalle guardado en → {NEG_LOG}")
        out.loc[out["turistas"] < 0, "turistas"] = 0
    else:
        print("\n✅ Sin valores negativos en turistas.")

    print("\nEjemplo de tabla agregada (primeras 15 filas):")
    print(out.head(15).to_string(index=False))

    # ---- Escritura robusta ----
    try:
        out.to_csv(out_path, index=False, encoding="utf-8-sig")
        print("\n✅ Turistas anuales por país (NIVEL) guardado correctamente.")
        print(f"   Ruta: {out_path}")
        print(f"   n filas: {len(out)}  | años: {out['anio'].min()}–{out['anio'].max()}")
    except PermissionError:
        backup_path = out_path.with_name(out_path.stem + "_backup.csv")
        out.to_csv(backup_path, index=False, encoding="utf-8-sig")
        print("\n❌ PermissionError al escribir en la ruta principal:")
        print(f"   {out_path}")
        print("   Probablemente está abierto en Excel o bloqueado por otro proceso.")
        print(f"   👉 He guardado una copia como: {backup_path}")
        print("   Cierra el archivo bloqueado y vuelve a ejecutar el script si quieres sobrescribir el original.")


if __name__ == "__main__":
    main()
