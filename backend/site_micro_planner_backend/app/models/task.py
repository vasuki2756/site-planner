from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from datetime import datetime, timezone
from app.models.base import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)  # Links task to planner
    task_id = Column(String, nullable=False)  # Unique per user
    task_name = Column(String, nullable=False)
    zone = Column(String, nullable=False)
    trade = Column(String, nullable=False)
    duration_hours = Column(Float, nullable=False)
    priority_score = Column(Float, default=0.5)
    weather_sensitive = Column(Boolean, default=False)
    dependency = Column(String, nullable=True)
    risk_level = Column(String, default='Low')
    manpower_required = Column(Integer, default=1)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))