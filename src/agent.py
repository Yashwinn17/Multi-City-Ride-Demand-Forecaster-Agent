"""LangGraph agent with parallel map-reduce execution."""

from __future__ import annotations

import ast
import json
import logging
import re
from typing import Literal

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from src.llm_provider import get_llm
from src.models import CityForecast, DemandReport, GraphState
from src.prompts import CITY_ANALYST_PROMPT, REPORT_COMPILER_PROMPT
from src.tools import get_events, get_historical, get_weather

logger = logging.getLogger(__name__)


def _state_get(state: GraphState | dict, key: str, default=None):
    """Read graph state from either a dict or a model-like object."""
    if isinstance(state, dict):
        return state.get(key, default)
    return getattr(state, key, default)


def _coerce_forecast(value: CityForecast | dict) -> CityForecast:
    """Normalize a forecast payload into a CityForecast model."""
    if isinstance(value, CityForecast):
        return value
    return CityForecast(**value)


def _parse_json_response(text: str | list | object) -> dict:
    """Extract JSON from LLM response, handling provider-specific content shapes."""
    if isinstance(text, list):
        parts: list[str] = []
        for item in text:
            if isinstance(item, str):
                parts.append(item)
            else:
                item_text = getattr(item, "text", None)
                if item_text is not None:
                    parts.append(str(item_text))
                else:
                    parts.append(str(item))
        text = "".join(parts)
    elif not isinstance(text, str):
        text_value = getattr(text, "text", None)
        text = str(text_value if text_value is not None else text)

    text = text.strip()
    if text.startswith("```"):
        lines = [line for line in text.split("\n") if not line.strip().startswith("```")]
        text = "\n".join(lines).strip()

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        parsed = ast.literal_eval(text)
        if isinstance(parsed, dict):
            return parsed
        raise


def dispatcher(state: GraphState | dict) -> list[Send]:
    """Fan out city work into parallel analysis nodes."""
    cities = _state_get(state, "cities", [])
    date = _state_get(state, "date", "")
    logger.info("Dispatching %s cities for parallel analysis", len(cities))
    return [Send("analyze_city", {"cities": [city], "date": date}) for city in cities]


def analyze_city(state: GraphState | dict) -> dict:
    """Analyze a single city and return one forecast."""
    cities = _state_get(state, "cities", [])
    city = cities[0]
    date = _state_get(state, "date", "")

    logger.info("Analyzing %s", city)

    try:
        weather = get_weather(city, date)
        events = get_events(city, date)
        historical = get_historical(city, date)

        llm = get_llm()
        chain = CITY_ANALYST_PROMPT | llm
        response = chain.invoke(
            {
                "city": city,
                "date": date,
                "weather_data": json.dumps(weather.model_dump(), indent=2),
                "event_data": json.dumps(events.model_dump(), indent=2),
                "historical_data": json.dumps(historical.model_dump(), indent=2),
            }
        )

        analysis = _parse_json_response(response.content)
        forecast = CityForecast(
            city=city,
            weather=weather,
            events=events,
            historical=historical,
            demand_score=float(analysis.get("demand_score", 50)),
            predicted_rides=int(analysis.get("predicted_rides", historical.baseline_daily_rides)),
            peak_hours=list(analysis.get("peak_hours", list(historical.hour_profile.keys()))),
            surge_probability=float(analysis.get("surge_probability", 30)),
            weather_impact=analysis.get("weather_impact", "Normal conditions"),
            event_impact=analysis.get("event_impact", "Moderate event impact"),
            recommendation=analysis.get("recommendation", "Standard operations"),
        )
        return {"city_forecasts": [forecast]}

    except Exception as exc:
        logger.exception("City analysis failed for %s", city)
        return {"errors": [f"{city}: {exc}"]}


