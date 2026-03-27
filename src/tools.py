"""City data tools backed by a small local knowledge base."""

from __future__ import annotations

import hashlib
import random
from datetime import datetime

from langchain_core.tools import tool

from src.models import EventData, HistoricalPattern, WeatherData
from src.mock_database import CITY_PROFILES, EVENT_TEMPLATES, WEATHER_ZONES


def _city_seed(city: str, date: str) -> random.Random:
    """Create a deterministic RNG for a city/date pair."""
    seed = int(hashlib.md5(f"{city}:{date}".encode()).hexdigest()[:8], 16)
    return random.Random(seed)


def _get_season(date_str: str) -> str:
    """Determine season from a YYYY-MM-DD date string."""
    month = datetime.strptime(date_str, "%Y-%m-%d").month
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    if month in (9, 10, 11):
        return "fall"
    return "winter"


@tool
def fetch_weather(city: str, date: str) -> dict:
    """Fetch weather data for a city on a given date."""
    rng = _city_seed(city, date)
    profile = CITY_PROFILES.get(city, CITY_PROFILES["Dallas"])
    season = _get_season(date)
    zone_data = WEATHER_ZONES[profile["weather_zone"]][season]

    weather = WeatherData(
        city=city,
        temperature_f=round(rng.uniform(*zone_data["temp_range"]), 1),
        condition=rng.choice(zone_data["conditions"]),
        precipitation_chance=round(rng.uniform(*zone_data["precip_range"]), 1),
        wind_speed_mph=round(rng.uniform(3, 25), 1),
        humidity_pct=round(rng.uniform(30, 90), 1),
    )
    return weather.model_dump()


@tool
def fetch_events(city: str, date: str) -> dict:
    """Fetch event data for a city on a given date."""
    rng = _city_seed(city, date)
    profile = CITY_PROFILES.get(city, CITY_PROFILES["Dallas"])
    templates = EVENT_TEMPLATES.get(profile["event_density"], EVENT_TEMPLATES["medium"])

    num_events = rng.randint(1, min(4, len(templates)))
    selected = rng.sample(templates, num_events)

    events = []
    total_attendance = 0
    for template in selected:
        actual_attendance = int(template["attendance"] * rng.uniform(0.6, 1.2))
        events.append(
            {
                "name": template["name"],
                "type": template["type"],
                "expected_attendance": actual_attendance,
                "time": rng.choice(["10am", "12pm", "2pm", "4pm", "6pm", "7pm", "8pm"]),
            }
        )
        total_attendance += actual_attendance

    impact = min(10.0, (total_attendance / profile["baseline_rides"]) * 30)
    event_data = EventData(
        city=city,
        events=events,
        event_impact_score=round(impact, 1),
    )
    return event_data.model_dump()


@tool
def fetch_historical_patterns(city: str, date: str) -> dict:
    """Fetch historical ride-demand patterns for a city."""
    rng = _city_seed(city, date)
    profile = CITY_PROFILES.get(city, CITY_PROFILES["Dallas"])
    day_of_week = datetime.strptime(date, "%Y-%m-%d").strftime("%A")
    season = _get_season(date)

    hours = [
        "6am", "7am", "8am", "9am", "10am", "11am", "12pm",
        "1pm", "2pm", "3pm", "4pm", "5pm", "6pm", "7pm",
        "8pm", "9pm", "10pm", "11pm", "12am",
    ]

    hour_profile = {}
    for hour in hours:
        if hour in profile["peak_hours"]:
            hour_profile[hour] = round(rng.uniform(1.4, 2.2), 2)
        else:
            hour_profile[hour] = round(rng.uniform(0.4, 1.0), 2)

    if day_of_week in ("Friday", "Saturday"):
        for hour in ["9pm", "10pm", "11pm", "12am"]:
            if hour in hour_profile:
                hour_profile[hour] = round(hour_profile[hour] * 1.4, 2)

    season_mults = {"spring": 1.0, "summer": 1.1, "fall": 0.95, "winter": 0.85}
    historical = HistoricalPattern(
        city=city,
        day_of_week=day_of_week,
        hour_profile=hour_profile,
        baseline_daily_rides=int(profile["baseline_rides"] * rng.uniform(0.9, 1.15)),
        seasonal_multiplier=round(season_mults.get(season, 1.0) * rng.uniform(0.95, 1.05), 2),
    )
    return historical.model_dump()


def get_weather(city: str, date: str) -> WeatherData:
    """Direct wrapper for graph nodes."""
    return WeatherData(**fetch_weather.invoke({"city": city, "date": date}))


def get_events(city: str, date: str) -> EventData:
    """Direct wrapper for graph nodes."""
    return EventData(**fetch_events.invoke({"city": city, "date": date}))


def get_historical(city: str, date: str) -> HistoricalPattern:
    """Direct wrapper for graph nodes."""
    return HistoricalPattern(**fetch_historical_patterns.invoke({"city": city, "date": date}))
