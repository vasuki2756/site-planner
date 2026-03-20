from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime, timezone
from app.models.base import Base


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)  # Links feedback to planner
    plan_id = Column(Integer, nullable=True, index=True)  # Links to specific plan
    task_id = Column(String, index=True, nullable=False)
    task_status = Column(String, nullable=False)  # completed, delayed, cancelled
    reason = Column(String, nullable=True)          # manpower, weather, or null
    reward = Column(Float, nullable=False)           # +1.0, -0.5, -1.0
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))