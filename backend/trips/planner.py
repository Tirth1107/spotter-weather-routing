"""
Puts it together: routes -> checkpoints with ETAs -> weather -> risk -> recommendation,
plus the weather heatmap for the corridor.
"""

from bisect import bisect_left
from datetime import timedelta

from django.conf import settings

from .geo import bearing, offset_point, snap
from .risk import LEVEL_NAMES, checkpoint_risk
from .routing import get_three_routes
from .weather import get_forecasts, hour_key

HEATMAP_HOURS = 48
DISPLAY_EVERY_MILES = 0.5


class PlanningError(Exception):
    pass


def point_at_mile(route, mile):
    """Interpolated [lat, lon] and hours from departure at a given mile."""
    miles = route["miles"]
    i = min(max(bisect_left(miles, mile), 1), len(miles) - 1)
    span = miles[i] - miles[i - 1] or 1
    t = (mile - miles[i - 1]) / span
    (lat1, lon1), (lat2, lon2) = route["points"][i - 1], route["points"][i]
    hours = route["hours"][i - 1] + t * (route["hours"][i] - route["hours"][i - 1])
    return [lat1 + t * (lat2 - lat1), lon1 + t * (lon2 - lon1)], hours


def make_checkpoints(route, every_miles, departure):
    total = route["miles"][-1]
    marks = [m * every_miles for m in range(int(total // every_miles) + 1)]
    if total - marks[-1] > 0.5:
        marks.append(total)

    checkpoints = []
    for i, mile in enumerate(marks):
        point, hours = point_at_mile(route, mile)
        # Each checkpoint stands for the stretch of road up to the next one.
        covers = (marks[i + 1] - mile) if i + 1 < len(marks) else 0
        checkpoints.append(
            {
                "mile": round(mile, 1),
                "lat": round(point[0], 5),
                "lon": round(point[1], 5),
                "eta": departure + timedelta(hours=hours),
                "covers_miles": covers,
            }
        )
    return checkpoints


def add_weather(checkpoints, forecasts, load_lbs):
    for cp in checkpoints:
        cell = (snap(cp["lat"], settings.WEATHER_GRID_DEG), snap(cp["lon"], settings.WEATHER_GRID_DEG))
        # Use the forecast hour closest to when the truck gets there.
        weather = forecasts.get(cell, {}).get(hour_key(cp["eta"] + timedelta(minutes=30)))
        if weather is None:
            raise PlanningError("No forecast for part of this trip. Is the departure too far ahead?")
        level, reasons = checkpoint_risk(weather["wind"], weather["rain"], weather["snow"], load_lbs)
        cp.update(weather=weather, level=level, level_name=LEVEL_NAMES[level], reasons=reasons)


def summarize(checkpoints, route):
    miles_by_level = [0.0] * len(LEVEL_NAMES)
    for cp in checkpoints:
        miles_by_level[cp["level"]] += cp["covers_miles"]
    total_miles = route["miles"][-1]
    average = sum(level * m for level, m in enumerate(miles_by_level)) / total_miles if total_miles else 0
    return {
        "distance_miles": round(total_miles, 1),
        "duration_hours": round(route["hours"][-1], 2),
        "miles_by_level": {LEVEL_NAMES[i]: round(m, 1) for i, m in enumerate(miles_by_level)},
        "average_risk": round(average, 3),
        "worst_level": LEVEL_NAMES[max(cp["level"] for cp in checkpoints)],
    }


def recommendation_key(option):
    """
    The assessment's order, with No Travel miles checked first since they are worse than Severe.
    Average risk is compared to one decimal, so a 0.03 vs 0.00 difference doesn't win over
    hours of extra driving; near-equal risk falls through to travel time.
    """
    miles = option["summary"]["miles_by_level"]
    return (
        miles["No Travel"],
        miles["Severe"],
        miles["High"],
        round(option["summary"]["average_risk"], 1),
        option["summary"]["duration_hours"],
    )


def corridor_cells(routes, step_miles=25, side_miles=(40,)):
    """Grid cells covering the routes and a band either side of them."""
    cells = set()
    for route in routes:
        mile = 0.0
        while mile <= route["miles"][-1]:
            (lat, lon), _ = point_at_mile(route, mile)
            (lat2, lon2), _ = point_at_mile(route, min(mile + 1, route["miles"][-1]))
            heading = bearing(lat, lon, lat2, lon2)
            spots = [(lat, lon)]
            for side in side_miles:
                spots += [offset_point(lat, lon, heading + 90, side), offset_point(lat, lon, heading - 90, side)]
            cells.update((snap(a, settings.WEATHER_GRID_DEG), snap(b, settings.WEATHER_GRID_DEG)) for a, b in spots)
            mile += step_miles
    return sorted(cells)


def build_heatmap(cells, forecasts, departure, load_lbs):
    """For each hour 0..48 after departure: [[lat, lon, level], ...] for every cell."""
    frames = []
    for hour in range(HEATMAP_HOURS + 1):
        key = hour_key(departure + timedelta(hours=hour))
        frame = []
        for cell in cells:
            weather = forecasts.get(cell, {}).get(key)
            if weather:
                level, _ = checkpoint_risk(weather["wind"], weather["rain"], weather["snow"], load_lbs)
                frame.append([cell[0], cell[1], level])
        frames.append({"hour": hour, "time": key + "Z", "points": frame})
    return frames


def thin_out(route):
    """About two points per mile is plenty for drawing. Each point is [lat, lon, mile]."""
    kept, next_mile = [], 0.0
    for (lat, lon), mile in zip(route["points"], route["miles"]):
        if mile >= next_mile:
            kept.append([round(lat, 5), round(lon, 5), round(mile, 1)])
            next_mile = mile + DISPLAY_EVERY_MILES
    lat, lon = route["points"][-1]
    kept.append([round(lat, 5), round(lon, 5), round(route["miles"][-1], 1)])
    return kept


def plan_trip(origin, destination, departure, load_lbs, every_miles):
    routes = get_three_routes(origin, destination)
    all_checkpoints = [make_checkpoints(route, every_miles, departure) for route in routes]
    cells = corridor_cells(routes)

    weather_cells = {
        (snap(cp["lat"], settings.WEATHER_GRID_DEG), snap(cp["lon"], settings.WEATHER_GRID_DEG))
        for checkpoints in all_checkpoints
        for cp in checkpoints
    }
    last_arrival = max(checkpoints[-1]["eta"] for checkpoints in all_checkpoints)
    heatmap_end = departure + timedelta(hours=HEATMAP_HOURS)
    forecasts = get_forecasts(list(weather_cells | set(cells)), departure, max(last_arrival, heatmap_end))

    options = []
    for number, (route, checkpoints) in enumerate(zip(routes, all_checkpoints), start=1):
        add_weather(checkpoints, forecasts, load_lbs)
        options.append(
            {
                "id": number,
                "name": f"Route {number}",
                "path": thin_out(route),
                "summary": summarize(checkpoints, route),
                "checkpoints": checkpoints,
            }
        )

    best = min(options, key=recommendation_key)
    for option in options:
        option["recommended"] = option is best
        option["safe_to_travel"] = option["summary"]["miles_by_level"]["No Travel"] == 0

    return {
        "routes": options,
        "recommended_route": best["id"],
        "heatmap": build_heatmap(cells, forecasts, departure, load_lbs),
        "weather_grid_deg": settings.WEATHER_GRID_DEG,
        "weather_points": len(weather_cells | set(cells)),
    }
