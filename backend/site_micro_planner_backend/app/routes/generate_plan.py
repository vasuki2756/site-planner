from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.auth import get_current_user_id
from app.database import get_db
from app.models.task import Task
from app.models.plan import Plan

router = APIRouter()

FEASIBILITY_THRESHOLD = 0.6


class GeneratePlanRequest(BaseModel):
    location: str
    manpower_availability: int
    plan_name: Optional[str] = None


class FeasibilityResult:
    """Helper class to check plan feasibility."""
    
    def __init__(self, tasks: List[Dict], manpower_availability: int, weather: Dict, disruption_factors: Optional[List[str]] = None):
        self.tasks = tasks
        self.manpower_availability = manpower_availability
        self.weather = weather
        self.disruption_factors = disruption_factors or []
        self.warnings = []
        self.score = 1.0
    
    def check_feasibility(self) -> Dict[str, Any]:
        """Run all feasibility checks and return results."""
        self._check_manpower()
        self._check_total_hours()
        self._check_weather_risk()
        self._check_dependencies()
        self._check_dependency_order()
        self._check_phase_order()
        self._check_high_risk_concentration()
        self._check_disruption_factors()
        
        return {
            "is_feasible": self.score >= 0.5,
            "feasibility_score": round(self.score, 2),
            "warnings": self.warnings
        }
    
    def _check_manpower(self):
        """Check if total manpower required exceeds availability."""
        total_required = sum(t.get("manpower_required", 1) for t in self.tasks)
        if total_required > self.manpower_availability:
            self.warnings.append(
                f"⚠️ Total manpower required ({total_required}) exceeds availability ({self.manpower_availability})"
            )
            self.score -= 0.3
        elif total_required > self.manpower_availability * 0.9:
            self.warnings.append(
                f"⚠️ Manpower utilization is very high ({total_required}/{self.manpower_availability})"
            )
            self.score -= 0.1
    
    def _check_total_hours(self):
        """Check if total task hours are realistic for a single day."""
        total_hours = sum(t.get("duration_hours", 0) for t in self.tasks)
        max_parallel_workers = self.manpower_availability
        # Assuming 8-hour workday with some parallel work possible
        effective_hours = 8 * max_parallel_workers * 0.7  # 70% efficiency factor
        
        if total_hours > effective_hours:
            self.warnings.append(
                f"⚠️ Total task hours ({total_hours:.1f}h) may not be completable in one day"
            )
            self.score -= 0.2
    
    def _check_weather_risk(self):
        """Check weather impact on sensitive tasks."""
        rain_prob = self.weather.get("rain_probability", 0)
        if rain_prob > 70:
            weather_sensitive = [t for t in self.tasks if t.get("weather_sensitive")]
            if weather_sensitive:
                self.warnings.append(
                    f"🌧️ High rain probability ({rain_prob}%) - {len(weather_sensitive)} weather-sensitive tasks at risk"
                )
                self.score -= 0.15
    
    def _check_dependencies(self):
        """Check for unmet dependencies and suggest resolutions."""
        task_ids = {str(t.get("task_id")) for t in self.tasks}
        for task in self.tasks:
            deps = task.get("dependency_ids") or []
            if not deps:
                dep = str(task.get("dependency", "") or "").strip()
                if dep and dep.lower() not in ("none", "", "nan"):
                    deps = [dep]

            for dep in deps:
                dep_norm = str(dep).strip()
                if dep_norm and dep_norm not in task_ids:
                    self.warnings.append(
                        f"🔗 Task '{task.get('task_name')}' depends on '{dep_norm}' which is not in this plan. Consider adding the dependency or adjusting the task."
                    )
                    self.score -= 0.1

    def _check_dependency_order(self):
        """Ensure dependent tasks are not scheduled before prerequisites."""
        index_by_task_id = {str(t.get("task_id")): i for i, t in enumerate(self.tasks)}
        for i, task in enumerate(self.tasks):
            deps = task.get("scheduled_after") or task.get("dependency_ids") or []
            if not deps:
                dep = str(task.get("dependency", "") or "").strip()
                if dep and dep.lower() not in ("none", "", "nan"):
                    deps = [dep]

            for dep in deps:
                dep_norm = str(dep).strip()
                dep_index = index_by_task_id.get(dep_norm)
                if dep_index is not None and dep_index > i:
                    self.warnings.append(
                        f"⛔ Ordering violation: Task '{task.get('task_name')}' is scheduled before prerequisite '{dep_norm}'."
                    )
                    self.score -= 0.12

    def _check_phase_order(self):
        """Validate that phase sequencing is not inverted for dependencies."""
        task_map = {str(t.get("task_id")): t for t in self.tasks}
        for task in self.tasks:
            task_phase = int(task.get("phase_rank", 3) or 3)
            deps = task.get("scheduled_after") or task.get("dependency_ids") or []
            for dep in deps:
                dep_task = task_map.get(str(dep).strip())
                if not dep_task:
                    continue
                dep_phase = int(dep_task.get("phase_rank", 3) or 3)
                if dep_phase > task_phase:
                    self.warnings.append(
                        f"📐 Phase mismatch: '{task.get('task_name')}' (phase {task_phase}) depends on later-phase task '{dep_task.get('task_name')}' (phase {dep_phase})."
                    )
                    self.score -= 0.08
    
    def _check_high_risk_concentration(self):
        """Check if too many high-risk tasks are scheduled and suggest alternatives."""
        high_risk = [
            t for t in self.tasks
            if str(t.get("risk_level") or t.get("risk_label") or "").lower() == "high"
        ]
        if len(high_risk) > len(self.tasks) * 0.3:
            self.warnings.append(
                f"⚠️ High concentration of risky tasks ({len(high_risk)}/{len(self.tasks)}). Consider rescheduling some high-risk tasks."
            )
            self.score -= 0.1
            # Suggest alternative scheduling for high-risk tasks
            for task in high_risk:
                task["suggested_action"] = "Reschedule to a less risky time or split into smaller tasks."

    def _check_disruption_factors(self):
        """Apply penalties for additional LLM-inferred disruption factors."""
        if not self.disruption_factors:
            return

        factor_penalties = {
            "material_shortage": 0.08,
            "equipment_breakdown": 0.08,
            "permit_delay": 0.07,
            "quality_rework": 0.09,
            "safety_incident": 0.1,
            "access_restriction": 0.07,
            "utility_conflict": 0.06,
            "design_change": 0.08,
            "inspection_hold": 0.06,
            "logistics_delay": 0.06,
            "subcontractor_delay": 0.07,
            "client_change": 0.08,
        }

        for factor in self.disruption_factors:
            penalty = factor_penalties.get(factor, 0.05)
            self.score -= penalty
            self.warnings.append(f"⚠️ Additional disruption risk detected: {factor.replace('_', ' ')}")

    def _filter_tasks_within_day(self):
        """Filter tasks to ensure only those that can be completed within the day are included."""
        total_hours = 0
        max_parallel_workers = self.manpower_availability
        effective_hours = 8 * max_parallel_workers * 0.7  # 70% efficiency factor

        feasible_tasks = []
        for task in sorted(self.tasks, key=lambda t: t.get("priority_score", 0), reverse=True):
            task_hours = task.get("duration_hours", 0)
            if total_hours + task_hours <= effective_hours:
                feasible_tasks.append(task)
                total_hours += task_hours
            else:
                break

        self.tasks = feasible_tasks


