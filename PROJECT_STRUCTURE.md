# 📁 Project Directory & Architecture Reference

```
tatatech/
├── .gitignore               # Excludes python venv, node_modules, & temporary databases
├── README.md                # Main repository documentation & Tata InnoVent alignment
├── LICENSE                  # MIT open-source license
├── PROJECT_STRUCTURE.md     # Detailed directory and API documentation
│
├── backend/                 # Python FastAPI & Edge Machine Learning Engine
│   ├── database.py          # SQLAlchemy SQLite connection setup
│   ├── models.py            # SQLite database ORM schemas (Machines, Sensors, Complaints, Tasks, History)
│   ├── edge_ml.py           # Scikit-learn Random Forest model & Complaint-Sensor Fusion engine
│   ├── main.py              # FastAPI REST API routers & endpoint handlers
│   ├── edge_simulator.py    # Industrial machine sensor telemetry simulator script
│   └── run_backend.py       # Uvicorn launcher script
│
└── frontend/                # React.js Single Page Application (Vite)
    ├── package.json         # Node dependencies (Lucide React, Recharts)
    ├── vite.config.js       # Vite configuration
    ├── index.html           # Main HTML entrypoint
    └── src/
        ├── main.jsx          # React DOM root renderer
        ├── App.jsx           # Full interactive dashboard & Tata InnoVent presentation deck hub
        └── index.css         # Glassmorphism dark-mode UI stylesheet
```

---

## 📡 REST API Endpoint Documentation

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/machines` | Returns current health status, failure risk, & parameters for all factory machines. |
| `GET` | `/api/machines/{id}` | Returns machine profile details and latest telemetry reading. |
| `GET` | `/api/machines/{id}/sensors` | Returns historical sensor readings for Recharts line graph plotting. |
| `POST` | `/api/telemetry` | Receives incoming edge sensor telemetry & updates local AI predictions. |
| `POST` | `/api/complaints` | Submits operator text complaint and executes Complaint-Sensor Data Fusion AI. |
| `GET` | `/api/complaints` | Returns list of all submitted complaints and their fused AI diagnoses. |
| `POST` | `/api/maintenance/tasks` | Creates a new maintenance work order task. |
| `GET` | `/api/maintenance/tasks` | Returns active maintenance tasks queue. |
| `PUT` | `/api/maintenance/tasks/{id}/status` | Updates work order status (`Pending` -> `In Progress` -> `Completed`) & restores machine health. |
| `GET` | `/api/maintenance/history` | Returns historical repair and maintenance logs. |
