from fastapi import APIRouter, UploadFile, HTTPException, Depends
import pandas as pd
from io import StringIO
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.task import Task
from app.auth import get_current_user_id
from app.services.firebase_storage import FirebaseStorageService

router = APIRouter()


@router.post("/upload-tasks/")
async def upload_tasks(
    file: UploadFile,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Upload tasks for the authenticated planner."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload a CSV file.")

    try:
        file_bytes = await file.read()
        df = pd.read_csv(StringIO(file_bytes.decode("utf-8")))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading CSV file: {str(e)}")

    # Validate required columns (flexible - supports both old and new format)
    required = ["task_id", "task_name", "zone", "trade", "duration_hours"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {', '.join(missing)}")

    if df["task_id"].duplicated().any():
        raise HTTPException(status_code=400, detail="Duplicate task_id found in the CSV file.")

    # Clear existing tasks for THIS USER only (not all users)
    db.query(Task).filter(Task.user_id == user_id).delete()

    tasks = []
    for _, row in df.iterrows():
        # Handle weather_sensitive column (could be Yes/No, True/False, 1/0)
        ws = row.get("weather_sensitive", False)
        if isinstance(ws, str):
            ws = ws.strip().lower() in ('yes', 'true', '1')

        task = Task(
            user_id=user_id,
            task_id=str(row["task_id"]),
            task_name=str(row["task_name"]),
            zone=str(row["zone"]),
            trade=str(row["trade"]),
            duration_hours=float(row["duration_hours"]),
            priority_score=float(row.get("priority_score", 0.5)),
            weather_sensitive=bool(ws),
            dependency=str(row.get("dependency", "")),
            risk_level=str(row.get("risk_level", "Low")),
            manpower_required=int(row.get("manpower_required", 1)),
        )
        tasks.append(task)

    db.add_all(tasks)
    db.commit()

    cloud_backup_path = FirebaseStorageService.upload_csv_backup(
        user_id=user_id,
        file_bytes=file_bytes,
        original_filename=file.filename,
    )

    return {
        "message": "Tasks uploaded successfully.",
        "total_tasks": len(tasks),
        "user_id": user_id,
        "cloud_backup_path": cloud_backup_path,
    }


@router.get("/tasks/")
async def get_tasks(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Get all tasks for the authenticated planner."""
    tasks = db.query(Task).filter(Task.user_id == user_id).all()
    return {
        "tasks": [
            {
                "task_id": t.task_id,
                "task_name": t.task_name,
                "zone": t.zone,
                "trade": t.trade,
                "duration_hours": t.duration_hours,
                "priority_score": t.priority_score,
                "weather_sensitive": t.weather_sensitive,
                "dependency": t.dependency,
                "risk_level": t.risk_level,
                "manpower_required": t.manpower_required,
            }
            for t in tasks
        ],
        "total": len(tasks)
    }