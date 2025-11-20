# ==============================================================
# Script: 01b_diagnostico_lote.py  (v1.3)
# Autor : Jesús Castro · JESUSCASTRODATA
# Objetivo:
#   - Ejecutar el diagnóstico básico (01_diagnostico_archivos.py)
#     sobre todos los archivos CSV/TSV de una carpeta.
#   - Resumir filas, columnas, sospechas y tiempos por archivo.
# Entradas:
#   - Carpeta con archivos CSV/TSV (argumento `carpeta`, p.ej. data/raw).
# Salidas:
#   - data/diagnostico/params_<archivo>.json   (uno por cada archivo)
#   - data/diagnostico/columns_<archivo>.csv   (perfil de columnas por archivo)
#   - data/diagnostico/summary_lote.json       (resumen global del lote)
#   - data/diagnostico/summary_lote.csv        (resumen tabular, si es posible)
# Uso:
#   python scripts/01b_diagnostico_lote.py data/raw --out data/diagnostico [--recursive]
# ==============================================================

# --- Soporte UTF-8 universal ---
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import os
import subprocess
from pathlib import Path
import argparse
import json
import time
from datetime import datetime

import pandas as pd

def main():
    ap = argparse.ArgumentParser(description="Ejecuta diagnóstico para todos los CSV/TSV de una carpeta.")
    ap.add_argument("carpeta", help="Carpeta con archivos CSV/TSV (por ejemplo: data/raw)")
    ap.add_argument("--out", default="data/diagnostico", help="Carpeta de salida (por defecto: data/diagnostico)")
    ap.add_argument("--recursive", action="store_true", help="Buscar recursivamente en subcarpetas")
    args = ap.parse_args()

    raw_dir = Path(args.carpeta)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    it = raw_dir.rglob("*") if args.recursive else raw_dir.glob("*")
    archivos = [f for f in it if f.suffix.lower() in [".csv", ".tsv"]]
    if not archivos:
        print(f"⚠ No se encontraron archivos CSV/TSV en {raw_dir}")
        sys.exit(0)

    print(f"📂 {len(archivos)} archivos encontrados en {raw_dir}")
    print("=" * 60 + "\n")

    sospechas_totales = 0
    resumen_global = []

    # ruta robusta al script 01
    root = Path(__file__).resolve().parent
    script01 = root / "01_diagnostico_archivos.py"

    for file in archivos:
        print(f"🧩 Diagnosticando: {file}")
        t0 = time.time()

        cmd = [sys.executable, str(script01), str(file), "--out", str(out_dir)]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            lines = result.stdout.splitlines()
            print("\n".join(lines[-10:]) if len(lines) > 10 else result.stdout)

            json_path = out_dir / f"params_{file.stem}.json"
            n_cols = filas = sospechas = 0
            encoding = separador = "?"
            if json_path.exists():
                with open(json_path, "r", encoding="utf-8") as f:
                    datos = json.load(f)
                n_cols = datos.get("columnas", 0)
                filas = datos.get("filas", 0)
                sospechas = datos.get("sospechas_detectadas", 0)
                encoding = datos.get("encoding", "?")
                separador = datos.get("separador", "?")
                sospechas_totales += sospechas

            dt = time.time() - t0
            print(f"🧾 {n_cols} columnas · {filas} filas · {sospechas} sospechas · {dt:.1f}s\n")

            resumen_global.append({
                "archivo": str(file),
                "filas": filas,
                "columnas": n_cols,
                "sospechas": sospechas,
                "encoding": encoding,
                "separador": separador,
                "duracion_seg": round(dt, 2)
            })

        except subprocess.CalledProcessError as e:
            print(f"❌ Error procesando {file.name}: {e}")
            print(e.stderr)
            resumen_global.append({
                "archivo": str(file),
                "error": str(e),
                "duracion_seg": round(time.time() - t0, 2)
            })

        print("-" * 60 + "\n")

    # ---------- Resumen global ----------
    summary = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "carpeta": str(raw_dir.resolve()),
        "n_archivos": len(archivos),
        "sospechas_totales": sospechas_totales,
        "archivos": resumen_global
    }

    summary_json = out_dir / "summary_lote.json"
    with open(summary_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # CSV complementario
    try:
        pd.DataFrame(resumen_global).to_csv(out_dir / "summary_lote.csv", index=False, encoding="utf-8")
    except Exception:
        pass

    print("✅ Diagnóstico múltiple completado.")
    print(f"📊 Archivos procesados: {len(archivos)}")
    print(f"🚩 Sospechas totales detectadas: {sospechas_totales}")
    print(f"📁 Resultados guardados en: {out_dir.resolve()}")
    print(f"🗂️ Resumen global → {summary_json.name}")

if __name__ == "__main__":
    main()
