import random
import uuid
from datetime import datetime
import config

def check_anomalies(weather_data, sensors, irrigations, timestamp):
    alerts = []
    if not config.ENABLE_ANOMALIES:
        return alerts
        
    timestamp_str = timestamp.strftime("%Y-%m-%dT%H:%M:%SZ")

    if weather_data['air_temperature_c'] > 38.0:
        alerts.append({
            "event_id": str(uuid.uuid4()), "timestamp": timestamp_str,
            "device_id": "WEATHER-001", "event_type": "alert", "farm_id": config.FARM_ID,
            "alert_code": "HIGH_TEMPERATURE", "severity": "CRITICAL",
            "measured_value": weather_data['air_temperature_c'], "threshold_value": 38.0,
            "message": "Temperatura extrema detectada"
        })
        
    for plot in config.PLOTS:
        plot_id = plot['plot_id']
        plot_sensors = [s for s in sensors if s.plot_id == plot_id]
        irr = next(i for i in irrigations if i.plot_id == plot_id)
        
        valid_sensors = [s for s in plot_sensors if s.status != "ERROR"]
        if valid_sensors:
            avg_moist = sum(s.moisture for s in valid_sensors) / len(valid_sensors)
            if avg_moist < plot['threshold_moisture'] - 5:
                alerts.append({
                    "event_id": str(uuid.uuid4()), "timestamp": timestamp_str,
                    "device_id": valid_sensors[0].device_id, "event_type": "alert",
                    "farm_id": config.FARM_ID, "plot_id": plot_id,
                    "alert_code": "LOW_SOIL_MOISTURE", "severity": "WARNING",
                    "measured_value": round(avg_moist, 1), "threshold_value": plot['threshold_moisture'],
                    "message": "Humedad crítica en el suelo"
                })
            
        if irr.is_on and irr.current_flow == 0.0:
            alerts.append({
                "event_id": str(uuid.uuid4()), "timestamp": timestamp_str,
                "device_id": irr.device_id, "event_type": "alert",
                "farm_id": config.FARM_ID, "plot_id": plot_id,
                "alert_code": "IRRIGATION_FAILURE", "severity": "CRITICAL",
                "measured_value": 0.0, "threshold_value": 5.0,
                "message": "Riego activado sin caudal suficiente"
            })
            
        if not irr.valve_open and irr.current_flow > 0.0:
            alerts.append({
                "event_id": str(uuid.uuid4()), "timestamp": timestamp_str,
                "device_id": irr.device_id, "event_type": "alert",
                "farm_id": config.FARM_ID, "plot_id": plot_id,
                "alert_code": "WATER_LEAK", "severity": "CRITICAL",
                "measured_value": round(irr.current_flow, 1), "threshold_value": 0.0,
                "message": "Flujo de agua detectado con válvula cerrada"
            })
            
        for s in plot_sensors:
            if s.status == "ERROR":
                alerts.append({
                    "event_id": str(uuid.uuid4()), "timestamp": timestamp_str,
                    "device_id": s.device_id, "event_type": "alert",
                    "farm_id": config.FARM_ID, "plot_id": plot_id,
                    "alert_code": "SENSOR_FAILURE", "severity": "CRITICAL",
                    "measured_value": -999.0, "threshold_value": 0.0,
                    "message": "Lectura defectuosa o ausencia de lectura del sensor"
                })
            
    return alerts
