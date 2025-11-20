# Metodología del Proyecto

**Evolución del Gasto Turístico en Canarias (2016–2024)**
**Jesús Castro · JESUSCASTRODATA**

## Alcance y objetivos

Este documento describe de forma técnica, verificable y reproducible el proceso completo para construir, depurar y analizar la serie de gasto turístico en Canarias durante 2016–2024.

Incluye:

* Definición del ámbito del estudio.
* Descripción de las fuentes oficiales.
* Procesos de limpieza, normalización y empalme.
* Construcción de indicadores derivados.
* Controles de calidad estructurales y metodológicos.
* Criterios analíticos reproducibles.

El objetivo es garantizar un análisis robusto, extensible y totalmente trazable.

---

## Datos y fuentes

### EGATUR (INE)

Gasto total y gasto medio por comunidad autónoma y país de residencia. Periodo: 2016–2024.

### FRONTUR (INE)

Visitantes internacionales. Uso: denominador para gasto medio real. Periodo: 2016–2024.

### ISTAC

Turismo receptor no residente. Uso: validación cruzada del volumen de turistas. Periodo: 2000–2024.

### IPC Bases 2016 y 2021

Índice general de precios para Canarias. Uso: deflactación del gasto nominal.

---

## Procesos de limpieza

### Lectura y validación inicial

* Detección de separador.
* Conversión de tipos.
* Filtrado "05 Canarias".
* Normalización del catálogo de países.

### Conversión de fechas

Transformación `YYYYM → YYYY-MM-01`.

### Gestión de valores faltantes

* EGATUR mantiene NA reales.
* ISTAC genera dos versiones: NA reales y ceros (solo para gráficos continuos).

### Control de rango temporal

Se conservan únicamente observaciones 2016–2024.

### Tablas QA

Acordeón con tablas de diagnóstico.

---

## Empalme del IPC (Base 2016 ↔︎ Base 2021)

**Año ancla económico (2019):**

* 2019 es el último año completo previo al impacto del COVID-19.
* Presenta estabilidad estacional y económica.
* Minimiza distorsiones causadas por 2020–2021.
* EGATUR y el IPC tienen coherencia y cobertura completa ese año.
* Permite establecer un nivel estructural de referencia para las comparaciones reales.

**Punto técnico de empalme (diciembre 2021):**

Para unificar las bases IPC 2016 y 2021, se utiliza **diciembre de 2021** como mes de solape entre ambas series. Este punto permite construir una serie continua sin saltos artificiales.

```
factor_empalme = IPC_2016_dic2021 / IPC_2021_dic2021
```

La serie Base 2021 se reescala a la escala de la Base 2016 y se emplea para 2022–2024.
El procedimiento incluye validación visual y análisis de sensibilidad del empalme.

---

## Deflactación

El gasto real se calcula como:

```
gasto_real = gasto_nominal / (IPC / 100)
```

Se generan:

* Serie mensual deflactada.
* Serie anual agregada.
* Suma móvil de 12 meses.

---

## Indicadores derivados

### Gasto medio real por turista

```
gasto_medio_real = gasto_real_total / turistas
```

### CAGR real por país

```
CAGR = (valor_final / valor_inicial)^(1/años) - 1
```

### Peso relativo por país

```
peso = gasto_pais / gasto_total
```

---

## Controles de calidad (QA)

El sistema genera informes JSON y CSV diagnósticos.

### QA estructural

* Tipos coherentes.
* Sin duplicados.
* Filas vacías detectadas.
* Rango temporal correcto.

### QA lógico

* Turistas > 0.
* Gasto > 0.
* Sin valores negativos.
* Coherencia país–año.

### QA metodológico

* Verificación del empalme IPC.
* Coherencia EGATUR ↔︎ FRONTUR ↔︎ ISTAC.
* Agregaciones anuales revisadas.

---

## Pipeline de análisis

El flujo automatizado se ejecuta con:

```
python scripts/07_run_all.py
```

Etapas:

1. Limpieza de datos.
2. Integración de series.
3. Empalme IPC.
4. Deflactación.
5. Indicadores derivados.
6. Figuras y tablas.
7. Exportación final.

---

## Limitaciones del estudio

* EGATUR, FRONTUR e ISTAC poseen metodologías distintas.
* El empalme IPC requiere elección de año ancla económico.
* 2020–2021 contienen valores atípicos estructurales.
* EGATUR puede publicar revisiones menores.
* El análisis se realiza sobre datos agregados oficiales.

---

## Consideraciones éticas y de uso responsable

* Datos públicos y no personales.
* Se evita inferir causalidad.
* Resultados deben contextualizarse y contrastarse.

---

## Reproducibilidad

* Dependencias definidas en `environment.yml`.
* Rutas relativas estables.
* Figuras con tema Pearl y paleta Okabe–Ito.
* Salidas en `output/figures` y `output/tables`.

---

## Resumen metodológico breve

Integración EGATUR–FRONTUR–ISTAC (2016–2024). Empalme IPC Base 2016 ↔︎ 2021 con punto técnico en diciembre 2021. Construcción de indicadores clave. Pipeline reproducible con QA estructural, lógico y metodológico. Resultados validados y análisis extendido por países.

---

## Diagrama visual del pipeline

```mermaid
flowchart TD
A[RAW data (INE, ISTAC, IPC)] --> B[Limpieza y validación]
B --> C[Normalización y mapeo de países]
C --> D[Empalme IPC 2016–2021]
D --> E[Deflactación del gasto]
E --> F[Indicadores derivados]
F --> G[Figuras y tablas finales]
G --> H[Informe reproducible en Quarto]
```

---

**Autor:** *Jesús Castro · JESUSCASTRODATA*

