from typing import Dict, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.rl_weights import RLWeights, RLWeightHistory


REASON_WEIGHT_MAP = {
    "manpower": "manpower_penalty",
    "weather": "weather_penalty",
    "material_shortage": "risk_weight",
    "equipment_breakdown": "risk_weight",
    "permit_delay": "risk_weight",
    "quality_rework": "risk_weight",
    "safety_incident": "risk_weight",
    "access_restriction": "risk_weight",
    "utility_conflict": "risk_weight",
    "design_change": "risk_weight",
    "inspection_hold": "risk_weight",
    "logistics_delay": "risk_weight",
    "subcontractor_delay": "risk_weight",
    "client_change": "risk_weight",
}


def get_rl_weights(user_id: int) -> Dict[str, float]:
    """Retrieve RL weights from the database for a specific user."""
    db = SessionLocal()
    try:
        weights = db.query(RLWeights).filter(RLWeights.user_id == user_id).first()
        if weights:
            return {
                "general_weight": weights.general_weight or 0.0,
                "manpower_penalty": weights.manpower_penalty or 0.0,
                "weather_penalty": weights.weather_penalty or 0.0,
                "risk_weight": weights.risk_weight or 0.0,
            }
        return {"general_weight": 0.0, "manpower_penalty": 0.0, "weather_penalty": 0.0, "risk_weight": 0.0}
    finally:
        db.close()


def get_rl_weight_history(user_id: int) -> List[Dict]:
    """Retrieve RL weight history for analytics for a specific user."""
    db = SessionLocal()
    try:
        rows = db.query(RLWeightHistory).filter(RLWeightHistory.user_id == user_id).order_by(RLWeightHistory.epoch.asc()).all()
        return [
            {
                "epoch": r.epoch,
                "general_weight": r.general_weight,
                "manpower_penalty": r.manpower_penalty,
                "weather_penalty": r.weather_penalty,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    finally:
        db.close()


def _save_weight_snapshot(user_id: int):
    """Save a snapshot of current weights to history for a specific user."""
    weights = get_rl_weights(user_id)
    db = SessionLocal()
    try:
        # Get next epoch number for this user
        max_epoch = db.query(RLWeightHistory).filter(RLWeightHistory.user_id == user_id).count()
        epoch = max_epoch + 1
        
        history = RLWeightHistory(
            user_id=user_id,
            epoch=epoch,
            general_weight=weights.get("general_weight", 0.0),
            manpower_penalty=weights.get("manpower_penalty", 0.0),
            weather_penalty=weights.get("weather_penalty", 0.0),
            created_at=datetime.now(timezone.utc),
        )
        db.add(history)
        db.commit()
    finally:
        db.close()


def _get_or_create_weights(db: Session, user_id: int) -> RLWeights:
    """Get or create RL weights for a user."""
    weights = db.query(RLWeights).filter(RLWeights.user_id == user_id).first()
    if not weights:
        weights = RLWeights(
            user_id=user_id,
            general_weight=0.0,
            weather_penalty=0.0,
            manpower_penalty=0.0,
            risk_weight=0.0,
        )
        db.add(weights)
        db.commit()
        db.refresh(weights)
    return weights


def update_rl_weight(user_id: int, weight_name: str, reward: float, alpha: float = 0.1):
    """Update a specific RL weight based on the reward for a specific user."""
    db = SessionLocal()
    try:
        weights = _get_or_create_weights(db, user_id)
        
        # Get current value
        current_weight = getattr(weights, weight_name, 0.0) or 0.0
        
        # Update the weight using the RL formula: w = w + alpha * reward
        new_weight = current_weight + alpha * reward
        setattr(weights, weight_name, new_weight)
        weights.updated_at = datetime.now(timezone.utc)
        
        db.commit()
    finally:
        db.close()


def update_weights_based_on_reason(user_id: int, reason: str):
    """Update specific penalties based on the reason for a specific user."""
    if reason.lower().startswith("other:"):
        update_rl_weight(user_id, "risk_weight", reward=-0.5)
        return

    weight_name = REASON_WEIGHT_MAP.get(reason)
    if weight_name:
        update_rl_weight(user_id, weight_name, reward=-1)


def feedback_loop(user_id: int, task_status: str, reason: Optional[str] = None) -> Dict[str, float]:
    """Feedback loop to update RL weights based on task status and reason for a specific user."""
    if task_status == "completed":
        reward = 1
    elif task_status == "delayed":
        reward = -0.5
    elif task_status == "cancelled":
        reward = -1
    else:
        raise ValueError("Invalid task status")

    # Update the general RL weight for this user
    update_rl_weight(user_id, "general_weight", reward)

    # Update specific penalties if a reason is provided
    if reason:
        update_weights_based_on_reason(user_id, reason)

    # Save snapshot of weights after update
    _save_weight_snapshot(user_id)

    # Return the updated weights for this user
    return get_rl_weights(user_id)