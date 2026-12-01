# Arquitectura Medallion Polyglot: Iberian Cloud Logistics & E-Commerce S.L.

**Autor:** Iker Aimar Gómez-Espinosa Muñoz  
**Entorno Tecnológico:** Microsoft Fabric (Lakehouse + Apache Spark Multi-Node + Delta Lake + Power BI Desktop)  
**Stack de Procesamiento:** PySpark, Scala (`Spark Catalyst / Datasets`) y Spark SQL  

---

## 1. Resumen Ejecutivo y Objetivos del Proyecto

**Iberian Cloud Logistics & E-Commerce S.L.** recibe diariamente ficheros JSON semiestructurados procedentes de sus sistemas operacionales de clientes (`raw_customers.json`) y logística de pedidos (`raw_orders_shipments.json`) que presentan graves deficiencias de calidad de datos: registros duplicados, claves primarias y foráneas nulas, rangos de edad biológicamente imposibles, correos electrónicos mal formados, importes o cantidades negativas, estados sin normalizar y pedidos huérfanos asociados a clientes inexistentes.

El objetivo técnico del proyecto consiste en diseñar, implementar y validar un pipeline de Ingeniería de Datos extremo a extremo bajo **Arquitectura Medallion (Bronze, Silver y Gold)** sobre **Delta Lake** en **Microsoft Fabric**, combinando distintos paradigmas de programación sobre un clúster Spark distribuido:

1. **Capa Landing (`Files/`):** Generación y almacenamiento de los ficheros JSON crudos en OneLake.
2. **Capa Bronze (`PySpark`):** Ingesta distribuida en tablas Delta Lake con trazabilidad de auditoría (`_ingestion_timestamp` y `_source_file`) y diagnóstico cuantitativo de anomalías.
3. **Capa Silver (`Scala`):** Saneamiento estricto, normalización de dominios, imputación de tiempos de entrega, cálculo de métricas operativas e imposición de integridad referencial entre entidades.
4. **Capa Gold (`PySpark` + `Spark SQL`):** Construcción de **3 Datamarts analíticos** orientados a negocio (`gold_dm_sales_performance`, `gold_dm_logistics_sla` y `gold_dm_customer_360_rfm`), compactación de almacenamiento mediante `OPTIMIZE ... ZORDER BY` y resolución de las preguntas estratégicas del comité de dirección.
5. **Capa de Visualización (`Power BI Desktop`):** Explotación interactiva de los tres Datamarts mediante un cuadro de mando ejecutivo de tres páginas.

---

## 2. Arquitectura Distribuida y Verificación de Paralelismo (Evidencia 1)

El pipeline se ha ejecutado sobre una sesión Spark distribuida en **Microsoft Fabric** vinculada al Lakehouse `lh_iberian_logistics`. La arquitectura del clúster separa la coordinación del plan de ejecución en el nodo **Driver** y delega el procesamiento particionado en memoria sobre los nodos **Executors**.

### Análisis de Recursos y Paralelismo (`sc.defaultParallelism`)

* **Distribución de Hardware en Spark UI:** Como se observa en la pestaña *Executors* de la Spark UI, el clúster asigna **8 vCores y 33,4 GiB de memoria de almacenamiento** por nodo Executor (contabilizando **16 cores totales** en el historial de la sesión entre el ejecutor inicial y el nodo activo tras el reasignamiento dinámico del *Starter Pool* de Fabric).
* **Significado de `sc.defaultParallelism`:** Este parámetro determina el número de particiones por defecto que Apache Spark genera al paralelizar colecciones RDD o ejecutar operaciones sin un particionado explícito, coincidiendo con el total de *vCores* disponibles en los Executors activos del clúster (`8 cores` activos en paralelo). Durante la ingesta a Bronze se aplicó además `.repartition(4)` para equilibrar la escritura de ficheros Parquet en Delta Lake entre los hilos de ejecución.

![Spark UI Executors](../imgs/01_spark_ui_executors.png)

