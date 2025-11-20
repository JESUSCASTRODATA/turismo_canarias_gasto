# ==============================================================
# Script: 01c_debug_ipc_base2016.py  (v1.2)
# Autor : Jesús Castro · JESUSCASTRODATA
# Objetivo:
#   - Diagnosticar por qué la serie IPC base 2016 queda vacía tras el filtrado.
#   - Inspeccionar etiquetas de geografía, grupos ECOICOP, tipo de dato y formato
#     de periodo/total para localizar la causa probable del fallo.
# Entradas:
#   - CSV del INE con IPC base 2016 (argumento --file).
# Salidas:
#   - Diagnóstico detallado en consola (etapas de filtrado, muestras de etiquetas).
#   - (Opcional) JSON estructurado con conteos y valores únicos si se implementa --save-json.
# Uso:
#   python scripts/01c_debug_ipc_base2016.py --file "D:/.../ipc_base_2016_2002_2021_canarias.csv" \
#       [--ecoicop "indice general"] [--max-uniques 25] \
#       [--save-json output/tables/ipc_debug_base2016.json]
# ==============================================================

from pathlib import Path
import pandas as pd, re, json, argparse, unicodedata, sys

def strip_accents(s: str) -> str:
    if s is None: return ""
    s = str(s)
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def read_any(path: Path) -> pd.DataFrame:
    last_exc = None
    for sep in [";", "\t", ","]:
        for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1"]:
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc, engine="python")
                if df.shape[1] > 1:
                    print(f"[INFO] Separador={repr(sep)} | Encoding={enc} | columnas={df.shape[1]}")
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

def to_float_ine_eu(x):
    s = str(x).strip()
    if s == "" or s == "..": return pd.NA
    s = s.replace("\u00A0","").replace("\u202F","")  # NBSP / thin space
    s = s.replace(".", "").replace(",", ".")
    try: return float(s)
    except: return pd.NA

def grp_norm_head(s, maxu=20):
    s = s.dropna().astype(str)
    raw = s.value_counts().head(maxu).to_dict()
    norm = s.map(strip_accents).str.lower().value_counts().head(maxu).to_dict()
    return {"raw": raw, "norm": norm}

