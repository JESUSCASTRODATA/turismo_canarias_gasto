# ==============================================================
# 05_deflactar_y_figuras.py  (v2.4)
# JESUSCASTRODATA · Deflactar (base YEAR=100) + Figuras (gap y rolling12)
# - Usa IPC empalmado (04_limpieza_ipc_canarias.py) para deflactar el gasto.
# - Base YEAR configurable (por defecto 2019).
# - Exporta CSV con columnas:
#   periodo, gasto_nominal, ipc, ipc_base, ipc_base<YEAR>, gasto_real
# - Genera 3 figuras: nivel, efecto precios y media móvil 12M.
# ==============================================================

from pathlib import Path
import argparse
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ----------------- Rutas por defecto -----------------
GASTO = Path("data/processed/egatur_canarias_mensual_limpio.csv")
IPC   = Path("data/processed/ipc_canarias_2016base_mensual_full.csv")
OUT   = Path("data/processed/gasto_turistico_real_2016_2024.csv")
FIG_BASE = Path("output/figures/gasto_nominal_vs_real.png")
FIG_GAP  = Path("output/figures/gasto_nominal_vs_real_gap.png")
FIG_ROLL = Path("output/figures/gasto_nominal_vs_real_rolling12.png")

for p in [OUT.parent, FIG_BASE.parent, FIG_GAP.parent, FIG_ROLL.parent]:
    p.mkdir(parents=True, exist_ok=True)

# --- Tema Pearl + Okabe–Ito (sin seaborn) ---
PEARL_BG = "#FAF9F6"
OKABE = [
    "#E69F00", "#56B4E9", "#009E73", "#F0E442",
    "#0072B2", "#D55E00", "#CC79A7", "#999999"
]

plt.rcParams.update({
    "axes.facecolor": PEARL_BG,
    "figure.facecolor": PEARL_BG,
    "grid.color": "#D8D8D8",
    "axes.edgecolor": "#333333",
    "axes.labelcolor": "#222222",
    "xtick.color": "#222222",
    "ytick.color": "#222222",
    "font.family": "Segoe UI",
})


def yfmt(ax):
    """Formateo de eje Y en miles con separador de miles europeo."""
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda y, _: f"{int(y):,}".replace(",", "."))
    )


def detectar_columna_ipc(ipc_df: pd.DataFrame) -> str:
    """Detecta la columna de IPC entre varios posibles nombres."""
    cols_lower = {c.lower(): c for c in ipc_df.columns}
    candidatos = [
        "indice_2016base", "indice2016", "indice",
        "ipc", "ipc_2016base", "valor", "indice_base2016",
    ]
    for c in candidatos:
        if c in cols_lower:
            return cols_lower[c]
    raise SystemExit(
        f"❌ No se encontró la columna de IPC. Columnas: {list(ipc_df.columns)}"
    )


def cargar_y_deflactar(gasto_path: Path, ipc_path: Path, base_year: int) -> pd.DataFrame:
    """Carga gasto + IPC, aplica base YEAR=100 y calcula gasto real."""
    gasto = pd.read_csv(gasto_path, parse_dates=["periodo"]).sort_values("periodo")
    ipc   = pd.read_csv(ipc_path,   parse_dates=["periodo"]).sort_values("periodo")

    if gasto.empty:
        raise SystemExit(f"❌ El archivo de gasto está vacío: {gasto_path}")
    if ipc.empty:
        raise SystemExit(f"❌ El archivo de IPC está vacío: {ipc_path}")

    # Rango temporal de entrada (diagnóstico)
    min_g, max_g = gasto["periodo"].min().date(), gasto["periodo"].max().date()
    min_i, max_i = ipc["periodo"].min().date(), ipc["periodo"].max().date()
    print(f"⏱ Rango gasto: {min_g} → {max_g}")
    print(f"⏱ Rango IPC:   {min_i} → {max_i}")

    # Detectar y preparar IPC mensual (relleno mensual MS + interpolación suave)
    ipc_col = detectar_columna_ipc(ipc)
    ipc = (
        ipc.rename(columns={ipc_col: "ipc"})[["periodo", "ipc"]]
           .dropna(subset=["periodo", "ipc"])
           .set_index("periodo")
           .resample("MS")
           .interpolate(method="linear", limit_direction="both")
           .reset_index()
    )

    # Merge gasto + IPC
    df = gasto.merge(ipc, on="periodo", how="left")
    faltan = df["ipc"].isna().sum()
    if faltan:
        ejemplos = (
            df.loc[df["ipc"].isna(), "periodo"]
              .dt.strftime("%Y-%m")
              .head(6)
              .tolist()
        )
        raise SystemExit(
            f"❌ Faltan IPC en {faltan} meses tras el merge. Ejemplos: {ejemplos}"
        )

    # Base YEAR = 100
    mask_year = df["periodo"].dt.year == base_year
    if not mask_year.any():
        raise SystemExit(
            f"❌ No hay meses de {base_year} para fijar la base {base_year}=100."
        )
    base_val = df.loc[mask_year, "ipc"].mean()
    print(f"🔧 Base {base_year}=100 → IPC medio {base_val:.2f}")

    df["ipc_base"] = df["ipc"] / base_val * 100.0
    df[f"ipc_base{base_year}"] = df["ipc_base"]

    # Gasto real
    if "total" not in df.columns:
        raise SystemExit(
            f"❌ Falta columna 'total' en {gasto_path}. Columnas: {list(df.columns)}"
        )
    df["gasto_nominal"] = df["total"]
    df["gasto_real"] = df["gasto_nominal"] / (df["ipc_base"] / 100.0)

    df = df[[
        "periodo", "gasto_nominal", "ipc", "ipc_base",
        f"ipc_base{base_year}", "gasto_real"
    ]].sort_values("periodo")

    return df


