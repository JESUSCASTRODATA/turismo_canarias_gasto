# ==============================================================
# 02c_build_turistas_pais_anual_grouped.py (v3.1 · robusto)
# JESUSCASTRODATA · Agrupar países ISTAC → Países Nórdicos + QA completo
#
# Entrada:
#   data/processed/turistas_pais_anual_2016_2024.csv
#
# Salida:
#   data/processed/turistas_pais_anual_grouped.csv
#
# QA:
#   - Columnas detectadas
#   - Años cubiertos y gaps
#   - Mapeo correcto de países
#   - Detección de valores negativos por país
#   - Detección de YOY > ±40 %
#   - Suma “Total” vs suma de países agrupados
# ==============================================================

from pathlib import Path
import pandas as pd
import numpy as np

# ----------------------------- Rutas
INP = Path("data/processed/turistas_pais_anual_2016_2024.csv")
OUT = Path("data/processed/turistas_pais_anual_grouped.csv")

# ----------------------------- Parámetros
NORDICOS = ["Suecia", "Noruega", "Finlandia", "Dinamarca"]
TARGET_PAISES = [
    "Alemania", "Francia", "Italia", "Reino Unido",
    "Países Nórdicos", "Total"
]

# ==============================================================  # 1) Cargar archivo
# ==============================================================

if not INP.exists():
    raise SystemExit(f"❌ ERROR: No existe el archivo de entrada → {INP}")

df = pd.read_csv(INP)
df["pais"] = df["pais"].astype(str).str.strip()
df["anio"] = df["anio"].astype(int)

print("\n============================================================")
print("📥 CARGA DE DATOS ISTAC")
print("------------------------------------------------------------")
print(f"Archivo: {INP}")
print(f"Filas: {len(df)}")
print("Columnas detectadas:", list(df.columns))

# ==============================================================  # 2) Mapeo de países
# ==============================================================

def map_pais(p):
    if p in NORDICOS:
        return "Países Nórdicos"
    if p in ["Alemania", "Francia", "Italia", "Reino Unido", "Total"]:
        return p
    return None

df["pais_clean"] = df["pais"].apply(map_pais)

# ==============================================================  # 3) QA del mapeo
# ==============================================================

print("\n============================================================")
print("🔎 QA MAPEOS DE PAÍSES")
print("------------------------------------------------------------")

orig_unique = sorted(df["pais"].unique())
mapped_unique = sorted(df["pais_clean"].dropna().unique())
descartados = sorted(df.loc[df["pais_clean"].isna(), "pais"].unique())

print("🌍 Países originales:")
for p in orig_unique:
    print("  -", p)

print("\n🎯 Países válidos tras mapeo:")
for p in mapped_unique:
    print("  -", p)

print("\n🗑 Descartados (no foco):")
for p in descartados:
    print("  -", p)

missing = set(TARGET_PAISES) - set(mapped_unique)
if missing:
    print("\n⚠️ FALTAN países esperados:", missing)
else:
    print("\n✅ Todos los países esperados están presentes.")

# ==============================================================  # 4) Agregar datos
# ==============================================================

df_valid = df.dropna(subset=["pais_clean"]).copy()

out = (
    df_valid.groupby(["anio", "pais_clean"], as_index=False)
    .agg({"turistas": "sum"})
    .rename(columns={"pais_clean": "pais"})
    .sort_values(["anio", "pais"])
)

# ==============================================================  # 5) QA estructural
# ==============================================================

print("\n============================================================")
print("📊 QA ESTRUCTURAL")
print("------------------------------------------------------------")

years = sorted(int(y) for y in out["anio"].unique())
print("Años detectados:", years)

expected_years = list(range(2016, 2025))
if years != expected_years:
    print("⚠️ Los años no coinciden exactamente con 2016–2024.")
    print("   Esperados:", expected_years)

dupes = out.duplicated(subset=["anio", "pais"]).sum()
if dupes:
    print(f"⚠️ Duplicados año-país: {dupes}")
else:
    print("✔️ Sin duplicados año-país.")

negativos = out[out["turistas"] < 0]
if not negativos.empty:
    print("\n❌ VALORES NEGATIVOS detectados:")
    print(negativos)
else:
    print("\n✔️ Sin valores negativos.")

# ==============================================================  # 6) YOY por país (detección anomalías)
# ==============================================================

print("\n============================================================")
print("⚡ QA YOY POR PAÍS (> ±40%)")
print("------------------------------------------------------------")

for pais in sorted(out["pais"].unique()):
    dfp = out[out["pais"] == pais].copy().sort_values("anio")
    dfp["yoy"] = dfp["turistas"].pct_change()

    bad = dfp[np.abs(dfp["yoy"]) > 0.40]

    print(f"\n· {pais}:")
    print(dfp[["anio", "turistas", "yoy"]])

    if not bad.empty:
        print("  ❌ YOY fuera de rango:")
        print(bad[["anio", "turistas", "yoy"]])
    else:
        print("  ✔️ YOY dentro de ±40%.")

# ==============================================================  # 7) QA: Suma “Total” vs suma países foco
# ==============================================================

print("\n============================================================")
print("🧮 QA SUMA TOTAL vs SUMA DE PAISES FOCO")
print("------------------------------------------------------------")

for y in years:
    df_y = out[out["anio"] == y]
    total_arr = df_y.loc[df_y["pais"] == "Total", "turistas"].values
    if len(total_arr) == 0:
        print(f"Año {y}: ⚠️ Sin fila 'Total', se omite comparación.")
        continue

    total = float(total_arr[0])
    suma_foco = df_y.loc[
        df_y["pais"].isin(["Alemania", "Francia", "Italia", "Reino Unido", "Países Nórdicos"]),
        "turistas"
    ].sum()

    ratio = suma_foco / total if total != 0 else np.nan

    print(f"Año {y}: Total={total:,.0f} | Suma_foco={suma_foco:,.0f} | ratio={ratio:.3f}")

    if ratio < 0.85 or ratio > 1.15:
        print("  ⚠️ No cuadra con Total (fuera de ±15%)")

# ==============================================================  # 8) Guardar
# ==============================================================

OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT, index=False, encoding="utf-8-sig")

print("\n============================================================")
print("✅ ARCHIVO FINAL GUARDADO")
print("------------------------------------------------------------")
print(f"Ruta → {OUT}")
print(f"Filas: {len(out)}")
print("Países finales:", sorted(out["pais"].unique()))
print("============================================================\n")
