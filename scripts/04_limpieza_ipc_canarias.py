# ==============================================================
# 04_limpieza_ipc_canarias.py (v3.9.4-anchor2019)
# JESUSCASTRODATA · IPC Canarias 2016–2022 (empalme base 2016↔2021)
# - Parser fechas robusto: YYYY-MM, YYYY/MM, YYYYMmm, MM/YYYY, MM-YYYY,
#   Mon-YY / Mon-YYYY (ES/EN) y normalización de guiones Unicode.
# - Carga base-2021 robusta (grupos_ecoicop o subgrupos_ecoicop).
# - Factor de empalme ANCLADO en un año (por defecto 2019).
# - Exporta serie mensual (full y 2016–2022), anual (sin YoY) y dos figuras.
# - Gráfico de validación del anclaje con marcadores (si --diag).
# ==============================================================

from pathlib import Path
from datetime import datetime
import pandas as pd, numpy as np, re, json, argparse, unicodedata, matplotlib.pyplot as plt
import sys

# ---------------- CLI ----------------
ap = argparse.ArgumentParser(description="IPC Canarias: limpieza + empalme base 2016↔2021")
ap.add_argument("--raw16", default=r"data/raw/ipc_base_2016_2002_2021_canarias.csv",
                help="INE clásico base 2016 (CSV con ;) – comunidad=Canarias, grupos=Índice general")
ap.add_argument("--raw21", default=r"data/raw/ipc_base_2021_2022_2023_canarias.tsv",
                help="SDMX/ISTAC base 2021 (TSV) – territorio=Canarias, medidas=Índice IPC")
ap.add_argument("--exclude-months", default="2021-12",
                help="Meses a EXCLUIR del cálculo del factor (AAAA-MM, separados por coma)")
ap.add_argument("--ecoicop", default="indice general",
                help="Etiqueta ECOICOP del agregado general (para base-2016)")
ap.add_argument("--anchor-year", type=int, default=2019,
                help="Año ANCLA para calcular el factor de empalme (por defecto 2019)")
ap.add_argument("--validate", action="store_true", help="Exporta tabla anual (2016–2022) sin YoY")
ap.add_argument("--diag", action="store_true", help="Gráfico de validación del empalme (meses del año ancla)")
ap.add_argument("--debug", action="store_true", help="Imprime categorías únicas clave para debug")
args = ap.parse_args()
EXCL = {m.strip() for m in args.exclude_months.split(",") if m.strip()}

# ---------------- Salidas (RUTAS RELATIVAS) ----------------
OUT_M_FULL = Path("data/processed/ipc_canarias_2016base_mensual_full.csv")
OUT_M      = Path("data/processed/ipc_canarias_2016base_mensual_2016_2022.csv")
OUT_A      = Path("data/processed/ipc_canarias_2016base_anual_2016_2022.csv")
OUT_QA     = Path("output/tables/qa_ipc_canarias.json")
OUT_FIG    = Path("output/figures/ipc_canarias_indice_2016_2022.png")
OUT_DIAG   = Path("output/figures/ipc_empalme_validacion_anchor.png")
for p in [OUT_M_FULL.parent, OUT_M.parent, OUT_A.parent, OUT_QA.parent, OUT_FIG.parent, OUT_DIAG.parent]:
    p.mkdir(parents=True, exist_ok=True)

# ---------------- Tema gráfico ----------------
PEARL_BG = "#FAF9F6"
plt.rcParams.update({
    "axes.facecolor": PEARL_BG, "figure.facecolor": PEARL_BG,
    "grid.color": "#DDD", "axes.edgecolor": "#333", "axes.labelcolor": "#222",
    "xtick.color": "#222", "ytick.color": "#222", "font.family": "Segoe UI"
})

# ---------------- Utils ----------------
def strip_accents(s: str) -> str:
    if s is None: return ""
    s = str(s)
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
    def norm(c):
        c = strip_accents(c).lower().strip()
        c = re.sub(r"\s+", "_", c)
        return c
    return df.rename(columns=norm)

