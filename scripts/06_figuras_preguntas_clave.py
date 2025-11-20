# ==============================================================
# 06_figuras_preguntas_clave.py
# JESUSCASTRODATA · Figuras para preguntas clave 1–4 (turismo Canarias)
# --------------------------------------------------------------
# Requiere:
#   data/processed/gasto_turistico_real_2016_2024.csv
#   data/processed/turistas_pais_anual_grouped.csv   # (recomendado como serie total de turistas)
#   data/processed/gasto_real_pais_anual_2016_2024.csv
#   data/processed/turistas_pais_anual_grouped.csv
#
# Genera TABLAS:
#   output/tables/q1_gasto_medio_real_total.csv
#   output/tables/q1_gasto_medio_real_total_nocovid.csv
#   output/tables/q2_peso_paises_share_anual.csv
#   output/tables/q2_peso_paises_share_anual_nocovid.csv
#   output/tables/q3_cagr_paises.csv
#   output/tables/q4_gasto_medio_real_paises.csv
#   output/tables/q4_gasto_medio_real_paises_nocovid.csv
#
# Genera FIGURAS:
#   output/figures/q1_gasto_medio_real_total.png
#   output/figures/q1_gasto_medio_real_total_nocovid.png
#   output/figures/q2_peso_paises_stack.png          # ahora: line chart multiserie
#   output/figures/q2_peso_paises_stack_nocovid.png  # ahora: line chart multiserie (sin 2020–2021)
#   output/figures/q3_cagr_paises.png
#   output/figures/q4_gasto_medio_real_paises.png
#   output/figures/q4_gasto_medio_real_paises_nocovid.png
#   output/figures/q4_smallmultiples_paises.png
# ==============================================================

from pathlib import Path
import argparse

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ------------------------ Estilo PEARL ------------------------
PEARL_BG = "#FAF9F6"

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

FIGDIR = Path("output/figures"); FIGDIR.mkdir(parents=True, exist_ok=True)
TBLDIR = Path("output/tables");  TBLDIR.mkdir(parents=True, exist_ok=True)

# Paleta Okabe–Ito / afinidad geográfica
COLOR_UK      = "#CC79A7"  # Reino Unido (magenta)
COLOR_DE      = "#0072B2"  # Alemania (azul)
COLOR_NORDIC  = "#56B4E9"  # Nórdicos (azul claro)
COLOR_FR      = "#E69F00"  # Francia (ocre)
COLOR_IT      = "#D55E00"  # Italia (naranja)

COLOR_MAP_PAISES = {
    "Reino Unido": COLOR_UK,
    "Alemania": COLOR_DE,
    "Países Nórdicos": COLOR_NORDIC,
    "Francia": COLOR_FR,
    "Italia": COLOR_IT,
}

STACK_ORDER = ["Reino Unido", "Alemania", "Países Nórdicos", "Francia", "Italia"]


# ----------------------------------------------------------
# Helpers
# ----------------------------------------------------------

def _fmt_millones(ax):
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda y, _: f"{y/1e6:.1f} M")
    )


def _detect_col(cols, candidates):
    """Devuelve el primer nombre de columna presente en 'cols'."""
    for c in candidates:
        if c in cols:
            return c
    raise SystemExit(f"No se encontró ninguna de las columnas {candidates} en {list(cols)}")


def _add_covid_band(ax, ymin=None, ymax=None, label="COVID-19"):
    """Sombreado 2020–2021 para contexto."""
    if ymin is None or ymax is None:
        ymin, ymax = ax.get_ylim()
    ax.axvspan(2019.5, 2021.5, color="grey", alpha=0.15, zorder=0)
    ax.text(2020, ymax, label, ha="center", va="bottom", fontsize=9, color="#555555")


# ----------------------------------------------------------
# Q1 · Gasto medio real por turista (total Canarias)
# ----------------------------------------------------------

