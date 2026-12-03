"""
Hourly forecasts from Open-Meteo (free, no key).

Points are snapped to a grid first, so a whole trip needs only a few hundred lookups,
and each lookup is cached for 30 minutes. Many points go in one request.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, timedelta

import requests
from django.conf import settings
from django.core.cache import cache

POINTS_PER_REQUEST = 80
FIELDS = ["wind_speed_10m", "wind_gusts_10m", "rain", "snowfall"]


class WeatherError(Exception):
    pass


def hour_key(moment):
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:00")


def fetch_batch(points, start, end):
    try:
        response = requests.get(
            settings.OPEN_METEO_URL,
            params={
                "latitude": ",".join(str(lat) for lat, _ in points),
                "longitude": ",".join(str(lon) for _, lon in points),
                "hourly": ",".join(FIELDS),
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timezone": "UTC",
                "start_hour": hour_key(start),
                "end_hour": hour_key(end),
            },
            timeout=30,
        )
        data = response.json()
    except (requests.RequestException, ValueError) as e:
        raise WeatherError(f"Weather service is not available: {e}") from e
    if isinstance(data, dict) and data.get("error"):
        if "limit" in str(data.get("reason", "")).lower():
            raise WeatherError("The free weather service is busy. Please try again in a minute.")
        raise WeatherError(f"Weather service error: {data.get('reason')}")
    if isinstance(data, dict):
        data = [data]

    forecasts = {}
    for point, item in zip(points, data):
        hourly = item["hourly"]
        forecasts[point] = {
            time: {
                "wind": hourly["wind_speed_10m"][i] or 0,
                "gust": hourly["wind_gusts_10m"][i] or 0,
                "rain": hourly["rain"][i] or 0,
                "snow": hourly["snowfall"][i] or 0,
            }
            for i, time in enumerate(hourly["time"])
        }
    return forecasts


def get_forecasts(points, start, end):
    """{(lat, lon): {"2026-12-04T15:00": {"wind": .., "gust": .., "rain": .., "snow": ..}}}"""
    start = start.replace(minute=0, second=0, microsecond=0)
    end = end.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    window = f"{hour_key(start)}_{hour_key(end)}"

    forecasts, missing = {}, []
    for point in set(points):
        cached = cache.get(f"wx_{point[0]}_{point[1]}_{window}")
        if cached is None:
            missing.append(point)
        else:
            forecasts[point] = cached

    batches = [missing[i : i + POINTS_PER_REQUEST] for i in range(0, len(missing), POINTS_PER_REQUEST)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(lambda batch: fetch_batch(batch, start, end), batches):
            for point, hours in result.items():
                cache.set(f"wx_{point[0]}_{point[1]}_{window}", hours, 30 * 60)
                forecasts[point] = hours
    return forecasts
