import openmeteo_requests

from openmeteo_sdk.Variable import Variable
from openmeteo_sdk.Aggregation import Aggregation

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests_cache
from retry_requests import retry

# Setup the Open-Meteo API client with cache and retry on error
cache_session = requests_cache.CachedSession(".cache", expire_after=3600)
retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
openmeteo = openmeteo_requests.Client(session=retry_session)

# Make sure all required weather variables are listed here
# The order of variables in hourly or daily is important to assign them correctly below
url = "https://ensemble-api.open-meteo.com/v1/ensemble"
params = {
    "latitude": 37.8039,
    "longitude": -122.2591,
    "hourly": "temperature_2m",
    "daily": "temperature_2m_mean",
    "temperature_unit": "fahrenheit",
    "wind_speed_unit": "mph",
    "timezone": "America/Los_Angeles",
    "forecast_days": 1,
    "models": "google_weathernext2_ensemble",
}
responses = openmeteo.weather_api(url, params=params)

# Process first location. Add a for-loop for multiple locations or weather models
response = responses[0]
print(f"Coordinates: {response.Latitude()}°N {response.Longitude()}°E")
print(f"Elevation: {response.Elevation()} m asl")
print(f"Timezone: {response.Timezone()}{response.TimezoneAbbreviation()}")
print(f"Timezone difference to GMT+0: {response.UtcOffsetSeconds()}s")

# Process hourly data. The order of variables needs to be the same as requested.
hourly = response.Hourly()
hourly_variables = list(map(lambda i: hourly.Variables(i), range(0, hourly.VariablesLength())))
hourly_temperature_2m = filter(
    lambda x: x.Variable() == Variable.temperature and x.Altitude() == 2,
    hourly_variables,
)

hourly_data = {
    "date": pd.date_range(
        start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
        end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
        freq=pd.Timedelta(seconds=hourly.Interval()),
        inclusive="left",
    ).tz_convert(response.Timezone().decode())
}

# Process all hourly members
for variable in hourly_temperature_2m:
    member = variable.EnsembleMember()
    hourly_data[f"temperature_2m_member{member}"] = variable.ValuesAsNumpy()

hourly_dataframe = pd.DataFrame(data=hourly_data)
print("\nHourly data\n", hourly_dataframe)

# Process daily data. The order of variables needs to be the same as requested.
daily = response.Daily()
daily_variables = list(map(lambda i: daily.Variables(i), range(0, daily.VariablesLength())))
daily_temperature_2m_mean = filter(
    lambda x: x.Variable() == Variable.temperature
    and x.Altitude() == 2
    and x.Aggregation() == Aggregation.mean,
    daily_variables,
)

daily_data = {
    "date": pd.date_range(
        start=pd.to_datetime(daily.Time(), unit="s", utc=True),
        end=pd.to_datetime(daily.TimeEnd(), unit="s", utc=True),
        freq=pd.Timedelta(seconds=daily.Interval()),
        inclusive="left",
    ).tz_convert(response.Timezone().decode())
}

# Process all daily members
for variable in daily_temperature_2m_mean:
    member = variable.EnsembleMember()
    daily_data[f"temperature_2m_mean_member{member}"] = variable.ValuesAsNumpy()

daily_dataframe = pd.DataFrame(data=daily_data)
print("\nDaily data\n", daily_dataframe)

# Plot WeatherNext2 ensemble temperature fan chart
member_cols = [c for c in hourly_dataframe.columns if c.startswith("temperature_2m_member")]
temps = hourly_dataframe[member_cols].to_numpy(dtype=float)
dates = hourly_dataframe["date"]
mean = np.nanmean(temps, axis=1)
p10 = np.nanpercentile(temps, 10, axis=1)
p90 = np.nanpercentile(temps, 90, axis=1)

fig, ax = plt.subplots(figsize=(12, 6))
ax.fill_between(dates, p10, p90, color="#4C78A8", alpha=0.25, label="10–90th percentile")
for col in member_cols:
    ax.plot(dates, hourly_dataframe[col], color="#4C78A8", alpha=0.08, linewidth=0.8)
ax.plot(dates, mean, color="#1F3A5F", linewidth=2.2, label="Ensemble mean")
ax.set_title("Google WeatherNext2 — 2 m temperature ensemble (Oakland, CA)")
ax.set_ylabel("Temperature (°F)")
ax.set_xlabel("Local time")
local_tz = dates.dt.tz
ax.xaxis.set_major_locator(mdates.HourLocator(interval=3, tz=local_tz))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d %H:%M", tz=local_tz))
ax.xaxis.set_minor_locator(mdates.HourLocator(interval=1, tz=local_tz))
ax.grid(True, alpha=0.3)
ax.legend(loc="upper left")
fig.autofmt_xdate()
fig.tight_layout()

chart_path = "weathernext2_temperature_ensemble.png"
fig.savefig(chart_path, dpi=150)
print(f"\nSaved chart: {chart_path}")
