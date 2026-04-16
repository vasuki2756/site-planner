from typing import Dict, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.rl_weights import RLWeights, RLWeightHistory

GLOBAL_RL_SCOPE_USER_ID = 0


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
    """Retrieve globally shared RL weights (same values for all users)."""
    _ = user_id
    db = SessionLocal()
    try:
        weights = db.query(RLWeights).filter(RLWeights.user_id == GLOBAL_RL_SCOPE_USER_ID).first()
        if not weights:
            # Backward compatibility: adopt latest existing weights row after switching to global mode.
            weights = db.query(RLWeights).order_by(RLWeights.updated_at.desc(), RLWeights.id.desc()).first()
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
    """Retrieve globally shared RL weight history for analytics."""
    _ = user_id
    db = SessionLocal()
    try:
        rows = db.query(RLWeightHistory).filter(RLWeightHistory.user_id == GLOBAL_RL_SCOPE_USER_ID).order_by(RLWeightHistory.epoch.asc()).all()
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
    """Save a snapshot of globally shared weights to history."""
    _ = user_id
    weights = get_rl_weights(GLOBAL_RL_SCOPE_USER_ID)
    db = SessionLocal()
    try:
        # Get next epoch number for the global RL scope
        max_epoch = db.query(RLWeightHistory).filter(RLWeightHistory.user_id == GLOBAL_RL_SCOPE_USER_ID).count()
        epoch = max_epoch + 1
        
        history = RLWeightHistory(
            user_id=GLOBAL_RL_SCOPE_USER_ID,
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
    """Get or create globally shared RL weights."""
    _ = user_id
    weights = db.query(RLWeights).filter(RLWeights.user_id == GLOBAL_RL_SCOPE_USER_ID).first()
    if not weights:
        seed = db.query(RLWeights).order_by(RLWeights.updated_at.desc(), RLWeights.id.desc()).first()
        weights = RLWeights(
            user_id=GLOBAL_RL_SCOPE_USER_ID,
            general_weight=(seed.general_weight if seed else 0.0) or 0.0,
            weather_penalty=(seed.weather_penalty if seed else 0.0) or 0.0,
            manpower_penalty=(seed.manpower_penalty if seed else 0.0) or 0.0,
            risk_weight=(seed.risk_weight if seed else 0.0) or 0.0,
        )
        db.add(weights)
        db.commit()
        db.refresh(weights)
    return weights


def update_rl_weight(user_id: int, weight_name: str, reward: float, alpha: float = 0.1):
    """Update a specific globally shared RL weight based on reward."""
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
    """Update globally shared penalties based on the reason."""
    if reason.lower().startswith("other:"):
        update_rl_weight(user_id, "risk_weight", reward=-0.5)
        return

    weight_name = REASON_WEIGHT_MAP.get(reason)
    if weight_name:
        update_rl_weight(user_id, weight_name, reward=-1)


def feedback_loop(user_id: int, task_status: str, reason: Optional[str] = None) -> Dict[str, float]:
    """Update globally shared RL weights based on task status and reason."""
    if task_status == "completed":
        reward = 1
    elif task_status == "delayed":
        reward = -0.5
    elif task_status == "cancelled":
        reward = -1
    else:
        raise ValueError("Invalid task status")
    update_rl_weight(user_id, "general_weight", reward)

    if reason:
        update_weights_based_on_reason(user_id, reason)

    _save_weight_snapshot(user_id)

    return get_rl_weights(GLOBAL_RL_SCOPE_USER_ID)