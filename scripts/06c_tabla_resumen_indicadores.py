# ==============================================================
# 06c_tabla_resumen_indicadores.py
# JESUSCASTRODATA · Tabla resumen de indicadores clave por país
# --------------------------------------------------------------
# Objetivo:
#   - Leer la serie anual de gasto REAL por país (deflactado).
#   - (Opcional) Leer el peso relativo de cada país en 2024 desde q2
#     solo para QA.
#   - Calcular:
#       * CAGR real 2016–2024 (%)
#       * Peso en el gasto real 2024 (%) respecto al TOTAL real
#         (si está disponible) o respecto al subset de países.
#       * Delta de gasto real 2016–2024 (M€ reales)
#   - Construir una tabla tipo "executive summary" por mercados foco.
#   - Añadir DOS filas agregadas:
#       * "Total mercados foco" (solo 5 mercados clave).
#       * "Total gasto turístico (todos los mercados)" usando la serie
#         deflactada total (gasto_turistico_real_2016_2024.csv).
#   - QA: comparar los pesos 2024 calculados aquí con los de
#         output/tables/q2_peso_paises_share_anual.csv.
#
# Entradas esperadas:
#   data/processed/gasto_real_pais_deflactado_2016_2024.csv
#       columnas: anio, pais, gasto_millones, ipc_base2019, deflator, gasto_real_millones
#
#   output/tables/q2_peso_paises_share_anual.csv
#       columnas típicas: anio, pais, share (en proporción 0–1 o en %)
#
#   data/processed/gasto_turistico_real_2016_2024.csv  (total real mensual)
#       columnas: periodo, gasto_real, ...
#
# Salidas:
#   output/tables/tabla_resumen_indicadores.csv
#   output/tables/tabla_resumen_indicadores.md
#   output/tables/tabla_resumen_indicadores_qa_pesos.csv  (QA pesos 2024)
#
# Uso:
#   (turismo) python scripts/06c_tabla_resumen_indicadores.py
# ==============================================================

from pathlib import Path
import sys

import numpy as np
import pandas as pd

# ----------------- Rutas -----------------

ROOT = Path(__file__).resolve().parents[1]

# ⚠️ Fichero deflactado por país (mercados foco)
GASTO_PAISES = ROOT / "data/processed/gasto_real_pais_deflactado_2016_2024.csv"
PESOS_PAISES = ROOT / "output/tables/q2_peso_paises_share_anual.csv"

# Gasto real total (deflactado) para la fila macro de "todos los mercados"
GASTO_TOTAL_REAL = ROOT / "data/processed/gasto_turistico_real_2016_2024.csv"

OUT_CSV = ROOT / "output/tables/tabla_resumen_indicadores.csv"
OUT_MD  = ROOT / "output/tables/tabla_resumen_indicadores.md"
OUT_QA  = ROOT / "output/tables/tabla_resumen_indicadores_qa_pesos.csv"

MERCADOS_FOCO = ["Francia", "Italia", "Países Nórdicos", "Reino Unido", "Alemania"]


# ----------------- Utilidades -----------------


def detectar_columna(df, posibles):
    """Devuelve el nombre de la primera columna encontrada en 'posibles'."""
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in posibles:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    raise KeyError(f"No se encontró ninguna de las columnas esperadas: {posibles}")


def cargar_gasto():
    if not GASTO_PAISES.exists():
        print(f"[ERROR] No se encontró el archivo de gasto: {GASTO_PAISES}")
        sys.exit(1)

    df = pd.read_csv(GASTO_PAISES)

    col_anio = detectar_columna(df, ["anio", "year", "periodo"])
    col_pais = detectar_columna(df, ["pais", "country"])
    # Preferimos explícitamente la real si existe
    col_gasto = detectar_columna(
        df,
        ["gasto_real_millones", "gasto_millones", "valor"]
    )

    df = df[[col_anio, col_pais, col_gasto]].rename(
        columns={col_anio: "anio", col_pais: "pais", col_gasto: "gasto_millones"}
    )

    # Asegurar tipos
    df["anio"] = df["anio"].astype(int)
    df["gasto_millones"] = df["gasto_millones"].astype(float)

    return df


