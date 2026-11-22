# Sesión 2: Ejercicios de Ingesta EL con Azure Data Factory (ADF)

## Ejercicio 1: Azure SQL Database hacia ADLS Gen2

### 1. Arquitectura y Objetivo
Implementación de un flujo de ingesta **EL (Extract & Load)** desde una base de datos relacional (**Azure SQL Database**) hacia un almacenamiento analítico jerárquico (**Azure Data Lake Storage Gen2**) en zona `raw`, empleando **Azure Data Factory** con autenticación mediante identidad administrada (*System-assigned Managed Identity*) y particionado dinámico por fecha de carga.

---

### 2. Preparación y Validación del Origen (Azure SQL Database)
Tras desplegar el servidor lógico y la base de datos `sqldb-ventas`, se creó el modelo relacional (`dbo.Clientes`, `dbo.Productos`, `dbo.Tiendas` y `dbo.Ventas`) junto con el esquema `etl` y la vista de extracción `etl.vw_ventas_extraccion`, verificando la correcta carga de los 30 registros transaccionales:

![Validación del origen en SQL](pruebas/ejercicio1/Validaci%C3%B3n%20del%20origen%20en%20SQL.png)

---

### 3. Conectividad y Seguridad (Linked Services y IAM)
Se habilitó el espacio de nombres jerárquico (*Hierarchical Namespace*) en ADLS Gen2 (`storageaccountpractica23`) y se asignó el rol **Storage Blob Data Contributor** a la identidad administrada de Data Factory (`adf-practica20`). Posteriormente, se configuraron y publicaron ambos *Linked Services* (`AzureSqlDatabase1` y `ls_adls_gen2`):

![Linked Services publicados](pruebas/ejercicio1/Linked%20Services%20publicados.png)

---

### 4. Orquestación, Ejecución del Pipeline y Trigger Programado
Se construyó el pipeline `pl_sql_ventas_to_adls_raw` con una actividad **Copy data** (`cp_vw_ventas_to_raw`) que extrae los registros de la vista añadiendo la marca temporal `SYSUTCDATETIME() AS FechaExtraccionUtc` y los escribe en ADLS Gen2 mediante parámetros dinámicos (`pDirectorio` y `pArchivo`).

* **Ejecución y validación del pipeline (`Status: Succeeded`):**

![Configuración del Pipeline y parámetros dinámicos](pruebas/ejercicio1/Configuraci%C3%B3n%20del%20Pipeline%20y%20par%C3%A1metros%20din%C3%A1micos.png)

* **Programación automática mediante Trigger (`trg_diario_ventas` en estado `Started`):**

![Trigger Runs](pruebas/ejercicio1/Trigger%20Runs.png)

---

### 5. Verificación del Destino en ADLS Gen2
Finalmente, se comprobó en el *Storage browser* del contenedor `datalake` la creación automática de la ruta particionada `raw/ventas/fecha_carga=2026-11-19/` y la integridad del fichero `ventas_20261119_200702.csv` con sus encabezados y los 30 registros exportados:

![Archivo CSV generado dentro de ADLS Gen2](pruebas/ejercicio1/Archivo%20CSV%20generado%20dentro%20de%20ADLS%20Gen2.png)

---

## Ejercicio 2: Azure Cosmos DB for NoSQL hacia ADLS Gen2

### 1. Arquitectura y Modelo Documental
Ingesta **EL** de datos semiestructurados desde una base de datos NoSQL orientada a documentos (**Azure Cosmos DB for NoSQL**, base de datos `db-eventos` y contenedor `eventos` particionado por `/usuario_id`) hacia la zona `raw` de **ADLS Gen2** (`storagepractica20`). Se cargaron 30 documentos JSON (`eventos_web.json`) con esquema flexible (eventos heterogéneos de navegación, carrito, compra y errores) y se configuró la extracción sin esquema rígido (*schema-on-read*).

---

### 2. Conectividad y Seguridad (Linked Services y IAM)
Se asignó el rol **Storage Blob Data Contributor** a la identidad administrada de Data Factory sobre `storagepractica20` y se crearon y publicaron los *Linked Services* correspondientes al origen documental (`CosmosDbNoSql1`) y al Data Lake de destino (`ls_adls_practica2`):

