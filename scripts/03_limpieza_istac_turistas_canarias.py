# ==============================================================
# 03_limpieza_istac_turistas_canarias.py (v2.3 · rango dinámico)
# Jesús Castro · JESUSCASTRODATA
# Limpieza ISTAC (turistas) Canarias, 2016–último mes disponible
# - Filtra MEDIDAS = Turistas, TERRITORIO = Canarias y, si existe,
#   "turistas principales".
# - Genera DOS salidas:
#     * istac_turistas_canarias_mensual_limpio.csv  → NaN en meses ausentes
#       (para ratios: gasto / turistas, etc.)
#     * istac_turistas_canarias_mensual_ceros.csv   → 0 en meses ausentes
#       (solo para gráficos continuos).
# - QA de plausibilidad y continuidad mensual.
# - Figura: barras de turistas mensuales + media móvil 12 meses
#   con sombreado del periodo COVID-19.
# ==============================================================

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from pathlib import Path
from datetime import datetime
import json
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ------------------------ Rutas ------------------------
RAW_TSV   = Path("data/raw/istac_turistas_canarias_pais_2000_2024.tsv")
OUT_STRICT= Path("data/processed/istac_turistas_canarias_mensual_limpio.csv")
OUT_CEROS = Path("data/processed/istac_turistas_canarias_mensual_ceros.csv")
OUT_FIG   = Path("output/figures/istac_turistas_canarias_tendencia.png")
OUT_QA    = Path("output/tables/qa_istac_turistas_canarias.json")
OUT_ANOM  = Path("output/tables/anomalias_istac_turistas_canarias.csv")
OUT_FILL  = Path("output/tables/istac_meses_rellenados.csv")

for p in [OUT_STRICT.parent, OUT_CEROS.parent, OUT_FIG.parent, OUT_QA.parent, OUT_ANOM.parent, OUT_FILL.parent]:
    p.mkdir(parents=True, exist_ok=True)

# ------------------ Tema Pearl + Okabe–Ito ------------------
PEARL_BG = "#FAF9F6"
OKABE_ITO = ["#E69F00", "#56B4E9", "#009E73", "#F0E442",
             "#0072B2", "#D55E00", "#CC79A7", "#999999"]
plt.rcParams.update({
    "axes.facecolor": PEARL_BG, "figure.facecolor": PEARL_BG, "grid.color": "#D8D8D8",
    "axes.edgecolor": "#333333", "axes.labelcolor": "#222222",
    "xtick.color": "#222222", "ytick.color": "#222222", "font.family": "Segoe UI",
})

# ------------------ Utilidades ------------------
def clean_name(s: str) -> str:
    s = s.strip().lower()
    rep = [(" ", "_"), ("á","a"), ("é","e"), ("í","i"), ("ó","o"), ("ú","u"), ("ñ","n")]
    for a,b in rep: s = s.replace(a,b)
    return s

def month_continuity(s: pd.Series) -> bool:
    pm = s.dt.to_period("M")
    exp = pd.period_range(pm.min(), pm.max(), freq="M")
    return pm.nunique() == len(exp)

def fmt_int(y,_):
    try: return f"{int(y):,}".replace(",", ".")
    except: return str(y)

# -------------------- Lectura --------------------
df = pd.read_csv(RAW_TSV, sep="\t", encoding="utf-8")
orig_cols = df.columns.tolist()
df.columns = [clean_name(c) for c in df.columns]

print(f"✅ Archivo ISTAC cargado: {len(df):,} filas × {len(df.columns)} columnas")
print("   Columnas originales:", orig_cols)

# Columnas esperadas
col_time = "time_period"
col_terr = "territorio"
col_medv = "obs_value"
col_meas = "medidas" if "medidas" in df.columns else None
col_tipo = "tipo_viajero" if "tipo_viajero" in df.columns else None
col_resi = "lugar_residencia" if "lugar_residencia" in df.columns else None