def cargar_pesos():
    """
    Carga los pesos anuales por país desde q2.

    La columna de peso puede venir:
      - en proporción (0–1), o
      - en porcentaje (0–100).

    Se normaliza a porcentaje (0–100).
    """
    if not PESOS_PAISES.exists():
        print(f"[WARN] No se encontró el archivo de pesos: {PESOS_PAISES}")
        print("       La QA de pesos 2024 no se podrá realizar.")
        return None

    df = pd.read_csv(PESOS_PAISES)

    col_anio = detectar_columna(df, ["anio", "year", "periodo"])
    col_pais = detectar_columna(df, ["pais", "country"])
    col_share = detectar_columna(df, ["share", "peso", "peso_pct"])

    df = df[[col_anio, col_pais, col_share]].rename(
        columns={col_anio: "anio", col_pais: "pais", col_share: "peso_pct"}
    )
    df["anio"] = df["anio"].astype(int)
    df["peso_pct"] = df["peso_pct"].astype(float)

    # Si vienen en proporción (máximo <= 1), escalar a porcentaje
    max_share = df["peso_pct"].max()
    if max_share <= 1.01:
        df["peso_pct"] = df["peso_pct"] * 100.0
        print(
            f"ℹ️ Escalando 'peso_pct' de proporción (0–1) a porcentaje (0–100). "
            f"max={max_share:.3f}"
        )

    return df


def obtener_gasto_total_real_anual():
    """
    Devuelve un DataFrame anual con el gasto real total:
      columnas: ano, gasto_real
    usando data/processed/gasto_turistico_real_2016_2024.csv.
    """
    if not GASTO_TOTAL_REAL.exists():
        print(f"[WARN] No se encontró el archivo de gasto total real: {GASTO_TOTAL_REAL}")
        return None

    df = pd.read_csv(GASTO_TOTAL_REAL)

    if "periodo" not in df.columns or "gasto_real" not in df.columns:
        print("[WARN] El archivo de gasto total real no tiene columnas 'periodo' y 'gasto_real'.")
        return None

    df["ano"] = df["periodo"].astype(str).str.slice(0, 4).astype(int)
    anual = df.groupby("ano", as_index=False)["gasto_real"].sum()
    return anual


def calcular_cagr_total_real_desde_total():
    """
    Usa data/processed/gasto_turistico_real_2016_2024.csv para calcular:
      - CAGR real total (todos los mercados) entre el primer y el último año.
      - Delta de gasto real total (M€ reales) entre esos años.

    Devuelve (cagr_pct, anio_min, anio_max, delta_millones) o (None, None, None, None).
    """
    if not GASTO_TOTAL_REAL.exists():
        print(f"[WARN] No se encontró el archivo de gasto total real: {GASTO_TOTAL_REAL}")
        return None, None, None, None

    df = pd.read_csv(GASTO_TOTAL_REAL)

    if "periodo" not in df.columns or "gasto_real" not in df.columns:
        print("[WARN] El archivo de gasto total real no tiene columnas 'periodo' y 'gasto_real'.")
        return None, None, None, None

    df["ano"] = df["periodo"].astype(str).str.slice(0, 4).astype(int)
    anual = df.groupby("ano", as_index=False)["gasto_real"].sum()

    if anual.empty:
        print("[WARN] La serie anual agregada de gasto real está vacía.")
        return None, None, None, None

    anio_min = int(anual["ano"].min())
    anio_max = int(anual["ano"].max())
    n_years = anio_max - anio_min
    if n_years <= 0:
        print("[WARN] Rango temporal insuficiente en el gasto real total para calcular CAGR.")
        return None, None, None, None

    g_ini = anual.loc[anual["ano"] == anio_min, "gasto_real"].iloc[0]
    g_fin = anual.loc[anual["ano"] == anio_max, "gasto_real"].iloc[0]

    if g_ini <= 0 or g_fin <= 0:
        print("[WARN] Valores no positivos en gasto real total; no se calcula CAGR.")
        return None, None, None, None

    cagr = (g_fin / g_ini) ** (1 / n_years) - 1
    cagr_pct = cagr * 100.0
    delta_millones = g_fin - g_ini

    print(
        f"ℹ️ CAGR real total (todos los mercados) {anio_min}–{anio_max}: "
        f"{cagr_pct:.2f} %"
    )
    return cagr_pct, anio_min, anio_max, delta_millones


# ----------------- Cálculo de indicadores -----------------