def q1_gasto_medio_total(path_gasto_total: Path, path_turistas_total: Path) -> None:
    # --- GASTO TOTAL REAL/NOMINAL (igual que antes) ---
    df_g = pd.read_csv(path_gasto_total, parse_dates=["periodo"]).sort_values("periodo")

    col_gr = _detect_col(df_g.columns, ["gasto_real"])
    col_gn = _detect_col(df_g.columns, ["gasto_nominal"])

    df_g["anio"] = df_g["periodo"].dt.year

    g_anual = (
        df_g.groupby("anio", as_index=False)
            .agg({col_gr: "sum", col_gn: "sum"})
            .rename(columns={col_gr: "gasto_real_millones",
                             col_gn: "gasto_nominal_millones"})
    )

    # --- TURISTAS TOTALES: admitir mensual o anual ---
    df_t = pd.read_csv(path_turistas_total)

    if "periodo" in df_t.columns:
        # Caso 1: fichero mensual (ISTAC) con columna periodo
        df_t["periodo"] = pd.to_datetime(df_t["periodo"])
        col_t = _detect_col(df_t.columns, ["turistas"])
        df_t["anio"] = df_t["periodo"].dt.year

        t_anual = (
            df_t.groupby("anio", as_index=False)[col_t]
                .sum()
                .rename(columns={col_t: "turistas"})
        )

    else:
        # Caso 2: fichero ANUAL (por ejemplo turistas_pais_anual_grouped.csv)
        col_anio_t = _detect_col(df_t.columns, ["anio", "ano", "year"])
        col_t = _detect_col(df_t.columns, ["turistas"])

        df_t = df_t.rename(columns={col_anio_t: "anio"})
        df_t["anio"] = df_t["anio"].astype(int)

        # Si hay columna de país, usar 'Total' si existe; si no, sumar todos
        if any(c in df_t.columns for c in ["pais", "país"]):
            col_pais_t = _detect_col(df_t.columns, ["pais", "país"])
            df_t[col_pais_t] = df_t[col_pais_t].astype(str).str.strip()

            if "Total" in df_t[col_pais_t].unique():
                df_t_total = df_t[df_t[col_pais_t] == "Total"].copy()
                t_anual = (
                    df_t_total.groupby("anio", as_index=False)[col_t]
                              .sum()
                              .rename(columns={col_t: "turistas"})
                )
            else:
                # fallback: sumar todos los países
                t_anual = (
                    df_t.groupby("anio", as_index=False)[col_t]
                        .sum()
                        .rename(columns={col_t: "turistas"})
                )
        else:
            # Sin columna de país: ya es total anual
            t_anual = (
                df_t.groupby("anio", as_index=False)[col_t]
                    .sum()
                    .rename(columns={col_t: "turistas"})
            )

    # --- MERGE GASTO + TURISTAS ---
    base = (
        g_anual.merge(t_anual, on="anio", how="inner")
               .query("anio >= 2016 and anio <= 2024")
               .copy()
    )

    if base.empty:
        print("⚠️ Q1: tabla base vacía, revisa rangos de años o columnas.")
        return

    base["gasto_medio_real_euros"] = (
        base["gasto_real_millones"] * 1_000_000 / base["turistas"]
    )

    # Media pre-COVID (2016–2019) para línea de referencia
    ref_pre_covid = base.loc[base["anio"].between(2016, 2019),
                             "gasto_medio_real_euros"].mean()

    base.to_csv(TBLDIR / "q1_gasto_medio_real_total.csv",
                index=False, encoding="utf-8-sig")

    # ---- Figura completa (con COVID sombreados) ----
    fig, ax1 = plt.subplots(figsize=(12, 5.5))
    ax2 = ax1.twinx()

    ax1.plot(
        base["anio"], base["gasto_medio_real_euros"],
        marker="o", lw=2.2, color=COLOR_FR,
        label="Gasto medio real por turista (€)"
    )
    ax1.axhline(ref_pre_covid, ls="--", lw=1.0, color="#666666",
                alpha=0.7, label="Media 2016–2019")
    ax1.set_xlabel("Año")
    ax1.set_ylabel("Euros por turista")
    ax1.grid(True, ls=":", alpha=0.5)

    ax2.plot(
        base["anio"], base["turistas"],
        marker="s", lw=1.8, color=COLOR_DE,
        label="Turistas (personas)"
    )
    ax2.set_ylabel("Turistas (personas)")
    _fmt_millones(ax2)

    _add_covid_band(ax1)

    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines + lines2, labels + labels2,
               loc="upper left", frameon=False)

    ax1.set_title("Gasto medio real por turista en Canarias (2016–2024)")
    fig.tight_layout()
    fig.savefig(FIGDIR / "q1_gasto_medio_real_total.png",
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    # ---- Figura sin COVID (excluye 2020–2021) ----
    base_nocovid = base[~base["anio"].isin([2020, 2021])].copy()
    base_nocovid.to_csv(TBLDIR / "q1_gasto_medio_real_total_nocovid.csv",
                        index=False, encoding="utf-8-sig")

    fig, ax1 = plt.subplots(figsize=(12, 5.5))
    ax2 = ax1.twinx()

    ax1.plot(
        base_nocovid["anio"], base_nocovid["gasto_medio_real_euros"],
        marker="o", lw=2.2, color=COLOR_FR,
        label="Gasto medio real por turista (€)"
    )
    ax1.axhline(ref_pre_covid, ls="--", lw=1.0, color="#666666",
                alpha=0.7, label="Media 2016–2019")
    ax1.set_xlabel("Año")
    ax1.set_ylabel("Euros por turista")
    ax1.grid(True, ls=":", alpha=0.5)

    ax2.plot(
        base_nocovid["anio"], base_nocovid["turistas"],
        marker="s", lw=1.8, color=COLOR_DE,
        label="Turistas (personas)"
    )
    ax2.set_ylabel("Turistas (personas)")
    _fmt_millones(ax2)

    _add_covid_band(ax1)
    ax1.text(2020, ax1.get_ylim()[0],
             "Nota: se excluyen 2020–2021 (distorsión por COVID-19)",
             ha="center", va="bottom", fontsize=8, color="#555555")

    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines + lines2, labels + labels2,
               loc="upper left", frameon=False)

    ax1.set_title("Gasto medio real por turista en Canarias (2016–2024, sin 2020–2021)")
    fig.tight_layout()
    fig.savefig(FIGDIR / "q1_gasto_medio_real_total_nocovid.png",
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    print(f"💾 q1 tablas → {TBLDIR/'q1_gasto_medio_real_total.csv'}, "
          f"{TBLDIR/'q1_gasto_medio_real_total_nocovid.csv'}")
    print(f"📈 q1 figuras → {FIGDIR/'q1_gasto_medio_real_total.png'}, "
          f"{FIGDIR/'q1_gasto_medio_real_total_nocovid.png'}")


# ----------------------------------------------------------
# Utilidad: gasto REAL por país 
# ----------------------------------------------------------

def _build_gasto_real_paises(path_gasto_pais: Path, df_gasto_total: pd.DataFrame) -> pd.DataFrame:
    """
    Construye un DataFrame de gasto REAL por país y año.

    Casos:
      - Si el CSV de entrada ya tiene 'gasto_real_millones' (como genera 05c),
        se toma directamente esa columna (sin volver a deflactar).
      - Si solo tiene gasto nominal ('gasto_millones' o similar), se aplica
        el deflactor anual derivado de la serie total (real/nominal).
    """
    df_p = pd.read_csv(path_gasto_pais)
    print("[DEBUG] _build_gasto_real_paises columnas:", df_p.columns.tolist())

    # 1) Detectar columnas de año y país
    col_anio = _detect_col(df_p.columns, ["anio", "ano", "year"])
    col_pais = _detect_col(df_p.columns, ["pais", "país"])

    # 2) Normalizar nombres de año y país UNA VEZ
    df_p = df_p.rename(columns={
        col_anio: "anio",
        col_pais: "pais",
    })
    df_p["anio"] = df_p["anio"].astype(int)
    df_p["pais"] = df_p["pais"].astype(str).str.strip()

    # 3) 👉 Caso 1: el fichero YA trae gasto real en M€ (05c_gasto_real_pais_anual)
    if "gasto_real_millones" in df_p.columns:
        # No hacemos nada más: ya está deflactado.
        return df_p[["anio", "pais", "gasto_real_millones"]].copy()

    # 4) 👉 Caso 2: solo tenemos gasto nominal → aplicar deflactor anual
    col_gasto = _detect_col(df_p.columns, ["gasto_millones", "gasto_real", "gasto", "valor"])
    df_p = df_p.rename(columns={
        col_gasto: "gasto_millones",
    })

    # Deflactor desde serie total (real/nominal)
    df_tot = df_gasto_total.copy()
    col_gr = _detect_col(df_tot.columns, ["gasto_real"])
    col_gn = _detect_col(df_tot.columns, ["gasto_nominal"])
    df_tot["anio"] = df_tot["periodo"].dt.year

    tot_anual = (
        df_tot.groupby("anio", as_index=False)
              .agg({col_gr: "sum", col_gn: "sum"})
              .rename(columns={col_gr: "gasto_real_millones_total",
                               col_gn: "gasto_nominal_millones_total"})
    )
    tot_anual["deflactor"] = (
        tot_anual["gasto_real_millones_total"] /
        tot_anual["gasto_nominal_millones_total"]
    )

    df_p = df_p[df_p["anio"].between(2016, 2024)].copy()
    out = df_p.merge(tot_anual[["anio", "deflactor"]], on="anio", how="left")
    out = out.dropna(subset=["deflactor"]).copy()
    out["gasto_real_millones"] = out["gasto_millones"] * out["deflactor"]

    return out[["anio", "pais", "gasto_real_millones"]].copy()


# ----------------------------------------------------------
# Q2 + Q3 · Peso y crecimiento por país
# ----------------------------------------------------------

def q2_q3_paises(path_gasto_pais: Path, path_gasto_total: Path,
                 top_k: int = 6) -> None:
    # Serie total REAL (todos los mercados)
    df_gt = pd.read_csv(path_gasto_total, parse_dates=["periodo"]).sort_values("periodo")

    # Serie REAL por país (ya usa 05c o deflactor, según el caso)
    df = _build_gasto_real_paises(path_gasto_pais, df_gt)

    if df.empty:
        print("⚠️ Q2/Q3: df de países vacío tras construir gasto real.")
        return

    # ---------------- Total REAL anual (denominador de shares) ----------------
    col_gr = _detect_col(df_gt.columns, ["gasto_real"])
    df_gt["anio"] = df_gt["periodo"].dt.year

    tot_anual = (
        df_gt.groupby("anio", as_index=False)[col_gr]
             .sum()
             .rename(columns={col_gr: "gasto_real_total_millones"})
    )

    # Solo países; el denominador viene del total real anual
    df_paises = df.copy()
    df_merged = df_paises.merge(tot_anual, on="anio", how="left")

    # Shares: proporción del total REAL (todos los mercados)
    df_merged["share"] = (
        df_merged["gasto_real_millones"] / df_merged["gasto_real_total_millones"]
    )

    # ---------------- Q2: peso anual por país (con COVID) ----------------
    q2 = (
        df_merged[["anio", "pais", "share"]]
        .sort_values(["anio", "pais"])
        .reset_index(drop=True)
    )
    q2_path = TBLDIR / "q2_peso_paises_share_anual.csv"
    q2.to_csv(q2_path, index=False, encoding="utf-8-sig")

    wide = q2.pivot(index="anio", columns="pais", values="share").sort_index()
    wide = wide[[p for p in STACK_ORDER if p in wide.columns]]

    fig, ax = plt.subplots(figsize=(12, 5.5))
    for pais in wide.columns:
        serie = wide[pais] * 100
        ax.plot(
            wide.index,
            serie,
            marker="o",
            lw=2.0,
            label=pais,
            color=COLOR_MAP_PAISES.get(pais, "#999999")
        )

    ax.set_xlabel("Año")
    ax.set_ylabel("Participación en el gasto real (%)")
    ax.set_ylim(0, 80)  # escala fija para lectura clara
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
    ax.set_title("Participación de los países en el gasto turístico real (Canarias, 2016–2024)")
    ax.grid(True, ls=":", alpha=0.5)

    _add_covid_band(ax, ymin=0, ymax=80)

    ax.legend(loc="upper left", frameon=False, ncol=3)
    fig.tight_layout()
    fig.savefig(FIGDIR / "q2_peso_paises_stack.png",  # mantenemos nombre
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    # ---------------- Q2_nocovid: line chart sin 2020–2021 ----------------
    q2_nc = q2[~q2["anio"].isin([2020, 2021])].copy()
    q2_nc_path = TBLDIR / "q2_peso_paises_share_anual_nocovid.csv"
    q2_nc.to_csv(q2_nc_path, index=False, encoding="utf-8-sig")

    wide_nc = q2_nc.pivot(index="anio", columns="pais", values="share").sort_index()
    wide_nc = wide_nc[[p for p in STACK_ORDER if p in wide_nc.columns]]

    fig, ax = plt.subplots(figsize=(12, 5.5))
    for pais in wide_nc.columns:
        serie = wide_nc[pais] * 100
        ax.plot(
            wide_nc.index,
            serie,
            marker="o",
            lw=2.0,
            label=pais,
            color=COLOR_MAP_PAISES.get(pais, "#999999")
        )

    ax.set_xlabel("Año")
    ax.set_ylabel("Participación en el gasto real (%)")
    ax.set_ylim(0, 80)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
    ax.set_title("Participación de los países en el gasto turístico real (sin 2020–2021)")
    ax.grid(True, ls=":", alpha=0.5)
    ax.legend(loc="upper left", frameon=False, ncol=3)

    # Nota metodológica dentro del área del gráfico
    ymin, ymax = ax.get_ylim()
    ax.text(
        wide_nc.index.min(),
        ymin + 0.02 * (ymax - ymin),
        "Nota: se excluyen 2020–2021 (distorsión por COVID-19)",
        ha="left", va="bottom", fontsize=8, color="#555555"
    )

    fig.tight_layout()
    fig.savefig(FIGDIR / "q2_peso_paises_stack_nocovid.png",  # mismo nombre
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    print(f"💾 q2 tablas → {q2_path}, {q2_nc_path}")
    print(f"📈 q2 figuras → {FIGDIR/'q2_peso_paises_stack.png'}, "
          f"{FIGDIR/'q2_peso_paises_stack_nocovid.png'}")

    # ---------------- Q3: CAGR (solo serie completa 2016–2024) ----------------
    def _compute_cagr(df_in: pd.DataFrame) -> pd.DataFrame:
        df_valid = df_in.dropna(subset=["gasto_real_millones"]).copy()

        rows = []
        for pais, sub in df_valid.groupby("pais"):
            sub = sub.sort_values("anio")
            sub_pos = sub[sub["gasto_real_millones"] > 0].copy()
            if len(sub_pos) < 2:
                continue

            y0 = int(sub_pos.iloc[0]["anio"])
            yT = int(sub_pos.iloc[-1]["anio"])
            v0 = float(sub_pos.iloc[0]["gasto_real_millones"])
            vT = float(sub_pos.iloc[-1]["gasto_real_millones"])
            n_years = yT - y0
            if n_years <= 0:
                continue

            cagr = (vT / v0) ** (1.0 / n_years) - 1.0
            rows.append({"pais": pais, "cagr": cagr})

        if not rows:
            return pd.DataFrame(columns=["pais", "cagr"])
        return pd.DataFrame(rows).sort_values("cagr", ascending=False)

    q3 = _compute_cagr(df_paises)
    q3 = q3[q3["pais"].isin(STACK_ORDER)].copy()
    if top_k is not None:
        q3 = q3.head(top_k)
    q3_path = TBLDIR / "q3_cagr_paises.csv"
    q3.to_csv(q3_path, index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(9, 5.5))
    q3_plot = q3.sort_values("cagr", ascending=True)
    bars = ax.barh(
        q3_plot["pais"],
        q3_plot["cagr"] * 100,
        color=[COLOR_MAP_PAISES.get(p, "#999999") for p in q3_plot["pais"]]
    )
    ax.set_xlabel("Crecimiento anual compuesto (%)")
    ax.set_title("Crecimiento real del gasto turístico por país (CAGR)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.1f}%"))
    ax.grid(True, axis="x", ls=":", alpha=0.5)
    ax.bar_label(bars, fmt="%.1f%%", padding=3)

    fig.tight_layout()
    fig.savefig(FIGDIR / "q3_cagr_paises.png",
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    print(f"💾 q3 tabla  → {q3_path}")
    print(f"📈 q3 figura → {FIGDIR/'q3_cagr_paises.png'}")
    print("✅ [Q3] CAGR por país calculado y guardado")


# ----------------------------------------------------------
# Q4 · Gasto medio real por turista según país
# ----------------------------------------------------------

def q4_gasto_medio_paises(path_gasto_pais: Path, path_turistas_pais: Path,
                          path_gasto_total: Path, top_k: int = 10) -> None:
    df_gt = pd.read_csv(path_gasto_total, parse_dates=["periodo"]).sort_values("periodo")
    df_p = _build_gasto_real_paises(path_gasto_pais, df_gt)

    df_t = pd.read_csv(path_turistas_pais)
    col_anio_t = _detect_col(df_t.columns, ["anio", "ano", "year"])
    col_pais_t = _detect_col(df_t.columns, ["pais", "país"])
    col_t = _detect_col(df_t.columns, ["turistas"])
    df_t = df_t.rename(columns={col_anio_t: "anio", col_pais_t: "pais", col_t: "turistas"})

    df_p = df_p[df_p["pais"] != "Total"].copy()

    merged = (
        df_p.merge(df_t, on=["anio", "pais"], how="inner")
            .query("anio >= 2016 and anio <= 2024")
            .copy()
    )

    if merged.empty:
        print("⚠️ Q4: merged vacío, revisa coherencia entre gasto y turistas por país.")
        return

    merged["gasto_medio_real_euros"] = (
        merged["gasto_real_millones"] * 1_000_000 / merged["turistas"]
    )

    # --------- Con COVID (media 2016–2024) ----------
    resumen = (
        merged.groupby("pais", as_index=False)["gasto_medio_real_euros"]
              .mean()
              .sort_values("gasto_medio_real_euros", ascending=False)
    )

    resumen_top = resumen.head(top_k).copy()
    resumen_top = resumen_top[resumen_top["pais"].isin(STACK_ORDER)].copy()
    resumen_top.to_csv(TBLDIR / "q4_gasto_medio_real_paises.csv",
                       index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(9, 5.5))
    orden = resumen_top.sort_values("gasto_medio_real_euros", ascending=True)
    bars = ax.barh(
        orden["pais"],
        orden["gasto_medio_real_euros"],
        color=[COLOR_MAP_PAISES.get(p, "#999999") for p in orden["pais"]]
    )
    ax.set_xlabel("Euros por turista (media 2016–2024)")
    ax.set_title("Gasto medio real por turista según país de residencia")
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", "."))
    )
    ax.grid(True, axis="x", ls=":", alpha=0.5)

    ax.bar_label(
        bars,
        labels=[f"{v:,.0f} €".replace(",", ".") for v in orden["gasto_medio_real_euros"]],
        padding=3
    )

    fig.tight_layout()
    fig.savefig(FIGDIR / "q4_gasto_medio_real_paises.png",
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    # --------- Sin COVID (excluir 2020–2021) ----------
    merged_nc = merged[~merged["anio"].isin([2020, 2021])].copy()
    resumen_nc = (
        merged_nc.groupby("pais", as_index=False)["gasto_medio_real_euros"]
                 .mean()
                 .sort_values("gasto_medio_real_euros", ascending=False)
    )
    resumen_nc_top = resumen_nc.head(top_k)
    resumen_nc_top = resumen_nc_top[resumen_nc_top["pais"].isin(STACK_ORDER)].copy()
    resumen_nc_top.to_csv(TBLDIR / "q4_gasto_medio_real_paises_nocovid.csv",
                          index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(9, 5.5))
    orden_nc = resumen_nc_top.sort_values("gasto_medio_real_euros", ascending=True)
    bars_nc = ax.barh(
        orden_nc["pais"],
        orden_nc["gasto_medio_real_euros"],
        color=[COLOR_MAP_PAISES.get(p, "#999999") for p in orden_nc["pais"]]
    )
    ax.set_xlabel("Euros por turista (media 2016–2024, sin 2020–2021)")
    ax.set_title("Gasto medio real por turista según país (sin 2020–2021)")
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", "."))
    )
    ax.grid(True, axis="x", ls=":", alpha=0.5)

    ax.bar_label(
        bars_nc,
        labels=[f"{v:,.0f} €".replace(",", ".")
                for v in orden_nc["gasto_medio_real_euros"]],
        padding=3
    )

    fig.tight_layout()
    fig.savefig(FIGDIR / "q4_gasto_medio_real_paises_nocovid.png",
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    print(f"💾 q4 tablas → {TBLDIR/'q4_gasto_medio_real_paises.csv'}, "
          f"{TBLDIR/'q4_gasto_medio_real_paises_nocovid.csv'}")
    print(f"📈 q4 figuras → {FIGDIR/'q4_gasto_medio_real_paises.png'}, "
          f"{FIGDIR/'q4_gasto_medio_real_paises_nocovid.png'}")

    # --------- Small multiples (sin COVID) ----------
    sm = merged_nc[merged_nc["pais"].isin(STACK_ORDER)].copy()
    if sm.empty:
        return

    fig, axes = plt.subplots(1, len(STACK_ORDER),
                             figsize=(18, 3.5), sharey=True)
    fig.suptitle("Evolución del gasto turístico real por país (sin 2020–2021)",
                 fontsize=12)

    for ax, pais in zip(axes, STACK_ORDER):
        sub = sm[sm["pais"] == pais].sort_values("anio")
        if sub.empty:
            ax.set_axis_off()
            continue
        ax.plot(sub["anio"], sub["gasto_real_millones"],
                marker="o",
                color=COLOR_MAP_PAISES.get(pais, "#999999"),
                lw=1.8)
        ax.set_title(pais, fontsize=9)
        ax.grid(True, ls=":", alpha=0.4)
        ax.set_xlabel("")
        if ax is axes[0]:
            ax.set_ylabel("Gasto real (M€)")
        # marcar récord 2019 si existe
        if (sub["anio"] == 2019).any():
            y_2019 = sub.loc[sub["anio"] == 2019, "gasto_real_millones"].iloc[0]
            ax.annotate(
                "↑ Récord 2019",
                xy=(2019, y_2019),
                xytext=(2019, y_2019 * 1.05),
                arrowprops=dict(arrowstyle="->", lw=0.8),
                fontsize=7
            )

    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(FIGDIR / "q4_smallmultiples_paises.png",
                dpi=300, facecolor=PEARL_BG)
    plt.close(fig)

    print(f"📈 small multiples → {FIGDIR/'q4_smallmultiples_paises.png'}")


# ----------------------------------------------------------
# MAIN
# ----------------------------------------------------------

def main() -> None:
    print(">>> 06_figuras_preguntas_clave · JESUSCASTRODATA <<<")
    ap = argparse.ArgumentParser(description="Figuras para las preguntas clave 1–4")
    ap.add_argument("--gasto_total",
                    default="data/processed/gasto_turistico_real_2016_2024.csv")
    # Para Q1 usamos por defecto la serie anual agrupada de turistas (más robusta)
    ap.add_argument("--turistas_total",
                    default="data/processed/turistas_pais_anual_grouped.csv")
    ap.add_argument("--gasto_pais",
                    default="data/processed/gasto_real_pais_anual_2016_2024.csv")
    ap.add_argument("--turistas_pais",
                    # versión AGRUPADA (Alemania, Francia, Italia, Nórdicos, UK, Total)
                    default="data/processed/turistas_pais_anual_grouped.csv")
    ap.add_argument("--top_k", type=int, default=6)
    args = ap.parse_args()

    gasto_total = Path(args.gasto_total)
    turistas_total = Path(args.turistas_total)
    gasto_pais = Path(args.gasto_pais)
    turistas_pais = Path(args.turistas_pais)

    q1_gasto_medio_total(gasto_total, turistas_total)
    print("---- FIN Q1 ----")

    q2_q3_paises(gasto_pais, gasto_total, top_k=args.top_k)
    print("---- FIN Q2+Q3 ----")

    q4_gasto_medio_paises(gasto_pais, turistas_pais, gasto_total,
                          top_k=args.top_k)
    print("---- FIN Q4 ----")


if __name__ == "__main__":
    main()
