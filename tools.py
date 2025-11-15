import requests
import os
from dotenv import load_dotenv
from bs4 import BeautifulSoup

load_dotenv()

TOOLS = [
    {
        "name": "get_weather",
        "description": "Get the weather for a given location",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The location (city and state) for which to get the weather"
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "The unit to use for temperature, either celsius or fahrenheit"
                }
            },
            "required": ["location"]
        }
    },
    {
        "name": "fetch_url",
        "description": "Fetch a URL and return the content",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to fetch"
                }
            },
            "required": ["url"]
        }
    }
]

def get_weather(location, unit="fahrenheit"):
    api_key = os.getenv("OPENWEATHERMAP_API_KEY")
    if not api_key:
        return "OpenWeatherMap API key not found in environment variables"
    units_map = {
        "celsius": "metric",
        "fahrenheit": "imperial"
    }
    api_unit = units_map.get(unit.lower(), "imperial")

    base_url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": location,
        "appid": api_key,
        "units": api_unit
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()

        data = response.json()

        temperature = data["main"]["temp"]
        feels_like = data["main"]["feels_like"]
        humidity = data["main"]["humidity"]
        description = data["weather"][0]["description"]
        city_name = data["name"]

        unit_symbol = "°F" if unit.lower() == "fahrenheit" else "°C"
        result = (
            f"Weather in {city_name}: \n"
            f"Temperature {temperature} {unit_symbol} \n"
            f"Feels like {feels_like} {unit_symbol} \n"
            f"Humidity {humidity}% \n"
            f"Conditions: {description}"
        )
        print(result)
        return result
    except Exception as e:
        print(e)
        return f"Error fetching weather data: {str(e)}"

def fetch_url(url):

    try:
        response = requests.get(url, timeout=10, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
        })
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text()

        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split(" "))
        text = '\n'.join(chunk for chunk in chunks if chunk)

        max_length = 4096
        if len(text) > max_length:
            text = text[:max_length] + "\n\n... (content truncated)"
        return text
    except Exception as e:
        return f"Error fetching URL: {str(e)}"

TOOL_FUNCTIONS = {
    "get_weather": get_weather,
    "fetch_url": fetch_url
}