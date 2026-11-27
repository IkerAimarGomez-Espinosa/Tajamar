# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "8f95ef78-59c7-4d3f-b3cc-741113ddb7cb",
# META       "default_lakehouse_name": "LH_Silver",
# META       "default_lakehouse_workspace_id": "edc1d719-4335-4a49-ab1b-7c90d7fa022b",
# META       "known_lakehouses": [
# META         {
# META           "id": "8f95ef78-59c7-4d3f-b3cc-741113ddb7cb"
# META         }
# META       ]
# META     }
# META   }
# META }

# CELL ********************

# NB_02_Silver_Limpieza  —  Celda 1: leer desde Bronze
# Ruta ABFS al lakehouse Bronze (sustituye <WORKSPACE> por el nombre de tu workspace)
BRONZE = "abfss://WS-DP600@onelake.dfs.fabric.microsoft.com/LH_Bronze.Lakehouse/Files/raw"

def leer(nombre):
    return (spark.read.option("header", True).option("inferSchema", True)
                 .csv(f"{BRONZE}/{nombre}"))

b_prod = leer("productos")
b_cli  = leer("clientes")
b_tie  = leer("tiendas")
b_ven  = leer("ventas")

print(b_ven.count(), "líneas en bronze")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Celda 2: limpiar productos y clientes
from pyspark.sql import functions as F

s_prod = (b_prod
    .dropDuplicates(["ProductCode"])                         # duplicado de P003
    .withColumn("Subcategory", F.coalesce("Subcategory", F.lit("Sin subcategoría")))
    .withColumn("Brand",       F.coalesce("Brand",       F.lit("Sin marca")))
    .withColumn("ListPrice",   F.col("ListPrice").cast("decimal(10,2)"))
)

s_cli = (b_cli
    .dropDuplicates(["CustomerCode"])
    .withColumn("Email", F.coalesce("Email", F.lit("desconocido@example.com")))
    .withColumn("FullName", F.concat_ws(" ", "FirstName", "LastName"))
)

s_tie = b_tie.dropDuplicates(["StoreCode"])

display(s_prod)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Celda 3: limpiar ventas — el trabajo de verdad
s_ven = (b_ven
    # 1. eliminar duplicados exactos de línea de pedido
    .dropDuplicates(["OrderNumber", "OrderLine"])
    # 2. eliminar pedidos de prueba
    .filter(~F.col("OrderNumber").startswith("TEST-"))
    # 3. estandarizar los DOS formatos de fecha a tipo date
    .withColumn("OrderDate", F.to_date("OrderDate", "yyyy-MM-dd"))
    .withColumn("ShipDate",  F.to_date("ShipDate",  "dd/MM/yyyy"))
    # 4. tipar los importes con decimal (nunca float para dinero)
    .withColumn("Quantity",       F.col("Quantity").cast("int"))
    .withColumn("UnitPrice",      F.col("UnitPrice").cast("decimal(10,2)"))
    .withColumn("DiscountAmount", F.col("DiscountAmount").cast("decimal(10,2)"))
    # 5. medida derivada: importe bruto y neto
    .withColumn("GrossAmount", (F.col("Quantity") * F.col("UnitPrice")).cast("decimal(12,2)"))
    .withColumn("NetAmount",   (F.col("Quantity") * F.col("UnitPrice") - F.col("DiscountAmount")).cast("decimal(12,2)"))
    # 6. descartar filas sin fecha o sin producto (integridad mínima)
    .filter(F.col("OrderDate").isNotNull() & F.col("ProductCode").isNotNull())
)

print("Silver ventas:", s_ven.count(), "filas (esperado: 1200)")
display(s_ven.limit(10))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Celda 4: escribir las tablas Delta de Silver
for nombre, df in [("dim_producto_src", s_prod), ("dim_cliente_src", s_cli),
                   ("dim_tienda_src", s_tie),   ("ventas", s_ven)]:
    df.write.mode("overwrite").format("delta").saveAsTable(nombre)
    print(f"✔ Tabla Delta creada:{nombre}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

from pyspark.sql import functions as F
df = spark.read.table("dim_cliente_src")
df = df.withColumn("City", F.when(F.col("CustomerCode") == "C001", F.lit("Zaragoza"))
                            .otherwise(F.col("City")))
df.write.mode("overwrite").format("delta").saveAsTable("dim_cliente_src")
print("Cliente C001 movido a Zaragoza")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
