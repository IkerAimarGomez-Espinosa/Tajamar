import random
import config

class SoilSensor:
    def __init__(self, plot_id, crop, sensor_idx):
        self.device_id = f"SOIL-{plot_id}-0{sensor_idx}"
        self.plot_id = plot_id
        self.crop = crop
        self.battery_pct = random.uniform(80, 100)
        self.sensor_depth = 20 if sensor_idx == 1 else 40
        self.status = "OK"
        
        self.moisture = random.uniform(20.0, 40.0)
        self.temp = random.uniform(10.0, 25.0)
        self.ph = random.uniform(6.0, 7.5)
        self.ec = random.uniform(0.5, 2.0)
        
    def update_state(self, weather_data, is_irrigating):
        self.status = "ERROR" if random.random() < 0.02 else "OK"
        
        if is_irrigating or weather_data.get('rainfall_mm', 0) > 0:
            self.moisture = min(45.0, self.moisture + random.uniform(1.0, 3.0))
        else:
            self.moisture = max(10.0, self.moisture - (weather_data.get('air_temperature_c', 20) * 0.01))
            
        self.temp = self.temp * 0.9 + weather_data.get('air_temperature_c', 20) * 0.1
        self.battery_pct = max(0, self.battery_pct - random.uniform(0.01, 0.05))
        
    def get_reading(self):
        if self.status == "ERROR":
            return {
                "soil_moisture_pct": -999.0,
                "soil_temperature_c": -999.0,
                "soil_ph": -999.0,
                "soil_ec_ds_m": -999.0
            }
        return {
            "soil_moisture_pct": round(self.moisture, 1),
            "soil_temperature_c": round(self.temp, 1),
            "soil_ph": round(self.ph, 1),
            "soil_ec_ds_m": round(self.ec, 1)
        }
