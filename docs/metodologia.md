# Metodología del Proyecto

**Evolución del Gasto Turístico en Canarias (2016–2024)**
**Jesús Castro · JESUSCASTRODATA**

---

## 1. Alcance y objetivos

Este documento describe de forma técnica, verificable y reproducible el proceso completo para construir, depurar y analizar la serie de gasto turístico en Canarias durante 2016–2024.

Incluye:

* Definición del ámbito del estudio.
* Descripción de las fuentes oficiales.
* Procesos de limpieza, normalización y empalme.
* Construcción de indicadores derivados.
* Controles de calidad estructurales, lógicos y metodológicos.
* Criterios analíticos reproducibles.

El objetivo es garantizar un análisis robusto, extensible y totalmente trazable.

---

## 2. Datos y fuentes

### 2.1 EGATUR (INE)

Gasto total y gasto medio por comunidad autónoma y país de residencia. Periodo: 2016–2024.

### 2.2 FRONTUR (INE)

Visitantes internacionales. Uso principal: denominador para gasto medio real. Periodo: 2016–2024.

### 2.3 ISTAC

Turismo receptor no residente. Uso: validación cruzada de volumen turístico. Periodo: 2000–2024.

### 2.4 IPC Bases 2016 y 2021 (INE)

Índice general de precios para Canarias. Uso: deflactación del gasto nominal.

---

## 3. Procesos de limpieza

### 3.1 Lectura y validación inicial

* Detección automática del separador.
* Conversión de tipos y normalización de encabezados.
* Filtrado "05 Canarias".
* Normalización del catálogo de países.

### 3.2 Conversión de fechas

Transformación `YYYYM → YYYY-MM-01`.

### 3.3 Gestión de valores faltantes (NA)

**EGATUR**

* NA reales puntuales (<1%). No se imputan.

**FRONTUR**

* Sin NA relevantes.

**ISTAC**

* Entre 2% y 5% de NA según país.
* Máximo gap consecutivo detectado: 2 meses.
* Dos versiones generadas: serie original (NA) y serie continua (solo para gráficos).

**IPC**

* Sin NA salvo un valor corregido en diciembre 2021.

### 3.4 Control de rango temporal

Datos filtrados a 2016–2024.

### 3.5 Tablas QA

Generadas automáticamente (`CSV` y `JSON`) para revisar:

* Continuidad temporal.
* Meses duplicados.
* Valores anómalos.
* Consistencia entre fuentes.

Ejemplos: `qa_egatur_canarias_mensual.csv`, `qa_ipc_canarias.json`.

---

## 4. Empalme del IPC (Base 2016 ↔ 2021)

### 4.1 Año ancla económico: 2019

Justificación:

* Último año pre-COVID.
* Estabilidad estacional.
* Coherencia EGATUR–IPC.

### 4.2 Punto técnico de empalme: diciembre 2021

```
factor_empalme = IPC_2016_dic2021 / IPC_2021_dic2021
```

La Base 2021 se reescala a Base 2016.

### 4.3 Validación

* Solape visual.
* Sensibilidad ±1 mes.
* Confirmación de continuidad sin saltos.

---

## 5. Deflactación

```
gasto_real = gasto_nominal / (IPC / 100)
```

Se producen:

* Serie mensual real.
* Serie anual agregada.
* Suma móvil 12 meses.

---

## 6. Indicadores derivados

### 6.1 Gasto medio real por turista

```
gasto_medio_real = gasto_real_total / turistas
```

### 6.2 CAGR real por país

```
CAGR = (valor_final / valor_inicial)^(1/años) - 1
```

### 6.3 Peso relativo por país

```
peso = gasto_pais / gasto_total
```

---

## 7. Controles de calidad (QA)

### 7.1 QA estructural

* Tipos coherentes.
* Sin duplicados.
* Filas vacías detectadas.
* Rango temporal correcto.

### 7.2 QA lógico

* Turistas > 0.
* Gasto > 0.
* Sin valores negativos.
* Coherencia país–año.

### 7.3 QA metodológico

* Validación empalme IPC.
* Revisión agregaciones anuales.
* Coherencia EGATUR ↔ FRONTUR ↔ ISTAC.
* Registro de anomalías.

---

## 8. Pipeline de análisis

El pipeline se ejecuta con:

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

## 9. Limitaciones

* Diferencias metodológicas entre EGATUR, FRONTUR e ISTAC.
* Elección del año ancla en el IPC.
* Distorsiones en 2020–2021.
* Revisiones institucionales posibles.
* Análisis basado en datos agregados.

---

## 10. Consideraciones éticas

* Uso exclusivo de datos públicos.
* No se infiere causalidad.
* Resultados deben contextualizarse.
* Prioridad en neutralidad metodológica.

---

## 11. Reproducibilidad

* Dependencias en `environment.yml`.
* Rutas relativas estables.
* Figuras con tema Pearl y paleta Okabe–Ito.
* Salidas organizadas en `output/`.
* Código versionado en GitHub.

---

## 12. Resumen metodológico breve

Integración EGATUR–FRONTUR–ISTAC (2016–2024). Empalme IPC 2016–2021 (diciembre 2021). Construcción de indicadores económicos. Pipeline reproducible con QA completo.

---

## 13. Diagrama del pipeline

```mermaid
flowchart TD
A[RAW data (INE, ISTAC, IPC)] --> B[Limpieza y validación]
B --> C[Normalización y mapeo de países]
C --> D[Empalme IPC 2016–2021]
D --> E[Deflactación]
E --> F[Indicadores derivados]
F --> G[Figuras y tablas finales]
G --> H[Informe reproducible en Quarto]
```

---

**Autor:** *Jesús Castro · JESUSCASTRODATA*