def fig_basica(df: pd.DataFrame, out_path: Path):
    """Figura 1: niveles nominal vs real."""
    fig, ax = plt.subplots(figsize=(12, 5.5))
    ax.plot(
        df["periodo"], df["gasto_nominal"],
        lw=2, color=OKABE[4], label="Gasto nominal (€ corrientes)"
    )
    ax.plot(
        df["periodo"], df["gasto_real"],
        lw=2, color=OKABE[0],
        label="Gasto real (descontando la subida de precios)"  # [AJUSTE]
    )
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.set_title(
        "Gasto turístico en Canarias: nominal vs real (ajustado por precios)",
        fontsize=13,
    )
    ax.set_xlabel("Periodo")
    ax.set_ylabel("Millones €")
    ax.legend(frameon=False)
    yfmt(ax)
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, facecolor=PEARL_BG)
    plt.close(fig)


def fig_gap(df: pd.DataFrame, out_path: Path):
    """Figura 2: efecto de la subida de precios (gap nominal–real)."""
    fig, ax = plt.subplots(figsize=(12, 5.8))
    ax.plot(
        df["periodo"], df["gasto_nominal"],
        lw=2.0, color=OKABE[4], label="Gasto nominal (€ corrientes)"
    )
    ax.plot(
        df["periodo"], df["gasto_real"],
        lw=2.4, color=OKABE[0],
        label="Gasto real (descontando la subida de precios)"  # [AJUSTE]
    )
    ax.fill_between(
        df["periodo"], df["gasto_real"], df["gasto_nominal"],
        where=(df["gasto_nominal"] >= df["gasto_real"]),
        interpolate=True, color=OKABE[0], alpha=0.18,
        label="Efecto de la subida de precios (nominal − real)",
    )
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.set_title(
        "Gasto turístico en Canarias: efecto de la subida de precios",
        fontsize=13,
    )
    ax.set_xlabel("Periodo")
    ax.set_ylabel("Millones €")
    ax.legend(frameon=False, loc="upper left")
    yfmt(ax)
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, facecolor=PEARL_BG)
    plt.close(fig)


def fig_rolling(df: pd.DataFrame, out_path: Path):
    """Figura 3: media móvil 12M (tendencia sin estacionalidad)."""
    roll = (
        df.set_index("periodo")[["gasto_nominal", "gasto_real"]]
          .rolling(window=12, min_periods=6, center=True)
          .mean()
          .reset_index()
    )

    fig, ax = plt.subplots(figsize=(12, 5.8))
    ax.plot(
        roll["periodo"], roll["gasto_nominal"],
        lw=2.2, color=OKABE[4], label="Nominal (media móvil 12M)"
    )
    ax.plot(
        roll["periodo"], roll["gasto_real"],
        lw=2.6, color=OKABE[0], label="Real (media móvil 12M)"
    )
    ax.grid(True, linestyle=":", alpha=0.55)
    ax.set_title("Gasto turístico suavizado (media móvil 12M)", fontsize=13)

    # [AJUSTE] Subtítulo explicativo para público general
    fig.text(
        0.5, 0.93,
        "Promedios de los últimos 12 meses. Datos mensuales de EGATUR, elaboración propia.",
        ha="center", va="bottom", fontsize=10, color="#444444"
    )

    ax.set_xlabel("Periodo")
    ax.set_ylabel("Millones €")
    ax.legend(frameon=False, loc="upper left")
    yfmt(ax)

    # [AJUSTE] Reservar espacio arriba para el subtítulo
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(out_path, dpi=300, facecolor=PEARL_BG)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(
        description="Deflactar gasto y generar figuras (gap/rolling)"
    )
    ap.add_argument("--gasto", default=str(GASTO))
    ap.add_argument("--ipc",   default=str(IPC))
    ap.add_argument("--out",   default=str(OUT))
    ap.add_argument(
        "--base-year",
        type=int,
        default=2019,
        help="Año de base (=100) para deflactar (por defecto 2019)",
    )
    ap.add_argument(
        "--only-deflate",
        action="store_true",
        help="Solo calcula y guarda el CSV (no figuras)",
    )
    ap.add_argument(
        "--only-figures",
        action="store_true",
        help="Solo genera figuras usando el CSV ya guardado",
    )
    args = ap.parse_args()

    if args.only_deflate and args.only_figures:
        raise SystemExit(
            "❌ No tiene sentido usar --only-deflate y --only-figures a la vez."
        )

    if args.only_figures:
        df = pd.read_csv(args.out, parse_dates=["periodo"]).sort_values("periodo")
    else:
        df = cargar_y_deflactar(Path(args.gasto), Path(args.ipc), base_year=args.base_year)
        df.to_csv(args.out, index=False, encoding="utf-8-sig")
        print(f"💾 Guardado CSV → {args.out}")

    # Limpieza para figuras (evita dientes por NaN)
    df_fig = df.dropna(subset=["gasto_nominal", "gasto_real"]).copy()

    if not args.only_deflate:
        fig_basica(df_fig, FIG_BASE)
        fig_gap(df_fig,    FIG_GAP)
        fig_rolling(df_fig, FIG_ROLL)
        print("📈 Figuras generadas:")
        print(f"   - {FIG_BASE}")
        print(f"   - {FIG_GAP}")
        print(f"   - {FIG_ROLL}")


if __name__ == "__main__":
    main()

