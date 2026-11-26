# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "5686dec6-e170-42fd-9a10-28177f352afb",
# META       "default_lakehouse_name": "LH_Bronze",
# META       "default_lakehouse_workspace_id": "edc1d719-4335-4a49-ab1b-7c90d7fa022b",
# META       "known_lakehouses": [
# META         {
# META           "id": "5686dec6-e170-42fd-9a10-28177f352afb"
# META         }
# META       ]
# META     }
# META   }
# META }

# CELL ********************

# NB_01_Bronze_Ingesta
# Genera los ficheros crudos del sistema de origen y los deja en Files/raw/

from pyspark.sql import Row
import random, datetime

random.seed(42)
WORKSPACE = "WS-DP600"   # ya sé que este es tu nombre exacto de workspace
BASE = (f"abfss://{WORKSPACE}@onelake.dfs.fabric.microsoft.com/"
        f"LH_Bronze.Lakehouse/Files/raw")
# ---------- Origen 1: catálogo de productos (CRM) ----------
productos = [
    ("P001", "Portátil Zeta 14", "Portátiles",  "Informática", "Contoso", 899.00),
    ("P002", "Portátil Zeta 16", "Portátiles",  "Informática", "Contoso", 1199.00),
    ("P003", "Ratón Óptico M2",  "Periféricos", "Informática", "Contoso", 24.90),
    ("P004", "Teclado Mecánico", "Periféricos", "Informática", "Contoso", 89.00),
    ("P005", "Monitor 27 QHD",   "Monitores",   "Informática", "Contoso", 329.00),
    ("P006", "Silla Ergo Pro",   "Mobiliario",  "Oficina",     "Fabrikam", 449.00),
    ("P007", "Mesa Elevable",    "Mobiliario",  "Oficina",     "Fabrikam", 599.00),
    ("P008", "Lámpara LED Flex", "Iluminación", "Oficina",     "Fabrikam", 39.90),
    # Duplicado deliberado de P003 (mismo producto cargado dos veces)
    ("P003", "Ratón Óptico M2",  "Periféricos", "Informática", "Contoso", 24.90),
    # Fila con nulos deliberados
    ("P009", "Alfombrilla XL",   None,          "Oficina",     None,      12.50),
]
df_prod = spark.createDataFrame(productos,
    "ProductCode string, ProductName string, Subcategory string, Category string, Brand string, ListPrice double")

# ---------- Origen 2: clientes (ERP) ----------
clientes = [
    ("C001", "Ana",    "García",  "Madrid",     "España",  "Retail",     "ana.garcia@example.com"),
    ("C002", "Bruno",  "Lima",    "Barcelona",  "España",  "Corporate",  "bruno.lima@example.com"),
    ("C003", "Carla",  "Núñez",   "Valencia",   "España",  "Retail",     "carla.nunez@example.com"),
    ("C004", "Diego",  "Ferrer",  "Sevilla",    "España",  "Corporate",  None),
    ("C005", "Elena",  "Ruiz",    "Bilbao",     "España",  "Retail",     "elena.ruiz@example.com"),
    ("C006", "Fabio",  "Costa",   "Lisboa",     "Portugal","Corporate",  "fabio.costa@example.com"),
]
df_cli = spark.createDataFrame(clientes,
    "CustomerCode string, FirstName string, LastName string, City string, Country string, Segment string, Email string")

# ---------- Origen 3: tiendas ----------
tiendas = [
    ("S01", "Contoso Gran Vía",  "Madrid",    "Centro", "Física"),
    ("S02", "Contoso Diagonal",  "Barcelona", "Este",   "Física"),
    ("S03", "Contoso Online",    "Madrid",    "Online", "Online"),
]
df_tie = spark.createDataFrame(tiendas,
    "StoreCode string, StoreName string, City string, Region string, Channel string")

# ---------- Origen 4: líneas de pedido (POS) ----------
codigos_prod = [p[0] for p in productos[:8]]
codigos_cli  = [c[0] for c in clientes]
codigos_tie  = [t[0] for t in tiendas]
precios      = {p[0]: p[5] for p in productos[:8]}

filas = []
inicio = datetime.date(2025, 1, 1)
for i in range(1, 1201):
    order_date = inicio + datetime.timedelta(days=random.randint(0, 545))
    ship_date  = order_date + datetime.timedelta(days=random.randint(1, 7))
    pc  = random.choice(codigos_prod)
    qty = random.randint(1, 5)
    precio = precios[pc]
    desc   = round(precio * qty * random.choice([0, 0, 0, 0.05, 0.10, 0.15]), 2)
    filas.append((
        f"ORD-{i:05d}",                  # OrderNumber (degenerate dimension)
        f"{i:05d}-1",                    # OrderLine
        order_date.strftime("%Y-%m-%d"), # formato ISO
        ship_date.strftime("%d/%m/%Y"),  # ⚠️ formato distinto a propósito
        pc,
        random.choice(codigos_cli),
        random.choice(codigos_tie),
        qty,
        precio,
        desc,
    ))

# Suciedad deliberada: 15 líneas duplicadas y 10 pedidos de prueba
filas += random.sample(filas, 15)
for i in range(10):
    filas.append((f"TEST-{i:03d}", "1", "2025-06-15", "16/06/2025",
                  "P001", "C001", "S01", 1, 899.00, 0.0))

df_ven = spark.createDataFrame(filas,
    "OrderNumber string, OrderLine string, OrderDate string, ShipDate string, "
    "ProductCode string, CustomerCode string, StoreCode string, "
    "Quantity int, UnitPrice double, DiscountAmount double")

# ---------- Escritura en Bronze (formato original: CSV) ----------
for nombre, df in [("productos", df_prod), ("clientes", df_cli),
                   ("tiendas", df_tie), ("ventas", df_ven)]:
    (df.coalesce(1).write.mode("overwrite")
       .option("header", True).csv(f"{BASE}/{nombre}"))
    print(f"✔{nombre}:{df.count()} filas escritas en{BASE}/{nombre}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