![Cosmos y Storage publicados](pruebas/ejercicio2/Cosmos_y_storage_publicados.png)

---

### 3. Orquestación, Ejecución del Pipeline y Trigger
Se implementó el pipeline `pl_cosmos_eventos_to_adls_raw` con la actividad `cp_eventos_to_raw`, configurando el destino en formato JSON con patrón `Set of objects` (un documento JSON por línea) y rutas parametrizadas dinámicamente.

* **Detalle de ejecución de la actividad Copy (`Status: Succeeded`, 30 documentos leídos y escritos):**

![Pipeline Funcional](pruebas/ejercicio2/Pipeline_Funcional.png)

* **Monitorización de ejecución disparada (`Monitor -> Pipeline runs -> Triggered`):**

![Trigger Succesful](pruebas/ejercicio2/Trigger_succesful.png)

---

### 4. Verificación del Destino en ADLS Gen2
En el *Storage browser* de `storagepractica20` se validó la generación de la carpeta particionada `raw/eventos/fecha_carga=2026-11-22/` y el fichero `eventos_20261122_181820.json` conteniendo los 30 documentos íntegros:

![Archivo JSON generado en ADLS Gen2](pruebas/ejercicio2/json_eventos.png)

---

## Ejercicio 3: Ingesta EL de archivos históricos desde Azure Blob Storage hacia ADLS Gen2

### 1. Arquitectura y Preparación del Origen (Azure Blob Storage)
Ingesta histórica puntual en modo **Binary** (copia exacta a nivel de bytes sin transformación ni alteración de esquema) desde una cuenta estándar de **Azure Blob Storage** (`stblobpractica20`) hacia **ADLS Gen2** (`stadlspractica20`). Se preparó el contenedor `historico/ventas/` cargando los tres ficheros históricos (`ventas_2020.csv`, `ventas_2021.csv` y `ventas_2022.csv`, con 60 registros cada uno):

![Archivos históricos en Blob Storage](pruebas/ejercicio3/archivos_ventas.png)

---

### 2. Conectividad y Seguridad (Linked Services y IAM)
Aplicando el principio de mínimo privilegio mediante la identidad administrada de `adf-practica3`, se asignó el rol **Storage Blob Data Reader** sobre el Blob Storage de origen y **Storage Blob Data Contributor** sobre ADLS Gen2 de destino. Posteriormente, se crearon y publicaron ambos *Linked Services* (`ls_blob_historico_practica3` y `ls_adls_practica3`):

![Linked Services publicados](pruebas/ejercicio3/Linked_Services_created.png)

---

### 3. Orquestación y Ejecución Binaria (Wildcard + Preserve Hierarchy)
En el pipeline `pl_blob_historico_to_adls_raw` (`cp_ventas_historicas_to_raw`) se configuraron datasets de tipo **Binary** utilizando el filtro comodín `ventas_*.csv` en origen y el comportamiento `Preserve hierarchy` junto con rutas dinámicas por fecha y ejecución en destino.

* **Configuración del origen con patrón Wildcard (`ventas_*.csv`):**

![Configuración Wildcard file path](pruebas/ejercicio3/source_wildcard_file_path.png)

* **Monitorización de la ejecución (`Status: Succeeded`, 3 ficheros leídos y escritos sin alteración):**

![Monitorización de ejecución Binary](pruebas/ejercicio3/Pipeline_monitored.png)

---

### 4. Verificación del Destino en ADLS Gen2
En el *Storage browser* de `stadlspractica20` se comprobó la creación automática de la jerarquía `datalake/raw/ventas/historico/fecha_carga=2026-11-22/ejecucion=20261122_200429/` y la conservación íntegra de los nombres, cabeceras y registros de `ventas_2020.csv`, `ventas_2021.csv` y `ventas_2022.csv`:

![Archivos CSV verificados en ADLS Gen2](pruebas/ejercicio3/csv_cargados_correctamente.png)