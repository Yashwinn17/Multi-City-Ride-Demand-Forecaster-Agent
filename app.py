"""Streamlit dashboard for Multi-City Ride Demand Forecaster.

Run: streamlit run app.py
"""

import os
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from datetime import date, timedelta
import json
import logging
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")

from src.agent import run_forecast, build_graph
from src.models import DemandReport, CityForecast
from src.tools import CITY_PROFILES

# ─── Page Config ─────────────────────────────────────────────────────

st.set_page_config(
    page_title="🚗 Multi-City Ride Demand Forecaster",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ──────────────────────────────────────────────────────

st.markdown("""
<style>
    .stApp { background-color: #0e1117; }
    .metric-card {
        background: linear-gradient(135deg, #1a1f2e 0%, #252b3d 100%);
        border: 1px solid #2d3548;
        border-radius: 12px;
        padding: 20px;
        margin: 8px 0;
    }
    .city-header {
        font-size: 1.4em;
        font-weight: 700;
        color: #e0e0e0;
        margin-bottom: 8px;
    }
    .demand-high { color: #ff4b4b; }
    .demand-medium { color: #ffa600; }
    .demand-low { color: #00cc96; }
    .surge-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85em;
        font-weight: 600;
    }
    .surge-high { background: rgba(255,75,75,0.2); color: #ff4b4b; border: 1px solid #ff4b4b; }
    .surge-medium { background: rgba(255,166,0,0.2); color: #ffa600; border: 1px solid #ffa600; }
    .surge-low { background: rgba(0,204,150,0.2); color: #00cc96; border: 1px solid #00cc96; }
</style>
""", unsafe_allow_html=True)


# ─── Sidebar ─────────────────────────────────────────────────────────

st.sidebar.title("⚙️ Configuration")

default_provider = os.getenv("LLM_PROVIDER", "gemini").lower()
provider_options = ["gemini", "ollama"]
selected_provider = st.sidebar.selectbox(
    "LLM Provider",
    provider_options,
    index=provider_options.index(default_provider) if default_provider in provider_options else 0,
    format_func=lambda provider: provider.capitalize(),
    help="Choose Gemini for faster hosted responses or Ollama for local inference.",
)

os.environ["LLM_PROVIDER"] = selected_provider
if selected_provider == "gemini":
    os.environ.setdefault("GEMINI_MODEL", "gemini-3.1-flash-lite-preview")
    st.sidebar.caption(f"Model: {os.environ['GEMINI_MODEL']}")
else:
    st.sidebar.caption(f"Model: {os.getenv('OLLAMA_MODEL', 'llama3.1:8b')}")

available_cities = list(CITY_PROFILES.keys())
selected_cities = st.sidebar.multiselect(
    "Select Cities",
    available_cities,
    default=available_cities,
    help="Choose 2-5 cities for parallel demand forecasting"
)

forecast_date = st.sidebar.date_input(
    "Forecast Date",
    value=date.today(),
    min_value=date.today() - timedelta(days=30),
    max_value=date.today() + timedelta(days=30),
)

st.sidebar.divider()
st.sidebar.markdown("### 🏗️ Architecture")
st.sidebar.markdown("""
**LangGraph Map-Reduce Pattern**
- `Send()` API for parallel fan-out
- `Annotated[list, operator.add]` for state merging
- Conditional edges for error handling
""")

st.sidebar.divider()
st.sidebar.markdown("### 📅 Day 10 of 84")
st.sidebar.markdown("*Parallel execution & map-reduce patterns*")

# ─── Main Content ────────────────────────────────────────────────────

st.title("🚗 Multi-City Ride Demand Forecaster")
st.markdown("*Parallel agent execution: forecasting ride demand across multiple cities simultaneously*")

if len(selected_cities) < 2:
    st.warning("Please select at least 2 cities.")
    st.stop()


# ─── Run Forecast ────────────────────────────────────────────────────

if st.button("🚀 Run Parallel Forecast", type="primary", use_container_width=True):
    with st.status("Running parallel demand analysis...", expanded=True) as status:
        st.write(f"📡 Dispatching {len(selected_cities)} cities for parallel analysis...")
        start_time = time.time()

        try:
            report = run_forecast(
                cities=selected_cities,
                date=forecast_date.strftime("%Y-%m-%d"),
            )
            elapsed = time.time() - start_time
            status.update(label=f"✅ Analysis complete in {elapsed:.1f}s", state="complete")
            st.session_state["report"] = report
            st.session_state["elapsed"] = elapsed

        except Exception as e:
            status.update(label="❌ Analysis failed", state="error")
            st.error(f"Error: {str(e)}")
            st.info("Check the selected provider. Gemini needs a valid API key, and Ollama needs a running local server.")
            st.stop()


# ─── Display Results ─────────────────────────────────────────────────

if "report" not in st.session_state:
    st.info("👆 Click the button above to run the parallel demand forecast!")

    # Show architecture diagram
    st.markdown("### How It Works")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("#### 1️⃣ Map Phase")
        st.markdown("Each city gets its own parallel node that fetches weather, events, and historical data.")
    with col2:
        st.markdown("#### 2️⃣ Analysis Phase")
        st.markdown("LLM analyzes each city's data independently and produces demand scores.")
    with col3:
        st.markdown("#### 3️⃣ Reduce Phase")
        st.markdown("All city forecasts merge into one executive report with fleet recommendations.")
    st.stop()

report: DemandReport = st.session_state["report"]
elapsed = st.session_state.get("elapsed", 0)

# ─── Executive Summary ───────────────────────────────────────────────

st.markdown("---")
st.subheader("📊 Executive Summary")

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Predicted Rides", f"{report.total_predicted_rides:,}")
with col2:
    st.metric("Highest Demand", report.highest_demand_city, delta="🔥")
with col3:
    st.metric("Lowest Demand", report.lowest_demand_city, delta="↓")
with col4:
    st.metric("Analysis Time", f"{elapsed:.1f}s", delta=f"{len(report.city_forecasts)} cities parallel")

st.info(report.executive_summary)

# ─── Demand Comparison Chart ─────────────────────────────────────────

st.markdown("---")
st.subheader("📈 City-by-City Demand Comparison")

if report.city_forecasts:
    # Bar chart: demand scores
    cities = [f.city for f in report.city_forecasts]
    demand_scores = [f.demand_score for f in report.city_forecasts]
    predicted_rides = [f.predicted_rides for f in report.city_forecasts]
    surge_probs = [f.surge_probability for f in report.city_forecasts]

    colors = []
    for score in demand_scores:
        if score >= 70:
            colors.append("#ff4b4b")
        elif score >= 40:
            colors.append("#ffa600")
        else:
            colors.append("#00cc96")

    col1, col2 = st.columns(2)

    with col1:
        fig_demand = go.Figure()
        fig_demand.add_trace(go.Bar(
            x=cities,
            y=demand_scores,
            marker_color=colors,
            text=[f"{s:.0f}" for s in demand_scores],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Demand Score: %{y:.1f}/100<extra></extra>",
        ))
        fig_demand.update_layout(
            title="Demand Score by City",
            yaxis_title="Demand Score (0-100)",
            plot_bgcolor="#0e1117",
            paper_bgcolor="#0e1117",
            font_color="#e0e0e0",
            yaxis_range=[0, max(demand_scores) * 1.2],
            showlegend=False,
            height=400,
        )
        st.plotly_chart(fig_demand, use_container_width=True)

    with col2:
        fig_rides = go.Figure()
        fig_rides.add_trace(go.Bar(
            x=cities,
            y=predicted_rides,
            marker_color=colors,
            text=[f"{r:,.0f}" for r in predicted_rides],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Predicted Rides: %{y:,.0f}<extra></extra>",
        ))
        fig_rides.update_layout(
            title="Predicted Rides by City",
            yaxis_title="Rides",
            plot_bgcolor="#0e1117",
            paper_bgcolor="#0e1117",
            font_color="#e0e0e0",
            yaxis_range=[0, max(predicted_rides) * 1.2],
            showlegend=False,
            height=400,
        )
        st.plotly_chart(fig_rides, use_container_width=True)

    # Surge probability radar chart
    fig_surge = go.Figure()
    fig_surge.add_trace(go.Scatterpolar(
        r=surge_probs + [surge_probs[0]],  # Close the polygon
        theta=cities + [cities[0]],
        fill="toself",
        fillcolor="rgba(255, 75, 75, 0.15)",
        line=dict(color="#ff4b4b", width=2),
        name="Surge Probability",
    ))
    fig_surge.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], color="#555"),
            bgcolor="#0e1117",
        ),
        title="Surge Pricing Probability (%)",
        plot_bgcolor="#0e1117",
        paper_bgcolor="#0e1117",
        font_color="#e0e0e0",
        showlegend=False,
        height=400,
    )
    st.plotly_chart(fig_surge, use_container_width=True)

