# Práctica 23: Arquitectura Medallion End-to-End en Microsoft Fabric (DP-600)

* **Autor:** Iker Aimar Gómez-Espinosa Muñoz
* **Workspace en Microsoft Fabric:** `WS-DP600` (Capacidad Power BI / Fabric Trial)
* **Fecha de ejecución:** 24 – 25 de noviembre de 2026

## Estructura del Repositorio

El proyecto sigue una separación clara entre presentación ejecutiva, artefactos de código técnico y evidencias visuales en la raíz del repositorio:

```text
Trabajo_Microsoft_Fabric/
├── README.md                                          # Memoria técnica principal (este documento)
├── Documentos_Presentacion/
│   ├── practica-23-microsoft-fabric.pdf               # Exportación en PDF de la memoria técnica
│   └── presentacion-fabric-netcoreconf.pptx           # Presentación técnica estilo NetCoreConf
├── Documentos_Tecnicos/
│   ├── NB_01_Bronze_Ingesta.py                        # Notebook PySpark de ingesta cruda (Bronze)
│   ├── NB_02_Silver_Limpieza.py                       # Notebook PySpark de limpieza y Delta Lake (Silver)
│   ├── 01_WH_Gold_DDL_y_Carga.sql                     # Creación del esquema gold, Star Schema y cargas iniciales
│   ├── 02_WH_Gold_Procedures_SCD.sql                  # Procedimientos almacenados SCD Tipo 1, Tipo 2 e incremental
│   ├── 03_Validacion_Cruzada.sql                      # Consultas de cuadre entre Bronze, Silver, Gold y DAX
│   └── 04_Medidas_SM_Ventas.dax                       # Catálogo de 13 medidas DAX del modelo semántico
└── Imagenes/
    └── ...                                            # 110 capturas cronológicas de ejecución (Fases 0 a 7)
```

## Tabla de Contenidos

