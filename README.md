<p align="center" style="background:#FAF9F6;padding:20px;border-radius:14px">
  <b>Jesús Castro · <span style="color:#005EB8;">JESUSCASTRODATA</span></b><br>
  <i>Analista de Datos · Python · Open Data · Economía del Turismo</i>
</p>

<h1 align="center">Evolución del Gasto Turístico en Canarias (2016–2024)</h1>
<p align="center">Proyecto de análisis reproducible en Python</p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.17659782">
    <img src="https://zenodo.org/badge/DOI/10.5281/zenodo.17659782.svg" alt="DOI">
  </a>
  <br><br>
  <img src="https://img.shields.io/badge/Code-MIT-blue.svg" alt="MIT">
  <img src="https://img.shields.io/badge/Data-CC%20BY%204.0-green.svg" alt="CC BY 4.0">
  <img src="https://img.shields.io/badge/INE-EGATUR%20%7C%20FRONTUR-orange.svg" alt="EGATUR FRONTUR">
  <img src="https://img.shields.io/badge/ISTAC-Turismo-blue.svg" alt="ISTAC">
  <br><br>
  <img src="https://img.shields.io/badge/Python-3.11-yellow.svg" alt="Python 3.11">
  <img src="https://img.shields.io/badge/Reproducible-Yes-success.svg" alt="Reproducible (pipeline)">
  <img src="https://img.shields.io/badge/Theme-Pearl%20%2B%20Okabe--Ito-purple.svg" alt="Pearl + Okabe-Ito">
  <img src="https://img.shields.io/badge/Pipeline-Automatizado-lightgrey.svg" alt="Pipeline automatizado">
</p>

---

## Resumen del proyecto

Análisis cuantitativo y reproducible del gasto turístico real en Canarias (2016–2024) usando EGATUR, FRONTUR, ISTAC e IPC (Bases 2016 y 2021), con empalme robusto anclado en 2019.

---

## Objetivos analíticos

1. Evolución del gasto turístico real.
2. Cambios en la contribución económica por países emisores.
3. Evolución del gasto medio real por turista.
4. Estacionalidad del gasto.

Indicadores generados: series reales, CAGR, participación por países, pequeños múltiples, gasto medio real, brecha nominal–real, estacionalidad.

---

## Resultados clave (2016–2024)

* Recuperación sólida del gasto real.
* Francia e Italia como motores de crecimiento.
* Descenso estructural en Países Nórdicos.
* Reino Unido sigue siendo el pilar económico.
* Fuerte mejora del gasto medio real desde 2022.
* Estacionalidad estable.

---

## Figura destacada

<p align="center">
  <img src="output/figures/q4_gasto_medio_real_paises.png" width="650">
</p>

---

## Estructura del repositorio

```
├── data/
│   ├── raw/
│   └── processed/
├── scripts/
│   ├── 02_limpieza_egatur_canarias_mensual.py
│   ├── 02b_build_gasto_pais_anual.py
│   ├── 02c_build_turistas_pais_anual_grouped.py
│   ├── 03_limpieza_istac_turistas_canarias.py
│   ├── 04_limpieza_ipc_canarias.py
│   ├── 04b_sensibilidad_empalme.py
│   ├── 05_deflactar_gasto_real.py
│   ├── 05c_figuras_gasto_avanzadas.py
│   ├── 06_build_turistas_pais_anual.py
│   ├── 06_figuras_preguntas_clave.py
│   ├── 06b_debug_cagr_input.py
│   └── 07_run_all.py
├── output/
│   ├── figures/
│   └── tables/
├── docs/
│   ├── metodologia.md
│   └── informe_final.pdf
├── environment.yml
└── README.md
```

---

## Reproducibilidad

```
conda env create -f environment.yml
conda activate turismo
python scripts/07_run_all.py
```

O:

```
python scripts/main.py
```

---

## Documentación adicional

* Metodología detallada → docs/metodologia.md
* Informe final → docs/informe_final.pdf
* DOI → [https://doi.org/10.5281/zenodo.17659782](https://doi.org/10.5281/zenodo.17659782)

---

## Licencias

* Código: MIT
* Documentación y figuras: CC BY 4.0
* Datos: INE · ISTAC

---

## Cita (APA)

Castro, J. (2025). *Evolución del gasto turístico en Canarias (2016–2024): Análisis reproducible con datos oficiales EGATUR, FRONTUR e ISTAC*. Zenodo. [https://doi.org/10.5281/zenodo.17659782](https://doi.org/10.5281/zenodo.17659782)

---

## Autor

**Jesús Castro · JESUSCASTRODATA**

* GitHub: [https://github.com/JESUSCASTRODATA](https://github.com/JESUSCASTRODATA)
* Portfolio: [https://jesuscastrodata.github.io](https://jesuscastrodata.github.io)
* LinkedIn: [https://www.linkedin.com/in/jesuscastrodata](https://www.linkedin.com/in/jesuscastrodata)
