# ==============================================================
# Script: 01d_debug_ipc_base2021.py  (v1.0)
# Autor : Jesús Castro · JESUSCASTRODATA
# Objetivo:
#   - Diagnosticar por qué la serie IPC base 2021 (SDMX/TSV) queda vacía
#     tras el filtrado.
#   - Inspeccionar columnas clave (TERRITORIO, MEDIDAS, ECOICOP, TIME_PERIOD,
#     OBS_VALUE), sus valores únicos y el efecto de cada etapa de filtrado.
# Entradas:
#   - Archivo TSV/CSV SDMX con IPC base 2021 (argumento --file).
# Salidas:
#   - Diagnóstico detallado en consola (etapas de filtrado, muestras de etiquetas).
#   - (Opcional) JSON estructurado con summary si se implementa --save-json.
# Uso:
#   python scripts/01d_debug_ipc_base2021.py --file "D:/.../ipc_base_2021_2022_2023_canarias.tsv" \
#       [--ecoicop "total"] [--medida "indice"] [--max-uniques 25] \
#       [--save-json output/tables/ipc_debug_base2021.json]
# ==============================================================

from pathlib import Path
import pandas as pd
import re, json, argparse, unicodedata, sys

# ---------------- Utils ----------------
def strip_accents(s: str) -> str:
    if s is None: return ""
    s = str(s)
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def read_any(path: Path) -> pd.DataFrame:
    """Lee TSV/CSV intentando separadores comunes (tab, ;, ,)."""
    last_exc = None
    for sep in ["\t", ";", ","]:
        try:
            df = pd.read_csv(path, sep=sep, encoding="utf-8-sig", engine="python")
            if df.shape[1] > 1:
                print(f"[INFO] Separador detectado: {repr(sep)} | columnas={df.shape[1]}")
                return df
        except Exception as e:
            last_exc = e
            continue
    raise SystemExit(f"❌ No se pudo leer {path}: {last_exc}")

def normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
    def norm(c):
        c2 = strip_accents(c).lower().strip()
        c2 = re.sub(r"\s+", "_", c2)
        return c2
    return df.rename(columns=norm)

def to_float_sdmx(x):
    """Convierte OBS_VALUE tolerando coma decimal."""
    try:
        return float(str(x).replace(",", "."))
    except:
        return pd.NA

def parse_periodo_generic(s):
    """
    Parser robusto de periodos:
    - 2016M01, 2016-01, 2016/01
    - Ene-21, Dic/2021, Sep-25, Aug-25…
    - Normaliza guiones unicode y años de 2 dígitos → 2000+
    """
    s = str(s).strip()
    # Normaliza guiones raros y espacios duros
    s = (s.replace("\u2013", "-").replace("\u2014", "-")
           .replace("\u2212", "-").replace("\u2011", "-")
           .replace("\u00A0", " ").replace("  ", " "))

    # 2016M01
    m1 = re.match(r"^(\d{4})[Mm](\d{2})$", s)
    if m1:
        return pd.Timestamp(int(m1.group(1)), int(m1.group(2)), 1)

    # 2016-01 o 2016/01
    m2 = re.match(r"^(\d{4})[-/](\d{2})$", s)
    if m2:
        return pd.Timestamp(int(m2.group(1)), int(m2.group(2)), 1)

    # Ene-21, Dic/2021, Sep-25, Aug-25...
    m3 = re.match(r"^([A-Za-z]{3})[-/](\d{2,4})$", s)
    if m3:
        mon = strip_accents(m3.group(1).lower())[:3]
        map_es = {"ene":1,"feb":2,"mar":3,"abr":4,"may":5,"jun":6,"jul":7,"ago":8,"sep":9,"oct":10,"nov":11,"dic":12}
        map_en = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}
        mm = map_es.get(mon) or map_en.get(mon)
        if mm:
            yy = int(m3.group(2))
            if yy < 100:  # 25 -> 2025
                yy += 2000
            return pd.Timestamp(yy, mm, 1)

    return pd.NaT

