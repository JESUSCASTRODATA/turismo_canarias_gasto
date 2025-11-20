# ==============================================================
# 05c_figuras_gasto_avanzadas.py  (v2.5 PEARL+OkabeIto)
# JESUSCASTRODATA · Figuras + tablas para entender mejor el gasto turístico
#
# Requiere:
#   data/processed/gasto_turistico_real_2016_2024.csv
#
# Genera FIGURAS:
#   output/figures/gasto_sumamovil12.png
#   output/figures/gasto_small_multiples_anual.png
#   output/figures/gasto_calendar_estacional.png
#
# Genera TABLAS:
#   output/tables/gasto_sumamovil12.csv
#   output/tables/gasto_small_multiples_anual.csv
#   output/tables/gasto_calendar_abs.csv
#   output/tables/gasto_calendar_norm.csv
# ==============================================================

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import LinearSegmentedColormap

# ---------- Rutas ----------
INP = Path("data/processed/gasto_turistico_real_2016_2024.csv")
FIGDIR = Path("output/figures"); FIGDIR.mkdir(parents=True, exist_ok=True)
TBLDIR = Path("output/tables");  TBLDIR.mkdir(parents=True, exist_ok=True)

# ---------- Tema gráfico ----------
PEARL_BG = "#FAF9F6"
OKABE = ["#E69F00", "#56B4E9", "#009E73", "#F0E442",
         "#0072B2", "#D55E00", "#CC79A7", "#999999"]

# Paleta secuencial basada en Okabe–Ito para el calendario
OKABE_SEQ = ["#E5E5E5", "#56B4E9", "#0072B2", "#D55E00"]
cmap_oi = LinearSegmentedColormap.from_list("okabe_ito_seq", OKABE_SEQ)

plt.rcParams.update({
    "axes.facecolor": PEARL_BG,
    "figure.facecolor": PEARL_BG,
    "savefig.facecolor": PEARL_BG,
    "grid.color": "#D8D8D8",
    "axes.edgecolor": "#333333",
    "axes.labelcolor": "#222222",
    "xtick.color": "#222222",
    "ytick.color": "#222222",
    "font.family": "Segoe UI"
})

def yfmt(ax):
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda y, _: f"{int(y):,}".replace(",", "."))
    )

# ---------- Carga ----------
df0 = pd.read_csv(INP, parse_dates=["periodo"]).sort_values("periodo")

# Comprobación mínima
for col in ["gasto_nominal", "gasto_real"]:
    if col not in df0.columns:
        raise SystemExit(
            f"❌ Falta columna requerida '{col}' en {INP}. "
            f"Columnas disponibles: {list(df0.columns)}"
        )

df = (
    df0
    .copy()
    .dropna(subset=["gasto_nominal", "gasto_real"])
    .sort_values("periodo")
)

# QC de rango temporal
min_p, max_p = df["periodo"].min().date(), df["periodo"].max().date()
print(f"⏱ Rango gasto (figuras avanzadas): {min_p} → {max_p}")

# ==============================================================
# 1) Gasto anualizado: suma móvil 12M (mill €)
# ==============================================================

tmp = df.set_index("periodo")[["gasto_nominal", "gasto_real"]]
roll12_sum = tmp.rolling(12, min_periods=6).sum()

roll_out = (
    roll12_sum.reset_index()
    .rename(columns={
        "gasto_nominal": "sum12_nominal_mill€",
        "gasto_real": "sum12_real_mill€"
    })
)
roll_out.to_csv(
    TBLDIR / "gasto_sumamovil12.csv",
    index=False, encoding="utf-8-sig"
)

fig, ax = plt.subplots(figsize=(12, 5.6))
ax.plot(
    roll12_sum.index, roll12_sum["gasto_nominal"],
    lw=2.2, color=OKABE[4], label="Nominal (suma móvil 12M)"
)
ax.plot(
    roll12_sum.index, roll12_sum["gasto_real"],
    lw=2.6, color=OKABE[0], label="Real (suma móvil 12M)"
)
ax.grid(True, ls=":", alpha=.6)
ax.set_title("Gasto anualizado (suma móvil 12M)")
ax.set_xlabel("Periodo")
ax.set_ylabel("Millones €")
yfmt(ax)
ax.legend(frameon=False, loc="upper left")
fig.tight_layout()
fig.savefig(
    FIGDIR / "gasto_sumamovil12.png",
    dpi=300, facecolor=PEARL_BG
)
plt.close(fig)

