import requests # Import the requests library for making HTTP requests
import os # Import the os library for accessing environment variables
from dotenv import load_dotenv # Import load_dotenv to load environment variables from .env file
from bs4 import BeautifulSoup # Import BeautifulSoup for parsing HTML

load_dotenv() # Load environment variables from .env file

TOOLS = [ # Define the tools available to the agent
    {
        "name": "get_weather", # Name the weather tool
        "description": "Get the weather for a given location", # Describe the weather tool for the agent
        "input_schema": { # Define the input schema for the weather tool
            "type": "object", # Specify that the input is a JSON object
            "properties": { # Define the properties of the input schema
                "location": { # Define the location property of the input schema
                    "type": "string", # Specify that the location is a string
                    "description": "The location (city and state) for which to get the weather" # Describe the location property for the agent
                },
                "unit": { # Define the unit property of the input schema
                    "type": "string", # Specify that the unit is a string
                    "enum": ["celsius", "fahrenheit"], # Specify the allowed values for the unit property
                    "description": "The unit to use for temperature, either celsius or fahrenheit" # Describe the unit property for the agent
                }
            },
            "required": ["location"] # Specify the required properties of the input schema
        }
    },
    {
        "name": "fetch_url", # Name the URL tool
        "description": "Fetch a URL and return the content", # Describe the URL tool for the agent
        "input_schema": { # Define the input schema for the URL tool
            "type": "object", # Specify that the input is a JSON object
            "properties": { # Define the properties of the input schema
                "url": { # Define the URL property of the input schema
                    "type": "string", # Specify that the URL is a string
                    "description": "The URL to fetch" # Describe the URL property for the agent
                }
            },
            "required": ["url"] # Specify the required properties of the input schema
        }
    }
]

def get_weather(location, unit="fahrenheit"): # Define the get_weather function and the default unit when one is not specified
    api_key = os.getenv("OPENWEATHERMAP_API_KEY") # Get the OpenWeatherMap API key from the environment variables
    if not api_key: # Check if the API key is found in the environment variables
        return "OpenWeatherMap API key not found in environment variables" # Return an error message if the API key is not found
    units_map = { # Map unit names users or the agent may specify to OpenWeatherMap unit codes
        "celsius": "metric",
        "fahrenheit": "imperial"
    }
    api_unit = units_map.get(unit.lower(), "imperial") # Get the OpenWeatherMap unit code from the unit name, defaulting to imperial if the unit is not found

    base_url = "https://api.openweathermap.org/data/2.5/weather" # Base URL for OpenWeatherMap API
    params = { # Parameters for the OpenWeatherMap API
        "q": location, # Location for the query
        "appid": api_key, # API key for authentication
        "units": api_unit # Unit for temperature and pressure
    }

    try:
        response = requests.get(base_url, params=params) # Make the API request using the defined parameters
        response.raise_for_status() # Raise an exception if the API request fails

        data = response.json() # Parse the JSON response into a Python dictionary

        temperature = data["main"]["temp"] # Extract temperature from the response
        feels_like = data["main"]["feels_like"] # Extract feels_like from the response
        humidity = data["main"]["humidity"] # Extract humidity from the response
        description = data["weather"][0]["description"] # Extract description from the response
        city_name = data["name"] # Extract city name from the response

        unit_symbol = "°F" if unit.lower() == "fahrenheit" else "°C" # Determine the unit symbol based on the specified unit
        result = ( # Construct the result message as a string that can be easily understood by the agent
            f"Weather in {city_name}: \n" # Include city name in the result
            f"Temperature {temperature} {unit_symbol} \n" # Include temperature in the result
            f"Feels like {feels_like} {unit_symbol} \n" # Include feels_like in the result
            f"Humidity {humidity}% \n" # Include humidity in the result
            f"Conditions: {description}" # Include conditions in the result
        )
        return result # Returns the formatted response
    except Exception as e: # Catch any exceptions that occur during the API request
        return f"Error fetching weather data: {str(e)}" # Return an error message if the API request fails in a format that can be easily understood by the agent

def fetch_url(url): # Define the fetch_url function
    try:
        response = requests.get(url, timeout=10, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
        }) # Make the HTTP request to the URL with a custom user agent
        response.raise_for_status() # Raise an exception if the request fails

        soup = BeautifulSoup(response.text, "html.parser") # Parse the HTML content of the response

        for script in soup(["script", "style"]): # Loop through script and style elements from the HTML
            script.decompose() # Remove script and style elements

        text = soup.get_text() # Extract text from the HTML

        lines = (line.strip() for line in text.splitlines()) # Strip whitespace from each line
        chunks = (phrase.strip() for line in lines for phrase in line.split(" ")) # Split each line into phrases and strip whitespace
        text = '\n'.join(chunk for chunk in chunks if chunk) # Join non-empty phrases into a single string

        max_length = 4096 # Set the maximum length of the returned text
        if len(text) > max_length: # Check if the text is longer than the maximum length
            text = text[:max_length] + "\n\n... (content truncated)" # Truncate the text if it exceeds the maximum length with truncation notice
        return text # Return the truncated or untruncated text
    except Exception as e: # Catch any exceptions that occur during the request
        return f"Error fetching URL: {str(e)}" # Return an error message if the API request fails in a format that can be easily understood by the agent

TOOL_FUNCTIONS = { # Dictionary of tool names and their corresponding functions
    "get_weather": get_weather, # Maps get_weather to the get_weather function
    "fetch_url": fetch_url # Maps fetch_url to the fetch_url function
}