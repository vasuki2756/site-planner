# SitePlanner: Intelligent Construction Micro-Planning Platform

SitePlanner is an AI-assisted planning platform that helps construction teams create realistic next-day execution plans instead of overloaded task lists.

It combines predictive delay-risk scoring, rule-based feasibility checks, dependency-aware sequencing, and feedback-driven learning into one practical workflow.

## 1. Executive Summary

Construction projects often fail at day-level execution due to:

- unresolved task dependencies,
- zone conflicts,
- weather uncertainty,
- manpower limits,
- and over-commitment in daily planning.

SitePlanner solves this by converting raw task registers into a next-day plan that is both prioritized and feasible.

## 2. Business Objective

The project objective is to improve day-to-day execution reliability by giving site managers a decision-ready plan that answers:

- What should be executed tomorrow?
- What is risky and why?
- Which tasks should be deferred?
- Is the overall plan feasible before release?

## 3. Who Should Use This

- Project Managers
- Site Engineers
- Planning Engineers
- Construction Operations Teams
- Academic evaluators reviewing AI in construction scheduling

## 4. Problem Statement

Most planning systems focus on milestones or static priorities. They do not consistently enforce day-level feasibility under real constraints.

This creates business impact:

- low labor productivity,
- frequent resequencing,
- increased delay risk,
- and poor daily predictability.

## 5. Solution Overview

SitePlanner delivers an end-to-end planning cycle:

1. Upload tasks via CSV.
2. Validate and normalize task records.
3. Predict per-task delay risk using ML (with safe fallback heuristic).
4. Rank tasks with adaptive weighting.
5. Schedule tasks by dependency, zone occupancy, and manpower/time-slot limits.
6. Compute feasibility score and warnings.
7. Persist plan, alerts, and PM summary.
8. Learn from execution feedback and adjust weights over time.

## 6. Core Features

- Secure user authentication (JWT + Firebase sync).
- CSV-based task ingestion with required-column validation.
- Delay-risk scoring (model + fallback mode).
- Dependency-aware scheduling.
- Zone conflict prevention.
- Manpower and day-window fit checks.
- Feasibility scoring and threshold-based plan acceptance.
- Disruption-factor hints and manager summary text.
- Feedback loop for adaptive reinforcement-style weight updates.
- Dashboard analytics (tasks, plans, outcomes, RL weight trends).

## 7. Tools and Technologies Used

### Frontend

- React 19
- TypeScript
- Vite
- Tailwind CSS
- Axios
- React Router
- Recharts (charts/analytics)
- Framer Motion (UI motion)
- Firebase Web SDK (authentication)

### Backend

- FastAPI (REST APIs)
- SQLAlchemy (ORM)
- PostgreSQL / Neon (primary database)
- Pydantic (schema validation)
- Uvicorn (ASGI runtime)
- Pandas (CSV parsing)
- scikit-learn + joblib (risk model inference)
- Transformers pipeline with distilgpt2 (summary/disruption assistance)
- Firebase Admin SDK (token verification and storage backup)
- python-jose + bcrypt/passlib (security)

### Infrastructure and Developer Tools

- Python virtual environments
- npm for frontend package management
- Git/GitHub for version control and collaboration

## 8. Techniques and Methods Implemented

The project uses multiple complementary techniques:

1. Supervised risk prediction:
Uses a trained model to estimate delay probability per task.

2. Heuristic fallback strategy:
If the model is unavailable, heuristic scoring keeps the system operational.

3. Constraint-based scheduling:
Respects dependency order, manpower availability, and zone occupancy.

4. Time-slot planning:
Allocates work within an effective day window using slot-level capacity checks.

5. Feasibility scoring model:
Computes warnings and a score to decide if a plan can be safely released.

6. Adaptive feedback learning:
Updates global planning weights based on completed, delayed, and cancelled outcomes.

7. Risk communication:
Generates actionable alerts and PM-facing summaries.

## 9. High-Level Architecture

1. Frontend UI:
Login, upload, plan generation, analytics, and feedback.

2. API Layer:
Auth endpoints + planning/feedback routes in FastAPI.

3. Planning Engine:
Risk scoring, ranking, dependency graph handling, scheduling, feasibility checks.

