-- ============================================================================
-- BLOQUE A & B: Configuración de Unity Catalog, Esquemas, Volume y Gobierno
-- Proyecto: BoxScout Analytics (DP-750)
-- Nota: Si Databricks Free Edition restringe CREATE CATALOG, sustituye
--       'dp750_boxscout' por 'workspace' y ejecuta desde CREATE SCHEMA.
-- ============================================================================

CREATE CATALOG IF NOT EXISTS dp750_boxscout
COMMENT 'Catálogo principal del proyecto final DP-750 - Plataforma BoxScout Analytics';

USE CATALOG dp750_boxscout;

-- Arquitectura Medallion: Bronze (Crudo), Silver (Limpio/Validado), Gold (Analítico/Marts)
CREATE SCHEMA IF NOT EXISTS bronze
COMMENT 'Capa Bronze: Datos crudos inmutables ingeridos desde Unity Catalog Volumes con metadatos de auditoría';

CREATE SCHEMA IF NOT EXISTS silver
COMMENT 'Capa Silver: Datos deduplicados, tipados, validados mediante reglas de calidad y consolidados con MERGE INTO';

CREATE SCHEMA IF NOT EXISTS gold
COMMENT 'Capa Gold: Modelo dimensional (Estrella) y Data Marts listos para scouting y reporting ejecutivo';

-- Volume administrado en Unity Catalog para aterrizaje seguro de ficheros CSV y JSON
CREATE VOLUME IF NOT EXISTS bronze.raw_landing
COMMENT 'Landing zone gobernada para ficheros fuente boxeadores (JSON) y telemetría por asalto (CSV)';

-- ============================================================================
-- BLOQUE B: Gobierno de Datos, Metadatos y Control de Acceso (RBAC / Vistas)
-- ============================================================================

-- Vista gobernada con enmascaramiento de gimnasio y filtro de calidad para analistas externos
CREATE OR REPLACE VIEW gold.vw_scouting_analistas AS
SELECT
    fighter_id,
    nombre,
    categoria_peso,
    guardia,
    pais,
    CONCAT(LEFT(gimnasio, 3), '***') AS gimnasio_enmascarado,
    combates_analizados,
    asaltos_totales,
    pct_acierto_global,
    pct_acierto_jab,
    pct_acierto_poder,
    perfil_tactico
FROM gold.mart_scouting_boxeador;

COMMENT ON VIEW gold.vw_scouting_analistas IS
'Vista gobernada para rol de analistas externos con enmascaramiento del gimnasio de entrenamiento';

-- Sentencias de ejemplo para asignación de privilegios mínimos en Unity Catalog
-- (Ejecutar con un grupo o identidad secundaria disponible en el workspace)
-- GRANT USE CATALOG ON CATALOG dp750_boxscout TO `analistas_boxscout`;
-- GRANT USE SCHEMA ON SCHEMA dp750_boxscout.gold TO `analistas_boxscout`;
-- GRANT SELECT ON VIEW dp750_boxscout.gold.vw_scouting_analistas TO `analistas_boxscout`;
-- REVOKE ALL PRIVILEGES ON SCHEMA dp750_boxscout.bronze FROM `analistas_boxscout`;
