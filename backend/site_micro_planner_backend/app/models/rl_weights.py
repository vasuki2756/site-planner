from sqlalchemy import Column, Integer, Float, String, DateTime, Index
from datetime import datetime, timezone
from app.models.base import Base

class RLWeights(Base):
    """User-specific RL weights - each planning person has their own learning weights."""
    __tablename__ = "rl_weights"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)  # One set of weights per user
    general_weight = Column(Float, default=0.0)
    weather_penalty = Column(Float, default=0.0)
    manpower_penalty = Column(Float, default=0.0)
    risk_weight = Column(Float, default=0.0)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index('ix_rl_weights_user_unique', 'user_id', unique=True),
    )


class RLWeightHistory(Base):
    """History of RL weight changes for analytics - per user."""
    __tablename__ = "rl_weight_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    epoch = Column(Integer, nullable=False)
    general_weight = Column(Float, default=0.0)
    manpower_penalty = Column(Float, default=0.0)
    weather_penalty = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))