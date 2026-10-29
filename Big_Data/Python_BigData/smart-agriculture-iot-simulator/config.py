import os

NUM_PLOTS = 5
GENERATION_INTERVAL = 5  
SIMULATION_DURATION = 50 
RANDOM_SEED = 42
ENABLE_ANOMALIES = True
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data")

FARM_ID = "FARM001"

PLOTS = [
    {"plot_id": "P001", "crop": "tomates", "area_ha": 2.0, "threshold_moisture": 20.0},
    {"plot_id": "P002", "crop": "lechugas", "area_ha": 1.5, "threshold_moisture": 25.0},
    {"plot_id": "P003", "crop": "maíz", "area_ha": 5.0, "threshold_moisture": 18.0},
    {"plot_id": "P004", "crop": "fresas", "area_ha": 1.0, "threshold_moisture": 30.0},
    {"plot_id": "P005", "crop": "pimientos", "area_ha": 2.0, "threshold_moisture": 22.0},
]
