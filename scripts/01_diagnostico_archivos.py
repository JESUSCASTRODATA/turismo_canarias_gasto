# ==============================================================
# Script: 01_diagnostico_archivos.py (SIMPLE+ · v1.4)
# Autor : Jesús Castro · JESUSCASTRODATA
# Objetivo:
#   - Detectar encoding, separador, decimal y separador de miles en CSV/TSV.
#   - Inferir cabecera y perfilar columnas para preparar la limpieza.
# Entradas:
#   - Archivo CSV/TSV de entrada (ruta en argumento `filepath`).
# Salidas:
#   - data/diagnostico/params_<archivo>.json   (parámetros de lectura y metadatos)
#   - data/diagnostico/columns_<archivo>.csv   (perfil básico de columnas)
# Uso:
#   python scripts/01_diagnostico_archivos.py "data/raw/archivo.csv" --out data/diagnostico
# ==============================================================

# --- Soporte UTF-8 universal (Windows-safe) ---
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import os
import re
import json
import argparse
import unicodedata
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np

# ---------- Utilidades de nombres ----------
def slugify_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", "_", s.strip())
    s = s.lower()
    return s or "col"

# ---------- Detectores básicos ----------
def detectar_bom(filepath: str):
    try:
        with open(filepath, "rb") as f:
            inicio = f.read(4)
        if inicio.startswith(b"\xef\xbb\xbf"): return {"tiene_bom": True, "tipo": "UTF-8-SIG"}
        if inicio.startswith(b"\xff\xfe"):     return {"tiene_bom": True, "tipo": "UTF-16-LE"}
        if inicio.startswith(b"\xfe\xff"):     return {"tiene_bom": True, "tipo": "UTF-16-BE"}
        if inicio.startswith(b"\xff\xfe\x00\x00"): return {"tiene_bom": True, "tipo": "UTF-32-LE"}
        if inicio.startswith(b"\x00\x00\xfe\xff"): return {"tiene_bom": True, "tipo": "UTF-32-BE"}
    except Exception:
        pass
    return {"tiene_bom": False, "tipo": None}

def detectar_encoding(filepath: str) -> str:
    for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1", "iso-8859-1", "utf-16"]:
        try:
            with open(filepath, "r", encoding=enc, errors="strict") as f:
                f.read(2048)
            return enc
        except Exception:
            continue
    return "utf-8"

def detectar_separador(filepath: str, encoding: str, n_lines: int = 40) -> str:
    counts = {";": 0, ",": 0, "\t": 0, "|": 0}
    try:
        with open(filepath, "r", encoding=encoding, errors="ignore") as f:
            for _ in range(n_lines):
                line = f.readline()
                if not line:
                    break
                for s in counts:
                    counts[s] += line.count(s)
        sep = max(counts, key=counts.get)
        return sep if counts[sep] > 0 else ";"
    except Exception:
        return ";"

def detectar_decimal(df_sample: pd.DataFrame) -> str:
    if df_sample is None or df_sample.empty:
        return "."
    # Si hay miles con punto y decimales con coma → coma
    for col in df_sample.columns:
        s = df_sample[col].astype(str)
        if s.str.contains(r"\d\.\d{3}").any() and s.str.contains(r"\d,\d").any():
            return ","
    # Mayoría de patrones coma/punto
    comas = 0; puntos = 0
    for col in df_sample.columns:
        s = df_sample[col].astype(str)
        comas += int(s.str.contains(r"\d,\d").sum())
        puntos += int(s.str.contains(r"\d\.\d").sum())
    return "," if comas > puntos else "."

def detectar_thousands(df_sample: pd.DataFrame, dec: str) -> str | None:
    """Detecta separador de miles, incluyendo NBSP (\\u00A0) y espacio fino (\\u202F)."""
    sample_text = df_sample.astype(str).to_string()
    if "\u00A0" in sample_text:  # NBSP
        return "\u00A0"
    if "\u202F" in sample_text:  # thin space
        return "\u202F"
    # fallback clásico
    return "." if dec == "," else ","