def parse_periodo_generic(s):
    """
    Acepta:
      - YYYY-M(M), YYYY/M(M), YYYYMmm (2016M01)
      - M(M)/YYYY, M(M)-YYYY
      - Mon-YY / Mon-YYYY (ES: Ene..Dic, EN: Jan..Dec)
      - Normaliza guiones Unicode y espacios duros
    """
    s = str(s).strip()
    s = (s.replace("\u2013", "-").replace("\u2014", "-")
           .replace("\u2212", "-").replace("\u2011", "-")
           .replace("\u00A0", " ").replace("  ", " "))

    # YYYY M formats
    m = re.match(r"^(\d{4})[Mm](\d{2})$", s)
    if m: return pd.Timestamp(int(m.group(1)), int(m.group(2)), 1)
    m = re.match(r"^(\d{4})[-/](\d{1,2})$", s)
    if m: return pd.Timestamp(int(m.group(1)), int(m.group(2)), 1)

    # MM/YYYY or MM-YYYY
    m = re.match(r"^(\d{1,2})[-/](\d{4})$", s)
    if m:
        mm = int(m.group(1)); yy = int(m.group(2))
        if 1 <= mm <= 12: return pd.Timestamp(yy, mm, 1)

    # Mon-YY or Mon-YYYY (ES/EN)
    m = re.match(r"^([A-Za-z]{3})[-/](\d{2,4})$", s)
    if m:
        mon = strip_accents(m.group(1).lower())[:3]
        map_es = {"ene":1,"feb":2,"mar":3,"abr":4,"may":5,"jun":6,"jul":7,"ago":8,"sep":9,"oct":10,"nov":11,"dic":12}
        map_en = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}
        mm = map_es.get(mon) or map_en.get(mon)
        if mm:
            yy = int(m.group(2))
            if yy < 100: yy += 2000
            return pd.Timestamp(yy, mm, 1)

    return pd.NaT

def to_float_ine_eu(x):
    s = str(x).strip()
    if s == "" or s == "..": return pd.NA
    s = s.replace(".", "").replace(",", ".")
    try: return float(s)
    except: return pd.NA

def read_any(path: Path) -> pd.DataFrame:
    last_exc = None
    for sep in [";", "\t", ","]:
        try:
            df = pd.read_csv(path, sep=sep, encoding="utf-8-sig", engine="python")
            if df.shape[1] > 1:
                return df
        except Exception as e:
            last_exc = e
            continue
    raise SystemExit(f"❌ No se pudo leer {path}: {last_exc}")

# ---------------- Base 2016 ----------------
def load_base16(path_csv: Path):
    df = normalize_cols(read_any(path_csv))
    geo_col  = [c for c in df.columns if "comunidades" in c][0]
    group_col= [c for c in df.columns if "ecoicop" in c][0]
    tipo_col = [c for c in df.columns if "tipo" in c][0]
    if args.debug:
        print("[DEBUG16] columnas:", df.columns.tolist()[:8], "…")

    # 1) Geografía
    geo = df[geo_col].astype(str).map(strip_accents).str.lower()
    df = df[geo.str.contains("canarias", na=False)].copy()

    # 2) ECOICOP
    grp = df[group_col].astype(str).map(strip_accents).str.lower()
    eco_pat = rf"\bindice\s*general\b|\bgeneral\b|\btotal\b|{re.escape(args.ecoicop)}"
    df = df[grp.str.contains(eco_pat, na=False)].copy()

    # 3) Tipo de dato
    tdd = df[tipo_col].astype(str).map(strip_accents).str.lower()
    df = df[tdd.str.contains(r"\bindice\b", na=False) & ~tdd.str.contains(r"\bvariacion\b|\bmedia\b", na=False)].copy()

    # 4) Parseos
    df["periodo"] = df["periodo"].apply(parse_periodo_generic)
    df["indice"]  = df["total"].apply(to_float_ine_eu)

    df = df[["periodo","indice"]].dropna().drop_duplicates("periodo").sort_values("periodo")
    if args.debug and not df.empty:
        print(f"[DEBUG16] rango: {df['periodo'].min().date()} → {df['periodo'].max().date()} | n={len(df)}")
    return df

