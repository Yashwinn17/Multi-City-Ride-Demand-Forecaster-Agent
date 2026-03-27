"""Data models for the ride demand forecaster.

Every piece of data flowing through the LangGraph has a typed shape.
This makes debugging trivial — if a node returns bad data, Pydantic screams.
"""

from __future__ import annotations
from typing import Annotated, Literal
from pydantic import BaseModel, Field
import operator


# ─── Individual City Data ────────────────────────────────────────────

class WeatherData(BaseModel):
    """Weather snapshot for a single city."""
    city: str
    temperature_f: float = Field(description="Temperature in Fahrenheit")
    condition: str = Field(description="e.g. sunny, rainy, snowing, cloudy")
    precipitation_chance: float = Field(ge=0, le=100, description="0-100%")
    wind_speed_mph: float = Field(ge=0)
    humidity_pct: float = Field(ge=0, le=100)


class EventData(BaseModel):
    """Local events happening in a city."""
    city: str
    events: list[dict] = Field(
        default_factory=list,
        description="List of events: {name, type, expected_attendance, time}"
    )
    event_impact_score: float = Field(
        ge=0, le=10,
        description="0=no events, 10=massive city-wide event"
    )


class HistoricalPattern(BaseModel):
    """Historical ride demand patterns for a city."""
    city: str
    day_of_week: str
    hour_profile: dict[str, float] = Field(
        description="Hour -> relative demand multiplier, e.g. {'8am': 1.8, '2pm': 0.7}"
    )
    baseline_daily_rides: int = Field(description="Average daily ride count")
    seasonal_multiplier: float = Field(
        ge=0.5, le=2.0,
        description="Season-based adjustment factor"
    )


class CityForecast(BaseModel):
    """Complete demand forecast for a single city."""
    city: str
    weather: WeatherData
    events: EventData
    historical: HistoricalPattern
    # Computed forecasts
    demand_score: float = Field(ge=0, le=100, description="0-100 demand intensity")
    predicted_rides: int = Field(description="Predicted total rides for the day")
    peak_hours: list[str] = Field(description="Expected peak demand hours")
    surge_probability: float = Field(ge=0, le=100, description="Likelihood of surge pricing")
    weather_impact: str = Field(description="How weather affects demand")
    event_impact: str = Field(description="How events affect demand")
    recommendation: str = Field(description="Operational recommendation for the city")


# ─── Aggregated Output ───────────────────────────────────────────────

class DemandReport(BaseModel):
    """Final compiled multi-city demand report."""
    city_forecasts: list[CityForecast]
    highest_demand_city: str
    lowest_demand_city: str
    total_predicted_rides: int
    fleet_rebalancing_suggestions: list[str]
    executive_summary: str


# ─── LangGraph State ─────────────────────────────────────────────────

class CityTaskInput(BaseModel):
    """Input for a single city's parallel processing node."""
    city: str
    date: str  # YYYY-MM-DD


class GraphState(BaseModel):
    """
    Master state flowing through the LangGraph.

    The `city_forecasts` field uses Annotated[..., operator.add] so that
    parallel map nodes can each APPEND their result without overwriting
    each other. This is the core LangGraph pattern for map-reduce.
    """
    cities: list[str] = Field(default_factory=list)
    date: str = ""
    # Map phase: each parallel node appends here
    city_forecasts: Annotated[list[CityForecast], operator.add] = Field(default_factory=list)
    # Reduce phase: final compiled report
    final_report: DemandReport | None = None
    # Error tracking
    errors: Annotated[list[str], operator.add] = Field(default_factory=list)