for must in [col_time, col_terr, col_medv]:
    if must not in df.columns:
        raise SystemExit(f"Columna obligatoria ausente: '{must}'")

# ---- MEDIDAS = Turistas ----
if not col_meas:
    raise SystemExit("Columna 'MEDIDAS' no encontrada; esperaba 'Turistas'.")
df[col_meas] = df[col_meas].astype(str).str.strip().str.lower()
medidas_ok = {"turistas", "número de turistas", "numero de turistas", "num_turistas"}
df = df[df[col_meas].isin(medidas_ok)].copy()
if df.empty:
    raise SystemExit("Tras filtrar MEDIDAS, no quedan filas (esperaba 'Turistas').")

# ---- TERRITORIO = Canarias ----
df = df[df[col_terr].astype(str).str.contains("canarias", case=False, na=False)].copy()
if df.empty:
    raise SystemExit("No quedan filas para TERRITORIO=Canarias.")

# ---- TIPO_VIAJERO = Turistas principales (si existe) ----
if col_tipo and df[col_tipo].astype(str).str.contains("turistas principales", case=False, na=False).any():
    df = df[df[col_tipo].astype(str).str.contains("turistas principales", case=False, na=False)].copy()

# ---- LUGAR_RESIDENCIA: usar 'Total' si existe para evitar doble conteo ----
used_residence = "agregado_por_paises"
if col_resi and df[col_resi].astype(str).str.fullmatch("(?i)total").any():
    df = df[df[col_resi].astype(str).str.fullmatch("(?i)total")].copy()
    used_residence = "solo_total_residencia"

# ---- Fecha y valor ----
df["periodo"] = pd.to_datetime(df[col_time], format="%Y-%m", errors="coerce")
if df["periodo"].isna().any():
    df["periodo"] = pd.to_datetime(df[col_time], errors="coerce")
df["periodo"] = df["periodo"].values.astype("datetime64[M]")

df["turistas"] = pd.to_numeric(df[col_medv], errors="coerce")

# ---- Anomalías ----
anom = df[df["turistas"] < 0].copy()
if not anom.empty:
    anom.to_csv(OUT_ANOM, index=False, encoding="utf-8")
    print(f"🚩 Anomalías (negativos) → {OUT_ANOM} (n={len(anom)})")
    df.loc[df["turistas"] < 0, "turistas"] = pd.NA

df = df.dropna(subset=["periodo","turistas"]).copy()

# ---- Agregado mensual ----
agg = df.groupby(df["periodo"])["turistas"].sum()

# ---- Reindexar meses faltantes (solo para trazar) ----
per_min, per_max = agg.index.min(), agg.index.max()
full_idx = pd.period_range(per_min, per_max, freq="M")
agg_full = agg.groupby(agg.index.to_period("M")).sum().reindex(full_idx)
filled = agg_full[agg_full.isna()].index.to_timestamp("M").strftime("%Y-%m").tolist()

df_strict = agg_full.reset_index().rename(columns={"index":"periodo", 0:"turistas"})
df_strict["periodo"] = df_strict["periodo"].dt.to_timestamp("M")
# versión estricta: mantener NaN
df_strict.to_csv(OUT_STRICT, index=False, encoding="utf-8")

# versión con ceros (solo para gráficos)
df_ceros = df_strict.copy()
df_ceros["turistas"] = df_ceros["turistas"].fillna(0)
df_ceros.to_csv(OUT_CEROS, index=False, encoding="utf-8")

# ---- Rango 2016–último mes disponible (para figura/QA) ----
periodo_min = pd.Timestamp("2016-01-01")
periodo_max = df_strict["periodo"].max()

mask = (df_strict["periodo"] >= periodo_min) & (df_strict["periodo"] <= periodo_max)
df_strict = df_strict.loc[mask].sort_values("periodo").reset_index(drop=True)

