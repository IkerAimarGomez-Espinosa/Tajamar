import random
from datetime import datetime
import config

class WeatherStation:
    def __init__(self):
        self.device_id = "WEATHER-001"
        self.battery_pct = 100
        
    def generate_reading(self, current_time: datetime):
        hour = current_time.hour
        
        if 6 <= hour <= 19:
            solar_radiation = random.uniform(200.0, 1100.0)
            air_temp = random.uniform(15.0, 40.0)
        else:
            solar_radiation = 0.0
            air_temp = random.uniform(5.0, 20.0)
            
        humidity = max(20.0, min(95.0, 100.0 - (air_temp * 1.5) + random.uniform(-10, 10)))
        rainfall = random.uniform(1.0, 15.0) if random.random() < 0.05 else 0.0
        wind_speed = random.uniform(0.0, 15.0)
        
        self.battery_pct = max(0, self.battery_pct - random.uniform(0.01, 0.05))
        
        return {
            "air_temperature_c": round(air_temp, 1),
            "air_humidity_pct": round(humidity, 1),
            "solar_radiation_w_m2": round(solar_radiation, 1),
            "rainfall_mm": round(rainfall, 1),
            "wind_speed_ms": round(wind_speed, 1)
        }
