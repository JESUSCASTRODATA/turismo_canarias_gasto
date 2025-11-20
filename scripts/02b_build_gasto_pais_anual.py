# ==============================================================
# 02b_build_gasto_pais_anual.py  (v1.1)
# JESUSCASTRODATA · EGATUR CCAA+país → gasto anual por país (Canarias)
#
# Entrada:
#   data/raw/egatur_ccaa_pais_2016_2024.csv  (INE · EGATUR)
#
# Salida:
#   data/processed/gasto_real_pais_anual_2016_2024.csv
#   Columnas: anio, pais, gasto_millones
#
# NOTA IMPORTANTE DE UNIDADES:
#   - Aquí "gasto_millones" son millones de euros CORRIENTES (NOMINALES).
#   - El nombre del fichero incluye "real" por compatibilidad histórica,
#     pero el DEFLACTOR IPC se aplicará en un paso posterior.
#
# NOTA SOBRE PAÍSES:
#   - Filtra solo: Canarias, "Dato base", "Gasto total".
#   - Se queda con países clave: Alemania, Francia, Italia,
#     Países Nórdicos, Reino Unido.
#   - Se EXCLUYE explícitamente la fila "Total" para no duplicar el total
#     de Canarias como si fuera un país emisor.
# ==============================================================

from pathlib import Path
import pandas as pd
import re
import unicodedata

RAW = Path("data/raw/egatur_ccaa_pais_2016_2024.csv")
OUT = Path("data/processed/gasto_real_pais_anual_2016_2024.csv")
OUT.parent.mkdir(parents=True, exist_ok=True)

# Solo países emisores reales (sin "Total")
PAISES_CLAVE = [
    "Alemania",
    "Francia",
    "Italia",
    "Países Nórdicos",
    "Reino Unido",
]

def strip_accents(s: str) -> str:
    if s is None:
        return ""
    s = str(s)
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )

def normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
    def norm(c):
        c = strip_accents(c).lower().strip()
        c = re.sub(r"\s+", "_", c)
        return c
    return df.rename(columns=norm)

def to_float_ine(x):
    """
    Convierte '126.143,22' → 126143.22
    """
    s = str(x).strip()
    if s == "" or s == "..":
        return pd.NA
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except Exception:
        return pd.NA

def main():
    if not RAW.exists():
        raise SystemExit(f"❌ No se encuentra el archivo RAW: {RAW}")

    # ----- Leer y normalizar columnas -----
    df = pd.read_csv(RAW, sep=";", encoding="utf-8-sig", engine="python")
    df = normalize_cols(df)

    # Identificar columnas clave (basado en estructura EGATUR CCAA+país)
    col_pais   = [c for c in df.columns if "pais" in c][0]             # país_de_residencia
    col_geo    = [c for c in df.columns if "total_nacional" in c or "ccaa" in c][0]
    col_tipo   = [c for c in df.columns if "tipo_de_dato" in c or "tipo_de_dat" in c or "tipo" in c][0]
    col_var    = [c for c in df.columns if "gastos_y" in c or "gastos" in c][0]
    col_period = "periodo"
    col_total  = "total"

    # ----- Filtros: Canarias + Dato base + Gasto total -----
    geo_n = df[col_geo].astype(str).map(strip_accents).str.lower()
    tipo_n = df[col_tipo].astype(str).map(strip_accents).str.lower()
    var_n  = df[col_var].astype(str).map(strip_accents).str.lower()

    mask_canarias = geo_n.str.contains("canarias", na=False)
    mask_datobase = tipo_n.str.contains("dato base", na=False)
    mask_gastotot = var_n.str.contains("gasto total", na=False)

    df_f = df[mask_canarias & mask_datobase & mask_gastotot].copy()

    if df_f.empty:
        raise SystemExit("❌ Tras filtrar Canarias + Dato base + Gasto total no quedan filas. Revisa nombres de columnas/filtros.")

    # ----- Año (periodo anual) -----
    df_f["anio"] = pd.to_numeric(df_f[col_period], errors="coerce")
    df_f = df_f[df_f["anio"].between(2016, 2024, inclusive="both")]

    # ----- Gasto en millones (nominales) -----
    df_f["gasto_millones"] = df_f[col_total].apply(to_float_ine)

    # ----- País -----
    df_f["pais"] = df_f[col_pais].astype(str).str.strip()

    # EXCLUIR explícitamente "Total" aunque no esté en PAISES_CLAVE
    df_f = df_f[df_f["pais"] != "Total"].copy()

    # Filtrar países clave reales (Alemania, Francia, Italia, Nórdicos, UK)
    df_f = df_f[df_f["pais"].isin(PAISES_CLAVE)].copy()

    if df_f.empty:
        raise SystemExit("❌ No hay filas para los países clave definidos. Revisa nombres exactos de países en el CSV.")

    # ----- Agregar (por si hubiera más de un registro por año-país) -----
    out = (
        df_f.groupby(["anio", "pais"], as_index=False)["gasto_millones"]
        .sum()
        .sort_values(["anio", "pais"])
    )

    # ----- Guardar -----
    out.to_csv(OUT, index=False, encoding="utf-8-sig")

    # ----- Resumen consola -----
    print("\n✅ Archivo generado:", OUT)
    print(f"   Filas: {len(out)}")
    print("   Años:", int(out['anio'].min()), "→", int(out['anio'].max()))
    print("   Países:", ", ".join(sorted(out['pais'].unique())))
    print("\nEjemplo de datos:\n", out.head(12).to_string(index=False))

if __name__ == "__main__":
    main()
