# ==============================================================
# 04b_sensibilidad_empalme.py  (v1.6 unificado con 04 v3.9.4)
# JESUSCASTRODATA · Sensibilidad del factor de empalme (2016↔2021)
# - Misma filosofía de parsing y filtros que 04_limpieza_ipc_canarias.py.
# - Compara varias políticas de cálculo de factor.
# - Exporta overlay 2019–2022 y tabla de factores.
# Uso:
#   python scripts/04b_sensibilidad_empalme.py
#   (opcional) --raw16 ... --raw21 ... --anchor-year 2019 --debug
# ==============================================================

from pathlib import Path
import pandas as pd, numpy as np, re, argparse, unicodedata, matplotlib.pyplot as plt

# ---------------- CLI ----------------
ap = argparse.ArgumentParser(description="Sensibilidad del empalme IPC 2016↔2021 (Canarias)")
ap.add_argument(
    "--raw16",
    default=r"data/raw/ipc_base_2016_2002_2021_canarias.csv",
    help="INE base 2016 (CSV con ;) – comunidad=Canarias, grupos=Índice general"
)
ap.add_argument(
    "--raw21",
    default=r"data/raw/ipc_base_2021_2022_2023_canarias.tsv",
    help="SDMX base 2021 (TSV) – territorio=Canarias, medidas=Índice IPC"
)
ap.add_argument(
    "--anchor-year",
    type=int,
    default=2019,
    help="Año ancla principal para políticas 'mean/median/trimmed/ols' (por defecto 2019)"
)
ap.add_argument(
    "--debug",
    action="store_true",
    help="Imprime info extra (dtypes y head de ipc16/ipc21)"
)
args = ap.parse_args()

# ---------------- Salidas (rutas relativas) ----------------
OUT_FIG = Path("output/figures/ipc_empalme_sensibilidad.png")
OUT_TAB = Path("output/tables/ipc_factores_sensibilidad.csv")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
OUT_TAB.parent.mkdir(parents=True, exist_ok=True)

# ---------------- Tema gráfico ----------------
PEARL_BG = "#FAF9F6"
plt.rcParams.update({
    "axes.facecolor": PEARL_BG,
    "figure.facecolor": PEARL_BG,
    "grid.color": "#D8D8D8",
    "axes.edgecolor": "#333",
    "axes.labelcolor": "#222",
    "xtick.color": "#222",
    "ytick.color": "#222",
    "font.family": "Segoe UI"
})

# ---------------- Utils (alineadas con 04) ----------------
def strip_accents(s: str) -> str:
    if s is None:
        return ""
    s = str(s)
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )

def normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
    def norm(c):
        c = strip_accents(c).lower().strip()
        c = re.sub(r"\s+", "_", c)
        return c
    return df.rename(columns=norm)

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

def parse_periodo_generic(s):
    s = str(s).strip()
    s = (
        s.replace("\u2013", "-").replace("\u2014", "-")
         .replace("\u2212", "-").replace("\u2011", "-")
         .replace("\u00A0", " ").replace("  ", " ")
    )
    m = re.match(r"^(\d{4})[Mm](\d{2})$", s)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), 1)
    m = re.match(r"^(\d{4})[-/](\d{1,2})$", s)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), 1)
    m = re.match(r"^(\d{1,2})[-/](\d{4})$", s)
    if m:
        mm = int(m.group(1)); yy = int(m.group(2))
        if 1 <= mm <= 12:
            return pd.Timestamp(yy, mm, 1)
    m = re.match(r"^([A-Za-z]{3})[-/](\d{2,4})$", s)
    if m:
        mon = strip_accents(m.group(1).lower())[:3]
        map_es = {
            "ene":1,"feb":2,"mar":3,"abr":4,"may":5,"jun":6,
            "jul":7,"ago":8,"sep":9,"oct":10,"nov":11,"dic":12
        }
        map_en = {
            "jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,
            "jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12
        }
        mm = map_es.get(mon) or map_en.get(mon)
        if mm:
            yy = int(m.group(2))
            if yy < 100:
                yy += 2000
            return pd.Timestamp(yy, mm, 1)
    return pd.NaT

def to_float_ine_eu(x):
    s = str(x).strip()
    if s == "" or s == "..":
        return pd.NA
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except Exception:
        return pd.NA

