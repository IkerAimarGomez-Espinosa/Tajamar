# Tutorial de Desarrollo del Simulador IoT

Este documento resume el proceso seguido para el desarrollo del simulador IoT en Python para AgroSmart Solutions.

## 1. Preparación del Entorno y Estructura
El proyecto se diseñó sin dependencias externas pesadas (`pytest` se incluye opcionalmente para validaciones) con el objetivo de ser lo más ligero y portátil posible.  
Se configuró un repositorio Git local, registrando los commits progresivamente a medida que se incluían módulos funcionales (sensores, clima, riego y anomalías).

## 2. Desarrollo de Módulos de Simulación
- **`weather.py`**: Utiliza `datetime` para diferenciar entre día y noche, ajustando la radiación solar y la temperatura.
- **`sensors.py`**: Se encarga de la máquina de estados de cada sensor de humedad del suelo, reduciendo los valores de humedad en función del tiempo y aumentándolos si el sistema de riego está activo o llueve.
- **`irrigation.py`**: Actúa como el controlador, comparando la media de humedad de los sensores de una parcela contra su umbral.

## 3. Implementación de Anomalías (Alertas)
Para cumplir con los requisitos avanzados, en `anomalies.py` se incluyeron comprobaciones cruzadas en cada iteración del bucle temporal (`tick`):
1. **LOW_SOIL_MOISTURE**: Humedad de parcela cae bajo el umbral crítico.
2. **HIGH_TEMPERATURE**: El aire supera los 38°C.
3. **IRRIGATION_FAILURE**: El estado es ON, pero el caudal reportado es 0 (fallo de bomba).
4. **WATER_LEAK**: El estado de la válvula es CLOSED, pero el caudalímetro sigue registrando flujo (fuga).
5. **SENSOR_FAILURE**: Un sensor aleatorio se desactiva y pasa a devolver -999.0 y un estado `ERROR`.

## 4. Ejemplos de Salida Generada

Al ejecutar el script (`python main.py`), los archivos `.jsonl` se pueblan en la carpeta `data/`. A continuación, se muestran ejemplos reales extraídos directamente de las pruebas de ejecución:

**`weather_readings.jsonl`**
```json
{"event_id": "dde3c313-e336-40ef-b4e2-cb44b30b84d7", "timestamp": "2026-10-29T10:03:04Z", "device_id": "WEATHER-001", "event_type": "weather_reading", "farm_id": "FARM001", "measurements": {"air_temperature_c": 19.3, "air_humidity_pct": 75.7, "solar_radiation_w_m2": 748.2, "rainfall_mm": 0.0, "wind_speed_ms": 5.7}, "battery_pct": 99, "device_status": "OK"}
```

**`sensor_readings.jsonl`**
```json
{"event_id": "89cc2432-50db-42d1-aa2b-9439fb840bf3", "timestamp": "2026-10-29T10:03:04Z", "device_id": "SOIL-P001-01", "event_type": "sensor_reading", "farm_id": "FARM001", "plot_id": "P001", "crop": "tomates", "sensor_depth_cm": 20, "measurements": {"soil_moisture_pct": 20.3, "soil_temperature_c": 14.6, "soil_ph": 6.3, "soil_ec_ds_m": 1.6}, "battery_pct": 92, "device_status": "OK"}
```

**`irrigation_events.jsonl`**
```json
{"event_id": "e6a8ed03-fd35-4dfb-b0c0-e093f624a18e", "timestamp": "2026-10-29T10:03:04Z", "device_id": "IRR-P001-01", "event_type": "irrigation_event", "farm_id": "FARM001", "plot_id": "P001", "irrigation_status": "OFF", "valve_status": "CLOSED", "water_flow_l_min": 0.0, "water_pressure_bar": 0.0, "water_volume_l": 0.0, "reason": "PERIODIC_TELEMETRY", "battery_pct": 88, "device_status": "OK"}
```

**`alerts.jsonl`**
```json
{"event_id": "df8e38c1-144f-47e9-89d0-f1a5c2447c78", "timestamp": "2026-10-29T10:18:04Z", "device_id": "IRR-P004-01", "event_type": "alert", "farm_id": "FARM001", "plot_id": "P004", "alert_code": "IRRIGATION_FAILURE", "severity": "CRITICAL", "measured_value": 0.0, "threshold_value": 5.0, "message": "Riego activado sin caudal suficiente"}
```

## 5. Conclusión
El uso de generadores en bloque y UUID nativos garantiza que no existan colisiones de eventos, mientras que la separación por módulos (`sensors`, `weather`, `irrigation`, `anomalies`) simula con éxito una arquitectura de Microservicios IoT escalable que escribe en ficheros locales como capa `Bronze` (RAW) de ingesta.