# ---------------- Base 2021 ----------------
def load_base21(path_tsv: Path):
    df = normalize_cols(read_any(path_tsv))
    if args.debug:
        print("[DEBUG21] columnas:", df.columns.tolist())

    # Territorio y medidas
    terr = df.get("territorio")
    meds = df.get("medidas")
    if terr is None or meds is None:
        raise SystemExit("❌ Base-2021: faltan columnas 'territorio' o 'medidas' tras normalizar.")

    terr_n = terr.astype(str).map(strip_accents).str.lower()
    med_n  = meds.astype(str).map(strip_accents).str.lower()
    df = df[terr_n.str.contains(r"\bcanarias\b", na=False)].copy()
    df = df[med_n.str.contains(r"\bindice\b", na=False)].copy()  # Índice de Precios de Consumo (no tasas)

    # ECOICOP: acepta grupos_ecoicop o subgrupos_ecoicop
    eco_col = "grupos_ecoicop" if "grupos_ecoicop" in df.columns else ("subgrupos_ecoicop" if "subgrupos_ecoicop" in df.columns else None)
    if eco_col:
        eco_n = df[eco_col].astype(str).map(strip_accents).str.lower()
        df = df[eco_n.str.contains(r"\btotal\b|\bgeneral\b", na=False)].copy()

    # Parseo periodo + valor
    if "time_period" not in df.columns:
        raise SystemExit("❌ Base-2021: falta columna 'TIME_PERIOD' (normalizada como 'time_period').")
    df["periodo"] = df["time_period"].apply(parse_periodo_generic)

    if "obs_value" not in df.columns:
        raise SystemExit("❌ Base-2021: falta columna 'OBS_VALUE' (normalizada como 'obs_value').")
    df["indice"] = pd.to_numeric(df["obs_value"].astype(str).str.replace(",", "."), errors="coerce")

    df = df[["periodo","indice"]].dropna().drop_duplicates("periodo").sort_values("periodo")

    # Diagnóstico
    if df.empty and args.debug:
        tp = normalize_cols(read_any(path_tsv))["time_period"].astype(str).head(12).tolist()
        print("[DEBUG21] Muestra TIME_PERIOD (primeras 12):", tp)
        print("[DEBUG21] Tip: el parser soporta 'MM/YYYY', 'YYYY-MM', 'Ene-YY' y 'Jan-YY'.")
    if args.debug and not df.empty:
        print(f"[DEBUG21] rango: {df['periodo'].min().date()} → {df['periodo'].max().date()} | n={len(df)}")

    return df

# ---------------- Overlap & factor ----------------
def overlap_info(a16, a21):
    m = a16.merge(a21, on="periodo", suffixes=("_16","_21"))
    if m.empty:
        print("ℹ️ No hay solape de meses entre base-2016 y base-2021.")
        return None
    mm_min, mm_max = m["periodo"].min().date(), m["periodo"].max().date()
    print(f"ℹ️ Solape total disponible: {mm_min} → {mm_max} ({len(m)} meses)")
    return m

def robust_factor_anchor(a16: pd.DataFrame, a21: pd.DataFrame,
                         exclude_ym: set[str] = None, anchor_year: int = 2019) -> float:
    """
    Calcula el factor 2021→2016 anclando en un año concreto (mediana de ratios de ese año).
    Excluye meses listados en exclude_ym (formato 'YYYY-MM').
    """
    m = a16.merge(a21, on="periodo", suffixes=("_16","_21"))
    if exclude_ym:
        m = m[~m["periodo"].dt.strftime("%Y-%m").isin(exclude_ym)]
    m = m[m["periodo"].dt.year == anchor_year]

    if m.empty:
        raise SystemExit(
            f"❌ No hay solape en el año ancla {anchor_year}. "
            "Acciones: cambie --anchor-year, quite exclusiones, o use un TSV con ese año."
        )

    ratios = (m["indice_16"] / m["indice_21"]).astype(float).replace([np.inf, -np.inf], np.nan).dropna()
    if ratios.empty:
        raise SystemExit("❌ No se pudo calcular el factor (ratios vacíos/no numéricos). Revise filtros y columnas.")
    return float(np.nanmedian(ratios))

# ---------------- Proceso ----------------
print("📥 Leyendo base 2016…")
ipc16 = load_base16(Path(args.raw16))
print(f"✓ {len(ipc16)} filas base 2016 ({ipc16['periodo'].min().date()} → {ipc16['periodo'].max().date()})")

print("📥 Leyendo base 2021…")
ipc21 = load_base21(Path(args.raw21))
if len(ipc21):
    print(f"✓ {len(ipc21)} filas base 2021 ({ipc21['periodo'].min().date()} → {ipc21['periodo'].max().date()})")
else:
    print("⚠ Base 2021 vacía tras filtros/parseo.")

# Info de solape (global)
_ = overlap_info(ipc16, ipc21)

# Factor (anclado en --anchor-year)
factor = robust_factor_anchor(ipc16.rename(columns={"indice":"indice_16"}),
                              ipc21.rename(columns={"indice":"indice_21"}),
                              EXCL, args.anchor_year)
print(f"🔗 Factor 2021→2016 (anclado {args.anchor_year}) = {factor:.6f}")

# Aplicar factor y empalmar (corte natural 2021/12 → 2022/01)
ipc21_scaled = ipc21.copy()
ipc21_scaled["indice_2016base"] = ipc21_scaled["indice"] * factor
part_a = ipc16[ipc16["periodo"] <= pd.Timestamp("2021-12-01")][["periodo","indice"]].rename(columns={"indice":"indice_2016base"})
part_b = ipc21_scaled[ipc21_scaled["periodo"] >= pd.Timestamp("2022-01-01")][["periodo","indice_2016base"]]
ipc = pd.concat([part_a, part_b], ignore_index=True).sort_values("periodo")

