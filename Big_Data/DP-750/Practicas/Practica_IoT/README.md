# Ejercicios IoT - Smart Agriculture IoT Simulator

---

## Ejecución engine.py

Lanzador y panel de simulación en modo protegido para Smart Agro IoT, configurando parámetros de ejecución, batería, energía solar y umbrales de riego.

![Ejecución engine.py](img/engine_py.png)

---

## Ficheros JSONL de Datos Generados

### Alerts
Registro de anomalías y alertas del sistema.

![Alerts JSONL](img/jsonl_alerts.png)

### Irrigation Events
Eventos y lecturas del sistema de riego automático.

![Irrigation Events JSONL](img/jsonl_irrigation_events.png)

### Sensor Reading
Lecturas periódicas de los sensores desplegados en las parcelas.

![Sensor Reading JSONL](img/jsonl_sensor_reading.png)

### Weather Reading
Métricas y lecturas meteorológicas de la estación.

![Weather Reading JSONL](img/jsonl_Weather_readings.png)

---

## Test Unitarios

Ejecución del conjunto de pruebas unitarias (`unittest discover tests`) validando las reglas de negocio, persistencia de eventos, batería, ciclos diarios y formato de datos.

![Test Unitarios](img/20_test.png)

---

## Dashboard

Panel de telemetría, visualización de métricas agroclimáticas, alertas y respuesta de la humedad del suelo al riego y lluvia.

![Dashboard](img/Dashboard.png)