# ---------- Carga robusta ----------
def cargar_archivo(filepath: str):
    enc = detectar_encoding(filepath)
    sep = detectar_separador(filepath, enc)
    # sample mínimo para inferencias
    df_sample = pd.read_csv(filepath, sep=sep, encoding=enc, nrows=200, engine="python", on_bad_lines="skip")
    dec = detectar_decimal(df_sample)
    thousands = detectar_thousands(df_sample, dec)

    try:
        df = pd.read_csv(
            filepath, sep=sep, encoding=enc, decimal=dec,
            engine="c", on_bad_lines="skip", thousands=thousands,
            low_memory=False
        )
    except Exception:
        df = pd.read_csv(
            filepath, sep=sep, encoding=enc, decimal=dec,
            engine="python", on_bad_lines="skip", thousands=thousands
        )
    meta = {"encoding": enc, "separador": sep, "decimal": dec, "thousands": thousands}
    return df, meta

# ---------- Header / renombrado / rescate de una-columna ----------
def detectar_header_y_renombrar(df, sep, enc, filepath):
    """
    Devuelve (df2, info, sep_final)
    """
    info = {
        "header_inferido": True,
        "releido_sin_header": False,
        "nombres_originales": list(map(str, df.columns)),
        "nombres_limpios": [],
        "resep_usado": None
    }

    # (A) Si todo viene en una sola columna, intenta otros separadores
    if df.shape[1] == 1:
        for alt in [";", ",", "\t", "|"]:
            if alt == sep:
                continue
            try:
                probe = pd.read_csv(filepath, sep=alt, encoding=enc, nrows=50, engine="python", on_bad_lines="skip")
                if probe.shape[1] > 1:
                    df = pd.read_csv(filepath, sep=alt, encoding=enc, engine="python", on_bad_lines="skip")
                    info["resep_usado"] = alt
                    sep = alt
                    break
            except Exception:
                pass

    # (B) Heurística: si la mayoría de nombres son genéricos/dígitos, relee sin header
    colnames = [str(c) for c in df.columns]
    genericos = sum(1 for c in colnames if c.startswith("Unnamed") or c.strip() == "" or c.isdigit())
    if genericos >= max(1, int(0.8 * len(colnames))):
        # guarda la primera línea por si fuera el header real
        try:
            with open(filepath, "r", encoding=enc, errors="ignore") as fh:
                first_line = fh.readline().strip()
        except Exception:
            first_line = ""
        df_noh = pd.read_csv(filepath, sep=sep, encoding=enc, header=None, engine="python", on_bad_lines="skip")
        df = df_noh
        info["header_inferido"] = False
        info["releido_sin_header"] = True
        info["nombres_originales"] = [f"col_{i+1}" for i in range(df.shape[1])]
        df.columns = info["nombres_originales"]
        info["posible_header_rawline_1"] = first_line

    # (C) Normaliza nombres y evita duplicados
    cleaned = []
    seen = {}
    for c in df.columns:
        base = slugify_name(str(c))
        if base in seen:
            seen[base] += 1
            new = f"{base}_{seen[base]}"
        else:
            seen[base] = 1
            new = base
        cleaned.append(new)
    df.columns = cleaned
    info["nombres_limpios"] = cleaned
    return df, info, sep

# ---------- Perfil por columna ----------
def perfil_columnas(df: pd.DataFrame, max_examples: int = 3) -> pd.DataFrame:
    rows = []
    n = len(df)
    for col in df.columns:
        serie = df[col]
        dtype = str(serie.dtype)
        n_null = int(serie.isna().sum())
        pct_null = round((n_null / n) * 100, 2) if n else 0.0
        n_unique = int(serie.nunique(dropna=True))
        role = "desconocido"
        if pd.api.types.is_numeric_dtype(serie):
            role = "numerico"
        elif pd.api.types.is_datetime64_any_dtype(serie):
            role = "fecha"
        elif pd.api.types.is_object_dtype(serie):
            s = serie.dropna().astype(str)
            if len(s) > 0:
                num_like = s.str.replace(r"[,. \t€$%\-+NBSP\u00A0\u202F]", "", regex=True).str.isnumeric().mean() > 0.8
                dt_like = pd.to_datetime(s, errors="coerce").notna().mean() > 0.8
                if num_like:
                    role = "texto_num"
                elif dt_like:
                    role = "texto_fecha"
                else:
                    role = "texto"
            else:
                role = "texto"
        examples = ", ".join(map(lambda x: str(x)[:80], serie.dropna().astype(str).unique()[:max_examples]))
        rows.append({
            "columna": str(col),
            "dtype": dtype,
            "rol_detectado": role,
            "nulos": n_null,
            "%_nulos": pct_null,
            "unicos": n_unique,
            "ejemplos": examples
        })
    return pd.DataFrame(rows)

