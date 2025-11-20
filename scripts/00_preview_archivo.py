# ==============================================================
# 00_preview_archivo.py  · Vista rápida de cualquier CSV/TSV
# JESUSCASTRODATA
#  - Detecta separador (; , tab |) probando lecturas parciales
# ==============================================================

import sys
from pathlib import Path
import pandas as pd


CANDIDATOS_SEP = [";", ",", "\t", "|"]


def detectar_separador(path: Path):
    """Devuelve (sep, encoding) que mejor funciona leyendo pocas filas."""
    # Podríamos probar codificaciones si hiciera falta, de momento utf-8 / latin-1
    codings = ["utf-8", "latin1", "cp1252"]

    mejor = None  # (sep, encoding, ncols)

    for enc in codings:
        for sep in CANDIDATOS_SEP:
            try:
                df_test = pd.read_csv(
                    path,
                    sep=sep,
                    nrows=30,
                    engine="python",
                    encoding=enc
                )
            except Exception:
                continue

            ncols = df_test.shape[1]
            if ncols <= 1:
                continue

            if (mejor is None) or (ncols > mejor[2]):
                mejor = (sep, enc, ncols)

    return mejor  # puede ser None


def main():
    if len(sys.argv) < 2:
        print("❌ Uso: python 00_preview_archivo.py archivo.csv/tsv")
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.exists():
        print(f"❌ Archivo no encontrado: {path}")
        sys.exit(1)

    print("\n🔍 PREVIEW DEL ARCHIVO")
    print("============================================================")
    print(f"📄 Archivo: {path}")

    det = detectar_separador(path)
    if det is None:
        print("❌ No se pudo detectar un separador válido.")
        sys.exit(1)

    sep, enc, ncols = det
    nombre_sep = {
        ";": "punto y coma ';'",
        ",": "coma ','",
        "\t": "tabulación '\\t'",
        "|": "barra vertical '|'",
    }.get(sep, repr(sep))

    print(f"📎 Separador detectado: {nombre_sep}")
    print(f"🔡 Codificación usada: {enc}")
    print(f"🧱 Nº columnas (preview): {ncols}")

    try:
        df = pd.read_csv(
            path,
            sep=sep,
            engine="python",
            encoding=enc
        )
    except Exception as e:
        print("\n❌ Error leyendo el archivo completo:")
        print(e)
        sys.exit(1)

    print(f"\n📊 Dimensiones completas: {df.shape[0]} filas × {df.shape[1]} columnas\n")

    print("📌 Columnas detectadas:")
    for col in df.columns:
        print(f"   - {col}")

    print("\n📌 Tipos de datos (inferidos por pandas):")
    print(df.dtypes)

    print("\n📌 Primeras 10 filas:")
    print(df.head(10))

    # Mini resumen de algunas columnas clave si existen
    for col in ["Periodo", "TIME_PERIOD", "País de residencia", "País de resic",
                "Total Nacional y CCAA", "TERRITORIO", "MEDIDAS"]:
        if col in df.columns:
            print(f"\n🔹 Valores únicos en '{col}' (hasta 20):")
            print(df[col].dropna().unique()[:20])

    print("\n🧪 Fin del preview")
    print("============================================================\n")


if __name__ == "__main__":
    main()
