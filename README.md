<p align="center" style="background:#FAF9F6;padding:20px;border-radius:14px">
  <b>Jesús Castro · <span style="color:#005EB8;">JESUSCASTRODATA</span></b><br>
  <i>Analista de Datos · Python · Open Data · Economía del Turismo</i>
</p>

<h1 align="center">Evolución del Gasto Turístico en Canarias (2016–2024)</h1>
<p align="center">Proyecto de análisis reproducible en Python</p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.17466216"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.17466216.svg"></a>
  <img src="https://img.shields.io/badge/Code-MIT-blue.svg">
  <img src="https://img.shields.io/badge/Data-CC%20BY%204.0-green.svg">
  <img src="https://img.shields.io/badge/INE-EGATUR%20%7C%20FRONTUR-orange.svg">
  <img src="https://img.shields.io/badge/ISTAC-Turismo-blue.svg">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-yellow.svg">
  <img src="https://img.shields.io/badge/Reproducible-Yes-success.svg">
  <img src="https://img.shields.io/badge/Theme-Pearl%20%2B%20Okabe--Ito-purple.svg">
  <img src="https://img.shields.io/badge/Pipeline-Automatizado-lightgrey.svg">
</p>

---

## Resumen del proyecto

Este repositorio presenta un análisis **cuantitativo y 100% reproducible** del  
**gasto turístico en Canarias (2016–2024)**, combinando datos oficiales de:

- **EGATUR** (gasto total y gasto medio)
- **FRONTUR** (turistas internacionales)
- **ISTAC** (turismo no residente en Canarias)
- **IPC Base 2016 y Base 2021** (empalme robusto con anclaje en 2019)

Todos los valores monetarios se expresan en **términos reales**, ajustados por IPC y libres de distorsiones por:

- Cambios de base estadística  
- Inflación  
- Efecto COVID-19  
- Ceros estructurales o meses ausentes  
- Anomalías metodológicas

---

## Objetivos analíticos

El proyecto responde a cuatro preguntas clave:

1. **¿Cómo evoluciona el gasto turístico real en Canarias?**  
2. **¿Qué mercados emisores aumentan o reducen su contribución económica?**  
3. **¿Cómo evoluciona el gasto medio real por turista?**  
4. **¿Ha cambiado la estacionalidad del gasto?**

Indicadores generados:

- Series reales 2016–2024  
- CAGR (tasa compuesta de crecimiento)  
- Participación por países  
- Pequeños múltiples por mercado  
- Gasto medio real  
- Gap nominal–real  
- Estacionalidad mensual y rolling 12  

---

## Resultados clave (2016–2024)

- **Recuperación sólida** del gasto real tras la pandemia.
- **Francia e Italia** lideran el crecimiento real acumulado.
- **Países Nórdicos** muestran un descenso estructural.
- **Reino Unido** sigue siendo el pilar económico principal.
- El **gasto medio real** crece con fuerza a partir de 2022.
- La **estacionalidad permanece estable** (marzo, julio, noviembre).

Documentación completa:

- `docs/informe_final.pdf`  
- `docs/metodologia.md`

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

### Crear el entorno

```bash
conda env create -f environment.yml
conda activate turismo
```

### Ejecutar el pipeline completo

```bash
python scripts/07_run_all.py
```

### O mediante menú CLI:

```bash
python scripts/main.py
```

---

## Documentación adicional

- Metodología detallada → `docs/metodologia.md`  
- Informe final → `docs/informe_final.pdf`  
- DOI → https://doi.org/10.5281/zenodo.17466216  

---

## Licencias

- **Código:** MIT  
- **Documentación y figuras:** CC BY 4.0  
- **Datos:** INE · ISTAC  

---

## Cómo citar este trabajo (APA)

Castro, J. (2025). *Evolución del gasto turístico en Canarias (2016–2024): Análisis reproducible con datos oficiales EGATUR, FRONTUR e ISTAC*. Zenodo. https://doi.org/10.5281/zenodo.17466216

---

## Autor

**Jesús Castro · JESUSCASTRODATA**

- GitHub: https://github.com/JESUSCASTRODATA  
- Portfolio: https://jesuscastrodata.github.io  
- LinkedIn: https://www.linkedin.com/in/jesuscastrodata  


