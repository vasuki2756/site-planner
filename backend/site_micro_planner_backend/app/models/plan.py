from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON
from datetime import datetime, timezone
from app.models.base import Base


class Plan(Base):
    __tablename__ = "plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)  # Links plan to planner
    plan_name = Column(String, nullable=True)
    location = Column(String, nullable=False)
    manpower_availability = Column(Integer, nullable=False)
    
    # Plan data stored as JSON
    selected_tasks = Column(JSON, nullable=False)
    risk_alerts = Column(JSON, nullable=True)
    pm_summary = Column(Text, nullable=True)
    
    # Weather data at time of generation
    weather_data = Column(JSON, nullable=True)
    rl_weights_used = Column(JSON, nullable=True)
    
    # Feasibility metrics
    total_tasks = Column(Integer, default=0)
    total_manpower_used = Column(Integer, default=0)
    total_duration_hours = Column(Float, default=0.0)
    feasibility_score = Column(Float, default=1.0)  # 0-1 score
    feasibility_warnings = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    plan_date = Column(DateTime, nullable=True)  # The date this plan is for
    
    # Status
    status = Column(String, default="draft")  # draft, active, completed, archived
