# BoxScout Analytics — Proyecto Final DP-750 (Azure Databricks)

**Plataforma End-to-End de Ingeniería de Datos para Analítica de Rendimiento y Scouting en Boxeo Competitivo**

**Autor:** Iker Aimar Gómez Espinosa  
**Entorno:** Azure Databricks · Unity Catalog · Delta Lake · Serverless Compute · Lakeflow Jobs

---

## 1. Resumen Ejecutivo y Objetivo del Proyecto

**BoxScout Analytics** es una plataforma de ingeniería de datos construida sobre **Azure Databricks** diseñada para ingestar, depurar, gobernar y modelar datos de perfilado de atletas y telemetría de combate asalto por asalto.

El objetivo técnico del proyecto es implementar de extremo a extremo los ocho bloques funcionales de la certificación **DP-750 (Data Engineering with Azure Databricks)** mediante una **Arquitectura Medallion (`Bronze` → `Silver` → `Gold`)**, garantizando:

* **Gobernanza centralizada** con aislamiento por catálogo, esquemas y volúmenes administrados en **Unity Catalog**.
* **Procesamiento incremental idempotente** mediante operaciones `MERGE INTO` sobre tablas **Delta Lake** con control de versiones (`DESCRIBE HISTORY`).
* **Control de calidad automatizado** con 6 reglas de negocio en PySpark y desvío de registros corruptos hacia tablas de cuarentena (`silver.quarantine_*`).
* **Orquestación serverless** con dependencias declarativas y trazabilidad visual de linaje de datos (**Data Lineage**).

---

## 2. Arquitectura Medallion y Estructura del Repositorio

El flujo de datos separa las responsabilidades de almacenamiento y transformación en tres capas gobernadas bajo el catálogo **`dp750_boxscout`**:

```text
+-----------------------------------------------------------------------------------+
|                        UNITY CATALOG: dp750_boxscout                              |
+-----------------------------------------------------------------------------------+
|                                                                                   |
|  [Landing Zone: /Volumes/dp750_boxscout/bronze/raw_landing/]                      |
|   ├── boxeadores_lote1.json / boxeadores_lote2.json (2.010 registros JSON)        |
|   └── telemetria_lote1.csv  / telemetria_lote2.csv  (57.732 registros CSV)        |
|                                        │                                          |
|                                        ▼                                          |
|  [CAPA BRONZE: dp750_boxscout.bronze]  ──▶ 01_ingesta_bronze.py                   |
|   └── Ingesta cruda inmutable con metadatos de auditoría (_ingested_at, batch)    |
|                                        │                                          |
|                                        ▼                                          |
|  [CAPA SILVER: dp750_boxscout.silver]  ──▶ 02_limpieza_silver.py + quality_rules  |
|   ├── Validación (6 reglas de integridad) y deduplicación                         |
|   ├── Desvío de anomalías ──▶ quarantine_boxeadores / quarantine_telemetria       |
|   └── Consolidación incremental (MERGE INTO) ──▶ boxeadores / telemetria_asaltos  |
|                                        │                                          |
|                                        ▼                                          |
|  [CAPA GOLD: dp750_boxscout.gold]      ──▶ 03_modelado_gold.py                    |
|   ├── Modelo Estrella: dim_boxeador, fact_rendimiento_asalto                      |
|   ├── Data Marts: mart_scouting_boxeador, mart_resumen_combate, mart_calidad      |
|   └── Vista gobernada con enmascaramiento: vw_scouting_analistas                  |
|                                                                                   |
+-----------------------------------------------------------------------------------+
```

### Organización del Código Fuente

```text
dp750-boxscout-project/
├── notebooks/
│   ├── 01_ingesta_bronze.py          # Ingesta desde Unity Catalog Volume hacia Bronze
│   ├── 02_limpieza_silver.py         # Limpieza, cuarentena y MERGE INTO en Silver
│   └── 03_modelado_gold.py           # Modelo dimensional, Data Marts y OPTIMIZE ZORDER
├── src/
│   └── quality_rules.py              # Módulo reutilizable con las 6 reglas de calidad
├── sql/
│   ├── 01_setup_unity_catalog.sql    # Creación de esquemas, volumen y vista gobernada
│   └── 02_validacion_y_auditoria.sql # Auditoría de volúmenes, DESCRIBE HISTORY y KPIs Gold
├── tests/
│   └── test_quality_rules.py         # Pruebas unitarias de validación de calidad
└── docs/
    ├── README.md                     # Memoria técnica del proyecto
    ├── Memoria_BoxScout_DP750.pdf    # Entregable final exportado a PDF
    └── img/                          # Evidencias gráficas de ejecución en Databricks
```

---

## 3. Implementación de los Bloques DP-750

