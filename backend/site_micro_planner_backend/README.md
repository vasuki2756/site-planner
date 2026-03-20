# Site Micro Planner Backend

This is the backend for the Site Micro Planner, an AI-based construction micro-planning system. It is built using FastAPI and provides endpoints for uploading tasks, generating plans, and submitting feedback.

## Features
- Upload CSV files containing tasks
- Generate construction plans using AI
- Submit feedback to improve planning

## Requirements
- Python 3.10+

## Installation
1. Clone the repository.
2. Navigate to the `backend/site_micro_planner_backend` directory.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application
Start the FastAPI server:
```bash
uvicorn app.main:app --reload
```

## Project Structure
```
backend/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   │
│   ├── models/
│   │   ├── task.py
│   │   ├── feedback.py
│   │   └── rl_weights.py
│   │
│   ├── schemas/
│   │   ├── task_schema.py
│   │   ├── planning_schema.py
│   │   └── feedback_schema.py
│   │
│   ├── routes/
│   │   ├── upload_tasks.py
│   │   ├── generate_plan.py
│   │   └── submit_feedback.py
│   │
│   ├── services/
│   │   ├── weather_service.py
│   │   ├── csv_parser.py
│   │   ├── rl_engine.py
│   │   └── planning_service.py
│   │
│   ├── agents/
│   │   └── planner_agent.py
│
├── alembic/
├── requirements.txt
└── README.md
```

## License
MIT