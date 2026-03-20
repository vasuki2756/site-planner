from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.auth import get_current_user_id
from app.database import get_db
from app.models.feedback import Feedback

router = APIRouter()

VALID_FEEDBACK_REASONS = (
    "manpower",
    "weather",
    "material_shortage",
    "equipment_breakdown",
    "permit_delay",
    "quality_rework",
    "safety_incident",
    "access_restriction",
    "utility_conflict",
    "design_change",
    "inspection_hold",
    "logistics_delay",
    "subcontractor_delay",
    "client_change",
)


class FeedbackRequest(BaseModel):
    task_id: str
    task_status: str  # "completed", "delayed", "cancelled"
    reason: Optional[str] = None  # "manpower", "weather", or None
    plan_id: Optional[int] = None  # Optionally link to a specific plan


@router.post("/submit-feedback/")
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Submit task feedback for the authenticated planner."""
    if request.task_status not in ("completed", "delayed", "cancelled"):
        raise HTTPException(
            status_code=400,
            detail="Invalid task_status. Must be 'completed', 'delayed', or 'cancelled'."
        )
    
    normalized_reason = request.reason.strip() if request.reason else None
    if normalized_reason:
        is_known_reason = normalized_reason in VALID_FEEDBACK_REASONS
        is_other_reason = normalized_reason.lower().startswith("other:") and len(normalized_reason.split(":", 1)[-1].strip()) >= 3
        if not is_known_reason and not is_other_reason:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid reason. Must be one of: {', '.join(VALID_FEEDBACK_REASONS)} or 'other: <your reason>'."
            )

    try:
        # Calculate reward
        reward_map = {"completed": 1.0, "delayed": -0.5, "cancelled": -1.0}
        reward = reward_map[request.task_status]

        # Save feedback to database (linked to user)
        feedback = Feedback(
            user_id=user_id,
            plan_id=request.plan_id,
            task_id=request.task_id,
            task_status=request.task_status,
            reason=normalized_reason,
            reward=reward,
            created_at=datetime.now(timezone.utc),
        )
        db.add(feedback)
        db.commit()

        # Update RL weights for this user
        from app.services.rl_engine import feedback_loop
        updated_weights = feedback_loop(
            user_id=user_id,
            task_status=request.task_status,
            reason=normalized_reason
        )
        
        return {
            "message": "Feedback submitted successfully. RL weights updated.",
            "task_id": request.task_id,
            "task_status": request.task_status,
            "reason": normalized_reason,
            "reward": reward,
            "updated_weights": updated_weights,
            "user_id": user_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feedback processing failed: {str(e)}")


@router.get("/feedback-history/")
async def get_feedback_history(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Retrieve feedback history for the authenticated planner."""
    records = db.query(Feedback).filter(
        Feedback.user_id == user_id
    ).order_by(Feedback.created_at.asc()).all()
    
    return [
        {
            "id": r.id,
            "task_id": r.task_id,
            "task_status": r.task_status,
            "reason": r.reason,
            "reward": r.reward,
            "plan_id": r.plan_id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]