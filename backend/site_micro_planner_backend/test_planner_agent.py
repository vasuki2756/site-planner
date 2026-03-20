import unittest
from unittest.mock import MagicMock
from app.agents.planner_agent import PlannerAgent
from app.models.risk_model import predict_task_risk  # Import the risk model for mocking

class TestPlannerAgent(unittest.TestCase):
    def setUp(self):
        self.agent = PlannerAgent(temperature=0.7)  # Removed the invalid `model` argument

    def test_generate_plan_with_multiple_tasks(self):
        task_list = [
            {"task_id": "1", "task_name": "Excavation", "zone": "A", "trade": "Civil", "duration_hours": 8, "priority_score": 0.9, "weather_sensitive": False},
            {"task_id": "2", "task_name": "Foundation", "zone": "B", "trade": "Civil", "duration_hours": 6, "priority_score": 0.95, "weather_sensitive": False},
            {"task_id": "3", "task_name": "Roofing", "zone": "C", "trade": "Carpentry", "duration_hours": 10, "priority_score": 0.85, "weather_sensitive": True}
        ]
        weather = {"temperature": 25, "condition": "Clear"}
        rl_weights = {"priority_score": 1.0}
        manpower_availability = 10

        result = self.agent.generate_plan(task_list, weather, rl_weights, manpower_availability)
        print("Generated Plan:", result)

        # Validate plain text output contains expected keywords
        self.assertIn("selected_tasks", result)
        self.assertIn("risk_alerts", result)
        self.assertIn("pm_summary", result)

class TestPlannerAgentWithHuggingFace(unittest.TestCase):
    def setUp(self):
        self.agent = PlannerAgent(temperature=0.7)

    def test_generate_plan(self):
        task_list = [
            {"task_id": "1", "task_name": "Excavation", "zone": "A", "trade": "Civil", "duration_hours": 8, "priority_score": 0.9, "weather_sensitive": False},
            {"task_id": "2", "task_name": "Foundation", "zone": "B", "trade": "Civil", "duration_hours": 6, "priority_score": 0.95, "weather_sensitive": False},
            {"task_id": "3", "task_name": "Roofing", "zone": "C", "trade": "Carpentry", "duration_hours": 10, "priority_score": 0.85, "weather_sensitive": True}
        ]
        weather = {"temperature": 25, "condition": "Clear"}
        rl_weights = {"priority_score": 1.0}
        manpower_availability = 10

        result = self.agent.generate_plan(task_list, weather, rl_weights, manpower_availability)
        print("Generated Plan:", result)

        # Validate plain text output contains expected keywords
        self.assertIn("selected_tasks", result)
        self.assertIn("risk_alerts", result)
        self.assertIn("pm_summary", result)

if __name__ == "__main__":
    unittest.main()