# CyberUndo Backend Modules 🛡️

This folder contains the standalone backend and business logic modules for the **CyberUndo** hackathon project.

These modules are designed to be completely independent, modular, and easy for other teammates to integrate into their Flask application or call directly in Python.

---

## 📁 Module Structure

```
my_module/
│
├── __init__.py            # Package entrypoint (exports functions & Blueprint)
├── risk_engine.py         # Module 1: Rule-driven risk scoring & recommendations
├── blast_radius.py        # Module 2: Blast radius exposure chain & metrics
├── activity_tracker.py    # Module 3: File lifecycle event logging & retrieval
├── database.py            # SQLite database schema & connection management
├── routes.py              # Flask Blueprint with REST API endpoints
└── requirements.txt       # Dependencies (Flask>=2.0.0)
```

---

## 🚀 Module Details & Logic

### 1. Risk Engine (`risk_engine.py`)
Calculates a rule-based risk score (capped at 100), determines the risk level, and provides dynamic risk factors and recommendations before a file is shared.

#### Scoring Rules:
- **Sensitivity Score:**
  - `Public`: **10**
  - `Internal`: **25**
  - `Confidential`: **50**
  - `Sensitive`: **70**
- **Recipient Count Score:**
  - `1 recipient`: **+5**
  - `2 to 5 recipients`: **+15**
  - `> 5 recipients`: **+25**
- **Download Permission:**
  - `Allowed`: **+15**
  - `Disabled`: **+0**
- **Expiry Window:**
  - `1 Hour`: **+0**
  - `1 Day`: **+5**
  - `7 Days`: **+10**
  - `Never`: **+20**
- **Final Risk Score:** Capped at **100** (`min(score, 100)`)
- **Risk Levels:**
  - `0 – 30`: **LOW**
  - `31 – 60`: **MEDIUM**
  - `61 – 80`: **HIGH**
  - `81 – 100`: **CRITICAL**

#### Python Usage:
```python
from my_module.risk_engine import analyze_risk

result = analyze_risk(
    file_id="123",
    file_name="Project_Final.pdf",
    sensitivity="Confidential",
    recipient_count=3,
    download_allowed=True,
    expiry="Never"
)
print(result)
```

#### JSON Output:
```json
{
  "file_id": "123",
  "file_name": "Project_Final.pdf",
  "risk_score": 100,
  "risk_level": "CRITICAL",
  "risk_factors": [
    "File contains confidential information",
    "Multiple recipients increase exposure",
    "Download permission is enabled",
    "Link does not expire"
  ],
  "recommendations": [
    "Limit the number of recipients",
    "Disable download permission",
    "Set an expiry time",
    "Verify recipient identities before sharing"
  ]
}
```

---

### 2. Blast Radius Analysis (`blast_radius.py`)
Calculates the dynamic exposure chain and control risk metrics so frontend developers can easily visualize the potential propagation path of a file.

#### Exposure Chain Flow:
$$\text{Owner} \longrightarrow \text{Recipients} \longrightarrow \text{File Access} \longrightarrow \text{View/Download} \longrightarrow \text{Potential Forwarding} \longrightarrow \text{Exposure Outcome}$$

#### Python Usage:
```python
from my_module.blast_radius import calculate_blast_radius

blast_data = calculate_blast_radius(
    file_id="123",
    file_name="Project_Final.pdf",
    sensitivity="Confidential",
    recipient_count=3,
    download_allowed=True,
    expiry="Never"
)
print(blast_data)
```

#### JSON Output:
```json
{
  "risk_level": "CRITICAL",
  "estimated_exposure": "CRITICAL",
  "direct_recipients": 3,
  "download_risk": "ENABLED",
  "forwarding_risk": "POSSIBLE",
  "link_expiry_risk": "UNLIMITED",
  "blast_radius_summary": "This file may be accessed by multiple recipients and downloaded copies may remain outside the owner's control.",
  "exposure_chain": [
    "Owner",
    "3 Recipients",
    "File Access",
    "Download Enabled",
    "Potential Forwarding",
    "Unknown Exposure"
  ]
}
```

---

### 3. Activity Tracking (`activity_tracker.py` & `database.py`)
Provides SQLite-backed activity logging and chronological audit history for all file actions.

#### Allowed Event Types:
- `FILE_SHARED`
- `LINK_OPENED`
- `FILE_VIEWED`
- `FILE_DOWNLOADED`
- `ACCESS_REVOKED`

#### Python Usage:
```python
from my_module.activity_tracker import log_activity, get_file_activity

# Log an event
log_activity(
    file_id="123",
    file_name="Project_Final.pdf",
    actor="recipient@example.com",
    event_type="FILE_VIEWED",
    details="Recipient opened the document"
)

# Retrieve file audit history
history = get_file_activity(file_id="123")
print(history)
```

#### JSON Output:
```json
{
  "file_id": "123",
  "file_name": "Project_Final.pdf",
  "total_events": 1,
  "latest_event": {
    "activity_id": 1,
    "file_id": "123",
    "file_name": "Project_Final.pdf",
    "actor": "recipient@example.com",
    "event_type": "FILE_VIEWED",
    "timestamp": "2026-08-23T19:45:00",
    "details": "Recipient opened the document"
  },
  "activities": [
    {
      "activity_id": 1,
      "file_id": "123",
      "file_name": "Project_Final.pdf",
      "actor": "recipient@example.com",
      "event_type": "FILE_VIEWED",
      "timestamp": "2026-08-23T19:45:00",
      "details": "Recipient opened the document"
    }
  ]
}
```

---

## 🌐 Flask API Endpoints (`routes.py`)

All endpoints support JSON in and JSON out.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/risk/analyze` | Calculates risk score, level, factors, recommendations |
| `POST` | `/api/blast-radius/analyze` | Generates exposure metrics & exposure chain |
| `POST` | `/api/activity/log` | Logs a file event to the SQLite database |
| `GET` | `/api/activity/<file_id>` | Returns chronological event history for a file |

---

## 🔌 Integration Guide for Teammates

### Option A: Registering the Flask Blueprint (Recommended for Web App)
In your team's main `app.py` or `server.py`:

```python
from flask import Flask
from my_module.routes import cyberundo_bp

app = Flask(__name__)

# Register the blueprint (automatically handles /api/ routes)
app.register_blueprint(cyberundo_bp)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
```

### Option B: Calling Functions Directly in Python Backend
In any backend service or route handler:

```python
from my_module import analyze_risk, calculate_blast_radius, log_activity, get_file_activity

# When a user uploads/shares a file:
risk = analyze_risk(file_id="123", file_name="Doc.pdf", sensitivity="Confidential", recipient_count=2, download_allowed=False, expiry="1 Day")

# When calculating blast radius for preview modal:
blast = calculate_blast_radius(file_id="123", file_name="Doc.pdf", sensitivity="Confidential", recipient_count=2, download_allowed=False, expiry="1 Day")

# When an action happens (sharing, opening link, viewing, downloading, revoking):
log_activity(file_id="123", file_name="Doc.pdf", actor="user@example.com", event_type="FILE_VIEWED", details="Viewed via browser")

# When rendering file activity timeline:
history = get_file_activity(file_id="123")
```

---

## 🧪 Testing the Modules

Run the unit and integration test suite:
```bash
python test_modules.py
```
