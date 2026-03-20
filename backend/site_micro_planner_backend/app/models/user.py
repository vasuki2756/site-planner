from sqlalchemy import Column, Integer, String, DateTime, Boolean
from datetime import datetime, timezone
from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=True)  # Legacy column kept for backward compatibility
    hashed_password = Column(String, nullable=True)  # Nullable for Firebase users
    firebase_uid = Column(String, nullable=True, unique=True, index=True)  # Firebase UID for OAuth users
    display_name = Column(String, nullable=True)
    role = Column(String, default="planner")  # planner, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = Column(DateTime, nullable=True)
