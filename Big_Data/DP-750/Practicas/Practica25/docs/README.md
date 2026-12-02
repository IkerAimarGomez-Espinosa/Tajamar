# 🧗🏽‍♂️ Práctica 25 — Pipeline ETL Medallion en Azure Databricks y Power BI (TechVentas S.L.)

![Azure Databricks](https://img.shields.io/badge/Azure_Databricks-Serverless_Compute-FF3621?style=for-the-badge&logo=databricks&logoColor=white)
![Apache Spark](https://img.shields.io/badge/PySpark-Delta_Lake-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)
![Unity Catalog](https://img.shields.io/badge/Governance-Unity_Catalog-0078D4?style=for-the-badge&logo=microsoftazure&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-Desktop-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)

---

## 📋 Tabla de Contenidos

1. [Descripción del Escenario y Objetivos](#1-descripción-del-escenario-y-objetivos)
2. [Arquitectura de la Solución y Decisiones Técnicas](#2-arquitectura-de-la-solución-y-decisiones-técnicas)
3. [Estructura del Proyecto](#3-estructura-del-proyecto)
4. [Desarrollo del Pipeline ETL por Fases](#4-desarrollo-del-pipeline-etl-por-fases)
   - [Fase 1: Generación de Datos Sintéticos (`01_generacion_datos`)](#fase-1-generación-de-datos-sintéticos-01_generacion_datos)
   - [Fase 2: Capa Bronze — Ingesta Raw (`02_bronze`)](#fase-2-capa-bronze--ingesta-raw-02_bronze)
   - [Fase 3: Capa Silver — Limpieza y Calidad de Datos (`03_silver`)](#fase-3-capa-silver--limpieza-y-calidad-de-datos-03_silver)
   - [Fase 4: Capa Gold — Modelado Analítico y KPIs (`04_gold`)](#fase-4-capa-gold--modelado-analítico-y-kpis-04_gold)
   - [Fase 5: Capacidades Avanzadas de Delta Lake (`05_delta_avanzado`)](#fase-5-capacidades-avanzadas-de-delta-lake-05_delta_avanzado)
5. [Explotación Visual en Power BI Desktop](#5-explotación-visual-en-power-bi-desktop)
6. [Resumen de Resultados e Inventario Final](#6-resumen-de-resultados-e-inventario-final)
7. [Gestión de Costes y Gobernanza](#7-gestión-de-costes-y-gobernanza)

---

## 1. Descripción del Escenario y Objetivos

En esta práctica se desempeña el rol de **Data Engineer** para **TechVentas S.L.**, una compañía española de comercio electrónico con operaciones multicanal (*Web*, *App Móvil*, *Tienda Física* y *Teléfono*). 

El objetivo principal es diseñar, implementar y validar un pipeline de ingeniería de datos de extremo a extremo (*End-to-End*) sobre **Azure Databricks**, aplicando la **Arquitectura Medallion** (*Bronze → Silver → Gold*) sobre **Delta Lake** y **Unity Catalog**, para finalmente exponer los indicadores clave de negocio (KPIs) en un cuadro de mando interactivo en **Power BI Desktop**.

### Objetivos Técnicos Específicos
* Simular un entorno de ingesta realista mediante datos sintéticos con anomalías intencionadas (valores nulos, formatos de fecha inconsistentes, importes negativos y duplicados).
* Implementar almacenamiento gobernado mediante **Unity Catalog Volumes** y tablas gestionadas en formato **Delta**.
* Aplicar reglas de calidad de datos (*Data Quality*), tipado estricto y cálculo de métricas derivadas en la capa **Silver**.
* Construir tablas agregadas orientadas a negocio (*Data Marts*) mediante funciones de ventana (*Window Functions*) y agrupaciones en la capa **Gold**.
* Validar operaciones ACID y de mantenimiento en Delta Lake: **Time Travel**, **MERGE (Upsert)** y compactación de ficheros mediante **OPTIMIZE**.
* Conectar **Power BI Desktop** al **SQL Warehouse Serverless** mediante autenticación por *Personal Access Token (PAT)* y construir un dashboard ejecutivo.

---

## 2. Arquitectura de la Solución y Decisiones Técnicas

### Flujo de Datos End-to-End

```text
+-----------------------+      +-----------------------+      +-----------------------+      +-----------------------+
|   ORIGENES RAW (CSV)  | ---> |     CAPA BRONZE       | ---> |     CAPA SILVER       | ---> |      CAPA GOLD        |
|  Unity Catalog Volume |      |   Ingesta sin alterar |      |  Limpieza y Calidad   |      |   KPIs y Agregados    |
|  - ventas (2.000)     |      |   + Metadatos audit.  |      |  - ventas (1.848)     |      |  - ventas_mensual_cat |
|  - clientes (100)     |      |   Formato: Delta      |      |  - clientes (100)     |      |  - kpi_segmento       |
|  - productos (20)     |      |   Esquema: bronze     |      |  - productos (20)     |      |  - ranking_productos  |
+-----------------------+      +-----------------------+      +-----------------------+      |  - ventas_canal       |
                                                                                             +-----------+-----------+
                                                                                                         |
                                                                                                Conexión JDBC/ADBC
                                                                                                 (SQL Warehouse +
                                                                                                    Token PAT)
                                                                                                         |
                                                                                                         v
                                                                                             +-----------------------+
                                                                                             |   POWER BI DESKTOP    |
                                                                                             |  Dashboard_TechVentas |
                                                                                             +-----------------------+
```

### Adaptación Tecnológica: Serverless Compute + PySpark

De acuerdo con las directrices de ejecución de la práctica y las restricciones de cuota de infraestructura en suscripciones educativas de Azure (*Azure for Students*, limitadas a 4 vCPU y disponibilidad restringida de máquinas virtuales clásicas), la solución se ha ejecutado íntegramente sobre **Azure Databricks Serverless Compute** utilizando **PySpark** y **Spark SQL**.

Esta decisión arquitectónica conlleva las siguientes consideraciones técnicas implementadas en el código:
1. **Motor de Ejecución:** Uso de cómputo *Serverless* tanto para los notebooks de ingeniería de datos como para el *Serverless Starter Warehouse* utilizado por Power BI, eliminando tiempos de arranque de clúster y costes de red asociados a *NAT Gateways*.
2. **Gestión de Memoria en Serverless:** Se omite el uso explícito de `.cache()` / `.persist()` en los DataFrames intermedios, ya que el motor Serverless gestiona el almacenamiento en caché de forma automática y transparente.
3. **Resiliencia en Parseo de Fechas (Modo ANSI):** Dado que Serverless ejecuta Spark con el modo ANSI activado por defecto, el parseo de fechas heterogéneas (`dd/MM/yyyy` frente a `yyyy-MM-dd`) se implementó mediante `try_to_date()` para evitar excepciones en tiempo de ejecución ante formatos malformados.
4. **Catálogo Dinámico en Unity Catalog:** Resolución automática del catálogo activo del workspace mediante `SELECT current_catalog()` (`adb_dp750_7405615209931136`), garantizando portabilidad total entre entornos.

---

## 3. Estructura del Proyecto

La organización del repositorio y del workspace de Databricks sigue una separación modular por responsabilidades:

```text
practica25/
├── docs/
│   └── README.md                      # Documentación técnica completa (este documento)
├── imgs/
│   ├── 01_generar_datos.png           # Evidencia de generación de datos sintéticos
│   ├── 02_etl_bronze.png              # Evidencia de ingesta y registro en esquema Bronze
│   ├── 03_etl_silver.png              # Evidencia de limpieza e informe de calidad Silver
│   ├── 04_etl_gold.png                # Evidencia de KPIs y resumen ejecutivo Gold
│   ├── 05_delta_avanzado_01.png       # Evidencia de Time Travel en Delta Lake
│   ├── 05_delta_avanzado_02.png       # Evidencia de inventario completo del Lakehouse
│   └── 06_Powe_BI.png                 # Evidencia del Dashboard final en Power BI Desktop
└── notebooks/ (etl-techventas.dbc)
    ├── 01_generacion_datos/
    │   └── generar_datos.py           # Creación de Volume y datasets CSV con ruido
    ├── 02_bronze/
    │   └── etl_bronze.py              # Ingesta raw en Delta y metadatos de auditoría
    ├── 03_silver/
    │   └── etl_silver.py              # Validación, deduplicación, fechas e importes
    ├── 04_gold/
    │   └── etl_gold.py                # Enriquecimiento (JOINs) y 4 tablas de negocio
    └── 05_delta_avanzado/
        └── delta_avanzado.py          # DESCRIBE HISTORY, Time Travel, MERGE y OPTIMIZE
```

---

## 4. Desarrollo del Pipeline ETL por Fases

### Fase 1: Generación de Datos Sintéticos (`01_generacion_datos`)

En esta etapa se inicializa la estructura de almacenamiento no tabular dentro de Unity Catalog creando el esquema `default` y el volumen gestionado `/Volumes/<catalog>/default/techventas`, con subdirectorios para `raw`, `bronze`, `silver` y `gold`.

Utilizando una semilla fija (`random.Random(42)`) para asegurar la reproducibilidad de los experimentos, se generan tres ficheros CSV en la ruta `raw/`:
* **`clientes` (100 registros):** Identificador, nombre, ciudad (10 capitales españolas), segmento (*Premium*, *Estándar*, *Básico*), edad, fecha de registro y estado activo.
* **`productos` (20 registros):** Catálogo distribuido equitativamente en 4 categorías (*Deportes*, *Electrónica*, *Hogar* y *Moda*), con precios base entre `39,99 €` y `1.450,00 €`.
* **`ventas` (2.000 registros):** Transacciones del ejercicio 2024 con un **~10 % de datos sucios inyectados intencionadamente** para poner a prueba la capa Silver:
  * ~5 % de fechas en formato europeo `dd/MM/yyyy` en lugar del estándar ISO `yyyy-MM-dd`.
  * ~3 % de registros con `cliente_id = "NULL"`.
  * ~2 % de cantidades negativas (`-1`).
  * ~2 % de precios unitarios negativos (`-99.99`).
  * ~2 % de identificadores de venta (`venta_id`) duplicados.

![Generación de Datos Sintéticos](../imgs/01_generar_datos.png)


---

### Fase 2: Capa Bronze — Ingesta Raw (`02_bronze`)

La capa **Bronze** actúa como zona de aterrizaje inmutable (*Raw Ingestion*), preservando fielmente el dato tal y como llega de los sistemas origen (ERP y CRM) sin aplicar filtros ni transformaciones de negocio:

* **Lectura sin inferencia de esquema:** Se utiliza `.option("inferSchema", "false")` para ingestar todos los campos como `STRING`, evitando errores de lectura por datos corruptos.
* **Trazabilidad y Auditoría:** Se enriquecen los DataFrames con columnas técnicas de control: `_ingesta_ts` (marca temporal exacta), `_ingesta_fecha`, `_fuente` (`erp_ventas_v2`, `crm_sistema`, `erp_sistema`) y `_pipeline` (`batch_diario`).
* **Persistencia Delta y Metastore:** Los datos se escriben en formato Delta en el volumen y se registran como tablas gestionadas en el esquema `<catalog>.bronze` (`ventas`, `clientes` y `productos`).

En la ingesta inicial de `bronze.ventas` (2.000 registros), la distribución por estado muestra `1.233` ventas en estado *Completado*, `405` en *Devuelto* y `362` en *Pendiente*.

![Capa Bronze e Ingesta Raw](../imgs/02_etl_bronze.png)

---

### Fase 3: Capa Silver — Limpieza y Calidad de Datos (`03_silver`)

La capa **Silver** transforma los datos crudos en conjuntos de datos limpios, conformados y confiables (*Single Source of Truth*):

1. **Conformado de Maestros (`silver.clientes` y `silver.productos`):**
   * Conversión explícita de tipos (`IntegerType`, `DoubleType`, `BooleanType`, `DateType`).
   * Limpieza de espacios en blanco (`trim`) en campos textuales y eliminación de metadatos técnicos de ingesta.
   * Validación de integridad: clientes con `cliente_id` no nulo y edad entre 18 y 100 años (`100` registros válidos); productos con precio positivo (`20` registros válidos).
2. **Saneamiento de Transacciones (`silver.ventas`):**
   * **Filtrado de anomalías:** Descarte de registros con `cliente_id == "NULL"`, `cantidad <= 0` y `precio_unitario <= 0`.
   * **Deduplicación:** Eliminación de transacciones repetidas mediante `.dropDuplicates(["venta_id"])`.
   * **Normalización temporal:** Unificación de fechas mediante expresión condicional con `try_to_date` soportando tanto `dd/MM/yyyy` como `yyyy-MM-dd`, extrayendo además `anyo`, `mes`, `trimestre` y `dia_semana`.
   * **Cálculo de métricas financieras:** Generación de `importe_bruto`, `importe_descuento` e `importe_neto` redondeados a 2 decimales.

#### Informe de Calidad de Datos (Ventas)
| Métrica de Control | Registros | Porcentaje |
| :--- | :---: | :---: |
| **Entrada (`bronze.ventas`)** | 2.000 | 100,0 % |
| **Salida válida (`silver.ventas`)** | **1.848** | **92,4 %** |
| **Registros descartados (calidad/duplicados)** | 152 | 7,6 % |

![Capa Silver e Informe de Calidad](../imgs/03_etl_silver.png)

---

### Fase 4: Capa Gold — Modelado Analítico y KPIs (`04_gold`)

En la capa **Gold** se cruzan las tablas limpias de Silver (`ventas`, `clientes` y `productos`) y se filtran las operaciones efectivamente consolidadas (`estado == 'Completado'`) para construir cuatro tablas analíticas optimizadas para consumo BI en el esquema `<catalog>.gold`:

1. **`gold.ventas_mensual_categoria` (48 registros):** Evolución mensual y trimestral por categoría de producto, incluyendo número de ventas, unidades vendidas, facturación neta, ticket medio y total de descuentos aplicados.
2. **`gold.kpi_segmento` (29 registros):** Rendimiento comercial por segmento de cliente (*Básico*, *Estándar*, *Premium*) y ciudad, calculando transacciones, clientes activos, *revenue* total, pedido medio y *Customer Lifetime Value* (`clv_medio`).
3. **`gold.ranking_productos` (20 registros):** Clasificación de productos dentro de cada categoría utilizando funciones de ventana (`Window.partitionBy("categoria").orderBy(col("revenue").desc())` + `rank()`).
4. **`gold.ventas_canal` (48 registros):** Desglose mensual de ventas, facturación y ticket medio por canal de distribución (*Web*, *App Móvil*, *Tienda Física*, *Teléfono*).

#### Indicadores Globales Obtenidos (Ejercicio 2024)
* **Facturación Neta Total:** `1.953.741,60 EUR`
* **Categoría Líder en Ingresos:** `Deportes`
* **Canal Principal de Venta:** `Teléfono`

![Capa Gold y Resumen Ejecutivo](../imgs/04_etl_gold.png)

---

### Fase 5: Capacidades Avanzadas de Delta Lake (`05_delta_avanzado`)

Finalmente, se validaron las capacidades transaccionales y de mantenimiento del formato Delta Lake sobre la tabla `silver.ventas`:

* **Auditoría y Time Travel:** Consulta del historial de transacciones mediante `DESCRIBE HISTORY` y lectura retrospectiva de la versión inicial utilizando `.option("versionAsOf", 0)`, verificando la consistencia de los `1.848` registros antes y después de las modificaciones.

![Delta Lake Time Travel](../imgs/05_delta_avanzado_01.png)

* **Actualización Atómica (`MERGE`):** Ejecución de una operación *Upsert* mediante `DeltaTable.forName(...).merge(...)` para actualizar el estado de pedidos específicos (`V5`, `V12` y `V23`) sin necesidad de reescribir la tabla completa.
* **Compactación de Almacenamiento (`OPTIMIZE`):** Ejecución de `OPTIMIZE` sobre `silver.ventas` y verificación mediante `DESCRIBE DETAIL` para consolidar ficheros pequeños y optimizar el rendimiento de lectura.
* **Verificación de Inventario:** Comprobación automatizada del conteo de registros en las 10 tablas del Lakehouse.

![Inventario Completo Delta Lake](../imgs/05_delta_avanzado_02.png)

---

## 5. Explotación Visual en Power BI Desktop

Para la capa de visualización se conectó **Power BI Desktop** directamente al **Serverless Starter Warehouse** de Azure Databricks mediante el conector nativo (`Azure Databricks` con implementación `2.0 - ADBC`), utilizando el *Server Hostname*, el *HTTP Path* del SQL Warehouse y autenticación mediante **Personal Access Token (PAT)** con alcance `sql`.

Las 4 tablas de la capa `gold` se cargaron en modo **Importar** dentro del archivo `Dashboard_TechVentas.pbix`, diseñando un cuadro de mando ejecutivo compuesto por:

* **3 Tarjetas de KPIs Principales:**
  * *Facturación Neta Total:* **1,95 mill. €** (`Suma de facturacion_neta`).
  * *Volumen de Transacciones:* **1 mil** operaciones completadas (`Suma de transacciones`).
  * *Ticket Medio por Categoría/Mes:* **1,71 mil €** (`Promedio de ticket_medio`).
* **4 Visualizaciones Analíticas:**
  * *Evolución Mensual por Categoría (Gráfico de líneas):* Comparativa temporal de ingresos netos entre *Deportes*, *Electrónica*, *Hogar* y *Moda*.
  * *Revenue por Segmento y Ciudad (Barras horizontales apiladas):* Distribución geográfica de los ingresos según el perfil del cliente (*Básico*, *Premium*, *Estándar*).
  * *Top Productos por Categoría (Treemap):* Peso proporcional de cada artículo dentro de su familia de producto.
  * *Cuota de Facturación por Canal (Gráfico de áreas):* Estacionalidad y rendimiento comparativo entre *App Móvil*, *Teléfono*, *Tienda Física* y *Web*.
* **2 Segmentadores Interactivos:** Filtros dinámicos por **Trimestre** (1 a 4) y **Categoría** de producto.

![Dashboard Ejecutivo en Power BI Desktop](../imgs/06_Powe_BI.png)

---

## 6. Resumen de Resultados e Inventario Final

Al finalizar la ejecución completa del pipeline, el catálogo de Unity Catalog queda estructurado con las siguientes 10 tablas Delta gestionadas:

| Capa Medallion | Esquema | Tabla | Registros | Descripción Funcional |
| :--- | :--- | :--- | :---: | :--- |
| **Bronze** | `bronze` | `ventas` | 2.000 | Transacciones crudas con metadatos de ingesta |
| **Bronze** | `bronze` | `clientes` | 100 | Maestro de clientes crudo desde CRM |
| **Bronze** | `bronze` | `productos` | 20 | Catálogo de productos crudo desde ERP |
| **Silver** | `silver` | `ventas` | 1.848 | Ventas limpias, deduplicadas y con importes calculados |
| **Silver** | `silver` | `clientes` | 100 | Clientes tipados y validados |
| **Silver** | `silver` | `productos` | 20 | Productos tipados y validados |
| **Gold** | `gold` | `ventas_mensual_categoria` | 48 | Agregado mensual/trimestral por categoría |
| **Gold** | `gold` | `kpi_segmento` | 29 | Métricas de cliente y CLV por segmento y ciudad |
| **Gold** | `gold` | `ranking_productos` | 20 | Ranking de ingresos por producto y categoría |
| **Gold** | `gold` | `ventas_canal` | 48 | Rendimiento mensual por canal de venta |

---

## 7. Gestión de Costes y Gobernanza

Para garantizar un uso eficiente del crédito de **Azure for Students** y mantener la portabilidad del trabajo:

1. **Exportación de Código:** Se exportó la carpeta completa de trabajo `etl-techventas` en formato comprimido **`etl-techventas.dbc`** para permitir su reimportación inmediata en cualquier entorno Databricks futuro.
2. **Optimización de Consumo:** El uso de **Serverless Compute** y del modo **Importar** en Power BI evita mantener máquinas virtuales o *SQL Warehouses* encendidos de forma continua, eliminando costes ociosos tras finalizar la carga de datos.