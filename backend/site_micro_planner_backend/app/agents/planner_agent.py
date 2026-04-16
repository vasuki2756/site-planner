import json
import joblib
import math
import importlib
import os
import re
import pandas as pd
from collections import defaultdict
from typing import List, Dict, Any

# Load the logistic regression risk model at module startup
_base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_risk_model_candidates = [
    os.path.join(_base_dir, "models", "models", "risk_model.pkl"),
    os.path.join(_base_dir, "models", "risk_model.pkl"),
]

risk_model = None
_risk_model_path = _risk_model_candidates[0]
for candidate_path in _risk_model_candidates:
    if os.path.exists(candidate_path):
        _risk_model_path = candidate_path
        try:
            risk_model = joblib.load(_risk_model_path)
            print(f"Risk model loaded from {_risk_model_path}")
        except Exception as e:
            print(f"Error loading risk model: {e}. Using heuristic fallback.")
            risk_model = None
        break

if risk_model is None and not os.path.exists(_risk_model_path):
    print(
        f"Warning: Risk model file not found. Checked: {_risk_model_candidates}. "
        "Using heuristic fallback."
    )

# Lazy-load the LLM pipeline (only when first needed to avoid slow startup)
_llm_pipeline = None

ALLOWED_DISRUPTION_FACTORS = [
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
]

PHASE_KEYWORDS = [
    (1, "site_prep", ["site prep", "mobilization", "clearing", "excavation", "grading", "survey"]),
    (2, "foundation", ["foundation", "footing", "concrete", "formwork", "rebar", "piling", "slab"]),
    (3, "structure", ["structure", "framing", "steel", "masonry", "roof", "beam", "column"]),
    (4, "mep", ["electrical", "mechanical", "plumbing", "hvac", "utility", "wiring", "piping"]),
    (5, "finishing", ["finish", "finishing", "paint", "flooring", "fixtures", "testing", "handover"]),
]

DAY_WORK_HOURS = 8.0
TIME_SLOT_HOURS = 0.5


def _normalize_task_id(value: Any) -> str:
    return str(value).strip()


def _parse_dependencies(task: Dict[str, Any]) -> List[str]:
    raw = task.get("dependency")
    if raw is None:
        return []

    if isinstance(raw, list):
        values = [str(v).strip() for v in raw]
    else:
        text = str(raw).strip()
        if not text or text.lower() in {"none", "nan", "null", "n/a"}:
            return []
        values = [chunk.strip() for chunk in re.split(r"[,;|]", text)]

    deps = []
    for dep in values:
        if not dep:
            continue
        if dep.lower() in {"none", "nan", "null", "n/a"}:
            continue
        dep_norm = _normalize_task_id(dep)
        if dep_norm and dep_norm not in deps:
            deps.append(dep_norm)
    return deps


def _infer_phase(task: Dict[str, Any]) -> Dict[str, Any]:
    text = f"{task.get('task_name', '')} {task.get('trade', '')}".lower()
    for rank, label, keywords in PHASE_KEYWORDS:
        if any(k in text for k in keywords):
            return {"phase_rank": rank, "phase_label": label}
    return {"phase_rank": 3, "phase_label": "structure"}

def _get_llm():
    global _llm_pipeline
    if _llm_pipeline is None:
        try:
            transformers_module = importlib.import_module("transformers")
            hf_pipeline = transformers_module.pipeline
            _llm_pipeline = hf_pipeline(
                "text-generation",
                model="distilgpt2",
            )
            print("LLM pipeline loaded (distilgpt2)")
        except Exception as e:
            print(f"Warning: Could not load LLM pipeline: {e}")
    return _llm_pipeline