1. [Resumen Ejecutivo y Arquitectura (Patrón 2 de Medallion)](#1-resumen-ejecutivo-y-arquitectura-patrón-2-de-medallion)
2. [Fase 0: Preparación del Entorno en Microsoft Fabric](#2-fase-0-preparación-del-entorno-en-microsoft-fabric)
3. [Fase 1: Capa Bronze — Ingesta de Datos Crudos](#3-fase-1-capa-bronze--ingesta-de-datos-crudos)
4. [Fase 2: Capa Silver — Limpieza, Conformación y Reglas de Calidad](#4-fase-2-capa-silver--limpieza-conformación-y-reglas-de-calidad)
5. [Fase 3: Capa Gold — Modelado Dimensional Star Schema](#5-fase-3-capa-gold--modelado-dimensional-star-schema)
6. [Fase 4: Carga Incremental y Slowly Changing Dimensions (SCD Tipo 1 y Tipo 2)](#6-fase-4-carga-incremental-y-slowly-changing-dimensions-scd-tipo-1-y-tipo-2)
7. [Fase 5: Orquestación End-to-End con Data Pipelines (`PL_Medallion`)](#7-fase-5-orquestación-end-to-end-con-data-pipelines-pl_medallion)
8. [Fase 6: Modelo Semántico Direct Lake (`SM_Ventas`) y Medidas DAX](#8-fase-6-modelo-semántico-direct-lake-sm_ventas-y-medidas-dax)
9. [Fase 7: Explotación Visual en Power BI (`RPT_Ventas`)](#9-fase-7-explotación-visual-en-power-bi-rpt_ventas)
10. [Bitácora de Errores, Troubleshooting y Hallazgos Técnicos](#10-bitácora-de-errores-troubleshooting-y-hallazgos-técnicos)

---

## 1. Resumen Ejecutivo y Arquitectura (Patrón 2 de Medallion)

El objetivo de esta práctica es diseñar, implementar, orquestar y explotar una solución analítica completa (*end-to-end*) sobre **Microsoft Fabric**, alineada con los estándares de ingeniería analítica de la certificación **DP-600 (Implementing Analytics Solutions Using Microsoft Fabric)**.

Para resolver el caso de negocio de análisis de ventas omnicanal (tiendas físicas *Contoso Gran Vía*, *Contoso Diagonal* y canal *Contoso Online*), se ha implementado el **Patrón 2 de Arquitectura Medallion**, que combina la flexibilidad de procesamiento distribuido en **Apache Spark (Lakehouse)** para las capas de ingestión y refinamiento con la potencia transaccional y de modelado dimensional en **T-SQL (Data Warehouse)** para la capa analítica corporativa, culminando en un modelo semántico en modo **Direct Lake** sin duplicación de datos.

### Diagrama de Arquitectura End-to-End

```mermaid
flowchart LR
    subgraph Origen["Sistemas Operacionales (Simulados)"]
        CRM["CRM: Productos (CSV)"]
        ERP["ERP: Clientes (CSV)"]
        POS["POS: Ventas y Tiendas (CSV)"]
    end

    subgraph Bronze["Capa Bronze (LH_Bronze - Lakehouse)"]
        RAW["Files/raw/<br/>productos, clientes, tiendas, ventas<br/>(Formato CSV crudo)"]
    end

    subgraph Silver["Capa Silver (LH_Silver - Lakehouse Delta)"]
        S_PROD["dim_producto_src"]
        S_CLI["dim_cliente_src"]
        S_TIE["dim_tienda_src"]
        S_VEN["fact_ventas_src"]
    end

    subgraph Gold["Capa Gold (WH_Gold - Data Warehouse T-SQL)"]
        G_PROD["gold.Dim_Product (SCD1)"]
        G_CLI["gold.Dim_Customer (SCD2)"]
        G_TIE["gold.Dim_Store (SCD1)"]
        G_DATE["gold.Dim_Date (2024-2027)"]
        G_FACT["gold.Fact_Sales"]
        G_VIEWS["Vistas Analíticas:<br/>vw_Ventas_Detalle<br/>vw_Cliente_Actual"]
    end

    subgraph BI["Capa Semántica y Visualización"]
        SM["SM_Ventas<br/>(Direct Lake on SQL + 13 Medidas DAX)"]
        RPT["RPT_Ventas<br/>(Informe Power BI 3 Páginas)"]
    end

    subgraph Orch["Orquestación (PL_Medallion)"]
        PL["Pipeline Automatizado +<br/>Framing Direct Lake + Notificación Email"]
    end

    CRM & ERP & POS -->|NB_01_Bronze_Ingesta| RAW
    RAW -->|NB_02_Silver_Limpieza| S_PROD & S_CLI & S_TIE & S_VEN
    S_PROD & S_CLI & S_TIE & S_VEN -->|Stored Procedures T-SQL| G_PROD & G_CLI & G_TIE & G_FACT
    G_DATE --> G_FACT
    G_PROD & G_CLI & G_TIE & G_FACT --> G_VIEWS
    G_PROD & G_CLI & G_TIE & G_DATE & G_FACT -->|Zero-Copy Framing| SM
    SM --> RPT
    PL -.->|Orquesta de punta a punta| RAW
```

### Decisiones Clave de Diseño

* **Lakehouse en Bronze y Silver (`LH_Bronze` y `LH_Silver`):** Permite ingerir archivos CSV heterogéneos y aplicar reglas de limpieza, deduplicación, parseo de fechas mixtas e imputación de nulos mediante **PySpark**, persistiendo las tablas curadas en formato abierto **Delta Lake** en OneLake.
* **Data Warehouse en Gold (`WH_Gold`):** Proporciona soporte completo de **T-SQL** (`CREATE PROCEDURE`, `UPDATE`, `INSERT`, vistas y claves subrogadas mediante `ROW_NUMBER()`), facilitando la implementación de **Slowly Changing Dimensions (SCD Tipo 1 y Tipo 2)** y miembros especiales (`-1` para integridad referencial).
* **Direct Lake (`SM_Ventas`):** Conecta Power BI directamente a los archivos Parquet/Delta subyacentes del Warehouse en OneLake, ofreciendo el rendimiento en memoria del modo *Import* con la frescura en tiempo real de *DirectQuery*, sin necesidad de copiar los datos.

---

## 2. Fase 0: Preparación del Entorno en Microsoft Fabric

Se creó el espacio de trabajo dedicado **`WS-DP600`** respaldado por una capacidad **Power BI / Fabric Trial**, verificando la disponibilidad de cómputo Spark y almacenamiento OneLake. Dentro del workspace se aprovisionaron los tres contenedores fundamentales de la arquitectura Medallion: `LH_Bronze`, `LH_Silver` y `WH_Gold`.

### Evidencias de Configuración del Entorno (5 capturas)

* **0.3.1 — Creación del espacio de trabajo `WS-DP600`:** Se da de alta el workspace con guiones y sin espacios en el nombre para evitar problemas de codificación en rutas ABFS de OneLake.
  ![Creación del Workspace WS-DP600](Imagenes/0_3_1_Crear_Workspace.png)

* **0.3.2 — Aprovisionamiento del Lakehouse `LH_Bronze`:** Creación del primer Lakehouse destinado a la zona de aterrizaje (*landing zone*) de archivos CSV crudos.
  ![Creación de LH_Bronze](Imagenes/0_3_2_LH_Bronze.png)

* **0.3.3 — Aprovisionamiento del Lakehouse `LH_Silver`:** Creación del segundo Lakehouse para almacenar las tablas curadas en formato Delta Lake tras aplicar las reglas de calidad.
  ![Creación de LH_Silver](Imagenes/0_3_3_LH_Silver.png)

* **0.3.4 — Aprovisionamiento del Data Warehouse `WH_Gold`:** Creación del Data Warehouse relacional en T-SQL que alojará el modelo dimensional en estrella.
  ![Creación de WH_Gold](Imagenes/0_3_4_WH_Gold.png)

* **0.3.5 — Punto de Control 0 (Inventario de artefactos del workspace):** Comprobación en la vista principal de `WS-DP600` de que los Lakehouses, sus respectivos *SQL analytics endpoints* y el Warehouse están creados y operativos.
  ![Punto de Control 0 - Artefactos en WS-DP600](Imagenes/0_3_5_Punto_De_Control.png)

---

## 3. Fase 1: Capa Bronze — Ingesta de Datos Crudos

En esta fase se desarrolló el notebook PySpark **`NB_01_Bronze_Ingesta`** (`Documentos_Tecnicos/NB_01_Bronze_Ingesta.py`), vinculado a `LH_Bronze`, encargado de simular la extracción desde cuatro sistemas operacionales (CRM, ERP, Maestro de Tiendas y POS) y depositar los ficheros CSV crudos en `Files/raw/` sin alterar su estructura original:

* **`productos` (10 filas):** Catálogo de 8 productos válidos más **1 registro duplicado deliberado** (`P003 - Ratón Óptico M2`) y **1 registro con valores nulos** en `Subcategory` y `Brand` (`P009 - Alfombrilla XL`).
* **`clientes` (6 filas):** Maestro de clientes (`C001` a `C006`), incluyendo un cliente sin correo electrónico (`C004 - Diego Ferrer`).
* **`tiendas` (3 filas):** Sucursales físicas (`S01`, `S02`) y canal digital (`S03`).
* **`ventas` (1.225 filas):** 1.200 líneas de pedido legítimas entre 2025 y 2026 con **formatos de fecha heterogéneos** (`OrderDate` en ISO `YYYY-MM-DD` y `ShipDate` en formato europeo `dd/MM/yyyy`), más **15 líneas duplicadas** y **10 pedidos de prueba (`TEST-000` a `TEST-009`)**.

### Evidencias y Punto de Control 1: Verificación de Ingesta en `LH_Bronze` (8 capturas)

* **1.1.1 — Creación del notebook `NB_01_Bronze_Ingesta`:** Inicialización del entorno de desarrollo PySpark dentro del espacio de trabajo `WS-DP600`.
  ![Creación del notebook NB_01_Bronze_Ingesta](Imagenes/1_1_1_NB_01_Bronze_Ingesta.png)

* **1.1.2 — Vinculación de `LH_Bronze` como Lakehouse por defecto:** Selección de `LH_Bronze` en el explorador lateral del notebook para habilitar el acceso directo al sistema de archivos OneLake.
  ![Vinculación de LH_Bronze en el notebook](Imagenes/1_1_2_Add_Data_From_LH_Bronze.png)

* **1.1.3 — Incorporación y ejecución del código de ingesta:** Carga del script de generación de los 4 conjuntos de datos operacionales en la celda principal del notebook.
  ![Código de ingesta en NB_01_Bronze_Ingesta](Imagenes/1_1_3_Copiar_Ejecutar_Notebook.png)

* **1.1.4 — Detección del error `404 ArtifactNotFound`:** En la primera ejecución se produce un fallo al apuntar la ruta ABFS hacia `WS-DP600-Lab` en lugar de `WS-DP600` (analizado en detalle en la [Sección 10](#10-bitácora-de-errores-troubleshooting-y-hallazgos-técnicos)).
  ![Error Py4JJavaError 404 ArtifactNotFound](Imagenes/1_1_4_Py4JJavaError.png)

* **1.1.5 — Corrección del nombre del workspace en la ruta ABFS:** Actualización de la variable `WORKSPACE = "WS-DP600"` para alinear la ruta de escritura con el espacio de trabajo real.
  ![Solución cambiando el nombre del workspace](Imagenes/1_1_5_Error_Solucion_Cambio_Nombre_Worskpace.png)

* **1.1.6 — Ejecución exitosa de `NB_01_Bronze_Ingesta`:** Spark escribe correctamente los 4 conjuntos de datos crudos (`10`, `6`, `3` y `1.225` filas) en `Files/raw/`.
  ![Ejecución funcional del notebook Bronze](Imagenes/1_1_6_Notebook_Funcional.png)

* **1.1.7 — Punto de Control 1 (Estructura de directorios en `LH_Bronze`):** Verificación visual de las carpetas `clientes`, `productos`, `tiendas` y `ventas` generadas dentro de `Files/raw/`.
  ![Punto de Control 1 - Carpetas en Files/raw](Imagenes/1_1_7_Punto_De_Control.png)

* **1.1.8 — Punto de Control 1 (Inspección de ficheros CSV crudos):** Comprobación del archivo CSV materializado en OneLake donde se aprecian las cabeceras originales y los formatos de fecha mixtos.
  ![Punto de Control 1 - Vista previa de CSV en Bronze](Imagenes/1_1_8_Punto_De_Control_2.png)

---

## 4. Fase 2: Capa Silver — Limpieza, Conformación y Reglas de Calidad

Se creó el notebook **`NB_02_Silver_Limpieza`** (`Documentos_Tecnicos/NB_02_Silver_Limpieza.py`) conectado tanto a `LH_Bronze` (origen de lectura) como a `LH_Silver` (destino por defecto de escritura), aplicando las reglas de calidad y estandarización necesarias antes de cargar el modelo dimensional:

1. **Productos (`dim_producto_src`):** Eliminación de duplicados por `ProductCode` (`dropDuplicates(["ProductCode"])`), imputación de nulos en `Subcategory` y `Brand` con `'Desconocido'`, y conversión de `ListPrice` a `decimal(10,2)`.
2. **Clientes (`dim_cliente_src`):** Deduplicación por `CustomerCode`, construcción del atributo compuesto `FullName` (`concat_ws(" ", FirstName, LastName)`) e imputación de correos nulos con `'sin_email@example.com'`.
3. **Tiendas (`dim_tienda_src`):** Validación y deduplicación de `StoreCode`, `StoreName`, `City`, `Region` y `Channel`.
4. **Ventas (`fact_ventas_src`):** Filtrado de pedidos `TEST-*` (-10 filas), deduplicación por `(OrderNumber, OrderLine)` (-15 filas), parseo unificado de fechas (`OrderDate` y `ShipDate`) a tipo `date` y cálculo exacto en `decimal(12,2)` de `GrossAmount` y `NetAmount`.

### Evidencias y Punto de Control 2: Verificación de Tablas Delta en `LH_Silver` (10 capturas)

* **2.1.1 — Creación del notebook `NB_02_Silver_Limpieza`:** Apertura de un nuevo notebook PySpark dedicado al refinamiento de datos.
  ![Creación del notebook NB_02_Silver_Limpieza](Imagenes/2_1_1_NB_02_Silver_Limpieza.png)

* **2.1.2 — Vinculación de `LH_Silver` y `LH_Bronze` en el explorador:** Fijación de `LH_Silver` como Lakehouse destino predeterminado junto con el acceso de lectura a `LH_Bronze`.
  ![Vinculación de Lakehouses en NB_02_Silver_Limpieza](Imagenes/2_1_2_Add_Data_From_LH_Silver.png)

* **2.1.3 — Celda 1 (Lectura de ficheros CSV crudos desde Bronze):** Carga en DataFrames de Spark de los cuatro orígenes desde `Files/raw/` en `LH_Bronze`.
  ![Celda 1 - Lectura desde Bronze](Imagenes/2_1_3_Celda_1_Leer_Bronze.png)

* **2.1.4 — Celda 2 (Código de limpieza de dimensiones):** Definición de reglas de deduplicación e imputación de valores nulos para productos, clientes y tiendas.
  ![Celda 2 - Código de limpieza de dimensiones](Imagenes/2_1_4_Celda_2_Limpiar.png)

* **2.1.5 — Celda 2 (Resultados de dimensiones curadas):** Ejecución exitosa mostrando los registros limpios de `dim_producto_src` (9 filas), `dim_cliente_src` (6 filas) y `dim_tienda_src` (3 filas).
  ![Celda 2 - Resultados de limpieza de dimensiones](Imagenes/2_1_5_Celda_2_Limpiar_Resultados.png)

* **2.1.6 — Celda 3 (Código de limpieza de hechos de ventas):** Filtrado de registros `TEST-*`, eliminación de líneas duplicadas, parseo de fechas mixtas y cálculo de importes decimales.
  ![Celda 3 - Código de limpieza de ventas](Imagenes/2_1_6_Celda_3_Limpiar_Ventas.png)

* **2.1.7 — Celda 3 (Resultados de `fact_ventas_src`):** Confirmación de las **1.200 líneas de pedido limpias** tras descartar las 25 filas sucias de Bronze.
  ![Celda 3 - Resultados de limpieza de ventas](Imagenes/2_1_7_Celda_3_Limpiar_Ventas_Resultado.png)

* **2.1.8 — Celda 4 (Escritura de tablas en formato Delta Lake):** Persistencia mediante `saveAsTable` en modo `overwrite` dentro de `LH_Silver`.
  ![Celda 4 - Escritura de tablas Delta en Silver](Imagenes/2_1_8_Celda_4_Escribir_Tablas_Delta.png)

* **2.1.9 — Punto de Control 2 (Tablas Delta materializadas en `LH_Silver`):** Verificación en el panel izquierdo del Lakehouse de las cuatro tablas Delta disponibles (`dim_cliente_src`, `dim_producto_src`, `dim_tienda_src` y `fact_ventas_src`).
  ![Punto de Control 2 - Tablas Delta en LH_Silver](Imagenes/2_1_9_Punto_De_Control.png)

* **2.1.10 — Punto de Control 2 (Validación en SQL Analytics Endpoint):** Consulta SQL sobre `LH_Silver` confirmando los conteos limpios exactos (`9`, `6`, `3` y `1.200` filas).
  ![Punto de Control 2 - Conteos en SQL Endpoint de LH_Silver](Imagenes/2_1_10_Punto_De_Control_2.png)

---

## 5. Fase 3: Capa Gold — Modelado Dimensional Star Schema

En **`WH_Gold`** (`Documentos_Tecnicos/01_WH_Gold_DDL_y_Carga.sql`) se implementó un esquema en estrella (**Star Schema**) bajo el esquema lógico `gold`, compuesto por cuatro dimensiones conformadas y una tabla de hechos transaccional:

* **`gold.Dim_Product` (SCD Tipo 1):** Clave subrogada `Product_SK`, clave de negocio `ProductCode` y jerarquía `Category` $\rightarrow$ `Subcategory` $\rightarrow$ `ProductName`, además de `Brand` y `ListPrice`.
* **`gold.Dim_Store` (SCD Tipo 1):** Clave subrogada `Store_SK`, `StoreCode`, `StoreName`, `City`, `Region` y `Channel`.
* **`gold.Dim_Customer` (SCD Tipo 2):** Clave subrogada `Customer_SK`, clave natural `CustomerCode`, atributos descriptivos y columnas de versionado histórico (`RecStartDate`, `RecEndDate`, `RecIsCurrent`).
* **`gold.Dim_Date` (Role-Playing Dimension):** Clave entera inteligente `DateKey` (`YYYYMMDD`), `FullDate`, atributos de calendario (`Year`, `Quarter`, `QuarterName`, `Month`, `MonthName`, `YearMonth`, `Day`, `DayName`, `DayOfWeek`, `IsWeekend`), poblada para **2024–2027** más el miembro desconocido `-1`.
* **`gold.Fact_Sales`:** Granularidad a nivel de línea de pedido (`OrderNumber`, `OrderLine` como *degenerate dimension*), conectada mediante claves subrogadas (`Customer_SK`, `Product_SK`, `Store_SK`, `OrderDateKey`, `ShipDateKey`) y métricas aditivas.

### Evidencias y Puntos de Control 3 y 4 en `WH_Gold` (17 capturas)

* **3.1.1 — Creación del esquema lógico `gold`:** Ejecución de `CREATE SCHEMA gold;` en el editor SQL de `WH_Gold`.
  ![Creación del esquema gold](Imagenes/3_1_1_Query_Crear_Esquema_Tablas.png)

* **3.1.2 — Definición DDL de dimensiones (`Dim_Product`, `Dim_Store`, `Dim_Customer`):** Creación de las tablas dimensionales con claves subrogadas y atributos de auditoría.
  ![DDL de tablas dimensionales](Imagenes/3_1_2_Query_Crear_Esquema_Tablas.png)

* **3.1.3 — Definición DDL de `Dim_Date` y `Fact_Sales`:** Creación de la dimensión tiempo y la tabla de hechos con tipos `decimal(12,2)` para importes monetarios.
  ![DDL de Dim_Date y Fact_Sales](Imagenes/3_1_3_Query_Crear_Esquema_Tablas.png)

* **3.1.4 — Verificación de creación del modelo físico en `WH_Gold`:** Comprobación de que las 5 tablas se han creado sin errores en el Warehouse.
  ![Confirmación de creación de tablas](Imagenes/3_1_4_Query_Crear_Esquema_Tablas.png)

* **3.1.5 — Consulta de catálogo sobre `INFORMATION_SCHEMA.TABLES`:** Verificación mediante consulta SQL de las tablas desplegadas bajo el esquema `gold`.
  ![Verificación en INFORMATION_SCHEMA](Imagenes/3_1_5_Query_Crear_Esquema_Tablas_SELECT.png)

* **3.2.1 — Poblado de `gold.Dim_Date` (2024–2027):** Ejecución de la CTE recursiva generando los 1.461 días del rango calendario más el registro desconocido `-1` (`1900-01-01`).
  ![Script de poblado de Dim_Date](Imagenes/3_2_1_Query_Poblar_Dimension_Fecha.png)

* **3.2.2 — Verificación de registros en `gold.Dim_Date`:** Confirmación de las **1.462 filas** generadas con todos los atributos de mes, trimestre y día de la semana.
  ![Verificación de filas en Dim_Date](Imagenes/3_2_2_Query_Poblar_Dimension_Fecha.png)

* **3.3.1 — Vinculación del SQL Analytics Endpoint de `LH_Silver` en `WH_Gold`:** Inclusión de `LH_Silver` en el panel Explorer (`+ Warehouses`) para habilitar las *cross-database queries*.
  ![Vinculación de LH_Silver en WH_Gold](Imagenes/3_3_1_Annadir_Workspace_LH_Silver.png)

* **3.3.2 — Detección de duplicidad por re-ejecución múltiple:** Al ejecutar tres veces el script de carga inicial sin limpieza previa, los conteos subieron a `30`, `12` y `21` filas debido a restricciones `NOT ENFORCED`.
  ![Error de duplicidad por ejecución múltiple](Imagenes/3_3_2_Error_Resultado_Consulta_Ejecutada_Mas_Veces.png)

* **3.3.3 — Limpieza mediante `TRUNCATE TABLE` e inserción de miembros especiales `-1`:** Vaciado de dimensiones y carga limpia de los registros desconocidos (`N/A`).
  ![Limpieza TRUNCATE y carga de miembros especiales](Imagenes/3_3_3_Query_Cargar_Dimensiones_Special_Members.png)

* **3.3.4 — Carga inicial de dimensiones desde `LH_Silver`:** Inserción de productos, tiendas y clientes generando claves subrogadas mediante `ROW_NUMBER()`.
  ![Carga inicial de dimensiones desde Silver](Imagenes/3_3_4_Query_Cargar_Dimensiones_Special_Members.png)

* **3.3.5 — Verificación del Punto de Control 3:** Confirmación de los conteos exactos esperados: **`Product = 10`**, **`Store = 4`** y **`Customer = 7`** (incluyendo el miembro `-1` en cada una).
  ![Punto de Control 3 - Conteos exactos de dimensiones](Imagenes/3_3_5_Query_Cargar_Dimensiones_Special_Members.png)

* **3.4.1 — Carga de la tabla de hechos (`gold.Fact_Sales`):** Resolución de *lookups* desde códigos naturales de Silver hacia claves subrogadas de Gold (`COALESCE(..., -1)`).
  ![Script de carga de gold.Fact_Sales](Imagenes/3_4_1_Query_Cargar_Tabla_Hechos.png)

* **3.4.2 — Verificación del Punto de Control 4 (`Fact_Sales`):** Confirmación de **`1.200` filas cargadas** y **`0` registros huérfanos** (ninguna clave apuntando a `-1`).
  ![Punto de Control 4 - Verificación de Fact_Sales](Imagenes/3_4_2_Query_Cargar_Tabla_Hechos.png)

* **3.5.1 — Declaración de restricciones `PRIMARY KEY` y `FOREIGN KEY` (`NOT ENFORCED`):** Definición de metadatos referenciales para guiar al optimizador de consultas de Fabric.
  ![Script de declaración de constraints NOT ENFORCED](Imagenes/3_5_1_Query_Declarar_Constraints.png)

* **3.5.2 — Confirmación de aplicación de restricciones:** Salida del panel de mensajes confirmando la creación de todas las claves primarias y foráneas.
  ![Mensajes de confirmación de constraints](Imagenes/3_5_2_Query_Declarar_Constraints_Messages.png)

* **3.6.1 — Creación y validación de vistas analíticas (`vw_Ventas_Detalle` y `vw_Cliente_Actual`):** Despliegue de vistas de consumo de negocio filtrando clientes vigentes (`RecIsCurrent = 1`).
  ![Creación y consulta de vistas analíticas](Imagenes/3_6_1_Query_Vista_Degenerate_Dimension.png)

---

## 6. Fase 4: Carga Incremental y Slowly Changing Dimensions (SCD Tipo 1 y Tipo 2)

Para automatizar las actualizaciones recurrentes en `WH_Gold`, se implementaron tres procedimientos almacenados en T-SQL (`Documentos_Tecnicos/02_WH_Gold_Procedures_SCD.sql`):

1. **`gold.sp_Load_Dim_Product` (SCD Tipo 1):** Actualiza in situ (`UPDATE`) los atributos modificados de productos existentes e inserta (`INSERT`) nuevos códigos de producto asignando claves subrogadas consecutivas.
2. **`gold.sp_Load_Dim_Customer` (SCD Tipo 2):** Detecta cambios en los atributos rastreados (`FullName`, `City`, `Country`, `Segment`, `Email`) para los registros vigentes (`RecIsCurrent = 1`). Cuando un cliente cambia, cierra la fila anterior (`RecEndDate = CAST(GETDATE() AS date)`, `RecIsCurrent = 0`) e inserta una nueva fila activa (`RecEndDate = '9999-12-31'`, `RecIsCurrent = 1`).
3. **`gold.sp_Load_Fact_Sales` (Carga Incremental):** Inserta únicamente aquellas combinaciones `(OrderNumber, OrderLine)` procedentes de `LH_Silver.dbo.fact_ventas_src` que aún no existen en `gold.Fact_Sales`.

### Evidencias y Puntos de Control 5 y 6 (10 capturas)

* **4.1.1 — Definición de `gold.sp_Load_Dim_Product` (SCD Tipo 1):** Implementación de actualización de atributos existentes e inserción de nuevos productos.
  ![Código del procedimiento sp_Load_Dim_Product](Imagenes/4_1_1_Query_SCD_1_MERGE.png)

* **4.1.2 — Compilación exitosa de `gold.sp_Load_Dim_Product`:** Confirmación en `WH_Gold` de que el procedimiento ha quedado registrado en el esquema `gold`.
  ![Compilación de sp_Load_Dim_Product](Imagenes/4_1_2_Query_SCD_1_MERGE.png)

* **4.2.1 — Definición de `gold.sp_Load_Dim_Customer` (Paso 1: Expiración SCD Tipo 2):** Lógica `UPDATE` para cerrar registros vigentes cuando se detecta un cambio de atributos en Silver.
  ![Código SCD Tipo 2 - Expiración de registros](Imagenes/4_2_1_Query_SCD_2.png)

* **4.2.2 — Definición de `gold.sp_Load_Dim_Customer` (Paso 2: Inserción de nuevas versiones):** Lógica `INSERT` para dar de alta la nueva fila vigente con `RecIsCurrent = 1` y `RecEndDate = '9999-12-31'`.
  ![Código SCD Tipo 2 - Inserción de nuevas versiones](Imagenes/4_2_2_Query_SCD_2.png)

* **4.2.3 — Compilación exitosa de `gold.sp_Load_Dim_Customer`:** Verificación de despliegue correcto del procedimiento almacenado SCD Tipo 2 en `WH_Gold`.
  ![Compilación de sp_Load_Dim_Customer](Imagenes/4_2_3_Query_SCD_2.png)

* **4.3.1 — Definición de `gold.sp_Load_Fact_Sales` (Carga Incremental):** Lógica idempotente mediante `WHERE NOT EXISTS` sobre `(OrderNumber, OrderLine)` para evitar duplicar ventas ya cargadas.
  ![Código de carga incremental Fact_Sales](Imagenes/4_3_1_Query_Carga_Incremental_Fact.png)

* **4.3.2 — Compilación exitosa de `gold.sp_Load_Fact_Sales`:** Confirmación en el editor SQL de `WH_Gold` de la creación del procedimiento incremental.
  ![Compilación de sp_Load_Fact_Sales](Imagenes/4_3_2_Query_Carga_Incremental_Fact.png)

* **4.4.1 — Simulación de mudanza en `NB_02_Silver_Limpieza` (`C001`):** Ejecución de código PySpark en `LH_Silver` actualizando la ciudad de **Ana García (`C001`)** de **Madrid** a **Zaragoza**.
  ![Simulación de cambio de ciudad de Ana García en Silver](Imagenes/4_4_1_Mudanza_Ana_Garcia.png)

* **4.4.2 — Ejecución de `EXEC gold.sp_Load_Dim_Customer;` en `WH_Gold`:** Lanzamiento del procedimiento SCD Tipo 2 para propagar la mudanza desde Silver hacia Gold.
  ![Ejecución de sp_Load_Dim_Customer](Imagenes/4_4_2_Ejecutar_Procedimiento.png)

* **4.4.3 — Verificación del Punto de Control 5 (Histórico SCD Tipo 2):** Consulta sobre `C001` demostrando las dos versiones históricas: `Customer_SK = 1` en **Madrid** expirada (`RecIsCurrent = 0`) y `Customer_SK = 7` en **Zaragoza** vigente (`RecIsCurrent = 1`).
  ![Punto de Control 5 - Dos versiones históricas de C001](Imagenes/4_4_3_Comprobar_Efectos.png)

---

## 7. Fase 5: Orquestación End-to-End con Data Pipelines (`PL_Medallion`)

Se diseñó el pipeline de integración **`PL_Medallion`** para encadenar secuencialmente mediante dependencias de éxito (*On success*) todas las etapas del ciclo de vida del dato:

1. **`NB_01_Bronze_Ingesta` (Notebook):** Extracción de ficheros crudos CSV hacia `LH_Bronze`.
2. **`NB_02_Silver_Limpieza` (Notebook):** Limpieza y conformación hacia tablas Delta en `LH_Silver`.
3. **`sp_Load_Dim_Product` (Stored Procedure):** Actualización SCD Tipo 1 en `WH_Gold`.
4. **`sp_Load_Dim_Customer` (Stored Procedure):** Actualización SCD Tipo 2 en `WH_Gold`.
5. **`sp_Load_Fact_Sales` (Stored Procedure):** Carga incremental de hechos en `WH_Gold`.
6. **`Semantic model refresh1` (Semantic Model Refresh):** Ejecución del *framing* de Direct Lake sobre `SM_Ventas` mediante conexión autenticada `PowerBIDatasets`.
7. **`Outlook` (Office 365 Email):** Envío automático de correo electrónico con el resumen ejecutivo de finalización de carga.

> **Nota sobre notificaciones:** Inicialmente se configuró la actividad de notificación mediante Microsoft Teams (`Notificacion_fin_carga`), pero debido a las restricciones de aprovisionamiento de conectores de Teams en el tenant de prueba, se sustituyó por **Office 365 Email (`Outlook`)** autenticada con cuenta organizacional, verificando la recepción real del mensaje en la bandeja de entrada.

### Evidencias de Diseño, Configuración y Ejecución del Pipeline (20 capturas)

* **5.1.1 — Creación del Data Pipeline `PL_Medallion`:** Inicialización del lienzo de orquestación dentro del workspace `WS-DP600`.
  ![Creación del pipeline PL_Medallion](Imagenes/5_1_1_PL_Medallion.png)

* **5.1.2 — Adición del primer bloque `Notebook` al lienzo:** Incorporación de la actividad encargada de ejecutar la ingesta Bronze.
  ![Adición de actividad Notebook](Imagenes/5_1_2_Annadimos_Notebook.png)

* **5.1.3 — Vinculación con `NB_01_Bronze_Ingesta`:** Selección del workspace `WS-DP600` y del notebook `NB_01_Bronze_Ingesta` en la pestaña *Settings*.
  ![Conexión con NB_01_Bronze_Ingesta](Imagenes/5_1_3_Conectar_NB_con_Bronze_Ingesta.png)

* **5.1.4 — Vinculación del segundo bloque con `NB_02_Silver_Limpieza`:** Encadenamiento mediante flecha verde (*On success*) hacia el notebook de limpieza Silver.
  ![Conexión con NB_02_Silver_Limpieza](Imagenes/5_1_4_Conectar_Segundo_NB_con_Silver_Limpieza.png)

* **5.1.5 — Adición del bloque `Stored procedure` para `Dim_Product`:** Incorporación de la primera tarea T-SQL de carga dimensional en Gold.
  ![Adición de Stored Procedure para Dim_Product](Imagenes/5_1_5_Annadimos_SP_Load_Dim_Product.png)

* **5.1.6 — Conexión de `sp_Load_Dim_Product` con `WH_Gold`:** Selección de la conexión al Data Warehouse y del procedimiento `gold.sp_Load_Dim_Product`.
  ![Conexión de sp_Load_Dim_Product con WH_Gold](Imagenes/5_1_6_Conectar_SP_Load_Dim_Produc_Con_WH_Gold.png)

* **5.1.7 — Configuración de `sp_Load_Dim_Customer`:** Encadenamiento del procedimiento almacenado de gestión SCD Tipo 2 de clientes.
  ![Configuración de sp_Load_Dim_Customer](Imagenes/5_1_7_Creado_SP_Load_Dim_Customer.png)

* **5.1.8 — Configuración de `sp_Load_Fact_Sales`:** Encadenamiento del procedimiento almacenado de carga incremental de la tabla de hechos.
  ![Configuración de sp_Load_Fact_Sales](Imagenes/5_1_8_Creado_sp_Load_Fact_Sales.png)

* **5.1.9 — Adición de la actividad `Semantic model refresh`:** Incorporación del bloque encargado de actualizar el *framing* de Direct Lake tras cargar Gold.
  ![Adición de Semantic model refresh](Imagenes/5_1_9_Crear_Semantic_Model_Refresh.png)

* **5.1.10 — Configuración inicial del bloque de notificación Teams (`Notificacion_fin_carga`):** Primera estructura completa del flujo de 7 actividades encadenadas.
  ![Configuración inicial de Notificacion_fin_carga con Teams](Imagenes/5_1_10_Notificacion_Teams_Creado.png)

* **5.1.11 — Validación intermedia y desactivación temporal de actividades pendientes:** Uso de *Deactivate activities* para guardar el pipeline mientras se construía el modelo semántico `SM_Ventas`.
  ![Validación y desactivación temporal de actividades](Imagenes/5_1_11_Desactivar_Actividades_Guardar.png)

* **5.1.12 — Asignación del modelo semántico `SM_Ventas`:** Vinculación del workspace `WS-DP600` y del modelo `SM_Ventas` dentro de `Semantic model refresh1`.
  ![Asignación de SM_Ventas en el pipeline](Imagenes/5_1_12_Asignar_SM_Ventas.png)

* **5.1.13 — Selección del origen `Power BI Semantic Model`:** Apertura del asistente *Get data* para establecer las credenciales de actualización de Direct Lake.
  ![Selección de origen Power BI Semantic Model](Imagenes/5_1_13_SM_Ventas_Connection.png)

* **5.1.14 — Autenticación OAuth (`PowerBIDatasets`):** Configuración de la conexión organizacional necesaria para ejecutar el *framing* automático desde el pipeline.
  ![Autenticación PowerBIDatasets](Imagenes/5_1_14_Connect_Data_Source_SM_Ventas.png)

* **5.1.15 — Sustitución de Teams por Office 365 Email (`Outlook`):** Reemplazo de la actividad de Teams por el conector nativo de correo corporativo para evitar bloqueos de tenant.
  ![Cambio de Teams por Outlook en el pipeline](Imagenes/5_1_15_Cambiar_Teams_Por_Outlook.png)

* **5.1.16 — Autenticación de la conexión `MicrosoftOutlook`:** Vinculación de la cuenta organizacional en el conector de Office 365 Email.
  ![Autenticación de conexión MicrosoftOutlook](Imagenes/5_1_16_Connection_Outlook.png)

* **5.1.17 — Parametrización del destinatario, asunto y cuerpo del correo:** Redacción del resumen ejecutivo con el estado de cada capa (Bronze, Silver, Gold y Direct Lake framing).
  ![Configuración del mensaje de correo en Outlook](Imagenes/5_1_17_Datos_Envio_Correo.png)

* **5.1.18 — Lanzamiento de la ejecución completa (`Run`):** Inicio de la ejecución orquestada de punta a punta de las 7 actividades de `PL_Medallion`.
  ![Ejecución completa de PL_Medallion](Imagenes/5_1_18_Run_Pipeline.png)

* **5.1.19 — Finalización exitosa de todo el pipeline (`Succeeded`):** Vista del lienzo con las 7 actividades completadas en verde secuencialmente.
  ![Pipeline PL_Medallion completado con éxito](Imagenes/5_1_19_Pipeline_Completado.png)

* **5.1.20 — Confirmación de recepción del correo en Outlook:** Evidencia del correo `PL_Medallion completado` recibido en la bandeja de entrada tras finalizar el pipeline.
  ![Correo recibido confirmando la carga de PL_Medallion](Imagenes/5_1_20_Correo_Recibido.png)

---

## 8. Fase 6: Modelo Semántico Direct Lake (`SM_Ventas`) y Medidas DAX

Desde `WH_Gold` se creó el modelo semántico **`SM_Ventas`** en modo **Direct Lake on SQL**, incorporando las 5 tablas del esquema `gold`. En la vista editable de modelado (*Model view*) se aplicaron las siguientes configuraciones:

1. **Relaciones del Star Schema:**
   * `Fact_Sales[OrderDateKey]` $\rightarrow$ `Dim_Date[DateKey]` (Muchos a uno, **activa**).
   * `Fact_Sales[ShipDateKey]` $\rightarrow$ `Dim_Date[DateKey]` (Muchos a uno, **inactiva**, habilitando *role-playing dimension* por fecha de envío).
   * `Fact_Sales[Customer_SK]` $\rightarrow$ `Dim_Customer[Customer_SK]` (Muchos a uno, **activa**).
   * `Fact_Sales[Product_SK]` $\rightarrow$ `Dim_Product[Product_SK]` (Muchos a uno, **activa**).
   * `Fact_Sales[Store_SK]` $\rightarrow$ `Dim_Store[Store_SK]` (Muchos a uno, **activa**).
2. **Tabla de Fechas y Jerarquía:** Se marcó `Dim_Date` como tabla de fechas oficial sobre `FullDate`, se ordenó `MonthName` por la columna numérica `Month` y se creó la jerarquía **`Calendario`** (`Year` $\rightarrow$ `QuarterName` $\rightarrow$ `MonthName` $\rightarrow$ `Day`).
3. **Higiene del Modelo:** Se ocultaron todas las claves subrogadas, los metadatos técnicos de auditoría y las columnas numéricas brutas de `Fact_Sales` para obligar a consumir las medidas DAX centralizadas en la tabla `_Medidas` (`Documentos_Tecnicos/04_Medidas_SM_Ventas.dax`).

### Catálogo de Medidas DAX Implementadas (`_Medidas`)

| Categoría | Medida DAX | Fórmula | Formato |
| :--- | :--- | :--- | :--- |
| **Base** | `Ventas Netas` | `SUM ( Fact_Sales[NetAmount] )` | Moneda (2 dec.) |
| **Base** | `Ventas Brutas` | `SUM ( Fact_Sales[GrossAmount] )` | Moneda (2 dec.) |
| **Base** | `Unidades` | `SUM ( Fact_Sales[Quantity] )` | Entero (`#,##0`) |
| **Base** | `Descuento Total` | `SUM ( Fact_Sales[DiscountAmount] )` | Moneda (2 dec.) |
| **Degenerate Dim.** | `Nº Pedidos` | `DISTINCTCOUNT ( Fact_Sales[OrderNumber] )` | Entero (`#,##0`) |
| **Degenerate Dim.** | `Nº Líneas` | `COUNTROWS ( Fact_Sales )` | Entero (`#,##0`) |
| **Patrón Ratio** | `% Descuento` | `DIVIDE ( [Descuento Total], [Ventas Brutas] )` | Porcentaje (`0.0%`) |
| **Patrón Ratio** | `Ticket Medio` | `DIVIDE ( [Ventas Netas], [Nº Pedidos] )` | Moneda (2 dec.) |
| **Role-Playing** | `Ventas por Fecha de Envío` | `CALCULATE ( [Ventas Netas], USERELATIONSHIP ( Fact_Sales[ShipDateKey], Dim_Date[DateKey] ) )` | Moneda (2 dec.) |
| **Role-Playing** | `Días Medios de Envío` | `AVERAGEX ( Fact_Sales, DATEDIFF ( RELATED ( Dim_Date[FullDate] ), CALCULATE ( MAX ( Dim_Date[FullDate] ), USERELATIONSHIP ( Fact_Sales[ShipDateKey], Dim_Date[DateKey] ) ), DAY ) )` | Decimal (2 dec.) |
| **Time Intelligence** | `Ventas Netas AA` | `CALCULATE ( [Ventas Netas], SAMEPERIODLASTYEAR ( Dim_Date[FullDate] ) )` | Moneda (2 dec.) |
| **Time Intelligence** | `Variación YoY %` | `VAR Actual = [Ventas Netas] VAR Anterior = [Ventas Netas AA] RETURN DIVIDE ( Actual - Anterior, Anterior )` | Porcentaje (`0.0%`) |
| **Time Intelligence** | `Ventas Netas YTD` | `TOTALYTD ( [Ventas Netas], Dim_Date[FullDate] )` | Moneda (2 dec.) |

### Evidencias del Modelado Semántico y Validación Cruzada (36 capturas)

* **6.1.1 — Creación de `SM_Ventas` en modo Direct Lake on SQL:** Selección de las 5 tablas del esquema `gold` desde `WH_Gold`.
  ![Creación del modelo semántico SM_Ventas](Imagenes/6_1_1_SM_Ventas.png)

* **6.2.1 — Apertura de la vista editable (*Model view*):** Conversión al formato de almacenamiento de modelos grandes para habilitar la edición web.
  ![Vista editable de SM_Ventas](Imagenes/6_2_1_Visualizacion_Editable_SM_Ventas.png)

* **6.2.2 — Relación activa por fecha de pedido (`OrderDateKey` $\rightarrow$ `DateKey`):** Configuración de cardinalidad muchos a uno (`*:1`) con dirección de filtro único.
  ![Relación Fact_Sales[OrderDateKey] a Dim_Date[DateKey]](Imagenes/6_2_2_Relationship_Fact_Sales[OrderDateKey]_Dim_Date[DateKey].png)

* **6.2.3 — Relación inactiva por fecha de envío (`ShipDateKey` $\rightarrow$ `DateKey`):** Desactivación explícita de la relación secundaria para evitar ambigüedad de rutas y habilitar `USERELATIONSHIP`.
  ![Relación inactiva Fact_Sales[ShipDateKey] a Dim_Date[DateKey]](Imagenes/6_2_3_Relationship_Fact_Sales[ShipDateKey]_Dim_Date[DateKey].png)

* **6.2.4 — Relación con clientes (`Customer_SK` $\rightarrow$ `Customer_SK`):** Vinculación entre la tabla de hechos y la dimensión SCD Tipo 2.
  ![Relación Fact_Sales[Customer_SK] a Dim_Customer[Customer_SK]](Imagenes/6_2_4_Relationship_Fact_Sales[Customer_SK]_Dim_Customer[Customer_SK].png)

* **6.2.5 — Relación con productos (`Product_SK` $\rightarrow$ `Product_SK`):** Vinculación entre ventas y el catálogo de productos.
  ![Relación Fact_Sales[Product_SK] a Dim_Product[Product_SK]](Imagenes/6_2_5_Relationship_Fact_Sales[Product_SK]_Dim_Product[Product_SK].png)

* **6.2.6 — Relación con tiendas (`Store_SK` $\rightarrow$ `Store_SK`):** Vinculación entre ventas y sucursales/canales.
  ![Relación Fact_Sales[Store_SK] a Dim_Store[Store_SK]](Imagenes/6_2_6_Relationship_Fact_Sales[Store_SK]_Dim_Store[Store_SK].png)

* **6.3.1 — Configuración de `Dim_Date` como tabla de fechas:** Selección de la opción *Mark as date table* en el menú contextual de la dimensión calendario.
  ![Marcar Dim_Date como tabla de fechas](Imagenes/6_3_1_Mark_Date_Table_Dim_Date.png)

* **6.3.2 — Validación de la columna `FullDate`:** Confirmación de unicidad y continuidad de fechas requerida por las funciones de *Time Intelligence* en DAX.
  ![Validación de FullDate como columna de fecha](Imagenes/6_3_2_Confirm_Mark_Date_Table_Dim_Date.png)

* **6.3.3 — Ocultación de claves subrogadas y columnas de auditoría:** Aplicación de *Hide in report view* sobre las claves `*_SK`, `DateKey`, `ShipDateKey` y campos `Rec*`.
  ![Ocultación de claves técnicas y metadatos](Imagenes/6_3_3_Ocultar_Datos.png)

* **6.3.4 — Ocultación de métricas numéricas brutas en `Fact_Sales`:** Ocultación de `Quantity`, `UnitPrice`, `DiscountAmount`, `GrossAmount` y `NetAmount` para forzar el uso de medidas DAX explícitas.
  ![Ocultación de columnas numéricas en Fact_Sales](Imagenes/6_3_4_Ocultar_Columnas_Numericas.png)

* **6.3.5 — Creación de la jerarquía `Calendario` (Nivel 1: `Year`):** Inicio de la jerarquía temporal desde el atributo año en `Dim_Date`.
  ![Creación de la jerarquía Calendario](Imagenes/6_3_5_Create_Herarchy.png)

* **6.3.6 — Adición de `QuarterName` a `Calendario`:** Incorporación del segundo nivel jerárquico correspondiente al trimestre.
  ![Adición de QuarterName a Calendario](Imagenes/6_3_6_Annadir_Quarter_Name_Calendario.png)

* **6.3.7 — Adición de `MonthName` a `Calendario`:** Incorporación del tercer nivel jerárquico correspondiente al nombre del mes.
  ![Adición de MonthName a Calendario](Imagenes/6_3_7_Annadir_Month_Name_Calendario.png)

* **6.3.8 — Adición de `Day` a `Calendario`:** Cierre del cuarto nivel jerárquico permitiendo el *drill-down* completo hasta el día.
  ![Adición de Day a Calendario](Imagenes/6_3_8_Annadir_Day_Calendario.png)

* **6.3.9 — Ordenación cronológica de `MonthName` por `Month`:** Ajuste en *Properties* $\rightarrow$ *Advanced* $\rightarrow$ *Sort by column* para evitar la ordenación alfabética de los meses.
  ![Ordenación de MonthName por Month](Imagenes/6_3_9_MonthName_Sorted_Month.png)

* **6.4.1 — Creación de la tabla de medidas `_Medidas`:** Definición de una tabla dedicada para alojar y organizar todos los cálculos DAX del modelo.
  ![Creación de la tabla de medidas _Medidas](Imagenes/6_4_1_New_Column.png)

* **6.4.2a — Introducción de las medidas base:** Creación de `Ventas Netas`, `Ventas Brutas`, `Unidades` y `Descuento Total` dentro de `_Medidas`.
  ![Medidas base introducidas](Imagenes/6_4_2_Medidas_Base_Introducidas.png)

* **6.4.2b — Introducción de medidas de *degenerate dimension*:** Creación de `Nº Pedidos` (`DISTINCTCOUNT`) y `Nº Líneas` (`COUNTROWS`) sobre `Fact_Sales`.
  ![Medidas de degenerate dimension introducidas](Imagenes/6_4_2_Medidas_Degenerate_Dimension_Introducidas.png)

* **6.4.3 — Introducción de medidas con patrón de ratio:** Creación de `% Descuento` y `Ticket Medio` empleando `DIVIDE()` para proteger frente a divisiones por cero.
  ![Medidas de patrón de ratio introducidas](Imagenes/6_4_3_Medidas_Patron_Del_Ratio_Introducidas.png)

* **6.4.4 — Introducción de medidas de *role-playing dimension*:** Creación de `Ventas por Fecha de Envío` y `Días Medios de Envío` activando la relación secundaria con `USERELATIONSHIP`.
  ![Medidas con USERELATIONSHIP introducidas](Imagenes/6_4_4_Medidas_USERELATIONSHIP_Introducidas.png)

* **6.4.5 — Introducción de medidas de *Time Intelligence*:** Creación de `Ventas Netas AA`, `Variación YoY %` y `Ventas Netas YTD`.
  ![Medidas de Time Intelligence introducidas](Imagenes/6_4_5_Medidas_Time_intelligence_Introducidas.png)

* **6.4.6 — Formateo de `% Descuento`:** Configuración de formato personalizado `0.0%` (1 decimal).
  ![Formateo de % Descuento](Imagenes/6_4_6_Descuento_Formato.png)

* **6.4.7 — Formateo de `Descuento Total`:** Configuración como moneda con separador de miles y 2 decimales.
  ![Formateo de Descuento Total](Imagenes/6_4_7_Descuento_Total_Formato.png)

* **6.4.8 — Revisión de fórmula DAX de `Días Medios de Envío`:** Inspección de la expresión iterativa `AVERAGEX` con `DATEDIFF` y `USERELATIONSHIP`.
  ![Fórmula DAX de Días Medios de Envío](Imagenes/6_4_8_Dias_Medios_Envio_Mostrar.png)

* **6.4.9 — Formateo de `Nº Líneas`:** Configuración como número entero (*Whole number*) con separador de miles y 0 decimales.
  ![Formateo de Nº Líneas](Imagenes/6_4_9_No_Lineas_Formato.png)

* **6.4.10 — Formateo de `Nº Pedidos`:** Configuración como número entero (*Whole number*) con separador de miles y 0 decimales.
  ![Formateo de Nº Pedidos](Imagenes/6_4_10_No_Pedidos_Formato.png)

* **6.4.11 — Formateo de `Ticket Medio`:** Configuración como moneda con 2 decimales.
  ![Formateo de Ticket Medio](Imagenes/6_4_11_Ticket_medio_Formato.png)

* **6.4.12 — Formateo de `Unidades`:** Configuración como número entero con separador de miles y 0 decimales.
  ![Formateo de Unidades](Imagenes/6_4_12_Unidades_Formato.png)

* **6.4.13 — Formateo de `Variación YoY %`:** Configuración de porcentaje personalizado a 1 decimal (`0.0%`).
  ![Formateo de Variación YoY %](Imagenes/6_4_13_Variacion_YoY_Formato.png)

* **6.4.14 — Formateo de `Ventas Brutas`:** Configuración como moneda con separador de miles y 2 decimales.
  ![Formateo de Ventas Brutas](Imagenes/6_4_14_Ventas_Brutas_Formato.png)

* **6.4.15 — Formateo de `Ventas Netas`:** Configuración como moneda con separador de miles y 2 decimales.
  ![Formateo de Ventas Netas](Imagenes/6_4_15_Ventas_Netas_Formato.png)

* **6.4.16 — Revisión de fórmula DAX de `Ventas Netas AA`:** Verificación del cálculo interanual mediante `SAMEPERIODLASTYEAR(Dim_Date[FullDate])`.
  ![Fórmula DAX de Ventas Netas AA](Imagenes/6_4_16_Ventas_Netas_AA_Mostrar.png)

* **6.4.17 — Revisión de fórmula DAX de `Ventas Netas YTD`:** Verificación del acumulado anual mediante `TOTALYTD([Ventas Netas], Dim_Date[FullDate])`.
  ![Fórmula DAX de Ventas Netas YTD](Imagenes/6_4_17_Ventas_Netas_YTD_Mostrar.png)

* **6.4.18 — Revisión de fórmula DAX de `Ventas por Fecha de Envío`:** Verificación de la activación dinámica de la relación `ShipDateKey` mediante `USERELATIONSHIP`.
  ![Fórmula DAX de Ventas por Fecha de Envío](Imagenes/6_4_18_Ventas_Por_Fecha_Envio_Mostrar.png)

* **6.5.1 — Validación cruzada T-SQL en `WH_Gold` vs `SM_Ventas` (Punto de Control 7):** Ejecución de la consulta agregada en `WH_Gold` obteniendo **`VentasNetas = 1,537,141.92`**, **`Unidades = 3,609`**, **`NumPedidos = 1,200`** y **`PctDescuento = 0.049607`** (`5.0%`), cifras idénticas a las devueltas por Direct Lake en Power BI.
  ![Validación cruzada SQL vs DAX](Imagenes/6_5_1_Query_Validacion_Cruzada.png)

---

## 9. Fase 7: Explotación Visual en Power BI (`RPT_Ventas`)

Sobre el modelo semántico `SM_Ventas` se construyó el informe **`RPT_Ventas`** estructurado en tres páginas analíticas ejecutivas:

### Evidencias del Informe Power BI (`RPT_Ventas`) (4 capturas)

* **7.1.1 — Creación y guardado del informe `RPT_Ventas`:** Generación del reporte conectado en vivo en modo Direct Lake al modelo semántico `SM_Ventas` dentro de `WS-DP600`.
  ![Creación y guardado del informe RPT_Ventas](Imagenes/7_1_1_Create_RPT_Ventas.png)

* **7.2.1 — Página 1 (`Resumen Ejecutivo de Ventas`):** Contiene segmentadores por `Year` y `Segment`, cuatro tarjetas KPI (`Ticket Medio`, `Unidades`, `Ventas Netas`, `Nº Pedidos`), gráfico de barras horizontales de `Ventas Netas` por `Category` (*Informática* vs *Oficina*), gráfico de líneas comparando `Ventas Netas` frente a `Ventas Netas AA` por `YearMonth`, y matriz jerárquica desplegable (`Calendario` $\times$ `Channel`) con `Ventas Netas` y `Variación YoY %`.
  ![Página 1 - Resumen Ejecutivo de Ventas](Imagenes/7_2_Pagina_1.png)

* **7.2.2 — Página 2 (`Logística (role-playing dimension)`):** Compara las ventas imputadas por fecha de pedido (`Ventas Netas`) frente a las ventas imputadas por fecha de envío (`Ventas por Fecha de Envío` mediante `USERELATIONSHIP`) a lo largo de los 12 meses del año (`MonthName` ordenado cronológicamente), desglosado por tienda (`Contoso Diagonal`, `Contoso Gran Vía`, `Contoso Online`), confirmando que el total global coincide al céntimo (`$1,537,141.92`).
  ![Página 2 - Logística y Role-Playing Dimension](Imagenes/7_2_Pagina_2.png)

* **7.2.3 — Página 3 (`Efecto del SCD Tipo 2`):** Tabla analítica por cliente (`FullName`, `City`, `Ventas Netas`, `Nº Pedidos`) acompañada de segmentación por `CustomerCode` (`C001`).
  ![Página 3 - Efecto del SCD Tipo 2](Imagenes/7_2_Pagina_3.png)

---

## 10. Bitácora de Errores, Troubleshooting y Hallazgos Técnicos

Durante la implementación se registraron y resolvieron las siguientes incidencias reales propias de entornos cloud en Microsoft Fabric:

| \# | Fase | Error / Síntoma Detectado | Causa Raíz | Solución Aplicada |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **1.1 Ingesta Bronze** | `Py4JJavaError: java.io.FileNotFoundException: 404 ArtifactNotFound: Artifact 'LH_Bronze.Lakehouse' is not found in workspace 'WS-DP600-Lab'` (`1_1_4`) | El código de plantilla tenía fijado el nombre de workspace `WS-DP600-Lab`, mientras que el entorno desplegado se creó como `WS-DP600`. | Se actualizó la variable `WORKSPACE = "WS-DP600"` en la ruta ABFS (`1_1_5`), ejecutándose correctamente (`1_1_6`). |
| **2** | **3.3 Carga Gold** | Al ejecutar 3 veces el bloque de carga inicial de dimensiones, los conteos pasaron a `30`, `12` y `21` filas en lugar de `10`, `4` y `7` (`3_3_2`). | El script inicial usa `INSERT INTO` sin limpieza previa y en Fabric Warehouse las restricciones `PRIMARY KEY` son `NOT ENFORCED`, por lo que el motor no bloquea duplicados. | Se ejecutó `TRUNCATE TABLE` sobre las tres dimensiones (`3_3_3`) y se lanzó una única carga limpia, verificando los conteos exactos (`3_3_5`). |
| **3** | **3.3 Cross-DB Query** | Fallo de resolución de objeto al consultar `LH_Silver.dbo.dim_producto_src` desde el editor SQL de `WH_Gold`. | En Fabric Warehouse, las consultas entre bases de datos requieren vincular explícitamente el SQL Analytics Endpoint del Lakehouse en el explorador del Warehouse. | Se añadió `LH_Silver` mediante `+ Warehouses` en el panel Explorer de `WH_Gold` (`3_3_1`). |
| **4** | **5.1 Pipeline** | Errores de validación en `PL_Medallion` al guardar con actividades incompletas y falta de permisos de aprovisionamiento para el conector de Microsoft Teams. | Fabric impide guardar cambios si existen actividades obligatorias sin conexión configurada, y el tenant restringía el alta del conector de Teams. | Se usó **Deactivate activities** (`5_1_11`) para guardar el progreso, se autenticó `PowerBIDatasets` para `SM_Ventas` (`5_1_14`) y se sustituyó Teams por **Office 365 Email (`Outlook`)** (`5_1_15`–`5_1_17`). |
| **5** | **5.1 & 7.2 SCD2** | En `7_2_Pagina_3.png`, Ana García (`C001`) vuelve a mostrarse bajo `Madrid` tras ejecutar el pipeline completo. | Al lanzar `PL_Medallion` de punta a punta (`5_1_19`), `NB_01` y `NB_02` regeneraron el dataset base original (`Madrid`), provocando que `sp_Load_Dim_Customer` detectara una nueva transición Zaragoza $\rightarrow$ Madrid en la tabla de dimensión. | El comportamiento confirma que el mecanismo SCD Tipo 2 es activo e idempotente; el histórico de las dos versiones previas quedó evidenciado en el Punto de Control 5 (`4_4_3`). |
| **6** | **6.4 & 7.2 DAX** | En `7_2_Pagina_2.png`, la tarjeta `Días Medios de Envío` muestra `0.00` a pesar de existir diferencia de 1 a 7 días entre pedido y envío. | Dentro de `AVERAGEX(Fact_Sales, ...)`, la transición de contexto filtra `Dim_Date` mediante la relación activa (`OrderDateKey`); al invocar `USERELATIONSHIP(ShipDateKey, DateKey)` sin limpiar filtros previos en `Dim_Date`, la intersección devuelve la misma fecha. | Para cálculos de diferencia entre dos fechas de rol en DAX sobre tablas iteradas, se recomienda incluir `REMOVEFILTERS(Dim_Date)` dentro del `CALCULATE` interno o precalcular los días de tránsito en la capa Gold. |