def calcular_indicadores(gasto_df, total_2024_global=None, pesos_df=None):
    """
    Calcula indicadores clave por país:

    - CAGR real 2016–2024
    - Delta de gasto real 2016–2024
    - Peso 2024 (%):
        * Si total_2024_global no es None: respecto al gasto real TOTAL (todos los mercados).
        * Si es None: respecto a la suma de los países del propio fichero (subset).

    pesos_df se mantiene como argumento opcional por compatibilidad futura,
    pero aquí no se usa para el cálculo principal.
    """
    anio_min = int(gasto_df["anio"].min())
    anio_max = int(gasto_df["anio"].max())
    n_years = anio_max - anio_min

    if n_years <= 0:
        raise ValueError("Rango temporal insuficiente para calcular CAGR.")

    # 1. Pivot: gasto REAL por país en años inicial y final
    base = (
        gasto_df[gasto_df["anio"].isin([anio_min, anio_max])]
        .pivot(index="pais", columns="anio", values="gasto_millones")
        .rename(columns={anio_min: "gasto_inicio", anio_max: "gasto_fin"})
    )

    # 2. CAGR REAL por país
    base["cagr_real_pct"] = np.where(
        (base["gasto_inicio"] > 0) & (base["gasto_fin"] > 0),
        ((base["gasto_fin"] / base["gasto_inicio"]) ** (1 / n_years) - 1) * 100,
        np.nan,
    )

    # 3. Delta de gasto REAL
    base["delta_gasto_millones"] = base["gasto_fin"] - base["gasto_inicio"]

    # 4. Peso 2024 calculado desde el propio gasto REAL
    gasto_2024 = (
        gasto_df[gasto_df["anio"] == anio_max]
        .groupby("pais", as_index=False)["gasto_millones"]
        .sum()
        .rename(columns={"gasto_millones": "gasto_2024_millones"})
    )

    # Denominador: total global si lo tenemos; si no, la suma del subset
    total_2024_subset = gasto_2024["gasto_2024_millones"].sum()
    if total_2024_global is not None and total_2024_global > 0:
        denom = float(total_2024_global)
        print(
            f"ℹ️ Pesos 2024 calculados respecto al gasto REAL TOTAL "
            f"(denominador {anio_max} = {denom:,.1f})."
        )
    else:
        denom = float(total_2024_subset)
        print(
            f"[WARN] No se pudo usar el gasto total real como denominador; "
            f"los pesos 2024 se calculan respecto al subset de países."
        )

    if denom <= 0:
        raise ValueError("El denominador para peso 2024 es <= 0; no se pueden calcular pesos.")

    gasto_2024["peso_2024_pct"] = (
        gasto_2024["gasto_2024_millones"] / denom * 100.0
    )

    # Merge por país para añadir peso_2024_pct
    base = (
        base.reset_index()
        .merge(gasto_2024[["pais", "peso_2024_pct"]], on="pais", how="left")
    )

    # 5. Filtrar mercados foco
    df_foco = base[base["pais"].isin(MERCADOS_FOCO)].copy()

    # 6. Fila agregada "Total mercados foco"
    total_foco = {}
    total_foco["pais"] = "Total mercados foco"

    gasto_inicio_total = df_foco["gasto_inicio"].sum()
    gasto_fin_total = df_foco["gasto_fin"].sum()

    total_foco["gasto_inicio"] = gasto_inicio_total
    total_foco["gasto_fin"] = gasto_fin_total

    if gasto_inicio_total > 0 and gasto_fin_total > 0:
        total_foco["cagr_real_pct"] = (
            (gasto_fin_total / gasto_inicio_total) ** (1 / n_years) - 1
        ) * 100
    else:
        total_foco["cagr_real_pct"] = np.nan

    total_foco["delta_gasto_millones"] = gasto_fin_total - gasto_inicio_total

    # Peso 2024 de los mercados foco = suma de sus pesos individuales
    total_foco["peso_2024_pct"] = df_foco["peso_2024_pct"].sum()

    df_total_foco = pd.DataFrame([total_foco])

    # 7. Construir resumen (países foco + total foco)
    resumen = pd.concat([df_foco, df_total_foco], ignore_index=True)

    # 8. Columnas cualitativas
    resumen["cambio_estacional"] = "Estable"
    comentarios = {
        "Francia": "Crecimiento sostenido y aumento de peso relativo.",
        "Italia": "Mercado en expansión, refuerza su contribución al gasto real.",
        "Países Nórdicos": "Contracción estructural y pérdida de relevancia.",
        "Reino Unido": "Pilar económico estable, sin crecimiento real significativo.",
        "Alemania": "Mercado maduro, aporta volumen pero crece poco en términos reales.",
        "Total mercados foco": (
            "Recuperación real del conjunto de mercados foco, con refuerzo de algunos emisores clave."
        ),
    }
    resumen["comentario_sintesis"] = resumen["pais"].map(comentarios)

    return resumen, anio_min, anio_max