* **Bloque A — Entorno y Unity Catalog:** Configuración del catálogo `dp750_boxscout`, los esquemas `bronze`, `silver` y `gold`, y el volumen gestionado `/Volumes/dp750_boxscout/bronze/raw_landing/` sobre cómputo **Serverless** y **SQL Warehouse (`wh-dp750-boxscout`)**.
* **Bloque B — Seguridad y Gobierno de Datos:** Documentación mediante metadatos `COMMENT` en tablas y vistas, y creación de la vista gobernada `gold.vw_scouting_analistas` que enmascara información sensible del gimnasio (`CONCAT(LEFT(gimnasio, 3), '***')`) para analistas externos bajo principio de mínimo privilegio (`GRANT`/`REVOKE`).
* **Bloque C — Ingesta y Transformación:** Procesamiento estructurado de **2.010 perfiles de boxeadores (JSON)** y **57.732 registros de telemetría por asalto (CSV)** distribuidos en dos lotes secuenciales.
* **Bloque D — Delta Lake y Carga Incremental:** Ejecución en dos fases (`lote1` como carga base y `lote2` como actualización incremental) empleando sentencias `MERGE INTO` idempotentes para evitar duplicados y auditar cada transacción con `DESCRIBE HISTORY`.
* **Bloque E — Calidad de Datos y Cuarentena:** Aplicación de **6 reglas de validación** centralizadas en `src/quality_rules.py` (nulos en claves primarias, rangos físicos imposibles, golpes conectados superiores a lanzados, knockdowns fuera de rango y duplicados), aislando los registros defectuosos en `silver.quarantine_boxeadores` y `silver.quarantine_telemetria`.
* **Bloque F — Orquestación con Lakeflow Jobs:** Pipeline automatizado en **Lakeflow Jobs** compuesto por tres tareas encadenadas (`ingesta_bronze` → `limpieza_silver` → `modelado_gold`) ejecutadas sobre infraestructura Serverless.
* **Bloque G — Optimización de Rendimiento:** Compactación de ficheros pequeños y ordenación multidimensional en Delta Lake mediante `OPTIMIZE ... ZORDER BY (fighter_id, event_id)` sobre las tablas analíticas de alto volumen.
* **Bloque H — SDLC y Reproducibilidad:** Código modularizado, parametrizado con widgets de Databricks (`dbutils.widgets`), versionado en GitHub y respaldado por pruebas unitarias en `tests/test_quality_rules.py`.

---

## 4. Evidencias de Ejecución y Validación

### 4.1. Gobernanza y Estructura en Unity Catalog (Bloques A y B)

Explorador de **Unity Catalog** mostrando el catálogo `dp750_boxscout`, los tres esquemas Medallion (`bronze`, `silver`, `gold`), las tablas Delta generadas en cada capa y los cuatro ficheros fuente (`lote1` y `lote2`) alojados en el volumen administrado `raw_landing`.

![Explorador de Unity Catalog](./img/01_unity_catalog_explorer.png)

### 4.2. Control de Calidad y Cuarentena en Capa Silver (Bloque E)

Ejecución del notebook `02_limpieza_silver.py` validando la integridad de los lotes entrantes, desviando los registros anómalos hacia las tablas de cuarentena y verificando las métricas de transacciones Delta sobre la tabla `silver.telemetria_asaltos`.

![Control de calidad y versionado en Silver](./img/02_silver_quality_quarantine.png)

### 4.3. Versionado Delta Lake e Incrementalidad con `MERGE INTO` (Bloque D)

Historial de versiones (`History`) en Unity Catalog sobre `dp750_boxscout.silver.boxeadores`, donde se constata la creación inicial correspondiente al **Lote 1** (`Version 0: CREATE OR REPLACE TABLE`) y la posterior actualización incremental del **Lote 2** (`Version 1: MERGE`).

![Historial de versiones Delta y MERGE](./img/03_delta_history_merge.png)

Grafo de **Data Lineage** generado automáticamente por Unity Catalog para `dp750_boxscout.gold.mart_scouting_boxeador`, trazando las dependencias desde las tablas limpias de `silver` (`boxeadores` y `telemetria_asaltos`) hasta el Data Mart final y la vista gobernada `gold.vw_scouting_analistas`.

![Linaje de datos en Unity Catalog](./img/04_data_lineage_graph.png)

### 4.5. Orquestación Automatizada en Lakeflow Jobs (Bloque F)

Diagrama DAG del flujo orquestado en **Lakeflow Jobs** con las tres etapas secuenciales (`ingesta_bronze` → `limpieza_silver` → `modelado_gold`) ejecutadas sobre cómputo Serverless y finalizadas íntegramente en estado `Succeeded` (duración total: `2m 16s`).

![Orquestación DAG en Lakeflow Jobs](./img/05_lakeflow_job_dag.png)

### 4.6. Consulta Analítica Final sobre la Capa Gold (Bloque C)

Consulta SQL ejecutada en el **SQL Editor** sobre `dp750_boxscout.gold.mart_scouting_boxeador`, mostrando los indicadores consolidados de scouting, categoría de peso, guardia, combates analizados y clasificación del perfil táctico de cada boxeador.

![Consulta analítica final en Gold](./img/06_gold_mart_analytics.png)

---

## 5. Conclusiones

La implementación de **BoxScout Analytics** demuestra la viabilidad de construir una plataforma analítica moderna y gobernada sobre **Azure Databricks** aplicando buenas prácticas de ingeniería de datos:

1. **Confiabilidad del dato:** La separación entre tablas productivas y tablas de cuarentena en `silver` garantiza que las anomalías de origen no distorsionen los KPIs de negocio en `gold`, manteniendo al mismo tiempo plena auditabilidad de los registros rechazados.
2. **Idempotencia y trazabilidad:** El uso de Delta Lake con `MERGE INTO` permite reejecutar lotes incrementales sin duplicar información, respaldado por el historial transaccional y el linaje nativo de Unity Catalog.
3. **Eficiencia operativa:** La combinación de cómputo Serverless, optimización `Z-ORDER` y orquestación mediante Lakeflow Jobs reduce la sobrecarga de administración de infraestructura y asegura tiempos de ejecución predecibles.