# Export mensual (full y recorte 2016–2022)
ipc.to_csv(OUT_M_FULL, index=False, encoding="utf-8-sig")
ipc_2016_2022 = ipc[(ipc["periodo"] >= "2016-01-01") & (ipc["periodo"] <= "2022-12-01")].copy()
ipc_2016_2022.to_csv(OUT_M, index=False, encoding="utf-8-sig")
print(f"💾 Serie mensual (full) → {OUT_M_FULL}")
print(f"💾 Serie mensual 2016–2022 → {OUT_M}")

# Serie anual (sin YoY) si --validate
if args.validate:
    tmp = ipc_2016_2022.copy()
    tmp["anio"] = tmp["periodo"].dt.year
    anual = tmp.groupby("anio", as_index=False)["indice_2016base"].mean().rename(columns={"indice_2016base":"indice_media_anual"})
    anual.to_csv(OUT_A, index=False, encoding="utf-8-sig")
    print(f"💾 Serie anual 2016–2022 → {OUT_A}")

# Figura principal
last_year = int(ipc_2016_2022["periodo"].dt.year.max()) if not ipc_2016_2022.empty else int(ipc["periodo"].dt.year.max())
fig, ax = plt.subplots(figsize=(12,5))
ax.plot(ipc["periodo"], ipc["indice_2016base"], lw=2)
ax.set(title=f"IPC mensual Canarias (2016–{last_year}, base 2016=100)",
       xlabel="Periodo", ylabel="Índice (2016=100)")
ax.grid(True, ls=":")
fig.tight_layout()
fig.savefig(OUT_FIG, dpi=300, facecolor=PEARL_BG)
print(f"📈 Figura guardada → {OUT_FIG}")

# Diagrama de validación (solo meses del año ancla) — con marcadores
if args.diag:
    m_anchor = ipc16.merge(ipc21_scaled, on="periodo", how="inner", suffixes=("_16","_21"))
    m_anchor = m_anchor[m_anchor["periodo"].dt.year == args.anchor_year].copy()

    if not m_anchor.empty:
        m_anchor = m_anchor.sort_values("periodo")
        fig2, ax2 = plt.subplots(figsize=(12, 5))

        # Serie base 2016 (azul) con marcadores circulares
        ax2.plot(
            m_anchor["periodo"], m_anchor["indice_16"],
            marker="o", linestyle="-", linewidth=2, markersize=5,
            label=f"Base 2016 · {args.anchor_year}", zorder=3
        )

        # Serie base 2021 escalada (naranja) con marcadores cuadrados
        ax2.plot(
            m_anchor["periodo"], m_anchor["indice_2016base"],
            marker="s", linestyle="--", linewidth=2, markersize=5,
            label=f"Base 2021 escalada · {args.anchor_year}", zorder=2
        )

        ax2.set(
            title=f"Validación empalme {args.anchor_year}",
            xlabel="Periodo", ylabel="Índice (2016=100)"
        )
        ax2.legend()
        ax2.grid(True, ls=":")
        fig2.tight_layout()
        fig2.savefig(OUT_DIAG, dpi=300, facecolor=PEARL_BG)
        print(f"🧪 Gráfico de validación (ancla {args.anchor_year}) → {OUT_DIAG}")
    else:
        print(f"🛈 Sin gráfico de validación: no hay solape en {args.anchor_year} tras filtros/exclusiones.")

# QA
qa = {
    "timestamp": datetime.now().isoformat(),
    "fuentes": [args.raw16, args.raw21],
    "exclude_months": sorted(list(EXCL)),
    "anchor_year": int(args.anchor_year),
    "factor_empalme": round(float(factor), 6),
    "rango_full": [str(ipc['periodo'].min())[:10], str(ipc['periodo'].max())[:10]],
    "rango_recorte_2016_2022": (
        str(ipc_2016_2022['periodo'].min())[:10] if not ipc_2016_2022.empty else None,
        str(ipc_2016_2022['periodo'].max())[:10] if not ipc_2016_2022.empty else None
    ),
    "n_meses_full": int(len(ipc)),
    "n_meses_recorte": int(len(ipc_2016_2022)),
    "valores_positivos": bool((ipc['indice_2016base'] > 0).all())
}
with open(OUT_QA, "w", encoding="utf-8") as fh:
    json.dump(qa, fh, ensure_ascii=False, indent=2)
print(f"🧪 QA → {OUT_QA}\n✅ Proceso completado correctamente.")

