# Databricks notebook source
# MAGIC %md
# MAGIC # 02. Limpieza, Calidad (Quarantine) y Carga Incremental MERGE INTO (Silver)
# MAGIC **Bloques DP-750 cubiertos:** Bloque C (Limpieza y deduplicación), Bloque D (Delta Lake & `MERGE INTO`), Bloque E (Control de calidad y cuarentena).

# COMMAND ----------

import sys
import os
from pyspark.sql import functions as F
from delta.tables import DeltaTable

# Importar módulo reutilizable desde src/ si está en el repositorio Git de Databricks
repo_src = os.path.abspath("../src")
if repo_src not in sys.path:
    sys.path.append(repo_src)

from quality_rules import clean_and_validate_boxeadores, validate_telemetria

dbutils.widgets.text("catalog_name", "dp750_boxscout", "Catálogo Unity Catalog")
dbutils.widgets.dropdown("batch_id", "lote1", ["lote1", "lote2"], "Identificador de Lote")

catalog_name = dbutils.widgets.get("catalog_name")
batch_id = dbutils.widgets.get("batch_id")

# COMMAND ----------

# 1. Leer únicamente el lote pendiente desde Bronze
df_box_bronze = spark.table(f"{catalog_name}.bronze.raw_boxeadores").filter(F.col("_batch_id") == batch_id)
df_tel_bronze = spark.table(f"{catalog_name}.bronze.raw_telemetria").filter(F.col("_batch_id") == batch_id)

# 2. Aplicar limpieza, deduplicación y reglas de calidad (Bloque E)
box_valid, box_quarantine = clean_and_validate_boxeadores(df_box_bronze)
tel_valid, tel_quarantine = validate_telemetria(df_tel_bronze)

# Guardar registros rechazados en tablas de cuarentena para auditoría
box_quarantine.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.silver.quarantine_boxeadores")
tel_quarantine.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.silver.quarantine_telemetria")

print(f"[{batch_id}] Boxeadores -> Válidos: {box_valid.count()} | Cuarentena: {box_quarantine.count()}")
print(f"[{batch_id}] Telemetría -> Válidos: {tel_valid.count()} | Cuarentena: {tel_quarantine.count()}")

# COMMAND ----------

# 3. Carga Incremental Idempotente mediante MERGE INTO en silver.boxeadores (Bloque D)
target_box_table = f"{catalog_name}.silver.boxeadores"

if not spark.catalog.tableExists(target_box_table):
    box_valid.write.format("delta").mode("overwrite").saveAsTable(target_box_table)
    print(f"Tabla {target_box_table} creada con carga inicial.")
else:
    delta_box = DeltaTable.forName(spark, target_box_table)
    (
        delta_box.alias("t")
        .merge(box_valid.alias("s"), "t.fighter_id = s.fighter_id")
        .whenMatchedUpdate(
            condition="s.updated_at_ts > t.updated_at_ts",
            set={
                "nombre": "s.nombre",
                "categoria_peso": "s.categoria_peso",
                "peso_limite_kg": "s.peso_limite_kg",
                "guardia": "s.guardia",
                "gimnasio": "s.gimnasio",
                "pais": "s.pais",
                "edad": "s.edad",
                "altura_cm": "s.altura_cm",
                "alcance_cm": "s.alcance_cm",
                "victorias": "s.victorias",
                "derrotas": "s.derrotas",
                "kos": "s.kos",
                "updated_at": "s.updated_at",
                "updated_at_ts": "s.updated_at_ts",
                "_ingestion_ts": "s._ingestion_ts",
                "_batch_id": "s._batch_id",
                "_source_file": "s._source_file",
            },
        )
        .whenNotMatchedInsertAll()
        .execute()
    )
    print(f"MERGE INTO completado en {target_box_table}.")

# COMMAND ----------

# 4. Carga Incremental Idempotente mediante MERGE INTO en silver.telemetria_asaltos (Bloque D)
target_tel_table = f"{catalog_name}.silver.telemetria_asaltos"

if not spark.catalog.tableExists(target_tel_table):
    tel_valid.write.format("delta").mode("overwrite").saveAsTable(target_tel_table)
    print(f"Tabla {target_tel_table} creada con carga inicial.")
else:
    delta_tel = DeltaTable.forName(spark, target_tel_table)
    (
        delta_tel.alias("t")
        .merge(
            tel_valid.alias("s"),
            "t.bout_id = s.bout_id AND t.round_num = s.round_num AND t.fighter_id = s.fighter_id",
        )
        .whenMatchedUpdate(
            condition="""
                t.golpes_conectados <> s.golpes_conectados OR
                t.golpes_lanzados <> s.golpes_lanzados OR
                t.jabs_conectados <> s.jabs_conectados OR
                t.golpes_poder_conectados <> s.golpes_poder_conectados OR
                t.puntuacion_juez <> s.puntuacion_juez
            """,
            set={
                "golpes_lanzados": "s.golpes_lanzados",
                "golpes_conectados": "s.golpes_conectados",
                "jabs_lanzados": "s.jabs_lanzados",
                "jabs_conectados": "s.jabs_conectados",
                "golpes_poder_lanzados": "s.golpes_poder_lanzados",
                "golpes_poder_conectados": "s.golpes_poder_conectados",
                "golpes_cuerpo_conectados": "s.golpes_cuerpo_conectados",
                "puntuacion_juez": "s.puntuacion_juez",
                "knockdowns": "s.knockdowns",
                "clinches": "s.clinches",
                "_ingestion_ts": "s._ingestion_ts",
                "_batch_id": "s._batch_id",
                "_source_file": "s._source_file",
            },
        )
        .whenNotMatchedInsertAll()
        .execute()
    )
    print(f"MERGE INTO completado en {target_tel_table}.")

# COMMAND ----------

# 5. Evidencia de Versionado Delta Lake (DESCRIBE HISTORY) para el informe DP-750
display(
    spark.sql(f"DESCRIBE HISTORY {target_tel_table}")
    .select("version", "timestamp", "operation", "operationMetrics")
)
