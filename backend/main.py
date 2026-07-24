import os
import uvicorn
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict, Any
from pydantic import BaseModel

from database import get_db, engine, Base
from models import User, Machine, SensorReading, Complaint, MaintenanceTask, MaintenanceHistory
from edge_ml import predictor

# Initialize tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="EdgePredict AI Backend")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Seed initial machines
def seed_data():
    db = next(get_db())
    # Add machines if empty
    if db.query(Machine).count() == 0:
        machines = [
            Machine(id="M-001", name="CNC Machine", status="Healthy", failure_risk=5.0, predicted_failure_type="None", operating_hours=1240.5),
            Machine(id="M-002", name="Robotic Arm", status="Healthy", failure_risk=8.0, predicted_failure_type="None", operating_hours=850.2),
            Machine(id="M-003", name="Injection Mold", status="Healthy", failure_risk=4.0, predicted_failure_type="None", operating_hours=2100.8),
        ]
        db.add_all(machines)
        
        # Add basic dummy history
        history = [
            MaintenanceHistory(machine_id="M-001", event_type="Replacement", description="Replaced cooling fan", downtime_hours=2.0, technician="John Doe"),
            MaintenanceHistory(machine_id="M-002", event_type="Repair", description="Calibrated arm articulation joint", downtime_hours=1.5, technician="Alice Smith")
        ]
        db.add_all(history)
        
        db.commit()
    db.close()

seed_data()

# Pydantic schemas
class TelemetryData(BaseModel):
    machine_id: str
    temperature: float
    vibration: float
    acoustic: float
    current: float
    pressure: float
    rpm: float
    power_consumption: float
    operating_hours: float

class ComplaintCreate(BaseModel):
    machine_id: str
    description: str
    reported_by: str
    priority: str

class TaskCreate(BaseModel):
    machine_id: str
    complaint_id: int = None
    title: str
    description: str
    recommendation: str
    priority: str

class TaskStatusUpdate(BaseModel):
    status: str
    technician: str

# Endpoints
@app.get("/api/machines")
def get_machines(db: Session = Depends(get_db)):
    return db.query(Machine).all()

