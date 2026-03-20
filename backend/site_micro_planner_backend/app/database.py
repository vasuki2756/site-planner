from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from app.config import settings
from app.models.task import Task
from app.models.feedback import Feedback
from app.models.rl_weights import RLWeights, RLWeightHistory
from app.models.user import User
from app.models.plan import Plan
from app.models.base import Base

SQLALCHEMY_DATABASE_URL = settings.database_url
FALLBACK_SQLITE_URL = "sqlite:///./site_micro_planner.db"

# Create engine with appropriate settings for SQLite or PostgreSQL
if "postgresql" in SQLALCHEMY_DATABASE_URL:
    # PostgreSQL configuration
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        pool_pre_ping=True,  # Test connections before using
        connect_args={"sslmode": "require", "connect_timeout": 5}
    )

    # Fallback to local SQLite if PostgreSQL is unreachable from current network
    try:
        with engine.connect():
            pass
    except Exception:
        engine = create_engine(
            FALLBACK_SQLITE_URL,
            connect_args={"check_same_thread": False}
        )
else:
    # SQLite configuration
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create all tables
Base.metadata.create_all(bind=engine)


def _ensure_sqlite_users_schema_compatibility():
    """Backfill missing columns in legacy SQLite users table."""
    if "sqlite" not in str(engine.url):
        return

    try:
        with engine.begin() as conn:
            users_table = conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            ).fetchone()
            if not users_table:
                return

            table_info = conn.execute(text("PRAGMA table_info(users)")).fetchall()
            existing_columns = {row[1] for row in table_info}
            had_password_hash = "password_hash" in existing_columns
            had_hashed_password = "hashed_password" in existing_columns

            alter_statements = []
            if "password_hash" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN password_hash VARCHAR")
            if "hashed_password" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN hashed_password VARCHAR")
            if "firebase_uid" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN firebase_uid VARCHAR")
            if "display_name" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN display_name VARCHAR")
            if "role" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN role VARCHAR DEFAULT 'planner'")
            if "is_active" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT 1")
            if "created_at" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN created_at DATETIME")
            if "last_login" not in existing_columns:
                alter_statements.append("ALTER TABLE users ADD COLUMN last_login DATETIME")

            for statement in alter_statements:
                conn.execute(text(statement))

            if had_password_hash and "hashed_password" not in existing_columns:
                conn.execute(
                    text("UPDATE users SET hashed_password = password_hash WHERE hashed_password IS NULL")
                )
            if had_hashed_password and "password_hash" not in existing_columns:
                conn.execute(
                    text("UPDATE users SET password_hash = hashed_password WHERE password_hash IS NULL")
                )
            conn.execute(
                text("UPDATE users SET password_hash = hashed_password WHERE (password_hash IS NULL OR password_hash = '') AND hashed_password IS NOT NULL")
            )
            conn.execute(
                text("UPDATE users SET hashed_password = password_hash WHERE (hashed_password IS NULL OR hashed_password = '') AND password_hash IS NOT NULL")
            )
    except SQLAlchemyError:
        pass


_ensure_sqlite_users_schema_compatibility()


def get_db():
    """Database session dependency for FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()