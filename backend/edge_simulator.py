import time
import random
import requests
import sys

BACKEND_URL = "http://127.0.0.1:8000/api/telemetry"

# Machine base stats
machines = {
    "M-001": {
        "name": "CNC Machine",
        "temp": 45.0, "vib": 1.5, "acoustic": 42.0, "current": 6.0, "pressure": 2.5, "rpm": 1600.0,
        "hours": 1240.5,
        "fault_type": None,
        "fault_timer": 0
    },
    "M-002": {
        "name": "Robotic Arm",
        "temp": 50.0, "vib": 1.8, "acoustic": 44.0, "current": 5.5, "pressure": 2.4, "rpm": 1500.0,
        "hours": 850.2,
        "fault_type": None,
        "fault_timer": 0
    },
    "M-003": {
        "name": "Injection Mold",
        "temp": 55.0, "vib": 1.2, "acoustic": 40.0, "current": 7.0, "pressure": 2.8, "rpm": 1700.0,
        "hours": 2100.8,
        "fault_type": None,
        "fault_timer": 0
    }
}

def generate_telemetry(m_id, status_dict):
    # Drift operating hours slightly
    status_dict["hours"] += 0.01
    
    # Inject fault based on state
    if status_dict["fault_type"] == "bearing":
        # Bearing fault: high vibration, high acoustic
        temp = status_dict["temp"] + random.uniform(-0.5, 1.0)
        vib = random.uniform(6.5, 9.5)
        acoustic = random.uniform(70.0, 85.0)
        current = status_dict["current"] + random.uniform(-0.2, 0.5)
        pressure = status_dict["pressure"] + random.uniform(-0.1, 0.1)
        rpm = status_dict["rpm"] + random.uniform(-10.0, 10.0)
    elif status_dict["fault_type"] == "overheat":
        # Overheating: high temp, high current
        temp = random.uniform(85.0, 102.0)
        vib = status_dict["vib"] + random.uniform(-0.1, 0.2)
        acoustic = status_dict["acoustic"] + random.uniform(-0.5, 1.0)
        current = random.uniform(13.0, 17.5)
        pressure = status_dict["pressure"] + random.uniform(-0.1, 0.1)
        rpm = status_dict["rpm"] + random.uniform(-20.0, 5.0)
    elif status_dict["fault_type"] == "leak":
        # Pressure Leak: low pressure, high RPM
        temp = status_dict["temp"] + random.uniform(-0.2, 0.2)
        vib = status_dict["vib"] + random.uniform(-0.1, 0.1)
        acoustic = status_dict["acoustic"] + random.uniform(-0.2, 1.0)
        current = status_dict["current"] + random.uniform(-0.1, 0.3)
        pressure = random.uniform(0.6, 1.1)
        rpm = random.uniform(2100.0, 2350.0)
    else:
        # Normal nominal fluctuation
        temp = status_dict["temp"] + random.uniform(-0.5, 0.5)
        vib = status_dict["vib"] + random.uniform(-0.1, 0.1)
        acoustic = status_dict["acoustic"] + random.uniform(-0.5, 0.5)
        current = status_dict["current"] + random.uniform(-0.2, 0.2)
        pressure = status_dict["pressure"] + random.uniform(-0.05, 0.05)
        rpm = status_dict["rpm"] + random.uniform(-15.0, 15.0)

    # Keep parameters within reasonable bounds
    temp = max(30.0, min(120.0, temp))
    vib = max(0.5, min(12.0, vib))
    acoustic = max(30.0, min(95.0, acoustic))
    current = max(2.0, min(25.0, current))
    pressure = max(0.2, min(5.0, pressure))
    rpm = max(800.0, min(3000.0, rpm))

    return {
        "machine_id": m_id,
        "temperature": round(temp, 2),
        "vibration": round(vib, 2),
        "acoustic": round(acoustic, 2),
        "current": round(current, 2),
        "pressure": round(pressure, 2),
        "rpm": round(rpm, 2),
        "power_consumption": round(current * 220 / 1000, 3), # Simple current * voltage (220V) calculation in kW
        "operating_hours": round(status_dict["hours"], 2)
    }

def main():
    print("Starting EdgePredict AI Machine Sensor Simulator...")
    print("Sending live edge readings to backend at:", BACKEND_URL)
    
    ticks = 0
    while True:
        ticks += 1
        
        # Check backend for active interactive fault injections triggered from UI
        try:
            fault_res = requests.get("http://127.0.0.1:8000/api/simulator/faults", timeout=1)
            if fault_res.status_code == 200:
                active_overrides = fault_res.json()
                for m_id, fault_val in active_overrides.items():
                    if m_id in machines and fault_val:
                        machines[m_id]["fault_type"] = fault_val
                        machines[m_id]["fault_timer"] = 30
        except Exception:
            pass

        # Periodic auto fault injection to demonstrate warning response if no interactive override is set
        if ticks % 40 == 15 and not any(m.get("fault_type") for m in machines.values()):
            print(">>> Auto-Injecting Bearing Fault into M-001")
            machines["M-001"]["fault_type"] = "bearing"
            machines["M-001"]["fault_timer"] = 15

        for m_id, state in machines.items():
            # Decrement fault timer
            if state["fault_timer"] > 0:
                state["fault_timer"] -= 1
                if state["fault_timer"] == 0:
                    print(f">>> Resolving simulated fault for {m_id}")
                    state["fault_type"] = None
            
            payload = generate_telemetry(m_id, state)
            
            try:
                r = requests.post(BACKEND_URL, json=payload, timeout=2)
                if r.status_code == 200:
                    resp = r.json()
                    pred = resp.get("prediction", {})
                    # If risk is high, log it
                    if pred.get("failure_risk", 0) > 35.0:
                        print(f"[{m_id}] Risk: {pred['failure_risk']}% | Fault: {pred['predicted_class']} | Causes: {pred['causes']}")
                else:
                    print(f"Error sending telemetry for {m_id}: HTTP {r.status_code}")
            except requests.exceptions.RequestException as e:
                print(f"Failed to connect to backend: {e}")
        
        time.sleep(2)

if __name__ == "__main__":
    main()