def compute_risk(task: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute the risk for a given task using the trained ML model.
    Falls back to heuristic scoring if the ML model is unavailable.

    Feature mapping (task fields → model features):
        duration_hours       → Task_Duration_Days
        manpower_required    → Labor_Required
        equipment_units      → Equipment_Units (default 0)
        material_cost        → Material_Cost_USD (default 5000)
        start_constraint     → Start_Constraint (default 0)
        risk_level           → Risk_Level (Low/Medium/High)
        resource_constraint  → Resource_Constraint_Score (default 0.2)
        site_constraint      → Site_Constraint_Score (default 0.2)
        dependency_count     → Dependency_Count (default 0)
    """
    if risk_model is not None:
        try:
            model_input = {
                "Task_Duration_Days": int(task.get("duration_hours", 5)),
                "Labor_Required": int(task.get("manpower_required", task.get("labor_required", 3))),
                "Equipment_Units": int(task.get("equipment_units", 0)),
                "Material_Cost_USD": float(task.get("material_cost", 5000.0)),
                "Start_Constraint": int(task.get("start_constraint", 0)),
                "Risk_Level": str(task.get("risk_level", "Low")),
                "Resource_Constraint_Score": float(task.get("resource_constraint_score", 0.2)),
                "Site_Constraint_Score": float(task.get("site_constraint_score", 0.2)),
                "Dependency_Count": int(task.get("dependency_count", 0)),
            }
            predicted_risk = float(risk_model.predict_proba(pd.DataFrame([model_input]))[0][1])
        except AttributeError:
            print("Risk model is not loaded. Falling back to heuristic risk calculation.")
            predicted_risk = _heuristic_risk(task)
        except Exception as e:
            print(f"Risk model prediction failed for {task.get('task_id')}: {e}. Using heuristic fallback.")
            predicted_risk = _heuristic_risk(task)
    else:
        predicted_risk = _heuristic_risk(task)

    if predicted_risk < 0.33:
        risk_label = "Low"
    elif predicted_risk < 0.66:
        risk_label = "Medium"
    else:
        risk_label = "High"

    task["predicted_delay_risk"] = round(predicted_risk, 3)
    task["risk_label"] = risk_label
    return task


def _heuristic_risk(task: Dict[str, Any]) -> float:
    """Simple heuristic risk when ML model is unavailable."""
    score = 0.05  # base
    duration = task.get("duration_hours", 5)
    manpower = task.get("manpower_required", 1)

    if task.get("weather_sensitive", False):
        score += 0.25
    if duration > 6:
        score += 0.15 + 0.01 * (duration - 6)
    if manpower > 5:
        score += 0.10 + 0.01 * (manpower - 5)
    risk_map = {"Low": 0.0, "Medium": 0.2, "High": 0.4}
    score += risk_map.get(task.get("risk_level", "Low"), 0.0)
    return min(score, 0.95)


class PlannerAgent:
    def __init__(self, temperature: float = 0.2):
        self.temperature = temperature

    def generate_plan(
        self,
        task_list: List[Dict[str, Any]],
        weather: Dict[str, Any],
        rl_weights: Dict[str, float],
        manpower_availability: int,
    ) -> Dict[str, Any]:
        """
        Generate a next-day task plan.

        Pipeline:
        1. Compute risk for every task (ML model or heuristic).
        2. Score tasks using RL weights + weather + risk.
        3. Select tasks that fit within manpower budget.
        4. Generate risk alerts.
        5. Build PM summary (use LLM if available, else template).
        """

        # Normalize dependency and phase metadata up front.
        for task in task_list:
            task_id_norm = _normalize_task_id(task.get("task_id", ""))
            task["_task_id_norm"] = task_id_norm
            task["_dependencies"] = _parse_dependencies(task)
            task["dependency_count"] = len(task["_dependencies"])
            phase_info = _infer_phase(task)
            task["_phase_rank"] = phase_info["phase_rank"]
            task["_phase_label"] = phase_info["phase_label"]

        # --- Step 1: risk ---
        for task in task_list:
            compute_risk(task)

        # --- Step 2: scoring ---
        rain_prob = weather.get("rain_probability", 0)
        general_w = rl_weights.get("general_weight", 0.0)
        manpower_pen = rl_weights.get("manpower_penalty", 0.0)
        weather_pen = rl_weights.get("weather_penalty", 0.0)

        for task in task_list:
            base = task.get("priority_score", 0.5)
            risk_penalty = task.get("predicted_delay_risk", 0.0) * 0.3

            # Weather penalty for sensitive tasks when rain is likely
            w_penalty = 0.0
            if task.get("weather_sensitive") and rain_prob > 40:
                w_penalty = (rain_prob / 100) * 0.4

            # Apply RL adjustments
            rl_adj = general_w * 0.1 + (weather_pen * w_penalty) + (manpower_pen * 0.05)

            task["_score"] = base - risk_penalty - w_penalty + rl_adj

        # --- Step 3: dependency-aware next-day scheduling by hours, manpower, and zone occupancy ---
        selected: List[Dict[str, Any]] = []
        selected_ids = set()
        alerts: List[str] = []

        slots_per_day = int(DAY_WORK_HOURS / TIME_SLOT_HOURS)
        manpower_load = [0 for _ in range(slots_per_day)]
        zone_load: Dict[str, List[bool]] = defaultdict(lambda: [False for _ in range(slots_per_day)])
        task_end_slot: Dict[str, int] = {}

        def _find_start_slot(task: Dict[str, Any]) -> int | None:
            needed = int(task.get("manpower_required", 1) or 1)
            if needed > manpower_availability:
                return None

            duration_hours = float(task.get("duration_hours", 0) or 0)
            if duration_hours <= 0:
                duration_hours = TIME_SLOT_HOURS
            slots_needed = max(1, int(math.ceil(duration_hours / TIME_SLOT_HOURS)))

            zone_key = str(task.get("zone") or "general").strip().lower() or "general"
            deps = task.get("_valid_dependencies", [])
            earliest = 0
            if deps:
                if not all(dep in task_end_slot for dep in deps):
                    return None
                earliest = max(task_end_slot[dep] for dep in deps)

            latest_start = slots_per_day - slots_needed
            for start in range(max(0, earliest), latest_start + 1):
                end = start + slots_needed

                zone_busy = any(zone_load[zone_key][i] for i in range(start, end))
                if zone_busy:
                    continue

                manpower_ok = all(manpower_load[i] + needed <= manpower_availability for i in range(start, end))
                if not manpower_ok:
                    continue

                return start

            return None

        task_map = {t.get("_task_id_norm"): t for t in task_list if t.get("_task_id_norm")}
        task_ids = set(task_map.keys())

        indegree = {tid: 0 for tid in task_ids}
        children = defaultdict(list)
        missing_dependencies = set()

        for task in task_list:
            tid = task.get("_task_id_norm")
            if not tid:
                continue
            valid_deps = []
            for dep in task.get("_dependencies", []):
                if dep in task_ids:
                    valid_deps.append(dep)
                else:
                    missing_dependencies.add((tid, dep))
            task["_valid_dependencies"] = valid_deps
            indegree[tid] += len(valid_deps)
            for dep in valid_deps:
                children[dep].append(tid)

        if missing_dependencies:
            preview = ", ".join([f"{task}->{dep}" for task, dep in sorted(missing_dependencies)[:4]])
            alerts.append(
                f"🔗 Some dependencies were not found in uploaded tasks ({preview}). "
                "Those dependencies were ignored for ordering."
            )

        ready = [task_map[tid] for tid, deg in indegree.items() if deg == 0]
        processed_ids = set()
        unscheduled_ready_ids = set()

        while ready:
            progress_made = False
            next_ready: List[Dict[str, Any]] = []
            ready.sort(key=lambda t: (t.get("_phase_rank", 3), -t.get("_score", 0.0)))

            for task in ready:
                tid = task.get("_task_id_norm")
                if not tid or tid in processed_ids:
                    continue

                deps = task.get("_valid_dependencies", [])
                prereq_ready = all(dep in selected_ids for dep in deps)
                start_slot = _find_start_slot(task) if prereq_ready else None

                if prereq_ready and start_slot is not None:
                    needed = int(task.get("manpower_required", 1) or 1)
                    duration_hours = float(task.get("duration_hours", 0) or 0)
                    if duration_hours <= 0:
                        duration_hours = TIME_SLOT_HOURS
                    slots_needed = max(1, int(math.ceil(duration_hours / TIME_SLOT_HOURS)))
                    end_slot = start_slot + slots_needed
                    zone_key = str(task.get("zone") or "general").strip().lower() or "general"

                    for i in range(start_slot, end_slot):
                        manpower_load[i] += needed
                        zone_load[zone_key][i] = True

                    task_end_slot[tid] = end_slot
                    task["_scheduled_start_hour"] = round(start_slot * TIME_SLOT_HOURS, 2)
                    task["_scheduled_end_hour"] = round(end_slot * TIME_SLOT_HOURS, 2)
                    selected.append(task)
                    selected_ids.add(tid)
                    processed_ids.add(tid)
                    unscheduled_ready_ids.discard(tid)
                    progress_made = True

                    for child_id in children.get(tid, []):
                        indegree[child_id] -= 1
                        if indegree[child_id] == 0:
                            next_ready.append(task_map[child_id])
                else:
                    next_ready.append(task)
                    unscheduled_ready_ids.add(tid)

            if not progress_made:
                break

            ready = next_ready

        if unscheduled_ready_ids:
            deferred_preview = ", ".join(sorted(list(unscheduled_ready_ids))[:5])
            alerts.append(
                f"📌 Some ready tasks could not fit into tomorrow's work window and were deferred: {deferred_preview}."
            )

        cyclic_ids = sorted([
            tid for tid, deg in indegree.items()
            if deg > 0 and tid not in selected_ids
        ])
        if cyclic_ids:
            alerts.append(
                f"🔁 Dependency cycle detected among tasks: {', '.join(cyclic_ids[:5])}. "
                "Cycle tasks were deprioritized."
            )

            for task in sorted(
                [task_map[tid] for tid in cyclic_ids],
                key=lambda t: (t.get("_phase_rank", 3), -t.get("_score", 0.0)),
            ):
                tid = task.get("_task_id_norm")
                if tid in selected_ids:
                    continue

                start_slot = _find_start_slot(task)
                if start_slot is not None:
                    needed = int(task.get("manpower_required", 1) or 1)
                    duration_hours = float(task.get("duration_hours", 0) or 0)
                    if duration_hours <= 0:
                        duration_hours = TIME_SLOT_HOURS
                    slots_needed = max(1, int(math.ceil(duration_hours / TIME_SLOT_HOURS)))
                    end_slot = start_slot + slots_needed
                    zone_key = str(task.get("zone") or "general").strip().lower() or "general"

                    for i in range(start_slot, end_slot):
                        manpower_load[i] += needed
                        zone_load[zone_key][i] = True

                    task_end_slot[tid] = end_slot
                    task["_scheduled_start_hour"] = round(start_slot * TIME_SLOT_HOURS, 2)
                    task["_scheduled_end_hour"] = round(end_slot * TIME_SLOT_HOURS, 2)
                    selected.append(task)
                    selected_ids.add(tid)

        peak_manpower_used = max(manpower_load) if manpower_load else 0
        remaining_manpower = max(0, manpower_availability - peak_manpower_used)

        # --- Step 4: risk alerts ---
        high_risk_count = sum(1 for t in selected if t.get("risk_label") == "High")
        if high_risk_count > 0:
            alerts.append(f"{high_risk_count} high-risk task(s) scheduled — monitor closely.")
        if rain_prob > 60:
            weather_tasks = [t["task_name"] for t in selected if t.get("weather_sensitive")]
            if weather_tasks:
                alerts.append(
                    f"Rain probability {rain_prob}% — weather-sensitive tasks at risk: {', '.join(weather_tasks)}"
                )
        if peak_manpower_used >= manpower_availability:
            alerts.append("Manpower reached full capacity during one or more time slots.")
        elif remaining_manpower < 2 and manpower_availability > 1:
            alerts.append("Manpower nearly fully allocated — minimal buffer.")
        
        # Alert if tasks were excluded due to time constraints
        excluded_high_priority = 0
        for task in task_list:
            if task.get("_task_id_norm") not in selected_ids and task.get("priority_score", 0) > 0.7:
                excluded_high_priority += 1
        
        if excluded_high_priority > 0:
            alerts.append(f"⏱️ {excluded_high_priority} high-priority task(s) could not fit in the workday — consider rescheduling or adding more resources.")

        deferred_count = len(task_list) - len(selected)
        if deferred_count > 0:
            alerts.append(
                f"📌 Next-day plan selected {len(selected)} task(s); {deferred_count} remaining task(s) deferred to upcoming days."
            )

        disruption_factors = self._infer_disruption_factors(selected, weather)
        if disruption_factors:
            alerts.append(
                "⚠️ Potential disruption factors identified: " + ", ".join(disruption_factors)
            )

        # --- Step 5: PM summary ---
        summary = self._build_summary(selected, weather, alerts, manpower_availability, remaining_manpower)

        # --- Build output ---
        output_tasks = []
        for t in selected:
            output_tasks.append({
                "task_id": t.get("task_id", ""),
                "task_name": t.get("task_name", ""),
                "zone": t.get("zone", ""),
                "trade": t.get("trade", ""),
                "duration_hours": t.get("duration_hours", 0),
                "priority_score": round(t.get("priority_score", 0.5), 2),
                "weather_sensitive": bool(t.get("weather_sensitive", False)),
                "dependency": t.get("dependency"),
                "dependency_ids": t.get("_dependencies", []),
                "predicted_delay_risk": round(t.get("predicted_delay_risk", 0.0), 3),
                "risk_label": t.get("risk_label", "Low"),
                "phase_rank": t.get("_phase_rank", 3),
                "phase_label": t.get("_phase_label", "structure"),
                "scheduled_after": t.get("_valid_dependencies", []),
                "scheduled_start_hour": t.get("_scheduled_start_hour", 0.0),
                "scheduled_end_hour": t.get("_scheduled_end_hour", 0.0),
            })

        return {
            "selected_tasks": output_tasks,
            "risk_alerts": alerts,
            "disruption_factors": disruption_factors,
            "pm_summary": summary,
        }

    def _infer_disruption_factors(self, selected: List[Dict[str, Any]], weather: Dict[str, Any]) -> List[str]:
        """Infer additional disruption factors using LLM, with safe heuristic fallback."""
        if not selected:
            return []

        llm = _get_llm()
        if llm is not None:
            try:
                sample = [
                    {
                        "task_name": t.get("task_name", ""),
                        "trade": t.get("trade", ""),
                        "risk": t.get("risk_label", "Low"),
                        "duration_hours": t.get("duration_hours", 0),
                    }
                    for t in selected[:8]
                ]
                prompt = (
                    "Select up to 4 most likely disruption factors from this fixed list only: "
                    + ", ".join(ALLOWED_DISRUPTION_FACTORS)
                    + f". Weather={weather}. Tasks={sample}. "
                    + "Return only comma-separated factor names, no explanation."
                )
                result = llm(prompt, max_new_tokens=40, temperature=0.1, do_sample=False)
                text = result[0]["generated_text"].lower()
                found = []
                for factor in ALLOWED_DISRUPTION_FACTORS:
                    if factor in text and factor not in found:
                        found.append(factor)
                return found[:4]
            except Exception as e:
                print(f"LLM disruption inference failed: {e}")

        # Heuristic fallback when LLM is unavailable
        fallback = []
        if weather.get("rain_probability", 0) > 70:
            fallback.append("logistics_delay")
        if any((t.get("risk_label") == "High") for t in selected):
            fallback.append("quality_rework")
        if any((t.get("trade") in ("Electrical", "Mechanical", "Plumbing")) for t in selected):
            fallback.append("utility_conflict")
        return fallback[:3]

    def _build_summary(
        self,
        selected: List[Dict[str, Any]],
        weather: Dict[str, Any],
        alerts: List[str],
        total_manpower: int,
        remaining: int,
    ) -> str:
        """Build a human-readable PM summary. Uses LLM if available, otherwise a template."""
        n = len(selected)
        total_allocated = sum(int(t.get("manpower_required", 1) or 1) for t in selected)
        high = sum(1 for t in selected if t.get("risk_label") == "High")
        med = sum(1 for t in selected if t.get("risk_label") == "Medium")
        low = sum(1 for t in selected if t.get("risk_label") == "Low")
        temp = weather.get("temperature", "N/A")
        desc = weather.get("description", "N/A")
        rain = weather.get("rain_probability", 0)

        # Try LLM for a nicer summary
        llm = _get_llm()
        if llm is not None:
            try:
                prompt = (
                    f"Write a 2-sentence construction project manager summary for tomorrow's plan: "
                    f"{n} tasks scheduled, total workers allocated {total_allocated}, "
                    f"weather {desc} {temp}°C {rain}% rain chance, "
                    f"{high} high-risk {med} medium-risk {low} low-risk tasks. "
                    f"{'Alerts: ' + '; '.join(alerts) if alerts else 'No critical alerts.'}\n"
                    f"Summary:"
                )
                result = llm(prompt, max_new_tokens=80, temperature=0.2, do_sample=False)
                generated = result[0]["generated_text"]
                # Extract just the summary after "Summary:"
                if "Summary:" in generated:
                    summary_text = generated.split("Summary:")[-1].strip()
                    # Take first 2 sentences
                    sentences = summary_text.replace("\n", " ").split(".")
                    summary_text = ". ".join(s.strip() for s in sentences[:2] if s.strip()) + "."
                    blocked_prefixes = (
                        "a 2-sentence",
                        "write a 2-sentence",
                        "construction project manager summary",
                    )
                    if len(summary_text) > 20 and not summary_text.lower().startswith(blocked_prefixes):
                        return summary_text
            except Exception as e:
                print(f"LLM summary generation failed: {e}")

        # Fallback template summary
        return (
            f"Tomorrow's plan includes {n} task(s) with total workers allocated: {total_allocated}. "
            f"Weather: {desc}, {temp}°C, {rain}% rain chance. "
            f"Risk breakdown: {high} high, {med} medium, {low} low. "
            f"{'⚠️ ' + ' | '.join(alerts) if alerts else '✅ No critical alerts.'}"
        )