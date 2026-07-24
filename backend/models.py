from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    role = Column(String, default="operator")  # operator, technician, manager

class Machine(Base):
    __tablename__ = "machines"
    id = Column(String, primary_key=True, index=True)  # e.g., M-001
    name = Column(String)
    status = Column(String, default="Healthy")  # Healthy, Warning, Critical
    status_message = Column(String, default="All systems nominal")
    failure_risk = Column(Float, default=0.0)
    predicted_failure_type = Column(String, default="None")
    estimated_downtime_days = Column(Integer, default=0)
    rul_hours = Column(Float, default=3750.0)  # Equipment Remaining Useful Life in hours
    rul_days = Column(Float, default=234.0)    # Estimated RUL in operational days
    health_score = Column(Float, default=95.0)  # Health score percentage (0-100%)
    operating_hours = Column(Float, default=0.0)
    last_update = Column(DateTime, default=datetime.utcnow)

    # Relationships
    readings = relationship("SensorReading", back_populates="machine")
    complaints = relationship("Complaint", back_populates="machine")
    tasks = relationship("MaintenanceTask", back_populates="machine")

class SensorReading(Base):
    __tablename__ = "sensor_readings"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String, ForeignKey("machines.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)
    temperature = Column(Float)
    vibration = Column(Float)
    acoustic = Column(Float)
    current = Column(Float)
    pressure = Column(Float)
    rpm = Column(Float)
    power_consumption = Column(Float)
    operating_hours = Column(Float)

    machine = relationship("Machine", back_populates="readings")

class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String, ForeignKey("machines.id"))
    description = Column(String)
    priority = Column(String, default="Medium")  # Low, Medium, High
    reported_by = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="Open")  # Open, Resolved
    
    # AI Fusion analysis fields
    ai_severity = Column(String, default="Low")
    ai_priority = Column(String, default="Medium")
    ai_diagnosis = Column(String, default="Pending sensor fusion")
    ai_confidence = Column(Float, default=0.0)

    machine = relationship("Machine", back_populates="complaints")
    task = relationship("MaintenanceTask", back_populates="complaint", uselist=False)

class MaintenanceTask(Base):
    __tablename__ = "maintenance_tasks"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String, ForeignKey("machines.id"))
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=True)
    title = Column(String)
    description = Column(String)
    recommendation = Column(String)
    priority = Column(String, default="Medium")
    assigned_to = Column(String, default="Unassigned")
    status = Column(String, default="Pending")  # Pending, Assigned, In Progress, Completed
    created_at = Column(DateTime, default=datetime.utcnow)
    scheduled_date = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    machine = relationship("Machine", back_populates="tasks")
    complaint = relationship("Complaint", back_populates="task")

class MaintenanceHistory(Base):
    __tablename__ = "maintenance_history"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String)
    event_type = Column(String)  # Failure, Complaint, Repair, Replacement
    description = Column(String)
    downtime_hours = Column(Float, default=0.0)
    date = Column(DateTime, default=datetime.utcnow)
    technician = Column(String)