def anadir_fila_total_macro(resumen_df, anio_min, anio_max):
    """
    Añade una fila extra:
      - 'Total gasto turístico (todos los mercados)'
    usando el CAGR real total y el delta agregados desde
    gasto_turistico_real_2016_2024.csv.
    """
    cagr_total_pct, ano_min_real, ano_max_real, delta_millones = (
        calcular_cagr_total_real_desde_total()
    )
    if cagr_total_pct is None:
        return resumen_df  # no se modifica

    # Solo añadimos si el rango temporal coincide
    if ano_min_real != anio_min or ano_max_real != anio_max:
        print(
            f"[WARN] Rango temporal de gasto total real ({ano_min_real}–{ano_max_real}) "
            f"no coincide con el de gasto por país ({anio_min}–{anio_max}). "
            "No se añade la fila 'Total gasto turístico (todos los mercados)'."
        )
        return resumen_df

    fila_macro = {
        "pais": "Total gasto turístico (todos los mercados)",
        "cagr_real_pct": cagr_total_pct,
        "peso_2024_pct": 100.0,  # 100 % del gasto total real 2024
        "delta_gasto_millones": delta_millones,
        "cambio_estacional": "Estable",
        "comentario_sintesis": (
            "Tendencia estructural del gasto turístico real agregado en Canarias (todos los mercados)."
        ),
    }

    resumen_df = pd.concat([resumen_df, pd.DataFrame([fila_macro])], ignore_index=True)
    print(
        f"✅ Añadida fila macro 'Total gasto turístico (todos los mercados)' "
        f"con CAGR real {anio_min}–{anio_max}: {cagr_total_pct:.2f} %."
    )
    return resumen_df


def ordenar_y_redondear(resumen_df):
    # Orden de países + agregados
    orden = MERCADOS_FOCO + [
        "Total mercados foco",
        "Total gasto turístico (todos los mercados)",
    ]
    resumen_df["orden"] = resumen_df["pais"].apply(
        lambda x: orden.index(x) if x in orden else 999
    )
    resumen_df = resumen_df.sort_values("orden").drop(columns="orden")

    # Redondeos finales
    for col in ["cagr_real_pct", "peso_2024_pct", "delta_gasto_millones"]:
        if col in resumen_df.columns:
            resumen_df[col] = resumen_df[col].astype(float).round(1)

    # Selección final de columnas para la tabla ejecutiva
    cols_finales = [
        "pais",
        "cagr_real_pct",
        "peso_2024_pct",
        "delta_gasto_millones",
        "cambio_estacional",
        "comentario_sintesis",
    ]
    return resumen_df[cols_finales]


# ----------------- QA pesos vs q2 -----------------