df_ceros = df_ceros.loc[
    (df_ceros["periodo"] >= periodo_min) & (df_ceros["periodo"] <= periodo_max)
].sort_values("periodo").reset_index(drop=True)

start_str = periodo_min.strftime("%Y-%m")
end_str   = periodo_max.strftime("%Y-%m")
filled_in_range = [m for m in filled if start_str <= m <= end_str]

if filled_in_range:
    pd.Series(filled_in_range, name="mes_rellenado_con_cero").to_csv(
        OUT_FILL, index=False, encoding="utf-8"
    )
    print(f"ℹ️ Meses faltantes ({start_str}–{end_str}) rellenados con 0 para versión 'ceros' → {OUT_FILL} (n={len(filled_in_range)})")

print(f"🧹 Limpieza completada: {len(df_strict):,} meses válidos ({periodo_min.date()}–{periodo_max.date()})")

# -------------------- QA --------------------
qa = {
    "timestamp": datetime.now().isoformat(),
    "fuente": str(RAW_TSV),
    "residencia_usada": used_residence,  # 'solo_total_residencia' o 'agregado_por_paises'
    "periodo_min": periodo_min.strftime("%Y-%m"),
    "periodo_max": periodo_max.strftime("%Y-%m"),
    "filas_mes_validas": int(len(df_strict)),
    "n_ceros_version_graficos": int((df_ceros["turistas"] == 0).sum()),
    "checks": {
        "sin_nulos_en_version_ceros": bool(df_ceros["turistas"].notna().all()) if len(df_ceros) else False,
        "continuidad_mensual_version_ceros": month_continuity(df_ceros["periodo"]) if len(df_ceros) else False,
        "orden_cronologico": bool(df_ceros["periodo"].is_monotonic_increasing) if len(df_ceros) else False,
        "plausible_max_<=2_500_000": bool(df_ceros["turistas"].max() <= 2_500_000),
        "plausible_p5_>=20000": bool(df_ceros["turistas"].quantile(0.05) >= 20_000) if len(df_ceros) else False,
    }
}

with open(OUT_QA, "w", encoding="utf-8") as f:
    json.dump(qa, f, ensure_ascii=False, indent=2)
print("🧪 QA →", OUT_QA)

# -------------------- Figura (usa versión 'ceros') --------------------
# Media móvil 12 meses sobre serie con ceros (COVID = turismo casi nulo)
df_plot = df_ceros.copy()
df_plot = df_plot.sort_values("periodo")
df_plot["ma12"] = df_plot["turistas"].rolling(window=12, min_periods=6).mean()

fig, ax = plt.subplots(figsize=(12.5, 5.5))

# Barras de turistas
ax.bar(df_plot["periodo"], df_plot["turistas"],
       width=25, color=OKABE_ITO[0], alpha=0.9,
       label="Turistas (personas)")

# Media móvil 12 meses
ax.plot(df_plot["periodo"], df_plot["ma12"],
        color=OKABE_ITO[1], linewidth=2.1,
        label="Media móvil 12 meses")

# Banda COVID-19 (aprox. mar-2020 a jun-2021)
covid_start = pd.Timestamp("2020-03-01")
covid_end   = pd.Timestamp("2021-06-30")
ax.axvspan(covid_start, covid_end, color="grey", alpha=0.15, label="Periodo COVID-19")

ax.grid(True, linestyle=":", alpha=0.6)
ax.set_title("Evolución mensual de turistas en Canarias (ISTAC, 2016–último dato)")
ax.set_xlabel("Periodo")
ax.set_ylabel("Turistas (personas)")
ax.yaxis.set_major_formatter(FuncFormatter(fmt_int))

ax.legend(frameon=False, loc="upper left")
fig.tight_layout()
fig.savefig(OUT_FIG, dpi=300, facecolor=PEARL_BG)
print("📈 Figura guardada →", OUT_FIG)

print("\n✅ Proceso completado correctamente.")