@router.post("/generate-plan/")
async def generate_plan(
    request: GeneratePlanRequest,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """
    Generate a next-day task plan for the authenticated planner.
    
    Pipeline:
    1. Fetch tasks from database (user-specific)
    2. Fetch weather for location
    3. Compute risk scores
    4. Load RL weights
    5. Run LLM planner agent
    6. Check feasibility
    7. Save plan to database
    """
    try:
        # Step 1: Fetch tasks for THIS USER only
        tasks_db = db.query(Task).filter(Task.user_id == user_id).all()

        if not tasks_db:
            raise HTTPException(
                status_code=400,
                detail="No tasks found. Please upload your tasks first."
            )

        task_list = []
        for t in tasks_db:
            task_list.append({
                "task_id": t.task_id,
                "task_name": t.task_name,
                "zone": t.zone,
                "trade": t.trade,
                "duration_hours": t.duration_hours,
                "priority_score": t.priority_score,
                "weather_sensitive": t.weather_sensitive,
                "risk_level": t.risk_level,
                "manpower_required": t.manpower_required,
                "dependency": t.dependency,
            })

        # Step 2: Fetch weather
        from app.services.weather_service import WeatherService
        weather = WeatherService.get_weather(request.location)

        # Step 3: Get RL weights for this user
        from app.services.rl_engine import get_rl_weights
        rl_weights = get_rl_weights(user_id)
        if not rl_weights:
            rl_weights = {"general_weight": 0.0, "manpower_penalty": 0.0, "weather_penalty": 0.0}

        # Step 4: Run planner agent (includes risk computation)
        from app.agents.planner_agent import PlannerAgent
        agent = PlannerAgent(temperature=0.2)
        result = agent.generate_plan(
            task_list=task_list,
            weather=weather,
            rl_weights=rl_weights,
            manpower_availability=request.manpower_availability,
        )
        disruption_factors = result.get("disruption_factors", [])

        # Step 5: Extract selected tasks and apply final feasibility checks
        selected_tasks = result.get("selected_tasks", [])

        if not selected_tasks:
            raise HTTPException(
                status_code=400,
                detail="No tasks selected by planner. Try uploading richer tasks or adjusting manpower."
            )
        
        # Double-check total hours fit within a day
        total_hours = sum(t.get("duration_hours", 0) for t in selected_tasks)
        max_hours_per_day = 8 * request.manpower_availability * 0.7
        
        if total_hours > max_hours_per_day:
            # If still over, filter to ensure we stay within the day
            filtered_tasks = []
            current_hours = 0
            for task in sorted(selected_tasks, key=lambda t: t.get("priority_score", 0), reverse=True):
                if current_hours + task.get("duration_hours", 0) <= max_hours_per_day:
                    filtered_tasks.append(task)
                    current_hours += task.get("duration_hours", 0)
            selected_tasks = filtered_tasks

        # Step 6: Check feasibility and trim aggressively until threshold is met
        risk_rank = {"Low": 0, "Medium": 1, "High": 2}

        def evaluate_plan(tasks_to_check: List[Dict[str, Any]]) -> Dict[str, Any]:
            checker = FeasibilityResult(
                tasks=tasks_to_check,
                manpower_availability=request.manpower_availability,
                weather=weather,
                disruption_factors=disruption_factors,
            )
            return checker.check_feasibility()

        feasibility = evaluate_plan(selected_tasks)

        while feasibility["feasibility_score"] < FEASIBILITY_THRESHOLD and len(selected_tasks) > 1:
            task_to_remove = sorted(
                selected_tasks,
                key=lambda t: (
                    t.get("priority_score", 0),
                    -risk_rank.get(str(t.get("risk_level", "Low")), 0),
                    -float(t.get("duration_hours", 0) or 0),
                    -int(t.get("manpower_required", 1) or 1),
                )
            )[0]

            selected_tasks = [
                t for t in selected_tasks
                if str(t.get("task_id")) != str(task_to_remove.get("task_id"))
            ]
            feasibility = evaluate_plan(selected_tasks)

        result["selected_tasks"] = selected_tasks

        if feasibility["feasibility_score"] < FEASIBILITY_THRESHOLD:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": f"Generated plan is not feasible enough to save (score: {feasibility['feasibility_score']}, required: {FEASIBILITY_THRESHOLD}).",
                    "feasibility": feasibility,
                    "tasks_selected": len(selected_tasks),
                }
            )

        # Step 7: Save plan to database
        total_manpower = sum(t.get("manpower_required", 1) for t in selected_tasks)
        total_hours = sum(t.get("duration_hours", 0) for t in selected_tasks)
        
        plan = Plan(
            user_id=user_id,
            plan_name=request.plan_name or f"Plan {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            location=request.location,
            manpower_availability=request.manpower_availability,
            selected_tasks=selected_tasks,
            risk_alerts=result.get("risk_alerts", []),
            pm_summary=result.get("pm_summary", ""),
            weather_data=weather,
            rl_weights_used=rl_weights,
            total_tasks=len(selected_tasks),
            total_manpower_used=total_manpower,
            total_duration_hours=total_hours,
            feasibility_score=feasibility["feasibility_score"],
            feasibility_warnings=feasibility["warnings"],
            plan_date=datetime.now(timezone.utc) + timedelta(days=1),
            status="draft"
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        plan_id = plan.id

        return {
            "plan_id": plan_id,
            "plan": result,
            "weather": weather,
            "rl_weights": rl_weights,
            "tasks_considered": len(task_list),
            "tasks_selected": len(selected_tasks),
            "feasibility": feasibility,
            "disruption_factors": disruption_factors,
            "user_id": user_id,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Plan generation failed: {str(e)}")


@router.get("/plans/")
async def get_user_plans(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Get all plans for the authenticated planner."""
    plans = db.query(Plan).filter(Plan.user_id == user_id).order_by(Plan.created_at.desc()).all()
    return {
        "plans": [
            {
                "id": p.id,
                "plan_name": p.plan_name,
                "location": p.location,
                "total_tasks": p.total_tasks,
                "feasibility_score": p.feasibility_score,
                "status": p.status,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "plan_date": p.plan_date.isoformat() if p.plan_date else None,
            }
            for p in plans
        ],
        "total": len(plans)
    }


@router.get("/plans/{plan_id}")
async def get_plan_detail(
    plan_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Get detailed plan by ID (must belong to authenticated user)."""
    plan = db.query(Plan).filter(Plan.id == plan_id, Plan.user_id == user_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    return {
        "id": plan.id,
        "plan_name": plan.plan_name,
        "location": plan.location,
        "manpower_availability": plan.manpower_availability,
        "selected_tasks": plan.selected_tasks,
        "risk_alerts": plan.risk_alerts,
        "pm_summary": plan.pm_summary,
        "weather_data": plan.weather_data,
        "rl_weights_used": plan.rl_weights_used,
        "total_tasks": plan.total_tasks,
        "total_manpower_used": plan.total_manpower_used,
        "total_duration_hours": plan.total_duration_hours,
        "feasibility_score": plan.feasibility_score,
        "feasibility_warnings": plan.feasibility_warnings,
        "status": plan.status,
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "plan_date": plan.plan_date.isoformat() if plan.plan_date else None,
    }


@router.patch("/plans/{plan_id}/status")
async def update_plan_status(
    plan_id: int,
    status: str,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    """Update plan status (draft, active, completed, archived)."""
    valid_statuses = ["draft", "active", "completed", "archived"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    plan = db.query(Plan).filter(Plan.id == plan_id, Plan.user_id == user_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    plan.status = status
    db.commit()
    
    return {"message": f"Plan status updated to {status}", "plan_id": plan_id}