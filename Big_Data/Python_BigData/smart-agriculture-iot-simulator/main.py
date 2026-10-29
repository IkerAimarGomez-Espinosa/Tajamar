import time
import random
import uuid
from datetime import datetime, timedelta
import argparse
import os

import config
from weather import WeatherStation
from sensors import SoilSensor
from irrigation import IrrigationSystem
from anomalies import check_anomalies
from data_writer import append_to_jsonl

def main():
    parser = argparse.ArgumentParser(description="AgroSmart IoT Simulator")
    parser.add_argument("--mode", choices=["continuous", "limited"], default="limited")
    parser.add_argument("--limit", type=int, default=config.SIMULATION_DURATION)
    args = parser.parse_args()

    random.seed(config.RANDOM_SEED)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
    weather_station = WeatherStation()
    sensors = []
    irrigations = []
    
    for plot in config.PLOTS:
        sensors.append(SoilSensor(plot['plot_id'], plot['crop'], 1))
        sensors.append(SoilSensor(plot['plot_id'], plot['crop'], 2))
        irrigations.append(IrrigationSystem(plot['plot_id']))
        
    current_time = datetime.utcnow()
    ticks = 0
    
    print("Iniciando simulación AgroSmart...")
    try:
        while True:
            current_time += timedelta(minutes=15) 
            timestamp_str = current_time.strftime("%Y-%m-%dT%H:%M:%SZ")
            
            w_data = weather_station.generate_reading(current_time)
            w_event = {
                "event_id": str(uuid.uuid4()),
                "timestamp": timestamp_str,
                "device_id": weather_station.device_id,
                "event_type": "weather_reading",
                "farm_id": config.FARM_ID,
                "measurements": w_data,
                "battery_pct": int(weather_station.battery_pct),
                "device_status": "OK"
            }
            append_to_jsonl(os.path.join(config.OUTPUT_DIR, "weather_readings.jsonl"), w_event)
            
            for plot in config.PLOTS:
                plot_sensors = [s for s in sensors if s.plot_id == plot['plot_id']]
                irr = next(i for i in irrigations if i.plot_id == plot['plot_id'])
                
                valid_sensors = [s for s in plot_sensors if s.status != "ERROR"]
                avg_moist = sum(s.moisture for s in valid_sensors) / len(valid_sensors) if valid_sensors else 0.0
                irr.evaluate(avg_moist, plot['threshold_moisture'])
                
                i_reading = irr.get_reading()
                i_event = {
                    "event_id": str(uuid.uuid4()),
                    "timestamp": timestamp_str,
                    "device_id": irr.device_id,
                    "event_type": "irrigation_event",
                    "farm_id": config.FARM_ID,
                    "plot_id": irr.plot_id,
                    **i_reading,
                    "battery_pct": int(irr.battery_pct),
                    "device_status": "OK"
                }
                append_to_jsonl(os.path.join(config.OUTPUT_DIR, "irrigation_events.jsonl"), i_event)

                for s in plot_sensors:
                    s.update_state(w_data, irr.is_on)
                    s_event = {
                        "event_id": str(uuid.uuid4()),
                        "timestamp": timestamp_str,
                        "device_id": s.device_id,
                        "event_type": "sensor_reading",
                        "farm_id": config.FARM_ID,
                        "plot_id": s.plot_id,
                        "crop": s.crop,
                        "sensor_depth_cm": s.sensor_depth,
                        "measurements": s.get_reading(),
                        "battery_pct": int(s.battery_pct),
                        "device_status": s.status
                    }
                    append_to_jsonl(os.path.join(config.OUTPUT_DIR, "sensor_readings.jsonl"), s_event)
                    
            alerts = check_anomalies(w_data, sensors, irrigations, current_time)
            for a in alerts:
                append_to_jsonl(os.path.join(config.OUTPUT_DIR, "alerts.jsonl"), a)
                
            ticks += 1
            if args.mode == "limited" and ticks >= args.limit:
                print(f"Simulación finalizada tras {ticks} iteraciones.")
                break
            
    except KeyboardInterrupt:
        print("Simulación detenida por el usuario.")

if __name__ == "__main__":
    main()