---

## 3. Ingesta y Auditoría de Calidad: Capa Bronze vs. Capa Silver (Evidencia 2)

### 3.1. Diagnóstico de Calidad en Capa Bronze

En la primera fase (**Ejercicio 1 y Ejercicio 2**), los ficheros JSON fueron ingestados en las tablas Delta `bronze_customers` y `bronze_orders_shipments` sin alterar su contenido original, incorporando las columnas técnicas `_ingestion_timestamp` y `_source_file`. La auditoría ejecutada en PySpark reveló los siguientes defectos de calidad:

* **Tabla `bronze_customers` (167 registros brutos):**
  * **5 registros** con `customer_id` nulo (*Usuarios Fantasma*).
  * **18 registros** con `age` fuera del rango válido `[18, 100]` (edades negativas `-10` o valores atípicos `999`).
  * **12 registros** con `email` inválido sin el carácter `@`.
  * **12 registros** con `customer_id` duplicado.
* **Tabla `bronze_orders_shipments` (853 registros brutos):**
  * **52 registros** con `order_id` o `customer_id` nulos.
  * **85 registros** con `quantity <= 0` o `unit_price <= 0`.
  * **26 registros** con `actual_delivery_days` nulo (imputables mediante `promised_delivery_days` sin descartar el pedido).
  * **53 registros** con `order_id` duplicado.

![Auditoría de Calidad en Capa Bronze](../imgs/02_auditoria_bronze.png)

### 3.2. Saneamiento e Integridad Referencial en Capa Silver (`Scala`)

En la **Capa Silver** se empleó **Scala (`%%spark`)** encapsulando las reglas de negocio en `object SilverRules` para garantizar seguridad de tipos y optimización en el motor Catalyst:

1. **Clientes (`silver_customers`):** Filtrado de identificadores no nulos/vacíos, edades comprendidas entre `18` y `100` años y validación de formato de correo (`@`); normalización de `segment` a los valores canónicos `VIP`, `BASICO` y `ESTANDAR`; y deduplicación por `customer_id`.
2. **Pedidos y Envíos (`silver_orders_shipments`):** Filtrado de claves no nulas, cantidades y precios estrictamente positivos (`> 0`), deduplicación por `order_id`, imputación de `actual_delivery_days` con `promised_delivery_days` cuando es nulo, cálculo de `gross_amount`, `total_order_value`, `delay_days` e indicador booleano `is_on_time`, y validación de **integridad referencial** mediante `inner join` contra `silver_customers` para eliminar pedidos de clientes inexistentes.

| Entidad | Registros Brutos (Bronze) | Principales Anomalías Depuradas | Registros Limpios (Silver) | Tasa de Descarte |
| :--- | :---: | :--- | :---: | :---: |
| **Clientes (`customers`)** | **167** | 5 IDs nulos, 18 edades fuera de `[18, 100]`, 12 emails sin `@`, 12 duplicados | **127** | **23,95 %** (40 filas) |
| **Pedidos (`orders_shipments`)** | **853** | 52 IDs nulos, 85 qty/precio `<= 0`, 53 duplicados + pedidos de clientes inexistentes | **580** | **32,00 %** (273 filas) |

![Conteo de Registros Limpios en Capa Silver](../imgs/03_conteo_silver.png)

### 3.3. Catálogo de Tablas Delta en Microsoft Fabric Lakehouse

Tras completar las tres capas del pipeline, el explorador del Lakehouse `lh_iberian_logistics` (esquema `dbo`) registra las **7 tablas Delta Lake** productivas del sistema (`2 Bronze`, `2 Silver` y `3 Gold`):

![Tablas Delta en el Lakehouse de Microsoft Fabric](../imgs/06_lakehouse_tablas.png)

---

## 4. Capa Gold: Preguntas de Negocio y Optimización Delta (Evidencia 3)