def main():
    ap = argparse.ArgumentParser(description="Debug de filtros para IPC base-2016 INE")
    ap.add_argument("--file", required=True, help="Ruta al CSV base 2016 del INE")
    ap.add_argument("--ecoicop", default="indice general", help="Etiqueta ECOICOP objetivo (normalizada)")
    ap.add_argument("--max-uniques", type=int, default=25, help="Máx. de valores únicos a mostrar por campo")
    ap.add_argument("--save-json", default="", help="Ruta para guardar diagnóstico estructurado (opcional)")
    args = ap.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"❌ No existe: {path}")
        sys.exit(1)

    print(f"== DEBUG base-2016 INE ==")
    print(f"Archivo: {path}")

    # --- Carga y columnas ---
    df_raw = read_any(path)
    print(f"[INFO] Forma original: {df_raw.shape[0]} filas × {df_raw.shape[1]} cols")

    df = normalize_cols(df_raw.copy())
    print("[INFO] Columnas normalizadas:")
    for c in df.columns:
        print("   -", c)

    # --- Detectar columnas clave por regex tolerante ---
    geo_col   = next((c for c in df.columns if re.search(r"comunidades?.*autonom|ciudades?.*autonom", c)), None)
    group_col = next((c for c in df.columns if re.search(r"grupos?.*ecoicop", c)), None)
    tipo_col  = next((c for c in df.columns if re.search(r"tipo.*dato", c)), None)
    periodo_ok= "periodo" in df.columns
    total_ok  = "total" in df.columns

    print("\n[DETECCIÓN] Columnas clave:")
    print(f"  geo_col   = {geo_col}")
    print(f"  group_col = {group_col}")
    print(f"  tipo_col  = {tipo_col}")
    print(f"  periodo   = {'OK' if periodo_ok else 'FALTA'}")
    print(f"  total     = {'OK' if total_ok else 'FALTA'}")

    if not all([geo_col, group_col, tipo_col, periodo_ok, total_ok]):
        print("\n❌ Formato inesperado. Revise que existan columnas de geografía, grupos ECOICOP, tipo de dato, periodo y total.")
        sys.exit(1)

    # --- Muestras de valores únicos (RAW y normalizados) ---
    maxu = args.max_uniques
    def show_uniques(label, s):
        s_raw = s.dropna().astype(str)
        vals_raw = s_raw.unique()[:maxu]
        vals_norm = pd.Series(s_raw.map(strip_accents).str.lower()).unique()[:maxu]
        print(f"\n[{label}] únicos (RAW, máx {maxu}):")
        for v in vals_raw: print("   •", v[:120])
        print(f"[{label}] únicos (NORMALIZADOS, máx {maxu}):")
        for v in vals_norm: print("   •", v[:120])

    show_uniques("GEO", df[geo_col])
    show_uniques("GRUPOS_ECOICOP", df[group_col])
    show_uniques("TIPO_DE_DATO", df[tipo_col])

    # --- Conteos por etiquetas frecuentes ---
    print("\n[TOP etiquetas] Grupos ECOICOP (normalizado):")
    grp_norm = df[group_col].astype(str).map(strip_accents).str.lower()
    print(grp_norm.value_counts().head(15))

    print("\n[TOP etiquetas] Tipo de dato (normalizado):")
    tdd_norm = df[tipo_col].astype(str).map(strip_accents).str.lower()
    print(tdd_norm.value_counts().head(15))

    # --- Filtros por etapas y conteos ---
    print("\n== ETAPAS DE FILTRADO ==")
    n0 = len(df); print(f"Etapa 0: TOTAL inicial = {n0}")

    # 1) Geografía
    mask_geo = df[geo_col].astype(str).map(strip_accents).str.lower().str.contains("canarias", na=False)
    n1 = int(mask_geo.sum())
    print(f"Etapa 1: GEO contiene 'canarias' → {n1} filas (drop {n0-n1})")
    if n1 == 0:
        print("  ⚠ No hay filas con 'canarias' tras normalizar (posible etiqueta distinta).")
    df1 = df[mask_geo].copy()

    # 2) ECOICOP
    grp1 = df1[group_col].astype(str).map(strip_accents).str.lower()
    eco_pat = rf"\bindice\s*general\b|\bgeneral\b|\btotal\b|{re.escape(args.ecoicop)}"
    mask_grp = grp1.str.contains(eco_pat, na=False, regex=True)
    n2 = int(mask_grp.sum())
    print(f"Etapa 2: ECOICOP coincide con ({eco_pat}) → {n2} filas (drop {n1-n2})")
    if n2 == 0:
        print("  ⚠ Ningún valor coincide con el patrón de 'índice general'. Revisa GRUPOS_ECOICOP arriba.")
    df2 = df1[mask_grp].copy()

    # 3) TIPO DE DATO: excluir variaciones/medias
    tdd2 = df2[tipo_col].astype(str).map(strip_accents).str.lower()
    excl_pat = r"\bvariacion\b|\bmedia\s*anual\b|\bvariacion\s*mensual\b|\bvariacion\s*anual\b"
    mask_excl = tdd2.str.contains(excl_pat, na=False, regex=True)
    n_excl = int(mask_excl.sum())
    df3 = df2[~mask_excl].copy()
    n3 = len(df3)
    print(f"Etapa 3: EXCLUIR ({excl_pat}) → excluidas {n_excl} | quedan {n3} filas")
    if n3 == 0:
        print("  ⚠ Todo quedó excluido por 'variación/media'. Quizá 'tipo de dato' usa otras etiquetas.")

    # 4) Parseo numérico y periodo
    df3["periodo_ok"] = pd.to_datetime(
        df3["periodo"].astype(str)
           .str.replace(r"^(\d{4})[Mm](\d{2})$", r"\1-\2", regex=True),
        errors="coerce"
    )
    df3["valor_ok"] = df3["total"].apply(to_float_ine_eu)
    n_per_ok = int(df3["periodo_ok"].notna().sum())
    n_val_ok = int(df3["valor_ok"].notna().sum())
    print(f"Etapa 4: parseo periodo OK = {n_per_ok} | valor OK = {n_val_ok}")

    # 5) Resultado final simulado
    df_final = df3.dropna(subset=["periodo_ok","valor_ok"]).copy()
    n_final = len(df_final)
    print(f"Etapa 5: FINAL candidato (tras parseos) = {n_final} filas")
    if n_final == 0:
        print("  ⚠ Sin filas tras parseo. Revise formato 'Periodo' y decimales de 'Total'.")

    # --- Heurísticas de causa probable ---
    print("\n== DIAGNÓSTICO PROBABLE ==")
    if n1 == 0:
        print("• Causa probable: etiqueta de geografía distinta de 'Canarias' (o con codificación rara).")
    elif n2 == 0:
        print("• Causa probable: 'Grupos ECOICOP' no contiene 'Índice general' / 'General' / 'Total'.")
    elif n3 == 0:
        print("• Causa probable: 'Tipo de dato' no usa 'Dato base'; todo cae como 'Variación/Media'.")
    elif n_per_ok == 0:
        print("• Causa probable: formato de 'Periodo' no reconocido (no 2016M01 ni 2016-01).")
    elif n_val_ok == 0:
        print("• Causa probable: 'Total' no convertible (coma/punto/..).")
    else:
        print("• No se observa causa fatal: con estos filtros debería funcionar.")

if __name__ == "__main__":
    main()
