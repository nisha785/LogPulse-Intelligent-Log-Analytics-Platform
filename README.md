# 🔍 LogPulse — Intelligent Log Analytics Platform

[![CI](https://github.com/your-username/LogAnalytics/actions/workflows/ci.yml/badge.svg)](https://github.com/your-username/LogAnalytics/actions)
[![Python](https://img.shields.io/badge/Python-3.10-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com)
[![PySpark](https://img.shields.io/badge/PySpark-3.5.3-orange.svg)](https://spark.apache.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> A production-grade log analytics platform built with **FastAPI**, **PySpark**, **MySQL**, and **Streamlit**. Designed for enterprise-scale log ingestion, parsing, analytics, and alerting.

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Architecture](#-architecture)
- [Features](#-features)
- [Technology Stack](#-technology-stack)
- [Folder Structure](#-folder-structure)
- [Requirements](#-requirements)
- [Installation](#-installation)
- [Running Locally](#-running-locally)
- [Docker Deployment](#-docker-deployment)
- [API Reference](#-api-reference)
- [Dashboard](#-dashboard)
- [Testing](#-testing)
- [Screenshots](#-screenshots)
- [Future Improvements](#-future-improvements)

---

## 🎯 Overview

LogPulse is a full-stack log analytics platform that enables teams to:

- **Upload** raw log files (`.log`, `.txt`, `.csv`)
- **Parse** them into structured, queryable records stored in MySQL
- **Analyse** log patterns using Apache PySpark (log level distribution, error frequency, daily trends)
- **Alert** on threshold violations using a configurable rule engine
- **Visualise** everything on an interactive Streamlit dashboard
- **Export** reports as CSV or PDF

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Streamlit Dashboard                   │
│          (Charts · Alerts · Reports · System Health)     │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTP (REST)
┌───────────────────────▼─────────────────────────────────┐
│                  FastAPI Backend (Port 8000)             │
│  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌──────────┐  │
│  │   Auth   │ │  Upload  │ │  Parser   │ │Analytics │  │
│  └──────────┘ └──────────┘ └───────────┘ └────┬─────┘  │
│                                               │         │
│  ┌─────────────────────────┐   ┌─────────────▼──────┐  │
│  │      Rules Engine       │   │   Apache PySpark   │  │
│  │ (Threshold Alerts)      │   │   (Analytics Jobs) │  │
│  └─────────────────────────┘   └────────────────────┘  │
└──────────────────────┬──────────────────────────────────┘
                       │ SQLAlchemy
         ┌─────────────▼──────────────┐
         │        MySQL 8.0           │
         │  users · uploaded_files    │
         │  parsed_logs               │
         └────────────────────────────┘
```

---

## ✨ Features

### Phase 1 — Authentication
- JWT-based user registration and login
- Password hashing with bcrypt
- Protected endpoints via Bearer token

### Phase 2 — Log Ingestion & Parsing
- Upload `.log`, `.txt`, `.csv` files (up to 50 MB)
- Line-by-line structured parsing (timestamp, level, service, message)
- Store parsed entries in MySQL with full CRUD API

### Phase 3 — PySpark Analytics
- Log level summary (INFO / WARNING / ERROR / DEBUG / CRITICAL)
- Top services by log volume
- Top error messages
- Daily log trends
- Log level distribution with percentages
- Unique service enumeration
- Rule-based alert engine (6 configurable rules)

### Phase 4 — Production Readiness
- Streamlit dashboard (5 pages: Overview, Analytics, Alerts, Reports, System Health)
- CSV and PDF report generation
- System health API (`/system/health`, `/system/info`)
- Docker + Docker Compose deployment
- GitHub Actions CI pipeline
- Unit test suite (pytest)
- Rotating file logging

---

## 🛠 Technology Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI 0.115 |
| ASGI Server | Uvicorn |
| Database ORM | SQLAlchemy 2.0 |
| Database | MySQL 8.0 |
| Migrations | Alembic |
| Analytics Engine | Apache PySpark 3.5.3 |
| Java Runtime | Temurin JDK 17 |
| Dashboard | Streamlit 1.35+ |
| Charts | Plotly |
| PDF Reports | ReportLab |
| Auth | JWT (python-jose) + bcrypt |
| Validation | Pydantic v2 |
| Testing | pytest |
| CI/CD | GitHub Actions |
| Containerisation | Docker + Docker Compose |

---

## 📁 Folder Structure

```
LogAnalytics/
├── app/
│   ├── analytics/
│   │   ├── analytics_service.py    # PySpark analytics functions
│   │   ├── rules.py                # Alert rule engine
│   │   └── spark_engine.py         # SparkSession lifecycle manager
│   ├── api/
│   │   ├── routes/
│   │   │   ├── analytics.py        # Phase 3 analytics endpoints
│   │   │   ├── auth.py             # Register / Login / Me
│   │   │   ├── health.py           # Health check
│   │   │   ├── log_parser.py       # Parse / List / Delete logs
│   │   │   ├── reports.py          # CSV & PDF report generation
│   │   │   ├── system.py           # System health & info
│   │   │   └── upload.py           # File upload
│   │   └── router.py               # Central router
│   ├── core/
│   │   ├── config.py               # Pydantic settings
│   │   ├── exceptions.py           # Custom exception handlers
│   │   ├── logging.py              # Rotating log setup
│   │   └── security.py             # JWT utilities
│   ├── database/
│   │   ├── base.py                 # SQLAlchemy Base
│   │   └── session.py              # Engine + session factory
│   ├── models/                     # SQLAlchemy ORM models
│   ├── schemas/                    # Pydantic request/response schemas
│   ├── services/                   # Business logic services
│   ├── utils/                      # Dependencies, helpers
│   └── main.py                     # FastAPI app factory + lifespan
├── dashboard/
│   ├── Home.py                     # Streamlit entry point
│   ├── pages/
│   │   ├── 1_Overview.py
│   │   ├── 2_Analytics.py
│   │   ├── 3_Alerts.py
│   │   ├── 4_Reports.py
│   │   └── 5_System_Health.py
│   └── utils/
│       ├── api_client.py           # HTTP client for all API calls
│       ├── auth.py                 # Session state / login form
│       └── charts.py               # Plotly chart helpers
├── tests/
│   ├── conftest.py                 # Pytest fixtures (SQLite test DB)
│   ├── test_auth.py
│   ├── test_health.py
│   ├── test_upload.py
│   └── test_analytics_rules.py
├── scripts/
│   └── install_java_check.py       # Java/Spark environment check
├── alembic/                        # Database migrations
├── uploads/                        # Uploaded files (runtime)
├── logs/                           # Application logs (runtime)
├── jdk17/                          # Portable Java 17 (auto-downloaded)
├── hadoop/bin/                     # Hadoop winutils (Windows only)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env
```

---

## 📦 Requirements

| Requirement | Version |
|------------|---------|
| Python | 3.10+ |
| Java (JDK) | 17 (Temurin recommended) |
| MySQL | 8.0+ |
| PySpark | 3.5.3 (installed via pip) |

> **Java 17 is required.** PySpark 3.5.x is incompatible with Java 21+ due to Hadoop internal API changes.

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/LogAnalytics.git
cd LogAnalytics
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Key variables:

```env
DB_HOST=localhost
DB_PORT=3306
DB_NAME=logpulse_db
DB_USER=root
DB_PASSWORD=your_password
JWT_SECRET_KEY=your_very_secret_key
```

### 5. Set Up the Database

```bash
# Create the MySQL database
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS logpulse_db;"

# Run migrations
alembic upgrade head
```

### 6. Configure Java 17

LogPulse requires Java 17. Install [Eclipse Temurin JDK 17](https://adoptium.net/) and set:

```bash
# Windows (PowerShell)
$env:JAVA_HOME = "C:\Program Files\Eclipse Adoptium\jdk-17.x.x-hotspot"

# Linux/macOS
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk
```

> On Windows, LogPulse auto-detects Java 17 in the `jdk17/` project folder. Run `python scripts/install_java_check.py` to verify.

---

## ▶️ Running Locally

### Start the Backend

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Start the Dashboard

```bash
streamlit run dashboard/Home.py
```

| Service | URL |
|---------|-----|
| API Backend | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Streamlit Dashboard | http://localhost:8501 |

---

## 🐳 Docker Deployment

```bash
# Build and start all services
docker-compose up --build

# Run in background
docker-compose up -d

# Stop all services
docker-compose down
```

Services started:
- **MySQL** on port `3306`
- **FastAPI backend** on port `8000`
- **Streamlit dashboard** on port `8501`

---

## 📡 API Reference

All endpoints are prefixed with `/api/v1`. Interactive docs: **http://localhost:8000/docs**

### Authentication

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/auth/register` | Create account | ❌ |
| POST | `/auth/login` | Get JWT token | ❌ |
| GET | `/auth/me` | Get current user | ✅ |

### File Upload

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/upload/` | Upload log file | ✅ |
| GET | `/upload/my-files` | List uploaded files | ✅ |

### Log Parsing

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/logs/parse` | Parse uploaded file | ✅ |
| GET | `/logs/` | List all parsed logs | ✅ |
| GET | `/logs/{id}` | Get log by ID | ✅ |
| DELETE | `/logs/{id}` | Delete log entry | ✅ |

### Analytics (PySpark)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/analytics/summary` | Log level counts | ✅ |
| GET | `/analytics/services` | Top services | ✅ |
| GET | `/analytics/errors` | Top error messages | ✅ |
| GET | `/analytics/trends` | Daily log trends | ✅ |
| GET | `/analytics/alerts` | Rule-based alerts | ✅ |
| GET | `/analytics/distribution` | Level distribution % | ✅ |
| GET | `/analytics/unique-services` | Unique service list | ✅ |

### Reports

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/reports/csv` | Download CSV report | ✅ |
| GET | `/reports/pdf` | Download PDF report | ✅ |

### System Health

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/system/health` | Component status | ❌ |
| GET | `/system/info` | Runtime info & stats | ✅ |
| GET | `/health/` | Basic health check | ❌ |

---

## 📊 Dashboard

The Streamlit dashboard (port 8501) has 5 pages:

| Page | Features |
|------|----------|
| 🏠 Home | KPI metrics, alert summary, recent uploads |
| 📊 Overview | Pie chart, bar chart, log level breakdown table |
| 📈 Analytics | Trend line, error chart, searchable log table with filters |
| 🚨 Alerts | Alert status banner, alert cards, rule reference |
| 📄 Reports | CSV and PDF download buttons |
| 🖥️ System Health | Component status, memory/CPU/disk gauges, runtime info |

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run only auth tests
pytest tests/test_auth.py -v

# Run only rule engine tests (no Spark needed)
pytest tests/test_analytics_rules.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

---

## 📸 Screenshots

> _Screenshots to be added after deployment._

| Dashboard Home | Analytics Page | Alerts |
|---------------|----------------|--------|
| ![Home](docs/screenshots/home.png) | ![Analytics](docs/screenshots/analytics.png) | ![Alerts](docs/screenshots/alerts.png) |

---

## 🔮 Future Improvements

- [ ] Real-time log streaming via WebSocket
- [ ] Multi-user role-based access control (RBAC)
- [ ] Elasticsearch integration for full-text search
- [ ] Email/Slack alert notifications
- [ ] Log anomaly detection with ML models
- [ ] Kubernetes deployment manifests
- [ ] Custom alert rule builder UI
- [ ] Scheduled analytics reports

---

## 👤 Author

Built as a showcase of enterprise-grade Python backend engineering with PySpark analytics.

---

## 📄 License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