4. Data Layer:
Tasks, plans, feedback, users, and RL weight history in PostgreSQL.

5. Cloud Services:
Firebase for auth validation and CSV backup.

## 10. Data Input Format

Required CSV columns:

- task_id
- task_name
- zone
- trade
- duration_hours

Optional columns:

- priority_score
- weather_sensitive
- dependency
- risk_level
- manpower_required

Sample files are available in backend/site_micro_planner_backend/sample_csv_uploads.

## 11. API Surface (Business-Critical Endpoints)

Authentication:

- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/firebase-sync
- GET /api/auth/me

Planning:

- POST /api/upload-tasks/
- GET /api/tasks/
- POST /api/generate-plan/
- GET /api/plans/

Feedback and analytics:

- POST /api/submit-feedback/
- GET /api/feedback-history/
- GET /api/dashboard-stats
- GET /api/rl-weights
- GET /api/rl-weight-history/

## 12. Setup and Run

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm
- Firebase project with Email/Password auth enabled
- PostgreSQL or Neon connection string

### Backend Environment

Create backend/site_micro_planner_backend/.env:

```env
WEATHERAPI_KEY=your_weatherapi_key
HUGGINGFACE_API_KEY=your_huggingface_token
GOOGLE_APPLICATION_CREDENTIALS=./firebase-key.json
DATABASE_URL=postgresql://user:password@host/db?sslmode=require&channel_binding=require
FIREBASE_STORAGE_BUCKET=your_project.appspot.com
```

Place firebase-key.json in backend/site_micro_planner_backend.

### Frontend Environment

Create backend/site_micro_planing_frontend/.env:

```env
VITE_FIREBASE_API_KEY=your_firebase_api_key
VITE_FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your_project_id
VITE_FIREBASE_STORAGE_BUCKET=your_project.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
VITE_FIREBASE_APP_ID=your_app_id
VITE_API_URL=http://localhost:8000/api
```

### Installation

```bash
# backend
cd backend/site_micro_planner_backend
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt

# frontend
cd ../site_micro_planing_frontend
npm install
```

### Run

```bash
# terminal 1
cd backend/site_micro_planner_backend
uvicorn app.main:app --reload

# terminal 2
cd backend/site_micro_planing_frontend
npm run dev
```

## 13. Typical User Workflow

1. Register or log in.
2. Upload task CSV.
3. Enter location and manpower.
4. Generate plan.
5. Review selected tasks, warnings, and feasibility score.
6. Execute at site.
7. Submit task outcome feedback.
8. Monitor analytics and weight evolution.

## 14. Expected Business Outcomes

- More realistic daily commitments.
- Fewer preventable execution conflicts.
- Better manpower utilization visibility.
- Faster manager decision-making with warnings and summaries.
- Continuous planning quality improvement from feedback cycles.

## 15. Security and Governance

- JWT-based protected APIs.
- User-isolated task/plan/feedback records in core routes.
- Firebase token verification support.
- Secrets managed through environment variables.
- Local secret files excluded via gitignore.

## 16. Limitations

- Quality depends on uploaded task data accuracy.
- Distilgpt2 summaries are assistive, not final authority.
- Prototype behavior should be validated on larger real-world programs.
- Weather and disruption signals are probabilistic, not deterministic.

## 17. Roadmap

- Multi-crew optimization and equipment calendar coupling.
- BIM-linked zone semantics.
- Stronger explainability for risk scores.
- Team-level collaboration and approval workflows.
- Enterprise reporting exports.

## 18. Repository Structure

```text
mini-project/
├── README.md
├── FIREBASE_SETUP.md
├── conference_paper.tex
└── backend/
    ├── site_micro_planing_frontend/
    │   ├── src/
    │   ├── public/
    │   └── package.json
    └── site_micro_planner_backend/
        ├── app/
        │   ├── routes/
        │   ├── services/
        │   ├── models/
        │   └── agents/
        ├── sample_csv_uploads/
        └── requirements.txt
```

## 19. For University and Industry Reviewers

If you are evaluating this project for adoption, focus on:

- feasibility score quality,
- consistency of conflict prevention,
- practical value of warnings,
- and measurable improvement after feedback loops.

This project is intentionally designed to be both deployable for small teams and extendable for enterprise-scale planning.