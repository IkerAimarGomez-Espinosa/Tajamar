# AgroSmart IoT Simulator

Simulador de eventos IoT para la explotación agrícola inteligente AgroSmart Solutions. Desarrollado como práctica de Ingeniería de Datos.

## Descripción
Esta aplicación genera datos sintéticos en formato JSON Lines (`.jsonl`) que simulan el comportamiento de sensores de suelo, estaciones meteorológicas y sistemas de riego. Incorpora lógica para simular condiciones realistas de una explotación agrícola y es capaz de producir alertas cuando se detectan anomalías.

## Reglas de Simulación Implementadas
Para garantizar la coherencia agronómica y física de los datos, el simulador incluye:
1. **Ciclo Día/Noche:** La radiación solar solo está presente entre las 6:00 y las 19:00. Las temperaturas fluctúan en consecuencia.
2. **Evaporación Natural:** Si no llueve y el riego está desactivado, la humedad del suelo decrece progresivamente influenciada por la temperatura ambiental.
3. **Lógica de Riego:** Se activa automáticamente al cruzar un umbral de humedad bajo predefinido y se apaga al alcanzar un nivel superior (histéresis).
4. **Anomalías:** El sistema inyecta eventos de alerta como Temperaturas Altas, Fallos de Riego, Fugas de Agua y Fallos de Sensores de forma esporádica.

## Esquemas de Datos (Diccionario)

Todos los eventos incluyen `event_id`, `timestamp` y `device_id`. A continuación, los detalles por tipo:

### 1. sensor_reading (Sensores de Suelo)
- `plot_id`: Identificador de parcela.
- `crop`: Cultivo plantado.
- `measurements`: Objeto JSON con:
  - `soil_moisture_pct`, `soil_temperature_c`, `soil_ph`, `soil_ec_ds_m`
- `device_status`: "OK" o "ERROR".

### 2. weather_reading (Estación Meteorológica)
- `measurements`: Objeto JSON con:
  - `air_temperature_c`, `air_humidity_pct`, `solar_radiation_w_m2`, `rainfall_mm`, `wind_speed_ms`

### 3. irrigation_event (Controladores de Riego)
- Registra `irrigation_status` (ON/OFF), `valve_status` (OPEN/CLOSED).
- `water_flow_l_min`: Caudal instantáneo.
- `water_volume_l`: Volumen acumulado.
- `reason`: Motivo del estado (ej. `LOW_SOIL_MOISTURE`, `PERIODIC_TELEMETRY`).

### 4. alert (Anomalías detectadas)
- `alert_code`: Código del error (ej. `WATER_LEAK`, `IRRIGATION_FAILURE`, `HIGH_TEMPERATURE`, `LOW_SOIL_MOISTURE`, `SENSOR_FAILURE`).
- `severity`: Gravedad de la alerta (`WARNING`, `CRITICAL`).
- `measured_value` y `threshold_value`: Para comparar valores problemáticos.

## Ejecución
```bash
# Modo limitado (por defecto 50 ciclos de 15 mins virtuales):
python main.py --mode limited

# Modo continuo:
python main.py --mode continuous
```
