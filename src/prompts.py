"""Prompt templates for the ride demand forecaster.

Two main prompts:
1. City Analyst — analyzes weather + events + history for ONE city
2. Report Compiler — reduces all city forecasts into a final report
"""

from langchain_core.prompts import ChatPromptTemplate

# ─── City Analyst Prompt (Map Phase) ─────────────────────────────────

CITY_ANALYST_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a ride-hailing demand analyst. Given weather data, local events, 
and historical ride patterns for a city, produce a demand forecast.

You MUST respond in EXACTLY this JSON format (no markdown, no extra text):
{{
    "demand_score": <0-100 float>,
    "predicted_rides": <integer>,
    "peak_hours": [<list of hour strings like "5pm", "6pm">],
    "surge_probability": <0-100 float>,
    "weather_impact": "<one sentence on how weather affects demand>",
    "event_impact": "<one sentence on how events affect demand>",
    "recommendation": "<one sentence operational recommendation>"
}}

Scoring guidelines:
- demand_score: 0-30 = low, 30-60 = moderate, 60-80 = high, 80-100 = extreme
- predicted_rides = baseline_rides * seasonal_multiplier * weather_factor * event_factor
  - Bad weather (rain/snow): 1.2-1.5x (people avoid walking)
  - Major events: 1.1-1.4x based on event_impact_score
  - Extreme cold/heat: 1.1-1.3x
- surge_probability: >70% when demand_score >75 AND major events overlap peak hours
- peak_hours: Top 3-5 hours from the hour_profile, boosted by event times"""),
    ("human", """Analyze ride demand for {city} on {date}:

WEATHER DATA:
{weather_data}

LOCAL EVENTS:
{event_data}

HISTORICAL PATTERNS:
{historical_data}

Respond with ONLY the JSON object."""),
])


# ─── Report Compiler Prompt (Reduce Phase) ───────────────────────────

REPORT_COMPILER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a senior operations analyst at a ride-hailing company.
Given demand forecasts for multiple cities, compile an executive report.

You MUST respond in EXACTLY this JSON format (no markdown, no extra text):
{{
    "highest_demand_city": "<city name>",
    "lowest_demand_city": "<city name>",
    "total_predicted_rides": <integer sum of all cities>,
    "fleet_rebalancing_suggestions": [
        "<suggestion 1>",
        "<suggestion 2>",
        "<suggestion 3>"
    ],
    "executive_summary": "<2-3 sentence summary of overall demand landscape>"
}}

Fleet rebalancing rules:
- Move drivers FROM lowest demand cities TO highest demand cities
- If surge_probability > 70%, recommend pre-positioning drivers 1 hour before peak
- If weather is bad in a city, recommend all-wheel-drive vehicles
- Consider event timing for temporary driver surges"""),
    ("human", """Compile a demand report for these {num_cities} cities on {date}:

{city_forecasts_json}

Respond with ONLY the JSON object."""),
])
