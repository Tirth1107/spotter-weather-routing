"""Place search with Photon (OpenStreetMap data, free, no key), limited to the USA."""

import requests
from django.conf import settings
from django.core.cache import cache

USA_BOX = "-125.0,24.0,-66.5,49.5"  # lon/lat bounding box of the lower 48 states


class GeocodingError(Exception):
    pass


def search_places(query, limit=8):
    query = query.strip()
    if len(query) < 2:
        return []
    cache_key = "geo_" + "_".join(query.lower().split()) + f"_{limit}"
    if (cached := cache.get(cache_key)) is not None:
        return cached

    try:
        response = requests.get(
            settings.PHOTON_URL,
            params={"q": query, "limit": limit, "bbox": USA_BOX, "lang": "en"},
            headers={"User-Agent": "weather-truck-routing/1.0"},
            timeout=10,
        )
        features = response.json().get("features", [])
    except (requests.RequestException, ValueError) as e:
        raise GeocodingError(f"Place search is not available: {e}") from e

    places = []
    for feature in features:
        props = feature["properties"]
        if props.get("countrycode") != "US":
            continue
        lon, lat = feature["geometry"]["coordinates"]
        parts = [
            props.get("name"),
            props.get("city") if props.get("city") != props.get("name") else None,
            props.get("state"),
        ]
        label = ", ".join(p for p in parts if p)
        if label not in {place["label"] for place in places}:  # Photon returns the same city several times
            places.append({"label": label, "lat": lat, "lon": lon})

    cache.set(cache_key, places, 24 * 3600)
    return places
