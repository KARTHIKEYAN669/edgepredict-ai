import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

class EdgePredictor:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=50, random_state=42)
        self.feature_names = ["temperature", "vibration", "acoustic", "current", "pressure", "rpm"]
        self.target_names = ["Normal", "Bearing Fault", "Overheating", "Pressure Leak", "Unbalanced Load"]
        self.train_model()

    def train_model(self):
        # Generate synthetic training data
        np.random.seed(42)
        n_samples = 1000
        
        # Base nominal parameters
        # temp: 40-60, vib: 1-3, acoustic: 40-50, current: 5-8, pressure: 2-3, rpm: 1500-1800
        temp = np.random.uniform(40, 60, n_samples)
        vib = np.random.uniform(1.0, 3.0, n_samples)
        acoustic = np.random.uniform(40, 50, n_samples)
        current = np.random.uniform(5, 8, n_samples)
        pressure = np.random.uniform(2.0, 3.0, n_samples)
        rpm = np.random.uniform(1500, 1800, n_samples)
        
        y = np.zeros(n_samples, dtype=int)
        
        # Inject Bearing Fault (1) -> Vib high, Acoustic high
        bearing_indices = np.random.choice(n_samples, 150, replace=False)
        vib[bearing_indices] = np.random.uniform(6.0, 10.0, len(bearing_indices))
        acoustic[bearing_indices] = np.random.uniform(65, 85, len(bearing_indices))
        y[bearing_indices] = 1
        
        # Inject Overheating (2) -> Temp high, Current high
        overheat_indices = np.random.choice(list(set(range(n_samples)) - set(bearing_indices)), 150, replace=False)
        temp[overheat_indices] = np.random.uniform(80, 105, len(overheat_indices))
        current[overheat_indices] = np.random.uniform(12, 18, len(overheat_indices))
        y[overheat_indices] = 2

        # Inject Pressure Leak (3) -> Pressure low, RPM high
        leak_indices = np.random.choice(list(set(range(n_samples)) - set(bearing_indices) - set(overheat_indices)), 150, replace=False)
        pressure[leak_indices] = np.random.uniform(0.5, 1.2, len(leak_indices))
        rpm[leak_indices] = np.random.uniform(2000, 2400, len(leak_indices))
        y[leak_indices] = 3

        # Inject Unbalanced Load (4) -> Vib high, Current high, RPM low
        unbalanced_indices = np.random.choice(list(set(range(n_samples)) - set(bearing_indices) - set(overheat_indices) - set(leak_indices)), 150, replace=False)
        vib[unbalanced_indices] = np.random.uniform(5.5, 8.5, len(unbalanced_indices))
        current[unbalanced_indices] = np.random.uniform(10, 15, len(unbalanced_indices))
        rpm[unbalanced_indices] = np.random.uniform(1100, 1400, len(unbalanced_indices))
        y[unbalanced_indices] = 4

        X = pd.DataFrame({
            "temperature": temp,
            "vibration": vib,
            "acoustic": acoustic,
            "current": current,
            "pressure": pressure,
            "rpm": rpm
        })

        self.model.fit(X, y)

    def predict(self, sensor_data: dict) -> dict:
        """
        sensor_data: dict containing temp, vibration, acoustic, current, pressure, rpm
        """
        x_input = pd.DataFrame([{
            "temperature": sensor_data.get("temperature", 50.0),
            "vibration": sensor_data.get("vibration", 2.0),
            "acoustic": sensor_data.get("acoustic", 45.0),
            "current": sensor_data.get("current", 6.5),
            "pressure": sensor_data.get("pressure", 2.5),
            "rpm": sensor_data.get("rpm", 1600.0)
        }])

        probabilities = self.model.predict_proba(x_input)[0]
        max_idx = np.argmax(probabilities)
        predicted_class = self.target_names[max_idx]
        failure_risk = 1.0 - probabilities[0] # Probability of any fault

        # Cause analysis using feature contributions or simple rules for explanations
        # Let's check which features exceed baseline ranges to report them as primary drivers
        causes = []
        raw_vals = x_input.iloc[0]
        
        # Custom limits to explain the root cause
        if raw_vals["vibration"] > 4.5:
            causes.append({"cause": "High Vibration", "weight": int(min(95, 55 + (raw_vals["vibration"] - 4.5) * 10))})
        if raw_vals["temperature"] > 75.0:
            causes.append({"cause": "Overheating/High Temp", "weight": int(min(98, 60 + (raw_vals["temperature"] - 75) * 1.5))})
        if raw_vals["acoustic"] > 60.0:
            causes.append({"cause": "Abnormal Acoustic Noise", "weight": int(min(95, 50 + (raw_vals["acoustic"] - 60) * 1.8))})
        if raw_vals["current"] > 10.0:
            causes.append({"cause": "Electrical Overcurrent", "weight": int(min(90, 50 + (raw_vals["current"] - 10) * 5))})
        if raw_vals["pressure"] < 1.5:
            causes.append({"cause": "Low Pressure / Leakage", "weight": int(min(95, 60 + (1.5 - raw_vals["pressure"]) * 30))})
        if raw_vals["rpm"] > 1950:
            causes.append({"cause": "High RPM Speed", "weight": int(min(90, 50 + (raw_vals["rpm"] - 1950) * 0.1))})
        if raw_vals["rpm"] < 1400:
            causes.append({"cause": "Low RPM Speed", "weight": int(min(85, 50 + (1400 - raw_vals["rpm"]) * 0.1))})

        # If no cause was explicitly found but risk > 15%, add general wear
        if not causes and failure_risk > 0.15:
            causes.append({"cause": "General Wear & Tear", "weight": int(failure_risk * 100)})

        # Sort causes by weight descending
        causes = sorted(causes, key=lambda c: c["weight"], reverse=True)

        # Equipment Remaining Useful Life (RUL) Estimator calculation
        # Baseline max component life: 5000 operating hours
        operating_hrs = sensor_data.get("operating_hours", 1000.0)
        base_rul = max(10.0, 5000.0 - operating_hrs)

        if failure_risk > 0.75:
            # Critical status: RUL accelerated degradation down to 12 - 72 hours (1 - 4 days)
            rul_hours = round(max(8.0, 72.0 * (1.0 - (failure_risk - 0.75) * 3)), 1)
        elif failure_risk > 0.35:
            # Warning status: RUL between 72 - 360 hours (4 - 22 days)
            rul_hours = round(max(72.0, 360.0 * (1.0 - (failure_risk - 0.35) * 1.8)), 1)
        else:
            # Healthy status: RUL standard estimation based on operating wear
            rul_hours = round(base_rul * (1.0 - failure_risk * 0.5), 1)

        rul_days = round(rul_hours / 16.0, 1) # Assuming 16 operational hours per day
        health_score = round(max(0.0, min(100.0, (1.0 - failure_risk) * 100.0)), 1)

        return {
            "predicted_class": predicted_class,
            "failure_risk": round(failure_risk * 100, 2),
            "causes": causes[:3],
            "recommendation": self.get_recommendation(predicted_class),
            "rul_hours": rul_hours,
            "rul_days": rul_days,
            "health_score": health_score
        }

    def get_recommendation(self, fault_type: str) -> str:
        if fault_type == "Bearing Fault":
            return "Inspect bearings, check lubrication, check shaft alignment, schedule maintenance within 3 days"
        elif fault_type == "Overheating":
            return "Check cooling fan, clean ventilation, inspect electrical current limits immediately"
        elif fault_type == "Pressure Leak":
            return "Inspect pipe fittings, seal leakage points, check compressor pressure output"
        elif fault_type == "Unbalanced Load":
            return "Stop machine, re-calibrate weight distribution, check mounting bolts and structural alignment"
        return "No immediate action required. Continue routine monitoring."

    def fuse_complaint_and_sensors(self, complaint_text: str, sensor_data: dict) -> dict:
        """
        Combines operator text complaint with real-time sensor metrics to diagnose severity.
        """
        text_lower = complaint_text.lower()
        pred = self.predict(sensor_data)
        
        # Analyze keywords in complaint
        keywords_score = 0
        diagnoses = []
        
        if "noise" in text_lower or "sound" in text_lower or "loud" in text_lower or "screech" in text_lower:
            keywords_score += 25
            diagnoses.append("Acoustic anomaly")
        if "shake" in text_lower or "vibrate" in text_lower or "wobble" in text_lower:
            keywords_score += 25
            diagnoses.append("Mechanical vibration imbalance")
        if "smoke" in text_lower or "hot" in text_lower or "burn" in text_lower or "heat" in text_lower:
            keywords_score += 35
            diagnoses.append("Thermal escalation")
        if "leak" in text_lower or "pressure" in text_lower or "hiss" in text_lower:
            keywords_score += 30
            diagnoses.append("Pneumatic/hydraulic pressure loss")

        # Combine with current prediction
        base_risk = pred["failure_risk"]
        fused_risk = min(100.0, base_risk + keywords_score)
        
        if fused_risk > 80:
            severity = "Critical"
            priority = "High"
        elif fused_risk > 45:
            severity = "Warning"
            priority = "Medium"
        else:
            severity = "Healthy"
            priority = "Low"

        # Formulate fused diagnosis string
        fused_diagnosis = "Normal state"
        if pred["predicted_class"] != "Normal":
            fused_diagnosis = f"Fused analysis detects: {pred['predicted_class']}"
            if diagnoses:
                fused_diagnosis += f" confirmed by operator report of '{', '.join(diagnoses)}'."
        else:
            if diagnoses:
                fused_diagnosis = f"Operator complains of: '{', '.join(diagnoses)}', but sensor readings remain nominal. Inspection recommended."
            else:
                fused_diagnosis = "Operator reports generic issue. Sensor values currently nominal."

        return {
            "fused_risk": round(fused_risk, 2),
            "severity": severity,
            "priority": priority,
            "diagnosis": fused_diagnosis,
            "recommendation": pred["recommendation"]
        }

# Global predictor instance
predictor = EdgePredictor()