@app.get("/api/machines/{machine_id}")
def get_machine_details(machine_id: str, db: Session = Depends(get_db)):
    machine = db.query(Machine).filter(Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    
    # Get latest reading
    latest_reading = db.query(SensorReading)\
        .filter(SensorReading.machine_id == machine_id)\
        .order_by(SensorReading.timestamp.desc())\
        .first()
    
    return {
        "machine": machine,
        "latest_reading": latest_reading
    }

@app.get("/api/machines/{machine_id}/sensors")
def get_machine_sensors(machine_id: str, limit: int = 30, db: Session = Depends(get_db)):
    readings = db.query(SensorReading)\
        .filter(SensorReading.machine_id == machine_id)\
        .order_by(SensorReading.timestamp.desc())\
        .limit(limit)\
        .all()
    # Reverse to return oldest to newest for charting
    return list(reversed(readings))

ACTIVE_INJECTED_FAULTS = {}

class FaultInjectionRequest(BaseModel):
    fault_type: str  # bearing, overheat, unbalanced, leak, reset

@app.get("/api/simulator/faults")
def get_active_faults():
    return ACTIVE_INJECTED_FAULTS

@app.post("/api/machines/{machine_id}/inject-fault")
def inject_machine_fault(machine_id: str, payload: FaultInjectionRequest, db: Session = Depends(get_db)):
    machine = db.query(Machine).filter(Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    fault = payload.fault_type.lower()
    if fault in ["reset", "none", "normal"]:
        ACTIVE_INJECTED_FAULTS[machine_id] = None
        machine.status = "Healthy"
        machine.status_message = "All systems nominal (Fault cleared)"
        machine.failure_risk = 5.0
        machine.predicted_failure_type = "None"
        machine.health_score = 95.0
        machine.rul_hours = 3750.0
        machine.rul_days = 234.0
    else:
        ACTIVE_INJECTED_FAULTS[machine_id] = fault
        fault_name_map = {
            "bearing": "Bearing Fault",
            "overheat": "Overheating",
            "unbalanced": "Unbalanced Load",
            "leak": "Pressure Leak"
        }
        name = fault_name_map.get(fault, fault.title())
        machine.status = "Critical" if fault in ["bearing", "overheat"] else "Warning"
        machine.status_message = f"Fault Injected: Simulated {name}"
        machine.predicted_failure_type = name
        machine.failure_risk = 88.5

    db.commit()
    db.refresh(machine)
    return {"status": "success", "machine_id": machine_id, "active_fault": ACTIVE_INJECTED_FAULTS.get(machine_id)}

@app.post("/api/telemetry")
def receive_telemetry(data: TelemetryData, db: Session = Depends(get_db)):
    # Add sensor reading
    reading = SensorReading(
        machine_id=data.machine_id,
        temperature=data.temperature,
        vibration=data.vibration,
        acoustic=data.acoustic,
        current=data.current,
        pressure=data.pressure,
        rpm=data.rpm,
        power_consumption=data.power_consumption,
        operating_hours=data.operating_hours,
        timestamp=datetime.utcnow()
    )
    db.add(reading)

    # Run AI Edge prediction
    sensor_dict = {
        "temperature": data.temperature,
        "vibration": data.vibration,
        "acoustic": data.acoustic,
        "current": data.current,
        "pressure": data.pressure,
        "rpm": data.rpm,
        "operating_hours": data.operating_hours
    }
    prediction = predictor.predict(sensor_dict)

    # Update machine status
    machine = db.query(Machine).filter(Machine.id == data.machine_id).first()
    if machine:
        machine.failure_risk = prediction["failure_risk"]
        machine.predicted_failure_type = prediction["predicted_class"]
        machine.operating_hours = data.operating_hours
        machine.rul_hours = prediction.get("rul_hours", 3750.0)
        machine.rul_days = prediction.get("rul_days", 234.0)
        machine.health_score = prediction.get("health_score", 95.0)
        machine.last_update = datetime.utcnow()
        
        # Determine overall machine status
        if prediction["failure_risk"] > 75.0:
            machine.status = "Critical"
            machine.status_message = f"Critical Risk: Predicted {prediction['predicted_class']}"
        elif prediction["failure_risk"] > 35.0:
            machine.status = "Warning"
            machine.status_message = f"Warning: High risk of {prediction['predicted_class']}"
        else:
            machine.status = "Healthy"
            machine.status_message = "All systems nominal"
            
        db.add(machine)
    
    db.commit()
    return {"status": "success", "prediction": prediction}

@app.post("/api/complaints")
def submit_complaint(data: ComplaintCreate, db: Session = Depends(get_db)):
    # Fetch latest sensor data for AI Fusion
    latest = db.query(SensorReading)\
        .filter(SensorReading.machine_id == data.machine_id)\
        .order_by(SensorReading.timestamp.desc())\
        .first()

    sensor_dict = {}
    if latest:
        sensor_dict = {
            "temperature": latest.temperature,
            "vibration": latest.vibration,
            "acoustic": latest.acoustic,
            "current": latest.current,
            "pressure": latest.pressure,
            "rpm": latest.rpm
        }

    # Run Complaint-Sensor AI Fusion
    fusion = predictor.fuse_complaint_and_sensors(data.description, sensor_dict)

    complaint = Complaint(
        machine_id=data.machine_id,
        description=data.description,
        priority=fusion["priority"],
        reported_by=data.reported_by,
        timestamp=datetime.utcnow(),
        status="Open",
        ai_severity=fusion["severity"],
        ai_priority=fusion["priority"],
        ai_diagnosis=fusion["diagnosis"],
        ai_confidence=fusion["fused_risk"]
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)

    # Automatically update machine status to reflect the fused AI complaint risk if it escalates
    machine = db.query(Machine).filter(Machine.id == data.machine_id).first()
    if machine and fusion["severity"] in ["Warning", "Critical"]:
        machine.status = fusion["severity"]
        machine.status_message = f"AI Diagnosis: {fusion['diagnosis']}"
        machine.failure_risk = max(machine.failure_risk, fusion["fused_risk"])
        db.add(machine)
        db.commit()

    return complaint

@app.get("/api/complaints")
def get_complaints(db: Session = Depends(get_db)):
    return db.query(Complaint).order_by(Complaint.timestamp.desc()).all()

@app.post("/api/maintenance/tasks")
def create_maintenance_task(data: TaskCreate, db: Session = Depends(get_db)):
    task = MaintenanceTask(
        machine_id=data.machine_id,
        complaint_id=data.complaint_id,
        title=data.title,
        description=data.description,
        recommendation=data.recommendation,
        priority=data.priority,
        status="Pending",
        created_at=datetime.utcnow()
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

@app.get("/api/maintenance/tasks")
def get_maintenance_tasks(db: Session = Depends(get_db)):
    return db.query(MaintenanceTask).order_by(MaintenanceTask.created_at.desc()).all()

@app.put("/api/maintenance/tasks/{task_id}/status")
def update_task_status(task_id: int, payload: TaskStatusUpdate, db: Session = Depends(get_db)):
    task = db.query(MaintenanceTask).filter(MaintenanceTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.status = payload.status
    task.assigned_to = payload.technician

    if payload.status == "Completed":
        task.resolved_at = datetime.utcnow()
        
        # Log to History
        history = MaintenanceHistory(
            machine_id=task.machine_id,
            event_type="Repair",
            description=f"Task: {task.title}. {task.description}. Recommendation applied: {task.recommendation}",
            downtime_hours=1.5,
            technician=payload.technician,
            date=datetime.utcnow()
        )
        db.add(history)

        # Resolve associated complaint
        if task.complaint_id:
            complaint = db.query(Complaint).filter(Complaint.id == task.complaint_id).first()
            if complaint:
                complaint.status = "Resolved"
                db.add(complaint)

        # Restore machine to Healthy status
        machine = db.query(Machine).filter(Machine.id == task.machine_id).first()
        if machine:
            machine.status = "Healthy"
            machine.status_message = "Nominal (Restored post repair)"
            machine.failure_risk = 5.0
            machine.predicted_failure_type = "None"
            db.add(machine)

    db.commit()
    db.refresh(task)
    return task

@app.get("/api/maintenance/history")
def get_maintenance_history(db: Session = Depends(get_db)):
    return db.query(MaintenanceHistory).order_by(MaintenanceHistory.date.desc()).all()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
