from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.routes import upload_tasks, generate_plan, submit_feedback
from app.services.weather_service import WeatherService
from app.auth import (
    get_current_user_id, get_optional_user_id, get_current_user, get_db,
    UserRegister, UserLogin, Token, register_user, authenticate_user,
    create_access_token
)
from app.models.user import User
from sqlalchemy.orm import Session
from datetime import datetime, timezone

app = FastAPI(
    title="Site Micro Planner API",
    description="AI-powered construction micro-planning system with multi-user support",
    version="2.0.0"
)

# CORS configuration - allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload_tasks.router, prefix="/api")
app.include_router(generate_plan.router, prefix="/api")
app.include_router(submit_feedback.router, prefix="/api")


@app.get("/")
def read_root():
    return {"message": "Welcome to the Site Micro Planner Backend!", "version": "2.0.0"}


# ============= AUTH ROUTES =============

@app.post("/api/auth/firebase-sync")
def firebase_sync(
    sync_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Sync Firebase user to database.
    Called by frontend after Firebase authentication.
    """
    from app.auth import sync_firebase_user
    
    uid = sync_data.get("uid")
    email = sync_data.get("email")
    display_name = sync_data.get("displayName")
    
    if not uid or not email:
        raise HTTPException(
            status_code=400,
            detail="Missing uid or email for Firebase sync"
        )
    
    user = sync_firebase_user(db, uid, email, display_name)
    user.last_login = datetime.now(timezone.utc)
    db.commit()
    
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role
    }


@app.post("/api/auth/register", response_model=Token)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """Register a new planner."""
    user = register_user(db, user_data)
    access_token = create_access_token(data={"sub": str(user.id)})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role
        }
    }


@app.post("/api/auth/login", response_model=Token)
def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """Login with email and password."""
    user = authenticate_user(db, user_data.email, user_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )
    
    # Update last login
    user.last_login = datetime.now(timezone.utc)
    db.commit()
    
    access_token = create_access_token(data={"sub": str(user.id)})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role
        }
    }


@app.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    """Get current authenticated user info."""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "display_name": current_user.display_name,
        "role": current_user.role,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "last_login": current_user.last_login.isoformat() if current_user.last_login else None,
    }


# ============= EXISTING ROUTES =============


@app.get("/api/rl-weights")
def get_rl_weights(user_id: int = Depends(get_current_user_id)):
    """Retrieve current RL weights for the authenticated user."""
    from app.services.rl_engine import get_rl_weights as fetch_weights
    weights = fetch_weights(user_id)
    if not weights:
        return {"general_weight": 0.0, "manpower_penalty": 0.0, "weather_penalty": 0.0}
    return weights


@app.get("/api/weather/{location}")
def get_weather(location: str):
    """Fetch weather data for a given location."""
    return WeatherService.get_weather(location)


@app.get("/api/dashboard-stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """
    Aggregate stats for the dashboard (user-specific).
    Each planner sees only their own stats.
    """
    from app.models.task import Task
    from app.models.feedback import Feedback
    from app.models.plan import Plan
    from app.services.rl_engine import get_rl_weights as fetch_weights

    # Get user-specific counts
    task_count = db.query(Task).filter(Task.user_id == user_id).count()
    feedback_count = db.query(Feedback).filter(Feedback.user_id == user_id).count()
    plan_count = db.query(Plan).filter(Plan.user_id == user_id).count()
    
    completed = db.query(Feedback).filter(
        Feedback.user_id == user_id,
        Feedback.task_status == "completed"
    ).count()
    delayed = db.query(Feedback).filter(
        Feedback.user_id == user_id,
        Feedback.task_status == "delayed"
    ).count()
    cancelled = db.query(Feedback).filter(
        Feedback.user_id == user_id,
        Feedback.task_status == "cancelled"
    ).count()
    
    # Get recent plans
    recent_plans = db.query(Plan).filter(
        Plan.user_id == user_id
    ).order_by(Plan.created_at.desc()).limit(5).all()

    weights = fetch_weights(user_id)
    if not weights:
        weights = {"general_weight": 0.0, "manpower_penalty": 0.0, "weather_penalty": 0.0}

    return {
        "task_count": task_count,
        "feedback_count": feedback_count,
        "plan_count": plan_count,
        "completed": completed,
        "delayed": delayed,
        "cancelled": cancelled,
        "rl_weights": weights,
        "recent_plans": [
            {
                "id": p.id,
                "plan_name": p.plan_name,
                "total_tasks": p.total_tasks,
                "feasibility_score": p.feasibility_score,
                "status": p.status,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in recent_plans
        ],
        "user_id": user_id
    }


@app.get("/api/rl-weight-history/")
def get_rl_weight_history_route(user_id: int = Depends(get_current_user_id)):
    """Retrieve RL weight history for the authenticated user."""
    from app.services.rl_engine import get_rl_weight_history
    return get_rl_weight_history(user_id)