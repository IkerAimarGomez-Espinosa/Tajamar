import random

class IrrigationSystem:
    def __init__(self, plot_id):
        self.device_id = f"IRR-{plot_id}-01"
        self.plot_id = plot_id
        self.is_on = False
        self.valve_open = False
        self.water_volume = 0.0
        self.battery_pct = random.uniform(85, 100)
        self.reason = "PERIODIC_TELEMETRY"
        self.current_flow = 0.0
        self.current_pressure = 0.0
        
    def evaluate(self, average_moisture, threshold):
        prev_on = self.is_on
        if average_moisture < threshold:
            self.is_on = True
            self.valve_open = True
            self.reason = "LOW_SOIL_MOISTURE"
        elif average_moisture > threshold + 10.0:
            self.is_on = False
            self.valve_open = False
            self.reason = "TARGET_MOISTURE_REACHED"
        else:
            self.reason = "PERIODIC_TELEMETRY"
            
        return prev_on != self.is_on

    def get_reading(self):
        # Anomalies simulation
        leak = random.random() < 0.02 and not self.valve_open
        fail = random.random() < 0.05 and self.valve_open
        
        if self.valve_open and not fail:
            self.current_flow = random.uniform(30.0, 40.0)
            self.current_pressure = random.uniform(2.0, 2.5)
        elif leak:
            self.current_flow = random.uniform(5.0, 15.0)
            self.current_pressure = random.uniform(0.5, 1.5)
        else:
            self.current_flow = 0.0
            self.current_pressure = 0.0
            
        if self.current_flow > 0:
            self.water_volume += self.current_flow
            
        self.battery_pct = max(0, self.battery_pct - random.uniform(0.01, 0.05))
            
        return {
            "irrigation_status": "ON" if self.is_on else "OFF",
            "valve_status": "OPEN" if self.valve_open else "CLOSED",
            "water_flow_l_min": round(self.current_flow, 1),
            "water_pressure_bar": round(self.current_pressure, 1),
            "water_volume_l": round(self.water_volume, 1),
            "reason": self.reason
        }
