import os
from dotenv import load_dotenv
import requests

# Load environment variables
load_dotenv()

class WeatherService:
    @staticmethod
    def get_weather(location: str):
        """
        Fetch weather data for a given location using WeatherAPI.

        Args:
            location (str): The location for which to fetch weather data.

        Returns:
            dict: A dictionary containing temperature, rain probability, and weather description.
        """
        api_key = os.getenv("WEATHERAPI_KEY")
        if not api_key:
            raise ValueError("API key for WeatherAPI is not set in the .env file.")

        url = f"https://api.weatherapi.com/v1/current.json?key={api_key}&q={location}&aqi=no"

        try:
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()

            weather = {
                "temperature": data["current"]["temp_c"],
                "rain_probability": data["current"].get("precip_mm", 0),
                "weather_description": data["current"]["condition"]["text"]
            }

            return weather

        except requests.exceptions.RequestException as e:
            return {"error": f"An error occurred while fetching weather data: {str(e)}"}
        except KeyError as e:
            return {"error": f"Unexpected response format: {str(e)}"}