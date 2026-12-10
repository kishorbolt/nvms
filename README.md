# V Nalini Vidyalaya — School Portfolio & Digital Notice Board CMS

**Client:** V Nalini Vidyalaya Matriculation School, Ambur, Tamil Nadu  
**Developed by:** PIYROWARE

A full-stack School Portfolio Website and Digital Notice Board Content Management System featuring a permanent production-oriented **FastAPI + PostgreSQL** backend and an independent **React + TypeScript** temporary demonstration frontend.

---

## Technology Stack

- **Backend (`backend/`)**: Python 3.9+, FastAPI, PostgreSQL 16, SQLAlchemy 2.0, Alembic, Pydantic v2, PyJWT, bcrypt, Python-Multipart, Pillow, ReportLab, Pytest.
- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios, Lucide React, Recharts.

---

## Directory Structure

```text
NALINIVIDYALAYA/
├── backend/                # Independent FastAPI + PostgreSQL REST API
│   ├── app/
│   │   ├── api/v1/         # public/ and admin/ versioned routers
│   │   ├── core/           # Config, security, custom exceptions
│   │   ├── database/       # SQLAlchemy Base and session management
│   │   ├── models/         # ORM models
│   │   ├── schemas/        # Pydantic v2 schemas
│   │   ├── services/       # Business logic & storage abstraction
│   │   ├── repositories/   # Database queries
│   │   └── utils/          # Slugify & pagination helpers
│   ├── migrations/         # Alembic migrations
│   ├── scripts/            # create_admin.py and seed_data.py
│   ├── tests/              # Pytest PostgreSQL integration tests
│   └── uploads/            # Local media storage (images/ and pdfs/)
├── frontend/               # Independent React + Vite + TypeScript app
│   └── src/
│       ├── components/
│       ├── context/
│       ├── layouts/
│       ├── pages/
│       ├── services/
│       ├── types/
│       └── utils/
└── docs/                   # API, DB schema, architecture & status docs
```

---

## 1. PostgreSQL Setup

Create two PostgreSQL databases (one for application data, one for isolated automated tests):

```sql
CREATE DATABASE nalinividyalaya_db;
CREATE DATABASE nalinividyalaya_db_test;
```

---

## 2. Backend Setup & Startup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `backend/.env` from `backend/.env.example` and set your PostgreSQL `DATABASE_URL` and a strong random `JWT_SECRET_KEY`.

### Run Database Migrations
```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

### Seed Demonstration Data (Idempotent)
```powershell
cd backend
.\.venv\Scripts\python.exe scripts\seed_data.py
```

### Create Initial Administrator (Interactive Prompt)
```powershell
cd backend
.\.venv\Scripts\python.exe scripts\create_admin.py --email admin@vnvambur.example.com --username admin --full-name "School Administrator"
```

### Start Backend Server
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe main:app --reload --host 0.0.0.0 --port 8000
```

- **Swagger UI**: `http://localhost:8000/docs`
- **Health Check**: `http://localhost:8000/health`

### Run Backend Integration Tests (Uses `nalinividyalaya_db_test`)
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

---

## 3. Frontend Setup & Startup

```powershell
cd frontend
npm install
```

Copy `frontend/.env.example` to `frontend/.env` and verify:
```env
VITE_API_BASE_URL=http://localhost:8000
```

### Start Frontend Server
```powershell
cd frontend
npm run dev
```

- **Public School Website**: `http://localhost:5173`
- **Public Digital Notice Board**: `http://localhost:5173/notices`
- **Administrator Login**: `http://localhost:5173/admin/login`

---

## Documentation

- [API Documentation](docs/API_DOCUMENTATION.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [Project Architecture](docs/PROJECT_ARCHITECTURE.md)
- [Development Status](docs/DEVELOPMENT_STATUS.md)