def grp_norm_head(s, maxu=20):
    s = s.dropna().astype(str)
    raw = s.value_counts().head(maxu).to_dict()
    norm = s.map(strip_accents).str.lower().value_counts().head(maxu).to_dict()
    return {"raw": raw, "norm": norm}

# ---------------- Main ----------------
def main():
    ap = argparse.ArgumentParser(description="Debug de filtros para IPC base-2021 (SDMX/TSV)")
    ap.add_argument("--file", required=True, help="Ruta al TSV/CSV base 2021 (SDMX)")
    ap.add_argument("--ecoicop", default="total", help="Patrón para ECOICOP agregado (p.ej. 'total' o 'general')")
    ap.add_argument("--medida", default="indice", help="Patrón para MEDIDAS (p.ej. 'indice' o 'indice ipc')")
    ap.add_argument("--max-uniques", type=int, default=25, help="Máx. de valores únicos a mostrar por campo")
    ap.add_argument("--save-json", default="", help="Ruta para guardar diagnóstico estructurado (opcional)")
    args = ap.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"❌ No existe: {path}")
        sys.exit(1)

    print(f"== DEBUG base-2021 SDMX ==")
    print(f"Archivo: {path}")

    # --- Carga y columnas ---
    df_raw = read_any(path)
    print(f"[INFO] Forma original: {df_raw.shape[0]} filas × {df_raw.shape[1]} cols")

    df = normalize_cols(df_raw.copy())
    print("[INFO] Columnas normalizadas:")
    for c in df.columns:
        print("   -", c)

    # --- Detectar columnas clave (nombres SDMX típicos) ---
    time_col = next((c for c in df.columns if re.fullmatch(r"time_period", c)), None)
    terr_col = next((c for c in df.columns if re.search(r"territorio|geo|area", c)), None)
    med_col  = next((c for c in df.columns if re.search(r"medidas?|measure", c)), None)
    eco_col  = next((c for c in df.columns if re.search(r"(sub)?grupos?_ecoicop|ecoicop", c)), None)
    obs_col  = next((c for c in df.columns if re.search(r"obs_value|valor|value", c)), None)

    print("\n[DETECCIÓN] Columnas clave (SDMX esperadas):")
    print(f"  TIME_PERIOD = {time_col}")
    print(f"  TERRITORIO  = {terr_col}")
    print(f"  MEDIDAS     = {med_col}")
    print(f"  ECOICOP     = {eco_col}")
    print(f"  OBS_VALUE   = {obs_col}")

    if not all([time_col, terr_col, med_col, eco_col, obs_col]):
        print("\n❌ Formato inesperado. Se requieren al menos TIME_PERIOD, TERRITORIO, MEDIDAS, SUBGRUPOS_ECOICOP y OBS_VALUE (o equivalentes).")
        sys.exit(1)

    # --- Muestras de valores únicos ---
    maxu = args.max_uniques
    def show_uniques(label, s):
        s_raw = s.dropna().astype(str)
        vals_raw = s_raw.unique()[:maxu]
        vals_norm = pd.Series(s_raw.map(strip_accents).str.lower()).unique()[:maxu]
        print(f"\n[{label}] únicos (RAW, máx {maxu}):")
        for v in vals_raw: print("   •", v[:120])
        print(f"[{label}] únicos (NORMALIZADOS, máx {maxu}):")
        for v in vals_norm: print("   •", v[:120])

    show_uniques("TERRITORIO", df[terr_col])
    show_uniques("MEDIDAS", df[med_col])
    show_uniques("SUBGRUPOS_ECOICOP", df[eco_col])

    # Aviso si detectamos meses en inglés en TIME_PERIOD (útil para saber el parser usado por ISTAC/INE)
    sample_tp = df[time_col].dropna().astype(str).head(12).str.lower().str[:3].tolist()
    if any(m in sample_tp for m in ["jan","feb","mar","apr","aug","dec"]):
        print("\n[AVISO] TIME_PERIOD contiene abreviaturas de meses en **inglés** (p.ej., Aug-25). El parser está preparado para ES+EN.")

    # --- Filtros por etapas y conteos ---
    print("\n== ETAPAS DE FILTRADO ==")
    n0 = len(df); print(f"Etapa 0: TOTAL inicial = {n0}")

    # 1) Territorio: Canarias
    mask_geo = df[terr_col].astype(str).map(strip_accents).str.lower().str.contains(r"\bcanarias\b", na=False)
    n1 = int(mask_geo.sum())
    print(f"Etapa 1: TERRITORIO contiene 'canarias' → {n1} filas (drop {n0-n1})")
    if n1 == 0:
        print("  ⚠ No hay filas de Canarias. Revisa las etiquetas listadas arriba.")
    df1 = df[mask_geo].copy()

    # 2) Medida: índice IPC (tolerante)
    med_norm = df1[med_col].astype(str).map(strip_accents).str.lower()
    med_pat = rf"{args.medida}"
    mask_med = med_norm.str.contains(med_pat, na=False, regex=True)
    n2 = int(mask_med.sum())
    print(f"Etapa 2: MEDIDAS coincide con /{med_pat}/ → {n2} filas (drop {n1-n2})")
    if n2 == 0:
        print("  ⚠ Ningún valor coincide con 'índice'. Revisa MEDIDAS arriba (p. ej., 'Índice de Precios de Consumo').")
    df2 = df1[mask_med].copy()

    # 3) ECOICOP: total/general
    eco_norm = df2[eco_col].astype(str).map(strip_accents).str.lower()
    eco_pat = rf"\bgeneral\b|\btotal\b|{re.escape(args.ecoicop)}"
    mask_eco = eco_norm.str.contains(eco_pat, na=False, regex=True)
    n3 = int(mask_eco.sum())
    print(f"Etapa 3: ECOICOP coincide con ({eco_pat}) → {n3} filas (drop {n2-n3})")
    if n3 == 0:
        print("  ⚠ Ningún valor coincide con 'total/general'. Revisa SUBGRUPOS_ECOICOP arriba.")
    df3 = df2[mask_eco].copy()

    # 4) Parseo periodo y valor
    df3["periodo_ok"] = df3[time_col].apply(parse_periodo_generic)
    df3["valor_ok"] = df3[obs_col].apply(to_float_sdmx)
    n_per_ok = int(df3["periodo_ok"].notna().sum())
    n_val_ok = int(df3["valor_ok"].notna().sum())
    print(f"Etapa 4: parseo periodo OK = {n_per_ok} | valor OK = {n_val_ok}")

    # 5) Resultado final simulado
    df_final = df3.dropna(subset=["periodo_ok","valor_ok"]).copy()
    n_final = len(df_final)
    print(f"Etapa 5: FINAL candidato (tras parseos) = {n_final} filas")
    if n_final == 0:
        print("  ⚠ Sin filas tras parseo. Revise formato 'TIME_PERIOD' y numéricos de 'OBS_VALUE'.")

    # 6) Rango temporal y chequeos
    if n_final > 0:
        print("\n== RANGO TEMPORAL ==")
        print(f"  Desde: {df_final['periodo_ok'].min().date()}  Hasta: {df_final['periodo_ok'].max().date()}  (meses: {n_final})")
        has_2021 = df_final['periodo_ok'].dt.year.eq(2021).any()
        print(f"  ¿Incluye 2021? {'Sí' if has_2021 else 'No'}")

    # --- Heurísticas de causa probable ---
    print("\n== DIAGNÓSTICO PROBABLE ==")
    if n1 == 0:
        print("• Causa probable: TERRITORIO no usa 'Canarias' (otra etiqueta o codificación).")
    elif n2 == 0:
        print("• Causa probable: MEDIDAS no contiene 'Índice' (p. ej., otro nombre).")
    elif n3 == 0:
        print("• Causa probable: ECOICOP no contiene 'Total/General'.")
    elif n_per_ok == 0:
        print("• Causa probable: formato de TIME_PERIOD no reconocido (no 2016M01, 2016-01, Ene/2021 o meses EN).")
    elif n_val_ok == 0:
        print("• Causa probable: OBS_VALUE no convertible a numérico.")
    else:
        print("• No se observa causa fatal: con estos filtros debería funcionar.")

if __name__ == "__main__":
    main()
