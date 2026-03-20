import unittest
from app.services.weather_service import WeatherService

class TestWeatherService(unittest.TestCase):
    def test_get_weather(self):
        location = "London"
        result = WeatherService.get_weather(location)
        
        self.assertIn("temperature", result)
        self.assertIn("rain_probability", result)
        self.assertIn("weather_description", result)

if __name__ == "__main__":
    unittest.main()