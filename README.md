# SitePlanner — AI Construction Micro-Planning

SitePlanner is a full-stack mini project for construction day planning. It lets planners upload tasks, generate an AI-assisted next-day plan, track risk and feasibility, submit execution feedback, and continuously improve planning quality.

## Tech Stack

### Frontend
- React + TypeScript + Vite
- Tailwind CSS
- Axios
- Firebase Web SDK (Authentication)

### Backend
- FastAPI
- SQLAlchemy
- PostgreSQL (Neon)
- Firebase Admin (token verification)
- scikit-learn (delay risk model)
- Hugging Face Transformers (`distilgpt2`) for PM summaries and disruption hints

## Core Features

- CSV upload and validation for construction tasks
- AI plan generation using priority, risk, weather, manpower, and RL weights
- Feasibility scoring with strict threshold checks before save
- Dependency-aware task tracking (delayed/cancelled upstream impact)
- Rich delay reason capture including custom "Other" text
- Reinforcement-learning feedback loop to adapt planning behavior

## Project Structure

```text
mini-project/
├── README.md
├── FIREBASE_SETUP.md
└── backend/
    ├── site_micro_planing_frontend/
    │   ├── src/
    │   ├── package.json
    │   └── .env
    └── site_micro_planner_backend/
        ├── app/
        ├── sample_csv_uploads/
        ├── requirements.txt
        ├── firebase-key.json   (you add this locally)
        └── .env
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- npm
- Firebase project (Auth enabled)
- Neon PostgreSQL database (recommended)

## Fresh Clone Setup (Recommended Order)

### 1) Clone and enter the repository

```bash
git clone <your-repo-url>
cd mini-project
```

### 2) Configure backend environment

Create file: `backend/site_micro_planner_backend/.env`

```env
WEATHERAPI_KEY=your_weatherapi_key
HUGGINGFACE_API_KEY=your_huggingface_token
GOOGLE_APPLICATION_CREDENTIALS=./firebase-key.json
DATABASE_URL=postgresql://<user>:<password>@<host>/<db>?sslmode=require&channel_binding=require
FIREBASE_STORAGE_BUCKET=your_project.appspot.com
```

Then place your Firebase service account file at:

`backend/site_micro_planner_backend/firebase-key.json`

For Firebase setup details, see `FIREBASE_SETUP.md`.

### 3) Configure frontend environment

Create file: `backend/site_micro_planing_frontend/.env`

```env
VITE_FIREBASE_API_KEY=your_firebase_api_key
VITE_FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your_project_id
VITE_FIREBASE_STORAGE_BUCKET=your_project.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
VITE_FIREBASE_APP_ID=your_app_id
VITE_API_URL=http://localhost:8000/api
```

### 4) Install backend dependencies

Windows (PowerShell):

```powershell
cd backend/site_micro_planner_backend
python -m venv venv
venv\Scripts\Activate
pip install -r requirements.txt
```

macOS/Linux:

```bash
cd backend/site_micro_planner_backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 5) Install frontend dependencies

```bash
cd backend/site_micro_planing_frontend
npm install
```

## Run the Application

### Terminal 1 — Start backend

```bash
cd backend/site_micro_planner_backend
uvicorn app.main:app --reload
```

Backend URL: http://127.0.0.1:8000

### Terminal 2 — Start frontend

```bash
cd backend/site_micro_planing_frontend
npm run dev
```

Frontend URL: http://localhost:5173

## Verify It Works After Pull

1. Open the frontend and register/login
2. Upload a sample CSV from `backend/site_micro_planner_backend/sample_csv_uploads/`
3. Generate a plan with location + manpower
4. Confirm plan cards, feasibility score, and alerts are visible
5. Submit delayed/cancelled feedback and check dashboard updates

## CSV Format

Required columns:

- `task_id`
- `task_name`
- `zone`
- `trade`
- `duration_hours`

Optional columns:

- `priority_score`
- `weather_sensitive`
- `dependency`
- `risk_level`
- `manpower_required`

## Useful API Endpoints

Auth:
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/firebase-sync`
- `GET /api/auth/me`

Planning:
- `POST /api/upload-tasks/`
- `GET /api/tasks/`
- `POST /api/generate-plan/`
- `GET /api/plans/`

Feedback/analytics:
- `POST /api/submit-feedback/`
- `GET /api/feedback-history/`
- `GET /api/dashboard-stats`
- `GET /api/rl-weights`
- `GET /api/rl-weight-history/`

## Troubleshooting

### 1) 401 Unauthorized
- Re-login in frontend
- Confirm `VITE_API_URL=http://localhost:8000/api`
- Confirm backend is running

### 2) Risk model not found
- Ensure this file exists:
  - `backend/site_micro_planner_backend/app/models/models/risk_model.pkl`
- Restart backend after pulling latest changes

### 3) Plan save rejected
- Feasibility threshold is enforced
- Increase manpower or reduce/adjust heavy tasks in CSV

### 4) Firebase auth errors
- Check frontend Firebase env vars
- Check backend `firebase-key.json` and `GOOGLE_APPLICATION_CREDENTIALS`
- Ensure Email/Password sign-in is enabled in Firebase Auth

### 5) Neon unreachable from current network
- Backend can fall back to local SQLite in some environments
- Prefer Neon for consistent shared data across machines

## Git Safety Before Push

- Never commit `.env` files
- Never commit `firebase-key.json`
- This repository includes a root `.gitignore` to exclude secrets and local build artifacts


---
If you clone this project and follow the setup above, you should be able to run it end-to-end locally.