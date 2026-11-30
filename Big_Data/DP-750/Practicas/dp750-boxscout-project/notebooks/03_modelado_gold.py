# Databricks notebook source
# MAGIC %md
# MAGIC # 03. Modelado Dimensional y Data Marts Analíticos (Capa Gold) + Optimización
# MAGIC **Bloques DP-750 cubiertos:** Bloque C (Transformaciones avanzadas y joins), Bloque D (Esquema Estrella), Bloque G (Optimización `OPTIMIZE` + `ZORDER`).

# COMMAND ----------

import time
from pyspark.sql import functions as F

dbutils.widgets.text("catalog_name", "dp750_boxscout", "Catálogo Unity Catalog")
catalog_name = dbutils.widgets.get("catalog_name")

df_box = spark.table(f"{catalog_name}.silver.boxeadores")
df_tel = spark.table(f"{catalog_name}.silver.telemetria_asaltos")

# COMMAND ----------

# 1. Dimensión de Boxeadores (gold.dim_boxeador) con métricas antropométricas derivadas
dim_boxeador = (
    df_box.withColumn("diferencial_envergadura_cm", F.col("alcance_cm") - F.col("altura_cm"))
    .withColumn(
        "pct_ko_carrera",
        F.when(F.col("victorias") > 0, F.round((F.col("kos") / F.col("victorias")) * 100, 2)).otherwise(0.0),
    )
    .select(
        "fighter_id",
        "nombre",
        "categoria_peso",
        "peso_limite_kg",
        "guardia",
        "gimnasio",
        "pais",
        "edad",
        "altura_cm",
        "alcance_cm",
        "diferencial_envergadura_cm",
        "victorias",
        "derrotas",
        "kos",
        "pct_ko_carrera",
        "updated_at_ts",
    )
)
dim_boxeador.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
    f"{catalog_name}.gold.dim_boxeador"
)

# COMMAND ----------

# 2. Tabla de Hechos por Asalto (gold.fact_rendimiento_asalto)
# Incluye self-join con métricas del oponente para calcular diferencial neto de golpes
opp_stats = df_tel.select(
    F.col("bout_id").alias("opp_bout_id"),
    F.col("round_num").alias("opp_round_num"),
    F.col("fighter_id").alias("opp_fighter_id"),
    F.col("golpes_conectados").alias("golpes_recibidos"),
    F.col("golpes_poder_conectados").alias("golpes_poder_recibidos"),
)

fact_rendimiento = (
    df_tel.join(
        opp_stats,
        (df_tel.bout_id == opp_stats.opp_bout_id)
        & (df_tel.round_num == opp_stats.opp_round_num)
        & (df_tel.opponent_id == opp_stats.opp_fighter_id),
        "left",
    )
    .withColumn(
        "pct_acierto_total",
        F.when(F.col("golpes_lanzados") > 0, F.round((F.col("golpes_conectados") / F.col("golpes_lanzados")) * 100, 2)).otherwise(0.0),
    )
    .withColumn(
        "pct_acierto_jab",
        F.when(F.col("jabs_lanzados") > 0, F.round((F.col("jabs_conectados") / F.col("jabs_lanzados")) * 100, 2)).otherwise(0.0),
    )
    .withColumn(
        "pct_acierto_poder",
        F.when(F.col("golpes_poder_lanzados") > 0, F.round((F.col("golpes_poder_conectados") / F.col("golpes_poder_lanzados")) * 100, 2)).otherwise(0.0),
    )
    .withColumn("diferencial_golpes_neto", F.col("golpes_conectados") - F.coalesce(F.col("golpes_recibidos"), F.lit(0)))
    .drop("opp_bout_id", "opp_round_num", "opp_fighter_id")
)

fact_rendimiento.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
    f"{catalog_name}.gold.fact_rendimiento_asalto"
)

# COMMAND ----------