# ---------- CLI ----------
def main():
    ap = argparse.ArgumentParser(description="Detección simple+ para limpieza de CSV/TSV.")
    ap.add_argument("filepath", help="Ruta al archivo CSV/TSV")
    ap.add_argument("--out", default="data/diagnostico", help="Carpeta de salida (por defecto: data/diagnostico)")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    bom = detectar_bom(args.filepath)
    df, params = cargar_archivo(args.filepath)
    df, header_info, sep_final = detectar_header_y_renombrar(df, params["separador"], params["encoding"], args.filepath)
    params["separador"] = sep_final  # actualiza si cambiamos el separador
    meta = {
        "archivo": os.path.basename(args.filepath),
        "ruta": str(Path(args.filepath).resolve()),
        "timestamp": datetime.now().isoformat(),
        "bom": bom
    }

    # Guardar perfil por columnas
    prof = perfil_columnas(df)
    csv_path = outdir / f"columns_{Path(args.filepath).stem}.csv"
    prof.to_csv(csv_path, index=False, encoding="utf-8")

    # Sospechas (cuenta textos-num y textos-fecha)
    sospechas = int(prof["rol_detectado"].isin(["texto_num", "texto_fecha"]).sum())

    # Guardar parámetros
    params_full = {
        **meta,
        **params,
        "filas": int(len(df)),
        "columnas": int(len(df.columns)),
        "header_inferido": header_info.get("header_inferido", True),
        "releido_sin_header": header_info.get("releido_sin_header", False),
        "nombres_originales": header_info.get("nombres_originales", []),
        "nombres_limpios": header_info.get("nombres_limpios", []),
        "resep_usado": header_info.get("resep_usado"),
        "posible_header_rawline_1": header_info.get("posible_header_rawline_1", ""),
        "sospechas_detectadas": sospechas
    }
    json_path = outdir / f"params_{Path(args.filepath).stem}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(params_full, f, ensure_ascii=False, indent=2)

    # ---------- Resumen en consola ----------
    print(f"✓ Parámetros → {json_path}")
    print(f"✓ Columnas   → {csv_path}")

    print("\nResumen rápido")
    print("--------------")
    print(f"Archivo   : {params_full['archivo']}")
    print(f"Encoding  : {params_full['encoding']}  | BOM: {bom['tipo']}")
    resep = f" (reseparado='{params_full['resep_usado']}')" if params_full['resep_usado'] else ""
    print(f"Separador : {repr(params_full['separador'])}{resep} | Decimal: {repr(params_full['decimal'])} | Miles: {repr(params_full['thousands'])}")
    print(f"Estructura: {params_full['filas']} filas × {params_full['columnas']} columnas")
    hflag = "sí" if params_full["header_inferido"] else "no"
    rflag = "sí" if params_full["releido_sin_header"] else "no"
    print(f"Header inferido: {hflag} | Releído sin header: {rflag}")
    print(f"Sospechas detectadas: {sospechas}")

    orig = params_full["nombres_originales"]; clean = params_full["nombres_limpios"]
    print("Nombres (muestra):")
    for o, c in list(zip(orig, clean))[:10]:
        print(f"  - {o}  →  {c}")
    if len(orig) > 10:
        print(f"  ... (+{len(orig)-10} más)")

    # Aviso breve
    if sospechas == 0:
        print("\nSospechas: (ninguna) ✔")
    else:
        print("\nSospechas: revisa columns_*.csv para ver detalle.")
    print("OK")

if __name__ == "__main__":
    main()