# ─── Hourly Demand Profiles ─────────────────────────────────────────

st.markdown("---")
st.subheader("⏰ Hourly Demand Profiles")

if report.city_forecasts:
    fig_hourly = go.Figure()
    color_palette = ["#636efa", "#ef553b", "#00cc96", "#ab63fa", "#ffa15a"]

    for i, forecast in enumerate(report.city_forecasts):
        hours = list(forecast.historical.hour_profile.keys())
        multipliers = list(forecast.historical.hour_profile.values())
        fig_hourly.add_trace(go.Scatter(
            x=hours,
            y=multipliers,
            mode="lines+markers",
            name=forecast.city,
            line=dict(width=2, color=color_palette[i % len(color_palette)]),
            marker=dict(size=6),
        ))

    fig_hourly.update_layout(
        title="Hourly Demand Multiplier (1.0 = baseline)",
        xaxis_title="Hour",
        yaxis_title="Demand Multiplier",
        plot_bgcolor="#0e1117",
        paper_bgcolor="#0e1117",
        font_color="#e0e0e0",
        height=450,
        hovermode="x unified",
    )
    fig_hourly.add_hline(y=1.0, line_dash="dash", line_color="#555",
                          annotation_text="Baseline")
    st.plotly_chart(fig_hourly, use_container_width=True)

