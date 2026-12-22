# SoonaPaana AI

An authenticated, budget-aware full-stack travel planning & assistance platform built with **React + Vite + Tailwind CSS** and **FastAPI + SQLite + JWT + Gemini AI**.

## Setup & Run Commands

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend
```powershell
cd frontend
npm run dev
```
App URL: `http://127.0.0.1:5173`

### 3. Demo Login Credentials
- **Email:** `demo@travelmate.ai`
- **Password:** `Demo@1234`
(Or click **Fill Demo** on `/login`, or register a brand-new account at `/register`.)

### 4. Where to Configure API Keys
Copy `.env.example` to `backend/.env` and `frontend/.env`:
- `GEMINI_API_KEY`, `GEMINI_MODEL` → `backend/.env`
- `OPENWEATHER_API_KEY` → `backend/.env`
- `GOOGLE_MAPS_SERVER_API_KEY` → `backend/.env` (enable Places API New & Routes API)
- `VITE_GOOGLE_MAPS_BROWSER_KEY` → `frontend/.env` (restrict by HTTP referrer `http://127.0.0.1:5173/*` & Maps JavaScript API)
- `JWT_SECRET_KEY`, `DATABASE_URL`, `FIREBASE_CREDENTIALS_PATH` → `backend/.env`

### 5. Automated Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v tests/test_travelmate_v3.py
```