def qa_comparar_pesos(resumen_df, pesos_df, anio_max):
    """
    Compara los pesos 2024 calculados aquí (peso_2024_pct_script) con los
    provenientes de q2_peso_paises_share_anual.csv (peso_2024_pct_q2).

    Genera:
      - output/tables/tabla_resumen_indicadores_qa_pesos.csv
    """
    if pesos_df is None:
        print("[WARN] QA de pesos omitida (no hay pesos_df).")
        return

    if "peso_2024_pct" not in resumen_df.columns:
        print("[WARN] QA de pesos omitida (resumen_df sin 'peso_2024_pct').")
        return

    # Normalización de nombres de país
    def norm_pais(x):
        if pd.isna(x):
            return ""
        x = str(x).strip().lower()
        x = " ".join(x.split())
        return x

    # Filtrar q2 para el último año disponible
    q2_2024 = pesos_df[pesos_df["anio"] == anio_max].copy()
    if q2_2024.empty:
        print(
            f"[WARN] QA de pesos: q2 no tiene filas para anio={anio_max}. "
            "Se omite la comparación."
        )
        return

    q2_2024 = q2_2024[["pais", "peso_pct"]].rename(
        columns={"peso_pct": "peso_2024_pct_q2"}
    )
    q2_2024["pais_norm"] = q2_2024["pais"].map(norm_pais)

    # Tomamos solo países "reales" (excluimos agregados del resumen)
    mask_paises_reales = ~resumen_df["pais"].isin(
        ["Total mercados foco", "Total gasto turístico (todos los mercados)"]
    )
    df_res = resumen_df.loc[mask_paises_reales, ["pais", "peso_2024_pct"]].copy()
    df_res.rename(columns={"peso_2024_pct": "peso_2024_pct_script"}, inplace=True)
    df_res["pais_norm"] = df_res["pais"].map(norm_pais)

    qa = df_res.merge(q2_2024[["pais_norm", "peso_2024_pct_q2"]], on="pais_norm", how="left")

    if qa["peso_2024_pct_q2"].isna().all():
        print(
            "[WARN] QA de pesos: no se encontró ningún emparejamiento de países "
            "entre resumen y q2 incluso tras normalizar nombres."
        )
        print("       Ejemplos resumen_df.pais:", sorted(df_res["pais"].unique()))
        print("       Ejemplos q2.pais:", sorted(q2_2024["pais"].unique())[:10])
        return

    qa["diff_pct_puntos"] = qa["peso_2024_pct_script"] - qa["peso_2024_pct_q2"]

    OUT_QA.parent.mkdir(parents=True, exist_ok=True)
    qa.sort_values("pais").to_csv(OUT_QA, index=False, encoding="utf-8")

    max_abs_diff = qa["diff_pct_puntos"].abs().max()
    print(
        f"✅ QA de pesos 2024 guardada en: {OUT_QA} "
        f"(máx. diferencia absoluta ≈ {max_abs_diff:.2f} puntos porcentuales)"
    )


# ----------------- Salidas -----------------


def guardar_salidas(df, anio_min, anio_max):
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8")

    try:
        md_table = df.to_markdown(index=False, floatfmt=".1f")
        with open(OUT_MD, "w", encoding="utf-8") as f:
            f.write(f"Tabla resumen de indicadores clave ({anio_min}–{anio_max})\n\n")
            f.write(md_table)
        print(f"✅ Tabla resumen guardada en:\n   - {OUT_CSV}\n   - {OUT_MD}")
    except Exception as exc:
        print("⚠ No se pudo generar la tabla en Markdown (to_markdown).")
        print(f"  Detalle: {exc}")
        print(f"✅ Aun así, el CSV se ha guardado en: {OUT_CSV}")


# ----------------- Main -----------------


def main():
    print("📥 Cargando gasto REAL anual por país (deflactado)…")
    gasto_df = cargar_gasto()

    print("📥 Obteniendo gasto REAL total anual (todos los mercados)…")
    anual_total = obtener_gasto_total_real_anual()
    if anual_total is not None:
        anio_max_gasto = int(gasto_df["anio"].max())
        fila_ult = anual_total.loc[anual_total["ano"] == anio_max_gasto]
        if fila_ult.empty:
            print(
                f"[WARN] No se encontró gasto total para el año {anio_max_gasto} "
                "en gasto_turistico_real_2016_2024.csv. "
                "Los pesos se calcularán respecto al subset de países."
            )
            total_2024_global = None
        else:
            total_2024_global = float(fila_ult["gasto_real"].iloc[0])
            print(
                f"ℹ️ Gasto real TOTAL {anio_max_gasto}: "
                f"{total_2024_global:,.1f} (usado como denominador para pesos 2024)."
            )
    else:
        total_2024_global = None

    print("📥 Cargando pesos relativos por país (q2, para QA)…")
    pesos_df = cargar_pesos()

    print("📊 Calculando indicadores resumen por países y mercados foco…")
    resumen_df, anio_min, anio_max = calcular_indicadores(
        gasto_df, total_2024_global, pesos_df
    )

    print("📊 Añadiendo fila macro de gasto turístico total (todos los mercados)…")
    resumen_df = anadir_fila_total_macro(resumen_df, anio_min, anio_max)

    resumen_df = ordenar_y_redondear(resumen_df)

    print(resumen_df)

    print("🔍 Ejecutando QA de pesos 2024 frente a q2…")
    qa_comparar_pesos(resumen_df, pesos_df, anio_max)

    guardar_salidas(resumen_df, anio_min, anio_max)


if __name__ == "__main__":
    main()


