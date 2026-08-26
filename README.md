# WeatherNext2 example

Fetch Google WeatherNext2 ensemble forecasts from the [Open-Meteo Ensemble API](https://open-meteo.com/en/docs/ensemble-api) and plot a 2 m temperature fan chart.

## Setup

```bash
# Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/)
uv sync
```

## Run

```bash
uv run python main.py
```

Writes `weathernext2_temperature_ensemble.png` with the ensemble mean and member spread for Oakland, CA.