# ---------------- Loaders alineados con 04 ----------------
def load_base16(path_csv: Path) -> pd.DataFrame:
    df = normalize_cols(read_any(path_csv))
    # Geografía: Canarias
    df = df[
        df[[c for c in df.columns if "comunidades" in c][0]]
        .astype(str).map(strip_accents).str.lower()
        .str.contains("canarias", na=False)
    ]
    # ECOICOP: índice general / general / total
    df = df[
        df[[c for c in df.columns if "ecoicop" in c][0]]
        .astype(str).map(strip_accents).str.lower()
        .str.contains(r"\bindice\s*general\b|\bgeneral\b|\btotal\b", na=False, regex=True)
    ]
    # Tipo de dato: índice (no variación/media)
    tipo_col = [c for c in df.columns if "tipo" in c][0]
    tdd = df[tipo_col].astype(str).map(strip_accents).str.lower()
    df = df[
        tdd.str.contains(r"\bindice\b", na=False) &
        ~tdd.str.contains(r"\bvariacion\b|\bmedia\b", na=False)
    ]
    df["periodo"] = df["periodo"].apply(parse_periodo_generic)
    df["indice"] = df["total"].apply(to_float_ine_eu)
    df = (
        df[["periodo", "indice"]]
        .dropna()
        .drop_duplicates("periodo")
        .sort_values("periodo")
        .reset_index(drop=True)
    )
    return df

def load_base21(path_tsv: Path) -> pd.DataFrame:
    df = normalize_cols(read_any(path_tsv))
    req = {"time_period", "territorio", "medidas", "obs_value"}
    if not req.issubset(df.columns):
        raise SystemExit(
            "❌ Base-2021: faltan columnas obligatorias (time_period/territorio/medidas/obs_value)."
        )
    df = df[
        df["territorio"].astype(str).map(strip_accents).str.lower()
        .str.contains(r"\bcanarias\b", na=False)
    ]
    df = df[
        df["medidas"].astype(str).map(strip_accents).str.lower()
        .str.contains(r"\bindice\b", na=False)
    ]
    eco_col = "grupos_ecoicop" if "grupos_ecoicop" in df.columns else (
              "subgrupos_ecoicop" if "subgrupos_ecoicop" in df.columns else None)
    if eco_col:
        df = df[
            df[eco_col].astype(str).map(strip_accents).str.lower()
            .str.contains(r"\btotal\b|\bgeneral\b", na=False, regex=True)
        ]
    df["periodo"] = df["time_period"].apply(parse_periodo_generic)
    df["indice"] = pd.to_numeric(
        df["obs_value"].astype(str).str.replace(",", "."),
        errors="coerce"
    )
    df = (
        df[["periodo", "indice"]]
        .dropna()
        .drop_duplicates("periodo")
        .sort_values("periodo")
        .reset_index(drop=True)
    )
    return df

# ---------------- Carga ----------------
ipc16 = load_base16(Path(args.raw16))
ipc21 = load_base21(Path(args.raw21))

ipc16["periodo"] = pd.to_datetime(ipc16["periodo"])
ipc21["periodo"] = pd.to_datetime(ipc21["periodo"])

if args.debug:
    print("ipc16 dtypes:\n", ipc16.dtypes)
    print("ipc21 dtypes:\n", ipc21.dtypes)
    print("ipc16 head:\n", ipc16.head())
    print("ipc21 head:\n", ipc21.head())

# ---------------- Políticas de factor ----------------
def ratios_year(y: int) -> pd.Series:
    m = ipc16[ipc16["periodo"].dt.year == y].merge(
        ipc21[ipc21["periodo"].dt.year == y],
        on="periodo",
        suffixes=("_16", "_21")
    )
    r = (
        m["indice_16"] / m["indice_21"]
    ).astype(float).replace([np.inf, -np.inf], np.nan).dropna()
    return r

