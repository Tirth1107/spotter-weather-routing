"""
Driving routes from OSRM (free public server, no key).

OSRM gives at most 2 alternatives on the public server, so when we have fewer than 3
we ask for a route through a point to the side of the main route. That's one extra request.
"""

import requests
from django.conf import settings

from .geo import METERS_PER_MILE, bearing, distance_miles, offset_point

TRUCK_MAX_MPH = 65  # OSRM's car profile drives faster than a loaded truck can


class RoutingError(Exception):
    pass


def request_route(points, alternatives=False):
    coords = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in points)
    try:
        response = requests.get(
            f"{settings.OSRM_URL}/route/v1/driving/{coords}",
            params={
                "alternatives": "3" if alternatives else "false",
                "overview": "full",
                "geometries": "geojson",
                "annotations": "distance,duration",
                "continue_straight": "true",
            },
            timeout=25,
        )
        data = response.json()
    except (requests.RequestException, ValueError) as e:
        raise RoutingError(f"Routing service is not available: {e}") from e
    if data.get("code") != "Ok":
        raise RoutingError(f"No route found between these places ({data.get('code')}).")
    return [parse_route(route) for route in data["routes"]]


def parse_route(route):
    """Points as [lat, lon] plus the mile and hour (from departure) at each point."""
    points = [[lat, lon] for lon, lat in route["geometry"]["coordinates"]]
    distances = [d for leg in route["legs"] for d in leg["annotation"]["distance"]]
    durations = [d for leg in route["legs"] for d in leg["annotation"]["duration"]]

    miles, hours = [0.0], [0.0]
    for meters, seconds in zip(distances, durations):
        segment_miles = meters / METERS_PER_MILE
        segment_hours = max(seconds / 3600, segment_miles / TRUCK_MAX_MPH)
        miles.append(miles[-1] + segment_miles)
        hours.append(hours[-1] + segment_hours)

    # Via routes repeat the via point; keep the arrays the same length as the points.
    count = min(len(points), len(miles))
    return {"points": points[:count], "miles": miles[:count], "hours": hours[:count]}


def is_new_route(route, routes):
    """Treat a route as a duplicate if it is within 1% of an existing one in distance and time."""
    for other in routes:
        if (
            abs(route["miles"][-1] - other["miles"][-1]) < other["miles"][-1] * 0.01
            and abs(route["hours"][-1] - other["hours"][-1]) < other["hours"][-1] * 0.01
        ):
            return False
    return True


def get_three_routes(origin, destination):
    routes = request_route([origin, destination], alternatives=True)

    # Not enough alternatives: detour through a point to the left or right of the halfway point.
    main = routes[0]
    middle = main["points"][len(main["points"]) // 2]
    heading = bearing(*origin, *destination)
    detour_miles = min(max(distance_miles(*origin, *destination) * 0.12, 15), 150)
    for side in (90, -90):
        if len(routes) >= 3:
            break
        via = offset_point(*middle, heading + side, detour_miles)
        try:
            candidate = request_route([origin, via, destination])[0]
        except RoutingError:
            continue
        if is_new_route(candidate, routes):
            routes.append(candidate)

    return sorted(routes[:3], key=lambda r: r["hours"][-1])