def reducer(state: GraphState | dict) -> dict:
    """Compile city forecasts into a final report."""
    forecasts = [_coerce_forecast(item) for item in _state_get(state, "city_forecasts", [])]
    date = _state_get(state, "date", "")
    logger.info("Reducing %s city forecasts into report", len(forecasts))

    if not forecasts:
        return {
            "final_report": DemandReport(
                city_forecasts=[],
                highest_demand_city="N/A",
                lowest_demand_city="N/A",
                total_predicted_rides=0,
                fleet_rebalancing_suggestions=["No data available"],
                executive_summary="Analysis failed for all cities.",
            )
        }

    try:
        llm = get_llm()
        chain = REPORT_COMPILER_PROMPT | llm

        summaries = [
            {
                "city": forecast.city,
                "demand_score": forecast.demand_score,
                "predicted_rides": forecast.predicted_rides,
                "peak_hours": forecast.peak_hours,
                "surge_probability": forecast.surge_probability,
                "weather": forecast.weather.condition,
                "weather_impact": forecast.weather_impact,
                "event_impact": forecast.event_impact,
                "num_events": len(forecast.events.events),
                "event_impact_score": forecast.events.event_impact_score,
            }
            for forecast in forecasts
        ]

        response = chain.invoke(
            {
                "num_cities": len(forecasts),
                "date": date,
                "city_forecasts_json": json.dumps(summaries, indent=2),
            }
        )
        report_data = _parse_json_response(response.content)

        report = DemandReport(
            city_forecasts=forecasts,
            highest_demand_city=report_data.get("highest_demand_city", forecasts[0].city),
            lowest_demand_city=report_data.get("lowest_demand_city", forecasts[-1].city),
            total_predicted_rides=report_data.get(
                "total_predicted_rides",
                sum(forecast.predicted_rides for forecast in forecasts),
            ),
            fleet_rebalancing_suggestions=report_data.get(
                "fleet_rebalancing_suggestions",
                ["Review data manually"],
            ),
            executive_summary=report_data.get(
                "executive_summary",
                "Multi-city demand analysis complete.",
            ),
        )
        return {"final_report": report}

    except Exception as exc:
        logger.exception("Report compilation failed")
        sorted_forecasts = sorted(forecasts, key=lambda forecast: forecast.demand_score, reverse=True)
        return {
            "final_report": DemandReport(
                city_forecasts=forecasts,
                highest_demand_city=sorted_forecasts[0].city,
                lowest_demand_city=sorted_forecasts[-1].city,
                total_predicted_rides=sum(forecast.predicted_rides for forecast in forecasts),
                fleet_rebalancing_suggestions=[
                    f"Prioritize driver allocation to {sorted_forecasts[0].city}",
                    f"Reduce fleet in {sorted_forecasts[-1].city} during off-peak hours",
                    "Monitor weather changes for real-time adjustments",
                ],
                executive_summary=(
                    f"Demand analysis across {len(forecasts)} cities complete. "
                    f"{sorted_forecasts[0].city} shows highest demand "
                    f"(score: {sorted_forecasts[0].demand_score}). "
                    f"Total predicted rides: {sum(forecast.predicted_rides for forecast in forecasts):,}. "
                    f"LLM report compilation failed with: {exc}"
                ),
            )
        }


def should_reduce(state: GraphState | dict) -> Literal["reducer", "error_exit"]:
    """Only reduce if at least one city forecast exists."""
    if _state_get(state, "city_forecasts", []):
        return "reducer"
    return "error_exit"


def error_exit(state: GraphState | dict) -> dict:
    """Return a report when every city failed."""
    errors = _state_get(state, "errors", [])
    logger.error("All cities failed: %s", errors)
    return {
        "final_report": DemandReport(
            city_forecasts=[],
            highest_demand_city="N/A",
            lowest_demand_city="N/A",
            total_predicted_rides=0,
            fleet_rebalancing_suggestions=["Check system logs - all analyses failed"],
            executive_summary=f"Analysis failed. Errors: {'; '.join(errors)}",
        )
    }


def build_graph() -> StateGraph:
    """Construct and compile the LangGraph."""
    graph = StateGraph(GraphState)
    graph.add_node("analyze_city", analyze_city)
    graph.add_node("reducer", reducer)
    graph.add_node("error_exit", error_exit)

    graph.add_conditional_edges(START, dispatcher, ["analyze_city"])
    graph.add_conditional_edges(
        "analyze_city",
        should_reduce,
        {"reducer": "reducer", "error_exit": "error_exit"},
    )
    graph.add_edge("reducer", END)
    graph.add_edge("error_exit", END)

    return graph.compile()


def run_forecast(
    cities: list[str] | None = None,
    date: str = "2026-03-27",
) -> DemandReport:
    """Run the multi-city demand forecast."""
    if cities is None:
        cities = ["Chicago", "New York", "Los Angeles", "Dallas", "Miami"]

    graph = build_graph()
    initial_state = GraphState(cities=cities, date=date)
    result = graph.invoke(initial_state.model_dump())

    if isinstance(result, dict):
        report = result.get("final_report")
        if isinstance(report, DemandReport):
            return report
        if isinstance(report, dict):
            return DemandReport(**report)

    raise RuntimeError("Graph did not produce a valid DemandReport")
