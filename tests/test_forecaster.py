"""Tests for the Multi-City Ride Demand Forecaster.

Run: python -m pytest tests -v
"""

import pytest

from src.models import DemandReport, EventData, GraphState, HistoricalPattern, WeatherData
from src.mock_database import CITY_PROFILES
from src.tools import (
    fetch_events,
    fetch_historical_patterns,
    fetch_weather,
    get_events,
    get_historical,
    get_weather,
)


class TestModels:
    def test_weather_data_creation(self):
        weather = WeatherData(
            city="Chicago",
            temperature_f=72.5,
            condition="sunny",
            precipitation_chance=15.0,
            wind_speed_mph=8.3,
            humidity_pct=45.0,
        )
        assert weather.city == "Chicago"
        assert weather.temperature_f == 72.5

    def test_weather_data_validation(self):
        with pytest.raises(Exception):
            WeatherData(
                city="Chicago",
                temperature_f=72.5,
                condition="sunny",
                precipitation_chance=150.0,
                wind_speed_mph=8.3,
                humidity_pct=45.0,
            )

    def test_graph_state_defaults(self):
        state = GraphState(cities=["A", "B"], date="2026-03-27")
        assert state.city_forecasts == []
        assert state.errors == []

    def test_demand_report_creation(self):
        report = DemandReport(
            city_forecasts=[],
            highest_demand_city="New York",
            lowest_demand_city="Dallas",
            total_predicted_rides=1000000,
            fleet_rebalancing_suggestions=["Move drivers to NY"],
            executive_summary="Test summary",
        )
        assert report.total_predicted_rides == 1000000


class TestTools:
    def test_fetch_weather_returns_valid_data(self):
        result = fetch_weather.invoke({"city": "Chicago", "date": "2026-03-27"})
        assert result["city"] == "Chicago"
        assert 0 <= result["precipitation_chance"] <= 100

    def test_fetch_weather_deterministic(self):
        first = fetch_weather.invoke({"city": "New York", "date": "2026-03-27"})
        second = fetch_weather.invoke({"city": "New York", "date": "2026-03-27"})
        assert first == second

    def test_fetch_weather_varies_by_city(self):
        chicago = fetch_weather.invoke({"city": "Chicago", "date": "2026-03-27"})
        miami = fetch_weather.invoke({"city": "Miami", "date": "2026-03-27"})
        assert chicago["city"] != miami["city"]

    def test_fetch_events_returns_valid_data(self):
        result = fetch_events.invoke({"city": "New York", "date": "2026-03-27"})
        assert len(result["events"]) >= 1
        assert 0 <= result["event_impact_score"] <= 10

    def test_fetch_historical_returns_valid_data(self):
        result = fetch_historical_patterns.invoke({"city": "Dallas", "date": "2026-03-27"})
        assert "hour_profile" in result
        assert result["baseline_daily_rides"] > 0

    def test_fetch_historical_weekday_detection(self):
        result = fetch_historical_patterns.invoke({"city": "Chicago", "date": "2026-03-27"})
        assert result["day_of_week"] == "Friday"

    def test_direct_wrappers(self):
        assert isinstance(get_weather("Chicago", "2026-03-27"), WeatherData)
        assert isinstance(get_events("Chicago", "2026-03-27"), EventData)
        assert isinstance(get_historical("Chicago", "2026-03-27"), HistoricalPattern)

    def test_all_cities_have_profiles(self):
        for city in CITY_PROFILES:
            assert get_weather(city, "2026-06-15").city == city

    def test_seasonal_variation(self):
        winter = get_weather("Chicago", "2026-01-15")
        summer = get_weather("Chicago", "2026-07-15")
        assert winter.temperature_f < summer.temperature_f


class TestIntegration:
    @pytest.mark.integration
    def test_full_forecast_pipeline(self):
        from src.agent import run_forecast

        report = run_forecast(
            cities=["Chicago", "Dallas"],
            date="2026-03-27",
        )
        assert isinstance(report, DemandReport)
        assert len(report.city_forecasts) == 2
        assert report.total_predicted_rides > 0

    @pytest.mark.integration
    def test_graph_builds(self):
        from src.agent import build_graph

        assert build_graph() is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-m", "not integration"])