def factor(policy: str):
    ay = args.anchor_year
    if policy == "median_anchor":
        r = ratios_year(ay);  return float(r.median()), f"mediana-{ay}"
    if policy == "trimmed_anchor":
        r = ratios_year(ay).sort_values(); n = len(r); k = int(np.floor(0.2 * n))
        core = r.iloc[k:n-k] if n - 2*k > 0 else r
        return float(core.mean()), f"media-rec-20%-{ay}"
    if policy == "mean_anchor":
        r = ratios_year(ay);  return float(r.mean()), f"media-{ay}"
    if policy == "ols_anchor":
        m = ipc16[ipc16["periodo"].dt.year == ay].merge(
            ipc21[ipc21["periodo"].dt.year == ay],
            on="periodo",
            suffixes=("_16", "_21")
        )
        y = m["indice_21"].to_numpy(float)
        x = m["indice_16"].to_numpy(float)
        return float(np.dot(x, y) / np.dot(y, y)), f"ols-{ay}"
    if policy == "q42021":
        # fallback simple: media Q4 2021 (evita un solo mes problemático)
        m16 = ipc16[
            (ipc16["periodo"] >= "2021-10-01") &
            (ipc16["periodo"] <= "2021-12-01")
        ]
        m21 = ipc21[
            (ipc21["periodo"] >= "2021-10-01") &
            (ipc21["periodo"] <= "2021-12-01")
        ]
        m = m16.merge(m21, on="periodo", suffixes=("_16", "_21"))
        if m.empty:
            raise ValueError("sin solape en Q4 2021")
        return float(m["indice_16"].mean() / m["indice_21"].mean()), "media-Q4-2021"
    if policy == "dic2021":
        p = pd.Timestamp("2021-12-01")
        v16 = ipc16.loc[ipc16["periodo"] == p, "indice"]
        v21 = ipc21.loc[ipc21["periodo"] == p, "indice"]
        if v16.empty or v21.empty:
            raise ValueError("dic-2021 no disponible en alguna base")
        return float(v16.iloc[0] / v21.iloc[0]), "dic-2021"
    raise ValueError(policy)

pols = [
    "median_anchor",
    "trimmed_anchor",
    "mean_anchor",
    "ols_anchor",
    "q42021",
    "dic2021"
]

# ---------------- Construcción y overlay ----------------
rows = []
fig, ax = plt.subplots(figsize=(12.5, 5.6))

for p in pols:
    try:
        f, src = factor(p)
        # Reescalar base-2021
        ipc21_adj = ipc21.copy()
        ipc21_adj["indice_2016base"] = ipc21_adj["indice"] * f
        # Empalme 2021-12 / 2022-01
        a = ipc16[ipc16["periodo"] <= pd.Timestamp("2021-12-01")][
            ["periodo", "indice"]
        ].rename(columns={"indice": "indice_2016base"})
        b = ipc21_adj[ipc21_adj["periodo"] >= pd.Timestamp("2022-01-01")][
            ["periodo", "indice_2016base"]
        ]
        final = pd.concat([a, b]).sort_values("periodo")
        # Recorte 2019–2022 para comparar la zona sensible del empalme
        final = final[
            (final["periodo"] >= "2019-01-01") &
            (final["periodo"] <= "2022-12-01")
        ]
        if final.empty:
            print(f"⚠️ {p}: serie vacía; salto.")
            continue
        # sanity mínima de escala
        if final["indice_2016base"].mean() < 20:
            print(
                f"⚠️ {p}: fuera de escala (media≈{final['indice_2016base'].mean():.2f}); "
                "revisar loaders."
            )
            continue
        ax.plot(final["periodo"], final["indice_2016base"], lw=1.2, label=p)
        rows.append({
            "policy": p,
            "factor": round(float(f), 6),
            "source": src,
            "mean_2022": float(
                final[final["periodo"].dt.year == 2022]["indice_2016base"].mean()
            ),
            "n_puntos": int(len(final))
        })
    except Exception as e:
        print(f"❌ {p}: {e}")

ax.axvline(pd.Timestamp("2022-01-01"), linestyle="--", alpha=0.6)
ax.set_title("Sensibilidad del empalme (2019–2022)")
ax.set_xlabel("Periodo")
ax.set_ylabel("Índice (2016=100)")
ax.grid(True, linestyle=":", alpha=0.6)
handles, labels = ax.get_legend_handles_labels()
if labels:
    ax.legend(frameon=False, ncol=2, fontsize=9)
fig.tight_layout()
fig.savefig(OUT_FIG, dpi=300, facecolor=PEARL_BG)
print("🖼️ Overlay →", OUT_FIG)

if rows:
    pd.DataFrame(rows).sort_values("policy").to_csv(
        OUT_TAB, index=False, encoding="utf-8-sig"
    )
    print("📄 Factores →", OUT_TAB)
else:
    print("⚠️ No se generó tabla (todas las políticas fallaron).")
