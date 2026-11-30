# Databricks notebook source
# MAGIC %md
# MAGIC # 01. Ingesta Capa Bronze (Unity Catalog Volumes -> Delta Lake)
# MAGIC **Bloques DP-750 cubiertos:** Bloque A (Unity Catalog & Serverless), Bloque C (Ingesta tipada CSV/JSON), Bloque H (Parametrización).

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, IntegerType, DoubleType
)

# Widgets parametrizables para ejecutar lote1 (carga inicial) o lote2 (carga incremental)
dbutils.widgets.text("catalog_name", "dp750_boxscout", "Catálogo Unity Catalog")
dbutils.widgets.dropdown("batch_id", "lote1", ["lote1", "lote2"], "Identificador de Lote")

catalog_name = dbutils.widgets.get("catalog_name")
batch_id = dbutils.widgets.get("batch_id")

volume_path = f"/Volumes/{catalog_name}/bronze/raw_landing"
print(f"Ejecutando ingesta Bronze | Catálogo: {catalog_name} | Lote: {batch_id}")

# COMMAND ----------

# Definición explícita de esquemas (Schema Enforcement en lectura)
schema_boxeadores = StructType([
    StructField("fighter_id", StringType(), True),
    StructField("nombre", StringType(), True),
    StructField("categoria_peso", StringType(), True),
    StructField("peso_limite_kg", DoubleType(), True),
    StructField("guardia", StringType(), True),
    StructField("gimnasio", StringType(), True),
    StructField("pais", StringType(), True),
    StructField("edad", IntegerType(), True),
    StructField("altura_cm", IntegerType(), True),
    StructField("alcance_cm", IntegerType(), True),
    StructField("victorias", IntegerType(), True),
    StructField("derrotas", IntegerType(), True),
    StructField("kos", IntegerType(), True),
    StructField("updated_at", StringType(), True),
])

schema_telemetria = StructType([
    StructField("event_id", StringType(), True),
    StructField("bout_id", StringType(), True),
    StructField("round_num", IntegerType(), True),
    StructField("fighter_id", StringType(), True),
    StructField("opponent_id", StringType(), True),
    StructField("fecha_combate", StringType(), True),
    StructField("golpes_lanzados", IntegerType(), True),
    StructField("golpes_conectados", IntegerType(), True),
    StructField("jabs_lanzados", IntegerType(), True),
    StructField("jabs_conectados", IntegerType(), True),
    StructField("golpes_poder_lanzados", IntegerType(), True),
    StructField("golpes_poder_conectados", IntegerType(), True),
    StructField("golpes_cuerpo_conectados", IntegerType(), True),
    StructField("puntuacion_juez", IntegerType(), True),
    StructField("knockdowns", IntegerType(), True),
    StructField("clinches", IntegerType(), True),
])

# COMMAND ----------

# Lectura de JSON (Boxeadores) y CSV (Telemetría por asalto) desde Unity Catalog Volume
json_file = f"{volume_path}/boxeadores_{batch_id}.json"
csv_file = f"{volume_path}/telemetria_{batch_id}.csv"

df_box_raw = (
    spark.read.schema(schema_boxeadores)
    .json(json_file)
    .withColumn("_ingestion_ts", F.current_timestamp())
    .withColumn("_batch_id", F.lit(batch_id))
    .withColumn("_source_file", F.lit(json_file))
)

df_tel_raw = (
    spark.read.option("header", "true")
    .schema(schema_telemetria)
    .csv(csv_file)
    .withColumn("_ingestion_ts", F.current_timestamp())
    .withColumn("_batch_id", F.lit(batch_id))
    .withColumn("_source_file", F.lit(csv_file))
)

# Escritura en modo append en tablas Delta administradas de Bronze
df_box_raw.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.bronze.raw_boxeadores")
df_tel_raw.write.format("delta").mode("append").saveAsTable(f"{catalog_name}.bronze.raw_telemetria")

print(f"Boxeadores ingeridos en Bronze ({batch_id}): {df_box_raw.count()} filas")
print(f"Telemetría ingerida en Bronze ({batch_id}): {df_tel_raw.count()} filas")
