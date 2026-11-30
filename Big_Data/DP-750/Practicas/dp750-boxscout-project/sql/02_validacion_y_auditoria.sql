-- ============================================================================
-- Consultas de Auditoría, Historial Delta (Bloque D) y Reporting Gold (Bloque C)
-- ============================================================================
USE CATALOG dp750_boxscout;

-- 1. Comparativa de volúmenes entre capas (Bronze -> Silver -> Quarantine)
SELECT 'bronze.raw_boxeadores' AS tabla, COUNT(*) AS total_registros FROM bronze.raw_boxeadores
UNION ALL
SELECT 'silver.boxeadores', COUNT(*) FROM silver.boxeadores
UNION ALL
SELECT 'silver.quarantine_boxeadores', COUNT(*) FROM silver.quarantine_boxeadores
UNION ALL
SELECT 'bronze.raw_telemetria', COUNT(*) FROM bronze.raw_telemetria
UNION ALL
SELECT 'silver.telemetria_asaltos', COUNT(*) FROM silver.telemetria_asaltos
UNION ALL
SELECT 'silver.quarantine_telemetria', COUNT(*) FROM silver.quarantine_telemetria;

-- 2. Auditoría de reglas de calidad rechazadas en cuarentena (Bloque E)
SELECT
    _batch_id,
    motivo_error,
    COUNT(*) AS registros_rechazados
FROM silver.quarantine_telemetria
GROUP BY _batch_id, motivo_error
ORDER BY _batch_id, registros_rechazados DESC;

-- 3. Historial de versiones Delta Lake y métricas de MERGE INTO (Bloque D)
DESCRIBE HISTORY silver.telemetria_asaltos;
DESCRIBE HISTORY silver.boxeadores;

-- 4. Top 10 Boxeadores por eficiencia de golpeo y dominio en Capa Gold
SELECT
    nombre,
    categoria_peso,
    guardia,
    perfil_tactico,
    combates_analizados,
    asaltos_totales,
    pct_acierto_global,
    pct_acierto_poder,
    promedio_puntuacion_juez
FROM gold.mart_scouting_boxeador
WHERE asaltos_totales >= 15
ORDER BY pct_acierto_global DESC, promedio_puntuacion_juez DESC
LIMIT 10;
