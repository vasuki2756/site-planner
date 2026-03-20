"""
Database Reset Script

Run this script to reset the database and create all new tables with the updated schema.
This is needed after modifying the models to add user_id columns.

Usage:
    python reset_database.py
"""
import os
import sys

# Add the app directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DB_PATH = "site_micro_planner.db"
RL_DB_PATH = "rl_weights.db"


def reset():
    # Remove existing databases
    for db in [DB_PATH, RL_DB_PATH]:
        if os.path.exists(db):
            os.remove(db)
            print(f"Removed {db}")
        else:
            print(f"{db} not found (already clean)")

    # Import database module to recreate tables
    from app.database import Base, engine
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

    # Initialize RL weights DB
    from app.services.rl_engine import initialize_database
    initialize_database()
    print("RL weights database initialized!")

    print("\n✅ Database reset complete. You can now start the server.")


if __name__ == "__main__":
    reset()
