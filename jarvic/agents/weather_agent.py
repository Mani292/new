# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/weather_agent.py
#  Weather — current conditions, forecast, air quality (OpenWeatherMap free)
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import os
import requests
from core.agent import BaseAgent

BASE = "https://api.openweathermap.org/data/2.5"


def _get_key() -> str:
    key = os.getenv("WEATHER_API_KEY", "")
    if not key:
        raise EnvironmentError("WEATHER_API_KEY not set in .env")
    return key


def _current_weather(city: str = "") -> str:
    city = city or os.getenv("DEFAULT_CITY", "London")
    try:
        resp = requests.get(
            f"{BASE}/weather",
            params={"q": city, "appid": _get_key(), "units": "metric"},
            timeout=10,
        )
        data = resp.json()
        if data.get("cod") != 200:
            return f"Weather error: {data.get('message', 'unknown error')}"
        w = data["weather"][0]
        m = data["main"]
        wind = data["wind"]
        return (
            f"Weather in {data['name']}, {data['sys']['country']}\n"
            f"  Condition  : {w['description'].title()}\n"
            f"  Temp       : {m['temp']}°C (feels like {m['feels_like']}°C)\n"
            f"  Humidity   : {m['humidity']}%\n"
            f"  Wind       : {wind['speed']} m/s\n"
            f"  Visibility : {data.get('visibility', 0) // 1000} km"
        )
    except Exception as e:
        return f"Weather request failed: {e}"


def _forecast(city: str = "", days: int = 3) -> str:
    city = city or os.getenv("DEFAULT_CITY", "London")
    try:
        resp = requests.get(
            f"{BASE}/forecast",
            params={"q": city, "appid": _get_key(), "units": "metric", "cnt": days * 8},
            timeout=10,
        )
        data = resp.json()
        if data.get("cod") != "200":
            return f"Forecast error: {data.get('message')}"
        seen = set()
        lines = [f"Forecast for {city}:"]
        for item in data["list"]:
            date = item["dt_txt"].split(" ")[0]
            if date in seen:
                continue
            seen.add(date)
            w = item["weather"][0]["description"].title()
            t = item["main"]["temp"]
            lines.append(f"  {date}: {w}, {t}°C")
            if len(seen) >= days:
                break
        return "\n".join(lines)
    except Exception as e:
        return f"Forecast failed: {e}"


class WeatherAgent(BaseAgent):
    name = "WeatherAgent"
    description = "Current weather conditions and multi-day forecast for any city."

    def _register_tools(self):
        r = self.registry

        r.register("current_weather", _current_weather,
            "Get current weather for a city",
            parameters={"city": {"type": "string", "description": "City name (leave empty for default)"}})

        r.register("weather_forecast", _forecast,
            "Get weather forecast for next N days",
            parameters={
                "city": {"type": "string",  "description": "City name"},
                "days": {"type": "integer", "description": "Number of days (1-5)"},
            })
