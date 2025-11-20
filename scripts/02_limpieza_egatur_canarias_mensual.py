# ==============================================================
# 02_limpieza_egatur_canarias_mensual.py (v2.6 · filtro + figura PRO)
# JESUSCASTRODATA · Limpieza EGATUR Canarias (2016–2024)
#
# Objetivo:
#   - Leer EGATUR nacional por CCAA (gasto total, medios, duraciones…).
#   - Filtrar solo: 05 Canarias · Gasto total · Dato base.
#   - Limpiar la columna 'Total' (""/".." → NaN, ceros espurios → NaN).
#   - Detectar magnitud y reescalar a millones de € si procede.
#   - Generar QA básica (continuidad mensual, p95, etc.).
#   - Exportar CSV limpio (estricto) para merges posteriores.
#   - Crear figura:
#       * barras de gasto nominal mensual (millones €),
#       * línea de media móvil 12M,
#       * sombreado del periodo COVID-19.
# ==============================================================

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
from datetime import datetime
import json, re

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ------------------------ Rango de años ------------------------
YEAR_MIN = 2016
YEAR_MAX = 2024  # se descartan meses posteriores aunque existan en el CSV

# ------------------------ Rutas ------------------------
RAW_PATH = Path("data/raw/egatur_canarias_gasto_total_mensual_2016_2022.csv")
OUT_CSV = Path("data/processed/egatur_canarias_mensual_limpio.csv")
OUT_CSV_STRICT = Path("data/processed/egatur_canarias_mensual_limpio_strict.csv")
OUT_FIG = Path("output/figures/egatur_canarias_mensual_tendencia.png")
OUT_QA = Path("output/tables/qa_egatur_canarias_mensual.json")
OUT_ANOM = Path("output/tables/anomalias_egatur_canarias_mensual.csv")

for p in [OUT_CSV.parent, OUT_CSV_STRICT.parent, OUT_FIG.parent, OUT_QA.parent, OUT_ANOM.parent]:
    p.mkdir(parents=True, exist_ok=True)

# ------------------ Tema Pearl + Okabe–Ito ------------------
PEARL_BG = "#FAF9F6"
OKABE_ITO = [
    "#E69F00", "#56B4E9", "#009E73", "#F0E442",
    "#0072B2", "#D55E00", "#CC79A7", "#999999"
]
plt.rcParams.update(
    {
        "axes.facecolor": PEARL_BG,
        "figure.facecolor": PEARL_BG,
        "grid.color": "#D8D8D8",
        "axes.edgecolor": "#333333",
        "axes.labelcolor": "#222222",
        "xtick.color": "#222222",
        "ytick.color": "#222222",
        "font.family": "Segoe UI",
    }
)

# -------------------- Helpers --------------------
def clean_name(s: str) -> str:
    s = s.strip().lower()
    for a, b in (
        (" ", "_"),
        ("á", "a"),
        ("é", "e"),
        ("í", "i"),
        ("ó", "o"),
        ("ú", "u"),
        ("ñ", "n"),
    ):
        s = s.replace(a, b)
    s = re.sub(r"_+", "_", s)
    return s


def has_monthly_continuity(s: pd.Series) -> bool:
    pm = s.dt.to_period("M")
    expected = pd.period_range(pm.min(), pm.max(), freq="M")
    return pm.nunique() == len(expected)


# ------------------------ Lectura ------------------------
df_raw = pd.read_csv(
    RAW_PATH, sep=";", decimal=",", encoding="utf-8-sig", dtype=str
)
print(f"✅ Archivo cargado: {len(df_raw):,} filas × {len(df_raw.columns)} columnas")

df_raw.columns = [clean_name(c) for c in df_raw.columns]
# Esperado:
#   comunidades_autonomas
#   gastos_y_duracion_media_de_los_viajes
#   tipo_de_dato
#   periodo
#   total

# ------------------ Filtro de indicador ------------------
# Canarias · Gasto total · Dato base
df = df_raw[
    (df_raw["comunidades_autonomas"].str.strip() == "05 Canarias")
    & (df_raw["gastos_y_duracion_media_de_los_viajes"].str.strip() == "Gasto total")
    & (df_raw["tipo_de_dato"].str.strip() == "Dato base")
].copy()

print(f"📍 Filtro aplicado (05 Canarias · Gasto total · Dato base): {len(df):,} filas")

if df.empty:
    # Debug rápido si vuelve a fallar
    print("\n[DEBUG] Valores únicos detectados:")
    print("Comunidades_autonomas:", df_raw["comunidades_autonomas"].unique())
    print("Gastos_y_duracion_media_de_los_viajes:",
          df_raw["gastos_y_duracion_media_de_los_viajes"].unique())
    print("Tipo_de_dato:", df_raw["tipo_de_dato"].unique())
    raise SystemExit("❌ El filtro deja 0 filas. Revisa etiquetas de comunidades/gasto/tipo_de_dato.")

# ----------- 'total' → float (tratando faltantes) -----------
raw_total = (
    df["total"]
    .astype(str)
    .str.strip()
    .replace({"": None, "..": None, "NA": None, "nan": None})
    .str.replace("\u2212", "-", regex=False)  # minus unicode → ascii
    .str.replace(".", "", regex=False)        # separador de miles
    .str.replace(",", ".", regex=False)       # decimal
)

df["total"] = pd.to_numeric(raw_total, errors="coerce")