# 3. Data Mart 1: Scouting y Perfilado Táctico por Boxeador (gold.mart_scouting_boxeador)
mart_scouting = (
    fact_rendimiento.groupBy("fighter_id")
    .agg(
        F.countDistinct("bout_id").alias("combates_analizados"),
        F.count("*").alias("asaltos_totales"),
        F.sum("golpes_lanzados").alias("total_golpes_lanzados"),
        F.sum("golpes_conectados").alias("total_golpes_conectados"),
        F.sum("jabs_conectados").alias("total_jabs_conectados"),
        F.sum("golpes_poder_conectados").alias("total_golpes_poder_conectados"),
        F.sum("knockdowns").alias("total_knockdowns"),
        F.round(F.avg("puntuacion_juez"), 2).alias("promedio_puntuacion_juez"),
        F.round(F.avg("diferencial_golpes_neto"), 2).alias("diferencial_medio_asalto"),
    )
    .join(dim_boxeador, on="fighter_id", how="inner")
    .withColumn("pct_acierto_global", F.round((F.col("total_golpes_conectados") / F.col("total_golpes_lanzados")) * 100, 2))
    .withColumn("pct_acierto_jab", F.round((F.col("total_jabs_conectados") / F.col("total_golpes_conectados")) * 100, 2))
    .withColumn("pct_acierto_poder", F.round((F.col("total_golpes_poder_conectados") / F.col("total_golpes_conectados")) * 100, 2))
    .withColumn(
        "perfil_tactico",
        F.when(F.col("pct_acierto_jab") >= 48.0, F.lit("Estilista / Jabber"))
        .when(F.col("pct_acierto_poder") >= 58.0, F.lit("Pegador / Pressure Fighter"))
        .otherwise(F.lit("Boxeador Equilibrado")),
    )
)

mart_scouting.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
    f"{catalog_name}.gold.mart_scouting_boxeador"
)

# COMMAND ----------

# 4. Data Mart 2: Resumen Consolidado por Combate (gold.mart_resumen_combate)
mart_combates = (
    fact_rendimiento.groupBy("event_id", "bout_id", "fecha_combate", "fighter_id", "opponent_id")
    .agg(
        F.max("round_num").alias("asaltos_disputados"),
        F.sum("golpes_lanzados").alias("golpes_lanzados_combate"),
        F.sum("golpes_conectados").alias("golpes_conectados_combate"),
        F.sum("golpes_recibidos").alias("golpes_recibidos_combate"),
        F.sum("knockdowns").alias("knockdowns_combate"),
        F.sum("puntuacion_juez").alias("tarjeta_juez_total"),
    )
    .join(dim_boxeador.select("fighter_id", "nombre", "categoria_peso"), on="fighter_id", how="left")
)

mart_combates.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
    f"{catalog_name}.gold.mart_resumen_combate"
)

# COMMAND ----------

# 5. Data Mart 3: Observabilidad y Auditoría de Calidad de Datos (gold.mart_calidad_ingesta)
q_tel = (
    spark.table(f"{catalog_name}.silver.quarantine_telemetria")
    .groupBy("_batch_id", "motivo_error")
    .agg(F.count("*").alias("registros_rechazados"))
    .withColumn("entidad", F.lit("telemetria_asaltos"))
)
q_box = (
    spark.table(f"{catalog_name}.silver.quarantine_boxeadores")
    .groupBy("_batch_id", "motivo_error")
    .agg(F.count("*").alias("registros_rechazados"))
    .withColumn("entidad", F.lit("boxeadores"))
)

mart_calidad = q_tel.unionByName(q_box)
mart_calidad.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(
    f"{catalog_name}.gold.mart_calidad_ingesta"
)

print("Tablas y Data Marts Gold generados correctamente.")

# COMMAND ----------

# 6. BLOQUE G: Benchmark de Optimización Delta Lake (OPTIMIZE + ZORDER BY)
t0 = time.time()
spark.sql(f"""
    SELECT fighter_id, AVG(pct_acierto_total), SUM(golpes_conectados)
    FROM {catalog_name}.gold.fact_rendimiento_asalto
    WHERE fighter_id IN ('BOX-0001', 'BOX-0050', 'BOX-0250', 'BOX-1000')
    GROUP BY fighter_id
""").collect()
t_antes = round((time.time() - t0) * 1000, 2)

# Compactación de ficheros pequeños y ordenación multidimensional ZORDER
display(spark.sql(f"OPTIMIZE {catalog_name}.gold.fact_rendimiento_asalto ZORDER BY (fighter_id, event_id)"))

t1 = time.time()
spark.sql(f"""
    SELECT fighter_id, AVG(pct_acierto_total), SUM(golpes_conectados)
    FROM {catalog_name}.gold.fact_rendimiento_asalto
    WHERE fighter_id IN ('BOX-0001', 'BOX-0050', 'BOX-0250', 'BOX-1000')
    GROUP BY fighter_id
""").collect()
t_despues = round((time.time() - t1) * 1000, 2)

print(f"Tiempo consulta ANTES de OPTIMIZE/ZORDER:   {t_antes} ms")
print(f"Tiempo consulta DESPUÉS de OPTIMIZE/ZORDER: {t_despues} ms")