A partir de las entidades limpias de Silver se construyeron los tres Datamarts agregados de la **Capa Gold** (`gold_dm_sales_performance`, `gold_dm_logistics_sla` y `gold_dm_customer_360_rfm`) y se ejecutaron las consultas analíticas en **Spark SQL** para responder al comité de dirección:

### 4.1. Pregunta 1 — Top 5 Combinaciones de Ciudad + Categoría por Facturación y Ticket Medio

Excluyendo los pedidos cancelados (`CANCELLED`), **Bilbao** lidera el rendimiento comercial ocupando tres de las cinco primeras posiciones del ranking nacional, encabezadas por la categoría **Moda**:

| Posición | Ciudad | Categoría de Producto | Facturación Total (`total_billed_amount`) | Ticket Medio (`avg_order_ticket`) |
| :---: | :--- | :--- | :---: | :---: |
| **1** | **Bilbao** | **Moda** | **33.259,08 €** | **1.511,78 €** |
| **2** | **Barcelona** | **Electrónica** | **32.312,99 €** | **1.900,76 €** |
| **3** | **Bilbao** | **Alimentación** | **31.508,37 €** | **1.658,34 €** |
| **4** | **Bilbao** | **Deportes** | **27.769,53 €** | **1.388,48 €** |
| **5** | **Zaragoza** | **Electrónica** | **27.231,52 €** | **1.815,43 €** |

![Consulta SQL 1 - Top 5 Ciudad y Categoría](../imgs/04_consulta_1_gold_sql.png)

---

### 4.2. Pregunta 2 — Operador Logístico con Peor Cumplimiento SLA On-Time (`DELIVERED`)

Analizando exclusivamente los envíos efectivamente entregados (`delivery_status = 'DELIVERED'`), el operador con peor nivel de servicio es **`TransNorte`**:

* **Porcentaje de entregas a tiempo (`sla_on_time_pct_global`):** **60,26 %** (casi 4 de cada 10 pedidos entregados sufren demora respecto al plazo comprometido).
* **Retraso medio global (`retraso_medio_dias`):** **0,81 días** por envío entregado.

![Consulta SQL 2 - Peor Operador Logístico SLA](../imgs/04_consulta_2_gold_sql.png)

---

### 4.3. Pregunta 3 — Distribución de Clientes y LTV Acumulado por Segmento RFM (`rfm_tier`)

De los **127 clientes válidos** en Silver, **123 clientes** registran al menos un pedido no cancelado activo en el modelo RFM, generando un **LTV acumulado total de 604.787,57 €** repartido en cuatro niveles de valor:

| Segmento `rfm_tier` | Total Clientes | % Base Activa | LTV Acumulado (`monetary_ltv`) | % Facturación Total |
| :--- | :---: | :---: | :---: | :---: |
| **Champion** | **27** | 21,95 % | **219.936,50 €** | **36,37 %** |
| **Loyal High-Value** | **28** | 22,76 % | **190.104,79 €** | **31,43 %** |
| **Regular** | **38** | 30,89 % | **118.692,78 €** | **19,63 %** |
| **At Risk / Churn** | **30** | 24,39 % | **76.053,50 €** | **12,58 %** |
| **Total General** | **123** | **100,00 %** | **604.787,57 €** | **100,00 %** |

> **Hallazgo clave:** Los segmentos **Champion** y **Loyal High-Value** representan conjuntamente solo el **44,7 %** de los clientes activos, pero aportan el **67,80 %** de los ingresos totales (**410.041,29 €**). Por su parte, existen **30 clientes en estado `At Risk / Churn`** (más de 90 días sin comprar) con un valor histórico acumulado de **76.053,50 €** que requieren acciones inmediatas de reactivación.

![Consulta SQL 3 - Segmentación RFM y LTV](../imgs/04_consulta_3_gold_sql.png)

---

### 4.4. Pregunta 4 — Tasa de Descarte de Pedidos de Bronze a Silver

El proceso de validación de calidad e integridad referencial descartó exactamente **273 pedidos corruptos o huérfanos** sobre los 853 registros iniciales:

* **Pedidos brutos en Bronze (`bronze_orders_shipments`):** `853`
* **Pedidos válidos en Silver (`silver_orders_shipments`):** `580`
* **Porcentaje descartado:** **`32,00 %`**

![Consulta SQL 4 - Porcentaje de Pedidos Descartados](../imgs/04_consulta_4_gold_sql.png)

---

### 4.5. Optimización Física en Delta Lake (`OPTIMIZE` + `ZORDER BY`)

Antes de conectar Power BI Desktop, se ejecutó la compactación de ficheros pequeños (*small files problem*) generados por el paralelismo de los Executors y la ordenación multidimensional **Z-Order** sobre las columnas de filtrado más frecuentes en cada Datamart:

* `OPTIMIZE gold_dm_sales_performance ZORDER BY (city, product_category);`
* `OPTIMIZE gold_dm_logistics_sla ZORDER BY (carrier, city);`
* `OPTIMIZE gold_dm_customer_360_rfm ZORDER BY (rfm_tier, city);`

Esto permite a los motores analíticos aplicar *Data Skipping* sobre las estadísticas min/max de los ficheros Parquet, reduciendo el volumen de lectura en disco ante filtros interactivos.

![Ejecución de OPTIMIZE y ZORDER BY en Capa Gold](../imgs/05_optimize_zorder.png)

---

## 5. Cuadro de Mando Analítico en Power BI (Evidencia 4)

Se conectó **Power BI Desktop** en modo **Import** al *SQL Analytics Endpoint* de `lh_iberian_logistics` cargando los tres Datamarts de la capa Gold para construir un informe ejecutivo estructurado en tres áreas de decisión:

### 5.1. Página 1 — Comercial y Ventas (`gold_dm_sales_performance`)

* **Indicadores clave:** Facturación total acumulada de **604,79 mil €** sobre **462 pedidos activos** (no cancelados), con segmentación interactiva por `city` y `segment` (`VIP`, `ESTANDAR`, `BASICO`).
* **Análisis visual:** El gráfico de barras agrupadas por categoría y ciudad confirma el liderazgo de **Bilbao** (Moda, Alimentación y Deportes) y **Barcelona** (Electrónica y Hogar), mientras que la serie temporal mensual (`year_month`) permite monitorizar la evolución de los ingresos a lo largo del ejercicio 2026.

![Dashboard Power BI - Página 1 Comercial y Ventas](../imgs/07_pbi_comercial_ventas.png)

---

### 5.2. Página 2 — Operaciones y SLA Logístico (`gold_dm_logistics_sla`)

* **Indicadores clave:** Filtrando por el estado `DELIVERED`, se contabilizan **249 envíos entregados** repartidos entre los cuatro operadores (`ExpressIberia`, `RápidoSur`, `EcoLogix` y `TransNorte`).
* **Análisis visual:** La comparativa por operador y la matriz cruzada por ciudad muestran la disparidad operativa entre plazas (por ejemplo, en Barcelona `RápidoSur` alcanza un `88,89 %` de entregas a tiempo frente al `53,85 %` de `TransNorte`, mientras que en Bilbao `ExpressIberia` lidera con un `83,33 %` frente al `37,50 %` de `EcoLogix`).

![Dashboard Power BI - Página 2 Operaciones y SLA Logístico](../imgs/08_pbi_operaciones_sla.png)

---

### 5.3. Página 3 — Fidelización y Segmentación RFM (`gold_dm_customer_360_rfm`)

* **Indicadores clave:** Base de **123 clientes activos** con un LTV total de **604,79 mil €**, desglosada a nivel individual en la tabla maestra y en el gráfico de distribución de valor.
* **Análisis visual:** Permite identificar nominalmente a los clientes de mayor contribución histórica (como `CUST-0117` en Bilbao con `12.918,50 €` y 8 pedidos, `CUST-0134` con `11.718,54 €` o `CUST-0119` en Valencia con `10.961,80 €` y 9 pedidos), así como detectar clientes de alto gasto en riesgo de abandono (como `CUST-0012` en Madrid con `7.517,19 €` y 178 días de recencia).