# Ceros EGATUR → NaN (los 0 no representan observaciones reales)
n_zero_before = int((df["total"] == 0).sum(skipna=True))
df.loc[df["total"] == 0, "total"] = pd.NA
print(f"🔁 Ceros convertidos a NaN: {n_zero_before}")

# ------------------ Parseo fechas y orden ------------------
df["periodo"] = pd.to_datetime(df["periodo"], format="%YM%m", errors="coerce")
df = df.dropna(subset=["periodo"]).sort_values("periodo").reset_index(drop=True)

# -------------- Filtro de rango YEAR_MIN–YEAR_MAX -----------------
mask_range = (
    (df["periodo"] >= f"{YEAR_MIN}-01-01")
    & (df["periodo"] <= f"{YEAR_MAX}-12-01")
)
outside = df.loc[~mask_range]
if not outside.empty:
    print(
        f"ℹ️ Filtrado fuera de rango (se descartan): {len(outside)} filas "
        f"(min={outside['periodo'].min().date()}, max={outside['periodo'].max().date()})"
    )

df = df.loc[mask_range].copy()

print(
    f"🧹 Limpieza completada (manteniendo NaN): {len(df):,} filas "
    f"{YEAR_MIN}–{YEAR_MAX}"
)

# ---- Detección de unidad y reescalado a millones € ----
p95 = df["total"].astype("Float64").quantile(0.95, interpolation="linear")
reescalado = False
if pd.notna(p95) and p95 > 10_000:  # venía en miles €
    df["total"] = df["total"] / 1_000.0
    reescalado = True

# ----- Anomalías (negativos) -----
anom = df[df["total"].astype("Float64") < 0].copy()
if not anom.empty:
    anom.to_csv(OUT_ANOM, index=False, encoding="utf-8-sig")
    print(f"🚩 Anomalías (negativos) → {OUT_ANOM} (n={len(anom)})")
    df.loc[df["total"] < 0, "total"] = pd.NA

# ------------------------- QA -------------------------
qa = {
    "timestamp": datetime.now().isoformat(),
    "archivo_entrada": str(RAW_PATH),
    "filas_total": int(len(df)),
    "anio_min": int(df["periodo"].dt.year.min()) if not df.empty else None,
    "anio_max": int(df["periodo"].dt.year.max()) if not df.empty else None,
    "reescalado_desde_miles": bool(reescalado),
    "n_nan_total": int(df["total"].isna().sum()),
    "n_ceros_convertidos_a_nan": n_zero_before,
    "p95_millones": float(
        df["total"].astype("Float64").quantile(0.95)
    )
    if df["total"].notna().any()
    else None,
    "checks": {
        "continuidad_mensual_periodos": bool(has_monthly_continuity(df["periodo"])) if not df.empty else False,
        "orden_cronologico": bool(df["periodo"].is_monotonic_increasing) if not df.empty else False,
        "magnitud_plausible_millones_p95_<=3000": bool(
            (
                df["total"].astype("Float64").quantile(0.95) <= 3000
            )
            if df["total"].notna().any()
            else False
        ),
    },
}
with open(OUT_QA, "w", encoding="utf-8") as f:
    json.dump(qa, f, ensure_ascii=False, indent=2)
print("🧪 QA — resumen guardado →", OUT_QA)

# -------------------- Guardados --------------------
# Versión estricta (misma ventana; sirve para merge con turistas/IPC)
df.to_csv(OUT_CSV_STRICT, index=False, encoding="utf-8-sig")
# Versión "limpia" principal (idéntica por ahora; mantenemos nombre histórico)
df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")
print(f"💾 Guardado → {OUT_CSV_STRICT} y {OUT_CSV}")

# --------------------- Figura ---------------------
# Media móvil 12 meses (solo para la parte no-NaN)
df = df.sort_values("periodo").reset_index(drop=True)
df["media_movil_12m"] = (
    df["total"].astype("Float64").rolling(window=12, min_periods=1).mean()
)

fig, ax = plt.subplots(figsize=(12, 5.5))

# Barras mensuales nominales
ax.bar(
    df["periodo"],
    df["total"],
    width=25,  # ~25 días de ancho para que no se solapen demasiado
    color=OKABE_ITO[0],
    alpha=0.8,
    label="Gasto total nominal (millones €)",
)

# Línea de media móvil 12M
ax.plot(
    df["periodo"],
    df["media_movil_12m"],
    linewidth=2.0,
    color=OKABE_ITO[1],
    label="Media móvil 12 meses",
)

# Sombreado periodo COVID-19 (aprox. mar-2020 a may-2021)
covid_ini = pd.Timestamp(2020, 3, 1)
covid_fin = pd.Timestamp(2021, 5, 1)
ax.axvspan(covid_ini, covid_fin, color="grey", alpha=0.15, label="Periodo COVID-19")

ax.grid(True, linestyle=":", alpha=0.6)
ax.set_title(
    f"Gasto turístico total en Canarias (EGATUR, serie nominal mensual {YEAR_MIN}–{YEAR_MAX})",
    fontsize=14,
)
ax.set_xlabel("Periodo")
ax.set_ylabel("Millones de €")

ax.legend(frameon=False, loc="upper left")
ax.yaxis.set_major_formatter(
    FuncFormatter(lambda y, _: f"{int(y):,}".replace(",", "."))
)

fig.tight_layout()
fig.savefig(OUT_FIG, dpi=300, facecolor=PEARL_BG)
print(f"📈 Figura guardada → {OUT_FIG}")

print("\n✅ Proceso completado correctamente.")
