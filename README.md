# Multi-City Ride Demand Forecaster

This project is arranged like this:

```text
multi-city-ride-demand-forecaster/
├── src/
│   ├── __init__.py
│   ├── models.py
│   ├── mock_database.py
│   ├── llm_provider.py
│   ├── tools.py
│   ├── prompts.py
│   └── agent.py
├── tests/
│   └── test_forecaster.py
├── app.py
├── .env
└── requirements.txt
```

## What each file does

- `src/models.py`: data models and LangGraph state.
- `src/mock_database.py`: static city knowledge.
- `src/llm_provider.py`: chooses Ollama or Gemini.
- `src/tools.py`: weather, events, and historical-data tools.
- `src/prompts.py`: prompt templates.
- `src/agent.py`: the forecast agent and graph.
- `app.py`: Streamlit dashboard.
- `tests/test_forecaster.py`: tests.

## How to run

1. Create and activate a virtual environment.
2. Install dependencies.
3. Add your LLM settings in `.env`.
4. Run the Streamlit app.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## `.env` example

For Ollama:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
```

For Gemini:

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.0-flash
```

## Tests

```powershell
python -m pytest tests -v -m "not integration"
python -m pytest tests -v -m integration
```

## Quick Python usage

```python
from src.agent import run_forecast

report = run_forecast(
    cities=["Chicago", "New York", "Dallas"],
    date="2026-03-27",
)

print(report.total_predicted_rides)
```
