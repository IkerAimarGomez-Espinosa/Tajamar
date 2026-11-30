"""
Pruebas unitarias automatizadas para las reglas de calidad de BoxScout (Bloque H).
Ejecutable con pytest o directamente desde un notebook de Databricks.
"""
from pyspark.sql import SparkSession
from src.quality_rules import clean_and_validate_boxeadores, validate_telemetria


def test_validate_telemetria_rules():
    spark = SparkSession.builder.getOrCreate()
    sample_data = [
        # Registro válido
        ("EVT-1", "BOUT-1", 1, "BOX-0001", "BOX-0002", "2026-02-01", 40, 15, 20, 7, 20, 8, 3, 10, 0, 2, "2026-02-01 10:00:00"),
        # Inválido: conectados > lanzados
        ("EVT-1", "BOUT-2", 2, "BOX-0001", "BOX-0002", "2026-02-01", 20, 35, 10, 15, 10, 20, 3, 10, 0, 1, "2026-02-01 10:00:00"),
        # Inválido: round_num = 15 (fuera de rango 1..12)
        ("EVT-1", "BOUT-3", 15, "BOX-0001", "BOX-0002", "2026-02-01", 30, 10, 15, 5, 15, 5, 2, 9, 0, 0, "2026-02-01 10:00:00"),
    ]
    cols = [
        "event_id", "bout_id", "round_num", "fighter_id", "opponent_id",
        "fecha_combate", "golpes_lanzados", "golpes_conectados",
        "jabs_lanzados", "jabs_conectados", "golpes_poder_lanzados",
        "golpes_poder_conectados", "golpes_cuerpo_conectados",
        "puntuacion_juez", "knockdowns", "clinches", "_ingestion_ts"
    ]
    df = spark.createDataFrame(sample_data, cols)
    valid_df, quarantine_df = validate_telemetria(df)

    assert valid_df.count() == 1
    assert quarantine_df.count() == 2


if __name__ == "__main__":
    test_validate_telemetria_rules()
    print("Todas las pruebas de calidad superadas con éxito.")
