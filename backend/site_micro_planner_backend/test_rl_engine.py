import unittest
from app.services.rl_engine import feedback_loop, get_rl_weights, initialize_database
import os
import sqlite3

class TestRLEngine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Set up the database before running tests."""
        cls.db_path = "rl_weights.db"
        initialize_database()

    @classmethod
    def tearDownClass(cls):
        """Clean up the database after tests."""
        if os.path.exists(cls.db_path):
            os.remove(cls.db_path)

    def test_feedback_loop_completed(self):
        """Test feedback loop for completed tasks."""
        weights_before = get_rl_weights()
        feedback_loop("completed")
        weights_after = get_rl_weights()
        self.assertGreater(weights_after.get("general_weight", 0), weights_before.get("general_weight", 0))

    def test_feedback_loop_delayed(self):
        """Test feedback loop for delayed tasks."""
        weights_before = get_rl_weights()
        feedback_loop("delayed")
        weights_after = get_rl_weights()
        self.assertLess(weights_after.get("general_weight", 0), weights_before.get("general_weight", 0))

    def test_feedback_loop_cancelled(self):
        """Test feedback loop for cancelled tasks."""
        weights_before = get_rl_weights()
        feedback_loop("cancelled")
        weights_after = get_rl_weights()
        self.assertLess(weights_after.get("general_weight", 0), weights_before.get("general_weight", 0))

    def test_feedback_loop_with_reason_manpower(self):
        """Test feedback loop with manpower reason."""
        weights_before = get_rl_weights()
        feedback_loop("delayed", reason="manpower")
        weights_after = get_rl_weights()
        self.assertLess(weights_after.get("manpower_penalty", 0), weights_before.get("manpower_penalty", 0))

    def test_feedback_loop_with_reason_weather(self):
        """Test feedback loop with weather reason."""
        weights_before = get_rl_weights()
        feedback_loop("delayed", reason="weather")
        weights_after = get_rl_weights()
        self.assertLess(weights_after.get("weather_penalty", 0), weights_before.get("weather_penalty", 0))

if __name__ == "__main__":
    unittest.main()