# ==============================================================
# 2) Small multiples por año (gasto real, mill €)
# ==============================================================

d = df.copy()
d["anio"] = d["periodo"].dt.year
d["mes"] = d["periodo"].dt.month

small_long = (
    d[["anio", "mes", "gasto_real", "gasto_nominal"]]
    .sort_values(["anio", "mes"])
)
small_long.to_csv(
    TBLDIR / "gasto_small_multiples_anual.csv",
    index=False, encoding="utf-8-sig"
)

years = sorted(d["anio"].unique())
n = len(years)
cols = 3
rows = int(np.ceil(n / cols))

fig, axes = plt.subplots(
    rows, cols,
    figsize=(14, 3.2 * rows),
    sharex=False, sharey=True
)
axes = np.array(axes).reshape(rows, cols)

for i, y in enumerate(years):
    r, c = divmod(i, cols)
    ax = axes[r, c]
    sub = d.loc[d["anio"] == y].sort_values("mes")
    ax.plot(
        sub["mes"], sub["gasto_real"],
        lw=2.0, color=OKABE[4]
    )
    ax.set_title(str(y))
    ax.grid(True, ls=":", alpha=.5)
    ax.set_xlim(1, 12)
    ax.set_xticks([1, 3, 5, 7, 9, 11])
    ax.set_xlabel("Mes")
    if c == 0:
        ax.set_ylabel("Millones €")

# Paneles vacíos (si sobran)
for j in range(i + 1, rows * cols):
    r, c = divmod(j, cols)
    axes[r, c].axis("off")

fig.suptitle(
    "Patrón estacional por año (gasto real mensual)",
    y=1.02, fontsize=13
)
fig.tight_layout()
fig.savefig(
    FIGDIR / "gasto_small_multiples_anual.png",
    dpi=300, facecolor=PEARL_BG
)
plt.close(fig)

# ==============================================================
# 3) Calendario estacional Año × Mes (gasto real, normalizado 0–1)
# ==============================================================

cal_abs = (
    d.pivot_table(
        index="anio", columns="mes",
        values="gasto_real", aggfunc="sum"
    )
    .sort_index()
)
cal_abs.index.name = "anio"
cal_abs.columns.name = "mes"
cal_abs.to_csv(
    TBLDIR / "gasto_calendar_abs.csv",
    encoding="utf-8-sig"
)

cal_norm = (cal_abs.T / cal_abs.T.max()).T
cal_norm.to_csv(
    TBLDIR / "gasto_calendar_norm.csv",
    encoding="utf-8-sig"
)

fig, ax = plt.subplots(figsize=(12, 5.6))
fig.patch.set_facecolor(PEARL_BG)
ax.set_facecolor(PEARL_BG)

im = ax.imshow(
    cal_norm.values,
    aspect="auto",
    cmap=cmap_oi,
    vmin=0, vmax=1
)

ax.set_yticks(range(len(cal_norm.index)))
ax.set_yticklabels(cal_norm.index)
ax.set_xticks(range(12))
ax.set_xticklabels(
    ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
     "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
)
ax.set_title("Calendario estacional (intensidad relativa del gasto real)")
ax.set_xlabel("Mes")
ax.set_ylabel("Año")

# Cuadrícula suave en blanco
n_rows, n_cols = cal_norm.shape
for y in range(n_rows + 1):
    ax.axhline(y - 0.5, color="#FFFFFF", lw=0.5, alpha=0.7)
for x in range(n_cols + 1):
    ax.axvline(x - 0.5, color="#FFFFFF", lw=0.5, alpha=0.7)

for s in ["top", "right", "left", "bottom"]:
    ax.spines[s].set_visible(False)

cbar = plt.colorbar(
    im, ax=ax, shrink=0.85,
    label="Intensidad relativa (0–1, dentro de cada año)"
)
cbar.ax.set_facecolor(PEARL_BG)

fig.tight_layout()
fig.savefig(
    FIGDIR / "gasto_calendar_estacional.png",
    dpi=300, facecolor=PEARL_BG
)
plt.close(fig)

print("✅ Figuras →", FIGDIR)
print("✅ Tablas  →", TBLDIR)
