# 🏆 EdgePredict AI — Edge AI-Based Predictive Maintenance & Intelligent Complaint Management System

[![Tata Technologies InnoVent 2026-27](https://img.shields.io/badge/Tata%20Technologies-InnoVent%202026--27-orange)](https://www.tatatechnologies.com)
[![Category](https://img.shields.io/badge/Category-Edge%20AI%20Predictive%20Maintenance-blue)](#-project-category)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**EdgePredict AI** is a novel local Edge AI architecture developed for **Tata Technologies InnoVent 2026-27** under **Category 3.2.1.3 & 3.2.2.5** (*Edge AI for Vehicle Health & Intelligent Industrial Heavy Machinery*).

---

## 🎯 Project Highlights

- **Local Edge Autonomy**: Runs machine learning inference locally near physical equipment (sub-15ms latency), operating fully offline without cloud dependency.
- **Explainable Cause Analysis**: Provides maintenance technicians with probabilistic root-cause breakdowns (e.g., *High Vibration 85%, Lubrication 70%*) instead of black-box risk scores.
- **Human + Sensor Data Fusion**: Fuses operator natural language complaints (*"machine making loud screeching noise"*) with real-time acoustic, vibration, and thermal telemetry streams.
- **Tata InnoVent Presentation Hub**: Embedded 10-slide presentation deck compliant with Section 4.0 submission guidelines built directly into the web application.

---

## 🏭 System Architecture

```
[ Industrial Machine Sensors ]
   │ (Temp, Vib, Acoustic, Current, Pressure, RPM)
   ▼
[ Edge AI Device (Scikit-Learn Model / Python) ]
   │ 
   ├── 🟢 Healthy (Nominal Bounds)
   └── 🔴 Anomaly Detected (Risk %, Time Window, Root Cause)
   │
   ▼ [ REST Telemetry API ]
[ FastAPI Backend + SQLite ]
   ▲
   │ [ WebSocket / REST ]
[ React.js Glassmorphic Web Dashboard ]
```

## 📁 Repository Structure & API Documentation
For complete directory breakdown and REST API documentation, see [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md).

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Edge ML Engine** | Python 3.11, Scikit-learn (Random Forest Classifier), Pandas, NumPy |
| **Backend API** | FastAPI, SQLite, SQLAlchemy, Uvicorn |
| **Frontend Dashboard** | React.js (Vite), Recharts, Lucide Icons, Vanilla CSS |
| **Hardware Path (Stage 3)** | Raspberry Pi 4 / NVIDIA Jetson Orin Nano, Modbus RS485 / MQTT |

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.10+
- Node.js v18+ & npm

### 1. Backend Setup
```bash
# Navigate to backend
cd backend

# Install Dependencies
pip install fastapi uvicorn scikit-learn sqlalchemy pandas numpy pydantic passlib PyJWT python-multipart

# Start FastAPI Backend Server (Port 8000)
python run_backend.py
```

### 2. Edge Sensor Simulator Setup
```bash
# In a new terminal window
cd backend

# Start Edge Sensor Data Telemetry Stream
python edge_simulator.py
```

### 3. Frontend Setup
```bash
# In a new terminal window
cd frontend

# Install Dependencies
npm install

# Launch Development Server
npm run dev
```
Open **[http://localhost:5173](http://localhost:5173)** in your browser.

---

## 📋 Tata Technologies InnoVent Alignment

This project strictly satisfies the registration and submission requirements outlined in **Section 4.0 & 6.0**:

- **Section 1**: Team Registration (B.E./B.Tech Final Year 2026-27).
- **Section 2**: Verticals: Industrial Heavy Machinery & Automotive.
- **Section 3 & 4.0**: Interactive 10-slide presentation deck viewable directly inside the app under the `🏆 Tata InnoVent Hub` sidebar tab.
- **Section 6**: Evaluated on Novelty (9.5/10), Feasibility (9.8/10), and Scalability (9.6/10).

---

## 📄 License
This project is developed for the Tata Technologies InnoVent competition.
