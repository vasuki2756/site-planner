import unittest
from unittest.mock import patch

from app.agents.planner_agent import PlannerAgent


class TestPlannerAgentScheduling(unittest.TestCase):
    def setUp(self):
        self.agent = PlannerAgent(temperature=0.2)
        self.weather = {"temperature": 29, "description": "Clear", "rain_probability": 10}
        self.rl = {"general_weight": 0.0, "manpower_penalty": 0.0, "weather_penalty": 0.0}

    def _run(self, tasks, manpower=4):
        with patch("app.agents.planner_agent._get_llm", return_value=None):
            return self.agent.generate_plan(tasks, self.weather, self.rl, manpower)

    def test_dependency_order_is_respected(self):
        tasks = [
            {"task_id": "A", "task_name": "Layout", "zone": "Z1", "trade": "Survey", "duration_hours": 2, "priority_score": 0.9, "manpower_required": 1, "dependency": ""},
            {"task_id": "B", "task_name": "Excavate", "zone": "Z1", "trade": "Civil", "duration_hours": 3, "priority_score": 0.8, "manpower_required": 2, "dependency": "A"},
            {"task_id": "C", "task_name": "Rebar", "zone": "Z1", "trade": "Steel", "duration_hours": 2, "priority_score": 0.7, "manpower_required": 2, "dependency": "B"},
        ]

        result = self._run(tasks, manpower=5)
        selected = {t["task_id"]: t for t in result["selected_tasks"]}

        self.assertIn("A", selected)
        self.assertIn("B", selected)
        self.assertIn("C", selected)
        self.assertGreaterEqual(selected["B"]["scheduled_start_hour"], selected["A"]["scheduled_end_hour"])
        self.assertGreaterEqual(selected["C"]["scheduled_start_hour"], selected["B"]["scheduled_end_hour"])

    def test_zone_conflict_is_prevented(self):
        tasks = [
            {"task_id": "Z1", "task_name": "Task 1", "zone": "Zone-A", "trade": "Civil", "duration_hours": 3, "priority_score": 0.9, "manpower_required": 1, "dependency": ""},
            {"task_id": "Z2", "task_name": "Task 2", "zone": "Zone-A", "trade": "Steel", "duration_hours": 3, "priority_score": 0.85, "manpower_required": 1, "dependency": ""},
        ]

        result = self._run(tasks, manpower=5)
        selected = {t["task_id"]: t for t in result["selected_tasks"]}

        self.assertIn("Z1", selected)
        self.assertIn("Z2", selected)
        first = selected["Z1"]
        second = selected["Z2"]

        overlaps = not (
            first["scheduled_end_hour"] <= second["scheduled_start_hour"]
            or second["scheduled_end_hour"] <= first["scheduled_start_hour"]
        )
        self.assertFalse(overlaps)

    def test_manpower_limit_per_slot_is_respected(self):
        tasks = [
            {"task_id": "M1", "task_name": "Task 1", "zone": "A", "trade": "Civil", "duration_hours": 4, "priority_score": 0.9, "manpower_required": 3, "dependency": ""},
            {"task_id": "M2", "task_name": "Task 2", "zone": "B", "trade": "Steel", "duration_hours": 4, "priority_score": 0.89, "manpower_required": 3, "dependency": ""},
        ]

        result = self._run(tasks, manpower=4)
        selected = result["selected_tasks"]

        slots = [0] * 16  # 8 hours at 0.5h slots
        for task in selected:
            start = int(task["scheduled_start_hour"] / 0.5)
            end = int(task["scheduled_end_hour"] / 0.5)
            original = next(t for t in tasks if t["task_id"] == task["task_id"])
            needed = int(original["manpower_required"])
            for i in range(start, end):
                slots[i] += needed

        self.assertTrue(all(v <= 4 for v in slots))

    def test_next_day_defers_when_capacity_exceeded(self):
        tasks = [
            {"task_id": "D1", "task_name": "Task 1", "zone": "Zone-X", "trade": "Civil", "duration_hours": 4, "priority_score": 0.9, "manpower_required": 1, "dependency": ""},
            {"task_id": "D2", "task_name": "Task 2", "zone": "Zone-X", "trade": "Civil", "duration_hours": 4, "priority_score": 0.88, "manpower_required": 1, "dependency": ""},
            {"task_id": "D3", "task_name": "Task 3", "zone": "Zone-X", "trade": "Civil", "duration_hours": 4, "priority_score": 0.86, "manpower_required": 1, "dependency": ""},
        ]

        result = self._run(tasks, manpower=3)

        self.assertLess(len(result["selected_tasks"]), len(tasks))
        self.assertTrue(any("deferred" in a.lower() for a in result["risk_alerts"]))


if __name__ == "__main__":
    unittest.main()