# ─── City Detail Cards ──────────────────────────────────────────────

st.markdown("---")
st.subheader("🏙️ City Details")

for forecast in report.city_forecasts:
    with st.expander(f"📍 {forecast.city} — Demand Score: {forecast.demand_score:.0f}/100", expanded=False):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**🌤️ Weather**")
            st.write(f"Temperature: {forecast.weather.temperature_f}°F")
            st.write(f"Condition: {forecast.weather.condition}")
            st.write(f"Precipitation: {forecast.weather.precipitation_chance}%")
            st.write(f"Wind: {forecast.weather.wind_speed_mph} mph")
        with c2:
            st.markdown("**🎫 Events**")
            for evt in forecast.events.events:
                st.write(f"• {evt['name']} ({evt['expected_attendance']:,} expected)")
            st.write(f"Impact Score: {forecast.events.event_impact_score}/10")
        with c3:
            st.markdown("**📈 Forecast**")
            st.write(f"Predicted Rides: {forecast.predicted_rides:,}")
            st.write(f"Peak Hours: {', '.join(forecast.peak_hours[:5])}")
            st.write(f"Surge Probability: {forecast.surge_probability}%")
            st.write(f"Baseline: {forecast.historical.baseline_daily_rides:,}")

        st.markdown(f"**🌧️ Weather Impact:** {forecast.weather_impact}")
        st.markdown(f"**🎪 Event Impact:** {forecast.event_impact}")
        st.markdown(f"**💡 Recommendation:** {forecast.recommendation}")

# ─── Fleet Rebalancing ──────────────────────────────────────────────

if report.fleet_rebalancing_suggestions:
    st.markdown("---")
    st.subheader("🚐 Fleet Rebalancing Recommendations")
    for i, suggestion in enumerate(report.fleet_rebalancing_suggestions, 1):
        st.markdown(f"**{i}.** {suggestion}")

# ─── Graph Visualization ────────────────────────────────────────────

st.markdown("---")
st.subheader("🔧 LangGraph Architecture")
st.markdown("""
```
START
  │
  ├── Send("analyze_city", {city: "Chicago"})     ─┐
  ├── Send("analyze_city", {city: "New York"})     ─┤
  ├── Send("analyze_city", {city: "Los Angeles"})  ─┤  PARALLEL
  ├── Send("analyze_city", {city: "Dallas"})       ─┤  EXECUTION
  └── Send("analyze_city", {city: "Miami"})        ─┘
                    │
        Annotated[list, operator.add]  ← Auto-merges results
                    │
              ┌─────┴─────┐
              │  reducer   │  ← LLM compiles executive report
              └─────┬─────┘
                    │
                   END
```
""")

# ─── Footer ──────────────────────────────────────────────────────────

st.markdown("---")
st.markdown(
    "<center><sub>Day 10 of 84 — Agentic AI Engineer Blueprint | "
    "LangGraph Parallel Execution & Map-Reduce Patterns</sub></center>",
    unsafe_allow_html=True,
)
