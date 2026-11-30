"""
Módulo reutilizable de reglas de calidad y limpieza de datos (Bloques C, E y H).
Diseñado para PySpark en Azure Databricks / Unity Catalog.
"""
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


def clean_and_validate_boxeadores(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    """
    Normaliza atributos de boxeadores, imputa nulos no críticos y separa
    registros válidos de registros corruptos en cuarentena.
    """
    normalized = (
        df.withColumn("fighter_id", F.trim(F.col("fighter_id")))
        .withColumn("nombre", F.initcap(F.trim(F.col("nombre"))))
        .withColumn("categoria_peso", F.initcap(F.trim(F.col("categoria_peso"))))
        .withColumn(
            "guardia",
            F.when(
                F.col("guardia").isNull() | (F.trim(F.col("guardia")) == ""),
                F.lit("Desconocido"),
            ).otherwise(F.initcap(F.trim(F.col("guardia")))),
        )
        .withColumn(
            "gimnasio",
            F.when(
                F.col("gimnasio").isNull() | (F.trim(F.col("gimnasio")) == ""),
                F.lit("Sin Gimnasio"),
            ).otherwise(F.trim(F.col("gimnasio"))),
        )
        .withColumn("updated_at_ts", F.to_timestamp("updated_at"))
    )

    errores = F.array_compact(
        F.array(
            F.when(
                F.col("fighter_id").isNull() | (F.col("fighter_id") == ""),
                F.lit("FIGHTER_ID_NULO"),
            ),
            F.when(
                F.col("nombre").isNull() | (F.col("nombre") == ""),
                F.lit("NOMBRE_NULO"),
            ),
            F.when(
                (F.col("edad") < 16) | (F.col("edad") > 55),
                F.lit("EDAD_FUERA_RANGO"),
            ),
            F.when(
                (F.col("altura_cm") < 140) | (F.col("alcance_cm") < 140),
                F.lit("MEDIDAS_FISICAS_INVALIDAS"),
            ),
        )
    )

    evaluated = normalized.withColumn("_errores_arr", errores).withColumn(
        "motivo_error", F.concat_ws(" | ", F.col("_errores_arr"))
    )

    valid_raw = evaluated.filter(F.size(F.col("_errores_arr")) == 0).drop(
        "_errores_arr", "motivo_error"
    )
    quarantine_df = (
        evaluated.filter(F.size(F.col("_errores_arr")) > 0)
        .drop("_errores_arr")
        .withColumn("_quarantined_at", F.current_timestamp())
    )

    # Deduplicación determinista por fighter_id conservando la actualización más reciente
    w_dedup = Window.partitionBy("fighter_id").orderBy(F.col("updated_at_ts").desc_nulls_last())
    valid_df = (
        valid_raw.withColumn("_rn", F.row_number().over(w_dedup))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
    )

    return valid_df, quarantine_df


def validate_telemetria(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    """
    Aplica 6 reglas de integridad y dominio deportivo sobre telemetría por asalto.
    Retorna (valid_df, quarantine_df).
    """
    cleaned = (
        df.withColumn("event_id", F.trim(F.col("event_id")))
        .withColumn("bout_id", F.trim(F.col("bout_id")))
        .withColumn("fighter_id", F.trim(F.col("fighter_id")))
        .withColumn("opponent_id", F.trim(F.col("opponent_id")))
        .withColumn("fecha_combate", F.to_date("fecha_combate"))
    )

    errores = F.array_compact(
        F.array(
            F.when(
                F.col("bout_id").isNull()
                | (F.col("bout_id") == "")
                | F.col("fighter_id").isNull()
                | (F.col("fighter_id") == "")
                | F.col("opponent_id").isNull()
                | (F.col("opponent_id") == ""),
                F.lit("CLAVE_NEGOCIO_NULA"),
            ),
            F.when(
                (F.col("round_num") < 1) | (F.col("round_num") > 12),
                F.lit("ASALTO_FUERA_RANGO_1_12"),
            ),
            F.when(
                (F.col("golpes_lanzados") < 0)
                | (F.col("golpes_conectados") < 0)
                | (F.col("jabs_lanzados") < 0)
                | (F.col("jabs_conectados") < 0)
                | (F.col("golpes_poder_lanzados") < 0)
                | (F.col("golpes_poder_conectados") < 0),
                F.lit("GOLPES_NEGATIVOS"),
            ),
            F.when(
                (F.col("golpes_conectados") > F.col("golpes_lanzados"))
                | (F.col("jabs_conectados") > F.col("jabs_lanzados"))
                | (F.col("golpes_poder_conectados") > F.col("golpes_poder_lanzados")),
                F.lit("CONECTADOS_MAYOR_QUE_LANZADOS"),
            ),
            F.when(
                (F.col("jabs_conectados") + F.col("golpes_poder_conectados"))
                != F.col("golpes_conectados"),
                F.lit("DESGLOSE_JAB_PODER_INCONSISTENTE"),
            ),
            F.when(
                (F.col("puntuacion_juez") < 6) | (F.col("puntuacion_juez") > 10),
                F.lit("PUNTUACION_JUEZ_INVALIDA"),
            ),
        )
    )

    evaluated = cleaned.withColumn("_errores_arr", errores).withColumn(
        "motivo_error", F.concat_ws(" | ", F.col("_errores_arr"))
    )

    valid_raw = evaluated.filter(F.size(F.col("_errores_arr")) == 0).drop(
        "_errores_arr", "motivo_error"
    )
    quarantine_df = (
        evaluated.filter(F.size(F.col("_errores_arr")) > 0)
        .drop("_errores_arr")
        .withColumn("_quarantined_at", F.current_timestamp())
    )

    # Deduplicación por clave natural de negocio (bout_id, round_num, fighter_id)
    w_dedup = Window.partitionBy("bout_id", "round_num", "fighter_id").orderBy(
        F.col("_ingestion_ts").desc()
    )
    valid_df = (
        valid_raw.withColumn("_rn", F.row_number().over(w_dedup))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
    )

    return valid_df, quarantine_df