![Dashboard Power BI - Página 3 Fidelización y RFM](../imgs/09_pbi_fidelizacion_rfm.png)

---

## 6. Conclusiones y Recomendaciones Estratégicas para la Dirección

1. **Gobernanza y Calidad en Origen:** Dado que el **32,00 %** de los pedidos y el **23,95 %** de los clientes brutos contenían errores graves que obligaron a su descarte, se recomienda implementar validaciones de esquema (*JSON Schema* / contratos de datos) en los sistemas emisores antes de la ingesta para bloquear claves nulas e importes negativos en origen.
2. **Renegociación de SLA Logísticos:** Auditar los rutas y tiempos de tránsito de **`TransNorte`** (peor cumplimiento global con un **60,26 %** On-Time y **0,81 días** de retraso medio) y reasignar volumen hacia **`ExpressIberia`** y **`RápidoSur`** en las plazas críticas como Bilbao y Barcelona.
3. **Plan de Retención sobre `At Risk / Churn`:** Lanzar una campaña automatizada de reactivación (bonificación de gastos de envío o descuento directo) dirigida a los **30 clientes en riesgo** (`recency_days > 90`), priorizando aquellos con mayor `monetary_ltv` histórico (como `CUST-0012` o `CUST-0136`) para recuperar parte de los **76.053,50 €** en riesgo de fuga.
4. **Expansión Comercial por Binomio Plaza–Categoría:** Replicar el modelo de surtido y promociones de **Moda y Alimentación en Bilbao** y **Electrónica en Barcelona** sobre plazas con menor penetración actual como **Málaga** o **Valencia**.

---

## 7. Estructura del Repositorio del Proyecto

```text
iberian-logistics-medallion-polyglot/
├── docs/
│   ├── README.md                                        # Documentación técnica del proyecto (este archivo)
│   └── Informe_Ejecutivo_Iberian_Logistics.pdf          # Versión PDF del informe ejecutivo con evidencias
├── imgs/
│   ├── 01_spark_ui_executors.png                        # Evidencia 1: Clúster Spark y Executors activos
│   ├── 02_auditoria_bronze.png                          # Evidencia 2A: Auditoría de calidad en capa Bronze
│   ├── 03_conteo_silver.png                             # Evidencia 2B: Registros limpios en capa Silver
│   ├── 04_consulta_1_gold_sql.png                       # Evidencia 3.1: Top 5 Ciudad + Categoría
│   ├── 04_consulta_2_gold_sql.png                       # Evidencia 3.2: Peor operador logístico SLA
│   ├── 04_consulta_3_gold_sql.png                       # Evidencia 3.3: Distribución y LTV por rfm_tier
│   ├── 04_consulta_4_gold_sql.png                       # Evidencia 3.4: Porcentaje de pedidos descartados
│   ├── 05_optimize_zorder.png                           # Evidencia 3.5: Compactación Delta OPTIMIZE + ZORDER
│   ├── 06_lakehouse_tablas.png                          # Evidencia 3.6: Tablas Delta en Microsoft Fabric
│   ├── 07_pbi_comercial_ventas.png                      # Evidencia 4.1: Power BI - Comercial / Ventas
│   ├── 08_pbi_operaciones_sla.png                       # Evidencia 4.2: Power BI - Operaciones / SLA Logístico
│   └── 09_pbi_fidelizacion_rfm.png                      # Evidencia 4.3: Power BI - Fidelización / RFM
├── notebooks/
│   └── Caso_Practico_Medallion_Polyglot_Resuelto.ipynb  # Notebook ejecutado exportado desde Fabric
└── powerbi/
    └── Dashboard_Iberian_Logistics.pbix                 # Archivo de Power BI Desktop con los 3 Datamarts
```