# Orquestación con Lakeflow Jobs (Bloque F)

## 1. Flujo de Tareas Encadenadas (DAG)
1. **`01_ingesta_bronze`**: Lee `boxeadores_{batch_id}.json` y `telemetria_{batch_id}.csv` desde `/Volumes/dp750_boxscout/bronze/raw_landing/` y registra las tablas Delta crudas.
2. **`02_limpieza_silver`** *(depende de `01_ingesta_bronze`)*: Deduplica, valida las 6 reglas de calidad en `quality_rules.py`, envía anomalías a `quarantine_*` y ejecuta `MERGE INTO` sobre Silver.
3. **`03_modelado_gold`** *(depende de `02_limpieza_silver`)*: Construye la dimensión `dim_boxeador`, la tabla de hechos `fact_rendimiento_asalto`, los 3 Data Marts y ejecuta `OPTIMIZE ... ZORDER BY`.

## 2. Cómo ejecutar Carga Inicial y Segunda Carga Incremental
- **Ejecución 1 (Carga Inicial):** Ejecutar el Job con parámetro `batch_id = lote1` (45.216 filas de telemetría + 1.540 boxeadores).
- **Ejecución 2 (Carga Incremental):** Ejecutar el mismo Job con parámetro `batch_id = lote2` (12.516 filas de telemetría + 470 boxeadores). El paso `02_limpieza_silver` aplicará `MERGE INTO` insertando los nuevos registros, actualizando los revisados tras auditoría de vídeo e ignorando los duplicados.

## 3. Simulación de Fallo Controlado (Evidencia Bloque F)
Para capturar evidencia de gestión de errores y monitorización:
1. Ejecutar el Job con parámetro `batch_id = lote_inexistente`.
2. La tarea `01_ingesta_bronze` fallará con `PATH_NOT_FOUND`, deteniendo automáticamente `02_limpieza_silver` y `03_modelado_gold` (protegiendo la integridad de Silver/Gold).
3. Capturar la vista del DAG en rojo y el detalle de error en la pestaña **Runs** de Lakeflow Jobs.
